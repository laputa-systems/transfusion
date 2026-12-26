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
| Base | `main` `c82bcb01` (merged into the lane at `90642376`; includes PR #47/#48/#49/#50 incl. strict failure judge) |
| Compiler | Blood v0.0.22 dev-store identity `5e9418e7aad93f581ccfa2e62e9f1ac3c62b936e1dc39af84679fa0d7eeedb1c` (`HIT`) |
| Candidate `xsh` | 1,482,224 B, SHA-256 `cdf06523fc376bad38d78adbb4b147518a4b0e955549c482716646a6c2037665` |
| Candidate `xsht` | 1,730,321 B, SHA-256 `0c4e37689f115dc95579e4b5d281a0c6a49cb29b94d3b493483a4d9e8cadc6eb` |
| Audit input | `receipts/frontier/audit-610` on `origin/lane/frontier-audit` (PR #46) |

## Changes

- `apps/bxsh/src/lower.blood`: explicit `Lower.fail`/`lower_program` failure
  path (`failed`, `lower.unsupported` diagnostic with node kind and span); every
  silent `unit_const`/pass-through fallback audited; cheap correct lowering
  implemented; rest fail closed. After merging `origin/main`, main's new
  lowering (casts, `is`, module/method calls, `cd`/`without` scopes, record
  spread/comprehension, `defer`, host args, all run forms) is preserved with
  fail-closed guards on its remaining fallbacks.
- `apps/bxsh/src/ir.blood`: `OP_TEST_EXPECT` verifier accepts 2–5 operands
  (main's `OP_IS_TYPE`/`OP_CAST`/`OP_CALL_MODULE`/`OP_CALL_METHOD`/scope/map
  merge check retained).
- `apps/bxsh/src/evaluator.blood`: `OP_TEST_EXPECT` checks status, stdout and
  stderr fragments and passes `args`; `OP_CAST` traps on unsupported target
  types, `OP_MAP_MERGE` traps on non-Record operands, unknown module/method
  calls fail with `EVAL_UNSUPPORTED` instead of returning unit, and
  `test.error_kind` compares the real error kind (unwrapping `Result`, using
  the host error's kind field or family/variant name); lowering failures in
  nested `test.run_script`, `test.expect` and `run_file_args` exit 4.
- `apps/bxsh/src/main.blood`: lowering failure reports diagnostics and exits 4
  (check/load rejection remains 2, runtime trap 3, invalid IR 4).
- `apps/bxsh/tests/fail_closed_tests.blood`: 7 `fail_closed_*` tests with
  IR-level execution, assertion, type-test, `test.expect`, unsupported-node and
  malformed-IR controls.
- `receipts/fail-closed/controls.sh`: 25 shell-level negative/positive controls
  against the built `xsh`/`xsht`.

## Fails-closed inventory

Every unsupported node/statement/expression records the first failure
(`lower.unsupported`, kind `NK_*` + span) and `lower_program` returns false;
no IR is evaluated and `xsh` prints `err[lower.unsupported]: unsupported
construct NK_...` on stderr with exit status 4 and no `ok`/pass output.

| Construct | Disposition |
| --- | --- |
| Unknown AST kind in expression/statement/pattern/call/assignment | fail closed (`NK_UNKNOWN`/kind name) |
| `NK_FLOAT`, `NK_PLACEHOLDER`, `NK_PIPE` | fail closed (no Float IR; placeholders/pipes not implemented) |
| `NK_CAST` | lowers to `OP_CAST` (Path/Str/Bytes/Int conversions); unsupported target types/values trap at runtime |
| `NK_IS` | lowers via `OP_IS_TYPE` using resolved type ids; unresolved type targets and binding patterns fail closed |
| `NK_TRY`, `NK_SPAWN`, `NK_WAIT`, `NK_WAIT_UNTIL` | fail closed |
| `NK_DEFER`/`errdefer`, `NK_WITH`/`tempdir` | plain `defer` runs on exit (main); `errdefer`, `with`, `tempdir` fail closed |
| `NK_SCOPE` | `cd` (flag 1) and `without` (flag 3) lower; `env`/`atomically`/`ctx` fail closed |
| `NK_WHILE` | implemented: `while cond`, `loop`, `while let` with `break`/`continue`; unknown forms fail closed |
| Pattern binding/test | variants/results/options/list rest/record field extraction/`PK_IS` implemented; alternation (`PK_ALT`), rest bindings, unresolved fields, pattern types fail closed |
| `let` pattern mismatch | emits `OP_FAIL` instead of silently ignoring the failed pattern |
| Variant/record constructors | fields come from real children; missing/duplicate/unresolved fields fail closed; unit-error single-field variant placeholder retained |
| Module calls | `time`/`bytes`/`text`/`fs`/`io`/`error`/`regex`/`test`/`env`/`process` lower to `OP_CALL_MODULE`; unknown members fail at runtime with `EVAL_UNSUPPORTED` (no unit result) |
| Standard calls without a runtime module (selector 0) and unresolved call targets | fail closed (previously `unit_const`) |
| `test.error_kind`, `test.ok`, `test.eq`, `test.ne`, `test.fail`, `test.skip` | real runtime semantics in `call_module_core`; `test.linux_fake`/`test.unix_fake`/`test.timeout` fail at runtime with `EVAL_UNSUPPORTED` |
| `test.run_script` / `test.run_xsh` | lowers to `OP_TEST_RUN` with `(source, args)`; any other named or extra positional option fails closed |
| `test.expect` | status, stdout, stderr fragments and `args` implemented; `env`/`stdin`/`name` and extra positional options fail closed; missing source/status fail |
| Test temp helpers | `temp_path`/`temp_dir`/`temp_file` with `name`/`contents`; other options fail closed |
| Record literals | fields, computed keys (`OP_MAP_SET`), spread (`OP_MAP_MERGE`) and record comprehensions lower; unknown element/field shapes fail closed |
| `run.*` | `run.capture --text/--bytes`, `run.text`, `run.bytes`, `run.status` lower to `OP_RUN_CAPTURE`; unknown run forms fail closed |
| Assignments | local ident only; field/index targets fail closed; compound only List+ / Int / Str+ |
| `break`/`continue` outside lowered loop, `yield` outside collect, malformed `for`/`guard`/`collect`/`comprehension`/`when`/`match` | fail closed |
| Method calls | main's native method surface (`call_method_core`) plus validated `trim`/`read_text`/`write`; unknown method selector fails with `EVAL_UNSUPPORTED` |
| `assert` failure | always traps (`OP_ASSERT` mode 0), never a swallowable Result Err |
| Statement-position Result expression | non-tail expression statements and test-body tails propagate Err through `OP_QUESTION` (trap), never silently discarded |
| F-string unknown part kind | fail closed |
| Missing required call argument/nullish expression node | fail closed |

The `test.expect` semantic option check, the `assert`/statement-position Result
changes and the `test.error_kind` implementation answer the three
lower/checker/evaluator findings in `receipts/frontier/audit-610` (PR #46):
helper `assert false` inside a no-return-type proc now traps; `test.*` APIs no
longer lower to `unit_const`; `test.expect` stdout/stderr options are enforced
(args are passed; env/stdin/name fail closed).

## Gates (merged binary)

| Gate | Command | Result |
| --- | --- | --- |
| Build | `sh bootstrap/buildlib-tasks build.xsh run apps/build` with shared `<CACHE>` | `dev-store HIT 5e9418e7…` |
| Workspace check | `stage4 --db .work/chain/db-libs-check --json check` in `.work/chain/apps-ws` with `BLOOD_STD_STORE=.work/chain/dev-std-store` | `ok: true`, 0 diagnostics |
| bxsh tests (uncached) | `stage4 --db … --json test bxsh` with `BLOOD_NO_VERDICT_CACHE=1` | 86 picked, 86 passed, 0 failed, 0 refused (merged suite incl. 7 `fail_closed_*` tests) |
| S1 oracle | `python3 scripts/oracle.py verify … --reference-dir <MAIN>/.work/ref --candidate-dir .work/chain/out` | `pass: true`, match 7/7 |
| x12a oracle | `python3 scripts/oracle.py verify --selection apps/bxsh/parity/x12a-selection.tsv …` | `pass: true`, match 2/2 |
| x10cli argv oracle | `python3 scripts/oracle.py verify --selection apps/bxsh/parity/x10cli-argv-selection.tsv …` | `pass: true`, match 12/12 (two earlier attempts hit transient oracle `ProcessLookupError`/`invalid-reference` setup errors; third clean) |
| Fail-closed controls | `sh receipts/fail-closed/controls.sh` | 25 passed, 0 failed |
| Shellcheck | `shellcheck --shell=sh --enable=check-extra-masked-returns receipts/fail-closed/controls.sh` | rc 0 |

## Negative controls

`sh receipts/fail-closed/controls.sh` passes 25/25:

- `unsupported-{defer,float,pipe,with,placeholder,spawn,try,wait}`: `xsh` exits 4,
  stdout empty, stderr `err[lower.unsupported]: unsupported construct NK_*`
  (`defer` control uses `errdefer`, the unimplemented defer variant).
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
- `xsht-unsupported-module` (test body `with`) exits 2 with the
  `lower.unsupported` diagnostic and no `ok`.
- `run-xsh-option-free` runs `test.run_xsh(ctx, source)` for real and passes;
  `run-xsh-optioned` (`env: {}`) fails module preparation with
  `lower.unsupported` instead of dropping the option.

`apps/bxsh/tests/fail_closed_tests.blood` adds 7 tests covering the same
controls at the checker/lowering/IR level plus an unknown node (`ast_kind=200`)
diagnostic, check-vs-lowering diagnostic distinction, IR verifier rejection of
bad opcode (`verify.invalid-ir`), `while`/loop validity, `is` type tests,
`test.expect` status/stdout matching, and runtime `EVAL_UNSUPPORTED` for
`test.linux_fake`.

## Frontier (baseline protected 610)

Command (merged binary above; `problems: []`):

```sh
python3 scripts/frontier.py run \
  --candidate .work/chain/out/xsht --candidate-xsh .work/chain/out/xsh \
  --source <MAIN>/.work/xsh-ref \
  --reference-dir apps/bxsh/compat/reference/native \
  --baseline apps/bxsh/compat/frontier/baseline.json \
  --jobs 2 --timeout 10 --memory-mb 512 \
  --out-dir .work/frontier/failclosed-merged
```

Full sweep (1,235 files / 17,829 tests, 1313.9 s), complete scope, merged
`origin/main` `c82bcb01` (includes PR #47/#48/#49 and the strict failure judge
from PR #50):

| metric | before (`main` baseline) | after (this lane, merged) |
|---|---:|---:|
| matched | 610 | **311** (223 protected preserved + 88 new) |
| matched by outcome | 579 passed + 31 failed | **311 passed, 0 failed** |
| protected matched | 610 / 610 | **223 / 610** |
| protected regressed | 0 | **387** (356 baseline `passed`, 31 baseline `failed`) |
| refused | 11,394 | 15,876 |
| differ | 5,825 | 1,642 |
| problems | none | none |

The strict failure judge now refuses failure-class-only matches, so the 31
baseline `failed` ids can no longer match; they also refuse with
`lower.unsupported`/runtime unsupported on this candidate. `run.json` exits 1
only because 387 protected baseline ids are regressed by design: the baseline
was ratcheted at `93e50957`/`daf342f6` (runs 13–14, before PR #47/#48/#49/#50),
and those ids passed via silent lowering fallbacks (or failure-class-only
matches). Per-id evidence for every one of the 387 is in
[`remanded-ids.tsv`](remanded-ids.tsv) (`test_id`, `baseline_outcome`,
`candidate_outcome`, `candidate_first_cause`, `change_class`, `audit_category`,
`detail`); the aggregate is in [`frontier-summary.json`](frontier-summary.json).
None were hacked back to `unit_const`. The 88 new matches are listed in
`frontier-summary.json` (`matched_new_ids`); they include main's new cast/is/
run/module-call/loop/record-spread lowering surfaced by the fail-closed fixes.

### Audit-610 vacuous-pass list (114)

Mapping of `receipts/frontier/audit-610` confirmed-vacuous ids onto this run:

| audit mechanism | ids | now regress honestly | still match | why the matches are now effective |
|---|---:|---:|---:|---|
| helper assertion Err swallowed by bare call | 90 | 66 (35 refused, 31 failed assertions) | 24 | helper `assert` now traps and statement-position Result propagates; mutation (`assert false` at start of `expect_accepted` in checker-commands.xsh) makes the test FAIL (see `mutation-controls.txt`); they pass because candidate checker/services accept those sources |
| sole assertions are `test.*` APIs (`CK_CALL_STD` selector 0) | 16 | 15 refused | 1 | `test.error_kind` now compares the real error kind; mutating the expected kind in regex_backtracking.xsh makes the test FAIL (`test.error_kind failed`, `mutation-controls.txt`) |
| platform-guarded assertions (`if mounted`; `/proc/self/mountinfo` absent) | 2 | 2 refused (`??` on dynamic `Error` field fails closed) | 0 | — |
| no assertion reachable in body/helpers | 6 | 4 refused | 2 | structurally no-assertion (`bytes_views.xsh`); audit removes at strict re-anchor |
| **total** | **114** | **87** | **27** | 25 verified effective by mutation, 2 structural no-assertion |

The 24 still-matching helper ids pass because the helper's assertion executes
and passes (they are no longer vacuous: the assertion trap is pinned by
`helper-assert-fails`, `fail_closed_assertions_and_loop_negative_controls` and
the mutation control above). The 2 `bytes_views` ids are the audit's structural
no-assertion tests with nothing to fail closed.

Supplemental `test.expect` semantic-option suspects (131): 79 regress (45
`outcome/passed-to-failed` on the now-enforced stdout/stderr expectations, 34
`refused/lower.unsupported` on unsupported options/constructs) and 52 still
match with status, stdout, stderr and `args` now enforced; `env`/`stdin`/`name`
options fail closed.

### Remanded protected ids by change class (387)

| class | ids |
|---|---:|
| `lower.unsupported`: `test.expect` option (`env`/`stdin`/`name` or extra positional) | 108 |
| `lower.unsupported`: pipe stage (`\|>`) | 50 |
| `failed`: `test.expect` status/stdout/stderr mismatch (nested behavior differs) | 45 |
| `failed`: assertion after lower/check change (helper assertions now surface real candidate drift, e.g. `xsht fmt/lint/runtime-stats` unknown commands, `xsht check` temp-file naming, checker acceptance) | 42 |
| `lower.unsupported`: `test.run_script` option | 38 |
| `lower.unsupported`: std module call without a runtime module (selector 0) | 32 |
| `lower.unsupported`: `??` on dynamic/`Error` operand (e.g. `failure.errno ?? 0`) | 19 |
| `lower.unsupported`: top-level `let` binding read | 13 |
| `lower.unsupported`: `Float` | 8 |
| `lower.unsupported`: `yield` outside collect | 6 |
| `lower.unsupported`: unresolved call target | 6 |
| `lower.unsupported`: `try`/`spawn`/`wait` | 6 |
| `lower.unsupported`: assignment target (`field`/`index`) | 4 |
| `lower.unsupported`: pattern (`PK_ALT`/rest/unresolved) | 3 |
| `lower.unsupported`: unknown run form | 2 |
| `lower.unsupported`: `env`/`atomically`/`ctx` scope | 2 |
| runtime `EVAL_UNSUPPORTED`: `test.timeout` | 1 |
| `lower.unsupported`: `errdefer` | 1 |
| runtime `EVAL_UNSUPPORTED`: `test.unix_fake` | 1 |

By baseline outcome: 356 baseline `passed` + 31 baseline `failed`. By audit
category: 79 `expect-options`, 66 helper-swallowed, 15 test-api, 4 no-assert,
2 platform-guard, 221 unclassified by the audit.

First-cause distribution (17,829 tests): `refused/lower.unsupported` 5,091
(from 0), `refused/check.type-mismatch` 6,059, `refused/check.display-conversion`
1,674, `outcome/passed-to-failed` 1,637, `refused/check.unknown-module-api`
1,224, `refused/check.unknown-method` 931, `refused/check.unknown-variant` 471,
`match` 311, `refused/check.unknown-field` 199,
`refused/check.unresolved-call` 89, `error/memory-limit` 3.

## Gaps / deferred

- Remaining unsupported constructs that fail closed: `errdefer`, `with` /
  `tempdir`, `try`/`retry`, `spawn`/`wait`, `Float`, pipe stages (`|>`),
  `env`/`atomically`/`ctx` scopes, dynamic/`Error`-operand `??` (until host
  error fields like `errno`/`path` are modeled), top-level `let` reads,
  unresolved `is` type targets, alternation and rest-binding patterns,
  `test.expect` `env`/`stdin`/`name` options, `test.run_script` options other
  than `args`, and standard module calls with no runtime module.
- Module/method calls whose member is not implemented in the runtime now fail
  at runtime with `EVAL_UNSUPPORTED` (exit 4) rather than returning unit.
- `test.linux_fake`/`test.unix_fake`/`test.timeout` are not implemented and
  fail at runtime with `EVAL_UNSUPPORTED`.
- No Linux/musl/ELF qualification.
