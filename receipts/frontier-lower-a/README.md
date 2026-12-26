# Frontier lower-a lane — lowering + evaluation for frontier-lower-a families

Ticket: TRF-23-strict frontier lane (frontier-lower-a). Scope: **macOS arm64 only**
(`aarch64-apple-darwin`). Production XSH is unchanged; the only reference binary used is
the pinned native Rust XSH at `<MAIN>/.work/ref/xsh` (and the frozen source tree
`<MAIN>/.work/xsh-ref`). No BPOZ source or harness file was copied.

## Inputs / branch

| Input | Value |
| --- | --- |
| Branch | `lane/frontier-lower-a` from `origin/main` `5d8e47a6` |
| Commits | `0c0c34d7` feat(bxsh): lower frontier-lower-a constructs with reference semantics; `5c539a45` chore(bxsh): merge origin/main into frontier-lower-a (merged `origin/main` `745b22cf`: frontier-lower-b #57, frontier-mismatch #54, repomod-runtime #53, repomod-check-parser #56, D10 receipts #55); `2d4bcdcb` chore(bxsh): merge origin/main `8391ecde` (repomod-check-typing #58, repomod-check-pipeline, frontier-ident); `e6f6b996` chore(bxsh): merge origin/main time-clocks `42213ad9`; receipts commits |
| Candidate `xsh` | 2,144,192 B, SHA-256 `6208499f6706fd8983ea51e0d1e6a87703de0b7063a6f3aec06921737221fcb1` |
| Candidate `xsht` | 2,409,009 B, SHA-256 `7419aae4895df32635d5f1ee305f594b3a6d514a4de09a52242d6bbda568e7f0` |
| Dev-store entry | identity `5e9418e7aad93f581ccfa2e62e9f1ac3c62b936e1dc39af84679fa0d7eeedb1c` (HIT) |
| Host | macOS arm64 (Darwin), dev build |

Commands ran from `<WT>` with the shared offline cache:

```sh
export XDG_CACHE_HOME=<MAIN>/.work/cache
export TRANSFUSION_CACHE=<MAIN>/.work/cache
export HOME="$PWD/.work/home" TMPDIR="$PWD/.work/tmp" BLOOD_COLOR=never
sh bootstrap/buildlib-tasks build.xsh run apps/build
```

## Implementation (owned files)

- `apps/bxsh/src/ir.blood`: new opcodes for float literal, indexed read/write, compound
  assignment, env overlay scopes, list stages and stage keys, map bump/reduce, try
  push/pop/result and `run` try, with verifier entries.
- `apps/bxsh/src/lower.blood`: `??` lowering for Option/Result; float literal and float
  pattern lowering; `env`/`cd` scopes (push/body/catch Result wrapper/restore); full stream
  pipeline lowering (map/where/each/collect/sort/sort-by/unique-by/group-by/fold/reduce/
  reduce-by/flat-map/any/all/count/take/drop/first/last/min/max/sum/zip/range/repeat/
  shuffle/batch/tee/table.print/text.lines/json.lines/bytes.chunks); stage calls, stage
  chains, placeholder `.field` and inline callback blocks, pipeline holes (`_`, named
  holes) with input evaluation order; indexed/dot assignment targets with value/root
  snapshot semantics; compound assignment including Any-typed operands; try blocks and
  `try run.*` forms; record comprehension variable keys and record constructor defaults;
  `spawn`/`wait` and retry forms remain fail-closed (`lower.unsupported`).
- `apps/bxsh/src/checker.blood`: Result-returning `Path.exists/executable/is_dir/is_file/
  is_symlink` and Path write; `Map`/record `get` Result typing; `Error`/nominal error family
  `errno: Option[Int]`; `Path` literal comparison with `Str`; record comprehension map key/
  value inference and record defaults; `try` expected-type propagation and
  `Result[..., ProcessError]` for `try run.*`; Result method forwarding; condition
  handling (origin/main `condition` helper with facts, plus Result[Bool, Error] allowed in
  if/while/guard/when conditions); if-let/guard-let facet patterns receive the full
  scrutinee type; dot fact narrowing restricted to records; float pattern classification
  via span first byte.
- `apps/bxsh/src/evaluator.blood`: `VK_FLOAT` store/display/arithmetic/comparison/negation
  and float patterns; errno-bearing host errors (`host_result_err`) and field access
  (`message`/`kind`/`errno`); Result `Map`/record `get`; Result method delegation;
  indexed/dot read and immutable update; compound operations; env overlay stack and
  scalar conversion merged with origin test-env overlay and host env lookup; stream stage
  runtime; cross-frame try/raise handling (`try_depths`, `raising`, `propagate_raise`,
  `finish_raise`) for `try` blocks and `try run.*`; origin/main display_value/host module
  implementations preserved.
- `apps/bxsh/src/value.blood`: `VK_FLOAT` kind, parallel `floats: Vec<f64>` store slots,
  `new_float`/`float` accessors.
- `apps/bxsh/tests/frontier_lower_a_tests.blood`: 9 seeded tests (QQ Option/Result/error
  errno, Path predicates/Result writes, fail-closed non-optional `??`, float arithmetic/
  display/patterns, index/dot assignment + compound Any, env scope overlay, pipeline
  stages + holes, try block cross-frame catch, compound Any local).
- `apps/bxsh/tests/fail_closed_tests.blood` and `frontier_methods_tests.blood`: updated
  expectations because float/pipe/try are now lowered and Path predicates now return
  Result (retained fail-closed controls for multi-hole pipes, retry, spawn, wait,
  placeholder/`errdefer`/`with`).

## Gates (merged tree)

- Build: `sh bootstrap/buildlib-tasks build.xsh run apps/build` with the shared cache ->
  `dev-store HIT 5e9418e7…`, wrapper rc 0; both `bxsh.main` and `bxsht.main` built.
- `stage4 --json check` (fresh DB `db-lower-a-check`, `BLOOD_NO_VERDICT_CACHE=1
  BLOOD_OBJ_CACHE=0`): `ok: true`, 0 diagnostics (`check.log`).
- `stage4 --json test bxsh` uncached (fresh DB `db-lower-a-test`,
  `BLOOD_NO_VERDICT_CACHE=1 BLOOD_OBJ_CACHE=0`): picked 162, executed 162, cached 0,
  passed 162, failed 0, skipped 0, refused 0 (153 main tests including time_clocks +
  9 frontier_lower_a tests).
- S1 oracle (`scripts/oracle.py verify`, `--sanitize-receipts`): `pass: true`,
  problems `[]`, warnings `[]`, 7/7 verdicts `match`.
- x12a parity (`apps/bxsh/parity/x12a-selection.tsv`, `receipts/TRF-23/reference-set.json`):
  `pass: true`, problems `[]`, 2/2 `match`.
- x10cli argv parity (`apps/bxsh/parity/x10cli-argv-selection.tsv`,
  `receipts/TRF-39/argv-reference-set.json`): `pass: true`, problems `[]`, 12/12 `match`.
- Protected scoped sweep on the final merged tree (`--baseline
  apps/bxsh/compat/frontier/baseline.json`, 100 protected-baseline files, 1,024 tests,
  jobs 8, `.work/frontier/lower-a-protected-final3`): `problems: []`, matched 409 (all
  passed), refused 0, differ 615; **protected 340/340 matched, `regressed: []`**. No
  boot-clock flake appeared on this tree (time-clocks 9f290bbf replaced the temp-probe
  clock and removed the `boot.ns > stamp.ns` race). Prior merged-tree sweep
  `lower-a-protected-final2` on `08790005` also recorded 340/340 after one run hit the
  then-present boot-clock flake.
- Full strict sweep without `--baseline` recorded on the previous merged tree
  `08790005` before the time-clocks merge (`.work/frontier/lower-a-full`, 1,235 files /
  17,829 tests, jobs 8, timeout 10 s, memory-mb 512): complete, `problems: []`;
  **matched 880** (all 880 `passed`), refused 13,278, differ 3,671. All 340 baseline
  protected ids were present; 339/340 matched, the single non-match being the then-known
  live-clock timing flake
  `core/tests/test-boot-clock.xsh::test_the_live_boot_clock_is_ahead_of_the_process_monotonic_origin`
  (`boot.ns > stamp.ns`). The full sweep was not rerun after merging time-clocks
  `42213ad9`; the scoped strict-340 protected sweep on the final tree is 340/340 with no
  flake. `frontier.py verify` against the committed baseline was not run because this
  lane does not ratchet the baseline.

### Time-clocks merge (`origin/main` `42213ad9` -> `e6f6b996`)

Only `apps/bxsh/src/evaluator.blood` conflicted (two hunks), resolved keeping both sides:

- clock helpers: removed the lane-side temp-file `xa_wall_ms` probe and kept
  time-clocks' `XaClockRead`, `xa_timespec_ns`, `xa_monotonic_ns_from`,
  `xa_wall_ns_to_ms`, `xa_clock_ns_from_u64`, `xa_wall_offset_ns`, `xa_boottime_ns`,
  `xa_monotonic_ns` (process-origin from `std.perf.now_ns`) and `xa_now_ms`
  (`wall_offset_ns + perf delta`), plus `Machine.mono_origin_ns/mono_origin_set/
  wall_offset_ns/wall_set` and the `eval_program_args_clock`/`eval_fn_entry_clock`/
  `x12a_run_nested*` wall-offset plumbing (already auto-merged).
- module dispatch: dropped the lane-side `.xsh-clock-probe-host` temp-file `time.now`/
  `monotonic`/`boottime` fallback from `call_module_host`; `call_module_core`'s
  time-clocks dispatch (`xa_now_ms`, `xa_monotonic_ns`, `xa_boottime_ns`) handles them.
- all lane lowering/evaluation (`??`, pipeline stages/holes, env/cd, float, try/raise,
  index/dot assignment, compound) kept intact; `time.sleep` retained in
  `call_module_host`; clock capability wiring in `main.blood`, `bxsht_runner.blood`,
  `apps/bxsht/src/main.blood`, package files and `time_clocks_tests.blood` auto-merged.

## Per-family outcome of the baseline `refused/lower.unsupported` rows

Rows identified by the committed strict baseline detail for each family; `after` is the
outcome of the same test id in the merged full sweep (`match` / `refused` / `differ`):

| family | before | match | refused | differ | notes |
|---|---:|---:|---:|---:|---|
| `??` (Option/Result) | 333 | 0 | 186 | 147 | remaining refusals are other constructs (standard module calls, test helpers, spawn/ident) in the same files; differing rows hit unimplemented runtime methods or upstream file blockers |
| pipe stages | 301 | 68 | 89 | 144 | e.g. parser-forms 30 match / 5 differ; collections/stage-engine blocked by `e"..."`/yield/module calls; value-pipeline-holes blocked by spread args |
| try/spawn/wait | 177 | 4 | 128 | 45 | try blocks/`try run.*` implemented (try-run 2 match / 4 differ, try-capture 3 match / 19 differ); spawn/wait and retry stay fail-closed (see gaps) |
| env/cd/atomically/ctx scopes | 81 | 1 | 8 | 72 | env scope Result semantics implemented; many files remain blocked by standard module calls (`system.uname`, etc.) or test helper options |
| float | 63 | 1 | 55 | 7 | float literals/ops/display/patterns implemented; remaining rows in pattern-tests/basic/template blocked by other constructs (`is` type tests, standard module calls) |
| index/dot assignment targets | 110 | 32 | 0 | 78 | list/record/index assignments work; remaining failing rows are runtime test blockers (e.g. `push` method, unsupported module calls) |
| compound assignment | 37 | 0 | 37 | 0 | core/tests/test-uu-du-2.xsh still refuses earlier on `spawn`; compound semantics covered by seeded tests |

Merged-tree total matches rose 340 → 880; this includes gains from the merged
frontier-lower-b, frontier-mismatch, repomod-runtime and repomod-check-parser lanes as
well as this lane's lowering (for example parser-forms, try-capture, type/condition
propagation and assignment/compound seeded tests).

## Gaps / fail-closed forms

- `spawn`/`wait` remain explicitly `lower.unsupported`; they need host process-handle
  storage, `process.wait_any`/`process.kill`, and Status usage plumbing outside this lane's
  owned files. The `fail_closed_lower_rejects` test retains spawn/wait negative controls.
- `retry` forms remain explicitly `lower.unsupported` (`retry form is not lowered`):
  parser.blood discards retry options/backoff/within/on clauses, so faithful lowering
  cannot recover them without parser changes (out of ownership); the negative control
  remains.
- `atomically` and `ctx` scopes remain explicitly `lower.unsupported`.
- Origin/main added `Path`/`Result[Bool]` condition facts, which initially over-narrowed
  error field access (`failure.errno`); the merge restricts dot fact narrowing to records
  and routes condition typing through origin's `condition` helper so reference
  `condition-propagation` semantics match.
- `frontier.py verify` was not run (baseline not ratcheted by lane); the protected scoped
  sweep is recorded above.

## Standards

`standards select --base 5d8e47a6` selected (diff includes merged origin/main files):
`cli-interrupt`, `design-cli`, `error-model`, `executable-contracts`,
`lifecycle-concurrency`, `os-boundaries`, `platform`, `portability`, `python`,
`typed-values`. Reviewed the diff directly (delegated worker path per
coding-standards.md): executable-contracts is met by the seeded Blood tests plus oracle/
frontier gates; typed-values and error-model are respected by the typed AST/IR/lowering
and existing check.*/lower.* diagnostic codes; the remaining triggers come from origin
lane files or repository infrastructure outside this lane's edits and were not widened.
