# Tier A runtime 2: remaining `test.expect` script failures (tier-a-expect-2)

## Scope

macOS arm64 (`aarch64-apple-darwin`) only. No Linux, musl, ELF or cross-build
qualification is claimed. All evidence is from the native macOS arm64 host.
`test.expect` was not weakened: mismatched nested status/output fragments still
fail the outer test (`tier_a_expect2_negative_controls_preserve_checks`).

## Inputs

- Base main: `ed6d264e` (base binaries xsh
  `276ac79790fcc6fba01f2b6f7a2c24cbaf462643cbf76d52d38f037ccd4499ed`,
  xsht `7785037bc9ce05d9bf0546a64dccb518305de97bb1f565f3629a02689cd1e6ab`).
- `origin/main` merged before final gates: `e4d5dab1` (through `a2b52ab7`,
  including `460709bd` byte pipelines/variant pattern fields, `defc83af`
  frontier slow-`ps` tolerance and `b05db9eb` runtime-std-2 long double/locale;
  merge commits `b7c1f1fa` then `2425acad`).
- Shared verified dev-store entry:
  `<MAIN>/.work/cache/devbuild/entries/5e9418e7aad93f581ccfa2e62e9f1ac3c62b936e1dc39af84679fa0d7eeedb1c`
  (identity `5e9418e7aad93f581ccfa2e62e9f1ac3c62b936e1dc39af84679fa0d7eeedb1c`).
  - `stage4` sha256 `c3ee21e946aedfb12469d5bb210bc942593ff98e915c6a04df65faba6e66e348`.
  - `manifest.tsv` sha256 `7236e6d11d820ddc56d0ebd86547eae91bc05d21c0ad98357b74f7904e019274`.
- Host: Darwin 27.3.0 arm64 (macOS 27.3, build 26C62).
- Final candidate binaries (merged-tree build below):
  - `xsh` sha256 `0da0c217174f14d15cbe604f27737f392b1e939f2b4a1f806a8eee32b60fbd6a`
  - `xsht` sha256 `90ec6a2d9895b3312efb4e5dabda10002244983b2400b09d6d7e433d17e04953`
- Reference source/binaries: `<MAIN>/.work/xsh-ref`, `<MAIN>/.work/ref/{xsh,xsht}`.

## Problem measurement and root-cause classification

Re-measured on base main `ed6d264e` by rerunning the 721 Tier A rows whose
`main-54b-run-a` frontier detail is
`AssertionError.Failed: test.expect: the script did not behave as expected`
(718 `outcome/passed-to-failed` + 2 `host-blocked/failed` + 1
`failure-class-only`, across 218 files). Direct rerun of those 721 test IDs on
the base and merged binaries classified the nested-script failures as:

| Root cause family (direct rerun, 721 rows) | Base rows | Merged rows | Newly passing |
| --- | ---: | ---: | ---: |
| checker over-rejects valid script (`expected status 0`, nested `status: 2`) | 161 | 143 | 9 |
| unsupported lowering/evaluator (`expected status 0`, nested `status: 4`) | 147 | 144 | 1 |
| missing checker diagnostic (`expected status 2`, nested `status: 0`) | 101 | 105 | 0 |
| nested runtime trap (`expected status 0`, nested `status: 3`) | 83 | 82 | 4 |
| checker diagnostic code/message mismatch (same status 2) | 44 | 33 | 9 |
| nested runtime stderr message/span mismatch (same status 3) | 43 | 30 | 11 |
| nested assertion / other outer assertion failure | 10 | 20 | 0 |
| output mismatch (same status 0, wrong stdout/stderr) | 6 | 6 | 1 |
| other status-pair mismatches (`3->0`, `3->4`, `2->3`, `2->4`, `158->4`, ...) | 102 | 99 | 0 |
| pass (direct rerun) | 24 | 59 | **35** |
| **Total** | **721** | **721** | **35** |

Final direct rerun of the same 721 IDs with the final merged binaries: **59
pass, 0 regressions within the set** (35 newly fixed; the 24 rows already
passing on a direct base rerun stay passing). Residual failure families on the
final binaries: 144 unsupported (mostly `module.load`/`resource.errdefer`/
`unix.exec`/signal hooks/spreads), 143 checker over-reject (mostly `Any`
inference from module contracts and generic ellipsis), 105 missing diagnostics,
82 runtime traps, 33 diagnostic mismatches, 30 runtime stderr mismatches, 20
nested assertion failures, 6 output mismatches, and 99 other status-pair
mismatches. `fixed-test-ids.txt` lists the 35 newly fixed IDs.

The underlying causes fixed in this slice:

1. **Print/statement parser boundaries**: `print`/`eprint` did not stop before
   `when`/`unless`, so guards were swallowed as print words; `print` items
   absorbed spaced parenthesized items as calls and treated `-` as an
   expression; bare `print ident?[0]` was not an expression; `${...}` print
   items overwrote the inner expression span; declared type arguments did not
   accept `>` as a closing bracket; `run` command arguments did not evaluate
   parenthesized expressions.
2. **Env assignment**: `e"NAME" = expr` was unresolved at check time and had no
   lowering/evaluation path; assignment now validates against the env-value
   domain and runs through a verified `OP_ENV_SET` opcode.
3. **Removed/relocated API diagnostics**: `check.removed-membership`
   (`contains`/`has`/`test.contains`/`test.not_contains`),
   `check.removed-record-require`, `check.removed-fs-function` (including the
   `fs.executable` path overload vs mode form), `check.removed-abort` (statement
   rewrite help vs expression/`force` forms), `check.reveal-type`,
   `check.operator-type` for `/` on non-Path/non-Int and Path `/` mismatch
   wording, and membership-type errors for Regex/range sources.
4. **Generic aggregate stages**: untyped (`TY_INFER`) receivers piped to
   `min`/`max`/`collect` were rejected; aggregate/collect now accept them and
   ordered extrema accept record elements, with map/record comparison and
   `unordered-extrema` diagnostics (NaN, mixed types, unordered kinds).
5. **Runtime diagnostics/rendering**: assert trap spans point at the condition
   expression; multiline string assertion failures render a `diff:` block;
   `parse-int` trap and validation messages include the offending text;
   non-variant `Err` payloads propagate as `error: propagated error`; runtime
   traps render the `err[runtime.error]` source line/caret diagnostic; map
   missing keys report `map-missing: map has no key`; stack overflow reports
   `stack-overflow: more than 100000 calls are open; the innermost are ...` from
   the active call stack (message kept internally compatible with existing
   evaluator tests).
6. **Print-item adjacency scoping and lint interpolation**: `adj_calls` is
   scoped to the top-level print item expression and reset by nested
   `parse_expr` calls, so spaced `(`/`[` still split items while spaced `?`
   inside call arguments and parenthesized items parses as `try`; parenthesized
   print items also enforce top-level adjacency. `xsht lint`
   `lint.redundant-command-interpolation` reconstructs a `${...}` print-item
   span from the source when the AST node keeps the inner expression span
   (diagnostics still point at inner expressions, matching the reference).
7. **`fs.executable` mode inference**: the removed-function check types the
   argument with expected `Int` before deciding path-vs-mode, so
   `fs.executable(mode.require()?)` infers `Int` through the `?` and stays
   accepted, while a path argument still reports `check.removed-fs-function`.

## Reference evidence

- `probes.txt`: 15 probes run with `<MAIN>/.work/ref/xsh` vs the final
  candidate `xsh`; 7 probes are byte-identical including print
  guards/dash/items, parenthesized print items, a spaced `?` inside a print
  call argument, declared type `>` closings, env assignment and Path
  membership; the other 8 match on reference `rc` and diagnostic code/expected
  fragments and differ only in source-path prefixes (`<WT>/...` vs relative
  filename), reference-only `note:`/`executable:` lines, or the `parse-int`
  no-caret-vs-caret rendering (sanitized as `<REF>`/`<WT>`).
- Reference `xsht test --exact-id` / direct rerun of the 721 rows on the merged
  binaries: the 35 IDs in `fixed-test-ids.txt` flipped from failing to passing
  (e.g. `assertions::test_assertion_diagnostics_include_values_and_only_evaluated_operands`,
  `call-depth::test_recursion_that_never_ends_is_a_stack_overflow_error`,
  `frame-call-entry::test_call_paths_name_repeated_targets_exactly`,
  `numeric-aggregate-regressions::finite_extrema_compare_values`,
  `numeric-aggregate-regressions::ordered_extrema_keep_first_ties_and_compare_records`,
  `stdlib/path_method_spelling::test_removed_fs_function_names_the_path_method`,
  `exit::test_abort_is_gone_and_names_exit`, `exit::test_abort_in_an_expression_or_with_force_has_no_rewrite`,
  `tooling-check::test_xsh_rejects_reveal_type`,
  `guarded-statements::test_a_guarded_print_prints_only_when_selected`,
  `parser-forms::test_bare_minus_command_arguments_preserve_source_adjacency`,
  `conventional-forms::test_slash_joins_a_path_with_a_name`,
  `typed-causes::test_err_one_argument_generic_propagation_keeps_existing_diagnostic`,
  `record-contract-removal::test_record_require_removed_api_has_actionable_diagnostic`,
  `scalar-arithmetic-depth::scalar_overflow_keeps_the_failing_expression`,
  `record-field-arithmetic::test_record_int_field_overflow_reports_the_expression`,
  `assertions::test_membership_domains_views_and_source_order`,
  `assertions::test_removed_membership_apis_and_unsupported_domains_are_rejected`).
- Negative controls: `test.expect` still rejects wrong status/output
  (`tier_a_expect2_negative_controls_preserve_checks`); removed membership and
  operator-type/ reveal-type remain rejected with their checker codes; concrete
  non-collection aggregate/collect inputs still report `check.type-mismatch`;
  invalid env values still report `check.env-value`; `fs.executable` with a path
  is rejected while its mode form remains accepted.

## Fixes

- `apps/bxsh/src/parser.blood`
  - `parse_print`: stop items at `when`/`unless`, wrap in `maybe_guard`, parse
    print items with adjacency-sensitive suffix calls and `?` guarded index
    suffixes; preserve inner `${...}` spans; parse bare `-` print word; accept
    `>` closing declared type-argument brackets; parse parenthesized command
    arguments as expressions.
- `apps/bxsh/src/checker.blood`
  - Env assignment checking (`check.env-value`), removed membership/record/
    fs/abort/reveal-type diagnostics, `check.operator-type` for `/` on
    unsupported operands and Path `/` mismatch wording, Regex/range
    membership-type checks, generic aggregate/collect acceptance, record
    elements for ordered extrema, stage/extrema receiver constraints for
    parameters passed to `min`/`max`/`collect` aggregates, and expected-`Int`
    typing of the `fs.executable` argument before deciding path-vs-mode.
- `apps/bxsh/src/xsht_lint.blood`
  - Reconstructs `${...}` print-item spans from the source in
    `lint.redundant-command-interpolation` so inner expression spans stay
    available for diagnostics while the lint still reports and fixes the
    redundant interpolation.
- `apps/bxsh/src/ir.blood`, `apps/bxsh/src/lower.blood`
  - Added/verified `OP_ENV_SET` (154), lowered env assignment, and used the
    assert condition span for `OP_ASSERT` trap spans.
- `apps/bxsh/src/evaluator.blood`
  - Implemented `OP_ENV_SET` in both evaluator loops with scalar/`List[Path]`
    env value encoding, Path-in-Path membership, map/record compares and
    `unordered-extrema` reasons, `parse-int`/validation input text, non-variant
    `Err` propagation, `err[runtime.error]` source diagnostics for runtime
    traps, assertion diff rendering, map-missing messages, and stack-overflow
    innermost frame reporting.
- `apps/bxsh/tests/tier_a_expect2_tests.blood` (8 tests)
  - Print items/guards/type-angle, env assignment and domain checks, removed
    membership/module/fs diagnostics with negative controls, reveal/abort/
    operator-type diagnostics, generic aggregate stages and record extrema,
    Path membership, nested trap rendering/spans (assert span, parse-int,
    generic Err, overflow expression, map-missing, stack-overflow), and
    negative controls proving `test.expect` and checker rejections stay intact.

## Gates (final merged-tree build)

- Build: `sh bootstrap/buildlib-tasks build.xsh run apps/build` with shared
  `XDG_CACHE_HOME=<MAIN>/.work/cache`, `TRANSFUSION_CACHE=<MAIN>/.work/cache`,
  isolated `HOME`/`TMPDIR`, `BLOOD_COLOR=never`: `dev-store HIT 5e9418e7…`,
  `chain: dev-apps-build: ok`, `rc=0` (`total elapsed 211s`); binaries match
  hashes above.
- `stage4 --json check` (fresh DB `db-check-final3`, staged workspace):
  `ok: true`, 0 diagnostics (`check.json`).
- `stage4 --json test bxsh` (fresh DB `db-test-final3`, uncached,
  `BLOOD_NO_VERDICT_CACHE=1`, `BLOOD_OBJ_CACHE=0`): picked 309, executed 309,
  cached 0, passed **309**, failed 0, skipped 0, refused 0, exit_code 0,
  `ok: true` (301 base tests + 8 new tests).
- S1 oracle (`verify-s1.json`, `apps/bxsh/parity/selection.tsv`): `pass: true`,
  verdicts `{"match": 7}`, problems `[]` (2026-12-27T06:39:20Z; one transient
  `ProcessLookupError` setup-error retry under host load).
- x12a oracle (`verify-x12a.json`, `x12a-selection.tsv`): `pass: true`,
  verdicts `{"match": 2}`, problems `[]` (2026-12-27T06:39:24Z).
- x10cli argv oracle (`verify-argv.json`, `x10cli-argv-selection.tsv`):
  `pass: true`, verdicts `{"match": 12}`, problems `[]`
  (2026-12-27T06:39:43Z).

## Targeted strict-v2 frontier (top 40 Tier A files by `test.expect` failures)

Before (base binaries, `frontier.py run` for the 40 files):
`reference 888`, `matched 307`, `differ 581` (`matched_by_outcome passed 302`,
`skipped 5`, `refused 0`, `timeouts_excluded 0`, `problems []`); Tier A
`test.expect` rows in scope: 374 across 40 files.
After (final binaries, same 40 files, `--timeout 10 --jobs 4 --memory-mb 512`):
`reference 888`, `matched 323`, `differ 565` (`matched_by_outcome passed 318`,
`skipped 5`, `refused 0`, `timeouts_excluded 0`, `problems []`, elapsed
373.7s); Tier A `test.expect` rows in scope: 356 across 40 files.
Net: +16 matched rows (18 fewer Tier A `test.expect` rows) in the targeted
top-40 files.

## Protected gate (full 5,355-ID landing gate)

Command (main checkout's `--protected-baseline` script, final binaries above):

```sh
python3 <MAIN>/scripts/frontier.py run \
  --candidate "$PWD/.work/chain/out/xsht" --candidate-xsh "$PWD/.work/chain/out/xsh" \
  --source <MAIN>/.work/xsh-ref \
  --reference-dir "$PWD/apps/bxsh/compat/reference/native" \
  --protected-baseline <MAIN>/apps/bxsh/compat/frontier/baseline.json \
  --timeout 30 --jobs 8 --memory-mb 1024 --out-dir "$PWD/.work/frontier/protected-gate2"
```

Result (`.work/frontier/protected-gate2/run.json`): `elapsed_seconds 1981.001`,
`counts`: `reference 5355`, `matched 5295`, `differ 35`, `refused 25`,
`timeouts_excluded 28`, `unmatched 60` (`matched_by_outcome`: `passed 4277`,
`skipped 1017`, `failed 1`, `cancelled 0`, `not_executed 0`, `timed_out 0`);
`protected`: `baseline <MAIN>/apps/bxsh/compat/frontier/baseline.json`,
`count 5355`, `in_scope 5355`, `matched 5295`, `out_of_scope 0`, `regressed 60`;
`problems []`. Exit status 1 because `regressed` is non-empty.

All 60 `regressed` rows are pre-existing main drift or host-load timeouts, not
caused by this lane:

- 32 non-timeout rows (`check.pure-effect` 5, `check.effect-violation` 19,
  `lower.unsupported` 1, failed 7: `test-uu-stdbuf` permission,
  `dev/tests/test-core-cases` value store not clean x2, `test-px`
  failure-class-only, `run-accept-stream-capture` timeout assertions x2,
  `test-tee` stdout mismatch) were re-run pairwise on main's own `e4d5dab1`
  binaries (`xsh 4cc07c44`, `xsht 305b0c92`) and on the final lane binaries:
  **32/32 behave identically** (all fail with the same first diagnostic on
  both). These are the streams-lower merge regressions reported by the captain
  (the `regress-fix-checks` / `regress-fix-runtime` lanes fix them on main).
- 28 timed-out rows (`timeout/candidate` at the 30 s watchdog under host load
  ~90) were re-run standalone on the final lane binaries with no parallel
  load (120-180 s allowance): 24 pass (`core/tests/test-gnu-rm` 102.7 s,
  `core/tests/test-syslog-limit` counters 107.2 s, `tests/xsh/within.xsh` x3,
  `tests/xsh/stream-producers`, `tests/xsh/test-selection-cli`,
  `tests/xsh/tooling-test`, `core/tests/test-bb-expr`, `test-gnu-expand`,
  `test-gnu-paste`, `test-gnu-unexpand`, `test-uu-cut`, `dev/tests/test-ci-changes`
  x6, `dev/tests/test-ci-reuse`) and 4 report `skipped: the filesystem
  changes/replaces an explicit access time` (`core/tests/test-gnu-test` log,
  `core/tests/test-touch` x3) which is exactly their baseline `skipped` outcome,
  so all 28 match the baseline at a longer timeout.
  `protected-timeout-recheck.txt` lists the 28 standalone rows (a `FAIL` row
  whose output is `skipped: the filesystem ... access time` matches the
  baseline `skipped` outcome).

The earlier lane-only 231-file / 1,276-entry protected subset run on the same
binaries (`protected-gate` before the main-drift reclassification) had already
removed every lane-caused regression: four rows that had regressed on the
intermediate `a3a429b5` binary (`tests/xsh/inferred-require.xsh` x2,
`tests/xsh/expression-boundaries.xsh`, `tests/xsh/tooling-lint.xsh`) were fixed
in `ef4afaaf` / `3894979b` and verified passing.

## Standards

`standards select --base ed6d264e` selected `error-model`,
`executable-contracts` and `typed-values` (delegated lane; the diff was checked
directly against each standard):
- `executable-contracts`: the new evidence is executable tests and reference
  probes with positive and negative controls; no prose-only rule or contract
  document was added or removed.
- `error-model`: the `exit`/`abort` trigger is reference-compatibility expected
  diagnostic text in tests/probes, not new production error handling or exit
  boundaries; skip.
- `typed-values`: checker/evaluator additions follow the existing compiler
  convention of comparing parser-interned member/API names and the existing
  internal trap-message categories (reference diagnostic text is the
  compatibility contract); converting the existing trap-message architecture to
  a typed error enum is out of scope for this lane and remains a consider
  finding.

## Deferred / gaps

- Residual direct-rerun families on the final binaries: 144 unsupported, 143
  checker over-reject, 105 missing diagnostics, 82 runtime traps, 33
  diagnostic mismatches, 30 runtime stderr mismatches, 20 nested assertion
  failures, 6 output mismatches, 99 other status-pair mismatches.
- `lower.unsupported` families still fail closed: `module.load`,
  `resource.errdefer`/`release`, spreads (`main(@args)`), `NK_SCOPE`
  env/cd/ctx/atomically, `NK_GLOB`, `NK_BREAK` outside lowered loops, `??`
  on non-Option/Result inferred operands, signal hooks, etc.
- `bxsh.unsupported` host surfaces remain unimplemented: `signal_hook`,
  `unix.exec`, `unix.spawn_process_group`, `unix.poll_fds`,
  `process.set_signal_action`, `applet.current_exe`, `archive.*`,
  `fs.lock`, `fs.copy_file`, `fs.mkfifo`, `fs.executable(mode)` runtime
  dispatch, `xsht lint --fix` for removed APIs.
- Deep generic/type-inference gaps remain (module contract values and
  `Any` member results, record field inference through untyped parameters,
  generic container element projections such as `last`/`min` return types,
  curried callables, optional chaining on untyped parameters, stream producer
  return inference, Unit-tail ignored-result rules).
- Very deep recursion (`depth(9000)`/`descend(20000)`) still hits the lowered
  `DEFAULT_MAX_DEPTH` cap; stack-overflow wording/innermost names are matched
  without raising the cap (a native recursion trampoline is required).
- Error cause-chain rendering (`caused by:` / truncation), full call-path
  frames in propagated-error tracebacks, schema/validation diagnostic wording,
  and `check.callable-mismatch`/`check.effect-violation` missing diagnostics
  remain gaps.
- Full complete strict-v2 sweep over all 17,830 reference rows was not run;
  targeted top-40 and protected 231-file sweeps were run on the final binaries.
