# SUPERSEDED: edd3238-apps candidate frontier comparison (retained for history)

This replay supersedes the stale-apps replay retained under `../frontier-stale-apps/` (which
measured candidate stage4 `xsht` `8c67e4d4...` built from a pre-TRF-27 apps snapshot). Here the
candidate stage4 built current main apps/libs from `origin/main` `edd3238b26a076a353a463d41df2b535c0707299`
(120 files: `apps/bxsh`, `apps/bxsht`, `libs/*`; source digests in `../apps-refreshed/`).

Candidate artifacts, pinned at 2026-12-25T16:27:40Z (`../apps-refreshed/binary-digests.txt`):

| Artifact | sha256 | bytes |
| --- | --- | --- |
| `out/xsh` | `5cec3645e43eab8ba1fbbd0bc193476e897d964c5fb519023d975b01d1049bce` | 517952 |
| `out/xsht` | `9a020d08ab37ed1f29edcc03a7f9b3c9fd51e8e3310b9d386cf962c658c76ef1` | 832241 |

`xsht` is current main's program (includes TRF-27 xsht check/test/api discovery and its known
PR #20 `--exact-id` regression: modules outside `tests/` are refused with `refused/diagnostic`).
`xsh` is byte-identical to the pre-refresh candidate build.

Baseline `apps/bxsh/compat/frontier/baseline.json` was confirmed with the qualified v0.0.19
compiler and records artifacts `7b562401...` (xsh) and `4eb869f4...` (xsht). This replay does
**not** ratchet or claim baseline equality: `rows_sha256` and `first_cause` differ from the
baseline because of the xsht regression described below; only the 8 protected outcomes still
match.

## Runs

Two complete agreeing runs of `scripts/frontier.py run` on the exact refreshed artifacts,
`--timeout 10 --jobs 2 --memory-mb 512`, `--baseline apps/bxsh/compat/frontier/baseline.json`,
reference dir `apps/bxsh/compat/reference/native`:

| Run | elapsed | reference | matched | refused | differ | unmatched | problems | protected | regressed | `rows` sha256 | rows bytes | `frontier.tsv.gz` sha256 | run.json sha256 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| run-1 (`run-1/run.json`) | 1312.006 s | 17829 | 8 | 17821 | 0 | 17821 | `[]` | 8/8 | `[]` | `425003272f31537e174dbf433d255d26b48d90365d01f374b3ab1e422ccb8612` | 4482386 | `7a04c4d72ec0cbdb4d9d0acdafac45650416c41963e9f5422b11540a73882231` | `9e0e7c3be7acfd187ec5c34f1ae72eb8b12c63f942a09969bb758d72e9d870ee` |
| run-2 (`run-2/run.json`) | 1147.535 s | 17829 | 8 | 17821 | 0 | 17821 | `[]` | 8/8 | `[]` | `425003272f31537e174dbf433d255d26b48d90365d01f374b3ab1e422ccb8612` | 4482386 | `7a04c4d72ec0cbdb4d9d0acdafac45650416c41963e9f5422b11540a73882231` | `0bfeb2f09c43f0f8c718db378b49515fd7a991a32a6902982ae8a7e6d57f3240` |

- Both runs are complete (`files: 1235`, `tests: 17829`, `full_scope: true`, `files_filter: []`, `limit_files: null`) and agree row-for-row: identical `rows` sha256 `42500327...` and identical `frontier.tsv.gz` sha256 `7a04c4d7...`. `run.json` differs only in `elapsed_seconds` and `out`.
- `matched_sha256` is `042f24bd8d2c0cd763c3340b18e4826076f70cf77c19e49f440787a066c45679`, equal to the baseline only because the same 8 protected tests pass; it is not baseline row equality.
- `frontier/selftest.json`: 12/12 checks ok (same script controls: matches, agreeing determinism, ratchet confirm/grow/refuse-regression/refuse-different-artifacts, baseline consistency, tampered reference/passing rejection, memory-cap kill).

## First-cause distribution (current main apps, with PR #20 regression)

| Cause | Count |
| --- | --- |
| `match` | 8 |
| `refused/check.bare-print-ident` | 11 |
| `refused/check.duplicate-name` | 5 |
| `refused/check.type-mismatch` | 18 |
| `refused/check.unknown-method` | 81 |
| `refused/check.unknown-type` | 949 |
| `refused/check.unresolved-call` | 4 |
| `refused/check.unresolved-name` | 1118 |
| `refused/diagnostic` | 11797 |
| `refused/load.file-not-found` | 33 |
| `refused/parse.unexpected-token` | 3805 |

Comparison with the stale-apps run and baseline summary:

| Cause | Baseline / stale apps | Refreshed current apps |
| --- | --- | --- |
| `match` | 8 | 8 |
| `outcome/passed-to-failed` (`differ`) | 5 | 0 |
| `refused/diagnostic` | 0 | 11797 |
| `refused/parse.unexpected-token` | 11798 | 3805 |
| `refused/load.file-not-found` | 2675 | 33 |
| `refused/check.unresolved-name` | 1303 | 1118 |
| `refused/check.unknown-type` | 1918 | 949 |
| `refused/check.unknown-method` | 84 | 81 |
| `refused/check.type-mismatch` | 18 | 18 |
| `refused/check.bare-print-ident` | 11 | 11 |
| `refused/check.duplicate-name` | 5 | 5 |
| `refused/check.unresolved-call` | 4 | 4 |

The 5 `showcase/tests` `outcome/passed-to-failed` `differ` rows of the baseline are gone;
17,821 tests are refused, dominated by 11,797 `refused/diagnostic` from current main xsht's
`--exact-id` discovery regression on modules outside `tests/` (the xsht-test lane is fixing it
in parallel). This is not a candidate compiler regression and must not be ratcheted; rerun after
the xsht fix lands to confirm a clean baseline. The increased wall time (1312 s / 1148 s vs
59 s stale) is the cost of invoking every non-file-level test individually under that
regression (`--jobs 2` kept throughout).

## Protected outcomes (8/8 matched, 0 regressed)

Same 8 protected ids as baseline, all `passed` in both runs (the first 7 under `tests/` plus cpu):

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
python3 scripts/frontier.py run \
  --candidate <WT>/.work/candidate/chain/out/xsht \
  --candidate-xsh <WT>/.work/candidate/chain/out/xsh \
  --source <MAIN_CHECKOUT>/.work/xsh-ref \
  --reference-dir apps/bxsh/compat/reference/native \
  --baseline apps/bxsh/compat/frontier/baseline.json \
  --out-dir <WT>/.work/candidate/frontier-refreshed/run-N \
  --timeout 10 --jobs 2 --memory-mb 512
```

Logs: `logs/run-1.stdout`, `logs/run-1.stderr`, `logs/run-2.stdout`, `logs/run-2.stderr`.
No historical receipt under `receipts/frontier/` was modified and the baseline was not ratcheted.
