# test-expect-parity lane receipt

## Scope

macOS arm64 (`aarch64-apple-darwin`) only. No Linux, musl or ELF qualification is claimed.

## Inputs

- Base main: `ec0c5d4947a6f87608d882816811ea366a1b4e1e` (branch `lane/test-expect-parity`);
  merged `origin/main` `8349c5f129589e18e989fb32782bb1c245bcfc37` before push (merge commit in branch).
- Shared verified dev store entry:
  `5e9418e7aad93f581ccfa2e62e9f1ac3c62b936e1dc39af84679fa0d7eeedb1c`
  (`<MAIN>/.work/cache/devbuild/entries/...`).
  - `stage4` sha256 `c3ee21e946aedfb12469d5bb210bc942593ff98e915c6a04df65faba6e66e348`.
  - `manifest.tsv` sha256 `7236e6d11d820ddc56d0ebd86547eae91bc05d21c0ad98357b74f7904e019274`.
- Reference source and pinned binaries: `<MAIN>/.work/xsh-ref`, `<MAIN>/.work/ref/{xsh,xsht}`.
- Host: Darwin 27.3.0 arm64.
- Final candidate binaries: `xsh` sha256 `59e731fe2d5ff52e85b256dd48713415bb460c09cfee4e0e30becf99a7c0c780`,
  `xsht` sha256 `4e8761320edc604923a19fb54524140b7b6d64cf6d447c5d644c082bfd4072a1`.

## Reference evidence read

- `<MAIN>/.work/xsh-ref/src/runtime/eval/lowered_run.rs`: `lowered_test_run_script` /
  `lowered_test_run_xsh` / `lowered_native_test_run` (lines 301-470) and
  `script_expectation_failure` (493-529): script temp path, child command argv/env/stdin,
  status = code or 128+signal, success = status 0, substring fragment matching and
  full-output mismatch text.
- `<MAIN>/.work/xsh-ref/src/runtime/eval/lowered_run/module_test.rs`:
  `eval_lowered_test_expect_values` (247-292): argument order/validation and result record.
- `<MAIN>/.work/xsh-ref/src/runtime/eval/modules.rs`: `test_temp_path` (147-176):
  `<temp_root>/<prefix>-<index>` with slash/backslash/colon/NUL sanitized to `_`.
- `<MAIN>/.work/xsh-ref/crates/xsht/src/xsht/test.rs`: `run_native_test` (1692),
  `run_native_test_in_directory` (1923), `native_test_host` (2045),
  `child_module_path` (2366), `test_context_value` (2497), `test_binary` (2345):
  TestContext fields (`name = file::test`, `file`, `temp_root`, `core_dir`, `xsh_bin`),
  child `XSH_MODULE_PATH` from inherited env plus test-file config module roots,
  canonicalized temp root, cleanup.
- `<MAIN>/.work/xsh-ref/src/project.rs` (107-166): nearest `xsht-config.ini`
  `module_path`, defaulting to the config directory.
- `<MAIN>/.work/xsh-ref/src/sema/check/stmt.rs`: `reject_bool_statement` (3041) and
  `reject_discarded_value` (3173-3224), including the final top-level Int exit status.
- `<MAIN>/.work/xsh-ref/tests/xsh/stdlib/test_expect.xsh`: reference self-tests (7 tests).

## Fixes

- `apps/bxsh/src/evaluator.blood`
  - TestContext now carries the full test id (`file::name`), the test file path, and the
    reference `core_dir` derivation (parent-parent absolute), and `x12a_test_context`
    receives `file` (`apps/bxsh/src/x12a_std.blood` updated signature).
  - Test temp root is created recursively, canonicalized with `Fs.resolve`, and removed
    after each test (`Fs.remove_tree`); `test.temp_dir` and `test.temp_file` create parent
    directories (`make_dir_all`), matching reference `create_dir_all`.
  - Nested `test.expect`/`test.run_script`/`test.run_xsh` module resolution now searches
    the script directory, then overlay `XSH_MODULE_PATH` when set, otherwise inherited
    `XSH_MODULE_PATH` plus the nearest test-file `xsht-config.ini` module roots (and the
    script's own config roots); config without `module_path` defaults to its directory.
  - `test.expect`'s returned record now reports `success = status == 0` instead of
    `success = matched`, and mismatch fragments are Rust-Debug quoted (`xa_debug_quote`).
- `apps/bxsh/src/checker.blood`
  - `check.ignored-result` for dropped non-Unit Result values and other dropped non-Unit
    values (skipping inert constructors and the reference `test.expect(...)?` discardable
    call), `check.bool-statement` for Bool expression statements, checked for non-tail
    statements and Unit-typed block tails; final top-level Int statement is allowed as the
    script exit status.
  - Guarded/`within`/`until`/`every` parser-split expression statements are skipped by a
    source-line guard-word check so parser-split conditions are not misreported.
- `apps/bxsh/src/lexer.blood`
  - Bytes literals whose only backslash escape is `\n` decode it to a newline (matching
    reference stdin/byte comparisons); literals with other escapes keep the source slice
    form because application Blood strings cannot carry arbitrary raw bytes.
- `apps/bxsh/tests/test_expect_parity_tests.blood` (8 tests) and
  `apps/bxsh/tests/fail_closed_tests.blood` (bare `test.expect` now expects the reference
  `check.ignored-result` rejection instead of a runtime failure).

## Files changed

- `apps/bxsh/src/checker.blood`
- `apps/bxsh/src/evaluator.blood`
- `apps/bxsh/src/lexer.blood`
- `apps/bxsh/src/x12a_std.blood`
- `apps/bxsh/tests/fail_closed_tests.blood`
- `apps/bxsh/tests/test_expect_parity_tests.blood`
- `receipts/test-expect-parity/README.md`, `probes.txt`, `verify-s1.json`,
  `verify-x12a.json`, `verify-argv.json`

## Reference probes (candidate before → after vs pinned reference)

Sanitized from `.work/tmp/evidence/` probes on the final build:

- `tests/xsh/stdlib/test_expect.xsh`: base candidate 5/7 passed
  (`test_expect_returns_the_output_of_a_matching_run` failed on `success=true` for exit 3,
  `test_expect_unpropagated_statement_is_an_ignored_result` failed missing
  `check.ignored-result`); final candidate **7/7 passed**, matching reference.
- TestContext probe (`tests/ctx.xsh::ctx_fields`): base candidate printed `name=ctx_fields`,
  `file=` and failed the nested `use helper`; final candidate prints
  `name=tests/ctx.xsh::ctx_fields`, `file=tests/ctx.xsh`, canonical temp root, creates
  `temp_dir`/`temp_file` (`sub_name_1-1`, `f-2`, `d-3`) and passes nested module lookup,
  matching reference.
- `test.expect` output probe (`tests/expect_out.xsh::t`): base candidate returned
  `success=true` for exit status 3; final candidate returns `success=false`, status 3,
  stdout/stderr and argument/env/stdin handling matching reference.
- Dropped Result/Record probes (`tests/ignored.xsh`, `inner2.xsh`): base candidate ran
  status 0; final candidate emits `check.ignored-result` (`ignored Result value`,
  `ignored \`TestScriptOutput\` value`), matching reference's rejection.
- Bytes literal probe (`bytes.xsh`): base candidate printed literal `\n` sequences; final
  candidate matches reference output (`a\nb` actual newline for `b"a\nb"`,
  `b"x\n"`, `b"data\n"` stdin). Non-UTF-8 byte escapes (`b"\xff\x00\n"` → reference
  `ff000a`) remain the recorded gap below.

## Tests and negative controls

- New `apps/bxsh/tests/test_expect_parity_tests.blood`: 8 tests covering matched nonzero
  status success flag, TestContext fields and temp helpers, nested project-config module
  resolution, missing-module mismatch diagnostic, debug-quoted mismatch details, statement
  value rules, nested stdin and byte escapes, and negative status/fragment controls
  (`AssertionError.Failed` kind, expected-status message, missing fragment failure).
- Existing `fail_closed_test_expect_controls` updated for reference `check.ignored-result`
  rejection of bare `test.expect`.

## Gates (final build)

- Build: `sh bootstrap/buildlib-tasks build.xsh run apps/build` with
  `XDG_CACHE_HOME=<MAIN>/.work/cache`, `TRANSFUSION_CACHE=<MAIN>/.work/cache`,
  isolated `HOME`/`TMPDIR`, `BLOOD_COLOR=never`: `dev-store HIT 5e9418e7…`, wrapper rc 0,
  both `bxsh.main` and `bxsht.main` built.
- `stage4 --json check` (fresh DB `db-merged-check`, `BLOOD_OBJ_CACHE=0`): `ok: true`,
  0 diagnostics.
- `stage4 --json test bxsh` (fresh DB `db-merged-test`, uncached): picked 212,
  executed 212, passed **212**, failed 0, skipped 0, refused 0 (196 main + 8 new; merged
  `frontier-lower-b2` added 8 tests to the tree).
- S1 oracle (`verify-s1.json`): `pass: true`, verdicts `{"match": 7}`, problems `[]`,
  warnings `[]` (first attempt hit transient `invalid-reference` setup; retry clean).
- x12a oracle (`verify-x12a.json`, `x12a-selection.tsv`): `pass: true`, verdicts
  `{"match": 2}`, problems `[]` (first attempt hit transient candidate
  `ProcessLookupError` setup; retry clean).
- x10cli argv oracle (`verify-argv.json`, `x10cli-argv-selection.tsv`): `pass: true`,
  verdicts `{"match": 12}`, problems `[]`.
- Protected strict sweep over 231 protected baseline files on the merged tree
  (`--baseline apps/bxsh/compat/frontier/baseline.json`, `--jobs 8 --timeout 20`):
  2561 reference tests in scope, matched 992, refused 0, differ 1569, problems `[]`;
  **protected 882/882 matched, `regressed: []`**.
- Targeted strict sweep on 28 top-affected files (539 reference tests, jobs 8, 10s
  watchdog), isolated against merged `origin/main` `8349c5f1` binaries:
  before matched 175, refused 0, differ 364 (`outcome/passed-to-failed` 363,
  `error/trap-integer_overflow` 1; `test.expect` detail rows 261); after matched **181**,
  refused 0, differ **358** (`outcome/passed-to-failed` 357,
  `error/trap-integer_overflow` 1; `test.expect` detail rows 256); fixed 6, regressed 0.
  Against the brief's original `ec0c5d49` base the same 28-file set was 166 -> 172
  matched (also fixed 6, regressed 0).
  Fixed ids: `core/tests/test-boot-clock.xsh::test_a_boot_reading_is_neither_a_stamp_nor_wall_time`,
  `tests/xsh/assertions.xsh::test_boolean_literals_names_and_statement_match_tails`,
  `tests/xsh/assertions.xsh::test_status_and_optional_statements_have_no_truthiness`,
  `tests/xsh/statement-value-contracts.xsh::annotated_value_result_statement_rejected`,
  `tests/xsh/stdlib/test_expect.xsh::test_expect_returns_the_output_of_a_matching_run`,
  `tests/xsh/stdlib/test_expect.xsh::test_expect_unpropagated_statement_is_an_ignored_result`.
## Deferred / gaps

- Full complete strict sweep was not run; host load stayed ~50 and the targeted 28-file /
  231-protected-file sweeps plus all gates were run on the final binaries.
- Remaining `test.expect` frontier rows are overwhelmingly general bxsh parity gaps
  surfaced through nested runs: checker inference/namespace/display-conversion diagnostics
  (`check.type-mismatch`, `check.display-conversion` on `Any`, `check.unresolved-name`,
  `check.unresolved-call`), lowering/std unsupported forms (`lower.unsupported`,
  `bxsh.unsupported` module APIs, `with`/`yield`/run forms), and runtime diagnostic/format
  differences. `test.expect` was not loosened; negative controls still fail mismatches.
- Non-UTF-8 bytes literal escapes (`\x80`-`\xff`, `\0`, `\\`, quotes, `\u{}`) remain
  unqualified because application Blood `str` cannot hold arbitrary raw bytes
  (`@intrinsic` is refused outside std/compiler); only `\n`-only byte literals decode.
  `b"\xff\x00\n".hex()` stays `5c7866665c7830305c6e` versus reference `ff000a`.
- `check.ignored-result`/`check.bool-statement` rely on a source-prefix guard skip for
  parser-split `when`/`unless`/`within`/`until`/`every` statements; branch tails in
  if/match statement position outside Unit-expected blocks and other parser sugar remain
  gaps.
- TestContext temp-root name shape differs (`x12a-test-<pid>` vs
  `xsh-test-<run>-<index>-<name>`) while canonicalized and cleaned; setgid clearing and
  `--keep-temp` are not implemented. `test.run_xsh` options other than `--`, invalid
  TestContext temp_root error semantics, and non-ASCII control escaping in mismatch debug
  quotes remain gaps.
