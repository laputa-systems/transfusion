# SUPERSEDED: stale-apps frontier comparison (retained for history)

This replay measured candidate stage4 built from a stale pre-TRF-27 `apps/` snapshot (bxsht_runner.blood 5492 B; `api_data.blood`, `libs/formats`, `libs/proc` absent), not current main at `edd3238`. Its `xsht` was `8c67e4d4...` and the rows matching the v0.0.19 baseline reflected that old binary. The current-apps replay is [../frontier/comparison.md](../frontier/comparison.md).

# Candidate frontier comparison against baseline

Candidate artifacts (stage4 built BXSH/BXSH tests):

| Artifact | sha256 | bytes |
| --- | --- | --- |
| `xsh` | `5cec3645e43eab8ba1fbbd0bc193476e897d964c5fb519023d975b01d1049bce` | 517952 |
| `xsht` | `8c67e4d42cf9f3d74f80b36015515b418e50b90143161e3b309a9e7b486144f5` | 584369 |

Baseline `apps/bxsh/compat/frontier/baseline.json` was confirmed with the qualified v0.0.19 compiler and records artifacts `7b562401...` (xsh) and `4eb869f4...` (xsht); artifact bytes differ because both compiler and app sources moved, so the comparison is on the measured outcome rows, not raw executables.

## Runs

Two complete agreeing runs of `scripts/frontier.py run` on the exact candidate artifacts, `--timeout 10 --jobs 2 --memory-mb 512`, reference dir `apps/bxsh/compat/reference/native`:

| Run | elapsed | reference | matched | refused | differ | unmatched | problems | protected | regressed | `matched_sha256` | `frontier.tsv` sha256 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| run-1 (`run-1/run.json`) | 58.937 s | 17829 | 8 | 17816 | 5 | 17821 | `[]` | 8/8 | `[]` | `042f24bd...` | `3b54357b2f710bf00b69e91592b2e4e5cc6a082b8505cfc063e18630226067dd` |
| run-2 (`run-2/run.json`) | 59.033 s | 17829 | 8 | 17816 | 5 | 17821 | `[]` | 8/8 | `[]` | `042f24bd...` | `3b54357b2f710bf00b69e91592b2e4e5cc6a082b8505cfc063e18630226067dd` |

- `run-1/run.json` sha256 `4df1e6e4b652f641d77b62a34d88e2117dafb3c93e0073899a324e235708a071`; `run-2/run.json` sha256 `281744481f6e71d9b043ba761391d9d36f869f71c0388fa9ff469420d8bcb996` (differ only in recorded output path/elapsed).
- `frontier.tsv.gz` sha256 `9471d73b2f2040a909e4469239a0b3d0aeb5a014953f0ac6fb5f0da4cac97644` identical in both runs; decompressed rows sha256 `3b54357b2f710bf00b69e91592b2e4e5cc6a082b8505cfc063e18630226067dd` (3982061 bytes) equals the baseline `rows_sha256`; `matched_sha256` `042f24bd8d2c0cd763c3340b18e4826076f70cf77c19e49f440787a066c45679` equals the baseline `matched_sha256`.
- Complete scope: 1235 files, 17829 tests, `full_scope: true`, `files_filter: []`, `limit_files: null`.
- `selftest.json`: 12/12 checks ok (matches, agreeing determinism, ratchet confirm/grow/refuse-regression/refuse-different-artifacts, baseline consistency, tampered reference/passing rejection, memory cap kill).

## First-cause distribution (identical to baseline)

| Cause | Count |
| --- | --- |
| `match` | 8 |
| `outcome/passed-to-failed` | 5 |
| `refused/check.bare-print-ident` | 11 |
| `refused/check.duplicate-name` | 5 |
| `refused/check.type-mismatch` | 18 |
| `refused/check.unknown-method` | 84 |
| `refused/check.unknown-type` | 1918 |
| `refused/check.unresolved-call` | 4 |
| `refused/check.unresolved-name` | 1303 |
| `refused/load.file-not-found` | 2675 |
| `refused/parse.unexpected-token` | 11798 |

Byte-for-byte equal to `apps/bxsh/compat/frontier/summary.json` `first_cause` (only the JSON key `reference_tests` vs `reference` differs between summary and run schemas).

## The 5 `differ` rows (same as baseline)

| Test | Reference | Candidate | Verdict | First cause | Detail |
| --- | --- | --- | --- | --- | --- |
| `showcase/tests/test-bench.xsh::test_bench` | passed | failed | differ | `outcome/passed-to-failed` | membership on incompatible values |
| `showcase/tests/test-hosts-ping.xsh::test_hosts_ping_usage` | passed | failed | differ | `outcome/passed-to-failed` | membership on incompatible values |
| `showcase/tests/test-hyperfine.xsh::test_hyperfine_usage` | passed | failed | differ | `outcome/passed-to-failed` | membership on incompatible values |
| `showcase/tests/test-perf-collapse.xsh::test_perf_collapse` | passed | failed | differ | `outcome/passed-to-failed` | membership on incompatible values |
| `showcase/tests/test-xfetch.xsh::test_xfetch_summary` | passed | failed | differ | `outcome/passed-to-failed` | membership on incompatible values |

No protected outcome was lost; no newly unexplained failure appeared.

## Protected outcomes (8/8 matched, 0 regressed)

- `tests/xsh/assertion-report-message.xsh::test_captured_integer_comparison_assertion_keeps_rendered_operands`
- `tests/xsh/assertion-report-message.xsh::test_comparison_assertion_renders_optional_message_and_operands`
- `tests/xsh/callable-map.xsh::test_empty_map_stores_typed_callable`
- `tests/xsh/full-inference-signal-iteration.xsh::test_diverging_pattern_success_does_not_supply_a_value`
- `tests/xsh/full-inference-signal-iteration.xsh::test_diverging_return_branch_keeps_its_owner`
- `tests/xsh/full-inference-signal-iteration.xsh::test_generic_iteration_keeps_diverging_pattern_value`
- `tests/xsh/generic-proc-bare-returns.xsh::generic_proc_bare_returns_preserve_unit`
- `tests/xsh/stdlib/cpu.xsh::test_cpu_count`

## Commands

```sh
scripts/frontier.py run \
  --candidate <WT>/.work/candidate/chain/out/xsht \
  --candidate-xsh <WT>/.work/candidate/chain/out/xsh \
  --source <MAIN_CHECKOUT>/.work/xsh-ref \
  --reference-dir apps/bxsh/compat/reference/native \
  --out-dir <WT>/.work/candidate/frontier/run-N \
  --timeout 10 --jobs 2 --memory-mb 512
```

`<MAIN_CHECKOUT>/.work/xsh-ref` is the pinned Rust XSH checkout in the main checkout (not the worktree). Logs: `logs/run-1.stdout`, `logs/run-1.stderr`, `logs/run-2.stdout`, `logs/run-2.stderr`.
