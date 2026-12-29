# Lane tail-follow-flake — protected `test-uu-tail-1` liveness flake

Base: `origin/main` `9d0389cc`; branch `lane/tail-follow-flake`, worktree
`.work/wt/tail-follow-flake`. macOS arm64 only.

## Root cause

The two protected rows that flaked in sweeps 39c–40c:

- `core/tests/test-uu-tail-1.xsh::test_uu_tail_args_when_settings_check_warnings_follow_indefinitely_then_no_warning`
- `core/tests/test-uu-tail-1.xsh::test_uu_tail_descriptor_no_retry_skips_late_file`

fail `alive(child)` (`process.wait_timeout([child], 0ms)? == null`) because the
**candidate** `tail` child exits during `follow_descriptors`.

`core/tail.xsh`'s `descriptor_truncated(fd, offset)` runs on every follow pass
(every ~10 ms) and calls `fs.stat(fp"/dev/fd/{fd}", follow_symlinks: true)?`.
On macOS, the `fdesc` filesystem can return `EBADF` for
`stat("/dev/fd/N")` under load even though descriptor `N` is open; the pinned
xsh source already documents this in `core/lib/operand_io.xsh`
(`standard_file` uses `unix.fd_info(fd)` instead: "on macOS, stat("/dev/fd/N")
can fail with EBADF under load while fstat(N) succeeds"). The pinned
`core/tail.xsh` still uses `fs.stat`, so the error propagates through `?` and
`tail` exits with `/dev/fd/4: Bad file descriptor (os error 9)` on stderr,
failing the test's liveness assertion.

This is not the `unix.poll_fd` FIFO hangup probe from the awk-shard fix:
`tail` only calls `poll_fd(1, [])` when stdout is a FIFO/socket, while these
rows capture stdout to a regular file; `fill()`/`unix.poll_fd(r.fd,
["readable"])` is used by `awk.xsh`, not `tail.xsh`.

### Reproduction and negative controls

- Instrumented overlay of the test (`alive_at` reported the child streams),
  4 parallel sandboxed `xsht test --exact-id` copies, 32 runs: 1 failed, with
  stderr `tail: cannot open 'nofile' ...` followed by
  `/dev/fd/4: Bad file descriptor (os error 9)`.
- C probe with plain `stat("/dev/fd/4")` while fd 4 stays open
  (`fstat` and `fcntl(F_GETFD)` succeed), 4 parallel × 300,000 iterations under
  shared-host load: 9,238–10,589 `EBADF` results per process (3.1–3.5%);
  immediate retries recovered every failure with at most 8 retries, 0 hard
  failures with 64 attempts (`retryst2.c`).
- Another candidate `fs.stat` probe without sleeps (4 × 20,000 iterations)
  also observed transient `EBADF` under load, confirming the trigger is the
  host `fdesc` race rather than a `time.sleep` interaction.

## Fix

`apps/bxsh/src/evaluator.blood`:

- `xa_read_stat`: on macOS, retry `stat`/`lstat` on `EBADF` up to 32 times
  before returning the error. Successful calls preserve `fdesc` metadata
  exactly; a genuinely closed descriptor still returns `EBADF` after the
  bounded retries.
- `time.sleep`: implement the wait in-process with the existing
  `xa_proc_pause_ms` slices toward a monotonic deadline instead of spawning
  `/bin/sleep` for every call. The reference runtime sleeps in-process; the
  old spawn implementation created a process per sleep (tail's follow loop
  sleeps every 10 ms), amplifying load and fd-table churn.

## Verification

Host: macOS arm64, shared host (other warps active). Candidate binaries (worktree
`.work/chain/out`, sha256): `xsh` `aca662c781670d7d6b8e4fde8635cbd85fe948ab3a7cbb9f475c3ab1581159be`
(4,828,160 B), `xsht` `dc3130c4dd2ae34de3506f5e798e047677a1c946330d7ac8de42d964dd62e9c5`
(5,456,881 B). Pre-fix main binaries: `xsh` `9cf8b58e…`, `xsht` `017c19e5…` (the
sweep pair). Reference: `xsh` `8e73634a…`, `xsht` `8e283d2b…`.

Build (offline, shared verified store, SDKROOT pinned as in common.md):

```sh
env HOME="$PWD/.work/home" TMPDIR="$PWD/.work/tmp" \
    XDG_CACHE_HOME=/Users/josh/repos/laputa-systems/transfusion/.work/cache \
    TRANSFUSION_CACHE=/Users/josh/repos/laputa-systems/transfusion/.work/cache \
    TRANSFUSION_TMP="$PWD/.work/tmp" \
    TRANSFUSION_DEV_STORE=/Users/josh/repos/laputa-systems/transfusion/.work/cache/devbuild \
    BLOOD_COLOR=never \
    SDKROOT=/Applications/Xcode.app/Contents/Developer/Platforms/MacOSX.platform/Developer/SDKs/MacOSX.sdk \
    sh bootstrap/buildlib-tasks build.xsh run apps/build
```

→ `store HIT` identity `23bbda29cabbb774133e1eae8dc5eb7200ef6efbce6c4a430de88f5794247ca0`,
`ok` (`xsh` 57 s, `xsht` 15 s).

Checks (uncached, `.work/chain/apps-ws`, `stage4 --json`):

- `check` → `ok: true`, `diagnostics: []` (exit 0).
- `test bxsh` → `picked 421, executed 421, passed 421, failed 0, skipped 0,
  refused 0, exit_code 0`.
- Oracles (`scripts/oracle.py verify`, candidate `.work/chain/out`, `--sanitize-receipts`):
  s1 `match 7` / 7, x12a `match 2` / 2, argv `match 12` / 12, all `problems: []`,
  `pass: true`.

Targeted rows:

- Both ids 10× solo from `.work/xsh-ref` with candidate `xsht test --exact-id`:
  20/20 `ok. 1 passed; 0 failed; 0 skipped`.
- Concurrent-load loop: `probe_tail.py` runs 4 parallel sandboxed `xsht test
  --exact-id` invocations × 10 waves over the two ids (40 runs): `passed=40
  failed=0`.
- `core/tests/test-uu-tail-1.xsh` through the frontier harness twice
  (`--candidate`/`--candidate-xsh` worktree binaries, `--source
  <MAIN>/.work/xsh-ref --baseline <MAIN>/apps/bxsh/compat/frontier/baseline.json
  --file core/tests/test-uu-tail-1.xsh --jobs 4 --timeout 300 --memory-mb 8192`):
  - run a (37.0 s) and run b (34.2 s): 79 tests, `matched 74` (72 passed, 2
    skipped), `differ 5`, `refused 0`, `timeouts 0`, `problems: []`;
    `protected in_scope 74 == matched 74` of 12,109, `regressed: []`.
  - Both target rows are `passed/passed/match` in both runs.
  - The 5 differing rows are the pre-existing non-flake gaps, identical to
    diag sweeps `e7ee3-run-a/b` minus the flaked row:
    `test_uu_tail_args_when_settings_check_warnings_follow_indefinitely_then_warning`
    (`redirection: stdin path is not a regular file`),
    `test_uu_tail_bytes_big` (`value budget exceeded`),
    `test_uu_tail_fifo_with_pid`, `test_uu_tail_follow_with_pid`,
    `test_uu_tail_following_with_pid` (`failure-class-only`).

AWK regression check (awk-shard fix untouched; `unix.poll_fd` not modified):

- `test_awk_matrix_getline_shard_003`: passed; also passed:
  `test_awk_matrix_getline_shard_002`,
  `test_awk_command_getline_reads_shared_stream`,
  `test_awk_matrix_grammar_shard_009`,
  `test_awk_matrix_lexical_forms_shard_006`.
- `test_awk_matrix_streams_and_processes_shard_004`: pre-existing,
  non-protected failure unchanged (`1 of 8 cases differ ...:
  io_close_output_cmd_status: stdout,stderr,status`).

Evidence files (worktree scratch, disposable): `.work/tmp/verify/`
(`check.json`, `test-bxsh.json`, `ov-*.json`, `solo.txt`, `awk.txt`, `load.txt`,
`frontier-a.log`, `frontier-b.log`), `.work/tmp/tail-frontier-{a,b}/`, and the
before-fix probes `.work/tmp/statloop/`, `.work/tmp/spawnstat.c`,
`.work/tmp/retryst2.c`, `.work/tmp/probe_tail.py`, `.work/tmp/overlay/`.

## Gaps

- No full 10,893/12,109-id landing gate here; the lane ran the targeted
  `test-uu-tail-1.xsh` frontier twice as required; the captain runs the
  confirming pair.
- The pinned xsh source still calls `fs.stat("/dev/fd/N")` in
  `descriptor_truncated`; upstream xsh fixed that by moving to
  `unix.fd_stat(fd)`. Updating the source pin is out of scope for this lane;
  the candidate runtime retry makes it deterministic without touching the pin.
- The `fdesc` EBADF race is a host kernel condition also reproducible in plain C
  (`retryst2.c`); the retry bounds it to 32 attempts on macOS only. A genuinely
  closed descriptor still reports `EBADF`.
- Direct failure capture was on test b (`test_uu_tail_descriptor_no_retry_skips_late_file`);
  test a shares the same `descriptor_truncated` `fs.stat("/dev/fd/N")` call on
  `data` and `-` stdin and passes the solo, load-loop and frontier checks after
  the fix, but was not separately caught failing in the overlay probe.
- `time.sleep` now sleeps in-process and does not service signal hooks during a
  single sleep call (unchanged from the previous `/bin/sleep` implementation);
  the evaluator services hooks at the surrounding call/step boundaries.
- macOS arm64 only; no Linux/musl claim. `unix.poll_fds` unchanged.
