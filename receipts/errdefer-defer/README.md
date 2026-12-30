# Lane errdefer-defer — `errdefer`/`defer` cleanup semantics and `with` release failures

Branch `lane/errdefer-defer` from `origin/main` `9bc499bcb48c61165b8cfe5236262b8864ba3535`.
Toolchain: Blood v0.0.25 sealed dev-build identity `23bbda29cabbb774133e1eae8dc5eb7200ef6efbce6c4a430de88f5794247ca0`
(SDKROOT Xcode 27.2 MacOSX SDK).

## Sub-cause table

| Sub-cause | Evidence rows | Fix |
| --- | --- | --- |
| `errdefer` unimplemented; lowering emitted unsupported `resource.errdefer` | errdefer 1 row direct, most errdefer rows | Defer/errdefer nodes share the lexical cleanup registry; error exits run both in LIFO order, normal exits skip `errdefer` |
| Failing cleanup aborted remaining actions and had no primary/secondary disposition | defer-blocks failure rows, errdefer failing-primary/cleanup-override rows | Cleanup actions compile with try wrappers and a failure slot; first failure surfaces on a clean exit, later failures report `cleanup error [kind]: message`; error exits preserve primary and report secondary |
| `with` released only on the linear body path; release failure was lost | with-resource 10 rows | `with` bindings use zero-initialized slots and a scope try handler; releases run on body success, body error, init failure, return, break/continue, exit and within timeout; release Err becomes the scope Err or secondary cleanup error |
| Cleanup on top-level script failure/exit, `return Err`, plain `run` tail | errdefer status/exit/some-failure rows, defer-blocks top-level rows | Root/function try handlers with counted defer registration, return-value error branch, exit status-dependent cleanup, final Int status |
| Checker gaps for defer/errdefer and `with` | pure/with/defer-capture/effect rows | `check.pure-defer`, `check.pure-effect` for `with`, `check.with-resource`, `check.module-top-level`, mutable vs immutable defer captures, defer writes drop narrowing at scope exit, loop control inside loops declared within a defer block, Path/Fs method effect scanning |
| Formatter `with` layout | with-resource 1 row | Not fixed (gap) |
| Foreign lock release failure isolation | with-resource 3 rows | Not fixed (gap: candidate par-map uses caller evaluator lock table) |

## Verification

Targeted frontier (three files, `--baseline` main protected baseline):

```sh
cd <WT> && env HOME="$PWD/.work/home" TMPDIR="$PWD/.work/tmp" BLOOD_COLOR=never \
  python3 /Users/josh/repos/laputa-systems/transfusion/scripts/frontier.py run \
    --candidate "$PWD/.work/chain/out/xsht" --candidate-xsh "$PWD/.work/chain/out/xsh" \
    --source /Users/josh/repos/laputa-systems/transfusion/.work/xsh-ref \
    --baseline /Users/josh/repos/laputa-systems/transfusion/apps/bxsh/compat/frontier/baseline.json \
    --file tests/xsh/errdefer.xsh --file tests/xsh/defer-blocks.xsh --file tests/xsh/with-resource.xsh \
    --jobs 1 --timeout 300 --memory-mb 8192 --out-dir "$PWD/.work/tmp/targeted"
```

Result: `matched 49`, `differ 12`, `reference 61`, `problems: []`,
`protected: {count: 12958, in_scope: 19, matched: 19, regressed: []}`.

| File | Rows | Before match (run-48) | After match | Protected |
| --- | ---: | ---: | ---: | --- |
| `tests/xsh/errdefer.xsh` | 21 | 2 | 15 | 2/2 |
| `tests/xsh/defer-blocks.xsh` | 20 | 7 | 18 | 7/7 |
| `tests/xsh/with-resource.xsh` | 20 | 10 | 16 | 10/10 |

Oracles (candidate-dir `<WT>/.work/chain/out`, reference-dir `<MAIN>/.work/ref`):
s1 `7/7 match`, x12a `2/2 match`, argv `12/12 match`, all `problems: []`, `pass: true`.

Build/check/tests:
- `apps/build`: store HIT identity `23bbda29cabbb774133e1eae8dc5eb7200ef6efbce6c4a430de88f5794247ca0`.
- `stage4 --json check`: `ok: true`, `diagnostics: []`.
- `stage4 --json test bxsh`: `executed 434, passed 434, failed 0` (one earlier full run had an isolated `runtime_fs_prims_mounts_statvfs_data_ranges` host-fs flake that passed alone and on the final full run).
- New regression tests: `apps/bxsh/tests/defer_cleanup_tests.blood`; updated obsolete
  fail-closed/runtime-std3 expectations that asserted `errdefer` was unsupported.

Standards gate: `~/usr/bin/standards select --base 9bc499bc` listed `executable-contracts` and
`typed-values`. Behavior is pinned in executable Blood tests; no new prose contract or new closed-set
string decision was introduced beyond existing module/error-kind conventions.

Remaining 12 differing rows:
- `errdefer` (6): `test_consumer_failure_does_not_become_a_producer_error`,
  `test_delegated_producer_failure_cleans_inner_before_outer`,
  `test_errdefer_follows_the_status_of_an_exit`, `test_errdefer_runs_for_a_runtime_failure`,
  `test_errdefer_runs_on_cancellation`, `test_errdefer_runs_when_the_function_returns_an_err`.
- `defer-blocks` (2): `test_defer_blocks_at_the_top_level_run_however_the_script_fails` (runtime trap case),
  `test_defer_blocks_at_the_top_level_run_when_cli_main_fails`.
- `with-resource` (4): `test_with_body_failure_wins_over_a_release_failure`,
  `test_with_formats_on_one_line_or_one_binding_to_a_line`,
  `test_with_release_failure_after_a_finished_body_is_the_scope_failure`,
  `test_with_releases_the_rest_when_one_release_fails`.

## Gaps

- `with` formatter row (`test_with_formats_on_one_line_or_one_binding_to_a_line`).
- Foreign-evaluator lock rows (`test_with_body_failure_wins_over_a_release_failure`, `test_with_release_failure_after_a_finished_body_is_the_scope_failure`, `test_with_releases_the_rest_when_one_release_fails`).
- Stream producer error/consumer unwinding rows (`test_consumer_failure_does_not_become_a_producer_error`, `test_delegated_producer_failure_cleans_inner_before_outer`), runtime trap cleanup (`test_errdefer_runs_for_a_runtime_failure`, runtime index case of top-level defer test), cancellation row, cross-frame `exit` cleanup (`test_errdefer_follows_the_status_of_an_exit`), cli-main top-level cleanup (`test_defer_blocks_at_the_top_level_run_when_cli_main_fails`), conditional return-Err tail row.
