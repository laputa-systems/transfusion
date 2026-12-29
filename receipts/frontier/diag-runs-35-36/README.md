# Confirming strict-v2 pair 35–36 + tiebreak run-c (main 6971e39d) — 12,092/12,093 matched, 10,893/10,893 protected, but three flaky non-protected rows kept the ratchet refused

Date: 2026-12-28 22:46:50–23:43:22Z (runs a, b) and 23:44–00:38Z (tiebreak c). Main `6971e39d`
(mem-lifecycle + fs-tempdir-race landed; binaries `xsh 61eea092…` 4,828,160 B / `xsht 9a1e0e34…`
5,456,881 B, identity `23bbda29…`). All three runs complete full-scope, 1,235 files / 17,829
tests, `--jobs 4 --timeout 300 --memory-mb 8192`, problems `[]`.

| run | matched | matched_sha256 | passed | skipped | failed | refused | differ | timeouts_excluded | elapsed s | protected |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---|
| 35 (a) | 12,092 | `f00939dd401a18a3…` | 10,873 | 1,206 | 13 | 103 | 5,634 | 37 | 3,364 | **10,893/10,893, regressed []** |
| 36 (b) | 12,092 | `f00939dd401a18a3…` | 10,873 | 1,206 | 13 | 103 | 5,634 | 36 | 3,365 | **10,893/10,893, regressed []** |
| c | 12,093 | `da48e706a59933…` | 10,874 | 1,206 | 13 | 103 | 5,633 | 37 | 3,215 | **10,893/10,893, regressed []** |

Runs a and b agree exactly on the matched set (identical `matched_sha256`) and agree on `by_root`
totals and `protected` — the ratchet nevertheless refused: `runs disagree on classification-only
failures` (one row). Run c matched one row more (a timing-flaky row) and agreed with a on the
classification-only list, so no pair among a/b/c agrees fully:

| test id (all non-protected) | run 35 (a) | run 36 (b) | tiebreak c |
|---|---|---|---|
| `core/tests/test-cp.xsh::test_cp_preserve_mode_and_nanosecond_times` | differ `failure-class-only` (`meta.atime_ns == 1400000000123456789` failed) | differ `outcome/failed-to-passed` (candidate passed) | differ `failure-class-only` (like a) |
| `core/tests/test-awk.xsh::test_awk_matrix_getline_shard_003` | differ `timeout/candidate` (300 s watchdog) | differ `error/unknown` (empty detail) | differ `timeout/candidate` (like a) |
| `tests/xsh/scalar-routes-live-contexts.xsh::test_deadline_expires_during_a_scalar_helper_loop` | differ `outcome/passed-to-failed` | differ `outcome/passed-to-failed` | **match** |

Everything else identical across a, b, c: memory-limit rows 4 (non-protected), refusal 103
(was 243 pre-status-kind), `test-tail`/`test-gnu-od`/`stdlib-port` all matched (t300/m8192).

`frontier.py ratchet` result: refused for (a,b) — classification-only disagreement (cp row);
(a,c) — matched-set disagreement (scalar-routes row); (b,c) — both. Baseline stays **10,893**.

Next: repair lanes for the three flakes (briefs in `.work/briefs/`: `cp-nanotime-flake.md`,
`awk-shard-flake.md`, `scalar-deadline-flake.md`), then a fresh pair. Run-c's headline: **the
completed labelled set is 12,092 / 17,829 = 67.82%, with all 10,893 protected outcomes matched**.
