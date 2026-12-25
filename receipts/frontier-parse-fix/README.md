# Frontier parse fix — restore 13 protected checker outcomes

Branch `lane/frontier-parse-fix` from `origin/main` `8dc778c` (PR #32 plus
`ffead90` 149-protected baseline). No parser/lexer source was changed in this
fix: the causes were in the checker traversal added by PR #32 and one
runtime-lowering divergence, both fixed forward.

## Root causes and fixes

- **List comprehension bindings (`unresolved name line`)**:
  `Checker.expr` walked `NK_LIST` children without binding `NK_CLAUSE`
  variables, while the parser stores a pattern node in `NK_CLAUSE.a`. Fixed by
  checking comprehensions in a fresh scope: evaluate each clause iterable,
  derive the element type (`List`/`Map`/`Str`, otherwise error type), bind the
  clause pattern with `Checker.pattern`, check clause guards, then check the
  projection; locals are cleared on scope exit. Record comprehensions (flags
  2) bind their clauses the same way before field expressions. Comprehensions
  with `Any` projection elements use the error type to avoid spurious
  display/membership diagnostics, matching baseline unhandled-node behavior.
- **Pattern `Err(.RemoteFetch {message})` binding**:
  `Checker.pattern` `PK_VARIANT` only bound fields declared on the variant, so
  undeclared error-facet fields (`message`, `cause`) never entered scope; the
  qualified `PK_FAMILY` pattern branch returned without walking children.
  Fixed: `PK_VARIANT` binds undeclared fields as error facets (`message` typed
  `Str`, other facets error type) and handles wildcard/rest pattern children;
  `PK_FAMILY` resolves the family/variant when available and binds fields, with
  the same facet fallback. Match arms now use the scrutinee type and run each
  arm in its own scope; unknown-variant diagnostics are suppressed when the
  scrutinee type is `Any`/error so match arms do not introduce new refusals.
- **Indexed list display (`display-conversion Any`)**:
  `Checker.expr` returned `Any` for `NK_COLLECT`, `NK_INDEX`, and `NK_SLICE`;
  the f-string display check rejects `Any`. Fixed: `NK_COLLECT` returns the
  error type (same as the previous default fallthrough), `NK_INDEX` returns
  the element/value type for known `List`/`Map`/`Str` receivers and the error
  type otherwise or when the element is `Any`, `NK_SLICE` returns the receiver
  for lists and the error type otherwise. Lowering for baseline-parsed
  `NK_ASSIGN`, `NK_INDEX`/`NK_SLICE`, and `NK_SPREAD` was reverted to the
  baseline no-op/unit-constant behavior so previously passing scenarios do not
  start executing partially lowered expressions.
- **`require(<Type>)` schema arguments**:
  Inside newly checked comprehensions, type names passed to
  `require`/`require_exact`/`require_stripped` were walked as value
  identifiers and reported unresolved. `Checker.method_call` now interprets a
  simple identifier argument as a type expression (records and primitive type
  names), returning `Result<T, Error>` without resolving it as a value.

## Changes

- `apps/bxsh/src/checker.blood` (non-parser plumbing fix): comprehension
  scopes and bindings; error-facet/qualified pattern binding; index/collect
  type recovery; require schema argument typing.
- `apps/bxsh/src/lower.blood` (non-parser plumbing fix): revert assignment,
  index/slice and spread lowering to baseline behavior.
- `apps/bxsh/tests/frontier_parse_tests.blood`: three seeded tests with
  negative controls: comprehension clause binding and unbound-name rejection;
  `.Variant {message}` error-facet binding, qualified `Family.Variant` field
  binding and post-match scope non-leak; indexed list element display and
  display-conversion rejection for genuinely `Any` values.
- `receipts/frontier-parse-fix/README.md`: this receipt.

## Validation

All commands run from the `frontier-parse-fix` worktree.

1. Build and Blood gate:

```
XDG_CACHE_HOME=$PWD/.work/cache HOME=$PWD/.work/home TMPDIR=$PWD/.work/tmp \
  BLOOD_COLOR=never sh bootstrap/buildlib-tasks build.xsh run apps/build
```

Result: rc 0, `verified store HIT`, `dev-apps-build ... ok`.

Stage4 check (staged `apps-ws`, DB `db-test`): `ok: check` (0 diagnostics),
rc 0.

Stage4 `test bxsh` (with `frontier_parse_tests.blood` staged): 54 picked, 54
executed, 54 passed, 0 failed, 0 refused, 0 skipped, rc 0. The nine
`frontier_parse_*` tests all completed, including the three new tests.

2. S1 oracle verification:

```
python3 scripts/oracle.py verify \
  --reference-dir "$MAIN_WORKTREE/.work/ref" \
  --candidate-dir .work/chain/out \
  --reference-record apps/bxsh/compat/reference/reference-set.json \
  --build-record receipts/oracle/build/reference-build.json \
  --receipt-dir .work/tmp/ov --path-receipts-dir .work/tmp/ov/path \
  --out .work/tmp/ov.json
```

Result: `pass: true`, `problems: []`, `verdicts: {"match": 7}`.

3. Affected-files frontier (required command):

```
python3 scripts/frontier.py run \
  --candidate .work/chain/out/xsht --candidate-xsh .work/chain/out/xsh \
  --source "$MAIN_WORKTREE/.work/xsh-ref" \
  --reference-dir apps/bxsh/compat/reference/native \
  --out-dir .work/frontier/fix-check --timeout 10 --jobs 2 --memory-mb 512 \
  --baseline apps/bxsh/compat/frontier/baseline.json \
  --file tests/xsh/fail.xsh --file tests/xsh/mistakes.xsh \
  --file tests/xsh/map-top-level-publication.xsh
```

Result: rc 0; counts: `matched 13`, `refused 0`, `differ 29` (non-protected
rows in the same files that were refused before and now run to differing
outcomes), `first_cause: {"match": 13, "outcome/passed-to-failed": 29}`; the
13 protected ids in `frontier.tsv`:

| protected id | verdict | candidate outcome |
| --- | --- | --- |
| `tests/xsh/fail.xsh::test_fail_means_the_same_where_error_is_bound` | `match` | `passed` |
| `tests/xsh/fail.xsh::test_fail_returns_an_error_with_the_message` | `match` | `passed` |
| `tests/xsh/map-top-level-publication.xsh::test_top_level_map_assignment_that_escapes_a_context_scope_keeps_the_map` | `match` | `passed` |
| `tests/xsh/map-top-level-publication.xsh::test_top_level_map_failed_assignment_keeps_the_entries_before_it` | `match` | `passed` |
| `tests/xsh/map-top-level-publication.xsh::test_top_level_map_growth_reaches_every_reader_and_keeps_copies` | `match` | `passed` |
| `tests/xsh/mistakes.xsh::test_diagnostics_name_the_type_its_origin_the_rule_and_the_fix` | `match` | `passed` |
| `tests/xsh/mistakes.xsh::test_every_explicit_fix_checks_once_applied` | `match` | `passed` |
| `tests/xsh/mistakes.xsh::test_known_diagnostic_gaps_report_one_precise_cause` | `match` | `passed` |
| `tests/xsh/mistakes.xsh::test_no_edit_where_it_would_not_check` | `match` | `passed` |
| `tests/xsh/mistakes.xsh::test_python_habits_name_the_xsh_spelling` | `match` | `passed` |
| `tests/xsh/mistakes.xsh::test_shell_habits_name_the_xsh_spelling` | `match` | `passed` |
| `tests/xsh/mistakes.xsh::test_value_pipeline_stage_mistakes_name_the_real_cause` | `match` | `passed` |
| `tests/xsh/mistakes.xsh::test_xsh_typing_mistakes_name_the_real_cause` | `match` | `passed` |

Additional whole-protected-set check: ran the same harness over all 77 files
named by the 149 protected baseline ids (`--file` per file, `--jobs 4`):
`matched 149`, `refused 0`, `regressed 0` (683 reference tests in scope).

4. Parse-refusal check (no new parse refusals):

```
python3 receipts/frontier-parse/measure_parse_rows.py \
  --source "$MAIN_WORKTREE/.work/xsh-ref" \
  --candidate .work/chain/out/xsht
```

On the current `frontier.tsv.gz` baseline (14,453 `refused/parse.unexpected-token`
rows over 793 files): after the fix 14,429 rows moved off parse refusal and 24
rows remain `parse.unexpected-token` in two files
(`core/tests/test-boot-clock.xsh` 5 rows, `core/tests/test-monotonic.xsh` 19
rows, both `expected '('`). Those two files were already parse-refused at
`8dc778c`; this branch does not touch `lexer.blood` or `parser.blood`, so these
are pre-existing and no new parse refusals were introduced. All rows in
`tests/xsh/fail.xsh`, `tests/xsh/mistakes.xsh`, and
`tests/xsh/map-top-level-publication.xsh` now pass parsing and checking.
