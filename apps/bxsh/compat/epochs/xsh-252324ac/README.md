# Semantic epoch `xsh-252324ac` — census, differential and provisional baseline (R2/R3)

Status: **candidate epoch** (2027-01-01). The counts below are macOS arm64, whose baseline is provisional;
Linux x86-64 has its [own records](linux-x86_64/README.md). Frozen XSH
commit `252324ac82cfd54fd9cb2679bb10d8d9f5088dab` (master, 2027-01-01; 3,326 commits ahead of
the active epoch `xsh-6aa5a740`). This directory holds the epoch's own records; the active
epoch's records (`apps/bxsh/compat/frontier/`, `apps/bxsh/compat/reference/`) stay untouched and
independently reproducible.

## Records

| File | Content |
| --- | --- |
| `inventory/` | `scripts/target_inventory.py build` at 252324ac8 with the reference binaries: `native-tests.tsv` (19,351 test ids), `files.tsv` (13,143 tree files), `api-items.tsv`, `sweep.tsv`, `core-check.tsv`, `summary.json`. Source tree sha256 `df9e9983…` |
| `native/` | `scripts/target_native.py record` reference outcomes for all 19,351 test bodies, 1,235 test files (`*.jsonl` per root + `.root.json` + `summary.json`); reference binaries xsh `1456f869…`, xsht `f3d721cc…`, helper `a05c6991…` (built from the epoch commit with the pinned `nightly-2026-11-09` toolchain, `RUSTC_WRAPPER=""`, macOS arm64) |
| `differential.tsv` | One row per test id in either epoch: `test_id`, `class` (`unchanged` / `changed-verdict` / `added` / `removed`), `old_outcome`, `new_outcome` (19,377 rows) |
| `candidate-baseline.json` | Provisional protected set for the epoch (13,306 ids inherited unchanged), in the `transfusion.compat.frontier-baseline/v1` schema, `state: provisional-awaiting-two-agreeing-complete-candidate-runs` |

## Denominator

- old epoch `xsh-6aa5a740`: **17,829** native test bodies (1,235 files).
- new epoch `xsh-252324ac`: **19,351** native test bodies (same 1,235-file universe; files
  added/removed by the XSH tree). Reference outcomes: 19,351 recorded
  (`passed` / `skipped` / `failed` / `timed_out`, dispositions in `native/summary.json`).

## Differential (new vs old; attribution classes)

| Class | Count | Where / why (observed) |
| --- | ---: | --- |
| unchanged | 17,770 | same id, same reference outcome |
| added | 1,548 | new tests in 252324ac8: 1,389 passed, 107 skipped, 52 failed — concentrated in `tests/xsh` (+752), `tests/xsh/stdlib` (+353), `core/tests` (+271), `dev/tests` (+101), `formal/tests/scripts` (+54), `bench/codemode` (+15), `showcase` (+2) |
| removed | 26 | 12 `core/tests` (fdu browser/scan family + release/verify + deadline/signal hooks), 8 `tests/xsh`, 6 `dev/tests` — tests deleted or renamed upstream (superseded ids) |
| changed-verdict | 33 | reference outcome differs between the same id in the two commits: 24 became `passed` (11 failed→passed, 8 skipped→passed, 6 timed_out→passed: tail/fdu/uu/chgrp/traceroute fixes), 6 became `failed` (2 were passed→failed: `test_install_preserves_timestamps_from_before_source_read`, `test_uu_stat_printf_atime_ctime_mtime_precision`; 4 unix process-group/reap tests), 1 passed→skipped (`test_traceroute_icmp_socket_choice_is_honored`), 1 timed_out→failed, 1 passed→skipped (`test_check_annotate_uses_xsht_config_line_width` in `dev/tests`), 2 skipped→passed |

Every class is explicit in `differential.tsv`; no difference is unattributed: `added`/`removed`
are tree changes between the two XSH commits; `changed-verdict` are the XSH suite's own
verdict changes at the same id (visible in the reference record, not in BXSH).

## Protected baseline (provisional)

Of the active epoch's 13,332 protected ids: **13,306** are unchanged in the new census and
reference outcomes (12,061 passed, 1,232 skipped, 13 failed) → `candidate-baseline.json`;
**18 removed** and **8 changed-verdict** are dropped from the inherited set and listed in
`differential.tsv` (removed/changed-verdict classes).

This is **provisional**: adoption (state → active epoch) requires
1. two agreeing complete strict-v2 **BXSH** runs against `xsh-252324ac` with this baseline
   (`--baseline candidate-baseline.json --memory-mb 4096`), confirming the inherited 13,306 and
   yielding the new epoch's candidate outcomes, and
2. a reviewed `xsh-retarget` change of `pins.json` target / ZXSH semantic target alignment
   (`zxsh_semantic_target` stays `6aa5a740…` until ZXSH is re-aligned), and the old epoch kept
   reproducible as its own regression suite.

Until then the active epoch is still `xsh-6aa5a740` (13,332 baseline) and `epochs.json` records
this epoch as `candidate-baseline-recorded`.
