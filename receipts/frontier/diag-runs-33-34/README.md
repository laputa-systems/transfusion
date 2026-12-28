# Confirming strict-v2 pair 33–34 (main 6b7ec94a) — not ratcheted: 11,990 vs 11,991 matched; test-tail large-file hit the 4096 MiB cap in both runs

Date: 2026-12-28 20:11:07–21:35:41Z. Main `6b7ec94a` (both Tier A lanes landed; binaries
`xsh 5b49c962…` 4,828,128 B / `xsht ea8a7236…` 5,456,849 B, identity `23bbda29…`). Both runs
complete full-scope, 1,235 files / 17,829 tests, `--jobs 4 --timeout 300 --memory-mb 4096` in
parallel on a quiet box at start (load ~1→11, rose to ~20 near the end when other repos
resumed), problems `[]`, elapsed 4,796 s / 4,764 s.

| run | matched | matched_sha256 | passed | skipped | failed | refused | differ | timeouts_excluded |
|---|---:|---|---:|---:|---:|---:|---:|---:|
| 33 (a) | 11,990 | `0a77258cb7faf2…` | 10,772 | 1,205 | 13 | 103 | 5,736 | 45 |
| 34 (b) | 11,991 | `9b6397be7c81c8…` | 10,773 | 1,205 | 13 | 103 | 5,735 | 44 |

+1,097 / +1,098 over the 10,893 baseline; **refused 243 → 103** (the tier-a-status-kind run env
assignment fix), `gnu-od` big-`w` and the syslog-limit rows and `dd` FIFO all match in both runs
now (t300 avoided the watchdog).

Protected baseline 10,893: both runs `in_scope 10893`, `matched 10892`, **regressed
`core/tests/test-tail.xsh::test_tail_last_lines_of_a_large_file_seek_backward_across_chunks`**
(`error/memory-limit`: memory cap exceeded at 4096 MiB in both). Solo recheck of
`core/tests/test-tail.xsh` `--jobs 1 --timeout 400 --memory-mb 8192` on the same binaries:
32/32 protected matched, `regressed: []`. That row is on the performance-debt list (measured
solo peak RSS 3,966,337,024 B = 3.69 GiB, only 10% under the 4096 MiB cap), so it flips under
allocator overhead/load at `--memory-mb 4096`.

## Row-level differences between the two runs (3 rows; 1 affects the matched set)

| test id | run 33 (a) | run 34 (b) |
|---|---|---|
| `dev/tests/test-gates.xsh::test_frontend_scenario_and_owner_are_explicit` | differ `timeout/candidate` (watchdog expired at 300 s) | match |
| `tests/xsh/system-report.xsh::test_system_report_device_classes_keep_sound_and_input_without_drm` | match | differ `outcome/passed-to-failed`: `fs-tempdir: …/work/tmp/xsh-fsroot-23576-1: File exists (os error 17)` |
| `tests/xsh/system-report.xsh::test_system_report_process_cgroup_requires_one_absolute_v2_path` | differ `outcome/passed-to-failed`: `fs-tempdir: …/work/tmp/xsh-fsroot-37714-1: File exists (os error 17)` | match |

Two distinct candidate flakes surfaced (both non-protected):
1. `fs.tempdir` (`xsh-fsroot-<pid>-<n>`) can collide and fail with `EEXIST` under parallel
   jobs — a tempdir naming/creation race worth a lane.
2. `test-gates` scenario can exceed a 300 s watchdog under load.

## Consequence

`frontier.py ratchet` refuses (counts differ by one flaky row; protected `regressed` non-empty).
The strict-v2 baseline stays **10,893**. Next confirming pair should be run
`--timeout 300 --memory-mb 8192` (covers `test-tail` 3.69 GiB and the stdlib-port rows 3.34 GiB
with headroom; the two memory-debt rows are the only ones >1.6 GiB) on a quiet box after the
two flakes are fixed or accepted.
