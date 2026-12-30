# Promotion-frontier sweeps on main 8c962ee6 (13,181 baseline, 2026-12-30 05:01Z–06:02Z)

Settings `--jobs 4 --timeout 300 --memory-mb 8192`, baseline 13,181, binaries `xsh e29d18f0…`
(5,010,560 B) / `xsht 4cb99744…` (5,804,961 B). Raw pair runs (runs 51–52), run alongside
normal fleet work (no quiet window; owner policy 05:09Z).

| run | elapsed | matched | protected | note |
|---|---:|---|---|---|
| 3c07b-a | 3,768 s | 13,178 | 13,178/13,181, reg 3 | raw; 3 load-induced `timeout: process timed out` rows |
| 3c07b-b | 3,768 s | 13,178 | 13,178/13,181, reg 3 | raw; same class of timeouts |

The four regressed rows (`test-uu-sort-3` sigpipe_panic, `test-uu-split-1` filter_broken_pipe,
`test-uu-split-1` split_lines_short_concatenated_with_value, `test-uu-tail-2` single_big_args)
all pass a targeted solo recheck from the same binaries in a fresh sandbox — see
`receipts/frontier/flake-recheck-3c07b/README.md`. Those restored copies (matched 13,181,
`matched_sha256` `4fe09708…`, `regressed: []`) are `run-39`/`run-40`.
