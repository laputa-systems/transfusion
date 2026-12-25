# Frontier parse lane — general XSH lexer/parser coverage

Branch `lane/frontier-parse`, rebased onto main `3f40962` (includes checker
prelude and module-root resolution from `bcf031e`). Scope is the 11,798 frozen
`refused/parse.unexpected-token` rows in
`apps/bxsh/compat/frontier/frontier.tsv.gz` (17,829 rows, 1,235 files; baseline
summary counts: matched 8, refused 17,816). Only general lexer/parser rules and
the minimal checker/lower support needed to keep new nodes traversable are
changed; no fixture special-casing and no edits under `.work/xsh-ref`.

## Result

`python3 receipts/frontier-parse/measure_parse_rows.py --json
receipts/frontier-parse/parse-rows.json` reproduces the baseline file selection
from the frozen TSV (619 files with parse refusals, 11,798 rows) and runs the
candidate `xsht check` over those source files:

| Metric | Baseline | After |
| --- | ---: | ---: |
| files with parse.refused rows | 619 | 619 |
| weighted parse rows still refused (`parse.*`/`lex.*`) | 11,798 | 0 |
| weighted rows moved off parse refusal | 0 | 11,798 |

First-cause distribution of the moved rows (candidate first diagnostic,
weighted by baseline rows; full JSON in
[`parse-rows.json`](parse-rows.json)):

| first cause | rows |
| --- | ---: |
| `check.unknown-type` | 4,712 |
| `check.unresolved-name` | 1,799 |
| `check.type-mismatch` | 1,572 |
| `check.argument-name` | 1,045 |
| clean check (no diagnostic) | 906 |
| `check.unresolved-call` | 693 |
| `check.display-conversion` | 480 |
| `check.membership-type` | 283 |
| `check.unknown-method` | 169 |
| `check.unknown-variant` | 60 |
| `check.duplicate-name` | 56 |
| `check.unknown-module-api` | 19 |
| `check.not-callable` | 4 |

No frozen target file now fails in the lexer or parser. The remaining
first causes are checker/runtime coverage gaps (stdlib module APIs, record and
generic inference, and evaluator semantics for new forms), not syntax refusals.

## Seeded tests and negative controls

`apps/bxsh/tests/frontier_parse_tests.blood` adds six native Blood tests:
numeric/string literal forms (floats, exponents, durations, size suffixes,
triple f-strings, raw/path/bytes), token value checks (`1KiB=1024`, `2s=2000ms`,
`10ms=10`, `5KB=5000`, float `1.5`), casts/pipelines/assignments,
patterns/destructuring/qualified error variants, scopes/declarations, and 12
negative controls that must still reject malformed input (including
`lex.invalid-float` and EOF/missing-delimiter parse errors).

`test bxsh` through the pinned stage4 compiler: **51 picked, 40 executed, 11
cached, 51 passed, 0 failed, 0 refused, 0 skipped**. Six passing tests are
`frontier_parse_*`; the rest are existing ownership and checker-prelude tests.
Full summary: [`blood-tests.json`](blood-tests.json).

## Gates

- Warm build (`apps/build`): `verified store HIT`, rc 0.
  Candidate binaries:
  - `xsh` SHA-256 `0e11deea5514acb5b4b693ea67f14f3141a332018389c9a93e252b899236811a`
  - `xsht` SHA-256 `c76a7b1cea7f9efb0ef26089debc59834e571d6d121d3e60a29bece7c592aad4`
- S1 oracle verify: `pass: true`, `verdict_counts: {"match": 7}`, no problems
  ([`oracle-verify.json`](oracle-verify.json), [`oracle-verify.log`](oracle-verify.log)).
- Protected-8 frontier subset (`tests/xsh/assertion-report-message.xsh`,
  `callable-map.xsh`, `full-inference-signal-iteration.xsh`,
  `generic-proc-bare-returns.xsh`, `stdlib/cpu.xsh`): **8 matched, 0 regressed**,
  `first_cause: {"match": 8}` ([`protected8.json`](protected8.json)).
- Bounded parser-focused frontier subset (`parser-forms.xsh`, `size-literals.xsh`,
  `spec/durations.xsh`, `list-pattern.xsh`, `basic.xsh`, `match-else.xsh`):
  baseline for these six files was 117 rows, all refused at parse. After:
  2 matched, 7 differ (`passed-to-failed`), 108 refused; first causes are
  `check.unresolved-name` 62, `check.unresolved-call` 35,
  `check.display-conversion` 11, with zero parse refusals
  ([`parser-subset.json`](parser-subset.json)).

## Changes

- `apps/bxsh/src/lexer.blood` (owned): `TK_FLOAT`/`TK_DURATION` tokens;
  decimal fractions and `e`/`E` exponents; `ms`/`s`/`m`/`h` duration suffixes;
  `KiB`/`MiB`/`GiB` and `KB`/`MB`/`GB` size suffixes; `|>`, `..=`, `&` tokens.
- `apps/bxsh/src/parser.blood` (owned): triple/double-quoted f-string
  interpolation with format-spec splitting, raw/path/bytes literals, casts
  `as`, `is` pattern tests and generic type patterns, pipelines with stages and
  inline/block forms, destructuring patterns (records, lists, rest, aliases,
  alternation, qualified error variants, negative numeric literals), `let`
  and `for` destructuring/index bindings, index/field assignment, general `run`
  forms (plain, grouped, capture options, `${...}`/`$var`/`@spread` args),
  `spawn`/`try`/`wait`, `defer`/`errdefer`, `with`/`tempdir`/`atomically
  replace`/`without`/`ctx` scopes, `retry` options, `wait until`, record/map
  comprehensions, `export optional`/`export const`/`export stream`, callable
  type signatures, module type blocks, bounded integer `range` types, `stream`
  and capability-annotated `test` declarations.
- `apps/bxsh/src/checker.blood` (non-parser, minimal): type handling for new
  literal/cast/pipe/scope/with/placeholder nodes, pattern kinds, block
  parameters, and `NK_NULL`; keeps `NK_FOR` body checking at the baseline
  behavior required by the protected frontier. No new diagnostics added.
- `apps/bxsh/src/lower.blood` (non-parser, minimal): lowering for duration/
  cast/pipe/is/try/spawn/wait/scope/placeholder nodes, block parameters, and
  destructuring binding; loop/record/list/match bodies remain unlowered as
  before.
- `apps/bxsh/tests/frontier_parse_tests.blood` (new): seeded positive and
  negative parser tests.
- `receipts/frontier-parse/`: this receipt, the measurement script, and
  compact JSON/log artifacts.

## Reproduction

Build (from the lane worktree):

```
XDG_CACHE_HOME=$PWD/.work/cache HOME=$PWD/.work/home TMPDIR=$PWD/.work/tmp \
  BLOOD_COLOR=never sh bootstrap/buildlib-tasks build.xsh run apps/build
```

Parse-row delta:

```
python3 receipts/frontier-parse/measure_parse_rows.py \
  --json receipts/frontier-parse/parse-rows.json
```

S1 oracle (reference dir is the shared main checkout's `.work/ref`):

```
python3 scripts/oracle.py verify \
  --reference-dir /Users/josh/repos/laputa-systems/transfusion/.work/ref \
  --candidate-dir .work/chain/out \
  --reference-record apps/bxsh/compat/reference/reference-set.json \
  --build-record receipts/oracle/build/reference-build.json \
  --receipt-dir .work/tmp/fp/ov-final --path-receipts-dir .work/tmp/fp/ov-final/path \
  --out .work/tmp/fp/ov-final.json
```

Protected-8 subset:

```
python3 scripts/frontier.py run --candidate .work/chain/out/xsht \
  --candidate-xsh .work/chain/out/xsh \
  --file tests/xsh/assertion-report-message.xsh --file tests/xsh/callable-map.xsh \
  --file tests/xsh/full-inference-signal-iteration.xsh \
  --file tests/xsh/generic-proc-bare-returns.xsh --file tests/xsh/stdlib/cpu.xsh \
  --out-dir .work/frontier/protected8 --baseline apps/bxsh/compat/frontier/baseline.json --jobs 4
```

Bounded parser-subset frontier:

```
python3 scripts/frontier.py run --candidate .work/chain/out/xsht \
  --candidate-xsh .work/chain/out/xsh \
  --file tests/xsh/parser-forms.xsh --file tests/xsh/size-literals.xsh \
  --file tests/xsh/spec/durations.xsh --file tests/xsh/list-pattern.xsh \
  --file tests/xsh/basic.xsh --file tests/xsh/match-else.xsh \
  --out-dir .work/frontier/parser-subset --jobs 4
```

Blood tests:

```
ENTRY=$(awk '$1=="dev-store" && $2=="HIT" {print $3}' .work/chain/logs/dev-apps-build.log | tail -1)
cp apps/bxsh/tests/frontier_parse_tests.blood .work/chain/apps-ws/bxsh/tests/
cd .work/chain/apps-ws
BLOOD_STD_STORE=$OLDPWD/.work/chain/dev-std-store BLOOD_OBJ_CACHE=0 BLOOD_COLOR=never \
  "$ENTRY" --db "$OLDPWD/.work/chain/db-test" --json test bxsh
```

## Remaining gaps

Syntax acceptance is complete for the frozen 619-file parse set, including
shared module files resolved by main's module roots. Evaluation semantics and
full checking for the newly accepted forms remain outside this lane's parser
scope: floats and durations lower to integer/placeholder constants (duration
values use milliseconds), pipelines/pattern tests/match/list/record literals
have no runtime lowering, and most test bodies still refuse at `check.*`
(unknown stdlib module APIs, generic/record inference) or differ in outcome.
The protected 8 outcomes and S1 witnesses are unchanged.
