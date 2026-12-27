# Tier A runtime 2: remaining `test.expect` script failures (tier-a-expect-2)

## Scope

macOS arm64 (`aarch64-apple-darwin`) only. No Linux, musl, ELF or cross-build
qualification is claimed. All evidence is from the native macOS arm64 host.
`test.expect` was not weakened: mismatched nested status/output fragments still
fail the outer test (`tier_a_expect2_negative_controls_preserve_checks`).

## Inputs

- Base main: `ed6d264e` (`origin/main`; base binaries xsh
  `276ac79790fcc6fba01f2b6f7a2c24cbaf462643cbf76d52d38f037ccd4499ed`,
  xsht `7785037bc9ce05d9bf0546a64dccb518305de97bb1f565f3629a02689cd1e6ab`).
- Shared verified dev-store entry:
  `<MAIN>/.work/cache/devbuild/entries/5e9418e7aad93f581ccfa2e62e9f1ac3c62b936e1dc39af84679fa0d7eeedb1c`
  (identity `5e9418e7aad93f581ccfa2e62e9f1ac3c62b936e1dc39af84679fa0d7eeedb1c`).
  - `stage4` sha256 `c3ee21e946aedfb12469d5bb210bc942593ff98e915c6a04df65faba6e66e348`.
  - `manifest.tsv` sha256 `7236e6d11d820ddc56d0ebd86547eae91bc05d21c0ad98357b74f7904e019274`.
- Host: Darwin 27.3.0 arm64 (macOS 27.3, build 26C62).
- Final candidate binaries (build below):
  - `xsh` sha256 `a4e4d54c163f4056b6035ad59ec37607f065f2c567ab9b6ad4c20b7b5e44e993`
  - `xsht` sha256 `0c595e315de0f9e566be282e172fa8b6037d1a334d59842d64bd0689b3faaca6`
- Reference source/binaries: `<MAIN>/.work/xsh-ref`, `<MAIN>/.work/ref/{xsh,xsht}`.

## Problem measurement and root-cause classification

Re-measured on base main `ed6d264e` by rerunning the 721 Tier A rows whose
`main-54b-run-a` frontier detail is
`AssertionError.Failed: test.expect: the script did not behave as expected`
(718 `outcome/passed-to-failed` + 2 `host-blocked/failed` + 1
`failure-class-only`, across 218 files). Direct rerun of those 721 test IDs on
the base binaries classified the nested-script failures as:

| Root cause family (base direct rerun, 721 rows) | Rows | Flips |
| --- | ---: | ---: |
| checker over-rejects valid script (`expected status 0`, nested `status: 2`) | 161 | 9 |
| unsupported lowering/evaluator (`lower.unsupported` / `bxsh.unsupported`) | 147 | 0 |
| missing checker diagnostic (`expected status 2`, nested `status: 0`) | 101 | 0 |
| nested runtime trap (`expected status 0`, nested `status: 3`) | 83 | 4 |
| checker diagnostic code/message mismatch (same status 2) | 44 | 9 |
| nested runtime stderr message/span mismatch (same status 3) | 43 | 11 |
| nested assertion / other outer assertion failure | 34 | 24 |
| output mismatch (same status 0, wrong stdout/stderr) | 6 | 1 |
| other status-pair mismatches (`3->0`, `3->4`, `2->3`, `2->4`, `158->4`, ...) | 102 | 0 |
| **Total** | **721** | **58** |

Final direct rerun of the same 721 IDs with the final binaries: **58 pass, 0
regressions within the set**. Residual failure families on the final binaries:
148 unsupported (mostly `module.load`/`resource.errdefer`/`unix.exec`/signal
hooks/spreads), 142 checker over-reject (mostly `Any` inference from module
contracts and generic ellipsis), 105 missing diagnostics, 81 runtime traps,
33 diagnostic mismatches, 30 runtime stderr mismatches, and mixed other
status/output families. `fixed-test-ids.txt` lists the 58 flipped IDs.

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

## Reference evidence

- `probes.txt`: 13 probes run with `<MAIN>/.work/ref/xsh` vs the final candidate
  `xsh`; print guards/dash/items, declared type `>` closings, env assignment and
  Path membership match rc/stdout; removed membership/record-require/fs/abort,
  reveal_type, operator-type and parse-int messages match the reference
  diagnostic code/message and expected fragments (path prefixes are sanitized).
- Reference `xsht test --exact-id` / direct rerun of the 721 rows on the final
  binaries: the 58 IDs in `fixed-test-ids.txt` flipped from failing to passing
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
    membership-type checks, generic aggregate/collect acceptance, and record
    elements for ordered extrema.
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

## Gates (final build)

- Build: `sh bootstrap/buildlib-tasks build.xsh run apps/build` with shared
  `XDG_CACHE_HOME=<MAIN>/.work/cache`, `TRANSFUSION_CACHE=<MAIN>/.work/cache`,
  isolated `HOME`/`TMPDIR`, `BLOOD_COLOR=never`: `dev-store HIT 5e9418e7…`,
  `chain: dev-apps-build: ok`, `rc=0` (`total elapsed 152s`); binaries match
  hashes above.
- `stage4 --json check` (fresh DB `db-check-expect2g`, final staged workspace):
  `ok: true`, 0 diagnostics (`check.json`).
- `stage4 --json test bxsh` (fresh DB `db-test-expect2d`, uncached,
  `BLOOD_NO_VERDICT_CACHE=1`, `BLOOD_OBJ_CACHE=0`): picked 302, executed 302,
  cached 0, passed **302**, failed 0, skipped 0, refused 0, exit_code 0,
  `ok: true` (294 base tests + 8 new tests).
- S1 oracle (`verify-s1.json`): `pass: true`, verdicts `{"match": 7}`,
  problems `[]`.
- x12a oracle (`verify-x12a.json`, `x12a-selection.tsv`): `pass: true`,
  verdicts `{"match": 2}`, problems `[]` (one transient retry succeeded).
- x10cli argv oracle (`verify-argv.json`, `x10cli-argv-selection.tsv`):
  `pass: true`, verdicts `{"match": 12}`, problems `[]`.

## Targeted strict-v2 frontier (top 40 Tier A files by `test.expect` failures)

Before (base binaries, `frontier.py run` for the 40 files):
`reference 888`, `matched 307`, `differ 581` (`matched_by_outcome passed 302`,
`skipped 5`, `refused 0`, `timeouts_excluded 0`, `problems []`); Tier A
`test.expect` rows in scope: 374 across 40 files.
After (final binaries, same 40 files, `--timeout 10 --jobs 4 --memory-mb 512`):
`reference 888`, `matched 321`, `differ 567` (`matched_by_outcome passed 316`,
`skipped 5`, `refused 0`, `timeouts_excluded 0`, `problems []`); Tier A
`test.expect` rows in scope: 358 across 40 files.
Net: +14 matched rows (16 fewer Tier A `test.expect` rows) in the targeted
top-40 files.

## Protected sweep

PROTECTED_SWEEP_PLACEHOLDER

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
