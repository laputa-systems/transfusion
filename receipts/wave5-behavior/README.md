# Lane wave5-behavior — repair wave-5 merge behavior regressions

Branch `lane/wave5-behavior`, base `main` 6e3a1f7c, merged `origin/main` 9cb9f487
(record-types lane). Worktree `.work/wt/wave5-behavior`.

## Commits

| commit | subject |
|---|---|
| `efc0c254` | fix(bxsh): repair wave-5 behavior regressions |
| `d2577df8` | fix(bxsh): merge main record-types lane into wave5-behavior |
| `a7274e72` | fix(bxsh): keep exit unwind across epilogue helper calls |
| `e8fb7912` | fix(bxsh): keep discarded fn tail consistent with wrap cleanup |
| `83e4780f` | fix(checker): narrow facet if-let scrutinee and type unix.daemon_start |
| `2437f628` | fix(bxsh): propagate discarded match/if tails whose arms yield Result |

## What changed

- `apps/bxsh/src/evaluator.blood`
  - `OP_CALL`/`OP_CALL_VALUE_SPREAD`: destroy the callee's returned handle when
    the callee exited (`m.exited`); propagating `exit N` through layered procs
    leaked one `Result` handle per call (reported as `value store not clean`,
    exit 3 instead of the requested status).
  - `eval_fn`/`eval_fn_host`: save/restore `exit_unwind` per frame so a helper
    called from an exit-unwind epilogue (e.g. `defer release(device)` → `?`)
    doesn't re-arm the enclosing unwind and loop until the step budget
    (`step budget exceeded`).
  - Traceback capture: record frames+spans (`tb_spans`, `tb_err_h` alias) at the
    point of the error (`set_status`/`OP_FAIL`/propagated `Result`), and clear
    the alias before the test-declaration store-clean check. `x12a_nested_error_report`
    renders the call path from the captured spans and drops stale frames from
    handled errors.
  - `try_par_depths`/`try_scope_depths`: unwinding a `try` (caught error) also
    unwinds `par_bases` and the stream scope, so a handle caught in a script no
    longer leaves par-map captured-write active (`par-map-captured-write`).
  - Stream scope ownership: `OP_STREAM_SCOPE_PUSH/POP` (179/180),
    `owned_stream_owner/fid`, `pending_cancel_fids`, `drain_pending_cancels`,
    `proc_stream_cancel` at scope pop and frame unwind, so an owned process
    stream is reaped before the scope's defers run.
  - `par_guard_top_let` no longer fires during module init; `xa_run_hook_once`
    saves/restores `par_bases`.
  - `Path.executable`: symlink resolves to non-executable (lstat); fs walk uses
    non-following stat by default.
  - `xa_convert_pipe_run`: `propagate` no longer forces the zero-exit requirement
    on plain/status run forms (`run.status ... ?` and `run ...` statement/exit
    code semantics).
- `apps/bxsh/src/lower.blood`
  - Implicit `Result[Unit]` statement propagation: a `Result[Unit]` statement at
    a block tail, in branch blocks (`if`/`if let`/`match`), and at a `Result[Unit]`
    function tail propagates like `stmt?` (reference `plain_propagations` /
    `propagating_statements`): `fn_tail_discards`, `discard_tail`,
    `compound_discard`, `branch_block`; match/if tails wrap the arm value in
    `?` after compound arm discard so an `Err`-producing arm propagates.
  - `OP_FAIL` second operand: match-no-arm uses error kind `match-no-arm`;
    the fail lowering carries the kind for non-result fails.
  - `OP_STREAM_SCOPE_PUSH/POP` around blocks / for loops / while loops with
    count-slot and loop marks; stream scope pops on `exit`/`return`/`break`/`continue`.
  - Live stream pipeline stages: range stage (`code 64`) lowered for live
    sources; flat-map/live stage item context emitted in the right order.
  - Exit-unwind epilogue uses the runtime defer count slot and emits cleanup +
    with-scope releases.
- `apps/bxsh/src/lexer.blood`
  - Interpolation-aware quoted literal scan (`lex_skip_quoted_lit`,
    `lex_interp_close`) so nested `${{...}}`, `f"..."` and record literals inside
    `${...}` in a command word/interpolated string do not end the outer literal.
- `apps/bxsh/src/ir.blood`
  - `OP_STREAM_SCOPE_PUSH/POP` opcodes and verification; `OP_FAIL` operand arity
    (1 or 2) and register verification.
- `apps/bxsh/src/checker.blood`
  - `if let <pat> is Type = scrutinee` pushes the facet fact onto the scrutinee
    for the then-branch (`if let _ is Str = value` now narrows `value`).
  - `unix.daemon_start` typed `Result[Option[Status], Error]` (matching
    `xsh-registry`), removing the unchecked `Any` receiver in `mdev.xsh`.
  - `table.print` requires record stream items (`TY_ERROR` only exemption).

## Scope rows (58 = wave5-gate rows outside `check.dynamic-boundary`)

All 58 rows come from `.work/briefs/wave5-gate-frontier.tsv` (`$6 != match`
and `$7 != refused/check.dynamic-boundary`).

| row | wave5-gate outcome | cause and fix |
|---|---|---|
| `core/tests/test-fd.xsh::test_fd_executable_type_omits_symlinks` | outcome/passed-to-failed | `Path.executable` followed symlinks; symlink now reports non-executable (stat via lstat) |
| `core/tests/test-gnu-head.xsh::test_gnu_head_head_elide_tail_log` | timeout/candidate | timeout: CPU-bound applet test over a 12 GB/log input on Darwin; frontier watchdog 120s too small (test declares 20m/3600s); no code change |
| `core/tests/test-gnu-od.xsh::test_gnu_od_big_w_log` | timeout/candidate | timeout: CPU-bound applet test over a 12 GB/log input on Darwin; frontier watchdog 120s too small (test declares 20m/3600s); no code change |
| `core/tests/test-lsusb.xsh::test_lsusb_help_and_invalid_node_are_deterministic` | outcome/passed-to-failed | exit/status path leaked the callee Result handle (`value store not clean`, status 3) and the epilogue helper call re-armed `exit_unwind` in a loop (`step budget exceeded`) |
| `core/tests/test-mdev.xsh::test_mdev_reports_linux_platform_requirement` | outcome/passed-to-failed | exit/status path leaked the callee Result handle (`value store not clean`, status 3) and the epilogue helper call re-armed `exit_unwind` in a loop (`step budget exceeded`); plus `unix.daemon_start` untyped Any rejecting `mdev.xsh` at check; record types from main merge |
| `core/tests/test-rfkill.xsh::test_rfkill_invalid_command_is_rejected_before_inventory` | outcome/passed-to-failed | exit/status path leaked the callee Result handle (`value store not clean`, status 3) and the epilogue helper call re-armed `exit_unwind` in a loop (`step budget exceeded`); record types from main merge |
| `core/tests/test-sort.xsh::test_sort_buffer_size_requires_temporary_directory_when_spilling` | outcome/passed-to-failed | exit/status path leaked the callee Result handle (`value store not clean`, status 3) and the epilogue helper call re-armed `exit_unwind` in a loop (`step budget exceeded`) |
| `core/tests/test-sort.xsh::test_sort_compress_program_failure_stops_the_sort` | outcome/passed-to-failed | exit/status path leaked the callee Result handle (`value store not clean`, status 3) and the epilogue helper call re-armed `exit_unwind` in a loop (`step budget exceeded`) |
| `core/tests/test-ss.xsh::test_ss_refuses_what_it_cannot_do` | outcome/passed-to-failed | exit/status path leaked the callee Result handle (`value store not clean`, status 3) and the epilogue helper call re-armed `exit_unwind` in a loop (`step budget exceeded`) |
| `core/tests/test-stty.xsh::test_stty_integer_arguments_accept_gnu_byte_block_suffixes` | outcome/passed-to-failed | exit/status path leaked the callee Result handle (`value store not clean`, status 3) and the epilogue helper call re-armed `exit_unwind` in a loop (`step budget exceeded`) |
| `core/tests/test-stty.xsh::test_stty_checks_every_setting_before_changing_anything` | outcome/passed-to-failed | exit/status path leaked the callee Result handle (`value store not clean`, status 3) and the epilogue helper call re-armed `exit_unwind` in a loop (`step budget exceeded`) |
| `core/tests/test-stty.xsh::test_stty_malformed_saved_states_are_invalid_arguments` | outcome/passed-to-failed | exit/status path leaked the callee Result handle (`value store not clean`, status 3) and the epilogue helper call re-armed `exit_unwind` in a loop (`step budget exceeded`) |
| `core/tests/test-stty.xsh::test_stty_rejects_speeds_the_host_does_not_have` | outcome/passed-to-failed | exit/status path leaked the callee Result handle (`value store not clean`, status 3) and the epilogue helper call re-armed `exit_unwind` in a loop (`step budget exceeded`) |
| `core/tests/test-stty.xsh::test_stty_saved_state_with_kernel_unknown_characters_is_not_fully_applied` | outcome/passed-to-failed | exit/status path leaked the callee Result handle (`value store not clean`, status 3) and the epilogue helper call re-armed `exit_unwind` in a loop (`step budget exceeded`) |
| `core/tests/test-stty.xsh::test_stty_integer_arguments_name_what_is_wrong` | outcome/passed-to-failed | exit/status path leaked the callee Result handle (`value store not clean`, status 3) and the epilogue helper call re-armed `exit_unwind` in a loop (`step budget exceeded`) |
| `core/tests/test-stty.xsh::test_stty_usage_errors_use_the_gnu_wording` | outcome/passed-to-failed | exit/status path leaked the callee Result handle (`value store not clean`, status 3) and the epilogue helper call re-armed `exit_unwind` in a loop (`step budget exceeded`) |
| `core/tests/test-stty.xsh::test_stty_checks_terminal_before_window_sizes_and_numeric_speeds` | outcome/passed-to-failed | exit/status path leaked the callee Result handle (`value store not clean`, status 3) and the epilogue helper call re-armed `exit_unwind` in a loop (`step budget exceeded`) |
| `core/tests/test-stty.xsh::test_stty_line_overflow_warns_in_both_setting_passes` | outcome/passed-to-failed | exit/status path leaked the callee Result handle (`value store not clean`, status 3) and the epilogue helper call re-armed `exit_unwind` in a loop (`step budget exceeded`) |
| `core/tests/test-stty.xsh::test_stty_line_discipline_number` | outcome/passed-to-failed | exit/status path leaked the callee Result handle (`value store not clean`, status 3) and the epilogue helper call re-armed `exit_unwind` in a loop (`step budget exceeded`) |
| `core/tests/test-udevadm.xsh::test_udevadm_info_rejects_selectors_and_modifiers_that_would_do_nothing` | outcome/passed-to-failed | exit/status path leaked the callee Result handle (`value store not clean`, status 3) and the epilogue helper call re-armed `exit_unwind` in a loop (`step budget exceeded`) |
| `core/tests/test-udevadm.xsh::test_udevadm_trigger_rejects_unknown_values_before_writing` | outcome/passed-to-failed | exit/status path leaked the callee Result handle (`value store not clean`, status 3) and the epilogue helper call re-armed `exit_unwind` in a loop (`step budget exceeded`) |
| `core/tests/test-udevadm.xsh::test_udevadm_info_finds_devices_by_node_and_symlink_name` | outcome/passed-to-failed | exit/status path leaked the callee Result handle (`value store not clean`, status 3) and the epilogue helper call re-armed `exit_unwind` in a loop (`step budget exceeded`) |
| `core/tests/test-udevadm.xsh::test_udevadm_trigger_subsystems_type_addresses_bus_and_driver_directories` | outcome/passed-to-failed | exit/status path leaked the callee Result handle (`value store not clean`, status 3) and the epilogue helper call re-armed `exit_unwind` in a loop (`step budget exceeded`) |
| `core/tests/test-udevadm.xsh::test_udevadm_settle_rejects_bad_timeout_and_extra_operands` | outcome/passed-to-failed | exit/status path leaked the callee Result handle (`value store not clean`, status 3) and the epilogue helper call re-armed `exit_unwind` in a loop (`step budget exceeded`) |
| `core/tests/test-uu-sort-1.xsh::test_uu_sort_buffer_size_limits_both_chunks` | outcome/passed-to-failed | exit/status path leaked the callee Result handle (`value store not clean`, status 3) and the epilogue helper call re-armed `exit_unwind` in a loop (`step budget exceeded`) |
| `core/tests/test-uu-stty.xsh::test_uu_stty_invalid_arg` | outcome/passed-to-failed | exit/status path leaked the callee Result handle (`value store not clean`, status 3) and the epilogue helper call re-armed `exit_unwind` in a loop (`step budget exceeded`) |
| `core/tests/test-uu-stty.xsh::test_uu_stty_saved_state_invalid_formats` | outcome/passed-to-failed | exit/status path leaked the callee Result handle (`value store not clean`, status 3) and the epilogue helper call re-armed `exit_unwind` in a loop (`step budget exceeded`) |
| `core/tests/test-uu-stty.xsh::test_uu_stty_invalid_baud_setting` | outcome/passed-to-failed | exit/status path leaked the callee Result handle (`value store not clean`, status 3) and the epilogue helper call re-armed `exit_unwind` in a loop (`step budget exceeded`) |
| `core/tests/test-uu-stty.xsh::test_uu_stty_invalid_integer_cols` | outcome/passed-to-failed | exit/status path leaked the callee Result handle (`value store not clean`, status 3) and the epilogue helper call re-armed `exit_unwind` in a loop (`step budget exceeded`) |
| `core/tests/test-uu-stty.xsh::test_uu_stty_invalid_baud_rate` | outcome/passed-to-failed | exit/status path leaked the callee Result handle (`value store not clean`, status 3) and the epilogue helper call re-armed `exit_unwind` in a loop (`step budget exceeded`) |
| `core/tests/test-uu-stty.xsh::test_uu_stty_row_column_sizes` | outcome/passed-to-failed | exit/status path leaked the callee Result handle (`value store not clean`, status 3) and the epilogue helper call re-armed `exit_unwind` in a loop (`step budget exceeded`) |
| `core/tests/test-uu-stty.xsh::test_uu_stty_invalid_integer_rows` | outcome/passed-to-failed | exit/status path leaked the callee Result handle (`value store not clean`, status 3) and the epilogue helper call re-armed `exit_unwind` in a loop (`step budget exceeded`) |
| `dev/tests/test-ci-container.xsh::test_a_failed_check_stops_the_sequence` | outcome/passed-to-failed | run.status form treated propagate as require-zero (`xa_convert_pipe_run`); plain/status run propagate restored |
| `dev/tests/test-core-cases.xsh::test_changed_links_and_linked_fixture_parents_reject` | outcome/passed-to-failed | captured error traceback alias leaked into the test-declaration store-clean check (`value store not clean after function`) |
| `dev/tests/test-core-cases.xsh::test_each_family_scales_useful_work_and_keeps_exact_oracles` | outcome/passed-to-failed | captured error traceback alias leaked into the test-declaration store-clean check (`value store not clean after function`) |
| `dev/tests/test-core-cases.xsh::test_extra_directories_and_other_entries_reject` | outcome/passed-to-failed | captured error traceback alias leaked into the test-declaration store-clean check (`value store not clean after function`) |
| `dev/tests/test-core-cases.xsh::test_snapshot_names_the_case_and_its_work_after_validation` | outcome/passed-to-failed | captured error traceback alias leaked into the test-declaration store-clean check (`value store not clean after function`) |
| `dev/tests/test-frontend-cases.xsh::test_source_or_oracle_mutation_and_links_reject` | outcome/passed-to-failed | captured error traceback alias leaked into the test-declaration store-clean check (`value store not clean after function`) |
| `tests/xsh/dynamic-module-imports.xsh::test_par_map_keeps_simultaneous_module_generations` | outcome/passed-to-failed | par-map captured-write guard fired during module init / container writes in workers |
| `tests/xsh/dynamic-module-imports.xsh::test_par_map_module_callables_keep_their_owner` | outcome/passed-to-failed | par-map captured-write guard fired during module init / container writes in workers |
| `tests/xsh/generic-pipeline-table.xsh::test_generic_pipeline_table_rejects_nonrecord_and_invalid_column_inputs` | outcome/passed-to-failed | `table.print` accepted unanchored Any/Infer stream items |
| `tests/xsh/handled-error-tracebacks.xsh::test_a_handled_error_in_the_same_statement_leaves_no_traceback` | outcome/passed-to-failed | traceback capture kept the first handled error's frames/spans; capture now tracks the current error and clears on handle |
| `tests/xsh/handled-error-tracebacks.xsh::test_a_handled_error_leaves_no_traceback_for_a_later_runtime_error` | outcome/passed-to-failed | traceback capture kept the first handled error's frames/spans; capture now tracks the current error and clears on handle |
| `tests/xsh/match-exhaustive.xsh::test_broad_errors_and_results_keep_the_run_time_failure` | outcome/passed-to-failed | match-no-arm lowered without an error kind (`fail` kind operand) |
| `tests/xsh/match-exhaustive.xsh::test_unenumerated_subjects_still_fail_with_match_no_arm` | outcome/passed-to-failed | match-no-arm lowered without an error kind (`fail` kind operand) |
| `tests/xsh/parser-forms.xsh::test_nested_interpolation_boundaries` | outcome/passed-to-failed | lexer closed `"` at nested `${...}`/`${{...}}` interpolation boundaries |
| `tests/xsh/pattern-conditionals.xsh::test_pattern_conditionals_reuse_nested_record_type_and_facet_patterns` | outcome/passed-to-failed | `if let _ is Str = x` did not narrow the scrutinee in the then-branch |
| `tests/xsh/shared-list-values.xsh::test_par_map_workers_copy_shared_field_lists` | outcome/passed-to-failed | par-map captured-write guard: removed container guard on AT_SET; unwind `par_bases` when a try catches a propagated error |
| `tests/xsh/signal-hooks.xsh::test_signal_hook_can_write_environment_from_a_parallel_stream_parent_checkpoint` | outcome/passed-to-failed | hook frame inherited/cleared `par_bases` and stream scope across the checkpoint |
| `tests/xsh/stage-list-stream-parity.xsh::test_group_and_unique_keep_first_items_across_scalar_views` | refused/lower.unsupported | live stream pipeline stage lowering missing range stage / refused NK_PIPE pipe stage |
| `tests/xsh/stage-list-stream-parity.xsh::test_stage_batch_and_parallel_forms_match_list_and_live_stream_sources` | refused/lower.unsupported | live stream pipeline stage lowering missing range stage / refused NK_PIPE pipe stage |
| `tests/xsh/stage-list-stream-parity.xsh::test_stage_terminals_and_keyed_aggregates_match_list_and_live_stream_sources` | refused/lower.unsupported | live stream pipeline stage lowering missing range stage / refused NK_PIPE pipe stage |
| `tests/xsh/statement-propagation.xsh::test_statement_propagation_matches_at_a_result_unit_function_tail` | outcome/passed-to-failed | implicit `Result[Unit]` statement/tail propagation missing in tails, branches, match arms and result-unit function tails |
| `tests/xsh/statement-propagation.xsh::test_statement_propagation_matches_in_statement_blocks` | outcome/passed-to-failed | implicit `Result[Unit]` statement/tail propagation missing in tails, branches, match arms and result-unit function tails |
| `tests/xsh/stdlib/module.xsh::test_module_load_shared_imports_in_parallel` | outcome/passed-to-failed | par-map captured-write guard fired during module init / container writes in workers |
| `tests/xsh/stdlib/stage-engine-oracles.xsh::test_stage_engine_flat_map_collection_error_keeps_item_context` | outcome/passed-to-failed | flat-map/live stage error item context emitted at the wrong point |
| `tests/xsh/stdlib/stage-result-contracts.xsh::test_par_map_explicit_callback_propagation_retains_nominal_error` | outcome/passed-to-failed | par-map captured-write guard: removed container guard on AT_SET; unwind `par_bases` when a try catches a propagated error |
| `tests/xsh/stream-producers.xsh::test_process_stream_is_stopped_before_its_scope_defers` | outcome/passed-to-failed | owned process stream not cancelled/reaped before the owning scope's defer (stream scope push/pop + drain cancels) |

## Verification

Build (offline, shared verified store `23bbda29cabbb774133e1eae8dc5eb7200ef6efbce6c4a430de88f5794247ca0`):

```sh
env HOME="$PWD/.work/home" TMPDIR="$PWD/.work/tmp" \
  XDG_CACHE_HOME=/Users/josh/repos/laputa-systems/transfusion/.work/cache \
  TRANSFUSION_CACHE=/Users/josh/repos/laputa-systems/transfusion/.work/cache \
  TRANSFUSION_TMP="$PWD/.work/tmp" \
  TRANSFUSION_DEV_STORE=/Users/josh/repos/laputa-systems/transfusion/.work/cache/devbuild \
  BLOOD_COLOR=never \
  SDKROOT=/Applications/Xcode.app/Contents/Developer/Platforms/MacOSX.platform/Developer/SDKs/MacOSX.sdk \
  sh bootstrap/buildlib-tasks build.xsh run apps/build
```

- `stage4 --json check` (apps-ws, uncached): `ok: true`, `diagnostics: []`.
- `stage4 --json test bxsh` (apps-ws, uncached): `ok: true`, executed 476,
  passed 476, failed 0, skipped 0. (One earlier run under 4.1 GiB free disk
  failed `bxsh.runtime_fs_prims_mounts_statvfs_data_ranges` because the test
  compares live `statvfs` and `filesystem_stats` snapshots while other tests
  churn the disk; it passed alone 1/1 and the full repeat 476/476.)
- Oracles (from `/Users/josh/repos/laputa-systems/transfusion`, candidate dir
  `<WT>/.work/chain/out`):
  - s1: 7/7 match, `problems: []`
  - x12a: 2/2 match, `problems: []`
  - argv: 12/12 match, `problems: []`

Targeted frontier (all 43 files that carry the 58 scope rows plus the
dynamic-boundary files on main):

```sh
python3 /Users/josh/repos/laputa-systems/transfusion/scripts/frontier.py run \
  --candidate "$PWD/.work/chain/out/xsht" --candidate-xsh "$PWD/.work/chain/out/xsh" \
  --source /Users/josh/repos/laputa-systems/transfusion/.work/xsh-ref \
  --baseline /Users/josh/repos/laputa-systems/transfusion/apps/bxsh/compat/frontier/baseline.json \
  --jobs 4 --timeout 240 --memory-mb 8192 --out-dir "$PWD/.work/tmp/gate3" \
  --file ...(43 files from .work/tmp/scope_files.txt)
```

Result (`gate3`): 924 tests, matched 721, differ 203 (all outside the protected
baseline: rows the baseline records as candidate-failed/skipped), refused 0,
timeouts excluded 1. `protected`: in scope 694, matched 693, `regressed ==
["core/tests/test-gnu-od.xsh::test_gnu_od_big_w_log"]` (watchdog timeout at
240 s), `problems == []`.

- Scope rows: 57/58 match in `gate3`. The single remaining row
  `core/tests/test-gnu-od.xsh::test_gnu_od_big_w_log` timed out at 240 s in
  `gate3` and matched (`passed`) in `gate2` when it finished inside 240 s.
  Dedicated run with a 1800 s watchdog (`gate-gnu`):
  `python3 .../scripts/frontier.py run --candidate .../xsht --candidate-xsh .../xsh
  --source .../.work/xsh-ref --baseline .../baseline.json --jobs 1 --timeout 1800
  --memory-mb 8192 --out-dir "$PWD/.work/tmp/gate-gnu"
  --file core/tests/test-gnu-head.xsh --file core/tests/test-gnu-od.xsh`:
  14 tests, matched 11, protected in scope 11/11 matched, `regressed == []`,
  `problems == []`, elapsed 368 s; both `test_gnu_head_head_elide_tail_log` and
  `test_gnu_od_big_w_log` match `passed`. So all 58 scope rows match.

### `gate2` (pre-`2437f628`, 240 s watchdog)

Protected in scope 694/694 matched with one regression
`core/tests/test-nc.xsh::test_nc_connects_over_ipv6_loopback`
(`skipped -> passed`): a `match` statement tail whose arm yielded the `Result`
from `test.skip(...)` was dropped as `Unit`, so a skipped test reported success.
Fixed in `2437f628`; `gate3` matches it again (`skipped`).

## Negative controls

- `targeted frontier` `protected.regressed` is empty for all 57 non-watchdog
  scope rows; `problems == []`.
- Re-ran the 6 dev ids and 20 tests/xsh ids directly with
  `xsht test --exact-id <id>` from the worktree case directory on the final
  binary: 0 failures. The 32 core ids are covered by `gate3`/`gate-gnu`
  (57/58 + gnu-od in gate-gnu; all match).
- Checker negative controls: `table.print` on non-record items still rejected
  (`generic-pipeline-table`), `unchecked Any` receivers still rejected
  (`pattern-conditionals` covers valid facet narrowing only).

## Gaps / notes

- `core/tests/test-gnu-od.xsh::test_gnu_od_big_w_log` needs a frontier watchdog
  of several minutes on Darwin (the test itself declares a 3600 s budget); it is
  CPU-bound applet work, not a behavior regression. `test-gnu-head.xsh` passes in
  ~31 s alone.
- 203 rows in the 43 files differ outside the protected baseline (pre-existing
  candidate failures/unimplemented module APIs such as `process.rlimit`,
  `process.kill_group`, `read_chunks`; unchanged by this lane).
- No `check.dynamic-boundary` record typing was changed beyond `unix.daemon_start`
  (+ `if let _ is Type` scrutinee narrowing), which were needed for the scoped
  `mdev` and `pattern-conditionals` rows; the record-types lane's changes were
  merged from main (`d2577df8`).
