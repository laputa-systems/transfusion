# Lane effects-signal-hooks — effect checking, signal hooks, private proc effects

Base: `origin/main` `8c962ee6` (strict-v2 baseline 13,181). Worktree
`.work/wt/effects-signal-hooks` on branch `lane/effects-signal-hooks`.
Build store identity `23bbda29cabbb774133e1eae8dc5eb7200ef6efbce6c4a430de88f5794247ca0` (HIT).
SDKROOT = `/Applications/Xcode.app/Contents/Developer/Platforms/MacOSX.platform/Developer/SDKs/MacOSX.sdk`.

## Sub-cause table (87 baseline unmatched rows in the family)

| Sub-cause | Baseline rows | Root cause found | Fix |
| --- | --- | --- | --- |
| C1 API effect table gaps | effects.xsh 5, exported-effects 3, socket-effects 6, stdlib/method_effects 2, private-proc-effects 8 | `effect_module_bit` mapped only `time`; no fs/io/net/dns/env/random/error/system/applet/process/unix/linux/codec/json/mime/path/hash rows, no linux/unix process+net rows, no `without` effect mask, generic `check.effect-violation` message without effect names | Ported `MODULE_CALL_ROWS` (`.work/xsh-ref/src/syntax/effects/table.rs`) into `effect_module_bit`; reference diagnostics per missing/excluded effect (`\`dns.lookup\` requires the \`net\` effect`, `method \`lines\` ...`, `\`?\``, `\`run\``, `\`exit\``, glob, callee `effect \`X\` required by \`name\``); parser stores `without` effect mask in `NK_SCOPE` ast_b; checker tracks excluded bits instead of a depth counter; `run` inside `without net` no longer rejected |
| C2 Effect inference / fixed point | effects.xsh 2, exported-effects 3, private-proc-effects 5, full-inference-deferred-effects 3, full-inference-stream-effects 1 | No per-function effect summary; same-module recursion only with depth 12; no cross-module inferred exports; no call-chain notes; `try` did not capture error requirements; glob literal had no Fs requirement; function-reference aliases and typed callables (`TY_FN`, `TY_CALLABLE`, module contract fields) treated as unknown callables | Fixed-point per-function masks (`fn_caps`), cross-module callee resolution through `CK_CALL_FN` and `TY_FN` aliases (including `let create = values` stream aliases), `try` capture of `error` requirements for assertions/callees/`?`, glob Fs requirement, reference-style `note: call chain: ...` notes and unknown-callable summaries |
| C3 Pure-effect enforcement | effects.xsh 2 | `pure_effect_module_api` only listed time/process/system/user/group; no pure rejection for user procs, `.call` callables, methods, glob | Table-based pure module API check; pure walk rejects non-pure user procs, `Proc`/`Pure` callable calls, effectful methods, glob (reference `glob expansion is not allowed in pure functions`), and allows pure error propagation (`?`) as the reference oracle does |
| C4 Signal-hook diagnostics | checker-signal-hooks 1 | Numeric signal names produced `parse.signal-hook` instead of `check.signal-hook`; `export on` parsed as fn; hook body control flow/tail type unvalidated | Parser accepts numeric token as hook name and `export on` flags hook; checker rejects numeric/unknown/uncatchable signals, exported hooks, `return`/`break`/`continue` in hooks, non-Unit/Status/Result[Unit] hook tails |
| C5 Signal-hook runtime arming in nested eval | signal-hook-pipelines 5, signal-hooks 2 | `x12a_run_nested_plain`/`x12a_run_nested_traced` never called `xa_hook_setup`, so `test.expect`/`test.run_script` nested scripts failed with `bxsh.unsupported: signal hook is not supported: USR1` | Call `xa_hook_setup` before nested execution, `xa_hook_teardown` in `trace_finish_nested`, and poll `xa_service_signals` after a host pipeline finishes |
| C6 Signal-hook shutdown publication/cleanup | signal-hooks 14, signal-hook-publication 10 | Hook shutdown does not run outer script defers with live bindings; real OS signals from child processes are not observed (only in-process `process.kill` self-sets `hook_pending`); failed hook exit semantics; `time.sleep` not interrupted; `--pre-cancel` option unparsed; trace signal events and repeated-signal escalation absent; hook snapshots alias live collections instead of copying them | Not fixed (gaps below) |
| C7 Lint rules | lint-effects 5, lint2-effects 6, exported-effects 1 | `xsht lint` has no `lint.missing-effects` / `lint.prefer-inferred-private-effects` rules; lint fix paths return `bxsh.unsupported`; unrelated lexical/ctx lint cases | Not fixed (other lane / gap) |
| C8 Stream runtime/typing | full-inference-stream-effects 2 | `yield outside stream producer` through returned stream alias; generic stream capture error-family mismatch | Not fixed (streams runtime/error-family lane) |
| C9 Module values/contracts | exported-effects 2 | `let clocks = helper` module value unresolved; module contract values not typed for `exact(helper)` | Not fixed (gap) |

## Before / after per file (targeted frontier)

Command (from the worktree; run with the final built candidate):

```sh
env HOME="$PWD/.work/home" TMPDIR="$PWD/.work/tmp" BLOOD_COLOR=never \
  python3 /Users/josh/repos/laputa-systems/transfusion/scripts/frontier.py run \
  --candidate "$PWD/.work/chain/out/xsht" --candidate-xsh "$PWD/.work/chain/out/xsh" \
  --source /Users/josh/repos/laputa-systems/transfusion/.work/xsh-ref \
  --baseline /Users/josh/repos/laputa-systems/transfusion/apps/bxsh/compat/frontier/baseline.json \
  --jobs 1 --timeout 300 --memory-mb 8192 \
  --file tests/xsh/effects.xsh --file tests/xsh/exported-effects.xsh \
  --file tests/xsh/socket-effects.xsh --file tests/xsh/stdlib/method_effects.xsh \
  --file tests/xsh/lint-effects.xsh --file tests/xsh/lint2-effects.xsh \
  --file tests/xsh/full-inference-stream-effects.xsh --file tests/xsh/full-inference-deferred-effects.xsh \
  --file tests/xsh/private-proc-effects.xsh --file tests/xsh/signal-hooks.xsh \
  --file tests/xsh/signal-hook-publication.xsh --file tests/xsh/signal-hook-pipelines.xsh \
  --file tests/xsh/checker-signal-hooks.xsh --out-dir "$PWD/.work/tmp/gate-final3"
```

Result (`gate-final3/run.json`): `exit=0`, `problems: []`,
`protected: {count: 13181, in_scope: 39, matched: 39, out_of_scope: 13142, regressed: []}`.
127 tests in scope: 87 match, 40 differ.

| File | Baseline differ | Final match / tests | Final differ | Fixed |
| --- | --- | --- | --- | --- |
| tests/xsh/effects.xsh | 9 | 20 / 20 | 0 | 9 |
| tests/xsh/exported-effects.xsh | 6 | 4 / 7 | 3 | 3 |
| tests/xsh/socket-effects.xsh | 6 | 8 / 8 | 0 | 6 |
| tests/xsh/stdlib/method_effects.xsh | 2 | 2 / 2 | 0 | 2 |
| tests/xsh/lint-effects.xsh | 5 | 0 / 5 | 5 | 0 |
| tests/xsh/lint2-effects.xsh | 6 | 5 / 11 | 6 | 0 |
| tests/xsh/full-inference-stream-effects.xsh | 4 | 4 / 6 | 2 | 2 |
| tests/xsh/full-inference-deferred-effects.xsh | 3 | 5 / 5 | 0 | 3 |
| tests/xsh/private-proc-effects.xsh | 15 | 26 / 26 | 0 | 15 |
| tests/xsh/signal-hooks.xsh | 16 | 3 / 17 | 14 | 2 |
| tests/xsh/signal-hook-publication.xsh | 10 | 0 / 10 | 10 | 0 |
| tests/xsh/signal-hook-pipelines.xsh | 5 | 6 / 6 | 0 | 5 |
| tests/xsh/checker-signal-hooks.xsh | 1 (outer family) | 4 / 4 | 0 | 1 |

Family baseline unmatched 87 -> 40 remaining (47 fixed).

Remaining differing test ids:
- exported-effects: `test_inferred_export_effects_reach_through_module_values`,
  `test_inferred_exports_satisfy_module_contracts`,
  `test_lint_reports_redundant_private_clause_across_modules`.
- full-inference-stream-effects: `test_full_inference_generic_stream_iteration_preserves_capture_errors`,
  `test_full_inference_stream_effect_is_lazy_through_returned_alias`.
- lint-effects: all 5 (`test_effect_annotation_lints_leave_inferred_exports_streams_and_main_alone`,
  `test_effect_annotation_lints_skip_unrestricted_entrypoints`,
  `test_missing_declared_effects_fix_adds_the_effect_the_body_needs`,
  `test_missing_effects_fix_adds_the_effects_of_a_called_restricted_proc`,
  `test_missing_effects_fix_adds_the_effects_of_an_imported_module_proc`).
- lint2-effects: `test_lexical_ctx_lint_visits_label_effects_and_body_bindings`,
  `test_private_effects_removal_covers_streams_comments_and_bracketed_parameters`,
  `test_private_effects_removal_flags_recursion_whose_body_needs_the_effects`,
  `test_private_effects_removal_is_configurable_checked_and_convergent`,
  `test_signature_cli_literal_schema_fix_keeps_bindings_and_converges`,
  `test_try_result_assertion_advice_leaves_result_as_data`.
- signal-hooks: 14 rows (all but `test_signal_hook_preserves_inherited_ignored_hup`,
  `test_signal_hook_can_write_environment_from_a_parallel_stream_parent_checkpoint`,
  `test_signal_hook_exit_status_survives_time_measure_child_cancellation`).
- signal-hook-publication: all 10 rows.

## Validation

Build (HIT identity `23bbda29…`):

```sh
env HOME="$PWD/.work/home" TMPDIR="$PWD/.work/tmp" \
  XDG_CACHE_HOME=<MAIN>/.work/cache TRANSFUSION_CACHE=<MAIN>/.work/cache \
  TRANSFUSION_TMP="$PWD/.work/tmp" TRANSFUSION_DEV_STORE=<MAIN>/.work/cache/devbuild \
  BLOOD_COLOR=never SDKROOT=/Applications/Xcode.app/Contents/Developer/Platforms/MacOSX.platform/Developer/SDKs/MacOSX.sdk \
  sh bootstrap/buildlib-tasks build.xsh run apps/build
```

`apps` check (from `.work/chain/apps-ws`, `--db ../db-esh-check`):
`ok: true`, `diagnostics: []` (0 diagnostics), `exit=0`.

`test bxsh` (from `.work/chain/apps-ws`, `--db ../db-esh-test`): see summary below.

Oracles (from `<MAIN>`, candidate dir = worktree `.work/chain/out`):

```sh
python3 scripts/oracle.py verify --reference-dir <MAIN>/.work/ref \
  --candidate-dir <WT>/.work/chain/out \
  --selection apps/bxsh/parity/selection.tsv \
  --reference-record apps/bxsh/compat/reference/reference-set.json \
  --build-record receipts/oracle/build/reference-build.json \
  --receipt-dir <WT>/.work/tmp/ov-s1 --path-receipts-dir <WT>/.work/tmp/ov-s1/path \
  --out <WT>/.work/tmp/ov-s1.json --sanitize-receipts
# x12a: --selection apps/bxsh/parity/x12a-selection.tsv --reference-record receipts/TRF-23/reference-set.json
# argv: --selection apps/bxsh/parity/x10cli-argv-selection.tsv --reference-record receipts/TRF-39/argv-reference-set.json
```

Result: s1 7/7 match, x12a 2/2 match, argv 12/12 match, `problems: []` for all.

`test bxsh` (`.work/chain/apps-ws`, `--db ../db-esh-test`, `--json test bxsh`):
`passed: 447, failed: 0, executed: 447, ok: true, exit_code: 0`.


## Standards

`standards select --base 8c962ee6` selected:

- `executable-contracts` — enforced behavior is pinned in executable tests
  (`apps/bxsh/tests/checker_effect_bounds_tests.blood`) rather than prose. No
  prose contract was removed. Several existing Blood tests asserted checker
  acceptance of programs the reference rejects; their inputs now declare the
  reference-required effects instead of asserting the old lenient behavior:
  `x12a_tests.blood` (`?` needs `error`), `tier_a_runtime_expect_tests.blood`
  (`run ... ?` needs `error`), `checker_display_field_tests.blood`
  (`linux.uevent_stream` needs `process`), `frontier_type_mismatch_tests.blood`
  (`fs.files` is not pure), `fail_closed_tests.blood` (`sqlite` needs `fs`).
- `typed-values` — checked directly (no subagents permitted in this lane). The
  effect table and diagnostics compare interned source-level names as strings,
  matching the existing `effect_cap_bit`/API-name table convention in
  `checker.blood`; converting effect names to a typed enum is a cross-cutting
  refactor outside this lane (consider finding, not applied).

## Commits

- `56cf774b6df9f881c187b9d8f859818ac15f8c03` feat(checker): enforce reference effects and signal hook checks
- docs(receipts): record effects-signal-hooks lane evidence (this commit)

## Gaps / next steps

- Signal-hook runtime shutdown publication (C6): outer defers on hook shutdown, failed-hook exit,
  deferred sleep interruption/escalation, `--pre-cancel` parsing/forwarding, trace signal events,
  real OS signal delivery from child processes, and hook snapshot collection copies remain.
  14 signal-hooks + 10 publication rows remain.
- Lint effect rules (`lint.missing-effects`, `lint.prefer-inferred-private-effects`) and lint fix
  convergence remain; lint-effects 5, lint2-effects 6, exported-effects 1.
- Module-value aliases/contracts (`let clocks = helper`, `exact(helper)`) remain; 2 exported-effects rows.
- Stream alias runtime (`yield outside stream producer`) and generic stream error-family capture
  remain; 2 full-inference-stream-effects rows.
