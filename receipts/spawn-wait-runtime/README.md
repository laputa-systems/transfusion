# Frontier spawn/wait process-handle runtime lane

Scope: macOS arm64 (`aarch64-apple-darwin`, macOS 27.3 build 26C62) only.
This receipt records the `spawn`/`wait`/`cancel` process-handle lowering and
evaluation lane. It is a compatibility-frontier measurement, not platform
qualification; Linux, musl and ELF are deferred and unrun. Production XSH,
pins, locks, provenance, upstream snapshots, scripts, compatibility reference
trees and the ratchet baseline were not modified.

`<WT>` is the lane worktree, `<MAIN>` the main checkout and `<CACHE>` the
shared offline cache.

## Inputs

| Input | Value |
| --- | --- |
| Base main | `ee4b1446` (`ee4b14461f4180fc42ebc7f610d5439fb44727a0`) |
| Lane branch | `lane/spawn-wait-runtime` |
| Compiler identity | `5e9418e7aad93f581ccfa2e62e9f1ac3c62b936e1dc39af84679fa0d7eeedb1c` (`dev-store HIT`) |
| Shared dev store entry | `<CACHE>/devbuild/entries/5e9418e7aad93f581ccfa2e62e9f1ac3c62b936e1dc39af84679fa0d7eeedb1c` |
| `stage4` SHA-256 | `c3ee21e946aedfb12469d5bb210bc942593ff98e915c6a04df65faba6e66e348` (45,679,059 B) |
| Staged std-store `sysroot.k2` SHA-256 | `76653b87d6afc0ea716b385377d17257d6b012ccf1c10673d25b5f5ae229786a` |
| Built `xsh` | 2,193,920 B, SHA-256 `6eb297884aee909fb810f462f3c6291d309710f6902786dc63c6a0c515bf04cf` (normalized `1a519fcf2fd81764420cd18106bea5aee16281bf5d3a85fe7a645d911013be0f`, content `00adbdbb38f83e1949f19efcdb304e7c10f2842c853e8f55add123f305001586`) |
| Built `xsht` | 2,442,145 B, SHA-256 `7d74749f2122a273141a0365f3f04fcf525a96f89ebd35c8513106358aa39e0b` (normalized `a32902bb8067b37c6594b1464fe19779c7c2bfc81b100768c8469aca448e0e35`, content `ce68914f63d06d996cc2146f780e9abf5f5379ff88711df2164493d73a4e4cca`) |
| Frontier baseline | `apps/bxsh/compat/frontier/baseline.json` (strict-v1, protected 882 over 231 files) |

Commands ran from `<WT>` with the shared offline cache:

```sh
export XDG_CACHE_HOME=<CACHE>
export TRANSFUSION_CACHE=<CACHE>
export HOME="$PWD/.work/home" TMPDIR="$PWD/.work/tmp" BLOOD_COLOR=never
sh bootstrap/buildlib-tasks build.xsh run apps/build
```

## Implementation

- `apps/bxsh/src/ir.blood`: `OP_SPAWN`, `OP_WAIT` and `OP_SPAWN_RUN`
  opcodes with single-register verification and `op_name` entries.
- `apps/bxsh/src/lower.blood`: `NK_SPAWN` lowers a Command expression to
  `OP_SPAWN` and `spawn run` (plain/status single segment) to `OP_SPAWN_RUN`;
  `NK_WAIT` lowers to `OP_WAIT`. `spawn run` arguments that start with `-`
  (option forms) or contain `<`/`>` redirection words, and non-plain/status
  `spawn run.*` forms, fail closed with `lower.unsupported` (`NK_RUN`).
- `apps/bxsh/src/checker.blood` (shared-table edit, surgical): error families
  expose `.kind: Str` (matching reference `ProcessError.kind` and other
  families); generic `Error.kind` remains rejected as in the reference.
- `apps/bxsh/src/x12a_std.blood`: status map now carries reference fields
  `ok`, `success`, `kind` (`exit`/`signal`) and a one-element `segments` list
  (`code`, `ok`); new `x12a_process_handle_map` (`__ph`, `pid`, `command`,
  `argv`, `detached`); Darwin signal-name resolver and messages matching
  reference `signal_info` (`EXIT`=0, case-insensitive, optional `SIG` prefix,
  numeric `0..=128`, aliases, and range/empty/unknown errors).
- `apps/bxsh/src/evaluator.blood`:
  - `process.command_argv` now parses the reference positional/named plan:
    target, argv, cwd, env overlay, stdin (bytes vs path vs inherit), stdout,
    stderr, stdout/stderr append, timeout, detach, new_session, ignore_hup,
    cpu_max, same_group, env_clear. Command plans are maps consumed by both
    spawn and run.
  - Host-loop `OP_SPAWN`/`OP_SPAWN_RUN` start the child with `spawn_io`
    (cwd, env merge/clear, stdio file/append/inherit, stdin bytes piped and
    closed, own process group unless `same_group`, setsid for
    detach/new_session), write small stdin payloads, close stdin, detach and
    record the live pid in a machine-owned table (monotonic handle id, group
    flag, timeout deadline). Pure-loop ops fail closed with `EVAL_UNSUPPORTED`.
  - `OP_WAIT` handles one `ProcessHandle` (`Result[Status, ProcessError]`) or
    a list (order-preserving `List[Status]`, duplicate/invalid/liveness/error
    handling); wait uses `waitpid` and on timeout kills the child group,
    reaps it and returns `ProcessError` kind `timeout` (`process timed out`).
  - `ProcessHandle.cancel(signal: Str = "TERM", kill_after: Duration = 2s)`
    is dispatched on handle maps; cancelling is idempotent for dead handles,
    signals the group (or pid for `same_group`), escalates to `SIGKILL` after
    `kill_after`, and reaps the child before returning `Ok(Unit)`; invalid
    signal names fail closed with kind `invalid-signal`.
  - `process.run` uses the same Command plan and spawn/wait path (env, cwd,
    append, stdin bytes/path, timeout, group kill, reference raw error kinds).
  - Added `process.kill` (pid-range / invalid-signal / process-missing /
    permission-denied mapping) and `process.which` (PATH/direct executable
    search, `not-found`), and switched `process.signal` to the Darwin signal
    resolver.
  - `Machine` owns non-linear proc tables so the evaluator stays affine;
    `outcome_from` cleans up any still-live children (group SIGKILL + reap).
- `apps/bxsh/tests/frontier_spawn_wait_tests.blood` (new, 4 tests):
  positive lowering, fail-closed lowering controls (spawn run options,
  redirects, non-plain kinds), live runtime semantics (fields, single/list
  wait, redirection and append, stdin bytes and regular-file path, kill,
  cancel idempotence, timeout, missing spawn, ignore_hup fail-closed, which),
  and handle liveness/error-kind controls.
- `apps/bxsh/tests/frontier_spawn_postfix_tests.blood`: the postfix lowering
  control now asserts spawn/wait lower and verify instead of expecting
  `lower.unsupported`.
- `apps/bxsh/tests/fail_closed_tests.blood`: the former NK_SPAWN/NK_WAIT
  lowering rejections now use fail-closed `spawn run` option/text forms
  (`NK_RUN`) so the test retains real unsupported controls.

## Reference-semantics probes

Probe scripts ran against `<MAIN>/.work/ref/xsh` and
`<WT>/.work/chain/out/xsh` in `<WT>/.work/tmp/probes/`:

| Probe | Reference | Candidate |
| --- | --- | --- |
| command spawn + handle fields (`pid`/`command`/`argv`/`detached`) + `wait h?` status fields/methods | ok | ok |
| list wait `wait [a, b, c]?` with exit 0/3/1 | ok | ok |
| `process.kill(h.pid, signal: "KILL")` then wait signaled 9, shell code 137, `exit_code()` Err | ok | ok |
| timeout 100ms on `sleep 30` wait -> Err kind `timeout` | ok | ok |
| missing spawn target -> Err kind `not-found` | ok | ok |
| `process.which("/bin/sh")?` path exists; missing name Err `not-found` | ok | ok |
| cancel `kill_after` + second idempotent cancel + wait after cancel Err | candidate test/checker allows same-scope reuse; reference check rejects use-after-release (gap below) | ok |

Candidate error `.kind` strings were aligned to reference raw kinds
(`timeout`, `not-found`, `unknown`, `invalid-signal`, `process-missing`,
`redirection`, `pid-range`, `permission-denied`, `process-kill`), and
`ProcessError.kind` typing was added to the shared family field table.

## Gates

| Gate | Command | Result |
| --- | --- | --- |
| Build | `sh bootstrap/buildlib-tasks build.xsh run apps/build` | `dev-store HIT 5e9418e7...`, `bxsh.main`/`bxsht.main` `ok:true`, macho content + bootstrap-macho ok, 91 s total |
| Workspace check | `stage4 --json check` in `.work/chain/apps-ws` with fresh `db-check-final` | `ok: true`, diagnostics 0, rc 0 |
| bxsh tests | `stage4 --json test bxsh` with fresh `db-test-final`, `BLOOD_NO_VERDICT_CACHE=1` | picked 171, executed 171, cached 0, passed 171, failed 0, skipped 0, refused 0, exit 0 (167 base + 4 new) |
| S1 oracle | `scripts/oracle.py verify --reference-dir <MAIN>/.work/ref --candidate-dir .work/chain/out --reference-record apps/bxsh/compat/reference/reference-set.json --build-record receipts/oracle/build/reference-build.json ...` | `pass: true`, problems `[]`, verdicts `{"match": 7}`, warnings `[]` (first attempt hit transient candidate setup race/ref drift; retry passed 7/7) |
| x12a oracle | same with `--selection apps/bxsh/parity/x12a-selection.tsv --reference-record receipts/TRF-23/reference-set.json` | `pass: true`, problems `[]`, verdicts `{"match": 2}`, warnings `[]` |
| x10cli argv oracle | same with `--selection apps/bxsh/parity/x10cli-argv-selection.tsv --reference-record receipts/TRF-39/argv-reference-set.json` | `pass: true`, problems `[]`, verdicts `{"match": 12}`, warnings `[]` |
| Protected strict-882 sweep | `scripts/frontier.py run --candidate .work/chain/out/xsht --candidate-xsh .work/chain/out/xsh --source <MAIN>/.work/xsh-ref --file <231 protected files> --baseline apps/bxsh/compat/frontier/baseline.json --jobs 8 --timeout 10 --memory-mb 512 --out-dir .work/frontier/spawn-wait-protected` | 231 files / 2,561 tests, elapsed 460.5 s; matched 888, refused 0, differ 1,673; protected count 882, matched **882**, regressed `[]`, problems `[]`; first-cause `match` 888, `outcome/passed-to-failed` 1,641, `outcome/skipped-to-failed` 20, `error/trap-*`/`timeout`/`signal-11` remainder. Six non-protected rows newly match: `tests/xsh/expression-route-oracles.xsh::{test_expr_spawn_command, test_expr_spawn_run, test_expr_wait}` plus three unrelated non-protected rows; baseline untouched (no ratchet). |

## Frontier measurement

Targeted affected-file set (six files whose main/ee4b first cause was
`lower.unsupported` NK_SPAWN): `core/tests/test-uu-ls-1.xsh`,
`core/tests/test-uu-cp-1.xsh`, `core/tests/test-uu-kill.xsh`,
`core/tests/test-uu-dir.xsh`, `core/tests/test-uu-split-2.xsh`,
`core/tests/test-gnu-cp.xsh` (331 reference tests).

Before snapshot binaries came from the main checkout at `86447160` (base
`ee4b1446` plus the concurrently merged `repomod-check-display` lane;
`xsh` `1045516f...`, `xsht` `0d46b933...`) because main had advanced while the
lane ran; the before sweep records the same six files and reference tree.

| Sweep | Candidate | Tests | Matched | Refused | Differ | First cause |
| --- | --- | --- | --- | --- | --- | --- |
| Before | `1045516f...` / `0d46b933...` | 331 | 0 | 331 | 0 | `refused/lower.unsupported` 331, detail `NK_SPAWN: spawn/wait forms are not lowered` |
| After | `6eb29788...` / `7d74749f...` | 331 | 0 | 331 | 0 | `refused/lower.unsupported` 331, detail `NK_CALL: standard module call is not lowered` |

All 331 rows advanced from the spawn lowering refusal to the next independent
lowering gap (`test.temp_dir(ctx, name:)` in `core/tests/test-uu-ls-1.xsh:24`
via the support module), so no new matches are claimed on this six-file slice;
the first-cause shift is the measured effect here.

Additional affected-file census from the main `0d112410` sweep
(`.work/frontier/main-0d1-run-b/frontier.tsv`): 32 files / 1,236 rows had
first-cause detail containing `NK_SPAWN`/`NK_WAIT`; the six-file slice above
covers 331 of them across uu/gnu applet tests.

## Gaps / fail-closed dispositions

- `spawn run` options (`--accept=`, `--timeout=`, `--cpumax=`, etc.) and
  `spawn run` redirections (`<`, `>`, `>>`) remain fail-closed
  `lower.unsupported` with detail `spawn run options and redirections are not
  lowered`; `spawn run.text`/`run.bytes`/`run.capture`/`run.stream` remain
  fail-closed `spawn run form is not lowered`.
- `ignore_hup: true` on a Command fails closed at runtime with `ProcessError`
  kind `spawn`, message `ignore_hup is not lowered`.
- `command_argv` `accept` exit-code policy and `cpu_max` are not enforced
  (parsed/stored only or ignored); `process.spawn` module function and
  `process.argv_words` remain unimplemented.
- Command stdin `Path` is supported only for regular files (read in parent and
  fed through the stdin pipe); FIFO/PTY/device/directory stdin paths fail
  closed `redirection` (`stdin path is not a regular file`), which differs
  from reference parent-opened child redirections.
- Spawned stdout/stderr `Stream.File` redirections are opened by
  posix_spawn child actions rather than parent-side before spawn; open-error
  attribution can differ from reference `redirection` errors.
- Spawn uses the target as child argv[0]; the reference can pass a distinct
  argv[0] from the argv list (e.g. `process.command_argv("/bin/sh", ["sh"...])`).
- Stdin bytes are written synchronously before detach; payloads larger than
  the pipe buffer can block at spawn (small test payloads only; no async
  input pump).
- `Status.usage()` is not typed/implemented; status `segments` carries only
  `code`/`ok` fields (checker `StatusSegment` record); reference segment
  details beyond that are not represented.
- Host-error matching by `ProcessError` variant still uses the existing
  host-error convention (variant 0 + `kind` string) rather than allocating
  per-family variant ids; `is ProcessError.X` variant matching remains
  approximate.
- Candidate checker does not implement reference use-after-release analysis
  for handles; runtime liveness checks return the reference message
  `process handle <id> is no longer live` with kind `unknown`.
- `process.which` ignores optional mode arguments and searches the evaluator
  `PATH` plus direct executable paths.
- Linux/musl/ELF behavior, cgroups/cpu_max, namespaces, PTY/tty stdin and
  `spawn run` pipelines are deferred/unqualified in this macOS-arm64 pass.
