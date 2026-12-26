# Repomod runtime lane — host/std surface and CLI dispatch (P1 gap 2–3)

## Scope

- Host/target: macOS arm64 (`aarch64-apple-darwin`) only. Linux, musl and ELF are
  unrun and unqualified.
- Branch: `lane/repomod-runtime`; base `origin/main` `f779e136` (after merging
  PR #47 frontier-check2, #48 frontier-eval, #49 repomod-cli parser grammar and
  #50 frontier strict-failure judge into the lane's start point).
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
  - CLI runtime (`x12a_cli_dispatch`): longest-prefix command matching, fallback
    root `cli main(...arguments: List[Str])`, option/flag/positional parsing,
    computed defaults via generated `__cli_default__*` functions, `--help`,
    missing/unknown subcommand usage on stderr exit 2, returned Err exit 1,
    full handle cleanup so `outcome.clean` holds.
- `apps/bxsh/src/x12a_std.blood`
  - Ordered-key JSON encoder (compact, UTF-8 passthrough for non-ASCII, control
    escapes matching the reference), minimal general TOML decoder with
    `declared_keys`, recursive backtracking regex engine with inline flags
    (`(?u)`, `(?i)`), non-capturing groups, Unicode shorthands `\d \w \s`,
    classes/ranges, lazy quantifiers and captures, `fs.children` records
    `{path,name,kind,size}`, `glob` walker, Path string helpers, sorted Set
    helpers, stdin UTF-8 reader with Rust-compatible invalid-UTF-8 message and
    `idle` error formatting helpers.
- `apps/bxsh/src/checker.blood`
  - Option display allowance, `Path / Str` join typing, record/variant
    `T -> Option[T]` coercion, typed-let Option coercion, Path method typing
    (`name`, `ext`, `relative_to`, `glob`, `exists`/`is_file`/`is_dir`/`is_symlink`
    as `Result[Bool, Error]`, `resolve`), Set methods, Status Result typing,
    `FsEntry` record fields, `codec`/`toml`/`regex.compile`/`fs.children` module
    signatures and runtime-module registration, map-comprehension key/value
    typing (key variable local slot recorded for lowering).
- `apps/bxsh/src/lower.blood`
  - `Path / Str` join lowering, return/let/call/record/variant/list/comprehension
    Option coercion, pipeline stages (`sort`, `sort-by`, `map`, `par-map`,
    `where`, `each`, `collect`) lowered to runtime selectors, `e"NAME"` literal
    lowering to the env Result lookup, record spread lowering inherited from main,
    map comprehension key-expression and value lowering, synthetic CLI default
    functions lowered like ordinary function bodies.
- `apps/bxsh/tests/repomod_runtime_tests.blood` — 7 new seeded tests with
  positive and negative controls.
- `apps/bxsh/tests/ownership_tests.blood` — updated one expected message from
  the placeholder `"fs-read failed"` to the reference-shaped
  `"missing.txt: No such file or directory (os error 2)"` (strengthens the
  assertion to match the reference).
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
| `p_rx` | `(?u)`/`(?i)`, captures, classes, lazy `--times`? (`(?u)` subjects) | stdout identical |
| `p_sort` | `sort`, `sort-by(fn)`, `collect` | stdout identical |
| `p_set` | `set.from`, `set.empty`, `len`, `is_empty`, `to_list`, `add`, `remove` | stdout identical |
| `p_set2` | Set iteration/display of `Any` element | candidate rejected `f"{x}"` on `Any` (gap: Set element type erased; display of `Any` is refused per checker contract) |
| `p_jsonenc` | `codec.encode("json", ...)` for records/maps/lists/scalars/Unicode/escapes/null/Option | stdout identical |
| `p_env3` | `e"NAME"`, unset Result error, empty value, `??` | stdout identical |
| `p_rec` | record ctor/shorthand/spread | stdout identical |
| `p_fs` | `fs.children` (`path`/`name`/`kind`/`size`), recursion, `read_text`, `relative_to`, `resolve`, `glob` | stdout identical |
| `p_glob2`, `p_glob3` | glob hidden files, `*`, `**`, `?`, `[...]` | stdout identical |
| `p_fs2` | env/fp/f-string/basic interpolation | stdout DIFF on nested `f"fp3={fp"x/{s}.toml"}"`: candidate prints `x/` (parser lane nested interpolation; see gaps) |
| `p_errs` | malformed JSON/TOML/codec error messages | wording diffs only (exit 0 both): JSON `"expected object key"` vs `"expected map key"`, TOML line suffix, codec format message |
| `p_readerr` | missing Path `read_text` error | candidate `path: No such file or directory (os error 2)` identical after fix; `read_bytes` not implemented (existing gap, probe stops on it) |
| `p_status` | Status methods and run.capture | probe shape uses `if let Ok(run.capture)`, which the existing checker types as `RunResp` not `Result` (existing gap); direct `r.status.exited_with` forms pass |
| `cli1` (13 arg vectors) | `cli main` command dispatch: root fallback, greet options/flags/defaults, unknown fallback, group subcommand, extra positional usage, `--help` | stdout/stderr/exit identical for all 13 |
| `cli2` (7 arg vectors) | no fallback: missing/unknown subcommand usage, missing required argument usage, `--help`, command `-h` | identical for all 7 |
| `cli3` (3 arg vectors) | root `cli main()` body, extra positional usage, `--help` | identical for all 3 |

## Tests and gates

- `stage4 --json check` (in `<WT>/.work/chain/apps-ws`, `BLOOD_STD_STORE=<WT>/.work/chain/dev-std-store`,
  `BLOOD_OBJ_CACHE=0`): `ok: true`, `diagnostics: []` (0 diagnostics).
- `stage4 --json test bxsh` uncached: `test-bxsh.json`; 86 picked / 86 executed
  (67 existing + 7 new repomod runtime tests + 12 other merged tests), 86 passed,
  0 failed, 0 skipped, 0 refused (`ok: true`).
- S1 oracle: `verify-s1.json`, `pass: true`, 7 cases (`match` 7).
- x12a: `verify-x12a.json`, `pass: true`, 2 cases (`match` 2).
- x10cli argv: `verify-argv.json`, `pass: true`, 12 cases (`match` 12); the first
  attempt hit one transient `ProcessLookupError ... setup-error` on the candidate
  (`x10cli-argv-dashdash-a-dash-b`), clean on retry.
- Scoped protected check (199 sorted unique file prefixes from
  `apps/bxsh/compat/frontier/baseline.json`, 610 protected ids, 2,477 reference
  tests): `protected-summary.json`.

## Gaps / unsupported / deferred

- Nested f-string interpolation of a `fp"..."` literal inside an outer `f"..."`:
  candidate loses the inner path interpolation (`f"fp3={fp"x/{s}.toml"}"` prints
  `x/` instead of `x/a/b.toml`). This is a parser lexical-fragment issue (not in
  this lane's owned files); Repomod `language_sources.xsh` uses
  `f"{fp"{item.key}".relative_to(root)}"`, so that line is the next blocker for the
  `languages` workload after CLI/runtime.
- Set element type is erased to `Any` in `to_list()`/iteration; displaying a
  `Set[Int]` element in an f-string is rejected by the `Any` display rule
  (`p_set2`). Repomod uses Set values through sort-by/contains/len only.
- JSON/TOML decode error message wording differs from the reference
  (`expected object key` vs `expected map key`, TOML ` at line N` suffix, unknown
  codec format string). No pinned workload output compares these strings.
- `json.require` schema validation keeps existing behavior (record fields
  required including optional ones unless value is `null`; main's checker
  supports `require` on `Map[...]`/record targets; probe `p_json` matches
  reference's require-target diagnostic).
- `run.capture` typed as `RunResp` rather than `Result[RunOutput, Error]`
  (pre-existing checker/main behavior); `try run.capture`/`guard let` fallback
  paths and `?` forms work in probes (`p_run`), bare `if let Ok(run.capture)` does not.
- `Path.read_bytes`, `fs.walk`, `fs.files` and other APIs outside the Repomod
  runtime list keep main's existing behavior.
- `test.expect` option enforcement and `test.*` `error_kind` lowering are owned
  by `lane/frontier-failclosed`; this lane did not touch them.
- No full Repomod D10 workload replay was run in this lane beyond staging the
  pinned sources; the `languages` nested-interpolation parser gap above remains.
