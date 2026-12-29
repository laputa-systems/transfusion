# TRF-41 v0.0.25 promotion-frontier sweep attempts not usable as the gate (runs 39–40 and 39b–40b)

Goal: two complete full-scope sweeps on main `e7eeadcc` binaries (`xsh 9cf8b58e…`, `xsht 017c19e5…`)
whose matched outcome set equals the ratified 12,109 protected baseline (`baseline protection`
10,890 passed / 1,206 skipped / 13 failed) with `protected 12,109/12,109, regressed: []` — the
strict `receipts/TRF-41` `frontier` gate (`build_frontier_record`).

| attempt | launch (UTC) | settings | run a | run b | why not usable |
|---|---|---|---|---|---|
| 39–40 (`e7ee`) | 02:51:50Z | t300/m8192 jobs 6 ×2 | 12,108; protected 12,108/12,109 reg `[test-dd]` | 12,108; same | `test-dd` FIFO timeout in both (host load 15–22: other warps resumed) |
| 39b–40b (`e7ee2`) | 04:05:00Z | t600/m8192 jobs 6 ×2 | **12,110**; protected 12,109/12,109 reg [] (passed 10,891) | 12,109; protected 12,108/12,109 reg `[test-dd]` | t600 lets non-protected `tests/xsh/stdlib/regex_backtracking.xsh::test_regex_linear_patterns_keep_their_linear_engine` pass in both (it was `timeout/candidate` at t300 in runs 37–38) → matched set ≠ baseline protection; and `test-dd` timed out in b under load (a Virtualization.framework job at ~800% CPU + qemu overlapped 04:05–04:20Z) |

Conclusion: the promotion-frontier sweeps must use the same watchdog as the ratchet pair
(`--timeout 300 --memory-mb 8192 --jobs 4`) on a quiet host (pair 37–38 ran that way at 02:01Z,
load ~2, both 12,109 / 10,890 / 1,206 / 13, protected 12,109/12,109, 2,848 s). A quiet window is
required; these attempts are recorded here for evidence only and are not consumed by the gate.
