# TRF-12 — Transfusion-owned process execution contracts (`libs/proc`)

Scope: **macOS arm64 only** (`aarch64-apple-darwin`, Darwin 27.3.0, macOS 27.3
build 26C62, Apple M5 Max). One new Blood library package under `libs/proc`:
typed command construction and validation, exit/signal status, captured and
raw-byte output, full-duplex stdin/stdout/stderr pipes, bounded supervision
(SIGTERM then SIGKILL escalate, always reaped), command-budget timeouts and
cooperative cancellation, with typed error roots. Production XSH
(`apps/bxsh`, `apps/bxsht`, `apps/bxsh/compat`) is unchanged; no BPOZ source
was copied; no lock, pin, provenance, upstream, bootstrap, script, `build.xsh`,
`TODO.md` or `docs/roadmap.md` file was edited. Donors under
`upstream/blood/std/` were read only.

`<WT>` denotes the lane worktree directory and `<CACHE>` the shared repo-level
`.work/cache` holding the verified devbuild store; both are outside the
committed tree. All receipts under `receipts/TRF-12/` are sanitized.

## Inputs and pins

| Input | Value |
| --- | --- |
| Branch / base | `lane/l12` from `main` at `349420c2f9d8b316fbf1fa1d72f1c4215cd472ab` (PR #20) |
| Prior checkpoint | `193b3aaf6ef6d74ab9743da55a835e05b6cff523` (unfinished `libs/proc` draft) |
| Base merge | `d76af6a058784755e8b519359713d2d0a42e0203` (`origin/main` into `lane/l12`) |
| Buildlib launcher | `bootstrap/buildlib-tasks`, SHA-256 `414f5b44ba6c546fa7b5490f00bda1b2198b6ea308f6e2005bf01531ba4fd3ad` |
| Buildlib lock | `bootstrap/buildlib-tasks.lock`, SHA-256 `8ac4c5801165e46c56bce9bf444c9766c7e57cafd14c6550edfbcd1b5cc0d345` |
| Donor Blood source | `upstream/blood` pinned by `locks/blood.json` at commit `06a10fe07f89afd88bc2e7619cfab16b74f80ce7`, tree `daf01859ab6254bdf7c78f3d1af015a462da1a2e` (`v0.0.19`) |
| Dev-store entry | identity `c580e06dc39b6550c04071477f3f0db493c24fd50b55a7bf7194e15fa868c770` (verified HIT) |
| `stage4` compiler | 41742035 bytes, SHA-256 `fc7812caebd233a66e066c2f31e897b6e431e97f6e432f02fb8704d0f7a75435` |
| Staged std store | `<WT>/.work/chain/dev-std-store` copy staged by `apps/build`; manifest SHA-256 `f644ab0b46cd11626f363c01de581f6512504cd9b3078c02d183e18acd6c28bb`, `sysroot.k2` SHA-256 `406c1d601230325576353580fb6dfc27002513f1512ac60c38565b01275b1d2a` |
| Compiler hash (receipts) | `e79b4cc9469bb062605ee22cbce55df405d7e09394634c02497a9562cbbcac73` |
| `out/xsh` | 516832 bytes, SHA-256 `7e45f1c27772dec258d0f3f199bf41c62ddfa1416b4d9b6a0e13d0f5a8274cca` |
| `out/xsht` | 831201 bytes, SHA-256 `73868373c7041af1dfa671712b82c8c469804e823347432c11b2b97432263044` |

`out/xsh` and `out/xsht` are byte-identical to the base `349420c` outputs: adding
`libs/proc` did not change the built app binaries. The unmodified
`scripts/bootstrap-chain.sh` stages every `libs/*` directory with a regular
`package.blood` into `.work/chain/apps-ws` and writes workspace members
`["libs/*", "bxsh", "bxsht"]`; no script or workspace edit was needed.

## Package delivered

| File | SHA-256 | Lines |
| --- | --- | ---: |
| `libs/proc/package.blood` | `b7e5633cb500b75d7a46807a5a54c1cb44c0c3f13ea0b28df8b36bfe03683469` | 7 |
| `libs/proc/proc.blood` | `eaff050e831823c5371523a21217bcd771895a58001ecb01f29d21303fb6f03e` | 911 |

Manifest: `Package { name: "proc", src: ".", caps: [.Process, .Clock, .Scheduler] }`.
`.Process` covers native spawn/wait/kill/reap; `.Clock` and `.Scheduler` are used
only by the tests' elapsed-time bounds and cancellation-interrupt task
(`std.tasks.PoolTasks`); `std.tasks.CancelSource` itself is read without a
scheduler capability. No `.Fs`, `.Env` or `.Stdio` capability is needed: the
environment override is part of `std.sys.Command`, and tests avoid file
fixtures.

Public surface:

- `Command` (`new`, `arg`, `in_dir`, `with_env`, `timeout_ns`): program plus
  argv vector, cwd, explicit `KEY=VALUE` environment replacement and optional
  nanosecond budget (`0` = none). Validation refuses an empty program, embedded
  NUL bytes in program/args/cwd/env and malformed env entries with
  `ErrorKind.Invalid` before any spawn.
- `Status` (`Code`, `Signal`, `Unknown`), `Output` (`ok`, `failure`, `code`,
  `signal`), `BytesOutput` (`status`, `stdout: Vec<u8>`, `stderr: Vec<u8>`,
  `truncated`, `elapsed_ms`).
- `run(Command)` and `run_bytes(Command, limit)`: capture stdout/stderr and
  return exit/signal as `Ok` with a typed `Status`; spawn/wait/timeout failures
  are typed `Err`. `run_bytes` captures raw bytes, bounds each stream at
  `limit`, and reports `truncated = true` after killing the child.
- `run_with_input(Command, input: [u8])`: pipes stdin, closes it, drains both
  streams to EOF and reaps; donor `write_all` interleaves pipe drains with
  writes so large bidirectional payloads cannot deadlock. A broken stdin write
  aborts the child and returns `ErrorKind.Closed`.
- `spawn(Command)` → `Spawned`: live child with piped stdin/stdout/stderr in its
  own process group. `Spawned.pid`, `write_stdin`, `close_stdin`, `read_stdout`
  (one read with `ErrorKind.Timeout` on wait expiry), `close` (closes stdin,
  drains, reaps; an expired command budget kills the group, reaps and returns
  `ErrorKind.Timeout`), `abort` (kill group + reap), `terminate(grace_ns)` →
  `Terminated { output, escalated }` (SIGTERM, grace wait, SIGKILL escalation
  only when the child outlives the grace window, always reaped).
- `run_cancellable(Command, CancelSource)`: an already-cancelled source returns
  `ErrorKind.Cancelled` before validation or spawn; while waiting, cancellation
  is polled at least every 10 ms, the child group is aborted and reaped, and
  `ErrorKind.Cancelled` is returned.
- `ErrorKind`: `Invalid`, `NotFound`, `Denied`, `Timeout`, `Cancelled`, `Wait`,
  `Io`, `Closed`, `Internal` (test sentinel only); `Error { kind, message, path }`.
  Donor `IoKind.NotFound` → `NotFound`, `Denied` → `Denied`, `Invalid` →
  `Invalid`, `TimedOut` → `Timeout`, `BrokenPipe` → `Closed`, other → `Io`;
  supervision kill bookkeeping failures (non-`ESRCH`) → `Wait`.

## Contracts and test evidence

1. **Process argv/status** — `run`, `run_with_input`, `Command`, `Status`,
   `Output`. Evidence: `proc round trips wide argv and separates stdout stderr
   and exit code` (UTF-8 argv through `/bin/sh -c`, status `Code { 7 }`,
   `Output.code == Some(7)`, `Output.signal == None`), `proc applies cwd and
   explicit environment overrides` (`/bin/pwd` in `/`, `/usr/bin/env` sees only
   the explicit entries), `proc distinguishes signal exit from nonzero code`
   (`Status.Signal { 15 }` vs `Status.Code { 15 }`), `proc validates malformed
   inputs before any spawn` (`Invalid`), `proc reports missing program and bad
   cwd as spawn errors` (`NotFound` for missing program, `run_bytes`, nonexistent
   cwd; `Denied` for non-executable `/etc/hosts` with no zombie leak).
2. **Pipes and streaming** — `run_with_input`, `run_bytes`, `spawn`. Evidence:
   `proc raw-byte capture drains large output without deadlock or truncation`
   (200,000 bytes > 128 KiB exact length and first/last byte checks; 1024-byte
   cap reports `truncated` and bounded length), `proc pipes stdin and echoes
   large bidirectional payload without deadlock` (small and 200,000-byte
   `/bin/cat` echo with exact length and empty stderr), `proc reports a closed
   stdin pipe as a typed Closed error` (300,000-byte write into an exited
   `/usr/bin/true` stdin pipe returns `Closed`, child aborted).
3. **Supervision** — `spawn`, `Spawned.terminate`, `Spawned.abort`. Evidence:
   `proc supervision sends SIGTERM and escalates to SIGKILL leaving no zombie`
   (cooperative `/bin/sleep 5` terminated with `escalated == false` and status
   `Signal { 15 }`; `trap '' TERM` child escalates to `escalated == true` and
   status `Signal { 9 }`; `process_gone(pid)` probes `kill(pid, 0)` → `ESRCH`
   for both), `proc abort kills a TERM-ignoring child and reaps it` (abort
   leaves `process_gone(pid)` true).
4. **Timeouts and cancellation** — `Command.timeout_ns`, `run_cancellable`,
   `Spawned.close`, `Spawned.read_stdout`. Evidence: `proc timeout is a distinct
   typed outcome and kills the child` (`/bin/sleep 5` under a 150 ms budget
   returns `ErrorKind.Timeout` from `run` and `run_bytes` in < 3 s; a spawned
   child with the same budget returns `ErrorKind.Timeout` from `Spawned.close`
   and is reaped, `process_gone(pid)` true; a normal short run still returns
   `Ok` with stdout `done`), `proc cancellation prevents spawn` (cancelled
   source returns `Cancelled` before validation and spawn, even for empty or
   missing programs), `proc cancellation interrupts a waiting child promptly`
   (`CancelSource` cancelled from a `PoolTasks` fork after 80 ms; `/bin/sleep 5`
   returns `Cancelled` in < 3 s).
5. **Typed errors** — `ErrorKind`/`Error` and `map_io`/`map_status`. Every test
   above asserts the exact `ErrorKind`; see the mutation controls for each
   mapping's sensitivity.

## Tests (13 inline, 13 passed, 0 failed, 0 refused, 0 skipped, 0 omitted)

Executed with the verified `stage4` and staged std store; `exit_code: 0`,
`compiler_hash: e79b4cc9469bb062605ee22cbce55df405d7e09394634c02497a9562cbbcac73`,
`target: aarch64-apple-darwin`, raw receipt in
[`test-proc.json`](test-proc.json):

1. `proc.proc abort kills a TERM-ignoring child and reaps it`
2. `proc.proc applies cwd and explicit environment overrides`
3. `proc.proc cancellation interrupts a waiting child promptly`
4. `proc.proc cancellation prevents spawn`
5. `proc.proc distinguishes signal exit from nonzero code`
6. `proc.proc pipes stdin and echoes large bidirectional payload without deadlock`
7. `proc.proc raw-byte capture drains large output without deadlock or truncation`
8. `proc.proc reports a closed stdin pipe as a typed Closed error`
9. `proc.proc reports missing program and bad cwd as spawn errors`
10. `proc.proc round trips wide argv and separates stdout stderr and exit code`
11. `proc.proc supervision sends SIGTERM and escalates to SIGKILL leaving no zombie`
12. `proc.proc timeout is a distinct typed outcome and kills the child`
13. `proc.proc validates malformed inputs before any spawn`

Fixtures use only deterministic native binaries (`/bin/sh`, `/bin/cat`,
`/bin/pwd`, `/bin/sleep`, `/usr/bin/env`, `/usr/bin/true`, `/etc/hosts` as a
non-executable file, and nonexistent paths). No network access and no writes
outside scratch; every spawned child is reaped by the test or by the failure
path under test. Timeout and cancellation assertions use loose < 3 s upper
bounds against 5 s children and record elapsed bounds, not tight timings.

## Commands run

Environment (isolated stores; `<CACHE>` = the verified shared devbuild cache):

```sh
export XDG_CACHE_HOME=<CACHE> \
       HOME="$PWD/.work/home" TMPDIR="$PWD/.work/tmp" BLOOD_COLOR=never
sh bootstrap/buildlib-tasks build.xsh run apps/build
ENTRY=$(awk '$1 == "dev-store" && $2 == "HIT" { print $3 }' \
        .work/chain/logs/dev-apps-build.log | tail -n 1)
STD_STORE="$PWD/.work/chain/dev-std-store"
DB="$PWD/.work/chain/db-libs-check"
(cd .work/chain/apps-ws && env BLOOD_STD_STORE="$STD_STORE" BLOOD_OBJ_CACHE=0 \
    "$ENTRY/stage4" --db "$DB" --json check)
(cd .work/chain/apps-ws && env BLOOD_STD_STORE="$STD_STORE" BLOOD_OBJ_CACHE=0 \
    "$ENTRY/stage4" --db "$DB" --json test proc)
```

`stage4` runs against the workspace staged by `apps/build`
(`<WT>/.work/chain/apps-ws`), with `BLOOD_STD_STORE` pointing at the writable
staged copy `<WT>/.work/chain/dev-std-store` created by `apps/build` (never the
sealed entry's own `std-store` path) and `BLOOD_OBJ_CACHE=0`.

## Results

- `apps/build`: exit 0, dev-store **HIT**
  (`<CACHE>/devbuild/entries/c580e06d…`), `out/xsh` and `out/xsht` digests
  unchanged, `total_elapsed=16s`; sanitized excerpt in
  [`apps-build.log`](apps-build.log).
- `stage4 --json check`: `ok: true`, packages
  `["bxsh","bxsht","bytes","collections","formats","fsroot","hash","numeric","proc","time","unicode"]`,
  0 diagnostics, head `e3fe659e51f451e7c7e4a571b59af8bd38ed354f43f04676f2b380f58b88f1dd`,
  generation 10; raw receipt in [`check.json`](check.json).
- `stage4 --json test proc`: `ok: true`, exit 0, `picked: 13`, `executed: 13`,
  `passed: 13`, `failed: 0`, `skipped: 0`, `refused: 0`, `omitted: 0`; raw
  receipt in [`test-proc.json`](test-proc.json).
- Validation order: final source edit → `apps/build` (stages `libs/proc` into
  `apps-ws`) → `check` → `test proc` → mutation/refusal controls → `check` and
  `test proc` re-run after the staged copy was restored, both passing.

## Negative controls

1. **In-suite negative assertions** (executed by the passing tests):
   `Invalid` before spawn for empty program, NUL program/arg/cwd, malformed env;
   `NotFound` for missing program, `run_bytes` missing program, nonexistent cwd;
   `Denied` for non-executable `/etc/hosts`; signal termination distinct from
   equal exit code; timeout returns `Timeout` not success and reaps the child;
   1024-byte cap sets `truncated`; cancellation before spawn returns `Cancelled`
   even for invalid/missing commands; cancellation during wait returns
   `Cancelled` and interrupts promptly; abort of a TERM-ignoring child reaps it;
   closed stdin write returns `Closed`; SIGTERM path keeps `escalated == false`
   and SIGKILL path sets `escalated == true`, both leaving no zombie.
2. **Independent mutation controls** ([`negative-controls.log`](negative-controls.log)):
   seven mutants were written only into the staged scratch copy
   `<WT>/.work/chain/apps-ws/libs/proc/proc.blood` (never committed), run with
   the verified `stage4`, and reverted; each revert was byte-identical to
   `<WT>/libs/proc/proc.blood` (base SHA-256 `eaff050e…`), and the baseline run
   after restore passed 13/13. Each mutant failed the expected tests:

   | Control | Mutation | Baseline → mutant | Failing test(s) |
   | --- | --- | --- | --- |
   | M1 | `Exit.Signal` mapped to `Status.Code` | 13/13 → 11 passed / 2 failed | `distinguishes signal exit from nonzero code`, `supervision sends SIGTERM and escalates to SIGKILL leaving no zombie` |
   | M2 | `IoKind.NotFound` mapped to `ErrorKind.Io` | 13/13 → 12 passed / 1 failed | `reports missing program and bad cwd as spawn errors` |
   | M3 | `IoKind.TimedOut` mapped to `ErrorKind.Io` | 13/13 → 12 passed / 1 failed | `timeout is a distinct typed outcome and kills the child` |
   | M4 | pre-spawn cancellation check removed | 13/13 → 12 passed / 1 failed | `cancellation prevents spawn` |
   | M5 | raw-byte capture capped at 1024 regardless of limit | 13/13 → 12 passed / 1 failed | `raw-byte capture drains large output without deadlock or truncation` |
   | M6 | `IoKind.BrokenPipe` mapped to `ErrorKind.Io` | 13/13 → 12 passed / 1 failed | `reports a closed stdin pipe as a typed Closed error` |
   | M7 | escalation probes with signal 0 instead of SIGKILL | 13/13 → 12 passed / 1 failed | `supervision sends SIGTERM and escalates to SIGKILL leaving no zombie` |

3. **Selector refusal controls** ([`negative-controls.log`](negative-controls.log)):
   `stage4 --json test proc.nonexistent` and `stage4 --json test
   not_a_proc_package` both exit 2 with `refused: 1`, `ok: false` and reason
   `unknown test target`, confirming the package selector is not empty or
   silently ignored.

## Donor provenance (read-only `upstream/blood/std/`)

No donor files were modified and no BPOZ source was used. The `proc.blood`
header records the split:

- Reused donor surface: `std.sys.Process.run_status` and `std.sys.run_bytes`
  supply spawn, capture, command-budget timeout SIGKILL, process-group handling
  and reap for `run`/`run_bytes`; `std.sys.spawn_io`, `std.sys.SpawnOptions.piped`
  and `std.sys.IoChild` (`pid`, `write_all`, `close_stdin`, `close`, `abort`,
  `read_stdout_within`, `wait_within`) supply full-duplex pipes, concurrent
  drain, timed reads and abort/reap for `spawn`, `run_with_input`,
  `run_cancellable` and `Spawned`; `std.sys.Command` plus `std.sys.command`,
  `std.sys.arg`, `std.sys.in_dir`, `std.sys.timeout` build donor commands;
  `std.sys.Exit`, `std.sys.IoError`/`IoKind`, `std.sys.Process.kill`,
  `std.os.SIGTERM`/`SIGKILL`/`ESRCH`/`Errno` provide status and signal plumbing;
  `std.tasks.CancelSource` (`new`, `is_cancelled`, `cancel`, `close`) provides
  the cancellation cell. Tests additionally use `std.sys.Clock.now`/`sleep`,
  `std.time.millis`, `std.tasks.PoolTasks`/`fork`/`Task.join` and
  `std.bytes.Bytes`.
- New Transfusion code: command validation (`has_nul`, `valid_env_entry`,
  `to_command`), typed `ErrorKind`/`Error` and status/output mapping
  (`map_status`, `map_io`, `wrap_output`), `Output` helpers, `run`/`run_bytes`
  wrappers, `run_with_input`, `run_cancellable` (pre-spawn cancellation check,
  10 ms wait polling loop, abort-and-reap on cancellation), `Spawned`
  supervision (`write_stdin`, `close_stdin`, `close`, `read_stdout`, `abort`,
  `terminate` SIGTERM/grace/SIGKILL escalation with `escalated`), the tests'
  `process_gone` `kill(pid, 0)` ESRCH probe, and all 13 tests.

## Gaps and deferred items

- Only macOS arm64 (`aarch64-apple-darwin`) was built, checked and tested.
  Linux x86-64 musl is deferred/unqualified; no Linux process-group, session or
  ELF behavior is claimed beyond the donor POSIX implementation, and Windows/Wasm
  paths were not exercised.
- Timeout kill and supervision act on the child and its process group through
  the donor process layer (`spawn_io` `own_group`); grandchild trees that leave
  the group are not tracked. Cancellation is cooperative with up to 10 ms
  observation latency; elapsed bounds in tests are loose (< 3 s), not real-time
  guarantees.
- `Command` argv is passed directly with no shell parsing or quoting; `with_env`
  replaces the inherited environment entirely (no merge/unset delta).
- `run`/`run_bytes` text outputs are donor UTF-8 lossy decodes; exact bytes are
  available only through `run_bytes`. `Spawned.read_stdout` timeout mapping
  shares `map_io` with command-budget timeouts (covered by M3) but has no
  separate read-timeout test.
- No PTY/TTY allocation, detached/daemon mode, async streaming callbacks, or
  Windows support.
- `.work/` scratch state (staged workspace, DBs, logs, mutation runner) is
  uncommitted; only `libs/proc/` and `receipts/TRF-12/` are added.
