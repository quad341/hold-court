import contextlib
import importlib.util
import io
import json
from pathlib import Path
import tempfile
import unittest

spec = importlib.util.spec_from_file_location("mpr_export", Path(__file__).with_name("export.py"))
adapter = importlib.util.module_from_spec(spec)
spec.loader.exec_module(adapter)


class ExportTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.pr_dir = self.root / "artifacts/owner-repo/pr-42"
        self.run = self.pr_dir / "runs/20260905T100000Z"
        self.run.mkdir(parents=True)
        self.head = "a" * 40
        self.marker = self.pr_dir / "hold-notice.json"
        self.put(self.marker, {"head_sha": self.head, "reason": "Please decide scope",
                              "reason_code": "defer-human", "signature": "defer-human",
                              "first_flagged_ts": "2026-09-05T10:01:00Z"})
        self.put(self.run / "metadata.json", {"headRefOid": self.head, "title": "Held change"})
        self.put(self.run / "publish-result.json", {"status": "human_hold"})
        (self.run / "gh-review-body.md").write_text("Correct held-head review")
        self.live = {42: {"head": {"sha": self.head}}}
        self.config = {"artifact_root": str(self.root / "artifacts"), "repos": ["owner/repo"],
                       "feed": str(self.root / "feed"), "status": str(self.root / "status.json")}

    def put(self, path, value):
        path.write_text(json.dumps(value))

    def refresh(self, loader=None):
        with contextlib.redirect_stdout(io.StringIO()):
            return adapter.refresh(self.config, loader or (lambda repo: self.live))

    def docs(self):
        return [json.loads(p.read_text()) for p in (self.root / "feed").glob("*.json")]

    def test_current_head_and_exact_review(self):
        newer = self.pr_dir / "runs/20260905T110000Z"
        newer.mkdir()
        self.put(newer / "metadata.json", {"headRefOid": "b" * 40})
        self.put(newer / "publish-result.json", {"status": "human_hold"})
        (newer / "gh-review-body.md").write_text("WRONG HEAD REVIEW")
        self.refresh()
        hold = self.docs()[0]
        self.assertFalse(hold["resolved"])
        self.assertIn("Correct held-head review", hold["review_body_md"])
        self.assertNotIn("WRONG HEAD", hold["review_body_md"])
        self.assertEqual(hold["question"], "Please decide scope")

    def test_author_uses_live_login_with_metadata_fallback(self):
        self.live[42]['user'] = {'login':'contributor'}
        self.refresh()
        self.assertEqual(self.docs()[0]['author'], 'contributor')
        self.live = {}
        self.put(self.run/'metadata.json', {'headRefOid':self.head, 'author':{'login':'recorded-author'}})
        self.refresh()
        self.assertEqual(self.docs()[0]['author'], 'recorded-author')
        self.put(self.run/'metadata.json', {'headRefOid':self.head})
        self.refresh()
        self.assertEqual(self.docs()[0]['author'], '')

    def test_context_preserves_disagreement_fixes_contracts_and_errors(self):
        (self.run/'intake').mkdir()
        (self.run/'intake/claude-review.md').write_text('## Category\nfix-merge\n## Reasoning\nThe cleanup silently skips work.\n## Fix Plan\nEmit a warning in cleanup.go and test it.')
        (self.run/'intake/codex-review.md').write_text('## Category\nauto-merge\n## Reasoning\nThe skip is safe and can be repaired later.')
        (self.run/'intake/qwen-review.stderr.txt').write_text('runner timed out waiting for model output')
        (self.run/'review-summary.md').write_text('## Disagreement Notes\nClaude requires a warning first; Codex accepts a follow-up.\n## Existing Contract\nSilent skip returns success.\n## Proposed Contract\nSkip emits a warning.')
        self.put(self.run/'review-decision.json', {'category':'fix-merge', 'models':{'qwen':{'status':'failed'}}, 'ambiguity':{'reviewer_categories':{'claude':'fix-merge','codex':'auto-merge'}}})
        self.refresh()
        context = self.docs()[0]['decision_context_md']
        for evidence in ['Claude requires a warning first', 'Emit a warning in cleanup.go', 'The skip is safe', 'Silent skip returns success', 'Skip emits a warning', 'runner timed out waiting for model output', 'Reviewer output is missing']:
            self.assertIn(evidence, context)
        self.assertIn('Apply and verify the proposed fixes', context)

    def test_context_marks_missing_evidence_without_inventing_it(self):
        self.refresh()
        context = self.docs()[0]['decision_context_md']
        self.assertIn('MPR did not provide a disagreement explanation', context)
        self.assertIn('Existing contract:** Not separately specified', context)
        self.assertIn('No fix plan was supplied', context)

    def test_closed_and_changed_heads_stand_down(self):
        for live, reason in [({}, "no longer open"), ({42: {"head": {"sha": "b" * 40}}}, "head changed")]:
            self.live = live
            self.refresh()
            hold = self.docs()[0]
            self.assertTrue(hold["resolved"])
            self.assertIn(reason, hold["resolved_reason"])

    def test_fyi_not_actionable(self):
        notice = json.loads(self.marker.read_text())
        notice["reason_code"] = "arch-topic-flag-fyi"
        self.put(self.marker, notice)
        result = self.refresh()
        self.assertEqual(result["counts"]["informational"], 1)
        self.assertEqual(self.docs(), [])

    def stamp_infra_stop(self, audience="mayor"):
        notice = json.loads(self.marker.read_text())
        notice["reason"] = "infra-failure: fix-executor died at phase=build (oom), retried once, still model_failed"
        notice["reason_code"] = ""
        notice["signature"] = notice["reason"]
        notice["audience"] = audience
        self.put(self.marker, notice)

    def test_infra_stop_for_the_mayor_is_not_a_decision(self):
        self.stamp_infra_stop()
        result = self.refresh()
        self.assertEqual(result["counts"]["routed-to-mayor"], 1)
        self.assertEqual(result["counts"].get("inbox", 0), 0)
        self.assertEqual(self.docs(), [])

    def test_only_the_mayor_audience_is_routed_away(self):
        self.stamp_infra_stop(audience="operator")
        result = self.refresh()
        self.assertEqual(result["counts"].get("routed-to-mayor", 0), 0)
        self.assertEqual(len(self.docs()), 1)

    def test_an_unstamped_infra_reason_is_still_a_decision(self):
        # Until MPR stamps it (an older notice, or a hold the stamp rules leave visible) the reason text alone decides nothing here.
        self.stamp_infra_stop()
        notice = json.loads(self.marker.read_text())
        del notice["audience"]
        self.put(self.marker, notice)
        self.refresh()
        self.assertEqual(len(self.docs()), 1)

    def test_a_stamp_resolves_the_entry_exported_before_it(self):
        self.refresh()
        self.assertFalse(self.docs()[0]["resolved"])
        notice = json.loads(self.marker.read_text())
        notice["audience"] = "mayor"
        self.put(self.marker, notice)
        self.refresh()
        self.assertTrue(self.docs()[0]["resolved"])
        self.assertIn("cleared or superseded", self.docs()[0]["resolved_reason"])

    def test_published_outcome_and_removed_marker_resolve(self):
        self.refresh()
        self.put(self.run / "publish-result.json", {"status": "published"})
        self.refresh()
        self.assertTrue(self.docs()[0]["resolved"])
        self.put(self.run / "publish-result.json", {"status": "human_hold"})
        self.refresh()
        self.marker.unlink()
        self.refresh()
        self.assertIn("cleared or superseded", self.docs()[0]["resolved_reason"])

    def test_network_failure_preserves_snapshot(self):
        self.refresh()
        before = self.docs()
        def failure(repo):
            raise OSError("offline")
        with self.assertRaises(OSError):
            self.refresh(failure)
        self.assertEqual(before, self.docs())

    def test_malformed_source_preserves_previous_hold(self):
        self.refresh()
        before = self.docs()
        self.marker.write_text("{")
        report = self.refresh()
        self.assertEqual(len(report["warnings"]), 1)
        self.assertEqual(before, self.docs())

    def test_too_large_is_excluded(self):
        self.put(self.run / "publish-result.json", {"status": "skipped", "skipped_reason": "too-large"})
        (self.run / "gh-review-body.md").unlink()
        self.refresh()
        self.assertEqual(self.docs(), [])

    # jev_would (hc-o5t): jev (TypeSafe System One) logs a would-be category
    # pick to <run>/jev-split.json (mpr_jt__write_record in jev-track-lib.sh).
    # It is tracking-only and optional; the adapter only surfaces it -- never
    # writes it -- and only once its status is "determined".

    def jev_split(self, status, choice="fix-merge", probabilities=None, confidence=0.81):
        return {
            "ts": "2026-09-05T10:00:30Z", "call_site": "mpr.split_tiebreak", "tracking_only": True,
            "status": status, "call_id": "call-123", "model": "some-model",
            "answers": {"category": {"choice": choice,
                                      "probabilities": probabilities or {
                                          "auto-merge": 0.05, "fix-merge": 0.62, "cherry-pick": 0.10,
                                          "request-changes": 0.20, "close-superseded": 0.03,
                                      }, "confidence": confidence}},
            "context": {},
        }

    def test_jev_would_populated_when_determined(self):
        self.put(self.run / "jev-split.json", self.jev_split("determined"))
        self.refresh()
        hold = self.docs()[0]
        self.assertEqual(hold["jev_would"], {"category": "fix-merge", "probability": 0.62, "confidence": 0.81})

    def test_jev_would_absent_without_file(self):
        self.refresh()
        hold = self.docs()[0]
        self.assertNotIn("jev_would", hold)

    def test_jev_would_absent_when_pending_or_undetermined(self):
        for status in ["pending", "undetermined"]:
            self.put(self.run / "jev-split.json", self.jev_split(status))
            self.refresh()
            hold = self.docs()[0]
            self.assertNotIn("jev_would", hold, f"status={status}")

    def test_adapter_never_writes_jev_split_json(self):
        jev_path = self.run / "jev-split.json"
        self.put(jev_path, self.jev_split("determined"))
        before_text = jev_path.read_text()
        before_mtime = jev_path.stat().st_mtime_ns
        self.refresh()
        self.assertEqual(jev_path.read_text(), before_text)
        self.assertEqual(jev_path.stat().st_mtime_ns, before_mtime)


if __name__ == "__main__":
    unittest.main()
