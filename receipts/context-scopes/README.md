# context-scopes — `env`/`cd` scope semantics, cleanup order and deferred producer context

Branch: `lane/context-scopes` (from `origin/main` at `9bc499bc`).

## Sub-causes and fixes

`tests/xsh/context-scopes.xsh` had 28 rows: 8 passed, 20 differ on the 12,958-id
strict-v2 baseline (before run recorded below). Grouped by sub-cause:

| Sub-cause | Rows | Fix |
|---|---|---|
| Scope body errors were captured as the scope's `Result` value instead of propagating; statement-position bodies never ran `?`; entry failures were traps instead of data | `body_error`, `body_propagation`, `entry_failure`, `function_tails`, `cleanup_failure` | `Lower.context_scope` (`apps/bxsh/src/lower.blood`): entry op (`OP_ENV_PUSH`/`OP_SCOPE_PUSH`) returns `Result[Unit, Error]` and skips the body on failure; body runs under `OP_TRY_PUSH`; normal completion wraps `Ok`; body propagation restores context and re-raises with `OP_QUESTION`; unit-typed bodies lower as statement blocks (`Lower.scope_statement_block`) so a `Result` tail propagates |
| Cleanup-failure precedence and defer ordering in scope bodies | `cleanup_failure` | Body defers are held with `defer_hold_node`, emitted before context pop on the normal path and in the catch handler; the catch handler runs them under a nested try, extracts the error variant's message with `OP_VARIANT_FIELD` and prints it to stderr, then restores context and re-raises the primary error |
| `fs.cwd` and scope entry ignored the scope context; `cd` did not validate its target | `cd_value_scope`, `suspended_cwd` | `OP_SCOPE_PUSH` resolves the target against the active cwd and checks `std.sys.Fs.stat(...).kind is FileKind.Dir`, returning a `Result` error as data; `fs.cwd` returns `current_cwd()` while a cwd scope is active |
| Lexical `return`/`break`/`continue` jumped out of scopes without restoring context | `lexical_return_and_loop_transfers` | Lower tracks active context scopes (`ctx_scope_flags`/`ctx_scope_loop_depth`); `return` emits all scope pops after defers, `break`/`continue` pop scopes entered inside the exited loop |
| Removed double-block `env { ... } { ... }` form reported `parse.scope-command` | `env_assignment_double_block` | Parser emits `parse.env-scope-migration` with the reference wording/label |
| Stream bodies rejected a tail context scope as `Result[Unit, Error]`; suspended producers lost their env/cwd scope stack and delegation/cancellation lost the parent context | `delegated_writes`, `suspended_directory`, `suspended_producer_context`, `suspended_producer_restores`, `cancelled_producer_defers`, `suspended_cwd` | Stream producer bodies check against `Unit` (reference behavior); `XaStreamFrame` saves/restores its `env_stack`/`cwd_stack` suffix across suspension (aliasing handles for the frame, transferring back on resume, releasing on frame release); delegation cancellation restores and reclaims the parent's saved context around the child cancel |
| Missing checker diagnostics | `null_overlay` (whole row) | `check.env-value`, `check.context-scope-input`, `check.context-scope-escape` in `Checker.scope_expr` (including stream-run expressions typed `List[...]`, outer assignments and lexical returns); `Checker.check_env_overlay_type` validates record/Map[Str, _] overlay fields |

## Before / after

- Targeted frontier `tests/xsh/context-scopes.xsh` with `--baseline apps/bxsh/compat/frontier/baseline.json --jobs 1 --timeout 300 --memory-mb 8192`:
  - before: 8 matched, 20 differ, 0 refused; `protected.in_scope == 8`, `protected.regressed == []`.
  - after: see "Verification" below.

## Verification (final binaries, store HIT `23bbda29…`)

- Build: `sh bootstrap/buildlib-tasks build.xsh run apps/build` with `SDKROOT` per `.work/briefs/common.md` → store HIT identity `23bbda29cabbb774133e1eae8dc5eb7200ef6efbce6c4a430de88f5794247ca0`, rc=0.
- Targeted frontier (`python3 scripts/frontier.py run --candidate .work/chain/out/xsht --candidate-xsh .work/chain/out/xsh --source <MAIN>/.work/xsh-ref --baseline apps/bxsh/compat/frontier/baseline.json --file tests/xsh/context-scopes.xsh --jobs 1 --timeout 300 --memory-mb 8192`):
  - rows: 28 reference, `matched: 24`, `differ: 4` (the gap rows below), `refused: 0`; `protected: {count: 12958, in_scope: 8, matched: 8, regressed: []}`; `problems: []`.
  - before (same command, initial binaries): `matched: 8`, `differ: 20`, `refused: 0`, `protected.regressed: []`.
- `xsht test context-scopes` directly from `.work/xsh-ref`: `24 passed; 4 failed; 0 skipped` (was `8 passed; 20 failed; 0 skipped`).
- Apps check: `stage4 --db …/db-context-scopes-check --json check` → `ok: true`, `diagnostics: []`.
- `test bxsh` (`stage4 --db …/db-context-scopes-test2 --json test bxsh`, final binaries): `436 picked, 436 passed, 0 failed, ok: true`. An earlier run of the same suite had one host-concurrency flake in `runtime_fs_prims_mounts_statvfs_data_ranges` (it compares two live `statvfs`/`filesystem_stats` reads while another lane's Rust build wrote to disk); its solo recheck passed 1/1 and the full rerun above is green.
- Note: an intermediate build grew `eval_fn`'s frame enough that the 100,000-call stack test (`tier_a_expect2_nested_trap_rendering_and_spans`) hit a native SIGSEGV before its depth guard; extracting the scope push/restore logic into helpers (`env_scope_push`, `scope_push_op`, `stream_restore_saved`) restored the frame and the test passes.
- Oracles from `<MAIN>` with candidate dir this worktree's `.work/chain/out`:
  - s1: 7/7 `match`, pass, `problems: []`.
  - x12a: 2/2 `match`, pass, `problems: []`.
  - argv: 12/12 `match`, pass, `problems: []`.
- Regression tests: `apps/bxsh/tests/context_scope_tests.blood` (5 tests) covers the parser migration diagnostic, the checker overlay/escape diagnostics, scope body propagation + restoration, entry-failure data, cleanup-failure precedence, and suspended producer env/cwd context. Negative controls: the 4 gap rows stay `differ` before and after; each new checker diagnostic test asserts rejection while the valid scope cases in the same suite run to `ok`; the targeted frontier's 8 previously protected rows remain `matched` (`regressed: []`).
- Standards: `standards select --base 9bc499bc` lists `executable-contracts` (met by the new executable regression tests) and `typed-values` (the new checker helpers compare builtin record names by string like the existing `ty_collection_name_is`; no error-message/stderr decisions were added).

## Gaps

- `test_scope_preserves_scalar_error_causes_as_data` needs error cause preservation (`Err(..., cause: ...)` is accepted but the candidate drops the cause, so stderr only shows `Outer.Failed: outer`).
- `test_scope_rejects_dynamic_escapes_through_fields_and_nested_bodies`, `test_scope_rejects_producers_hidden_in_error_causes`, `test_scope_rejects_producers_hidden_in_process_error_causes` need runtime context-scope escape detection (including through `Any` fields, closures, and error cause chains); the candidate has no runtime escape analysis.
