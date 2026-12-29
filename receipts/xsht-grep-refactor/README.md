# Lane xsht-grep-refactor — `xsht grep` / `xsht refactor` / parse-only `xsht desugar`

## Root cause

`bxsht_run_wall` dispatched `grep`, `refactor`, `desugar`, `ast`, `grammar`,
`highlight`, `profile`, `ir-tags` through the `xs_is_reference_command` catch-all,
which printed the help page for first-argument `--help` and otherwise returned
`xsht: bxsh.unsupported` (status 2). The candidate had neither an AST pattern
matcher nor a span-based replacement writer, so all 43 rows of
`tests/xsh/grep-tool.xsh` failed before reaching their assertions.

## Implemented surface

- `apps/bxsh/src/xsht_grep.blood` (new):
  - Structural matcher over the candidate `Program` AST arena: metavariables are
    ASCII uppercase/underscore identifiers bound to target source spans and
    checked for source-text consistency when repeated.
  - Expression matching covers identifiers/literals (int, float, duration ms
    value, string decoded text, regex raw content across delimiter spellings,
    bytes, path/glob/env), calls and argument forms (positional, named, comma
    pun, `@` splice and `...` named spread with distinct identity), field access,
    binary/unary ops, postfix `?` propagation/guard chains, indexing and slices
    (presence bits), lists with splice distinction, records (named, string key,
    computed `[key]`, dotted path key, spread, comprehension flag), pipelines,
    `is` patterns (wildcard, binding, literals, alternation, alias, list with
    rest, family variants), `match` arms/guards/else, `try` blocks and `retry`
    (delay list/backoff mode, optional `on` pattern, context block), context
    scopes (`env`/`cd`/`ctx`), and `with` resource scopes in statement and value
    position (binding-name metavariable wildcard, block tail metavariable).
  - Replacement rendering takes the replacement pattern's source slice and
    substitutes bound metavariable spans with captured target text, then applies
    non-overlapping span edits (sorted, first-per-start deduplicated) or writes
    the file unless `--dry-run`.
  - `xsht grep PATTERN [FILE...]`: uses `xs_tool_discover` (honors
    `xsht-config.ini` includes/excludes), prints `file:line:line_text` per match
    and `N match(es)`, exits 0/1 (2 on errors), skips files with parse
    diagnostics.
  - `xsht refactor [--dry-run] PATTERN REPLACEMENT [FILE...]`: prints
    `file:line: old_line` / `      -> new_text` per change and
    `N change(s)[ (dry run)]`, exits 0/1 (2/4 on errors).
  - `xsht desugar PATH...`: parse-only implementation for `assert_parses`
    (exit 0 with empty stderr on parse-clean source, rendered parser diagnostics
    otherwise).
- `apps/bxsh/src/bxsht_runner.blood`: dispatch `grep`/`refactor`/`desugar` out of
  the unsupported catch-all (help pages still work).

## Verification

Build (offline store HIT identity `23bbda29cabbb774133e1eae8dc5eb7200ef6efbce6c4a430de88f5794247ca0`):
`apps/build` rc 0, `bxsh` and `bxsht` check diagnostics `[]`.

Targeted frontier (`tests/xsh/grep-tool.xsh`):
```sh
python3 <MAIN>/scripts/frontier.py run \
  --candidate "$PWD/.work/chain/out/xsht" --candidate-xsh "$PWD/.work/chain/out/xsh" \
  --source "<MAIN>/.work/xsh-ref" --file tests/xsh/grep-tool.xsh \
  --baseline <MAIN>/apps/bxsh/compat/frontier/baseline.json \
  --jobs 1 --timeout 300 --memory-mb 8192 --out-dir "$PWD/.work/tmp/grep-frontier2"
```
Before: 0/43 rows matched (all 43 failed with `xsht: bxsh.unsupported`, strict-v2
baseline evidence). After: `reference=43`, `matched=43`, `passed=43`, `differ=0`,
`unmatched=0`, `problems=[]`, `protected.regressed=[]` (`in_scope=0`,
`out_of_scope=12828` because of the file filter).

Oracles: s1 7/7 match `problems: []`; x12a 2/2 match; argv 12/12 match.

Apps check:
`stage4 --json check` → `ok: true`, `diagnostics: []` (0).

`test bxsh`: `passed: 425`, `failed: 0`, `skipped: 0`.

Spot-run candidate vs reference `.work/ref/xsht` (same sample file):
`xsht grep 'list.len(EXPR)'` prints
`.work/tmp/smoke/a.xsh:1:let n = list.len(xs)` and `1 match`, rc 0, identical to
the reference. Record-label `grep`/`refactor` and list-splicing cases
(`[@EXPR]` vs `[EXPR]`) were also compared; candidate and reference agree.

## Gaps / next steps

- Other reference commands remain stubbed: `ast`, `grammar`, `highlight`,
  `profile`, `ir-tags`, `runtime-stats`.
- `xsht desugar` is parse-only: it does not print desugared output, so desugar
  output tests outside `grep-tool.xsh` are unaffected/not fixed.
- `grep` does not implement the `for NAME in ITER` head pattern form.
- Some candidate AST pattern forms are partial: f-string/path-format literals,
  list/map comprehension patterns, `enum`/`run`/`if`/`while` as pattern roots,
  typed conversions, record shorthand vs explicit named distinction, and
  `PK_FAMILY` field-children comparison.
- Replacement rendering preserves the replacement template's source spelling
  instead of reference structural re-rendering plus redundant-paren removal;
  emitted source is parse/check-clean for the covered surface but may keep extra
  parentheses in unusual templates.
- Error message text for malformed patterns/files is approximate rather than
  byte-identical to the reference.
