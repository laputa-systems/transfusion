# Promotion-frontier sweep attempts on main 1941088c binaries (12,828 baseline, 2026-12-29 ~15:17–17:53Z)

Settings: `--jobs 4 --timeout 300 --memory-mb 8192`, baseline 12,828 (protection 11,575 passed / 1,240 skipped / 13 failed), binaries `xsh d7cffb16…` (4,828,176 B) / `xsht 69d9a8ca…` (5,456,929 B).

| run | window | matched | protected | note |
|---|---|---:|---|---|
| 1941b-b | 15:17–16:04Z (quiet) | **12,828** | 12,828/12,828 reg [] | valid run (fc `error/memory-limit` 3) → `receipts/TRF-41/v0.0.25/run-39` |
| 1941b-a | 15:17–16:04Z (quiet) | 12,827 | reg `test-dd::test_dd_streams_output_records_to_a_fifo` (timeout) | not usable |
| 1941b-c | 16:04–16:54Z (shared load) | 12,828 | 12,828/12,828 reg [] | differs from b on one non-protected differ row `tests/xsh/collections.xsh::test_eager_pipeline_repeat_capacity_failure_is_catchable` (b `error/memory-limit`, c `error/unknown`) → plan refuses first-cause disagreement |
| 1941b-d | 16:57–17:53Z (shared load ~30) | 12,826 | reg `test-uu-sort-3::test_uu_sort_sigpipe_panic`, `test-uu-tail-2::test_uu_tail_single_big_args` (timeouts) | not usable |

Next: quiet-window pair (1941c) at 18:05Z; the run agreeing with 1941b-b on counts, first_cause, by_root and columns becomes the second promotion-frontier run (run-40) and the TRF-41 v0.0.25 receipts are regenerated against it.
