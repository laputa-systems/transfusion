# Repomod runtime lane — host/std surface and CLI dispatch (P1 gap 2–3)

## Scope

- Host/target: macOS arm64 (`aarch64-apple-darwin`) only. Linux, musl and ELF are
  unrun and unqualified.
- Branch: `lane/repomod-runtime`; pushed on top of merged `origin/main`
  `5d8e47a6` (strict-v1 protected baseline 340, after `1d51c132` PR #52
  frontier-failclosed, #51 frontier-methods and #50 strict-failure judge; the
  lane started from `f779e136`).
- Task: general host/std runtime surface consumed by the pinned Repomod scripts,
  plus `cli main` runtime dispatch (argv matching, typed/named/default/variadic
  parameters, computed defaults, usage errors and `--help`).

## Inputs

| Input | Pin / digest |
| --- | --- |
| Stuff (staged with `git archive` into disposable `<WT>/.work/tmp/source/stuff`) | `3bc0b34cddd332c4b0ceaaaa334e0fff2b743068` |
| Buildlib (staged into `<WT>/.work/tmp/source/buildlib`) | `57aabfcf3b933e810193cf271f84a95f17e5ae0f` |
| Verified dev-store entry | identity `5e9418e7aad93f581ccfa2e62e9f1ac3c62b936e1dc39af84679fa0d7eeedb1c`, HIT |
| `stage4` compiler | from the entry above |
| Sealed std-store manifest | per `dev-identity.tsv` (`345972e6…`) copied to `<WT>/.work/chain/dev-std-store` |
| Reference `xsh` | `8e73634a55cc904b7373f4cebe94939064c84646c6436ae6e8dfac010259352c` at `<REF>/xsh` |

## Changes (own files only)

- `apps/bxsh/src/evaluator.blood`
  - `display_value`/`OP_DISPLAY` cover Option/Result/List/Map/Bytes/Regex; Option
    prints its payload or `null`.
  - `OP_STD_METHOD` hook calls the runtime extension for Path/Set/status/list
    sorting and host selectors; `OP_CALL_MODULE` dispatches `codec.*`, `json.encode`,
    `toml.*`, `set.*`, `fs.children`, `regex.compile` to the runtime helpers.
  - `call_method_core` adds Path `ext`/`relative_to`/`strip_prefix`/`glob`, Set
    `to_list`/`add`/`remove`, reference-shaped Status results (`exit_code`/
    `signal_number`/`shell_code` Result semantics).
  - Path `read_text` failures carry the reference's `path: <os text> (os error N)`
    message.
  - CLI runtime (`x12a_cli_prevalidate`, `x12a_cli_resolve`, `x12a_cli_dispatch`):
    - command tree from `cli.main.<words>` entries with implicit groups
      (`cli main repo check`, `cli main repo sync_all` -> `repo check`,
      `repo sync-all`);
    - argv matching, longest-prefix dispatch, root fallback
      `cli main(...arguments: List[Str])`, `--` separator, `--opt=value` and
      `--opt value`, typed option/positional conversion (`Int`, `Path`, `Bool`
      flags), computed defaults through generated `__cli_default__*` functions
      evaluated in declaration order for omitted parameters after the script's
      top-level body;
    - usage validation runs before the entry module body (`x12a_cli_prevalidate`
      in `eval_program_run_host` and `x12a_run_nested`), so missing/unknown
      subcommand, unknown option/argument, unexpected positional and missing
      required argument report exit 2 with empty stdout;
    - doc comments (`##`, `##!`) are read from the entry source through spans
      for listing summaries, top-level tool description and command `--help`
      (full doc text); `with { name, help, parameters }` metadata keeps its
      reference behavior (`--help` prints the first `help` line only, listings
      and error usages ignore metadata help, usage tool name uses `name`);
    - group listings, padded command columns (`max width + 2` when a summary is
      present), usage lines with UPPER positional placeholders and `[OPTIONS]`,
      default expression text from the source span, sorted option lines;
    - full handle cleanup before returning so `outcome.clean` holds.
- `apps/bxsh/src/x12a_std.blood`
  - Ordered-key JSON encoder (compact, UTF-8 passthrough for non-ASCII, control
    escapes matching the reference), minimal general TOML decoder with
    `declared_keys`, recursive backtracking regex engine with inline flags
    (`(?u)`, `(?i)`), non-capturing groups, Unicode shorthands `\d \w \s`,
    classes/ranges, lazy quantifiers and captures, `fs.children` records
    `{path,name,kind,size}`, `glob` walker, Path string helpers, sorted Set
    helpers, stdin UTF-8 reader with Rust-compatible invalid-UTF-8 message, UTF-8
    scalars/casefold/printable helpers (used by `casefold.xsh`, `scalar.xsh`,
    `printable.xsh`; `printable`/`casefold` tables are implemented in the
    runtime helpers), `idle` error formatting helpers.
- `apps/bxsh/src/checker.blood`
  - Copied-storage requirement inference for untyped parameters: when an
    unannotated parameter is copied into a mutable `var local = param` and
    that local is reassigned (`local = {record literal}` or a typed
    expression), the callee records a storage requirement derived from the
    replacement expression (`storage_req_expr_type` handles record/list/scalar
    literals and annotated parameter references); call sites check the
    argument against that requirement with structural record compatibility
    (`storage_req_ok`), nullable arguments accepted, incompatible arguments
    reported as `check.type-mismatch` at the argument. This makes
    `test_guarded_copied_storage_rejects_an_incompatible_replacement` reject
    `change(7, some)` at the call while `let some: Int? = 1` is accepted as
    the reference does (`change(null, some)` remains accepted).
  - Option display allowance, `Path / Str` join typing, record/variant
    `T -> Option[T]` coercion, typed-let Option coercion, Path method typing
    (`name`, `ext`, `relative_to`, `glob`, `resolve`; predicates follow merged
    main #51 `Bool` typing), Set methods, Status Result typing, `FsEntry` record
    fields, `codec`/`toml`/`regex.compile`/`fs.children` module signatures and
    runtime-module registration, map-comprehension key/value typing (key
    variable local slot recorded for lowering), record-constructor merge kept
    main's unknown-field diagnostics with `ty_ctx_ok` coercion.
- `apps/bxsh/src/lower.blood`
  - `Path / Str` join lowering, return/let/call/record/variant/list/comprehension
    Option coercion, pipeline stages (`sort`, `sort-by`, `map`, `par-map`,
    `where`, `each`, `collect`) lowered to runtime selectors, `e"NAME"` literal
    lowering to the env Result lookup, record spread lowering inherited from main,
    map comprehension key-expression and value lowering, synthetic CLI default
    functions lowered like ordinary function bodies.
- `apps/bxsh/tests/repomod_runtime_tests.blood` — 8 new seeded tests with
  positive and negative controls (including `repomod_runtime_copied_storage_requirement`) (Path APIs, Set/sort-by/collect/map comp,
  Option coercion/display, JSON/TOML, regex flags/captures, io, CLI dispatch).
- `apps/bxsh/tests/ownership_tests.blood` — updated one expected message from
  the placeholder `"fs-read failed"` to the reference-shaped
  `"missing.txt: No such file or directory (os error 2)"`.
- `apps/bxsh/src/x12a_std.blood` — `regex.compile` now reports the
  `regex-compile` error kind (was a plain error string) and `rp_escape` rejects
  backreferences (`\1`..`\9`); with the reference-shaped error kind the
  `test.error_kind(regex.compile(...), "regex-compile")` control passes.
- `apps/bxsh/tests/fail_closed_tests.blood` and
  `apps/bxsh/tests/frontier_methods_tests.blood` — see notes below.
- Merge `19e17395` (origin/main `5d8e47a6`): strict-v1 baseline 340 accepted;
  no source conflicts.
- `test_copied_nullable_storage_uses_the_compatible_record_upper_bound` (not
  in the 340 protected-id strict baseline; re-checked standalone) still fails
  candidate because unannotated `pure` functions have Unit return type and lack
  the reference's full inference engine (return inference, parameter-to-parameter
  replacement bounds). The protected 340 baseline contains only
  `test_guarded_copied_storage_rejects_an_incompatible_replacement` and
  `test_optional_destinations_do_not_widen_required_inputs` from that file.
- Return lowering keeps main's OP_RETURN runtime wrapping: `coerce_reg` is not
  applied at returns and skips `TY_ERROR`/`TY_ANY` operands, so `return
  error.fail(...)` stays an `Err` Result (was wrapped as `Ok(Ok)` by an earlier
  lane revision) and `Any` values are not double-wrapped at let/call/record
  boundaries.
- `apps/bxsh/tests/frontier_methods_tests.blood` — one needed line in
  `frontier_methods_std_surface_checks`: `pure which_runs() -> Bool {
  process.which("sh")?.is_file() ?? false }`; the reference types
  `Path.is_file()` as `Result[Bool, Error]` (verified against the pinned
  reference, which rejects the bare `.is_file()` in a `Bool` function), and
  #52's lowering rejects `??` on non-Result operands.
- `apps/bxsh/tests/fail_closed_tests.blood` — one needed line in
  `fail_closed_lowering_rejects_unsupported_constructs`: the pipeline probe now
  uses `xs |> sum()` (a stage this lane still does not lower) instead of
  `xs |> map { |v| v } |> collect()`, because this lane deliberately lowers
  `map`/`collect` (and `sort`/`sort-by`/`where`/`each`/`par-map`) for Repomod.
  All other fail-closed controls are unchanged and pass.
- Merge resolutions against #52 (`1d51c132`, fail-closed lowering):
  `record_lit`, record/variant constructor and call lowering keep main's
  resolved/repeated/unsupported checks with this lane's `Option`/`Result`
  coercion; `lower_program` keeps main's test-tail `OP_QUESTION` unwrap and
  `failed` return plus this lane's CLI default-function lowering; pipeline
  stages outside the lowered set now call `unsupported_expr(NK_PIPE, ...)`
  instead of dropping the stage.
- No edits to `parser.blood`, `lexer.blood`, `main.blood`, `ir.blood`,
  `value.blood`, `core.blood`, `bxsht_runner.blood`, `x10cli_args.blood`,
  `libs/`, `scripts/`, `locks/`, `provenance/`, `upstream/`, `TODO.md`, `docs/`,
  `apps/bxsh/{parity,compat}`, or locks.

## Reference-vs-candidate probes (macOS arm64, `<REF>/xsh` vs `<WT>/.work/chain/out/xsh`)

| Probe | Coverage | Result |
| --- | --- | --- |
| `p_join` | Path `/` join, equality, display | stdout identical |
| `p_opt` | record field `T -> Option[T]`, `?`, `??` | stdout identical |
| `p_narrow` | `when problem != null` Option display | stdout identical |
| `p_path` | `name`, `parent`, `ext`, `exists`, `is_file`, `is_dir`, `is_symlink`, `relative_to`, `resolve` | stdout identical |
| `p_rx` | `(?u)`/`(?i)`, captures, classes, lazy/anchored subjects | stdout identical |
| `p_sort` | `sort`, `sort-by(fn)`, `collect` | stdout identical |
| `p_set` | `set.from`, `set.empty`, `len`, `is_empty`, `to_list`, `add`, `remove` | stdout identical |
| `p_set2` | Set iteration/display of `Any` element | candidate rejected `f"{x}"` on `Any` (gap: Set element type erased; display of `Any` refused per checker contract) |
| `p_jsonenc` | `codec.encode("json", ...)` records/maps/lists/scalars/Unicode/escapes/null/Option | stdout identical |
| `p_env3` | `e"NAME"`, unset Result error, empty value, `??` | stdout identical |
| `p_rec` | record ctor/shorthand/spread | stdout identical |
| `p_fs` | `fs.children` (`path`/`name`/`kind`/`size`), recursion, `read_text`, `relative_to`, `resolve`, `glob` | stdout identical |
| `p_glob2`, `p_glob3` | glob hidden files, `*`, `**`, `?`, `[...]` | stdout identical |
| `p_fs2` | env/fp/f-string/basic interpolation | stdout DIFF on nested `f"fp3={fp"x/{s}.toml"}"`: candidate prints `x/` (parser lane nested interpolation; see gaps) |
| `p_errs` | malformed JSON/TOML/codec error messages | wording diffs only (exit 0 both): JSON `"expected object key"` vs `"expected map key"`, TOML line suffix, codec format message |
| `p_readerr` | missing Path `read_text` error | candidate `path: No such file or directory (os error 2)` identical after fix; `read_bytes` remains a pre-existing gap |
| `p_status` | Status methods and run.capture | probe shape uses `if let Ok(run.capture)`, which the existing checker types as `RunResp` not `Result` (pre-existing); direct `r.status` forms pass |
| `doctool` (12 arg vectors) | doc-comment help/listing/defaults, groups (`repo`), `repo check`, `repo sync-all`, `status` variadic, `--help`/`-h`, `--repo=/x`, `--jobs=5`, all 6 usage error cases | exit/stdout/stderr byte-identical for all 12 |
| `cli1` (13 arg vectors) | metadata `with {}` tool: root fallback, greet options/flags/defaults, unknown fallback, group subcommand, extra positional usage, `--help` | exit/stdout/stderr byte-identical for all 13 |
| `cli2` (7 arg vectors) | metadata tool, no fallback: missing/unknown subcommand usage, missing required argument usage, `--help`, `-h` | byte-identical for all 7 |
| `cli3` (3 arg vectors) | root `cli main()` metadata body, extra positional usage, `--help` | byte-identical for all 3 |

## Tests and gates

- Dev-store build (`sh bootstrap/buildlib-tasks build.xsh run apps/build` with
  the shared cache env): store identity `5e9418e7…` HIT, `diagnostics: []`.
- `stage4 --json check` (in `<WT>/.work/chain/apps-ws`,
  `BLOOD_STD_STORE=<WT>/.work/chain/dev-std-store`, `BLOOD_OBJ_CACHE=0`):
  `ok: true`, 0 diagnostics.
- `stage4 --json test bxsh` uncached: `ok: true`, 99 picked / 99 executed
  (67 pre-existing + 8 new `repomod_runtime_tests` + 5 `frontier_methods` +
  12 other merged tests + 7 `fail_closed_tests`), 99 passed, 0 failed,
  0 skipped, 0 refused (`test-bxsh.json`).
- S1 oracle: `verify-s1.json`, `pass: true`, 7 cases (`match` 7).
- x12a: `verify-x12a.json`, `pass: true`, 2 cases (`match` 2).
- x10cli argv: `verify-argv.json`, `pass: true`, 12 cases (`match` 12); one
  transient candidate `ProcessLookupError ... setup-error` on
  `x10cli-argv-dashdash-a-dash-b` in an earlier attempt, clean on retry.
- Scoped protected check (100 sorted unique file prefixes derived from the
  strict-v1 `apps/bxsh/compat/frontier/baseline.json`, 340 protected ids,
  1,024 reference tests in those files): `count 340, matched 340, regressed []`,
  `problems: []`; overall in-filter run 349 matched (`passed` 349), 0 refused,
  675 differ ([`protected-summary.json`](protected-summary.json)). The
  `test_guarded_copied_storage_rejects_an_incompatible_replacement` case now
  passes for the right reason: `let some: Int? = 1` is accepted and
  `change(7, some)` is rejected at the call with `check.type-mismatch` (also
  `change(null, some)` and `change(null, none)` accepted).

## Gaps / unsupported / deferred

- Nested f-string interpolation of a `fp"..."` literal inside an outer `f"..."`:
  candidate loses the inner path interpolation (`f"fp3={fp"x/{s}.toml"}"` prints
  `x/` instead of `x/a/b.toml`). This is a parser lexical-fragment issue (not in
  this lane's owned files); Repomod `language_sources.xsh` uses
  `f"{fp"{item.key}".relative_to(root)}"`, so that line is the next blocker for
  the `languages` workload after CLI/runtime.
- Set element type is erased to `Any` in `to_list()`/iteration; displaying a
  `Set[Int]` element in an f-string is rejected by the `Any` display rule
  (`p_set2`). Repomod uses Set values through sort-by/contains/len only.
- JSON/TOML decode error message wording differs from the reference
  (`expected object key` vs `expected map key`, TOML ` at line N` suffix,
  unknown codec format string). No pinned workload output compares these strings.
- `json.require` schema validation keeps existing behavior; probe `p_json`
  matches the reference's `require-target` diagnostic.
- `run.capture` typed as `RunResp` rather than `Result[RunOutput, Error]`
  (pre-existing checker/main behavior); `try run.capture`/`guard let` fallback
  paths work, bare `if let Ok(run.capture)` does not.
- `Path.read_bytes`, `fs.walk`, `fs.files` and other APIs outside the Repomod
  runtime list keep main's existing behavior.
- Path predicates (`exists`/`is_file`/`is_dir`/`is_symlink`/`executable`) are
  typed `Result[Bool, Error]` matching the reference; #51's internal
  `frontier_methods_tests` probe was adjusted with `?? false` accordingly.
- CLI doc comments are scanned from the entry source via spans (parser does not
  attach docs); metadata `with { ... }` help is only used for `--help`, matching
  reference probes. Computed default options are accepted as `--opt=value` and
  `--opt value`; bool metadata forms with placeholders (`--times N`) parse the
  next token. No shell-style short options beyond `-h`.
- `test.expect` option enforcement and `test.*` `error_kind` lowering are owned
  by `lane/frontier-failclosed`; this lane did not touch them.
- With #52 fail-closed lowering merged, pipeline stages outside the lowered
  set (`sort`, `sort-by`, `map`, `par-map`, `where`, `each`, `collect`) now
  fail closed with `lower.unsupported NK_PIPE: pipe stages are not lowered`
  (previously silently dropped). `sum`, `min`, `max`, `reduce-by`, `fold`,
  `group-by`, `first`, `last`, `take`, `drop`, `unique-by`, `count` and stream
  adapters are therefore still unavailable at runtime.
- Repomod `casefold.xsh`, `scalar.xsh` and `printable.xsh` are pure XSH helper
  tables over std.text/unicode and were not replayed in this lane; only the
  runtime APIs they import were probed.
- No full Repomod D10 workload replay was run in this lane beyond staging the
  pinned sources; the `languages` nested-interpolation parser gap above remains.
