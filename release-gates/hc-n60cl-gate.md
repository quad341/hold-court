# Release gate: hc-n60cl

**Verdict:** **PASS**

- **Deploy bead:** hc-n60cl
- **Work bead:** hc-nqbgt, a ruling bead deleted while its children remain could still loop as failed, or have a child's comments read as its own
- **Review chain:** hc-36a0u (single pass, `verdict: pass` on this exact commit)
- **Reviewed / deploy commit:** `e3e744fec6cd7946ac51874a3a9f18a0747a5a40`
- **Deploy branch:** `deploy/hc-n60cl-gate`, cut at exactly that commit. `builder/hc-nqbgt` is provenance only: the gate never pushes to it.
- **Base:** `origin/main` @ `7d223ebcc8cd6101f660e036035434acf853cab3`, fetched at gate time and again before the branch was cut. The reviewed commit forks from `ac99f33`, which is already on main; main has moved past it only by PR 19's gate record and merge commit. The merge is clean and is not a fast-forward.
- **Diff against main:** 2 files, +179/-26 (`adapters/mpr/consumer.py` +32/-18, `adapters/mpr/test_consumer.py` +147/-8). This record is a third file, added by the commit after the reviewed one.
- **Commits in range:** `4a0e52b` (test, acceptance, by the validator), `e3e744f` (fix, `consumer.py`)
- **Ancestry/citation scope:** `hc-n60cl, hc-nqbgt`. Both commits cite the work bead hc-nqbgt and neither cites hc-n60cl, so the check refused at first (rc 21). It was widened with that one id, confirmed to belong: it is this bead's `build_bead`, the review bead hc-36a0u names it as the build bead, and this bead carries its title. Re-run: rc 0, no stack PR.

Provenance of the evidence: the format, build, vet, lint and test results below are fresh runs by this gate on the merge of the reviewed commit onto current `origin/main` (scratch merge `e2108b4eb657`, tree `80720e5c0b0f`; it differs from the reviewed commit's own tree only by `release-gates/hc-j4knk-gate.md`). The review verdict and the security review come from hc-36a0u and were not redone here.

## Criteria

**1. Review PASS present: PASS**

hc-36a0u is closed with reason `pass`. Its verdict is `verdict: pass`, with `deploy_bead: hc-n60cl` and `deploy_commit: e3e744fec6cd7946ac51874a3a9f18a0747a5a40`, equal to this bead's `gc.deploy_commit`. It is a single-pass review (the gemini second pass is disabled), and it added no test (`reviewer_added_tests: none`).

**2. Acceptance criteria met: PASS**

The acceptance is that of hc-nqbgt: a ruling bead deleted while two or more of its children remain ends archived (or otherwise stops overwriting a finished result on every pass), a child's comments are never synced as the ruling's, and a red test comes first.

- **Red first.** At `4a0e52b` (tests only; `consumer.py` as on main) the 40 consumer tests show exactly the validator's 5 failures; `e3e744f` turns them green.
- **A finished ruling keeps its result and an open one ends archived with `needs_decision`; neither loops as failed.** Tests: `test_finished_ruling_deleted_leaving_two_children_is_never_overwritten`, `test_finished_ruling_deleted_mid_pass_leaving_two_children_keeps_its_result`, `test_open_ruling_deleted_leaving_descendants_is_archived_and_needs_a_decision`.
- **A child's comments never reach the job, `result.json` or `thread.json`.** Tests: `test_childs_comments_are_not_synced_when_a_finished_ruling_is_deleted_mid_pass`, `test_childs_comments_are_not_synced_when_an_open_ruling_is_deleted_mid_pass`.
- **A live ruling is not archived because a read failed.** Tests: `test_ambiguity_naming_more_than_the_rulings_descendants_archives_nothing`, and from main `test_failed_lookup_is_not_a_missing_bead` and `test_store_outage_is_still_a_failure_not_an_archive`.
- **A never-routed job still gets its bead created under its own id.** Test: `test_ambiguous_id_does_not_stand_in_for_a_ruling_that_was_never_routed`.
- **No test weakened or skipped.** No existing test body changed or was removed (two shared helpers changed).

This gate also ran both consumers against real `bd` 1.4.0 on a throwaway store, with the ruling deleted before the pass and two children left. The consumer on main turned a finished `executed` result into `failed` (losing the reply) and failed the open one. The merged consumer kept the finished result and its reply, ended the open one as `needs_decision`, archived both, and put no child comment text in any spool or ruling file. `show --include-comments --json` matched `comments --json` across 56 comments, one of them 60,000 characters long. A delete landing in the middle of a pass is covered by the tests, not by this probe.

**3. Tests pass: PASS**

- **Environment:** the suite ran in the scratch merge, detached, behind the load gate and `isolated-test-run.sh` (mode `PASS-THROUGH`: hold-court is not on the isolate list), with no `BD_`, `BEADS_`, `GC_` or `DOLT_` name in its environment. Disk floor ok (772.4 GiB free, floor 40). Host toolchain: Go 1.26.6, Python 3.14.10. `GATE_RUN_EXIT rc=0 state=complete`; `test-race`, `test-adapters` and the verbose adapter run each rc 0. No tracked file changed (only the ignored `hold-court` binary and `__pycache__` appeared).
- **test_cmd:** `GOFLAGS="-v -count=1" make test-race`, `make test-adapters`, `python3 -m unittest discover -v -s adapters/mpr -p 'test_*.py'`. With `make build`, `vet`, `fmt-check` and `lint` (criterion 6 and 3b) that covers every step of `.github/workflows/ci.yml`, the repository's `make check`. `-count=1` stops cached results, which matters because no Go file changed.
- **test_cmd_scope:** full-suite
- **Go**, as `gate-test-evidence.py` printed it from the kept log:

  ```
  test_counts: PASS=68 FAIL=0 SKIP=0
    (top-level result lines, column 0, summed over the 1 logs; a test that several jobs run counts once per job; sub-tests are not counted)
  diff_tests_executed: none (no diff-owned tests)
  GATE_TEST_EVIDENCE_RESULT ok: the diff owns no test
  ```

  With sub-tests there are 82 `--- PASS` lines, and no `--- FAIL` or `--- SKIP` at any indentation. Five packages `ok`; `cmd/hold-court` has no test files; `(cached)` 0.
- **Python adapters:** 59 PASS, 0 FAIL, 0 SKIP (40 `test_consumer`, 18 `test_export`, 1 `test_install`); `Ran 59 tests ... OK` in both runs.
- **diff_tests_executed (Python).** The tool is Go-only, so this was read from the syntax tree of `test_consumer.py`: the diff adds 8 test methods and 3 helpers, changes 2 helpers (`setUp`, `fake_run`), removes none and changes no existing test body. Each of the 8 is `ok` by name (`test_consumer.ConsumerTests`):
  - `test_ambiguity_naming_more_than_the_rulings_descendants_archives_nothing` PASS
  - `test_ambiguous_id_does_not_stand_in_for_a_ruling_that_was_never_routed` PASS
  - `test_childs_comments_are_not_synced_when_a_finished_ruling_is_deleted_mid_pass` PASS
  - `test_childs_comments_are_not_synced_when_an_open_ruling_is_deleted_mid_pass` PASS
  - `test_failed_comments_read_of_a_live_ruling_is_retried_not_archived` PASS
  - `test_finished_ruling_deleted_leaving_two_children_is_never_overwritten` PASS
  - `test_finished_ruling_deleted_mid_pass_leaving_two_children_keeps_its_result` PASS
  - `test_open_ruling_deleted_leaving_descendants_is_archived_and_needs_a_decision` PASS
- **waiver_ref:** none
- **test_log_dir:** `/var/tmp/gc-heavy-gate/runs/hc-n60cl.c3/proof/suite`. Full suite output retained, both streams: 267 lines; `suite-output.log`; SHA256 `1ee041d07e54afc141d5fbcc58a11dac49f95b2e9d5094f8154459b3de7ae3e9`.
- **Load fields:** `load_threshold=15`, `load_waited_seconds=1801`, `load_wait_timed_out=1`, `run_start_load=77.87`, `run_max_load=NA`, `run_mean_load=NA`, `run_readings=0`. The wait's own figures: `wait_first_load=49.81`, `wait_max_load=83.53`, `wait_mean_load=62.55`, `wait_readings=61`, `read_errors=0`.
  `LOAD_GATE_TELEMETRY v1 state=complete reason=ok mode=on mode_source=default mode_word=- dir=/var/tmp/gc-heavy-gate/runs/hc-n60cl.c3/telemetry/gate.w1-2405786 sweeps=7 gaps=0 source_errors=0 unsupported=6 bytes=28951 overhead_cpu_ms=104`
- **3a (non-diff-owned failures):** n/a, there were no failures.
- **3b (lint / policy lane):** `policy_lane:` `make lint` through `fresh-tree-run.sh`, `gate-base.sh run` and `run-pinned-lint.sh`: PASS, 0 issues. `GLT_RECORD: {"golangci_lint":{"pin":"v2.13.2","resolved":"2.13.2","mismatch":false}}`; `GATE_BASE_RECORD base=7d223ebcc8cd6101f660e036035434acf853cab3`. Also `make fmt-check` rc 0 and `make build vet` rc 0. `drift_lane: none` (no CI step regenerates a file and fails on a difference).
- **3c (CI-config diff):** `ci_lane_run: n/a (no CI-config change in this diff)`.
- **3d:** `heavy_mode: none`.
- **3e:** `ci_required_closure: n/a (no ci-required job in .github/workflows/ci.yml)`.

**4. No open HIGH-severity findings: PASS**

hc-36a0u recorded no security finding (no blocker, major or minor) and three info findings:

- `bd` reads the bead and its comments in separate queries inside one `show --include-comments`, so a delete landing between them could return the ruling without its comments, which would then be published and persisted. The builder disclosed it.
- `test_failed_comments_read_of_a_live_ruling_is_retried_not_archived` can no longer fail on its stated cause, because the consumer no longer calls `bd comments`.
- The builder's leading-prefix residual is not reachable for this consumer, since ruling ids end in 24 hex characters and only a deliberately chosen longer id could extend one.

**5. Final branch is clean: PASS**

`git status --porcelain` on `deploy/hc-n60cl-gate` at the reviewed commit, before this record was written, showed only `.gitkeep`, an untracked file that was in this worktree before the gate began and is not part of the diff. No tracked file is modified.

**6. Merge state recorded, and the change builds on its merge base: PASS**

`merge_state: clean (origin/main@7d223ebcc8cd)`; `merge_validation: merge result built and vetted here ('make build vet' rc 0)`; `gate_base_kind: current-tip`; `gate_base: 7d223ebcc8cd6101f660e036035434acf853cab3`. Pre-flight: no PR carried the commit, the commit was not on main and no PR was open on the repository, so the normal gate applied. The build's load fields: `load_threshold=15`, `load_waited_seconds=1801`, `load_wait_timed_out=1`, `run_start_load=46.34`, `run_max_load=48.13`, `run_mean_load=46.82`, `run_readings=3`.

**7. Single feature theme: PASS**

Both files are one change to the MPR spool consumer: what it does when a ruling bead has been deleted and `bd` answers about its children instead, plus tests.

## Notes

- **Merging does not put this into service.** The worker runs an installed copy under `~/.local/share/hold-court/mpr/`, which at gate time still matched `origin/main`. `consumer.py` is the only installed file this change touches. `adapters/mpr/install_local.py` also writes units and config under the caller's `HOME`, so it must not be run from an agent session, whose `HOME` is not the operator's.
- **New dependency on a `bd` flag.** The consumer now reads with `bd show --include-comments`. The worker's configured `bd` (`~/.local/bin/bd`, 1.4.0) has the flag.
- **One more trigger for a one-way step.** Archiving is irreversible in normal operation. `bd`'s "ambiguous issue ID" line now starts it too, when every listed id is a descendant of the ruling. The match depends on the wording of `bd` 1.4.0; if the wording changes, the job fails and is retried instead of being archived.
- **The archive protocol number is unchanged** (`ARCHIVE_PROTOCOL = 2`), so the city's `packs/hq-retention` gate reads it as before.
- **The review did not probe server mode.** It used an embedded store; for server mode, which the city store uses, it relied on reading `bd`'s source, where the id resolver and the `show` error path are shared.
- **CI matrix.** CI also runs on macOS and in a Fedora container; this gate ran on the local Linux host only.
- **Load.** The host was busy: the build and the suite each waited out the 30-minute limit and then ran and passed.
- No waiver was used or needed.
