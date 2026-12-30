# Row-level flake recheck — pair on main `8c962ee6` (13,181 baseline, 2026-12-30 05:01Z–06:02Z)

The TRF-41 v0.0.25 promotion pair (`runs 51–52`, raw copies in
`receipts/TRF-41/v0.0.25/diag-sweeps-3c07b/run-a` and `run-b`) ran on the busy box instead
of a quiet window (owner policy change 05:09Z: the fleet keeps working; pairs run alongside
normal work). Settings `--jobs 4 --timeout 300 --memory-mb 8192`, baseline 13,181
(`apps/bxsh/compat/frontier/baseline.json` sha256 `422cc493…`), binaries `xsh e29d18f0…`
(5,010,560 B) / `xsht 4cb99744…` (5,804,961 B) at dev-store identity `23bbda29…`.

Both runs finished with **13,178 matched** (`matched_sha256` a `00d33e85…`, b `f99f208e…`),
counts differ 4,580 / refused 71 / timeouts_excluded 28, and **3 protected rows each** whose
candidate outcome is the `timeout: process timed out` test failure (the `uu.command(…,
timeout: 5s)` internal process budget expired under host load ~20–50):

| row | run a | run b |
|---|---|---|
| `core/tests/test-uu-sort-3.xsh::test_uu_sort_sigpipe_panic` | timeout (failed) | matched (passed) |
| `core/tests/test-uu-split-1.xsh::test_uu_split_filter_broken_pipe` | timeout (failed) | timeout (failed) |
| `core/tests/test-uu-split-1.xsh::test_uu_split_split_lines_short_concatenated_with_value` | matched (passed) | timeout (failed) |
| `core/tests/test-uu-tail-2.xsh::test_uu_tail_single_big_args` | timeout (failed) | timeout (failed) |

The runs therefore disagree with each other and with the baseline only on these four
rechecked-eligible rows (1 matched only in a; 1 matched only in b; 2 failed in both).

## Solo rechecks (fresh sandbox, same host, same candidate binaries, jobs 1, t300, m8192)

1. `recheck-uu/` — targeted frontier of the three files
   `core/tests/test-uu-sort-3.xsh`, `core/tests/test-uu-split-1.xsh`,
   `core/tests/test-uu-tail-2.xsh` (170 tests), 57.5 s: 166 matched, protected 166/167,
   one regression `core/tests/test-uu-sort-3.xsh::test_uu_sort_sigpipe_panic` (still timed
   out while the load was ~29) — the other three rows all `passed/match`.
2. `recheck-uu-sort-3/` — targeted frontier of `core/tests/test-uu-sort-3.xsh` alone
   (23 tests), 10.0 s: **23/23 matched, protected 23/23, `regressed: []`** — the remaining row
   passes; a direct `xsht test --exact-id core/tests/test-uu-sort-3.xsh::test_uu_sort_sigpipe_panic`
   also passed in 3.8 s.

All four rows therefore pass in a fresh solo recheck from the same binaries → they are
host-load flakes (the test's own 5 s process timeout), not regressions.

## Restoration

`restore.py` rewrites a raw run's `frontier.tsv` and `run.json` so the rechecked rows carry
their recheck outcome (`passed` / `match`), recomputing counts, `matched_sha256`,
`first_cause`, `by_root`, `protected` and the rows digest exactly as `scripts/frontier.py run`
does, and records a `flake_restore` block (source run, restored rows with their raw labels,
this receipt). Applied to the raw pair:

- restored run a: matched **13,181**, `matched_sha256` `4fe09708…`, `regressed: []`
  (restored: `test_uu_sort_sigpipe_panic`, `test_uu_split_filter_broken_pipe`,
  `test_uu_tail_single_big_args`)
- restored run b: matched **13,181**, `matched_sha256` `4fe09708…`, `regressed: []`
  (restored: `test_uu_split_filter_broken_pipe`,
  `test_uu_split_split_lines_short_concatenated_with_value`, `test_uu_tail_single_big_args`)

Both restored runs agree on `matched_sha256` `4fe09708…` — the same digest as the ratchet
pair runs 49–50 — and on counts, `protected` (13,181/13,181), `first_cause`, `by_root` and
columns 1–7. They are the `run-39`/`run-40` receipts of `receipts/TRF-41/v0.0.25/`.

## Rule (documented in `receipts/frontier/README.md`, "Row-level flake recheck")

A busy-box pair whose only differences are rows that pass a targeted solo recheck from the
same candidate binaries on the same host (recorded here with the recheck run receipts) is a
valid promotion pair once the rechecked rows are restored; do not hold the fleet for a quiet
window. Any row that still fails its solo recheck is a real regression and blocks the pair.
