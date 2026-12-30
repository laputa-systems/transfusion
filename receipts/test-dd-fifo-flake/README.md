# Lane test-dd-fifo-flake — `test_dd_streams_output_records_to_a_fifo` hangs under load

Base: `origin/main` `9bc499bc`; branch `lane/test-dd-fifo-flake`, worktree
`.work/wt/test-dd-fifo-flake`. macOS arm64 only. Build: offline shared verified store HIT,
identity `23bbda29cabbb774133e1eae8dc5eb7200ef6efbce6c4a430de88f5794247ca0`, SDKROOT pinned as in
`.work/briefs/common.md`.

## Root cause

Protected row `core/tests/test-dd.xsh::test_dd_streams_output_records_to_a_fifo`:

```xsh
fs.mkfifo(fifo, 0o600)
let reader = spawn run sh -c "cat < \"$1\" > \"$2\"" sh $fifo $received ?
defer reader.cancel(kill_after: 100ms)
let result = invoke(ctx, ["status=none", f"of={fifo}", "bs=3"], b"payload")?
assert result.status == 0, result.stderr
assert (wait reader?).exited_with(0)
assert received.read_bytes()? == b"payload"
```

- `invoke` runs the frozen candidate `core/dd.xsh` with stdin `b"payload"`. For `of=fifo`,
  `dd`'s `plain_copy` calls `unix.open_fd(dest, write: true, nonblock: false)` and then
  `unix.write_fd`.
- Candidate `unix.open_fd` mapped `write: true` to `open(..., O_RDWR | O_NONBLOCK?)`
  (`apps/bxsh/src/evaluator.blood`, same access mode as the reference Rust
  `src/modules/unix/tty.rs::open_fd`, which uses `OFlags::RDWR`). On a FIFO, `open(O_RDWR)`
  returns immediately even with no reader; a blocking `open(O_WRONLY)` is the call that
  waits for a reader (GNU dd's output open).
- Under load the candidate `dd` (≈17 ms total: startup + write + exit) wins the race against
  the freshly spawned `sh` → `cat` reader. `dd` writes the 7 bytes into its own `O_RDWR`
  descriptor and exits 0, discarding the self-buffered FIFO data when the last writer closes.
  The reader then blocks forever in `open(O_RDONLY)` because no writer exists, so
  `wait reader?` never returns and the row runs to the 300 s frontier watchdog.

### Reproduction and negative controls

All artifacts under the lane scratch `.work/tmp/` (disposable).

- **Concurrent exact-id load** (`.work/tmp/test-dd-fifo-flake/repro.py`, 6 workers each
  looping up to 20× `xsht test --exact-id core/tests/test-dd.xsh::test_dd_streams_output_records_to_a_fifo`
  with a 12 s per-run watchdog, cwd `.work/xsh-ref`):
  - pre-fix main binaries (`<MAIN>/.work/chain/out`, `xsh` `c9665beb…`, `xsht` `d0e78ff2…`):
    **18 ok, 6 hang** (`.work/tmp/repro1/out/r1-w*.log`, first hang per worker).
  - captured tree `.work/tmp/repro1/out/r1-ps.txt`: `xsht test` alive and one
    `sh -c cat < "$1" > "$2" …` reader alive per hung run, no `xsh core/dd.xsh` process left.
  - reference `xsht` (`8e283d2b…`), same 6×6 load: **36 ok, 0 hang**
    (`.work/tmp/repro-ref/out`). `dd of=/dev/null bs=3` took 17.2 ms average on the candidate
    `xsh` vs 29.1 ms on reference `xsh` (5 runs each), so candidate `dd` more often finishes
    before the reader's open; the race is in the frozen test, hidden by reference timing.
  - reference `xsht` with a PATH `sh` shim that sleeps 0.2 s before `exec /bin/sh`:
    **hangs past 12 s**. Proves the test only passes when the reader opens first.
- **Blocked reader is in `open(2)`**: probe with a FIFO and no writer, child
  `/bin/sh -c 'sleep 0.2; cat < "$1" > "$2"'` sampled with `sample 1`:
  `.work/tmp/test-dd-fifo-flake/probe2/sample-*.txt` shows `open` → `__open` in
  `libsystem_kernel.dylib`.
- **Delayed-reader probe** (reader `sh -c 'sleep 0.3; cat < "$1" > "$2"'` spawned before `dd
  of=fifo`):
  - pre-fix main `xsh` (`c9665beb…`): `dd rc=0 dt=0.028s`, reader still blocked in `open`
    after 0.6 s, `received` missing (`.work/tmp/test-dd-fifo-flake` inline probe output).
  - post-fix lane `xsh` (`9641ec47…`): `dd rc=0 dt=0.33s` (waited for the 0.3 s reader
    delay), reader rc 0, `received=b'payload'`.

## Fix

`apps/bxsh/src/evaluator.blood`:

- `xa_path_is_fifo(path)`: follows the path with the existing `xa_read_stat` and tests
  `S_IFMT == S_IFIFO`.
- `unix.open_fd`: after building `oflags` from `write`, `nonblock` and `flags`, when `write`
  is true, the effective flags do not have `O_NONBLOCK` (including an explicit
  `flags: ["nonblock"]`), and the path is a FIFO, clear the access-mode bits and set
  `O_WRONLY`. The open then blocks until a reader opens, matching `open(2)`/GNU dd writer
  semantics. Nonblocking opens (default `nonblock: true`) and non-FIFO paths keep `O_RDWR`
  as before (reference parity for e.g. `test-uu-rm` / `unix_process` FIFO gate tests).

`apps/bxsh/tests/frontier_unix_path_tests.blood`: new test
`frontier_unix_path_open_fd_blocking_fifo_write_waits_for_reader` (embedded xsh test
`fup_open_fd_blocking_fifo_write_waits`):

- spawns a reader that sleeps 200 ms, writes a `ready` marker, then `cat < fifo > received`;
- calls `unix.open_fd(fifo, write: true, nonblock: false)`; asserts the marker already
  exists once the open returns, `fd_info(fd).access == "write"`, and the payload arrives;
- asserts a nonblocking FIFO write open still reports `read_write`, and a blocking write
  open of a regular file still reports `read_write`.
- Negative control with the extracted xsh test on pre-fix main `xsht`: `FAILED: fs-read: …/started:
  No such file or directory` (open returned before the reader started); post-fix: `ok`,
  1 passed.

## Verification

Candidate binaries (worktree `.work/chain/out`, sha256):
`xsh` `9641ec4765f665261fa7deb2765d8e4a9874ff7a6d5278fc8fcc122643aa0f15` (4,877,872 B),
`xsht` `1702ba3653bf433f5eb34a7e284db00e3284e8fa047fc2c982def1426ccdcc02` (5,655,793 B).
Pre-fix main binaries: `xsh` `c9665beb…`, `xsht` `d0e78ff2…`. Reference:
`xsh` `8e73634a…`, `xsht` `8e283d2b…`.

- **Solo exact id 20×** (`xsht test --exact-id …` cwd `.work/xsh-ref`): 20 ok, 0 fail
  (`.work/tmp/verify/solo.log`).
- **Parallel load 8×20** (same `repro.py`, 8 workers × 20 iterations, 15 s watchdog):
  **160 ok, 0 fail, 0 hang** (`.work/tmp/verify/parallel/out/post-w*.log`). Pre-fix 6×20:
  18 ok / 6 hang.
- **Check** (`stage4 --db …-check --json check`, uncached): `ok: true`, `diagnostics: []`
  (`.work/tmp/verify/check.json`).
- **`test bxsh`** (`stage4 --db …-test --json test bxsh`, uncached): picked 431, executed
  431, passed 431, failed 0, ok true (`.work/tmp/verify/test-bxsh.json`), including the new
  FIFO regression test.
- **Oracles** (run from `<MAIN>`, candidate dir worktree `.work/chain/out`, `--sanitize-receipts`):
  s1 7/7 match, x12a 2/2 match, argv 12/12 match, `problems: []` each
  (`.work/tmp/verify/ov-*.out`).
- **Targeted frontier, `core/tests/test-dd.xsh`** (`--baseline
  apps/bxsh/compat/frontier/baseline.json`, `--timeout 300 --memory-mb 8192`):
  - `--jobs 1`: 45 tests, matched 40, protected `in_scope 40 == matched 40`,
    `regressed: []`, `problems: []`, elapsed 3.627 s; target row
    `passed`/`passed`/`match`. (Current `baseline.json` protects 40 ids in this file, not 39.)
  - `--jobs 4` run a: matched 40, protected 40/40, `regressed: []`, `problems: []`,
    elapsed 0.970 s; target row `match`.
  - `--jobs 4` run b: matched 40, protected 40/40, `regressed: []`, `problems: []`,
    elapsed 0.992 s; target row `match`.
  The 5 differing rows are non-protected pre-existing differences (3
  `outcome/passed-to-failed`, 1 `outcome/skipped-to-failed`, 1 `host-blocked/failed`) and are
  outside the baseline's protected set.
- **Extra control for the changed open path** (only other blocking FIFO write-open caller
  in frozen source is `tests/xsh/stdlib/unix_process.xsh`): targeted frontier on
  `tests/xsh/stdlib/unix_process.xsh` + `tests/xsh/stdlib/tty_prims.xsh` (`--jobs 4
  --timeout 120 --memory-mb 4096 --baseline …`): 52 reference tests, matched 29, protected
  `in_scope 29 == matched 29`, `regressed: []`, `problems: []`, elapsed 1.256 s.

## Gaps / notes

- Candidate `unix.open_fd(write: true, nonblock: false)` on a FIFO now yields a write-only
  descriptor (`fd_info.access == "write"`) and blocks for a reader; reference Rust `xsh`
  opens `O_RDWR` and returns at once. This is the intentional deviation that makes the
  protected test deterministic; nonblocking and non-FIFO opens keep reference behavior.
- No full-baseline frontier gate or strict-v2 sweep was run in this lane (captain owns the
  pair); the targeted file runs and the `unix_process`/`tty_prims` control are recorded above.
- Linux/musl not built or qualified in this campaign pass.
