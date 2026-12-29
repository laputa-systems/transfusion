# Lane awk-shard-flake — `test_awk_matrix_getline_shard_003` timeout / `error/unknown`

Base: `origin/main` `1ea05535` (main binaries carry identity `23bbda29…`, built from
`6971e39d`); branch `lane/awk-shard-flake`, worktree `.work/wt/awk-shard-flake`.
macOS arm64 only; no Linux/musl claim.

## Root cause

`core/tests/test-awk.xsh::test_awk_matrix_getline_shard_003` runs `check_matrix_shard(ctx,
"getline", 3)` over cases 24..31 of `core/tests/data/awk/matrix/getline.json`. Case 24
(`get_cmd_no_close_no_rerun`, `BEGIN { "echo one" | getline a; r = ("echo one" | getline b);
print a, r, "[" b "]" }`) reuses the still-open command reader; the first `getline` reads
`one\n` from the FIFO and the second must observe end of file on that FIFO.

`core/lib/awk.xsh` `fill()` calls `unix.poll_fd(r.fd, ["readable"], 3600000)`. On Darwin,
`poll(2)` (and `kqueue`) returns **no events — not POLLHUP — for a FIFO whose last writer
closed and whose buffer is drained**, and blocks until the full timeout; `select(2)` reports
it readable (verified with Python `select.poll`/`select.select`/`select.kqueue` on a drained
FIFO: `poll(1000ms) == []` after 1.001 s, `select == ready`, `kevent == []`, `FIONREAD == 0`).

The reference `xsh` handles this explicitly: `src/modules/unix/poll.rs`
`fifo_readiness_missed_by_poll()` probes FIFO readability with zero-timeout `select(2)` plus
`FIONREAD` and reports `hangup` at EOF (or `readable` when bytes are buffered), and
`fifo_slice()` polls FIFO waits in 20 ms slices. Its contract
(`crates/xsh-registry/src/signature/docs.rs` `unix.poll_fds`) states "end of file on a FIFO
whose last writer closed is reported as hangup, as on Linux, although Darwin's poll omits
it".

The candidate `unix.poll_fd` (`apps/bxsh/src/evaluator.blood`, the `if member == "poll_fd"`
block) only had the writer side (`xa_poll_fd_fifo_writer_without_reader`, EPIPE probe) and no
reader-side EOF probe or FIFO slicing. Repro on the pre-fix main binaries:
`xsh core/awk.xsh -- 'BEGIN { "echo one" | getline a; ...` under the test's cwd
`…/xsh-test-…/awk-case-24-1` stayed blocked in `poll` with fd 4 `FIFO …/xsh-fsroot-…/c1`
(offset 4, drained), the writer `sh -c` a zombie, for >76 s until killed; the solo test never
finished. Under the 300 s frontier watchdog that is `timeout/candidate`.

### Why run b reported `error/unknown` with empty detail

`scripts/frontier.py:239` maps `captured.status is None` to
`{"outcome": "error", "reason_kind": "unknown", "cause": "error/unknown", "detail": ""}`.
`scripts/target_runner.py` `Captured.timed_out` is `timed_out and cleanup_verified and not
overflow and not memory_capped`; when the watchdog expires but `stop_session` cannot verify
process-group cleanup within `SETTLE`, `timed_out` is false and `status = child.poll()` can
be `None`, so the timeout is reclassified as `error/unknown` and the watchdog detail is lost.
Pair 35–36 runs a and the tiebreak run c verified cleanup and reported `timeout/candidate`. Both outcomes are
the same 1-hour poll hang; the fix removes the hang so the row passes well inside the
watchdog. (`scripts/frontier.py` and `scripts/target_runner.py` were not edited per lane
rules.)

## Fix

- `apps/bxsh/src/evaluator.blood`:
  - add `XaTimeval`/`XaFdSet` and `select` to `XaFsSys`;
  - add `xa_poll_fd_fifo_readiness_missed(fd)`: on macOS, for a FIFO (fd < 1024), a
    zero-timeout `select(2)` on the read set; readable with `FIONREAD > 0` returns readable,
    readable with nothing buffered returns hangup;
  - `unix.poll_fd`: on macOS FIFO waits with a non-empty event mask, poll in 20 ms slices
    until the deadline; when poll reports no events for a readable request, apply the probe
    and report `readable` or `hangup`.
- `apps/bxsh/package.blood`: admit `select` in `ffi.symbols`.
- `apps/bxsh/tests/frontier_unix_path_tests.blood`: add
  `frontier_unix_path_poll_fd_reports_fifo_end_of_file` (writer open/no data → `[]`;
  buffered bytes → `["readable"]`; writer closed after drain → `["hangup"]` within
  `timeout_ms: 100`; pre-fix returned `[]` after blocking the full 100 ms).

## Measurements and checks

Build (shared verified store HIT identity
`23bbda29cabbb774133e1eae8dc5eb7200ef6efbce6c4a430de88f5794247ca0`, SDKROOT pinned):

```sh
mkdir -p .work/home .work/tmp
env HOME="$PWD/.work/home" TMPDIR="$PWD/.work/tmp" XDG_CACHE_HOME=<MAIN>/.work/cache \
    TRANSFUSION_CACHE=<MAIN>/.work/cache TRANSFUSION_TMP="$PWD/.work/tmp" \
    TRANSFUSION_DEV_STORE=<MAIN>/.work/cache/devbuild BLOOD_COLOR=never \
    SDKROOT=/Applications/Xcode.app/Contents/Developer/Platforms/MacOSX.platform/Developer/SDKs/MacOSX.sdk \
    sh bootstrap/buildlib-tasks build.xsh run apps/build
```

Candidate binaries (worktree `.work/chain/out`): `xsh` `b0d98bab34f0552a…` (4,828,160 B),
`xsht` `a20e16e7c239272e…` (5,456,881 B). Pre-fix main binaries: `xsh`
`61eea09249ea00a0…`, `xsht` `9a1e0e3442af5f33…`.

Solo exact id on the worktree binaries (`cwd <MAIN>/.work/xsh-ref`, `/usr/bin/time -p`):

| run | outcome | real s | user s | sys s |
|---|---|---:|---:|---:|
| 1 | ok, 1 passed | 0.84 | 0.48 | 0.08 |
| 2 | ok, 1 passed | 0.78 | 0.49 | 0.08 |
| 3 | ok, 1 passed | 0.81 | 0.51 | 0.08 |
| 4 | ok, 1 passed | 0.81 | 0.50 | 0.08 |
| 5 | ok, 1 passed | 0.79 | 0.51 | 0.08 |

Neighbour shards on the same binaries: shard_002 ok 0.70 s, shard_004 ok 0.60 s. Pre-fix main
binaries: the same exact id stayed in `poll` inside case 24 for >76 s (killed; would block
3600 s in `fill`'s `unix.poll_fd` timeout).

Probe negative control (`.work/tmp/fifo_eof_probe.xsh`: writer closed, drained FIFO,
`poll_fd(..., ["readable"], timeout_ms: 100)` expects `["hangup"]`):

- old main `xsh` `61eea092…`: rc=3, `poll_fd returned []`, 0.11 s (blocked full 100 ms);
- new `xsh` `b0d98bab…`: rc=0, 0.03 s.

Checks:

- `stage4 --json check` (worktree `.work/chain/apps-ws` with `BLOOD_NO_VERDICT_CACHE=1`):
  `ok: true`, `diagnostics: []`.
- `stage4 --json test bxsh`: `picked 418`, `executed 418`, `passed 418`, `failed 0`, exit 0
  (includes the new FIFO EOF test).
- Oracles (run from `<MAIN>` against `<WT>/.work/chain/out`, `--sanitize-receipts`):
  s1 7/7, x12a 2/2, argv 12/12, `problems: []` each.
- Targeted frontier run on `core/tests/test-awk.xsh` (candidate binaries in
  `<WT>/.work/chain/out`, `--baseline apps/bxsh/compat/frontier/baseline.json --jobs 4
  --timeout 120 --memory-mb 4096 --out-dir <WT>/.work/tmp/awk-file`): 318 tests in
  45.159 s; `matched 311` (all passed), `differ 7` (`outcome/passed-to-failed`), 0 timeouts,
  0 refused, `problems: []`, protected `in_scope 306 == matched 306`, `regressed []`.
  Target row `test_awk_matrix_getline_shard_003`: reference `passed`, candidate `passed`,
  verdict `match`.

Pair 35–36 `run-a/b/c` on the same file had 306 match, 6 `timeout/candidate` (run b: 5
`timeout/candidate` + 1 `error/unknown` of the same row shape), and 6
`outcome/passed-to-failed`. With the fix, 5 of the 6 previously timed-out rows now match
(`test_awk_command_getline_reads_shared_stream`, `test_awk_matrix_getline_shard_002`,
`test_awk_matrix_getline_shard_003`, `test_awk_matrix_grammar_shard_009`,
`test_awk_matrix_lexical_forms_shard_006`); `test_awk_matrix_streams_and_processes_shard_004`
no longer times out and now fails on a real case difference (`io_close_output_cmd_status`:
stdout, stderr, status differ), a separate non-protected AWK matrix gap that the hang had
masked. The other 6 differing rows are unchanged; none is protected.

## Gaps

- No full strict-v2 pair / 10,893-id protected landing gate in this lane (captain runs the
  pair); targeted `test-awk.xsh` frontier run is the regression check for this row.
- The `error/unknown`-for-watchdog-with-unverified-cleanup mapping in `scripts/frontier.py`
  is documented above but untouched (file is lane-locked).
- macOS arm64 only; `unix.poll_fds` remains unsupported in the candidate (unchanged).
- The 20 ms FIFO slice also covers Darwin's missed wakeup for writes larger than the FIFO
  buffer, matching the reference, but no separate large-write stress test was added.
- Unmasked non-protected AWK gap: `test_awk_matrix_streams_and_processes_shard_004` case
  `io_close_output_cmd_status` (stdout, stderr, status differ from recorded GNU awk); not
  fixed here.
