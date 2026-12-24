# Release gate: hc-j4knk

**Verdict:** **PASS**

- **Deploy bead:** hc-j4knk
- **Work bead:** hc-hzv8j, two non-blocking items from the review of hc-akyov: pin the archive fallback for jobs written before `last_status` existed, and never take another bead's answer for a ruling
- **Review chain:** hc-k8uy2 (single pass, `verdict: pass` on this exact commit)
- **Reviewed / deploy commit:** `ac99f3386b121902885b567e0b5c669239afc6a3`
- **Deploy branch:** `deploy/hc-j4knk-gate`, cut at exactly that commit. `builder/hc-hzv8j` is provenance only: the gate never pushes to it.
- **Base:** `origin/main` @ `079d093ea16fa2bb9ec2c46719c45986e2369626`, fetched at gate time and again before the branch was cut. It is a strict ancestor of the reviewed commit, so this is a pure fast-forward.
- **Diff:** 2 files, +185/-13 (`adapters/mpr/consumer.py` +29/-9, `adapters/mpr/test_consumer.py` +156/-4). This record is a third file, added by the commit after the reviewed one.
- **Commits in range:** `6f11154` (test, acceptance), `8306e4a` (test, red), `215e01a` (feat, green), `9478c77` (docs), `ac99f33` (test, added by the reviewer)
- **Ancestry/citation scope:** `hc-j4knk, hc-hzv8j`. All five commits cite the work bead hc-hzv8j and none cites hc-j4knk, so the check refused at first (rc 21). It was widened with that one id, confirmed to belong: it is this bead's `build_bead`, the review bead hc-k8uy2 names it as the build bead, and this bead carries its title. Re-run: rc 0, no stack PR.

Provenance of the evidence: the format, build, vet, lint and test results below are fresh runs by this gate on the merge of the reviewed commit onto current `origin/main` (scratch merge `48b567849f6c`, tree `da95bf5eb603`, equal to the reviewed commit's own tree). The review verdict and the security review come from hc-k8uy2 and were not redone here. The deliberate breakage of the code under criterion 2 is this gate's own.

## Criteria

**1. Review PASS present: PASS**

hc-k8uy2 is closed with reason `pass`. Its verdict is `verdict: pass`, with `deploy_bead: hc-j4knk` and `deploy_commit: ac99f3386b121902885b567e0b5c669239afc6a3`, equal to this bead's `gc.deploy_commit`. It is a single-pass review (the gemini second pass is disabled). The reviewed commit is the builder's head `9478c77` plus one test commit of the reviewer's; this gate re-checked that with `reviewer-added-tests.sh check` (`reviewer-tests files=adapters/mpr/test_consumer.py`, rc 0).

**2. Acceptance criteria met: PASS**

The acceptance is the exit contract of hc-hzv8j.

- **The fallback for jobs without `last_status` is pinned.** A job with a close entry and no `last_error` keeps `result.json`; with `last_error` it publishes `needs_decision`; a job closed without a `close_reason` turns `executed` into `needs_decision` (pinned as it is, by the validator's decision). Tests: `test_legacy_job_with_a_close_entry_keeps_its_result`, `test_legacy_job_whose_result_was_lost_to_a_failed_pass_needs_a_decision`, `test_legacy_job_closed_without_a_reason_needs_a_decision`.
- **An answer about another bead is never synced as the ruling.** `sync_job()` compares the returned `id` with the one it asked for. A child answer `<id>.N` archives the job; any other mismatch fails the pass and is retried. Tests: `test_child_of_a_deleted_open_ruling_is_not_synced_as_the_ruling`, `test_child_of_a_deleted_finished_ruling_is_not_synced_over_its_outcome`, `test_a_child_answer_archives_the_ruling_and_keeps_its_finished_result`, `test_an_answer_about_a_bead_that_is_no_child_is_neither_synced_nor_archived`.
- **A never-routed job answered by a child still gets its bead created under its own id before the sling.** Test: `test_child_does_not_stand_in_for_a_ruling_that_was_never_routed`. The other branch (the create had landed, so it is slung and not repeated): `test_a_create_that_landed_without_an_answer_is_slung_and_not_repeated`.
- **Otherwise unchanged.** All 32 consumer tests pass, among them the 23 already on main (three helpers they share changed; no existing test body did). The CI legs on the PR are the part this record cannot show.

This gate also broke the legacy fallback and the routed-path id comparison on a copy of the merged adapter and ran the 32 consumer tests (the never-routed path is covered by its tests and by the red commit, not by a break of this gate's own). Forcing the legacy "closed" flag off, making the legacy `needs_decision` publish a no-op, and treating a job with no close entry as closed each failed exactly the one test that pins it. Removing the id comparison on the routed path gave 6 failures, all on child or non-child answers. At the red commit `8306e4a` (`consumer.py` as on main) the consumer tests show 7 failures, all on such answers.

**3. Tests pass: PASS**

- **Environment:** the suite ran in the scratch merge, detached, behind the load gate and `isolated-test-run.sh` (mode `PASS-THROUGH`: hold-court is not on the isolate list), with no `BD_`, `BEADS_`, `GC_` or `DOLT_` name in its environment. Disk floor ok (802.2 GiB free, floor 40). Host toolchain: Go 1.26.6, Python 3.14.10. `GATE_RUN_EXIT rc=0 state=complete`; `test-race`, `test-adapters` and the verbose adapter run each rc 0. No tracked file changed (only the ignored `hold-court` binary and `__pycache__` appeared).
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
- **Python adapters:** 51 PASS, 0 FAIL, 0 SKIP (32 `test_consumer`, 18 `test_export`, 1 `test_install`); `Ran 51 tests ... OK` in both runs.
- **diff_tests_executed (Python).** The tool is Go-only, so this was read from the syntax tree of `test_consumer.py`: the diff adds 9 test methods and 3 helpers, changes 3 helpers (`setUp`, `fake_run`, `finish_then_delete`), removes none and changes no existing test body. Each of the 9 is `ok` by name (`test_consumer.ConsumerTests`):
  - `test_legacy_job_with_a_close_entry_keeps_its_result` PASS
  - `test_legacy_job_whose_result_was_lost_to_a_failed_pass_needs_a_decision` PASS
  - `test_legacy_job_closed_without_a_reason_needs_a_decision` PASS
  - `test_child_of_a_deleted_open_ruling_is_not_synced_as_the_ruling` PASS
  - `test_child_of_a_deleted_finished_ruling_is_not_synced_over_its_outcome` PASS
  - `test_child_does_not_stand_in_for_a_ruling_that_was_never_routed` PASS
  - `test_a_child_answer_archives_the_ruling_and_keeps_its_finished_result` PASS
  - `test_an_answer_about_a_bead_that_is_no_child_is_neither_synced_nor_archived` PASS
  - `test_a_create_that_landed_without_an_answer_is_slung_and_not_repeated` PASS
- **waiver_ref:** none
- **test_log_dir:** `/var/tmp/gc-heavy-gate/runs/hc-j4knk.c3/proof/suite`. Full suite output retained: 256 lines; `suite-output.log`; SHA256 `54affb51693bb02f18d2ee67a08d523198b1b87ec8761678ae2f85aa2a0cfcd1`.
- **Load fields:** `load_threshold=15`, `load_waited_seconds=1441`, `load_wait_timed_out=0`, `run_start_load=14.87`, `run_max_load=NA`, `run_mean_load=NA`, `run_readings=0`. The wait's own figures: `wait_first_load=61.35`, `wait_max_load=68.66`, `wait_mean_load=34.68`, `wait_readings=49`, `read_errors=0`.
  `LOAD_GATE_TELEMETRY v1 state=complete reason=ok mode=on mode_source=default mode_word=- dir=/var/tmp/gc-heavy-gate/runs/hc-j4knk.c3/telemetry/gate.w1-3666322 sweeps=4 gaps=0 source_errors=0 unsupported=6 bytes=13071 overhead_cpu_ms=28`
- **3a (non-diff-owned failures):** n/a, there were no failures.
- **3b (lint / policy lane):** `policy_lane:` `make lint` through `fresh-tree-run.sh`, `gate-base.sh run` and `run-pinned-lint.sh`: PASS, 0 issues. `GLT_RECORD: {"golangci_lint":{"pin":"v2.13.2","resolved":"2.13.2","mismatch":false}}`; `GATE_BASE_RECORD base=079d093ea16fa2bb9ec2c46719c45986e2369626`. Also `make fmt-check` rc 0 and `make build vet` rc 0. `drift_lane: none` (no CI step regenerates a file and fails on a difference).
- **3c (CI-config diff):** `ci_lane_run: n/a (no CI-config change in this diff)`.
- **3d:** `heavy_mode: none`.
- **3e:** `ci_required_closure: n/a (no ci-required job in .github/workflows/ci.yml)`.

**4. No open HIGH-severity findings: PASS**

hc-k8uy2 recorded no blocker and no major. Open and non-blocking: two style nits (a long docstring line in `consumer.py`; one new ruff E701 in the test file, and CI runs no Python linter) and one minor security note: the archive reason and the stderr line do not say whether the bead was found gone by the not-found line or by a child answer.

**5. Final branch is clean: PASS**

`git status --porcelain` on `deploy/hc-j4knk-gate` at the reviewed commit, before this record was committed: only this record and `.gitkeep`, an untracked file that was in this worktree before the gate began and is not part of the diff. No tracked file is modified.

**6. Merge state recorded, and the change builds on its merge base: PASS**

`merge_state: clean (origin/main@079d093ea16f)`; `merge_validation: merge result built and vetted here ('make build vet' rc 0)`; `gate_base_kind: current-tip`; `gate_base: 079d093ea16fa2bb9ec2c46719c45986e2369626`. Pre-flight: no PR carried the commit, the commit was not on main and no PR was open on the repository, so the normal gate applied. The build's load fields: `load_threshold=15`, `load_waited_seconds=1802`, `load_wait_timed_out=1`, `run_start_load=62.50`, `run_max_load=NA`, `run_mean_load=NA`, `run_readings=0`.

**7. Single feature theme: PASS**

Both files are one change to the MPR spool consumer: what it does when `bd`'s answer is not about the ruling it asked for, plus tests of the older archive fallback next to it.

## Notes

- **Merging does not put this into service.** The worker runs an installed copy under `~/.local/share/hold-court/mpr/`, which at gate time still matched `origin/main`. `consumer.py` is the only installed file this change touches. `adapters/mpr/install_local.py` also writes units and config under the caller's `HOME`, so it must not be run from an agent session, whose `HOME` is not the operator's.
- **A second trigger for a one-way step.** Archiving is irreversible in normal operation. Until now only `bd`'s not-found line started it; now a child answer for a routed ruling does too. The review checked against `bd` 1.4.0 that a failed lookup does not produce a child answer. This gate did not repeat that check.
- **Follow-up in flight.** hc-nqbgt is built and its review hc-36a0u is still open: with two or more surviving children `bd show` answers "ambiguous", which is retried forever, and a delete landing between `show` and `comments` still reads the child's comments. That bead also asks for independent coverage of the non-child branch.
- **Outside this repository.** Comments in the city's `packs/hq-retention/scripts/hq-retention.py` still say the consumer archives on the not-found line only. Its `ARCHIVE_PROTOCOL >= 2` gate is unchanged.
- **CI matrix.** CI also runs on macOS and in a Fedora container; this gate ran on the local Linux host only.
- **Load.** The host was busy: the build waited out the 30-minute limit and then ran and passed; the suite waited 24 minutes.
- No waiver was used or needed.
