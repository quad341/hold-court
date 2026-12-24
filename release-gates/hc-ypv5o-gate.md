# Release gate: hc-ypv5o

**Verdict:** **PASS**

- **Deploy bead:** hc-ypv5o
- **Work bead:** gm-19t2t (city store), part 1: Hold Court's consumer handles a ruling bead the city has deleted
- **Review chain:** hc-akyov (round 1 request-changes, round 2 `verdict: pass` on this exact commit)
- **Reviewed / deploy commit:** `50ad3680bd426581f9193eb8cb9f80687a95e3c1`
- **Deploy branch:** `deploy/hc-ypv5o-gate`, cut at exactly that commit. The branch named in the bead, `herd/gm-19t2t-hc-missing-ruling`, is provenance only: the gate never pushes to it.
- **Base:** `origin/main` @ `d2db54dc7d62a72238a816867126b862c721b812`, fetched at gate time and again before the branch was cut. It is a strict ancestor of the reviewed commit, so this is a pure fast-forward.
- **Diff:** 2 files, +242/-8 (`adapters/mpr/consumer.py` +80/-8, `adapters/mpr/test_consumer.py` +162/-0). This record is a third file, added by the commit after the reviewed one.
- **Commits in range:** `e3af8e8` (test, red), `c86c4c6` (feat, green), `c883223` (test), `e399ce6` (test, red), `0ecd145` (fix, green), `50ad368` (feat)
- **Ancestry/citation scope:** `hc-ypv5o, gm-19t2t`. All six commits cite the work bead gm-19t2t and none cites hc-ypv5o, so the check refused at first (rc 21). It was widened with that one id, confirmed to belong three ways: hc-akyov names gm-19t2t as its work bead; this bead's title carries it; gm-19t2t's notes name this Hold Court half, its review bead and its branch. Re-run: rc 0, no stack PR, no cascade or id-free claim.

Provenance of the evidence: the format, build, vet, lint and test results below are fresh runs by this gate on the merge of the reviewed commit onto current `origin/main` (scratch merge `631980f0aee8`, tree `eaf3fb74d2b6`, equal to the reviewed commit's own tree). The review verdict, the red reproductions and the security review come from hc-akyov and were not redone here.

## Criteria

**1. Review PASS present: PASS**

hc-akyov is closed with reason `pass`. Its last verdict is `verdict: pass`, with `deploy_bead: hc-ypv5o` and `deploy_commit: 50ad3680bd426581f9193eb8cb9f80687a95e3c1`, equal to this bead's `gc.deploy_commit`. It is a single-pass review (the gemini second pass is disabled). Round 1, at `c883223`, asked for changes with one HIGH finding: a failed `bd` lookup was taken for a deleted bead. Round 2 reviewed all six commits and found that and the other round-1 findings fixed.

**2. Acceptance criteria met: PASS**

The acceptance for this repository is part 1 of gm-19t2t: "Hold Court's consumer must treat a missing ruling bead as archived or terminal instead of failed". Its parts 2 (a city order that prunes old beads) and 3 (a record in the city's CLAUDE.md) are city-repository work, outside this diff and not evaluated here. Each point was read at the reviewed commit and exercised by this gate's own run:

- **Archived, not failed.** `sync_job()` catches the `bd show` failure and, when `bead_missing()` says this bead is gone, calls `archive_job()`; `worker()` then skips the job. A finished result is kept as it is; a ruling never seen finished is published `needs_decision` instead of being reported as a failed handoff. Tests: `test_deleted_finished_ruling_is_archived_and_keeps_its_result`, `test_deleted_ruling_never_seen_finished_needs_a_decision`, `test_archived_job_is_not_polled_again`.
- **Only a real miss counts.** `bead_missing()` accepts only the stderr line `Issue <id> not found` for that exact id, so an outage or a failed lookup stays a failure the worker retries. Tests: `test_store_outage_is_still_a_failure_not_an_archive`, `test_failed_lookup_is_not_a_missing_bead`, `test_failed_lookup_of_a_live_ruling_recovers_on_the_next_pass`, `test_not_found_for_another_id_is_not_this_ruling_missing`.
- **No lost retry or result.** The publish comes before the `archived` mark, and a finished result that a failed pass had overwritten is published again. Tests: `test_a_publish_that_fails_leaves_the_job_unarchived_to_retry`, `test_a_finished_ruling_whose_last_pass_failed_gets_its_result_back`.
- **Right store.** `command()` passes on no `BEADS_*` variable and no `BD_DB`, so `bd` reads the city root's store. Test: `test_command_never_hands_bd_a_store_selector_from_the_caller`.

**3. Tests pass: PASS**

- **Environment:** the suite ran in the scratch merge, detached, behind the load gate and `isolated-test-run.sh` (mode `PASS-THROUGH`: hold-court is not on the isolate list), with no `BD_`, `BEADS_`, `GC_` or `DOLT_` name in its environment. `DISK_FLOOR_OK floor_gb=40 free_gb=481.6`. Host toolchain: Go 1.26.6, Python 3.14.10, Node 22.23.4, GNU Make 4.4.1. `GATE_RUN_EXIT rc=0 state=complete`; `SUITE_STEP make-check rc=0`; `SUITE_STEP adapters-verbose rc=0`. Tracked files were unchanged afterwards (only the ignored `hold-court` binary and `__pycache__`).
- **test_cmd:** `GOFLAGS="-v -count=1" make check` (the repository's `check` target: build, fmt-check, vet, test-race, lint, test-adapters), then `python3 -m unittest discover -s adapters/mpr -p 'test_*.py' -v` for one result line per test. `GOFLAGS` adds per-test lines and stops cached results; it does not narrow the scope.
- **test_cmd_scope:** full-suite
- **Go**, as `gate-test-evidence.py` printed it from the kept log:

  ```
  test_counts: PASS=68 FAIL=0 SKIP=0
    (top-level result lines, column 0, summed over the 1 logs; a test that several jobs run counts once per job; sub-tests are not counted)
  diff_tests_executed: none (no diff-owned tests)
  GATE_TEST_EVIDENCE_RESULT ok: the diff owns no test
  ```

  There are also 14 sub-test `--- PASS` lines, 82 in all, and no `--- FAIL` or `--- SKIP` at any indentation. Five packages `ok` with real elapsed times; `cmd/hold-court` has no test files; `(cached)` 0, `DATA RACE` 0, `panic` 0.
- **Python adapters:** 42 PASS, 0 FAIL, 0 SKIP (23 `test_consumer`, 18 `test_export`, 1 `test_install`); `Ran 42 tests ... OK` in both runs.
- **diff_tests_executed (Python).** The tool is Go-only, so this was resolved by hand. The diff adds 12 test methods and 5 helpers and removes no line from `test_consumer.py`, so no existing test body changed. Each of the 12 is `ok` by name (`test_consumer.ConsumerTests`):
  - `test_deleted_finished_ruling_is_archived_and_keeps_its_result` PASS
  - `test_archived_job_is_not_polled_again` PASS
  - `test_deleted_ruling_never_seen_finished_needs_a_decision` PASS
  - `test_store_outage_is_still_a_failure_not_an_archive` PASS
  - `test_not_found_for_another_id_is_not_this_ruling_missing` PASS
  - `test_failed_lookup_is_not_a_missing_bead` PASS
  - `test_failed_lookup_of_a_live_ruling_recovers_on_the_next_pass` PASS
  - `test_a_publish_that_fails_leaves_the_job_unarchived_to_retry` PASS
  - `test_a_finished_ruling_whose_last_pass_failed_gets_its_result_back` PASS
  - `test_the_archive_protocol_the_city_reads_is_declared` PASS
  - `test_command_never_hands_bd_a_store_selector_from_the_caller` PASS
  - `test_deleted_bead_of_an_unrouted_job_is_created_as_before` PASS
- **waiver_ref:** none
- **test_log_dir:** `/var/tmp/gc-heavy-gate/runs/hc-ypv5o.c3/proof/suite`. Full suite output retained: 246 lines; /var/tmp/gc-heavy-gate/runs/hc-ypv5o.c3/proof/suite/suite-output.log; SHA256 3ae1da43dcda4ba374eccfc7229842e08c5ebecda58b346cd02ddedaaeb9fff7.
- **Load fields:** `load_threshold=15`, `load_waited_seconds=1801`, `load_wait_timed_out=1`, `run_start_load=77.66`, `run_max_load=76.44`, `run_mean_load=76.44`, `run_readings=1`. The wait's own figures: `wait_first_load=56.61`, `wait_max_load=95.65`, `wait_mean_load=71.99`, `wait_readings=61`, `read_errors=0`.
  `LOAD_GATE_TELEMETRY v1 state=complete reason=ok mode=on mode_source=default mode_word=- dir=/var/tmp/gc-heavy-gate/runs/hc-ypv5o.c3/telemetry/gate.w1-220738 sweeps=44 gaps=0 source_errors=0 unsupported=6 bytes=142743 overhead_cpu_ms=469`
- **3a (non-diff-owned failures):** n/a, there were no failures.
- **3b (lint / policy lane):** `policy_lane:` `make lint` through `fresh-tree-run.sh`, `gate-base.sh run` and `run-pinned-lint.sh`: PASS, 0 issues. `GLT_RECORD: {"golangci_lint":{"pin":"v2.13.2","resolved":"2.13.2","mismatch":false}}`; `GATE_BASE_RECORD base=d2db54dc7d62a72238a816867126b862c721b812`. Also `make fmt-check` rc 0 and `make build vet` rc 0. `drift_lane: none` (no CI step regenerates a file and fails on a difference).
- **3c (CI-config diff):** `ci_lane_run: n/a (no CI-config change in this diff)`.
- **3d:** `heavy_mode: none`.
- **3e:** `ci_required_closure: n/a (no ci-required job in .github/workflows/ci.yml)`.

**4. No open HIGH-severity findings: PASS**

The round-1 HIGH finding is fixed (the `--json` arm is gone, and `test_failed_lookup_is_not_a_missing_bead` covers it). Round 2 recorded no blocker and no major. Still open and non-blocking: a naming nit (the `summaries = SUMMARIES` alias), and two points tracked in hc-hzv8j (tests for the fallback for jobs written before `last_status` existed; a deleted ruling that has a hierarchical child).

**5. Final branch is clean: PASS**

`git status --porcelain` on `deploy/hc-ypv5o-gate` at the reviewed commit, before this record was committed: only this record and `.gitkeep`, an untracked file that was in this worktree before the gate began and is not part of the diff. No tracked file is modified.

**6. Merge state recorded, and the change builds on its merge base: PASS**

`merge_state: clean (origin/main@d2db54dc7d62)`; `merge_validation: merge result built and vetted here ('make build vet' rc 0)`; `gate_base_kind: current-tip`; `gate_base: d2db54dc7d62a72238a816867126b862c721b812`. Pre-flight: no PR carried the commit or the bead and the commit was not on main, so the normal gate applied. The build's load fields: `load_threshold=15`, `load_waited_seconds=1801`, `load_wait_timed_out=1`, `run_start_load=69.91`, `run_max_load=NA`, `run_mean_load=NA`, `run_readings=0`.

**7. Single feature theme: PASS**

Both files are one change to the MPR spool consumer: what it does when a ruling's bead has been deleted. The `ARCHIVE_PROTOCOL` constant declares that behaviour to the city's retention order, and the store-selector filter keeps the new one-way archive decision from reading the wrong store.

## Notes

- **Merging does not put this into service.** The worker runs from an installed copy, so `adapters/mpr/install_local.py` has to be run on the host after the merge.
- **What installing unlocks.** Per hc-akyov, the city's retention order stops keeping old Hold Court ruling beads once the installed consumer declares `ARCHIVE_PROTOCOL >= 2`. This gate did not check the state of that order.
- **The archive is one-way.** If the city store were ever replaced by one that lacks these beads (an older restore, an empty database), the next pass would archive every job it cannot find. Finished results are kept; unfinished ones turn `needs_decision` and are not read again. Undo: remove the `archived` key from the job file.
- **CI matrix.** CI also runs on macOS and in a Fedora container; this gate ran on the local Linux host only. The change is standard-library Python and touches no Go file.
- **Load.** The host stayed busy: the build and the suite each waited out the 30-minute limit without the load reaching the threshold of 15, then ran and passed.
- No waiver was used or needed.
