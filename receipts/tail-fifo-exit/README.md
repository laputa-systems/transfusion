# tail-fifo-exit — `tail -f` exits when its FIFO reader closes

Branch `lane/tail-fifo-exit`, based on `origin/main` at `a49f8efa`.

## Root cause

`core/tests/test-uu-tail-1.xsh::test_uu_tail_follow_stdout_pipe_close` runs
`tail -f` with stdout redirected to a FIFO, reads 6 bytes from the FIFO reader,
closes the reader, and expects the child to exit. `core/tail.xsh`'s
`follow_descriptors` polls stdout with `unix.poll_fd(1, [])` on each pass; when
stdout is a FIFO whose reader closed, it breaks its follow loop on `error` or
`hangup` and exits.

`apps/bxsh/src/evaluator.blood` had an empty-events fast path in `unix.poll_fd`:
when `events` was `[]` it checked `F_GETFD` for `EBADF` and returned `[]` (or
`["invalid"]`) **without calling `poll(2)`**. When `tail -f`'s initial write fit
in the FIFO buffer, the child then polled forever and never exited, so
`process.wait_timeout([child], 20s)` returned `null`.

Even without the shortcut, Darwin's `poll(2)` reports nothing for a zero-interest
entry (including a closed descriptor) and reports a FIFO write end whose reader
closed as writable or silent rather than `POLLERR`. The reference Rust XSH
(`.work/xsh-ref/src/modules/unix/poll.rs`) compensates on macOS:

- zero-interest entries are checked with `F_GETFD` for `invalid`;
- entries that do not request `readable` and are FIFOs are probed with a
  zero-length `write(2)` while the runtime ignores `SIGPIPE`; `EPIPE` means the
  reader is gone and is reported as `error`;
- either condition makes the poll return immediately (`deadline = now`).

Probed directly with a small C program on this host: `poll(events=0)` on a pipe
write end with closed reader returns `revents=0`, `poll(events=0)` on a bad fd
returns `revents=0`, and a zero-length write to that pipe writes `EPIPE` and
raises `SIGPIPE` when its disposition is `SIG_DFL`.

## Fix

`apps/bxsh/src/evaluator.blood`, `unix.poll_fd`:

- removed the empty-events early return: `poll(2)` is always called;
- kept the `F_GETFD` `EBADF` probe for zero-interest entries and merged
  `POLLNVAL` into the reported `revents`;
- added `xa_fd_is_fifo` and `xa_poll_fd_fifo_writer_without_reader`: on macOS,
  for a FIFO fd whose interest does not include `POLLIN`, a zero-length
  `std.os.Libc.write` returning `EPIPE` merges `POLLERR`. SIGPIPE is set to
  `SIG_IGN` only around the probe when its saved disposition is not already
  ignored, then the full saved `sigaction` is restored;
- invalid/orphaned descriptors use a zero timeout; reported event order stays
  `readable`, `writable`, `error`, `hangup`, `invalid`, matching the reference
  `report()` ordering.

`apps/bxsh/tests/frontier_unix_path_tests.blood` adds
`frontier_unix_path_poll_fd_reports_closed_fifo_reader`: opens a FIFO reader and
write end (`redirect_fd`), asserts `poll_fd(writer, []) == []` while the reader is
open, closes the reader, asserts `"error"` is reported for `[]` and `["writable"]`,
asserts the `PIPE` signal action is unchanged, and closes the writer to assert a
closed descriptor still reports `["invalid"]`.

## Reproducer (FIFO writer, reader reads 6 bytes then closes)

Disposable script `.work/tmp/repro.sh <xsh> <count> <wait_tenths>` spawns
`/bin/sh -c 'cd "$1"; shift; exec "$@" > .output-pipe'` running
`xsh core/tail.xsh -- -f -s.1 --max-unchanged-stats=1 f`, reads 6 bytes from the
FIFO with `dd`, closes the reader, and samples the child for 2 s (`20` tenths),
killing it if still alive.

| binary | exited | alive | wall time (20 iterations) |
|---|---:|---:|---:|
| candidate before fix (`.work/chain/out/xsh`, pre-fix) | 0 | 20 | 48.2 s (killed each 2 s wait) |
| reference (`.work/ref/xsh`) | 20 | 0 | 3.1 s |
| candidate after fix | 20 | 0 | 1.3 s |

Direct `unix.poll_fd` negative control (`.work/tmp/pollfifo.xsh`, FIFO read end
open, write end on fd 100, reader closed):

| binary | `poll_fd(100, [])` has `error` | `poll_fd(100, ["writable"])` has `error` | PIPE disposition before/after |
|---|---|---|---|
| old main checkout `.work/chain/out/xsh` | false | false | default/default |
| candidate after fix | true | true | default/default |
| reference | true | true | default/default |

## Verification (light only; host shared with XSQLITE qualification)

All commands used the lane brief's env with the shared dev store identity
`4146322fddf656edc823cf824b7d0e214b8c72ed44dd3f84c5a7330d8b342aeb`.

- Build: `sh bootstrap/buildlib-tasks build.xsh run apps/build` →
  `verified store HIT .../entries/4146322fddf656edc823cf824b7d0e214b8c72ed44dd3f84c5a7330d8b342aeb`,
  `ok`.
- Check: `stage4 --db .work/chain/db-tail-fifo-exit-check --json check` →
  `ok: true`, `diagnostics: []` (0).
- bxsh tests: `stage4 --db .work/chain/db-tail-fifo-exit-test --json test bxsh`
  (uncached, `BLOOD_NO_VERDICT_CACHE=1`) →
  `picked 394, executed 394, passed 394, failed 0, skipped 0, refused 0, ok true, exit_code 0`.
- Oracles (`scripts/oracle.py verify`, candidate `.work/chain/out`):
  s1 `match 7`, x12a `match 2`, argv `match 12`, all `problems: []`, `pass: true`.

### Targeted jobs-1 probes

Command shape (run from the worktree; `--jobs 1 --timeout 60 --memory-mb 2048`,
`--source <MAIN>/.work/xsh-ref --reference-dir apps/bxsh/compat/reference/native
--baseline apps/bxsh/compat/frontier/baseline.json`):

1. `--file core/tests/test-uu-tail-1.xsh` → 79 tests, `matched 74`
   (72 passed, 2 skipped), `differ 5`, `protected in_scope 29 / matched 29 /
   regressed []`, `problems []`, elapsed 66.5 s.
   `test_uu_tail_follow_stdout_pipe_close`: `reference passed / candidate passed / match`.
2. `--file core/tests/test-uu-tail-1.xsh --file core/tests/test-gnu-tail.xsh` →
   109 tests, `matched 102` (96 passed, 6 skipped), `differ 7`, `protected
   in_scope 36 / matched 36 / regressed []`, `problems []`, elapsed 89.9 s.
   `test_uu_tail_follow_stdout_pipe_close`: `match` (passed).
3. Same pair repeated → identical: `matched 102`, `differ 7`, `protected
   in_scope 36 / matched 36 / regressed []`, `problems []`, elapsed 87.4 s;
   target row `match` (passed).

No `error/runner-problem` rows appeared in any of the three probes. The 7
differing rows are the pre-existing gaps recorded in the exec-env-fix receipt
(`test_gnu_tail_pid_log`, `test_uu_tail_fifo_with_pid`, `test_uu_tail_follow_with_pid`,
`test_uu_tail_following_with_pid` failure-class-only; `test_gnu_tail_wait_log`,
`test_uu_tail_args_when_settings_check_warnings_follow_indefinitely_then_warning`,
`test_uu_tail_bytes_big` passed-to-failed).

4. `--file core/tests/test-tee.xsh --file core/tests/test-head.xsh --file
   tests/xsh/stream-producers.xsh --file tests/xsh/process-stream-ownership.xsh`
   → 44 tests, `matched 34` (27 passed, 7 skipped), `differ 10`, `protected
   in_scope 23 / matched 23 / regressed []`, `problems []`, elapsed 127.4 s,
   no `runner-problem` rows. None of these four files calls `unix.poll_fd`; the
   10 differing ids are not in `apps/bxsh/compat/frontier/passing.txt`
   (pre-existing candidate gaps: tee broken-pipe modes/read error, head
   non-UTF-8 path/chunked stdin, stream-producers lazy/yield/ownership cases,
   one 60 s watchdog timeout in `test_discarded_process_streams_remain_owned_until_scope_exit`).

5. `--file core/tests/test-syslog-limit.xsh --file core/tests/test-uu-fold-2.xsh`
   (known risky rows, `--jobs 1 --timeout 60 --memory-mb 2048`) → 36 tests,
   `matched 35` (all passed), `first_cause: timeout/candidate 1`, `problems []`,
   elapsed 105.0 s. The single timeout row was
   `test_sender_table_stays_bounded_under_churn_and_evicts_the_least_recently_used`
   (`watchdog expired`); `test_a_busy_sender_survives_churn_by_others` and
   `test_uu_fold_zero_width_data_line_counts` both passed. Re-running just
   `core/tests/test-syslog-limit.xsh` at `--jobs 1 --timeout 180 --memory-mb 2048`
   → 15 tests, `matched 15`, `protected in_scope 15 / matched 15 / regressed []`,
   `problems []`, elapsed 98.1 s. That file contains no `unix.poll_fd` call; the
   60 s timeout was load-sensitive (shared host), not a regression.

## Gaps / limits

- No full 8,636-id landing gate or strict-v2 confirming pair was run here: the
  host was shared with XSQLITE qualification (~13:00Z) and the lane brief
  restricted this lane to light checks. The captain runs the gate and pair.
- Only the closed-reader writer `/ zero-interest` Darwin FIFO behaviour of
  `unix.poll_fd` was ported. The reference also has a Darwin `fifo_slice` (20 ms
  polling slices for FIFO descriptors) and a select/FIONREAD reader-side
  `fifo_readiness_missed_by_poll` probe; neither is exercised by this test and
  neither was added here.
- `xa_poll_fd_fifo_writer_without_reader` temporarily toggles the process-wide
  `SIGPIPE` disposition around the zero-length write probe (restoring the saved
  action afterwards) because bxsh keeps the script-visible SIGPIPE disposition in
  the real process, unlike the reference runtime which always ignores SIGPIPE
  and tracks the script disposition separately. This relies on the evaluator
  being single-threaded.
- Probe 4's 60 s `timeout/candidate` row and the 10 non-baseline diffs are
  pre-existing out-of-scope gaps, not regressions (`protected regressed: []`).

## Evidence files (worktree scratch, disposable)

- `.work/tmp/check.json`, `.work/tmp/test.json`
- `.work/tmp/ov-s1.json`, `.work/tmp/ov-x12a.json`, `.work/tmp/ov-argv.json`
- `.work/tmp/tail-probe-1/{run.json,frontier.tsv}`,
  `.work/tmp/tail-probe-2/{run.json,frontier.tsv}`,
  `.work/tmp/tail-probe-3/{run.json,frontier.tsv}`
- `.work/tmp/stream-probe/{run.json,frontier.tsv}`
- `.work/tmp/risky-probe/{run.json,frontier.tsv}`,
  `.work/tmp/risky-probe-180/{run.json,frontier.tsv}`
- `.work/tmp/repro.sh`, `.work/tmp/pollfifo.xsh`, `.work/tmp/pollprobe.c`
