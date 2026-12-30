# Promotion-frontier sweeps on main 864206d4 (12,958 baseline, 2026-12-29 23:02Z – 2026-12-30 00:41Z)

Settings `--jobs 4 --timeout 300 --memory-mb 8192`, baseline 12,958 (protection 11,705 passed /
1,240 skipped / 13 failed), binaries `xsh c9665beb…` (4,877,872 B) / `xsht d0e78ff2…`
(5,565,793 B → 5,655,793 B).

| run | window | matched | protected | note |
|---|---|---:|---|---|
| a115c-b | 23:02–23:54Z (quiet) | **12,958** | 12,958/12,958 reg [] | valid (run-39) |
| a115c-a | 23:02–23:57Z | 12,957 | reg `core/tests/test-dd.xsh::test_dd_streams_output_records_to_a_fifo` (timeout) | not usable |
| a115c-c | 23:57–00:41Z (quiet hold) | **12,958** | 12,958/12,958 reg [] | valid (run-40), identical to a115c-b on counts/sha/protected/by_root/first_cause/columns 1-7 |

test-dd's FIFO watchdog is the recurring load-timeout offender (4+ occurrences across
attempts); if it recurs on quiet boxes a fix lane for the harness row is warranted.
