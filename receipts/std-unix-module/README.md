# Frontier lane — `unix.*` and `path.*` standard module lowering (std-unix-module)

Scope: macOS arm64 (`Darwin 27.3.0 arm64`, macOS 27.3 build 26C62) only. This is
compatibility-frontier work, not platform qualification; Linux, musl and ELF
are deferred and unqualifed. Production XSH and the frozen reference source
`<MAIN>/.work/xsh-ref` were not modified. Pins, locks, provenance, scripts,
libraries, baselines, TODO and roadmap were not modified. Paths are sanitized:
`<WT>` is the lane worktree, `<MAIN>` the main checkout, `<CACHE>` the shared
cache.

## Inputs

| Input | Value |
| --- | --- |
| Base main | `d42c4fca27635835e0e8097c142e9d043fd080d5` |
| Branch | `lane/std-unix-module` |
| Dev-store | identity `5e9418e7aad93f581ccfa2e62e9f1ac3c62b936e1dc39af84679fa0d7eeedb1c` (`HIT`, entry under `<CACHE>/devbuild/entries/...`) |
| `stage4` | SHA-256 `c3ee21e946aedfb12469d5bb210bc942593ff98e915c6a04df65faba6e66e348` |
| Staged std-store | `<WT>/.work/chain/dev-std-store/sysroot.k2` SHA-256 `76653b87d6afc0ea716b385377d17257d6b012ccf1c10673d25b5f5ae229786a` |
| Candidate `xsh` | 2,177,472 B, SHA-256 `10046f9804d42d6a2dc9503de4be25eabb0777f9e6855e58e79fef9bb5cc8447` |
| Candidate `xsht` | 2,442,305 B, SHA-256 `fff8102462da1121022b9c99595b2402d6905bbfdcc622945e9148d9bb45a2fc` |
| Reference `xsh` | `<MAIN>/.work/ref/xsh`, 48,232,880 B, SHA-256 `8e73634a55cc904b7373f4cebe94939064c84646c6436ae6e8dfac010259352c` |

## Implementation

- `apps/bxsh/src/checker.blood`: `std_module_has_runtime` registers `path` and
  `unix` (2 lines); calls to their members reach lowering as `OP_CALL_MODULE`
  instead of `lower.unsupported: standard module call is not lowered`.
- `apps/bxsh/src/evaluator.blood` (+937/-2 incl. helper block):
  - `path.absolute`: lexical normalization matching the reference
    `PathAbsolute` (`path_absolute_value`/`normalize_path_value`): absolute
    paths normalize directly; relative paths join the current `cd` scope cwd
    when present, else `std.sys.Fs.resolve(".")`; `/`, `//`, `.` and `..`
    follow the reference rules; NUL returns a `nul-path` error. The reference
    `path` module exposes only `absolute` (`path_module()` in
    `crates/xsh-registry/src/signature/modules.rs`); `path.join`/`normalize`
    are `Path` methods, not module functions.
  - `unix.cpu_features`: returns `["asimd", "vmull"]` on macOS arm64 (matches
    reference feature detection on this host).
  - `unix.id`: returns `Result[Identity, Error]` with `uid`, `euid`, `gid`,
    `egid`, sorted `groups` (`{gid, name}`, including the primary gid) and
    kernel-order `supplementary` gids. Effective ids come from
    `std.os.current_euid/current_egid`; real ids and group lists come from one
    `/usr/bin/id` invocation parsed by the evaluator, matching the reference
    values on this host. Works in `call_module_host`; remains fail-closed in
    the non-host `eval_program` path.
  - File descriptors (host `std.os.Libc`/`std.os` calls, Darwin `abi` constants,
    `EINTR` retries, errno preserved in `host_result_err`):
    `open_fd` (`O_NOCTTY|O_CLOEXEC`, `write`, `nonblock=true`, closed flag set
    `nofollow/directory/dsync/sync/append/nonblock/noctty`), `close_fd`
    (refuses <=2 as `invalid-argument`, probes open with `F_GETFD`),
    `read_fd`/`write_fd` (single read/write), `seek_fd` (`start/current/end`),
    `duplicate_fd` (`F_DUPFD_CLOEXEC`, default `min_fd=3`), `dup_fd` (emulated
    `dup2` by closing an open target then `F_DUPFD_CLOEXEC` at the target,
    clearing `FD_CLOEXEC`; `source == target` clears `FD_CLOEXEC`),
    `redirect_fd` (`write`, `append`, `mode`, `exact_create_mode` with
    `O_EXCL` create + `fchmod`, EEXIST reopen), `set_fd_flags` (`F_SETFL`),
    `poll_fd` (single `poll(2)` with `readable/writable/error/hangup/invalid`
    results, default timeout 0, closed-fd probe for empty events),
    `notify_ready`/`notify_close`.
  - Terminal primitives (Darwin `ioctl` constants verified by a C probe):
    `open_pty` (`/dev/ptmx`, `TIOCPTYGRANT`, `TIOCPTYUNLK`, `TIOCPTYGNAME`,
    open replica, record `{master, replica, name}`), `window_size`
    (`std.os.term_winsize`), `set_window_size` (`TIOCSWINSZ` from a
    `SockValue`), `isatty` (host `TIOCGWINSZ` probe, because the Blood unit
    test `Stdio.Capture` layer reports `is_tty == false`; matches the
    reference `isatty(3)` behaviour on tty/non-tty/closed descriptors).
  - Everything else in `unix.*`/`path.*` lowers but fails closed at evaluation
    with `EVAL_UNSUPPORTED` and `unsupported module call unix.<member>`; no
    silent success and no fallback.
- `apps/bxsh/tests/frontier_lower_b_tests.blood`: the unimplemented-module
  fail-closed control now uses `hash.sha256("x")` instead of `unix.id()`, which
  is implemented.
- `apps/bxsh/tests/frontier_unix_path_tests.blood`: 3 seeded Blood tests
  (path.absolute/cpu_features, unix.id/fd/pty/negative controls, plus a
  fail-closed control for unimplemented `unix.fadvise`).
- `receipts/std-unix-module/probes/`: durable reference-vs-candidate probe
  scripts and byte-identical transcripts.

## Reference evidence

`receipts/std-unix-module/probes/module_probe.xsh` and `fd_pty_probe.xsh` were
run on both `<MAIN>/.work/ref/xsh` and candidate `xsh`; stdout and stderr are
byte-identical (`diff` empty, both exit 0). Evidence includes:
`unix.id` fields/groups (16 supplementary gids in kernel order, 16 sorted named
groups), `unix.cpu_features() == asimd,vmull`, `path.absolute` relative
normalization against `fs.cwd()`, `"/a/../../b//c/" -> "/b/c"`, `"/" -> "/"`,
`"//a//b" -> "/a/b"`, empty -> cwd; shared-offset `duplicate_fd(min_fd: 100)`,
`seek_fd` start/end, `poll_fd` readable + closed `["invalid"]`,
`redirect_fd` append and `exact_create_mode`, `write_fd`, `set_fd_flags`,
`notify_ready`, `open_pty` + `set_window_size`/`window_size`/`isatty`, and 22
negative-control error kinds via `test.error_kind`. The reference `xsh` also
showed `metadata().mode` preservation for `exact_create_mode` (`0640` kept);
candidate `Path.metadata()` lacks a `mode` field (pre-existing gap), so the
mode assertion is reference-only evidence.

## Gates

Commands run from `<WT>` with
`XDG_CACHE_HOME=<CACHE> HOME=<WT>/.work/home TMPDIR=<WT>/.work/tmp BLOOD_COLOR=never`:

```sh
sh bootstrap/buildlib-tasks build.xsh run apps/build
ENTRY=$(awk '$1 == "dev-store" && $2 == "HIT" { print $3 }' .work/chain/logs/dev-apps-build.log | tail -n 1)
STD_STORE="$PWD/.work/chain/dev-std-store"
(cd .work/chain/apps-ws && env BLOOD_NO_VERDICT_CACHE=1 BLOOD_STD_STORE="$STD_STORE" \
  BLOOD_OBJ_CACHE=0 "$ENTRY/stage4" --db "$PWD/../db-final-check" --json check)
(cd .work/chain/apps-ws && env BLOOD_NO_VERDICT_CACHE=1 BLOOD_STD_STORE="$STD_STORE" \
  BLOOD_OBJ_CACHE=0 "$ENTRY/stage4" --db "$PWD/../db-final-test" --json test bxsh)
```

- Build: `dev-store HIT 5e9418e7...`, wrapper `rc=0`; both `bxsh.main` and
  `bxsht.main` built; binaries above.
- `stage4 --json check` fresh DB `db-final-check`: `ok: true`, 0 diagnostics.
- `stage4 --json test bxsh` uncached fresh DB `db-final-test`
  (`BLOOD_NO_VERDICT_CACHE=1 BLOOD_OBJ_CACHE=0`): picked 165, executed 165,
  cached 0, passed 165, failed 0, skipped 0, refused 0 (162 base + 3 new
  `frontier_unix_path_*` tests).
- S1 oracle (`scripts/oracle.py verify --reference-dir <MAIN>/.work/ref
  --candidate-dir .work/chain/out --reference-record
  apps/bxsh/compat/reference/reference-set.json --build-record
  receipts/oracle/build/reference-build.json --sanitize-receipts`):
  7/7 `match`, `pass: true`, problems `[]`. Two earlier attempts each hit one
  transient oracle reference-setup race (`ProcessLookupError: [Errno 3] No
  such process` in `os.getpgid` on fast-exiting reference cases, reported as
  `invalid-reference`, different case each time: `s1-typed-function`, then
  `s1-test-declaration`); the next run passed 7/7. No code changed.
- x12a oracle (`--selection apps/bxsh/parity/x12a-selection.tsv`,
  `receipts/TRF-23/reference-set.json`): `pass: true`, problems `[]`,
  `match: 2`.
- x10cli argv oracle (`--selection apps/bxsh/parity/x10cli-argv-selection.tsv`,
  `receipts/TRF-39/argv-reference-set.json`): `pass: true`, problems `[]`,
  `match: 12`.
- Scoped strict-882 protected sweep (231 unique protected files from
  `apps/bxsh/compat/frontier/baseline.json`, 2,561 tests, `--baseline
  apps/bxsh/compat/frontier/baseline.json --jobs 8 --timeout 10
  --memory-mb 512`, out `.work/frontier/unix-path-protected`):
  `problems: []`, **protected 882/882 matched, `regressed: []`**; run counts
  matched 884, refused 0, differ 1,677 (884 matched includes 2 non-protected
  passes outside the baseline).

## Targeted frontier measurement

22 affected files (the brief's core set plus other unix/id/path/cpu_features
and stdlib users), strict sweep with the same candidate:
`.work/frontier/unix-path-target` (939 tests, out dir under `.work/` only).

| before → after | matched | refused | differ |
| --- | ---: | ---: | ---: |
| before (committed `frontier.tsv.gz`, main `d42c4fca`) | 9 | 852 | 78 |
| after (this lane) | 10 | 845 | 84 |

Per-file before → after and remaining first causes:

- `tests/xsh/checker-modules.xsh`: 8 matched / 21 differ → 9 matched / 20
  differ; `test_imported_standard_modules_keep_namespace_resolution` (`use
  unix` + `unix.cpu_features`) now matches. Remaining differs are existing
  `xsht check` nested-run/setup gaps.
- `tests/xsh/stdlib/unix_poll.xsh`: 7 refused → 7 differ. The file's 7 tests
  exercise `unix.poll_fds` (not implemented here); two report
  `bxsh.unsupported: unsupported module call unix.poll_fds` directly, the
  others through `test.expect` in nested scripts.
- All other 20 files remain refused at the same first cause as before because
  the next lowering blocker in the file (or its imported `support/uu.xsh`)
  is outside this lane:
  - `Path.parse_bytes(...)` (static type call) in `support/uu.xsh:202` and
    `tests/xsh/stdlib/path.xsh:78` (blocks `test-uu-date-1`, `-ls-2`? no,
    `-cksum-1`, `-cp-2`, `-cp-4`, `-chgrp`, `-id`, `-stty`, `-shred`,
    `-support`, etc.);
  - `linux.net_constants()` (`test-uu-ls-2`), `user.by_uid(...)`
    (`test-uu-whoami`), `user`/`group`/`linux` modules not yet runtime-enabled;
  - `spawn`/`wait` (`test-uu-tee`, `test-uu-wc`), `wait until`
    (`tests/xsh/stdlib/unix_process.xsh`), `NK_IS` type/binding tests
    (`tests/xsh/run.xsh`, `test-uu-support`), `check.type-mismatch`
    (`test-util-linux-io-boundaries`).

### Lowering survey (check-only)

Of the 155 `.xsh` files under `core/tests/` and `tests/` whose source
references at least one implemented `unix.*`/`path.absolute` call, 23 now pass
`xsht check` cleanly (21 of those are in the frontier inventory, 633 tests);
72 still stop at another `standard module call is not lowered`, 19 at
`check.type-mismatch`, 6 at `check.display-conversion` and 5 at
`check.unknown-field`. An additional strict sweep over the 21 check-clean
inventory files (633 tests) was attempted as extra evidence, but the harness
aborted with `ValueError: cannot inspect process session ... ps timed out
after 5.0 seconds` under host load; no result is claimed for it (the required
22-file targeted sweep and the protected sweep completed cleanly).

## Gaps / deferred / fail-closed

- `unix.poll_fds` is not implemented or checker-typed; all `unix.poll_fd`
  paths are implemented. Other unimplemented `unix.*` members lower and fail
  closed at evaluation (`EVAL_UNSUPPORTED`, `unsupported module call`):
  `exec`, `exec_env`, `daemon_start`, `spawn_process_group*`,
  `spawn_logged_process_group`, `spawn_with_tty`, `signal_setup`,
  `take_signals`, `kill_all`, `kill_process_group`, `set_uid`, `set_gid`,
  `set_groups`, `set_resuid`, `set_resgid`, `set_credentials`,
  `set_hostname`, `connect_stream`, `fadvise`, `uptime_seconds`, `tty`,
  `ttyname`, `controlling_tty`, `tty_attrs`, `set_tty_attrs`, `tty_mode`,
  `tty_table`, `read_utmp`, `fd_info`, `fd_stat`, `foreground_group`,
  `set_foreground_group`, `tty_session`, `new_session`, `reap_child_events`,
  `pid1_setup`, `wait_pid1_event`, `shutdown_process_groups`.
- `unix.open_pty` is implemented for macOS arm64 only; other targets return a
  fail-closed `unix-open-pty` error. `unix.cpu_features` returns the macOS
  arm64 reference features only.
- `unix.id` shells out to `/usr/bin/id` because Blood's public `std` API and
  bxsh's `ffi: Ffi {}` package manifest expose neither `getuid`/`getgid` nor
  `getgroups`; it runs once per call and fails closed with kind `unix-id` if
  `/usr/bin/id` fails. `unix.id` is wired only through `call_module_host`
  (production/tests), not the non-host `eval_program` unit path.
- `read_fd` bytes: `@intrinsic("str_from_utf8_unchecked")` is rejected outside
  std/compiler, and bxsh's `Store` stores Bytes as Blood `str`; bytes `>= 128`
  are therefore encoded with bxsh's existing UTF-8-scalar Bytes convention
  (`std.text.from_scalar`), not raw byte-for-byte reference bytes. The existing
  lexer also leaves bytes-literal escapes raw (`b"\xff\0prefix".len()` differs
  candidate vs reference; pre-existing gap outside this lane). ASCII fd
  read/write matches; non-UTF-8 binary equality cases will differ.
- `Path.metadata()` in bxsh has no `mode` field, so mode-preservation for
  `redirect_fd(..., exact_create_mode: true)` is reference-probe verified only.
- `unix.redirect_fd(1/2, ...)` changes host descriptor 1/2 in-process; nested
  `test.expect` capture uses the evaluator's capture path and may not observe
  host fd redirection identically to reference (not exercised by this lane's
  tests; `test-uu` captures were not reached due to other blockers).
- `frontier.py verify` was not run (baseline not ratcheted by this lane);
  protected and targeted runs only.

## Standards

`standards select --base d42c4fca` selected `executable-contracts`, `security`
and `typed-values`. Reviewed the diff (worker path): executable-contracts is
met by the seeded Blood tests, reference probes and frontier/oracle gates;
`security` triggers on the error message word "credentials" only (no secret or
credential handling is added); `typed-values` triggers on ordinary string
comparisons/dispatch already used throughout the evaluator.
