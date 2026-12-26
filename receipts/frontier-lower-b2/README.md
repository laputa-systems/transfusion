# Frontier lower-b2 lane — remaining `lower.unsupported` families after lower-a

Scope: **macOS arm64 only** (`aarch64-apple-darwin`), dev build on the campaign host.
Production XSH is unchanged; reference authority is pinned Rust XSH at
`6aa5a740ab1fb218bad6ec161c96edbfda9d99c8` in `<MAIN>/.work/xsh-ref` with probes from
`<MAIN>/.work/ref/{xsh,xsht}`. No BPOZ source or harness was copied.

## Inputs / branch

| Input | Value |
| --- | --- |
| Base | `origin/main` `d8b2e8e16600c98f80f7894dcf14ab2308e8b8d4` |
| Merged main (current) | `origin/main` `ec0c5d4947a6f87608d882816811ea366a1b4e1e` (xsht-lint-fmt `f956decd`: xsht lint/fmt + parser `{ident}` record heuristic and `--accept` skip in run forms; spawn-wait-runtime `b5ef8b1f`: OP_SPAWN/OP_WAIT/OP_SPAWN_RUN, Command plan spawn, wait/cancel/kill/which, Status maps, xa_map_put_keep/xa_str_vec_to_list dedupe) merged into `lane/frontier-lower-b2` at merge commit `94e61844` |
| Merged main (earlier) | `origin/main` `aaee13ee5b09afe13da11ac13b607a5deeb3c28a` (std-unix-module `a5a2fb86` + std-module-members) merged at `a498311c` |
| Branch | `lane/frontier-lower-b2` |
| Dev-store entry | identity `5e9418e7aad93f581ccfa2e62e9f1ac3c62b936e1dc39af84679fa0d7eeedb1c` (HIT) |
| stage4 sha256 | `c3ee21e946aedfb12469d5bb210bc942593ff98e915c6a04df65faba6e66e348` |
| std-store manifest sha256 | `345972e6124c3c35dcfa9df5095890a7af920673349419a5362148a933efc83d` |
| Candidate `xsh` (merged ec0c5d49 tree) | 2,425,824 B, SHA-256 `379e5612bc73c9aed5d7af6a43febc8d11ff81e31b8b909f9aca787fc6083e77` |
| Candidate `xsht` (merged ec0c5d49 tree) | 2,872,737 B, SHA-256 `e80cacc5df554804283cd5db06b0ae43892f0cf55a3bb6b602b3714d265d4966` |
| Candidate `xsh` (merged aaee13ee tree) | 2,392,624 B, SHA-256 `1d0a503c98a2c6cba778ca27d2c6528b6a4d27000e1fd19830f60e4f641b6c24` |
| Candidate `xsht` (merged aaee13ee tree) | 2,657,489 B, SHA-256 `c9055cd48fbf12428f72e369bb2f067b9d4301d4d46dc8e485c2ed8b253a9a25` |
| Candidate `xsh` (pre-merge) | SHA-256 `598d9bc9a234f12f725e556b8ba248e4dd9a82805bf5f3b34885968014dcbade` |
| Candidate `xsht` (pre-merge) | SHA-256 `2e622b7dce5b8133a0744b734ce0436f63b358150b6acdfc3943126d3e9b71c7` |
| Host | macOS arm64 (Darwin), dev build |

Commands ran from `<WT>` with the shared offline cache:

```sh
export XDG_CACHE_HOME=<MAIN>/.work/cache
export HOME="$PWD/.work/home" TMPDIR="$PWD/.work/tmp" BLOOD_COLOR=never
sh bootstrap/buildlib-tasks build.xsh run apps/build
```

## Implementation

- `apps/bxsh/src/parser.blood`: preserve retry options (delay list, `on (pattern)`,
  `backoff first..cap within limit`) on `NK_TRY` (`ast_a` mode, `ast_b` on-pattern,
  children body/delays); parse `within DURATION { ... }` scope (`NK_SCOPE` kind 4) in
  expression/statement position; parse `tempdir NAME [at PATH] { ... }` in expression
  position and mark `NK_WITH` `ast_a = 1`; parse `wait until ... within ... [every D |
  backoff A..B]` into `NK_WAIT_UNTIL` fields with `NONE` absent sentinels; accept
  `.Variant {field}` patterns in head position without swallowing `if`/`while` bodies.
- `apps/bxsh/src/checker.blood`: type retry forms (delay list `List[Int]`, durations
  `Int`, on-pattern against `Error`, body result, `Result[ok, err]` with expected error
  family); `within` scope (`NK_SCOPE` kind 4: Int duration, `Result[body, Error]`);
  `tempdir` binding `Path`; `wait until` condition/durations typing.
- `apps/bxsh/src/lower.blood`: inline placeholder stage callbacks (`where .field == x`,
  `map .field`, `map . + 1`, `in .`, named `block:` callback argument) via
  `lw_expr_has_placeholder`; full function-call argument binding by position/name with
  variadic list spread (`@xs`) and record-literal/named spread (`...{...}`), record
  constructor spread (literal fields and dynamic record source with `OP_MAP_HAS`
  conditional default selection) and method/std-method named spreads; `replace`
  `from`/`with` label ordering; `PK_ALT` pattern alternatives with per-alternative
  success/fall-through branches and bind after match; `is` expressions for type tests,
  builtin facets, nested patterns and non-binding patterns; facet tests in patterns
  (`PK_IS`); `yield @list` delegation inside `collect`; retry lowering (list and
  backoff loops, on-pattern give-up, attempt errors through `OP_TRY_PUSH/POP/RESULT`);
  `within` scope (deadline push/pop, catch turnaround with `OP_WITHIN_TIMEOUT`);
  `tempdir` scope (open/fail-closed entry error, body, removal, Result wrapper and
  `?` unwrap); `wait until` polling loop (condition, deadline check, `every`/`backoff`
  sleep clamped to remaining limit, timeout via `Result` + `OP_QUESTION`); plain `run`
  statement uses internal code 9 (inherit stdio, fail on nonzero), value uses code 6,
  `run.stream --text/--bytes` codes 7/8; `try run.stream` accepted.
- `apps/bxsh/src/ir.blood`: opcodes and verifier entries for `OP_MAP_HAS` (140),
  `OP_IS_FACET` (141), `OP_SLEEP` (142), `OP_NOW_MS` (143), `OP_WITHIN_PUSH` (144),
  `OP_WITHIN_POP` (145), `OP_WITHIN_TIMEOUT` (146), `OP_TEMPDIR_OPEN` (147),
  `OP_PATH_REMOVE_TREE` (148); main's `OP_SPAWN`/`OP_WAIT`/`OP_SPAWN_RUN` stay at
  130/131/132. (On the original lane branch these were 130–139; renumbered on the
  ec0c5d49 merge and the unused `OP_TIMEOUT_RAISE` removed.)
- `apps/bxsh/src/evaluator.blood`: facet matching (`Machine.is_facet`,
  `xa_variant_facets`, host I/O errno mapping, HOST_ERR_FAMILY kind-string variant
  matching in `variant_matches`); `OP_IS_FACET`, `OP_MAP_HAS`; sleep/now ops;
  within deadline stack and per-instruction deadline check in both interpreters (deadline
  delivery disables the frame before jumping to its catch block; cross-frame unwind via
  `EVAL_WITHIN`, frame-exit stack restoration); `OP_WITHIN_TIMEOUT` builds the
  `Timeout`-facet `Error` with the reference message wording
  (`the block did not finish within DURATION`); `OP_TEMPDIR_OPEN` creates fresh
  directories (`TMPDIR`/`/tmp`, collision-safe create) or clears/creates an explicit
  path; `OP_PATH_REMOVE_TREE`; `Machine.run_inherit_env` for plain `run` and host
  run-form handling for codes 6/7/8/9 (inherited stdio, failure propagation, stream
  line lists); `Str.replace` method fallback for named/spread args.
- `apps/bxsh/tests/frontier_lower_b2_tests.blood`: 8 seeded tests covering inline
  placeholder callbacks, spreads/constructors, `.Variant` and alternative patterns,
  nested/facet `is` tests, retry list/filter/backoff/[] forms, within/wait-until/tempdir,
  run-form lowering/verification, and fail-closed controls.
- `apps/bxsh/tests/fail_closed_tests.blood`: retry negative control replaced with the
  still-refused `atomically` scope; errdefer/with/spawn/wait controls retained.

## Reference evidence

- SPEC (`<MAIN>/.work/xsh-ref/docs/SPEC.md`): 6.10 Patterns (`is` tests, alternatives,
  `as`, `.Variant {fields}`), 8.6 Control flow (`wait until`, `every`, `backoff`),
  8.7 defer/errdefer (errdefer stays unimplemented), 8.8 `retry` (`[]`, list,
  `on (pattern)`, `backoff first..cap within limit`, attempt Result), 9.5 stream
  producers, 10.4 `with`/`tempdir`, 11.1–11.6 run forms/options, 13.3–13.4 stages
  (`where`/`map` inline placeholders and named functions), formal Sugar expansions.
- Reference implementation: `<MAIN>/.work/xsh-ref/src/runtime/eval/lower*`,
  `src/runtime/eval/lower/patterns.rs`, `crates/xsh-registry/src/errors.rs`
  (`ErrorFacet`, `process_error_facets`, `HOST_IO_FACETS`).
- Probes against `<MAIN>/.work/ref/xsh` / `xsht` and the candidate binaries for:
  stage placeholders (`where .name.starts_with`, `where . % 2 == 0`), spreads
  (`pipeline_join("[", value: _, ...{suffix: "]"})`, `Config(...supplied)` with
  default field, `replace(...{from,with})`), `is` facet/variant patterns,
  `retry [0ms,0ms] on (Transient.Slow)`, `retry backoff`, `within` success/timeout,
  `wait until` polls/timeout/backoff, `tempdir`/`tempdir at`, plain `run false`
  propagation, `run.text`, `run.stream --text | collect()`.

## Merge of `origin/main` `ec0c5d49` (current tree)

- Conflicts resolved keeping both sides:
  - `apps/bxsh/src/ir.blood`: opcode collisions at 130–132. Kept main's
    `OP_SPAWN`/`OP_WAIT`/`OP_SPAWN_RUN` at 130/131/132 and renumbered the lane's
    ops to `OP_MAP_HAS` 140, `OP_IS_FACET` 141, `OP_SLEEP` 142, `OP_NOW_MS` 143,
    `OP_WITHIN_PUSH` 144, `OP_WITHIN_POP` 145, `OP_WITHIN_TIMEOUT` 146,
    `OP_TEMPDIR_OPEN` 147, `OP_PATH_REMOVE_TREE` 148; dropped the unused
    `OP_TIMEOUT_RAISE`; merged `op_known`, op-name table and the verifier
    (spawn/wait membership in the one-operand branch, field-name range check for
    `OP_FIELD_GET`/`OP_MAP_HAS`).
  - `apps/bxsh/src/lower.blood`: kept main's `spawn_run_supported`, `spawn_expr` and
    `wait_expr` alongside the lane's `run_form_expr`/`run_expr` (codes 1–9), and
    kept the `NK_SPAWN`/`NK_WAIT` dispatch plus `NK_WITH` expression lowering in
    `Lower.expr`.
  - `apps/bxsh/tests/fail_closed_tests.blood`: kept the lane's `atomically` negative
    control and main's spawn-run controls (`spawn run --timeout=5s true` and
    `spawn run.text echo hi`, both `NK_RUN`); dropped the retry control now that
    retry is lowered.
- `apps/bxsh/src/evaluator.blood` auto-merged; verified both the lane's op handlers
  (`OP_IS_FACET`/`OP_MAP_HAS`/`OP_SLEEP`/`OP_NOW_MS`/`OP_WITHIN_*`/`OP_TEMPDIR_OPEN`/
  `OP_PATH_REMOVE_TREE`, `run_inherit_env`, `variant_matches`/`is_facet`) and main's
  spawn-wait handlers (`xa_proc_spawn_value`/`xa_proc_spawn_run_value`/
  `xa_proc_wait_value`, OP_SPAWN/OP_WAIT/OP_SPAWN_RUN in both interpreters) and the
  parser's `--accept` skip + `{ident}` record heuristic are present.
- Duplicate-definition scan across `apps/bxsh/src/*.blood` after resolution: zero
  duplicate `fn`/`struct`/`const` names (including main's `xa_map_put_keep`/
  `xa_str_vec_to_list`); compiler load/check accepted the merged sources.

## Merge of `origin/main` `aaee13ee` (earlier)

- One conflict in `apps/bxsh/src/evaluator.blood` at the top of
  `Machine.call_method_core` (after `let rk0 = m.store.kind(recv)`): kept both the
  lane's `Str.replace` by named/spread `from`/`with` fallback and main's
  `VK_DIGEST` `hex`/`base64` plus `VK_BYTES` `hex`/`base64`/`base32`/digest
  members. All other main additions (unix.*/path.absolute and `call_module_core`/
  `call_module_host` dispatch, `Path.parse_bytes`/`Path.bytes`, hash/user/group/
  applet/bytes members, `VK_DIGEST`, `xa_map_put`/`xa_map_put_keep`,
  `xa_str_list_of`/`xa_str_vec_to_list`, new tests and receipts) auto-merged.
- Duplicate-definition scan across `apps/bxsh/src/*.blood` after resolution:
  zero duplicate `fn`/`struct`/`const` names; compiler load/check accepted the
  merged sources.

## Gates (merged ec0c5d49 tree, final binary)

- Build: `sh bootstrap/buildlib-tasks build.xsh run apps/build` with shared cache ->
  `dev-store HIT 5e9418e7…`, `bxsh.main` and `bxsht.main` both `ok: true`
  (wrapper rc 1 only from the existing `bootstrap-macho` cached-runtime note).
- `stage4 --json check` (fresh DB): `ok: true`, 0 diagnostics.
- `stage4 --json test bxsh` uncached fresh DB: picked 204, executed 204, cached 0,
  passed 204, failed 0, skipped 0, refused 0 (196 main incl. the new unix-path/
  std-module-members/spawn-wait/lint-fmt tests + 8 lane tests).
- S1 oracle (`scripts/oracle.py verify`, `--sanitize-receipts`): `pass: true`,
  problems `[]`, 7/7 `match` (`receipts/frontier-lower-b2/verify-s1.json`).
- x12a parity (`apps/bxsh/parity/x12a-selection.tsv`,
  `receipts/TRF-23/reference-set.json`): `pass: true`, problems `[]`, 2/2 `match`.
- x10cli argv parity (`apps/bxsh/parity/x10cli-argv-selection.tsv`,
  `receipts/TRF-39/argv-reference-set.json`): `pass: true`, problems `[]`, 12/12
  `match`.
- Protected scoped strict-882 sweep (231 baseline files from
  `apps/bxsh/compat/frontier/baseline.json`, jobs 4, timeout 10, memory 512,
  `.work/frontier/lower-b2-protected-e`): `problems: []`, `protected: count
  882, matched 882, regressed []`; scope totals: reference 2561, matched 970
  (969 `passed` + 1 reference-timed-out row matched by candidate timeout under
  shared-host load), refused 0, differ 1591 (several `dev/tests/test-ci-changes`
  rows timed out under load and differ).

### Gates on the earlier merged `aaee13ee` tree

- Build HIT `5e9418e7`, check 0 diagnostics, test 192/192 (184 main + 8 lane),
  S1 7/7, x12a 2/2, argv 12/12; protected 882/882 in
  `.work/frontier/lower-b2-protected-merged` (matched 909, refused 0, differ 1652).

### Pre-merge gates (for the record, original d8b2e8e1 tree)

- Build HIT `5e9418e7`, check 0 diagnostics, test 185/185 (177 main + 8 lane),
  S1 7/7, x12a 2/2, argv 12/12; protected 882/882 in
  `.work/frontier/lower-b2-protected2` (matched 906, refused 0, differ 1655).

## Targeted frontier measurement

Before: main `0d112410` complete strict sweep
(`<MAIN>/.work/frontier/main-0d1-run-b/frontier.tsv`), 69 files whose `first_cause`
is one of the lane's 12 `refused/lower.unsupported` family details: **783 tests,
0 matched, 783 refused**.

After: strict sweep over the same 69 files on the pre-merge candidate
(`.work/frontier/lower-b2-targeted-final`, jobs 4, timeout 10, memory 512); not
rerun on the merged tree (`aaee13ee`) for this merge request:
**783 tests — matched 113 (112 passed + 1 timed_out), refused 303, differ 367.**
(The `--baseline` flag shows out-of-scope protected ids as regressed on this partial
scope and exits 1; the protected gate above is the full 231-file sweep. Four
`par-map-stop` tests hit the shared-host per-invocation timeout and one
`dev/tests/test-pr-batch` reference-timed-out test matched via candidate timeout under
load; the 112 `passed` matches are clean.)

| family | before rows | after match | refused | differ |
|---|---:|---:|---:|---:|
| NK_SPREAD | 133 | 21 | 38 | 74 |
| NK_RUN unknown run form | 123 | 5 | 98 | 20 |
| where stage callable | 120 | 29 | 34 | 57 |
| `is` type test target | 92 | 13 | 4 | 75 |
| `is` binding pattern | 54 | 13 | 8 | 33 |
| NK_PAT patterns | 78 | 15 | 0 | 63 |
| NK_YIELD outside collect | 43 | 0 | 43 | 0 |
| retry form | 41 | 8 | 15 | 18 |
| NK_IDENT unresolved | 37 | 1 | 22 | 14 |
| NK_WITH | 22 | 0 | 20 | 2 |
| errdefer | 21 | 0 | 21 | 0 |
| wait until | 19 | 8 | 0 | 11 |

Remaining first causes in the targeted scope: standard module call not lowered (160),
yield outside collect (43), `test.expect` outcome differs (37), `status is unknown`
(37), errdefer not implemented (26), with/resource scopes not implemented (20),
`??` non-Option/Result (19), checker-unresolved identifier (18), unsupported module
call `fs.open_root` (16), step budget exceeded (14), `mkdir failed` (12), spawn of
`${ctx.xsh_bin}` failed (11), binary operator not lowered (10), and further runtime
capability gaps in other lanes' areas.

## Negative controls / fail-closed

- `fail_closed_lower_rejects_unsupported_constructs`: `_`, multi-hole pipe, errdefer,
  non-tempdir `with`, spawn/wait, and `atomically` scopes still produce
  `lower.unsupported`.
- `frontier_lower_b2_fail_closed_controls`: errdefer, non-tempdir with, and stream
  `yield` outside collect still refuse lowering.
- `fail_closed_is_type_test_controls`: `is Int/Str/Ok/Err` positive and failing
  assertions remain red/green as expected; `is` tests still evaluate honestly.

## Gaps / deferred (fail-closed or documented)

- Stream producers (`yield` outside `collect`, lazy Stream values, early consumer stop
  defers) remain `lower.unsupported`; `run.stream` is eager lines only.
- `errdefer` remains `lower.unsupported`: existing defer handling is function-scope
  lowering-time emission; faithful errdefer needs block-scoped runtime cleanup across
  `?`/return/assert/exit/cancellation and cleanup-failure precedence.
- `with` resource scopes for FsRoot/FsLock/SshSession remain `lower.unsupported`
  (depend on std-module handle lowering owned elsewhere); only `tempdir` scopes are
  lowered. `tempdir` removal failure is ignored rather than returned as the scope's Err.
- User error-family declared facets (`error E = Failed : Timeout`) are not modelled;
  facet matching covers builtin family variants and host/ProcessError kinds.
- Run options (`--accept`, `--timeout`, `--cpumax`, redirections, env overlays, byte
  pipelines, `spawn`/`wait`) are not lowered; plain/value/statement and
  stream text/bytes forms are basic argv + inherited/captured stdio only.
- `within` deadlines are checked at instruction checkpoints; child-process timeout
  signals, cross-process interruption and uncaught-deadline outcome mapping are not
  implemented. `retry.attempt` / trace events are not emitted. `wait until` parser
  diagnostic wording for malformed durations is not implemented.
- Inline stage callbacks support single-item placeholder expressions; two-argument
  fold/reduce inline expressions remain fail-closed.
- `is` non-valid binding patterns are not rejected at check time (checker gap, lower
  lowers them), and run/stream outcomes that depend on other lanes' module/std
  surfaces remain differ/refused in the targeted sweep.

## Standards

`standards select --base d8b2e8e1` selected `error-model`, `executable-contracts`,
`lifecycle-concurrency`, `typed-values`; reviewed against the diff: executable contracts
are the seeded Blood tests plus oracle/frontier gates; typed values/error model are
respected by typed AST/IR and existing `check.*`/`lower.*`/`EVAL_UNSUPPORTED`
diagnostics; lifecycle items come from retry/within/tempdir scope handling and remain
fail-closed where incomplete.
