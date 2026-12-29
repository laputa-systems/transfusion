# Promotion-frontier sweeps 43–44 + run c on main 1791c4bd (t300/m8192 jobs 4, 1791c4bd binaries) — not usable as the pair

Date: 2026-12-29 08:46:48–09:33Z (runs a, b), 09:33:31–10:25Z (run c). Binaries `xsh 5fe75b42…`
4,828,160 B / `xsht 6c736b29…` 5,456,881 B (identity `23bbda29…`). All complete full-scope,
1,235 files / 17,829 tests, problems `[]`. Baseline 12,113 (protection 10,894 passed / 1,206
skipped / 13 failed), baseline sha `41931c3a…`.

| run | matched | matched_sha256 | passed | skipped | failed | refused | differ | te | elapsed s | protected |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---|
| a | **12,113** | `e2de74ac…` | 10,894 | 1,206 | 13 | 103 | 5,613 | 31 | 2,765 | 12,113/12,113 reg [] — **equals baseline; valid frontier run #1** |
| b | 12,114 | `ad5eeb90…` | 10,895 | 1,206 | 13 | 103 | 5,612 | 31 | 2,765 | 12,113/12,113 reg [] — not equal (one non-protected extra match) |
| c | 12,112 | `67f8aa3a…` | 10,893 | 1,206 | 13 | 103 | 5,614 | 31 | 3,099 | 12,113/12,113 reg `[test-uu-sort-3::test_uu_sort_sigpipe_panic]` (timeout under load ~26; passes solo) |

Why not usable as the gate pair: the strict `build_frontier_record` needs the runs' matched
outcome counts to equal the baseline protection exactly. Run a qualifies; b differs by one
non-protected row (`tests/xsh/within.xsh::test_within_nearest_deadline_wins` matched in b; it is
`differ outcome/passed-to-failed` in a — the same nested-`within` timing flake as in pair
41–42), and c had a load-induced timeout of the protected `test-uu-sort-3` sigpipe row (host
load rose to ~26 after the window ended at 09:40Z; the row passes solo at t400/m8192 — see
`receipts/frontier/landing-gate/main-3d63db1a.json` — so it is a load-world timeout, not a
candidate change).

Next: fix the nested-`within` nearest-deadline race (lane `within-nested-deadline`: `within 30s
{ within 50ms { time.sleep(30s) } ; timed_out(inner) }` must deterministically give
`outer == Ok(true)`; `time.sleep` slices do not observe `within_deadlines`, and only the
innermost deadline is checked rather than the nearest), then ratchet to 12,114 (the row becomes
a reliable match) and sweep twice in a quiet window for the TRF-41 gate.
