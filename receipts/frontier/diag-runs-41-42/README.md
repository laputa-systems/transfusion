# Pair 41–42 + tiebreak run-c (main 1791c4bd, t300/m8192 jobs 4 ×2) — one non-protected flake row; a and c agree exactly at 12,113 (ratcheted)

Date: 2026-12-29 07:15:00–08:01Z (runs a=41, b=42) and 08:01:43–08:46Z (tiebreak c). Main `1791c4bd`
(pipeline-range-lazy + tail-follow-flake landed; binaries `xsh 5fe75b42…` 4,828,160 B / `xsht
6c736b29…` 5,456,881 B, identity `23bbda29…`). All three complete full-scope, 1,235 files /
17,829 tests, `--jobs 4 --timeout 300 --memory-mb 8192`, problems `[]`. Quiet box (load 3–6).

| run | matched | matched_sha256 | passed | skipped | failed | refused | differ | timeouts_excluded | elapsed s | protected |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---|
| 41 (a) | 12,113 | `e2de74ac3c928b3f…` | 10,894 | 1,206 | 13 | 103 | 5,613 | 31 | 2,779 | 12,109/12,109 reg [] |
| 42 (b) | 12,114 | `ad5eeb90a47dd683…` | 10,895 | 1,206 | 13 | 103 | 5,612 | 31 | 2,779 | 12,109/12,109 reg [] |
| c | 12,113 | `e2de74ac3c928b3f…` | 10,894 | 1,206 | 13 | 103 | 5,613 | 31 | 2,661 | 12,109/12,109 reg [] |

Runs a and b differ by exactly one non-protected row: `tests/xsh/within.xsh::test_within_nearest_deadline_wins`
— a `outcome/passed-to-failed` (`AssertionError.Failed: assertion failed: outer == Ok(true)`,
`within 30s { within 50ms { time.sleep(30s) } ; timed_out(inner) }`), b `match`. Run c agrees with
a on counts, `matched_sha256`, `by_root`, `protected`, `first_cause` and row verdicts (0 differing
rows) → ratchet from pair (41, c) to **12,113**, baseline sha `41931c3a…`.

New matches vs the 12,109 baseline (both a and c): `core/tests/test-uu-sleep.xsh::test_sleep_child_remains_alive_through_one_second_wait`
and `…_one_point_one_second_wait` (in-process `time.sleep`, tail-follow-flake), and
`tests/xsh/collections.xsh::test_eager_pipeline_range_capacity_failure_is_catchable` and
`tests/xsh/within.xsh::test_within_preserves_eager_range_order_and_endpoints`
(pipeline-range-lazy) — +4 added (10,894 = 10,890 + 4). Run b additionally matched
`test_within_nearest_deadline_wins` (+1).

Flake note: `tests/xsh/within.xsh::test_within_nearest_deadline_wins` is non-protected; it flaked
in one of three runs. Candidate for a small deterministic-deadline follow-up alongside the
scalar-deadline work (the nested `within` scope: inner 50 ms deadline inside an outer 30 s
`within`; `outer == Ok(true)` expects the inner scope to time out and the outer to continue).
