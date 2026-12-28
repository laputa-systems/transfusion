# exec-env-fix — `unix.exec_env` as a real exec

Branch: `lane/exec-env-fix` (based on `origin/main` at `e7d52998`).

## Root cause

`apps/bxsh/src/evaluator.blood` emulated `unix.exec_env` as `xa_spawn_child(plan)` +
`xa_proc_wait_pid(...)`: it forked a wrapper child in its own process group, waited for it,
and then faked `m.exited`/`m.exit_code` in the parent. The Rust XSH reference
(`.work/xsh-ref/src/modules/unix.rs:509`, `exec_env`) instead calls `Command::exec()`
(`execvp`), replacing the current process image.

Consequences:
- A spawned child that called `exec_env` (e.g. `core/tests/support/uu-launch.xsh` →
  `xsh tail.xsh`) left the exec'd target alive in a different process group after
  `child.cancel(signal: "KILL", kill_after: 0ms)`; the target was orphaned to `ppid 1`.
  `frontier.py` flagged `error/runner-problem` ("left processes running after exit") for
  every such test: 28 of 109 rows in the targeted tail probe.

## Fix

`apps/bxsh/src/evaluator.blood`:
- `unix.exec_env` now validates the `Command` map, environment map, `argv0` and
  `block_signals`, then:
  - computes the effective cwd (explicit `cwd`, else active `cd` scope, else inherit the
    kernel-held directory without re-entering its pathname — matching reference
    `command_from_invocation_cwd` / `PROCESS_CWD` behavior);
  - resolves the executable like the reference: target with `/` (checked as
    file+executable), else a `PATH` search over the **new** environment's `PATH`, first
    executable match, with `not-found` / `not-executable` / `permission-denied` errors;
  - builds argv as `[argv0 or plan argv[0] or target, argv[1..]]`;
  - applies redirections from the plan: stdin path (open read, non-blocking-safe),
    stdin bytes / inherited nested stdin (private temp file written, rewind, unlinked),
    stdout/stderr path (O_WRONLY|O_CREAT|O_TRUNC or O_APPEND, mode 0666), shared
    stdout/stderr descriptor optimization, dup2 onto 0/1/2;
  - `chdir`s to the effective cwd when required (never when inheriting the held directory);
  - applies the `block_signals` mask via `sigprocmask(SIG_SETMASK)` (an empty list leaves
    the mask empty, as the reference's started commands do);
  - keeps the current `SIGPIPE` disposition (no reset), matching
    `keep_script_sigpipe_disposition`;
  - calls `provide { std.sys.ProcSys } { std.sys.ProcSys.execve(path, argv, envp)? }`.
    Success replaces the process image and never returns; failure returns
    `host_result_err(msg, "unix-exec-env", errno)`.
- Validation and setup errors use the reference error kinds: `unix-exec-env` (invalid env
  key/value/argv0/NUL, exec/setup failures), `type-error`, `redirection`, `not-found`,
  `not-executable`, `permission-denied`, `invalid-signal`.
- `chdir` is an FFI symbol in a new `bxsh.XaExecSys` extern service
  (`apps/bxsh/package.blood` gains `"chdir"`). Because Blood requires an `extern service` to
  be held in `needs` up to the program/test root, `XaExecSys` is threaded through the
  evaluator entry points (`evaluator.blood`, `bxsht_runner.blood`, `main.blood`) and
  root-provided in `apps/bxsh/src/main.blood` and `apps/bxsht/src/main.blood`. Test roots
  that evaluate scripts in-process received `XaExecSys` in their existing `provide` block
  (mechanical one-token change across test files; helper functions gained it in `needs`).
- In-process nested script evaluation (`test.expect`, `test.run_script`,
  `test.run_xsht_trace` via `x12a_run_nested[_plain]`) sets `Machine.nested_eval = true`;
  only in that mode does `exec_env` keep the spawn+wait emulation (`xa_exec_nested`), since
  a real `execve` there would replace the test harness process itself. Normal CLI/script
  execution uses real `execve`.
- `apps/bxsh/tests/exec_env_tests.blood` (new, 6 tests) covers: explicit `argv0` vs plan
  argv0, environment replacement (including path-like and internal-witness keys, inherited
  vs command env), cwd + stdout append + stderr + stdin path redirections and byte stdin,
  validation-before-redirection errors (bad env key, NUL value, non-UTF-8 byte value,
  empty argv0 vs NUL argv0, un-blockable signal, missing target, non-executable target,
  bad-interpreter ENOEXEC), real exec replacing the spawned child's pid, `argv0` visible in
  the exec'd target, no surviving process after `child.cancel(KILL)`, real cwd inheritance
  from a `cd` scope, scoped explicit relative cwd, and inheriting an unsearchable cwd.

## Verification (all on this branch, final binary, store HIT `4146322f…`)

- Build: `sh bootstrap/buildlib-tasks build.xsh run apps/build` → `store HIT`
  identity `4146322fddf656edc823cf824b7d0e214b8c72ed44dd3f84c5a7330d8b342aeb`, ok.
- Check: `stage4 --json check` → `ok: true`, `diagnostics: []` (0).
- bxsh tests: `stage4 --json test bxsh` (uncached, `BLOOD_NO_VERDICT_CACHE=1`) →
  `passed 392, failed 0, picked 392, executed 392` (386 previous + 6 new).
- Oracles (`scripts/oracle.py verify`, candidate `.work/chain/out`):
  s1 7/7 match, x12a 2/2 match, argv 12/12 match, all `problems: []`.

### Targeted jobs-1 probe (`core/tests/test-uu-tail-1.xsh` + `core/tests/test-gnu-tail.xsh`)

Command (from repo main, `--source <MAIN>/.work/xsh-ref`, `--reference-dir
apps/bxsh/compat/reference/native`, `--baseline apps/bxsh/compat/frontier/baseline.json`,
`--jobs 1 --timeout 30 --memory-mb 1024`):

| metric | before (main `e7d52998`) | after (this branch) |
|---|---|---|
| tests | 109 | 109 |
| matched | 69 (63 passed, 6 skipped) | 101 (95 passed, 6 skipped) |
| differ / unmatched | 40 / 40 | 8 / 8 |
| `error/runner-problem` rows | 28 | **0** |
| `first_cause`: failure-class-only | 3 | 3 |
| `first_cause`: outcome/passed-to-failed | 5 | 4 |
| `first_cause`: timeout/candidate | 4 | 1 |
| `timeouts_excluded` | 4 | 1 |
| elapsed | 286.9 s | 103.0 s |
| protected in_scope matched / regressed | 36 / `[]` | 36 / `[]` |

Cancel probe (captain's `p5.xsh` pattern, scratch `.work/tmp/cancel-probe`, candidate xsh,
`uu-launch.xsh` → `xsh tail.xsh -- -f f.txt f2.txt`, sleep 1 s, `cancel(signal: "KILL",
kill_after: 0ms)`): `spawned pid=70774`, `alive_after_cancel=false`, no `core/tail.xsh`
survivor in `ps`. Before the fix the exec'd `tail.xsh` survived with `ppid 1`.

### Broader sample probe (jobs 2, timeout 30, memory 1024)

Files: `tests/xsh/stdlib/unix_process.xsh`, `tests/xsh/stdlib/process_prims.xsh`,
`tests/xsh/process-stream-ownership.xsh`, `tests/xsh/stream-producers.xsh`,
`tests/xsh/within.xsh`, `core/tests/test-uu-touch.xsh` (150 tests).
- `unix.exec_env` parity tests: `test_unix_exec_env_applies_explicit_argv0`,
  `test_unix_exec_env_flushes_stdout_and_stderr_before_replacement`,
  `test_unix_exec_env_rejects_invalid_strings_before_redirection`,
  `test_unix_exec_env_replaces_inherited_and_command_environment` all match (passed).
- `test_unix_exec_env_blocks_the_named_signals`: skipped (no `/proc` on macOS), matches
  reference skip.
- `test_unix_exec_env_passes_bytes_values_through`: failed — see gaps (non-UTF-8 bytes).
- The 5 stream/within rows initially flagged as `timeout/candidate` under jobs 2 at
  timeout 30 pass cleanly on re-run of those three files at `--jobs 1 --timeout 180
  --memory-mb 2048`: 33 tests, `protected in_scope 14, matched 14, regressed: []`.
- Remaining sample diffs are pre-existing unsupported/unimplemented candidate surfaces
  (`unix.exec`, `process.group_id`/`session_id`/`kill_group`/`set_rlimit`/`new_session`,
  `within` timeouts, touch edge cases) or load-sensitive timeouts, not `runner-problem`.

## Gaps / limits

- No full 8,636-id landing gate was run here: the host was shared with XSQLITE until
  ~10:30Z; per the lane brief the captain runs the full gate and strict-v2 confirming pair.
- `test_uu_tail_follow_stdout_pipe_close` still fails (observed in both before and after
  probes). Manual probe: candidate xsh leaves the `tail.xsh` child alive after the stdout
  FIFO reader closes (`wait_timeout` → `null`, `alive_count=1`), while reference xsh exits
  (`done_null=false`, `alive_count=0`). This is a pre-existing candidate runtime/stdio-poll
  behavior independent of `exec_env` (it failed identically before the fix).
- Non-UTF-8 environment byte values: `std.sys.ProcSys.execve` takes `Vec<str>`, so raw
  bytes cannot cross; valid UTF-8 `Bytes` values pass through, non-UTF-8 values now fail
  closed with `unix-exec-env` instead of being passed silently. Reference passes arbitrary
  bytes via `OsStr` (`test_unix_exec_env_passes_bytes_values_through` remains a gap).
- Relative redirection paths in `exec_env` resolve against the kernel cwd (same as other
  bxsh host opens), not the evaluator `cd`-scope cwd as reference `host_path` does.
- In-process nested evaluation (`test.expect`/`test.run_script`) keeps spawn+wait emulation
  for `exec_env` (see above); a real exec there would replace the harness process.
- Remaining tail-probe diffs (8): `test_gnu_tail_pid_log` and `test_uu_tail_fifo_with_pid`
  and `test_uu_tail_following_with_pid` failure-class-only; `test_gnu_tail_wait_log`
  (`within`/unsupported), `test_uu_tail_args_when_settings_check_warnings_follow_indefinitely_then_warning`
  (stdin path not a regular file), `test_uu_tail_bytes_big` (value budget), and the pipe-close
  test above as passed→failed; `test_uu_tail_follow_with_pid` timeout/candidate.
- Mechanical `XaExecSys` wiring touches 36 existing test files (only `XaExecSys` added to
  existing `provide` blocks or `needs` lists); no test logic was changed.

## Evidence files (worktree scratch, disposable)

- `.work/tmp/tail-probe-before/{run.json,frontier.tsv}` and
  `.work/tmp/tail-probe-final/{run.json,frontier.tsv}`
- `.work/tmp/sample-probe-after/{run.json,frontier.tsv}`
- `.work/tmp/stream-probe-rerun/{run.json,frontier.tsv}`
- `.work/tmp/check21.json`, `.work/tmp/test7.json`, `.work/tmp/ov-{s1,x12a,argv}.json`
