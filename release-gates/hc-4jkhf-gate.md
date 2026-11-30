# Release gate: hc-4jkhf

**Verdict:** **PASS**

- **Deploy bead:** hc-4jkhf
- **Build chain:** hc-cvolj (Hold Court feed: skip an MPR hold notice stamped `audience=mayor`, an infra stop routed away from the operator rather than a decision; TDD red `9d2cfd2` → green `60139f7`)
- **Review chain:** hc-gwq9c (verdict: pass, on this exact commit)
- **Reviewed / deploy commit:** `60139f7f07deb73c85af29a122b2ebcd1e4b3c3f`
- **Deploy branch:** `deploy/hc-4jkhf-gate`, freshly cut at exactly that commit. The builder branch `builder/hc-cvolj` named in the bead is provenance only: the gate works from the reviewed SHA and never pushes to it.
- **Base:** `origin/main` @ `2535636d4ee0bdb17d6e340abd7bc96b8027b053`, fetched at gate time and again immediately before the branch was cut. It is a strict ancestor of the reviewed commit: a pure fast-forward, zero divergence.
- **Diff:** 3 files, +47/-0 (`git diff --stat origin/main...HEAD` at the reviewed commit; this record is a fourth file, added by the commit that follows it): `adapters/mpr/README.md, adapters/mpr/export.py, adapters/mpr/test_export.py`
- **Commits in range:** `9d2cfd2` (test, red) → `60139f7` (feat, green)
- **Ancestry/citation scope:** `hc-4jkhf, hc-cvolj`. Both commits cite the build bead hc-cvolj and not hc-4jkhf, so the scope check refused at first (rc 21, the themed-deploy shape). It was widened with that one id, confirmed to belong three ways: hc-4jkhf's `build_bead=hc-cvolj`; hc-gwq9c's `build_bead=hc-cvolj` and `commit=60139f7…`; hc-cvolj's own `gc.work_commit=60139f7…`. Re-run with both ids: rc 0, no stack PR, no `.claude/**` paths.

Provenance of the evidence: the format, build, vet, lint and test results below are fresh runs by this gate on the merge of the reviewed commit onto current `origin/main` (scratch merge `cfc11a9a7b40`, tree `8cbd6a1aa0f9…`). Because `origin/main` is an ancestor of the reviewed commit, that tree is byte-identical to the reviewed commit's own tree (`8cbd6a1aa0f98c3a4fa93dc722b47da1aaf9229c`). Criterion 1, the red reproduction and the security review come from the reviewer's bead and were not redone here.

## Criteria

**1. Review PASS present — PASS**
hc-gwq9c closed with reason `pass`. Its notes record `verdict: pass`, `deploy_bead: hc-4jkhf` and `deploy_commit: 60139f7f07deb73c85af29a122b2ebcd1e4b3c3f`; its `commit` metadata is the same SHA, as is hc-4jkhf's `gc.deploy_commit`. This is a direct reviewer PASS on the exact deploy SHA. The reviewer also reproduced RED on the base exporter (2 of the 4 new tests fail there; the other 2 pass on purpose, because they guard against over-matching) and recorded a security review with no blocker, major or minor findings; this gate did not re-run either.

**2. Acceptance criteria met — PASS**
hc-cvolj's four criteria, each read at the reviewed commit and exercised by this gate's own run:
- **(1) Skip and count.** In `adapters/mpr/export.py`, `export_hold` gains, after the `FYI_CODES` check and before the head validation: `if notice.get("audience") == "mayor": return None, "routed-to-mayor"`. Only the exact value `"mayor"` is routed away; any other value, or no `audience` key, falls through unchanged. Covered by `test_infra_stop_for_the_mayor_is_not_a_decision`, `test_only_the_mayor_audience_is_routed_away` and `test_an_unstamped_infra_reason_is_still_a_decision`, each `ok` below.
- **(2) An entry exported before the stamp is resolved** by the existing "cleared or superseded" pass in `refresh()`. No new code path was added for it. Covered by `test_a_stamp_resolves_the_entry_exported_before_it`, `ok` below.
- **(3) The 4 new tests pass together with the existing 14** in `ExportTests` (18 in all; 30 across `adapters/mpr`). Fresh run, criterion 3.
- **(4) The README documents the count.** `adapters/mpr/README.md` line 79, under "Feed filtering and validation", documents the `audience: mayor` skip, the `routed-to-mayor` count in `status.json`, and the superseded resolution of an earlier entry.
- TDD order honored: `9d2cfd2` (test, red) precedes `60139f7` (feat, green). The diff changes no existing test body (0 lines removed from `test_export.py`).

**3. Tests pass — PASS**
- **Environment:** the suite ran from the scratch merge, `isolated-test-run` mode `PASS-THROUGH` (`isolated-test-run.sh` has no hold-court entry; disk floor ok: `DISK_FLOOR_OK floor_gb=40 free_gb=53.4 path=/`). Go 1.26.6, Python 3.14.10, GNU Make 4.4.1. Exit: `GATE_RUN_EXIT rc=0 state=complete`; the three parts (`go-test-race`, `test-adapters`, `test-adapters-verbose`) each rc 0, `overall_rc=0`; the scratch tree was untouched afterwards (`SUITE_TREE_AFTER paths_changed_or_untracked=0`).
- **3a (non-diff-owned failures):** n/a. 0 FAIL anywhere in either suite; nothing to attribute.
- **Go:**
  `test_cmd: GOFLAGS="-v -count=1" make test-race` (the Makefile runs `go test -race ./...`; `GOFLAGS` adds `-v` for by-name results and `-count=1` so no package is answered from the test cache; neither narrows the scope)
  `test_cmd_scope: full-suite`
  `test_counts: PASS=68 FAIL=0 SKIP=0` (top-level `--- PASS` lines, plus `--- FAIL` and `--- SKIP` counted anywhere, in `suite-output.log`), plus 14 indented sub-test `--- PASS` lines: 82 `--- PASS` lines in all, the same total the reviewer counted. 5 packages `ok` with real elapsed times (`internal/feed` 1.010s, `internal/group` 1.009s, `internal/ruling` 1.013s, `internal/server` 1.852s, `internal/store` 1.073s), `cmd/hold-court` has no test files; `(cached)` count 0; `DATA RACE` count 0; `panic` count 0.
  `diff_tests_executed: none (no diff-owned tests)`. `diff-owned-tests.py` exited 0 with an empty list (no `*_test.go` file has a hunk in this diff), and `gate-test-evidence.py` printed `GATE_TEST_EVIDENCE_RESULT ok: the diff owns no test`. An empty answer is the valid answer here: the diff changes no Go file.
- **Python:**
  `test_cmd: make test-adapters` (`python3 -m unittest discover -s adapters/mpr -p 'test_*.py'`), then the same discovery with `-v` for by-name evidence
  `test_cmd_scope: full-suite`
  `test_counts: 30 PASS, 0 FAIL, 0 SKIP` (11 `test_consumer`, 18 `test_export`, 1 `test_install`); `Ran 30 tests ... OK` in both runs, and 30 verbose lines end `... ok` with none skipped, failed or errored.
  `diff_tests_executed`: resolved by hand, because `diff-owned-tests.py` is Go-only. The diff ADDS exactly these 4 tests and removes no line from `test_export.py`, so no existing test body changed. Each is `ok` by name in the verbose output: `test_infra_stop_for_the_mayor_is_not_a_decision`, `test_only_the_mayor_audience_is_routed_away`, `test_an_unstamped_infra_reason_is_still_a_decision`, `test_a_stamp_resolves_the_entry_exported_before_it` (all `test_export.ExportTests`). `stamp_infra_stop` is a helper, not a test.
  `test_bd`: n/a (hold-court pins no bd; no `GASCITY_TEST_BD` line in the output).
- **`test_log_dir`:** `/var/tmp/gc-heavy-gate/runs/hc-4jkhf.c3/logs` (`suite-output.log`, 237 lines, kept).
- **Load fields:** `load_threshold=15`, `load_waited_seconds=1800`, `load_wait_timed_out=1`, `run_start_load=22.50`, `run_max_load=NA`, `run_mean_load=NA`, `run_readings=0` (the whole suite ran in about 3 s, shorter than one poll interval, hence NA and 0). The wait's own figures: `wait_first_load=17.93`, `wait_max_load=86.35`, `wait_mean_load=55.22`, `wait_readings=61`, `read_errors=0`. A timed-out wait is not itself a FAIL, and nothing failed, so there is no contention-shaped result to attribute.
  `LOAD_GATE_TELEMETRY v1 state=complete reason=ok mode=on mode_source=default mode_word=- dir=/var/tmp/gc-heavy-gate/runs/hc-4jkhf.c3/telemetry/gate.w1-202062 sweeps=4 gaps=0 source_errors=0 unsupported=6 bytes=12483 overhead_cpu_ms=34`
- **3b (lint / policy lane):** `make lint` via `run-pinned-lint.sh` on the scratch merge: **0 issues**, rc 0. `GLT_RECORD: {"golangci_lint":{"pin":"v2.13.2","resolved":"2.13.2","mismatch":false}}`, so the verdict comes from the binary at the Makefile's pin. The host's shared `golangci-lint` on `PATH` is v2.14.0, not the pin; the wrapper's per-pin v2.13.2 resolved first. `GATE_BASE_RECORD base=2535636d4ee0bdb17d6e340abd7bc96b8027b053`. Also: `make fmt-check` rc 0 (`FRESH_TREE_RECORD ... head=cfc11a9a7b40 tree=8cbd6a1aa0f9 modified=0 untracked=0 ignored=0`), `make build` rc 0, `git diff --check` rc 0, no drift lane (no CI step regenerates and diffs).
- **3c (CI-config diff):** `ci_lane_run: n/a (no CI-config change in this diff)`. `git diff --name-only origin/main...HEAD -- .github/` is empty. `.github/workflows/ci.yml` runs `make build`, `make vet`, `make fmt-check`, `make test-race`, `make test-adapters` and `golangci-lint-action` at `version: v2.13.2`, which is the command set run here.
- **3d / 3e:** `heavy_mode: none`; `ci_required_closure: n/a` (no ci-required aggregate in the workflow).

**4. No open HIGH-severity findings — PASS**
hc-gwq9c recorded no blocker, major or minor finding, and two non-blocking observations (see Notes). The only open bead that references this lineage is the sling convoy hc-3tlym, which is routing bookkeeping and not a finding. The other open P1 beads in the rig (hc-e2i, hc-qcm) are feature beads, not review findings against this diff.

**5. Final branch is clean — PASS**
`git status --porcelain` on `deploy/hc-4jkhf-gate` at `60139f7`, before this record was added: only `?? .gitkeep`. That file is untracked and pre-existing in this worktree (noted on every prior gate at this location); it is not a tracked-file modification and not part of this diff.

**6. Branch diverges cleanly from main — PASS**
Pre-flight (already merged?): no PR carries `60139f7`, it is not an ancestor of `origin/main`, and no PR was open for the builder branch, so the normal gate applied. `origin/main` re-fetched immediately before the branch was cut: tip `2535636d4ee0bdb17d6e340abd7bc96b8027b053`, a strict ancestor of the reviewed commit (`git merge-base --is-ancestor`), so the deploy is a pure fast-forward and needs no rebase. `merge_state: clean (origin/main@2535636d4ee0)`; `merge_validation: merge result built and vetted here` (`go build ./...` rc 0, `go vet ./...` rc 0 on the merge result); `gate_base_kind: current-tip`.

**7. Single feature theme — PASS**
All three files exist to ship the one change, skipping an MPR hold notice stamped `audience=mayor`: the guard in `adapters/mpr/export.py`, its 4 tests in `adapters/mpr/test_export.py`, and the one README sentence documenting the new count. `release-gates/hc-4jkhf-gate.md` is this gate's own process artifact, not product code. No unrelated files; the ancestry/citation scope check passed citing `hc-4jkhf, hc-cvolj`.

## Notes

- **Producer not live yet, so this is a no-op until it lands.** The producer-side change that stamps `audience` on an infra-stop hold notice (the infra-stop issues gastownhall/gascity#8058 and #8573 cited in the new code comment; MPR producer commit `715d42cec7` on the city branch `pack-author/gm-wqbubh-infra-stop-audience`, bead gm-wqbubh) was not an ancestor of the city's `main` when this gate ran (checked at gate time). Until it merges, no notice carries `audience`, and every notice takes the unchanged path. The build bead records that either merge order is safe.
- **Guard placement is not pinned by a test (reviewer observation, non-blocking).** The guard sits before the head-format and matched-run checks, as the spec asks, so a stamped notice is skipped even when its head fails those checks. The reviewer's mutant (guard moved below both checks) keeps all 18 export tests green; a stamped notice whose head matches no run would then produce a warning instead of the `routed-to-mayor` count. This is not an acceptance clause, so it is not a blocker. This gate did not repeat the mutation.
- **README style nit (reviewer observation, non-blocking).** The new README sentence writes `"audience": "mayor"`, `routed-to-mayor` and `status.json` without the code formatting that the rest of the paragraph uses for such tokens. Not changed here: the gate never edits reviewed code.
- **Lint pin.** The host's shared `golangci-lint` on `PATH` (v2.14.0) differs from the Makefile pin (v2.13.2). This gate's lint ran through `run-pinned-lint.sh`, and `GLT_RECORD` resolved the pin with `mismatch:false` (the reviewer's lint run also resolved the pin). hc-y15c (open) tracks a related tooling gap: that wrapper's isolation is a no-op for Makefiles that resolve `golangci-lint` via bare `PATH`.
- **Load wait timed out.** The host was busy: over the 1800 s wait the load readings ran from 17.93 (first) to 86.35 (max), mean 55.22 across 61 readings, so the wait ended at its cap without reaching the 15 threshold, and the suite launched at a start load of 22.50. The suite took about 3 s and passed in full, with `-count=1` and 0 cached packages, so the timeout did not weaken the evidence.
- **CI matrix.** CI also runs on macOS and in a Fedora container; this gate ran on the local Linux host only. The change is stdlib Python and touches no Go file and no platform-specific path.
- No waiver was used or needed: there were no diff-owned or non-diff-owned failures of any kind to waive.
