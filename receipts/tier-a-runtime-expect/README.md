# Tier A runtime semantics: nested `test.expect` script failures (tier-a-runtime-expect)

## Scope

macOS arm64 (`aarch64-apple-darwin`) only. No Linux, musl, ELF or cross-build
qualification is claimed. All evidence below is from the native macOS arm64
host. `test.expect` was not weakened: a failing nested status/fragment mismatch
still fails the outer test (`tier_a_negative_controls_preserve_checks`).

## Inputs

- Base main: `6ec4f038` (`origin/main`; base binaries xsh `821ec04c3ed1b429ac9039c2a846edc0ab567ebb9d243290d413be77820d87ee`,
  xsht `c5592500d8a8ef70ab196d1772922985a135334521cd0cae53ef7d1853bf2a87`).
- Shared verified dev store entry:
  `<MAIN>/.work/cache/devbuild/entries/5e9418e7aad93f581ccfa2e62e9f1ac3c62b936e1dc39af84679fa0d7eeedb1c`
  (identity `5e9418e7aad93f581ccfa2e62e9f1ac3c62b936e1dc39af84679fa0d7eeedb1c`).
  - `stage4` sha256 `c3ee21e946aedfb12469d5bb210bc942593ff98e915c6a04df65faba6e66e348`.
  - `manifest.tsv` sha256 `7236e6d11d820ddc56d0ebd86547eae91bc05d21c0ad98357b74f7904e019274`.
- Host: Darwin 27.3.0 arm64 (macOS 27.3, build 26C62).
- Final candidate binaries:
  - `xsh` sha256 `15026f225d3de31bc5892ceae29f6225855f009bb742b4b2fb47186ddfcaec73`
  - `xsht` sha256 `4daa7a5a40d9903956a4b781c71dcd22ed632b0e8db30e3eff4e9b00111d1a2d`
- Reference source/binaries: `<MAIN>/.work/xsh-ref`, `<MAIN>/.work/ref/{xsh,xsht}`.

## Problem measurement and root-cause classification

Joined `<MAIN>/.work/frontier/main-84c-run-b/frontier.tsv` with
`apps/bxsh/compat/fleet-audit/results-rust/test-tier-map.tsv.gz` (Tier A):
5,108 Tier A rows, **757 rows** with detail
`test.expect: the script did not behave as expected` across 208 files
(755 `outcome/passed-to-failed` + 2 classification-only).

Direct candidate rerun of the 757 IDs with full nested stderr (before fixes)
classified them into these root-cause families:

| Root cause family | Tier A rows | Flipped by this lane |
| --- | ---: | ---: |
| unsupported lowering (`lower.unsupported`: `yield`, module calls, scopes, `??`, spreads) | 78 | 0 |
| unsupported evaluator/host (`bxsh.unsupported`: missing std methods/modules) | 78 | 16 |
| nested runtime failure (expected status 0, actual 3: assertions, narrowing, field/method traps) | 74 | 6 |
| checker over-rejects valid script (`check.type-mismatch`) | 72 | 16 |
| missing checker diagnostic (expected status 2, actual 0) | 71 | 0 |
| checker over-rejects valid script (`check.unresolved-name`) | 68 | 13 |
| checker over-rejects valid script (`check.display-conversion`, mostly inferred `Any`) | 64 | 2 |
| other status/detail mismatches from multi-`test.expect` tests (expected fragment not reported) | 83 | 1 |
| wrong status pairs (expected 3 got 2, expected 2 got 4, expected 2 got 3, etc.) | 82 | 0 |
| checker over-rejects valid script (`check.bare-print-ident`, print parser boundary) | 12 | 6 |
| missing runtime failure (expected 3, actual 0) | 10 | 0 |
| other checker rejections (`ignored-result`, `not-callable`, `unknown-method`, `unresolved-call`, `constructor-inference`, parse) | 31 | 3 |
| miscellaneous single-row families | 37 | 0 |

Key diagnosis: the 757 rows are not caused by `test.expect` itself, but by
nested scripts hitting:
1. **Print statement parser boundary**: `parse_print` consumed past `;` and
   treated string-literal method chains (`print "a".lines().len()`) as
   concatenated print words, causing `check.display-conversion` and
   `check.bare-print-ident` cascades. Fixed in `parser.blood`.
2. **Top-level bindings erased from callables**: top-level `let`/`var` were
   stored only as script locals (or collided with the `args` marker `6`), so
   callables saw `[]`/unresolved names or rejected mutable top-level reads
   (`check.unresolved-name`, `check.type-mismatch`). Added shared top-level
   binding cells (`OP_GET_TOP_LET`/`OP_SET_TOP_LET`) initialized from module
   scripts, plus `check.assign-let` / `check.pure-assignment` controls.
3. **Callable marker / dynamic call semantics**: `Pure`/`Proc` records needed
   `Fn` compatibility and `.call`; function values in top-level bindings and
   untyped parameters (`TInfer`) needed callable-value lowering. Direct calls
   on explicitly `Any` values remain rejected (reference `check.unresolved-call`).
4. **Assertion diagnostics/conversion**: comparison/membership assertions did
   not render list/record operands and did not convert failed assertions in
   `Result[_, AssertionError]` functions into `Err(AssertionError.Failed)`;
   `try` with expected specific error families and explicit `?` propagation was
   handled narrowly. Added operand display for list/map/membership and result
   error variant lowering in `lower.blood`/`evaluator.blood`.
5. **Missing std methods/modules**: `List.push/extend`, `Map.push/remove`,
   `Bytes/Str.slice`, `Str.upper/lower`, `Path.mkdir`, and dropped `Status`
   statements were implemented in `evaluator.blood`/`checker.blood`.
6. **Remaining families** stay fail-closed or recorded as gaps: stream `yield`
   outside collect, `resource.errdefer`, dynamic module loading (`module.load`),
   `unix.exec`/`fs.mkfifo`/etc. host modules (`bxsh.unsupported`), generic
   record/inference erasure (`Any`), `??` operand lowerer, error-chain
   diagnostics, and unimplemented context scopes. These are not weakened.

Fixed test IDs (63 newly passing from direct rerun): `fixed-test-ids.txt`.

## Fixes

- `apps/bxsh/src/parser.blood`
  - `parse_print` stops at `;`; string/f-string/env/path/regex/bytes/glob print
    items with `.`, `(`, `[` or `?` suffixes parse as full expressions.
- `apps/bxsh/src/checker.blood`
  - Top-level `let`/`var` declared at root use shared top-level binding cells
    (`IDENT_TOP_LET`) with module/declaration resolution from callables and
    script statements; duplicate-name checks preserved.
  - Top-level assignment resolution, `check.assign-let` for immutable
    assignment and `check.pure-assignment` for pure-function writes; dropped
    `Status` and `Result[Status, _]` statements allowed.
  - `Pure`/`Proc` marker compatibility with `Fn` (`ty_ctx_depth`), `.call`
    method on callable markers/Fn, callable resolution for top-level bindings
    and untyped (`TInfer`) locals/parameters; direct calls on explicit `Any`
    still rejected.
  - `try` expected `Result` adopts a specific expected error family only when the
    block has no error propagation or every propagated `?` operand carries a
    compatible error family (`ty_err_compat`), and `assert` blocks require
    `AssertionError`; wrong-family `try { fail()? }` still mismatches.
  - Top-level boolean alias proofs: top-level truth/falsy fact tables keyed by
    top-let id, `node_path` keys for `IDENT_TOP_LET`, and active-fact lookup for
    top-level identifiers (restores field/non-null proofs across statements).
  - Function-reference `Fn` types carry the function id in `ty_b`; callable-value
    calls check concrete parameter types while unconstrained `TInfer` params stay
    polymorphic (monomorphic captures reject conflicting arguments).
  - `NonEmpty[T]` is a flagged list type (`ty_nonempty`, `TY_LIST` b=1) and list
    literals passed to `NonEmpty` parameters/annotations require a plain element
    or a proven-`NonEmpty` splice (`check.validated-literal`).
  - `prepass_env_params` marks untyped parameters used as env-scope values; call
    sites validate those arguments against env scalar/`List[Path]` domains
    (`check.env-value`).
  - `.call` on erased `Pure`/`Proc` marker records in a concrete expected
    context reports `check.dynamic-boundary`.
- `apps/bxsh/src/lower.blood`
  - Top-level declaration/assignment lowering (`OP_SET_TOP_LET`), top-level
    lvalue paths, assertion `IN`/`NOTIN` operand display, always-render
    comparison operands, `AssertionError.Failed` result conversion via
    `lower.assert_error_variant` (explicit `Result` returns with `AssertionError`
    or generic `Error` error type only; unannotated proc helpers still trap),
    and `.call` dynamic value call lowering.
- `apps/bxsh/src/ir.blood`
  - Added and verified `OP_GET_TOP_LET` (149) and `OP_SET_TOP_LET` (150).
- `apps/bxsh/src/evaluator.blood`
  - `Machine.root_lets` with module script initialization (reverse module
    order, module 0 entry script runs as before) across program, host, nested
    and test-entry evaluation; deterministic cleanup in `outcome_from` and
    `eval_fn_entry_clock` before the test store cleanliness check.
  - `List.push/extend`, `Map.push/remove`, `Bytes.slice`, `Str.slice`,
    `Str.upper/lower`, `Path.mkdir` method implementations; `OP_GET/SET_TOP_LET`.
  - `time.millis` floors negative counts to 0; `time.seconds` multiplies by 1000
    in saturating u64 ms space (saturates to the max-duration bit pattern).
- `apps/bxsh/tests/tier_a_runtime_expect_tests.blood` (12 tests)
  - Top-level shared bindings/callables/markers; print semicolon boundary;
    assertion operand rendering and `Result[Unit, AssertionError]` conversion;
    collection methods and dropped `Status`; `try` expected error-family
    compatibility (matching family accepted, wrong family rejected); top-level
    proof aliases; `NonEmpty[Path]` literal validation; env-value param domains;
    callable-value signatures (generic accepted, monomorphic rejected); marker
    `.call` dynamic boundary; duration saturation and assert-to-Result; negative
    controls for immutable assignment, pure assignment, assertion trap
    rendering, and `test.expect` mismatch refusal.

## Reference evidence

- `probes.txt`: 11 probes run with `<MAIN>/.work/ref/xsh` vs the final candidate
  `xsh`; all match rc and stdout (and first diagnostic line for the three
  negative controls):
  `print_semicolon` (`receiver\n`), `top_level_globals` (`ok\n`),
  `assert_equal_error` / `assert_member_error` (operand lines),
  `callable_marker`, `collection_methods`, `try_result_expected`,
  `try_data_expected`, `try_family_mismatch` (`check.type-mismatch` rc 2),
  `negative_immutable` (`check.assign-let` rc 2), `negative_pure_assignment`
  (`check.pure-assignment` rc 2).
- Reference `xsht test --exact-id` for sampled rows (e.g.
  `tests/xsh/absence-lookups.xsh::test_absence_lookup_lazy_fallback_and_authored_eager_snapshots`,
  `tests/xsh/assertion-merge.xsh::test_assertion_forms_share_nominal_capture_inference`,
  `tests/xsh/assertions.xsh::test_assertion_nominal_error_handlers_and_retry`,
  `tests/xsh/binding-publication-identity.xsh::test_capture_replaces_callable_specialization`,
  `tests/xsh/builtin-templates.xsh::test_builtin_templates_match_materialized_line_and_collection_values`,
  `tests/xsh/full-inference-bodies.xsh::test_full_inference_assignment_to_a_null_seed_waits_for_the_value_type`):
  reference passes; candidate flipped these from `test.expect` failure to pass.
- Reference `xsh` on the nested script from
  `tests/xsh/statement-value-contracts.xsh::try_one_layer_and_nesting` prints
  `true true\nfalse` rc 0; candidate matches, and candidate rejects wrong-family
  `try { fail()? }` with `check.type-mismatch`.
- Negative controls: immutable top-level write rejected with
  `check.assign-let`; pure top-level write rejected with `check.pure-assignment`;
  ordinary failed assertion still traps (EVAL_TRAP, status 3) and renders
  `left:`/`right:`; `test.expect` wrong status still fails with
  `test.expect: the script did not behave as expected` and `expected status 1`;
  `try { fail()? }` with mismatched `FirstError`/`SecondError` rejected with
  `check.type-mismatch`, while `Result[Int, LocalError] = try { data? }` is
  accepted (matches reference `xsh` rc 0 and output).

## Gates (final build)

- Build: `sh scripts/bootstrap-chain.sh dev-apps-build` with shared
  `XDG_CACHE_HOME=<MAIN>/.work/cache`, `TRANSFUSION_CACHE=<MAIN>/.work/cache`,
  isolated `HOME`/`TMPDIR`, `BLOOD_COLOR=never`: `dev-store HIT 5e9418e7…`,
  `xsh` and `xsht` built, `rc=0` (`total elapsed 95s`).
- `stage4 --json check` (fresh DB `db-tier-a-check-b15`, final staged
  workspace): `ok: true`, 0 diagnostics.
- `stage4 --json test bxsh` (fresh DB `db-tier-a-test-b15`, uncached,
  `BLOOD_NO_VERDICT_CACHE=1`, `BLOOD_OBJ_CACHE=0`): picked 252, executed 252,
  passed **252**, failed 0, skipped 0, refused 0, exit_code 0, `ok: true`.
- S1 oracle (`receipts/tier-a-runtime-expect/verify-s1.json`): `pass: true`,
  verdicts `{"match": 7}`, problems `[]` (recorded 2026-12-26T20:31:50Z,
  clean on final binaries).
- x12a oracle (`verify-x12a.json`, `x12a-selection.tsv`): `pass: true`,
  verdicts `{"match": 2}`, problems `[]` (20:31:52Z).
- x10cli argv oracle (`verify-argv.json`, `x10cli-argv-selection.tsv`):
  `pass: true`, verdicts `{"match": 12}`, problems `[]` (20:31:58Z).
- Protected strict-v2 sweep over 231 baseline files
  (`--baseline apps/bxsh/compat/frontier/baseline.json --timeout 10 --jobs 4
  --memory-mb 512`): scope 231 files / 2561 reference tests, matched 1196,
  refused 0, differ 1365, problems [], protected **882/882 matched**,
  regressed [] (elapsed 412.9s; candidate xsh `15026f22…`, xsht `4daa7a5a…`).

## Targeted strict-v2 frontier (top 30 Tier A files by `test.expect` failures)

Before (base main binaries, `frontier.py run --file` for the 30 files):
`reference 765`, `matched 231`, `differ 534` (`matched_by_outcome passed 231`,
`refused 0`, `timeouts_excluded 0`, `problems []`).
After (final binaries, same 30 files, `--timeout 10 --jobs 4 --memory-mb 512`):
`reference 765`, `matched 261`, `differ 504` (`matched_by_outcome passed 261`,
`refused 0`, `timeouts_excluded 0`, `problems []`, elapsed 153.7s).
Net: 30 additional matched rows in the targeted top-30 files.

Direct diagnostic rerun of all 757 rows after fixes: **64 passed / 757** (63
newly fixed vs baseline direct rerun, 0 regressions; 1 row already passed a
direct rerun on base due to a frontier-harness variant).

## Protected sweep regression pass

An intermediate protected sweep (before the fixes below) matched 873/882 with 9
regressions: dynamic-boundary erased callable result, monomorphic shared-capture
callable, unproven `NonEmpty` comprehension list builds, unconverted env domains,
two top-level proof-alias cases, two duration zero-divisor/interval cases, and
an uncaught assertion result control. Each was fixed generally (top-level proof
facts, callable-value signatures, `NonEmpty` literal validation, env param
domains, `.call` dynamic boundary, `time.seconds/millis` saturation,
explicit-Result assert conversion, root-let cleanup before the test store check);
the final protected sweep in Gates matches 882/882 with no regressions.

## Standards

`standards select --base 6ec4f038` selected `executable-contracts` and
`typed-values`; both were checked directly on the diff (delegated lane, no
separate reviewer scout): the new tests carry positive and negative executable
contracts for each fix, and new string comparisons are interned compiler
identifiers/reference-test diagnostics, not closed-set runtime `Str` values.
No must-fix findings.

## Deferred / gaps

- `lower.unsupported` families still fail closed: stream `yield`/`yield`
  delegation outside collect (37+), `resource.errdefer` (14), standard module
  calls (`module.load` 27), `NK_SCOPE` env/cd/ctx/atomically (6), `??` lowerer
  on non-Option/Result inferred operands (6), spread args (7), `break` in
  parser-split loops (3), etc.
- `bxsh.unsupported` host modules/methods remain unimplemented: `unix.exec`,
  `fs.mkfifo`, `unix.spawn_process_group`, `process.set_signal_action`,
  `applet.current_exe`, `process.wait_any`, `archive.create`, `fs.set_owner`,
  `fs.copy_file`, `fs.lock`, `unix.signal_setup`, `unix.take_signals`,
  `format_number`, plus signal hook `on USR1` resolution.
- Generic record type-parameter erasure and broad inference still produce
  `Any`/type mismatches (`check.display-conversion` on `Any`,
  `check.type-mismatch`, module contract schema comparisons).
- Checker under-strictness remains for several expected-error tests
  (`check.effect-violation`, `check.callable-mismatch`, `check.local-inference`,
  `check.dynamic-boundary`, `check.operator-type`, `check.removed-membership`,
  `check.error-removed`) and runtime assertion/stack-overflow/error-family
  diagnostic wording differences.
- `try` expected-result propagation remains deliberately narrow: propagated
  errors must be compatible with the expected specific error family; generic
  `Error` propagation into a specific expected family still does not adopt it.
- Full complete strict-v2 sweep over all 17,830 reference rows was not run;
  targeted top-30 and 231-file protected sweeps were run on the final binaries.
