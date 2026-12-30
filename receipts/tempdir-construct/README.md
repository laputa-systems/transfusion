# tempdir-construct — the `tempdir` language construct

Lane `lane/tempdir-construct`, from `origin/main` `9bc499bc`.
Toolchain store HIT identity
`23bbda29cabbb774133e1eae8dc5eb7200ef6efbce6c4a430de88f5794247ca0` (SDKROOT pin per
`docs/toolchain.md`).

## Root cause

`tests/xsh/tempdir.xsh` has 22 tests; 15 did not match the reference on the
candidate before this lane. The failures came from five separate gaps:

1. **Path fields trapped at runtime.** The checker already typed `Path.parent`
   (Path), `Path.name`/`Path.ext` (Str), but `OP_FIELD_GET` in both evaluator
   loops only handled maps, variants and records. `scratch.name`,
   `fp"{scratch}/x".parent` and `scratch.parent.name` trapped with
   `field access on non-record value` (7 tests).
2. **`tempdir` checks were incomplete.** `Checker.with_expr` bound the name as
   `Path` but did not require the `at` expression to be a `Path`
   (`check.type-mismatch`), did not enforce the `fs`/`error` effects or the pure
   ban, did not reject assignment to the binding (`check.assign-let`), and
   returned `Result[...]` for a stream producer's trailing scope instead of
   treating it as a statement.
3. **Cleanup was fall-through only and lossy.** Lowering only emitted
   `OP_PATH_REMOVE_TREE` after the body, ignored its result, and did not run it
   on `return`, `break`, `continue` or producer cancellation. Removal failure on
   normal scope exit was swallowed, so `test_tempdir_removal_failure_on_exit`
   printed `body` and `never` only.
4. **Synthetic binding span broke lint.** The parser's synthetic `NK_LET`
   binding for a `tempdir` scope spanned the whole body, so the lint walker saw
   the temporary name as never used outside its declaration span
   (`lint.unused-local` on `first`).
5. **`lint.prefer-tempdir` was missing.** `xsht lint` had no
   `prefer-tempdir` rule or fix; `--fix` applied only one pass, and
   `redundant-propagation` stripped a legal tail `?` on `Result[Str]`.

## Implementation

`apps/bxsh/src/evaluator.blood`:

- `Machine.eval_path_field` implements `Path.parent` (Path), `Path.name`/`Path.ext`
  (Str) for both `eval_fn` and `eval_fn_host` field dispatch.
- `Machine.tempdir_remove_tree` returns `Result[Unit, Error]` with the path in
  the host IO message; both loops call the helpers. New logic was kept in
  helpers so `eval_fn`'s stack frame does not grow and the evaluator's 128-depth
  guard still reports `call depth exceeded` before an OS stack overflow
  (`tier_a_expect2_nested_trap_rendering_and_spans` catches that regression).

`apps/bxsh/src/lower.blood`:

- A synthetic `NK_TEMPDIR_CLEANUP` node is pushed onto `lw.defers` for the
  scope, so body defers run first and cleanup also runs on `return`,
  `break`, `continue` and stream cancellation; `Lower.expr` emits
  `OP_PATH_REMOVE_TREE` for it.
- Normal exit pops the try frame and cleanup defer, then branches on the
  removal `Result`: body failure stays primary; body success becomes
  `Err(removal error)` when removal fails; otherwise `Ok(body)`.
- `break`/`continue` no longer truncate the compile-time defer list, so a
  conditional jump followed by later statements keeps the cleanup defer.
- `Lower.expr` handles `NK_TEMPDIR_CLEANUP` (declared in `parser.blood`).

`apps/bxsh/src/checker.blood`:

- `Checker.with_expr` for `tempdir` checks the `at` expression against `Path`
  (one `check.type-mismatch` on the path), rejects assignments to the binding
  via `check.assign-let`, rejects pure functions with `check.pure-effect`, and
  requires `fs` and `error` in explicit effect clauses with
  `check.effect-violation`. A trailing stream-producer scope types as Unit.

`apps/bxsh/src/parser.blood`:

- The synthetic binding span ends at the end of the head (`tempdir NAME at
  PATH`), not the body end, so lint usage analysis sees body references.

`apps/bxsh/src/xsht_lint.blood`:

- New `lint.prefer-tempdir` rule recognizes consecutive
  `let NAME = PATH`, `NAME.remove(missing_ok: true)`, `NAME.mkdir()`,
  `defer NAME.remove(missing_ok: true)` (optional `?`) on a Path local and
  emits a fix rewriting them into `tempdir NAME at PATH { ...rest... }` with
  indentation preserved.
- `lint --fix` iterates fix passes (`xs_lint_fix_pass`, max 8) so nested
  removals settle; `redundant-propagation` now fires only on statement-position
  `Result[Unit]` calls, preserving tail `Result[Str]` propagation.
- Added `lint.prefer-tempdir` to the `--only` implemented-rule list.

Regression tests in `apps/bxsh/tests/`:

- `tempdir_construct_tests.blood` (new): checker contracts for bad path,
  immutable binding, escaped name, missing effect, pure ban, and value-scope
  acceptance.
- `fs_tempdir_tests.blood`: runtime Path fields and cleanup on early return and
  value scope.
- `xsht_lint_fmt_tests.blood`: `lint.prefer-tempdir` warning count and exact
  fixed output (including tail `?`).

## Before / after

Targeted frontier `tests/xsh/tempdir.xsh` (`--baseline
apps/bxsh/compat/frontier/baseline.json --jobs 1 --timeout 300 --memory-mb 8192`):

| run | tests | matched | differ | problems | protected in scope | regressed |
| --- | --- | --- | --- | --- | --- | --- |
| before | 22 | 7 | 15 | [] | 7/12958 | [] |
| after | 22 | 22 | 0 | [] | 7/12958 | [] |

Before failure details included 7 `field access on non-record value`,
`test_tempdir_at_script_top_level` (`test.expect` mismatch),
`test_tempdir_formats_and_lints_as_written` (missing `lint.prefer-tempdir` and
spurious `unused-local`), `test_tempdir_name_is_immutable_and_scoped_to_the_body`
(missing `:2:`), `test_tempdir_needs_the_fs_effect` (`status != 0` failed),
`test_tempdir_path_must_be_a_path` (missing `check.type-mismatch`),
`test_tempdir_producer_keeps_its_directory_between_pulls` (stream body type
mismatch), `test_tempdir_removal_failure_on_exit` (`lines.len() == 4`), and
`test_tempdir_removes_the_directory_however_the_body_leaves`
(`! target.exists()`). After the lane all 22 rows match with
`matched_by_outcome.passed == 22`.

Checks:

- `apps/build`: store HIT `23bbda29…`, `xsh` and `xsht` built, rc=0.
- `stage4 --json check`: `ok: true`, `diagnostics: []` for bxsh, bxsht,
  compress, formats, unicode, xz.
- `stage4 --json test bxsh`: `picked=434 executed=434 passed=434 failed=0
  skipped=0 refused=0 omitted=0`, `ok: true` (includes the 4 new tests).

Oracles:

- s1: 7/7 `match`, `pass: true`, `problems: []`.
- x12a: 2/2 `match`, `pass: true`, `problems: []`.
- argv: 12/12 `match`, `pass: true`, `problems: []` (an initial run launched
  concurrently with the full test suite hit a transient `invalid-reference` on
  `x10cli-argv-startup`; the isolated rerun matched all 12).

Extra targeted check on `tests/xsh/tempdir-scopes.xsh`:

- 6 tests: 3 matched, 3 differ, `problems: []`; protected `in_scope=2
  matched=2 regressed=[]`. The formerly differing non-protected producer row
  now matches.

## Reproduction

```sh
# build
env HOME="$PWD/.work/home" TMPDIR="$PWD/.work/tmp" \
    XDG_CACHE_HOME=/Users/josh/repos/laputa-systems/transfusion/.work/cache \
    TRANSFUSION_CACHE=/Users/josh/repos/laputa-systems/transfusion/.work/cache \
    TRANSFUSION_TMP="$PWD/.work/tmp" \
    TRANSFUSION_DEV_STORE=/Users/josh/repos/laputa-systems/transfusion/.work/cache/devbuild \
    BLOOD_COLOR=never \
    SDKROOT=/Applications/Xcode.app/Contents/Developer/Platforms/MacOSX.platform/Developer/SDKs/MacOSX.sdk \
    sh bootstrap/buildlib-tasks build.xsh run apps/build

# targeted frontier
env HOME="$PWD/.work/home" TMPDIR="$PWD/.work/tmp" BLOOD_COLOR=never \
  python3 /Users/josh/repos/laputa-systems/transfusion/scripts/frontier.py run \
    --candidate "$PWD/.work/chain/out/xsht" --candidate-xsh "$PWD/.work/chain/out/xsh" \
    --source /Users/josh/repos/laputa-systems/transfusion/.work/xsh-ref \
    --file tests/xsh/tempdir.xsh \
    --baseline /Users/josh/repos/laputa-systems/transfusion/apps/bxsh/compat/frontier/baseline.json \
    --jobs 1 --timeout 300 --memory-mb 8192 --out-dir "$PWD/.work/tmp/front-final"
```

## Gaps

- Did not run the full 10,893-id landing gate (per lane brief); validation is
  the targeted `tests/xsh/tempdir.xsh` frontier plus the oracles above.
- `tests/xsh/tempdir-scopes.xsh` still has 3 non-protected differing rows:
  `test_tempdir_and_item_blocks_format_stably` (formatter item-block tempdir),
  `test_tempdir_is_contextual_and_checked` (block-param parse diagnostic and
  contextual checks), and `test_tempdir_removes_on_return_loop_control_and_failure`
  (`failed is Err(_)`).
- Removal failure on early `return`/`break`/producer cancellation is performed
  but its error is not surfaced (only normal scope exit turns removal failure
  into the scope's error); body failure stays primary as required.
- Other lint rules (including `lint.prefer-tempdir-scope`) remain out of scope.
