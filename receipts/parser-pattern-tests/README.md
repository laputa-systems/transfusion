# Lane parser-pattern-tests — parser, pattern and block-parameter diagnostics

Base: `origin/main` `8c962ee6` (13,181-row strict-v2 baseline). Worktree
`.work/wt/parser-pattern-tests`, branch `lane/parser-pattern-tests`.
macOS arm64 only; no cross-build qualification is claimed.

## Build

`apps/build` with `SDKROOT` per `.work/briefs/common.md`, offline shared store:

- `dev-store HIT` identity
  `23bbda29cabbb774133e1eae8dc5eb7200ef6efbce6c4a430de88f5794247ca0`
- final `bxsh.main` (`out/xsh`) and `bxsht.main` (`out/xsht`) built with `rc=0`
  (last build elapsed 87 s, total).

## Root causes and fixes

- **Dot-enum pattern vs control-body brace (`tests/xsh/pattern-tests.xsh`, 26
  refused rows).** `Parser.parse_pattern_old` treated any `{` after `.Name` as
  a record payload, including `{}` and `{ true }`, so
  `if missing is .Missing {} else {` and
  `if missing is .Missing { true } else { false }` failed at the `if` body
  (`parse.unexpected-token`) or labelled `true` as a keyword record field.
  Head contexts now use the reference payload test (`Ident :`, `..`, or empty
  `{}` followed by `{`/`,`/`)`); non-head contexts keep the record fallback.
  Payload forms `Err(Failure.Missing {detail})` and `.Missing {message: "m"}`
  still parse.
- **Negative literal patterns.** The parser wrote negative float/duration text
  into `ast_a`, overwriting `PK_LIT` and leaving `ast_b` zero. It now stores
  the combined negative text in `ast_b`; `assert offset is -2.5` and
  `match -3 { -2 | -3 => ... }` check and lower.
- **Pattern-test checks.** Added `parse.pattern-test-alternation`,
  `check.pattern-test-binding` (nested bindings in pattern tests),
  `check.pattern-arity` (childless `Ok` on non-Unit `Result`),
  `check.pattern-capitalized-binding` (capitalized binding instead of a
  variant/facet), builtin bare facet patterns as `PK_IS` facet targets, and
  `check.pattern-test-ambiguous` for a name that resolves as both a facet and
  a user type. Multiline `if let`/`while let` heads skip line breaks around
  the pattern and `=`.
- **Block parameters and handlers.** `parse.block-params` for empty `||` block
  parameters (lexer `SYM_OROR` token) and `check.block-params` for value blocks
  that receive parameters (`for` body, `if`/`else`, `defer`).
  `check.handler-block-params` for more than one error-handler parameter,
  duplicate handler parameter names, immutable handler parameter assignment
  (`check.assign-let`), and `check.standard-module-shadow` for a handler
  parameter shadowing a standard module name (`fs`).
- **Block header migration.** `parse.block-header-migration` for
  `else |name| {`; `xsht_lint` converts that parser diagnostic into
  `lint.block-header` with a fix that moves the header inside `{`. `--fix`
  validates the fixed source through `load_program` (so imports resolve) and
  refuses to write on comments, unrelated parse errors or check errors. File
  discovery for an explicit directory now checks skipped segments relative to
  the argument, so directories under hidden paths are not dropped.
- **Other parser/checker diagnostics.** `parse.with-handler` for
  `with ... else { ... }`; `parse.bare-path-literal` for `/tmp/x` and `./x`
  (including a newline-continuation guard for leading `./`);
  `parse.set-literal` for expression braces with a top-level comma or inline
  `for` (guarded against statement-leading keywords, `;`, `|`);
  `check.for-iterator` with the reference message for non-iterable `for`
  sources; `check.unresolved-proc-command` for `proc .name` command position;
  `check.bare-print-ident` for bare `.field` print items; and
  `lint.redundant-command-interpolation` restricted to call expressions so it
  does not rewrite `print ${record.field}`.

Files changed: `apps/bxsh/src/parser.blood`, `checker.blood`,
`xsht_lint.blood`, `xsht_tool.blood`; tests in
`apps/bxsh/tests/frontier_parse_tests.blood` and
`frontier_check2_tests.blood`.

## Verification

Targeted protected-baseline frontier (each file run separately, `--jobs 1
--timeout 300 --memory-mb 8192 --baseline <MAIN>/apps/bxsh/compat/frontier/baseline.json --file tests/xsh/<file>.xsh`):

```
python3 <MAIN>/scripts/frontier.py run --candidate "$PWD/.work/chain/out/xsht" --candidate-xsh "$PWD/.work/chain/out/xsh" \
  --source <MAIN>/.work/xsh-ref --baseline <MAIN>/apps/bxsh/compat/frontier/baseline.json \
  --file tests/xsh/pattern-tests.xsh --jobs 1 --timeout 300 --memory-mb 8192 --out-dir "$PWD/.work/tmp/final6-pattern-tests"
```

| File | Baseline matched / total | Final matched / total | Final detail | `problems` / `protected.regressed` |
| --- | ---: | ---: | --- | --- |
| `tests/xsh/pattern-tests.xsh` | 0 / 26 (26 refused `parse.unexpected-token`) | **12 / 26** | 14 `outcome/passed-to-failed` assertion failures; 0 refused | `[]` / `[]` |
| `tests/xsh/block-parameters.xsh` | 3 / 9 | **9 / 9** | all match | `[]` / `[]` |
| `tests/xsh/parser-forms.xsh` | 31 / 35 | **35 / 35** | all match | `[]` / `[]` |
| `tests/xsh/pattern-conditionals.xsh` | 14 / 19 | **14 / 19** | 5 assertion failures | `[]` / `[]` |

Net: **+22 matched protected rows** across the four touched files (48/89 -> 70/89);
all 26 previously refused pattern-tests rows now parse/check.

Oracles (`scripts/oracle.py verify`, reference dir `<MAIN>/.work/ref`, candidate dir
`$PWD/.work/chain/out`):
- s1: `pass: true`, `verdicts: {"match": 7}`, `problems: []` (7/7)
- x12a: `pass: true`, `verdicts: {"match": 2}`, `problems: []` (2/2)
- argv: `pass: true`, `verdicts: {"match": 12}`, `problems: []` (12/12)

Other checks on the final tree:
- apps check: `stage4 --db <WT>/.work/chain/db-pp-check3 --json check` from
  `.work/chain/apps-ws` -> `ok: true`, 0 diagnostics, rc 0.
- `test bxsh`: `stage4 --db <WT>/.work/chain/db-pp-test5 --json test bxsh` ->
  `ok: true`, `passed: 446`, `failed: 0`, `executed: 446`, `refused: 0`, rc 0.
- Regression tests added in `frontier_parse_tests.blood`
  (`frontier_parse_pattern_diagnostic_contracts` and new `accepts_parse` /
  `rejects_parse` cases): payload-less dot-enum if/while heads, negative
  float patterns, multiline `while let`, bare paths, set literals, empty block
  pipes, `with` handler, block-header migration, pattern-test alternation and
  binding rejection, capitalized pattern binding, handler/block parameter and
  standard-module-shadow checks. `frontier_check2_tests.blood` updated to the
  reference `check.for-iterator` code/message.

## Negative controls

The new parser tests reject each new diagnostic (`parse.bare-path-literal`,
`parse.set-literal`, `parse.block-params`, `parse.with-handler`,
`parse.block-header-migration`, `parse.pattern-test-alternation`); the checker
tests reject pattern test bindings, capitalized pattern bindings, childless
`Ok` arity, handler block params, value-block params and standard-module
shadowing. The protected frontier baseline reports `protected.regressed: []`
and `problems: []` for every touched file.

## Gaps

`tests/xsh/pattern-tests.xsh` still has 14 differing assertions: 3 need the
missing `lint.boolean-pattern-test` rule; 1 formatter retains ` is List[Int]`
failure; 2 need `check.pattern-type` static type-pattern enforcement (kept out
to avoid changing existing local semantics); 1 needs `check.pattern-test-ambiguous`
coverage beyond the alias case; and the rest are runtime facet/type-pattern
semantics (`NotFound?` facet type annotation, imported module facets
`lib.Transient`, facet matching in guards/match arms, generic `List[Str]`
type tests, runtime nominal tag tests, facet narrowing output).
`tests/xsh/pattern-conditionals.xsh` still has 5 failures (missing
`lint.pattern-conditional` rule, irrefutable/leaking capture checks,
formatter one-line `while let` output, and facet `if let is NotFound`
matching). `tests/xsh/mistakes.xsh` (10 rows) was not reached in the time box.
The full 13,181-row strict-v2 sweep was not run by this lane; the captain runs
the frontier pair.
