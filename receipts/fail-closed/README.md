# Fail-closed lowering lane (P0: prevent vacuous-pass compatibility incidents)

Scope: macOS arm64 only (`Darwin 27.3.0 arm64`). No Linux, musl or ELF
qualification is claimed. Production XSH is unchanged; no pins, locks,
provenance, upstream snapshots, scripts, library or compatibility-baseline
files were modified. Paths are sanitized: `<WT>` is the lane worktree,
`<MAIN>` the main checkout, `<CACHE>` the shared cache, `<SCRATCH>` disposable
scratch under `.work/tmp`.

## Inputs

| Input | Value |
| --- | --- |
| Base | `main` `7bc82781c52e7e30c84149888151ca9c09d5f66a` (fast-forward from `93e50957`; doc-only change) |
| Compiler | Blood v0.0.22 dev-store identity `6b2ddd248b46432b8963289ab38ba552fe9b0e332ca375b7b29b043523e1a7b5` (`HIT`) |
| Candidate `xsh` | 1,249,840 B, SHA-256 `3ddb383a18daf80cf1cfe42fd3f6c1268df3707f85d989ad9a87fec6b517be80` |
| Candidate `xsht` | 1,514,529 B, SHA-256 `bd2aa4e7bf61020f92dad17683cfff538348bffb47853e8fca398959935d52db` |
| Audit input | `receipts/frontier/audit-610` on `origin/lane/frontier-audit` (PR #46) |

## Changes

- `apps/bxsh/src/lower.blood`: explicit `Lower.fail`/`lower_program` failure
  path (`failed`, `fail_kind`, `fail_span`, `lower.unsupported` diagnostic with
  node kind and span); every silent `unit_const`/pass-through fallback audited;
  cheap correct lowering implemented; rest fail closed.
- `apps/bxsh/src/ir.blood`: `OP_IS_TYPE` (107), verifier checks `test.expect`
  4 operands and type-test kind; `op_name` updated.
- `apps/bxsh/src/evaluator.blood`: `OP_IS_TYPE`; `OP_TEST_EXPECT` checks status,
  stdout and stderr fragments; lowering failures in nested `test.run_script`,
  `test.expect` and `run_file_args` exit 4.
- `apps/bxsh/src/main.blood`: lowering failure reports diagnostics and exits 4
  (check/load rejection remains 2, runtime trap 3, invalid IR 4).
- `apps/bxsh/tests/fail_closed_tests.blood`: 7 new tests (`fail_closed_*`) with
  IR-level execution, assertion, type-test, `test.expect`, unsupported-node and
  malformed-IR controls.
- `receipts/fail-closed/controls.sh`: 26 shell-level negative/positive controls
  against the built `xsh`/`xsht`.

## Fails-closed inventory

Every unsupported node/statement/expression records the first failure
(`lower.unsupported`, kind `NK_*` + span) and `lower_program` returns false;
no IR is evaluated and `xsh` prints `err[lower.unsupported]: unsupported
construct NK_...` on stderr with exit status 4 and no `ok`/pass output.

| Construct | Disposition |
| --- | --- |
| Unknown AST kind in expression/statement/pattern/call/assignment | fail closed (`NK_UNKNOWN`/kind name) |
| `NK_FLOAT`, `NK_PLACEHOLDER`, `NK_CAST`, `NK_PIPE` | fail closed (no Float IR; placeholders/casts/pipes not implemented) |
| `NK_TRY`, `NK_SPAWN`, `NK_WAIT` | fail closed |
| `NK_DEFER`/`errdefer`, `NK_WITH`/`tempdir`, `NK_WAIT_UNTIL` | fail closed |
| `NK_SCOPE` except `without` block | `env`/`cd`/`atomically`/`ctx` fail closed; `without` block lowers |
| `NK_WHILE` | implemented: `while cond`, `loop`, `while let` with `break`/`continue` |
| `NK_IS` | implemented for builtin type tests (`Int/Str/Bool/Unit/Path/Bytes/Regex/List/Map/Result/Option`) and binding-free patterns; named-type/complex type tests fail closed |
| Pattern binding/test | variants/results/options/list rest/record field extraction implemented; alternation (`PK_ALT`), `is` patterns, rest bindings, unresolved fields, pattern types fail closed |
| `let` pattern mismatch | emits `OP_FAIL` instead of silently ignoring the failed pattern |
| Variant/record constructors | fields come from real children; missing/duplicate/unresolved fields fail closed; unit-error single-field variant placeholder retained |
| Unknown/resolved-less call tag, unknown standard call selector (incl. `test.error_kind`, `test.linux_fake`, `test.unix_fake`, `test.fail`, `test.timeout`) | fail closed (previously `unit_const`) |
| `test.run_script` / `test.run_xsh` | option-free `(ctx, source)` lowers to `OP_TEST_RUN` (real nested execution); any named or extra positional option (`args`/`env`/`stdin`/`name`/`xsh_args`) fails closed |
| `test.expect` | status, stdout and stderr fragments implemented; args/env/stdin/name and extra positional options fail closed; missing source/status fail |
| `Path(text)` call | implemented as `OP_MAKE_PATH`; other unresolved callees/arity fail closed |
| Record literal spread/computed keys/record comprehensions | fail closed |
| `run.*` | only `run.capture --text` lowers; other run forms fail closed |
| Assignments | local ident only; field/index targets fail closed; compound only List+ / Int / Str+ |
| `break`/`continue` outside lowered loop, `yield` outside collect, malformed `for`/`guard`/`collect`/comprehension/`when`/`match` | fail closed |
| Method calls | `trim`, `read_text`, `write` (validated) implemented; unknown method selector fails closed |
| `assert` failure | always traps (`OP_ASSERT` mode 0), never a swallowable Result Err |
| Statement-position Result expression | non-tail expression statements and test-body tails propagate Err through `OP_QUESTION` (trap), never silently discarded |
| F-string unknown part kind | fail closed |
| Missing required call argument/nullish expression node | fail closed |

The `test.expect` semantic option check and the `assert`/statement-position
Result changes answer the three lower/checker/evaluator findings in
`receipts/frontier/audit-610` (PR #46): helper `assert false` inside a no-return-
type proc now traps; `test.*` selector-0 APIs fail closed; `test.expect`
stdout/stderr options are enforced (args/env/stdin/name fail closed).

## Gates (final binary)

| Gate | Command | Result |
| --- | --- | --- |
| Build | `sh bootstrap/buildlib-tasks build.xsh run apps/build` with shared `<CACHE>` | `dev-store HIT 6b2ddd24…` |
| Workspace check | `stage4 --db .work/chain/db-libs-check --json check` in `.work/chain/apps-ws` with `BLOOD_STD_STORE=.work/chain/dev-std-store` | `ok: true`, 0 diagnostics |
| bxsh tests (uncached) | `stage4 --db … --json test bxsh` with `BLOOD_NO_VERDICT_CACHE=1` | 74 picked, 74 passed, 0 failed, 0 refused (67 prior + 7 new) |
| S1 oracle | `python3 scripts/oracle.py verify … --reference-dir <MAIN>/.work/ref --candidate-dir .work/chain/out` | `pass: true`, match 7/7 (first run hit a transient oracle `candidate-setup-error` on `s1-test-declaration` with empty stdout/stderr; immediate rerun and direct `xsht` run pass) |
| x12a oracle | `python3 scripts/oracle.py verify --selection apps/bxsh/parity/x12a-selection.tsv …` | `pass: true`, match 2/2 |
| x10cli argv oracle | `python3 scripts/oracle.py verify --selection apps/bxsh/parity/x10cli-argv-selection.tsv …` | `pass: true`, match 12/12 |
| Fail-closed controls | `sh receipts/fail-closed/controls.sh` | 26 passed, 0 failed (also 26/26 under `dash` before the last two controls were added) |
| Shellcheck | `shellcheck --shell=sh --enable=check-extra-masked-returns receipts/fail-closed/controls.sh` | rc 0 |

## Negative controls

`sh receipts/fail-closed/controls.sh` passes 26/26:

- `unsupported-{defer,float,pipe,cast,with,placeholder,spawn,try,wait}`: `xsh`
  exits 4, stdout empty, stderr `err[lower.unsupported]: unsupported construct
  NK_*`.
- `top-level-assert-false` exits 3 with `assertion failed`;
  `top-level-assert-true` exits 0.
- `xsht test --exact-id` fails (exit 1, `FAILED`, stderr `assertion failed`) for
  `for x in [1,2] { assert false }`, `if true { assert false }`, a matching
  `match` arm asserting false, and a plain assertion; `assert true` passes.
- `helper-assert-fails` fails a test whose no-return-type helper asserts
  `x == 1` with `helper(2)` (and `helper-assert-ok` passes).
- `expect-status-mismatch`, `expect-stdout-mismatch` and `expect-bare-mismatch`
  fail; `expect-match` passes; `expect-nested-unsupported` fails with
  `lower.unsupported`.
- `xsht-unsupported-module` (test body `defer`) exits 2 with the
  `lower.unsupported` diagnostic and no `ok`.
- `run-xsh-option-free` runs `test.run_xsh(ctx, source)` for real and passes;
  `run-xsh-optioned` (`args: []`) fails module preparation with
  `lower.unsupported` instead of dropping the option.

`apps/bxsh/tests/fail_closed_tests.blood` adds 7 tests covering the same
controls at the checker/lowering/IR level plus an unknown node (`ast_kind=200`)
diagnostic, check-vs-lowering diagnostic distinction, IR verifier rejection of
bad opcode (`verify.invalid-ir`), `while`/loop validity, `is` type tests, and
`test.expect` status/stdout matching.

## Frontier (baseline protected 610)

Command (final binary; `problems: []`; candidate pair above):

```sh
python3 scripts/frontier.py run \
  --candidate .work/chain/out/xsht --candidate-xsh .work/chain/out/xsh \
  --source <MAIN>/.work/xsh-ref \
  --reference-dir apps/bxsh/compat/reference/native \
  --baseline apps/bxsh/compat/frontier/baseline.json \
  --jobs 2 --timeout 10 --memory-mb 512 \
  --out-dir .work/frontier/failclosed-final
```

Full sweep (1,235 files / 17,829 tests, 540.8 s), complete scope:

| metric | before (`main` baseline) | after (this lane) |
|---|---:|---:|
| matched | 610 | **137** (131 protected preserved + 6 new) |
| protected matched | 610 / 610 | **131 / 610** |
| protected regressed | 0 | **479** (448 baseline `passed`, 31 baseline `failed`) |
| refused | 11,394 | 17,029 |
| differ | 5,825 | 663 |
| problems | none | none |

`run.json` exit status is 1 only because 479 protected baseline ids are
regressed by design: they passed via silent lowering fallbacks. Per-id evidence
for every one of the 479 is in [`remanded-ids.tsv`](remanded-ids.tsv)
(`test_id`, `baseline_outcome`, `candidate_outcome`, `candidate_first_cause`,
`change_class`, `audit_category`, `detail`); the aggregate is in
[`frontier-summary.json`](frontier-summary.json). None were hacked back to
`unit_const`.

The 6 new matches (not in the baseline) are:

- `tests/xsh/operand-order-scalars.xsh::test_operand_order_path_from_evaluates_its_value_once`
- `tests/xsh/statement-route-oracles.xsh::test_stmt_loop`
- `tests/xsh/statement-value-contracts.xsh::empty_proc_success`
- `tests/xsh/statement-value-contracts.xsh::explicit_nested_error`
- `tests/xsh/typed-scalar-route-oracles.xsh::test_expr_unit`
- `tests/xsh/typed-scalar-route-oracles.xsh::test_prepared_constant_value_remains_42`

### Audit-610 vacuous-pass list (114): all now regress

Mapping of `receipts/frontier/audit-610` confirmed-vacuous ids onto this run:

| audit mechanism | ids | now matching | now failing honestly |
|---|---:|---:|---|
| helper assertion Err swallowed by bare call | 90 | 0 | 89 `refused/lower.unsupported`, 1 `failed/assertion` |
| sole assertions are `test.*` APIs (`CK_CALL_STD` selector 0) | 16 | 0 | 16 `refused/lower.unsupported` |
| platform-guarded assertions (`if mounted`; `/proc/self/mountinfo` absent) | 2 | 0 | 2 `refused/lower.unsupported` |
| no assertion reachable in body/helpers | 6 | 0 | 6 `refused/lower.unsupported` |
| **total** | **114** | **0** | **113 refused + 1 failed** |

None of the 114 passes any more. The 90 helper ids fail because their test
files also call other now-fail-closed constructs (mostly std-module selector 0,
`test.run_script` options, or scopes); the direct helper-assertion trap itself
is pinned by `helper-assert-fails` and `fail_closed_assertions_and_loop_negative_controls`.

Supplemental `test.expect` semantic-option suspects (131): 91 regress (30
`outcome/passed-to-failed` on the new enforced stdout/stderr expectations, 61
`refused/lower.unsupported` on unsupported options/constructs) and 40 still
match with status and stdout/stderr now enforced (option-free or matching
fragments); unsupported `args`/`env`/`stdin`/`name` options fail closed.

### Remanded protected ids by change class (479)

| class | ids |
|---|---:|
| `lower.unsupported`: std module call (selector 0, e.g. `fs.*`, `bytes.*`, `process.*`, `test.*`) | 207 |
| `test.expect` status/stdout/stderr mismatch (nested script now fails closed or differs) | 50 |
| `lower.unsupported`: unresolved call target | 41 |
| `lower.unsupported`: `test.expect` option (`args`/`env`/`stdin`/`name`) | 41 |
| `lower.unsupported`: record spread/computed keys | 37 |
| `lower.unsupported`: `test.run_script` option | 33 |
| `lower.unsupported`: pipe stage | 17 |
| `failed/assertion` after lower/check change | 11 |
| `lower.unsupported`: `Float` | 8 |
| `lower.unsupported`: `run.*` form | 7 |
| `lower.unsupported`: `env`/`cd`/`atomically`/`ctx` scope | 7 |
| `lower.unsupported`: `yield` outside collect | 6 |
| `lower.unsupported`: `defer` | 4 |
| `lower.unsupported`: assignment target (`field`/`index`) | 3 |
| `lower.unsupported`: pattern (`PK_ALT`/`PK_IS`/rest) | 3 |
| `lower.unsupported`: cast | 2 |
| `lower.unsupported`: top-level `let` read | 1 |
| `lower.unsupported`: `try`/`spawn`/`wait` | 1 |

The 31 baseline `failed` protected ids (failure-class-only matches per audit)
are also remanded; they now refuse with `lower.unsupported` (22 std module
calls, 4 unresolved calls, 3 run forms, 2 casts) instead of matching by
failure class.

First-cause distribution moved as expected: `refused/lower.unsupported` went
from 0 to 5,761 rows (of which 479 are the remanded protected ids) and
`outcome/passed-to-failed` from 5,688 to 663 rows; `refused/check.type-mismatch`
(5,246) and `refused/check.display-conversion` (2,041) are unchanged because
the checker is unchanged.

## Gaps / deferred

- Real semantics for `defer`/`errdefer`, `with`/`tempdir`, `try`/`retry`,
  `spawn`/`wait`, `while`/`loop` beyond the implemented subset, `Float`,
  `as` conversions, pipe stages (`|>`), named-type `is` tests, record/enum
  comprehensions, record spread and `run.{text,bytes,status,capture --bytes}`,
  `test.error_kind`/`test.fail`/`test.linux_fake`/`test.unix_fake`/`test.timeout`
  and `test.expect` args/env/stdin options remain unsupported and fail closed.
- Generic/standard std call selector 0 APIs are fail closed rather than
  implemented.
- No Linux/musl/ELF qualification.
