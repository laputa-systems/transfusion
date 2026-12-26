# Tier A std module runtime lane (runtime-std)

Scope: **macOS arm64 (`aarch64-apple-darwin`) only**, dev build from the verified shared
compiler store. Production XSH and the frozen reference source
`<MAIN>/.work/xsh-ref` (pinned target `6aa5a740ab1fb218bad6ec161c96edbfda9d99c8`)
were not modified. No BPOZ source or harness was copied. Linux, musl and ELF are
unqualified and deferred.

`<WT>` is this lane worktree, `<MAIN>` the main checkout, `<CACHE>` the shared cache.

## Inputs / branch

| Input | Value |
| --- | --- |
| Base main (lane start) | `d4b4350b88be40b679c6612c40ec6b43e6589bb7` |
| Merged main | `af65d8e94d1827d16ebc0b9227c034acce104e3f` (`fix(bxsh): resolve module aliases before same-module functions`), merged in `0022b499` (auto-merge in `apps/bxsh/src/checker.blood`, kept main's `Checker.name_is_unbound` and the lane's `std_method_result` edits) |
| Implementation commit | `668c9052` (`feat(bxsh): implement Tier A std module runtimes and methods`) |
| Branch | `lane/tier-a-std` |
| Compiler identity | `5e9418e7aad93f581ccfa2e62e9f1ac3c62b936e1dc39af84679fa0d7eeedb1c` (`dev-store HIT`) |
| Shared dev-store entry | `<CACHE>/devbuild/entries/5e9418e7aad93f581ccfa2e62e9f1ac3c62b936e1dc39af84679fa0d7eeedb1c` |
| `stage4` SHA-256 | `c3ee21e946aedfb12469d5bb210bc942593ff98e915c6a04df65faba6e66e348` (45,679,059 B) |
| Built `xsh` (merged tree) | 2,989,120 B, SHA-256 `e26a0d1d58b74c14056d096f90c366b023745dd3598b1fc831df4131fb65e698` |
| Built `xsht` (merged tree) | 3,568,305 B, SHA-256 `956daf225f1d8db6e4ca8899ef9a9ba20486337d0a039629d06288c2bb0c43e6` |
| Host | macOS arm64 (Darwin/arm64) |
| Frontier baseline | `apps/bxsh/compat/frontier/baseline.json` (strict-v1, protected **882** over **231** files) |

Build recipe from `<WT>` (shared cache, no implicit downloads):

```sh
export XDG_CACHE_HOME=<MAIN>/.work/cache
export HOME="$PWD/.work/home" TMPDIR="$PWD/.work/tmp" BLOOD_COLOR=never
sh bootstrap/buildlib-tasks build.xsh run apps/build
```

## Files changed

- `apps/bxsh/src/evaluator.blood`: runtime implementations and dispatch for the families below.
- `apps/bxsh/src/checker.blood`: `Path.kind -> Result[Option[Str], Error]`, `Path.copy -> Result[Unit, Error]`.
- `apps/bxsh/src/core.blood`, `apps/bxsh/src/loader.blood`: `Program.entry_operand`, set by `load_program`.
- `apps/bxsh/tests/runtime_std_tests.blood` (new, 5 tests): seeded known-answer tests for every
  implemented family, host/fs/xattr/mkfifo/copy_tree behavior, and fail-closed negative controls
  (`process.threads`, `time.clock_resolution` still `bxsh.unsupported`).
- `apps/bxsh/tests/frontier_std_module_more_tests.blood`: the existing negative control used
  `fs.xattr_list`, which is now implemented; it asserts `fs.watch` stays
  `bxsh.unsupported: unsupported module call fs.watch`.

## Implemented runtimes and methods

Reference authority is `<MAIN>/.work/xsh-ref/src/modules/{fs.rs,fs/prims.rs,fs/xattr.rs,fs/control.rs,time.rs,json.rs,process.rs,bytes.rs}`,
`src/runtime/eval/lowered_run.rs`, `src/runtime/eval/lowered_run/{module_fs,module_process,module_host}.rs`,
and `crates/xsh-registry/src/signature/{modules,methods}.rs`, all at the pinned target.

- `fs.mkfifo(path, mode)`: validates `mode` 0..=4095 and NUL in paths; creates the FIFO via
  `/usr/bin/mkfifo -m <octal>`; maps existing path to errno 17, missing parent to errno 2, else 1;
  error kind `fs-mkfifo` (reference `mkfifo_path`/`macos_mknod`).
- `fs.xattr_set/get/list/remove`: `/usr/bin/xattr [-s]` boundary; hex payloads (`-w -x`), sorted
  `xattr_list`, empty values, `mode` default `upsert` with `create` (EEXIST 17) and `replace`
  (ENODATA 93); `follow_symlinks` defaults true (`-s` for false); error kinds `fs-xattr-*` and
  `fs-stat` path errors (reference `fs/xattr.rs`).
- `fs.copy_tree(source, dest, parents=true, overwrite=false, follow_symlinks=false)`:
  `FsCopyTreeResult { files, dirs, symlinks }`; directory/file/symlink recursion in sorted name
  order, dir/file modes preserved, symlink targets recreated, destination symlink/file rejection,
  `parents` creation, `overwrite` and existing destination directory merge semantics mirror
  `copy_tree`/`copy_tree_inner`/`copy_regular_file`/`copy_symlink` in `fs.rs`.
- `fs.dev_major/dev_minor/makedev`: BSD 8/24-bit major/minor math (raw 32-bit device truncated to
  signed 64-bit like the reference: `makedev(255, 16777215) == -1`, `dev_major(-1) == 255`,
  `dev_minor(-1) == 16777215`).
- `fs.sync_path(path, mode="all")`: rejects modes outside `all|data|filesystem` with `fs-sync-path`;
  opens `O_RDONLY|O_NONBLOCK`, retries `O_WRONLY|O_NONBLOCK` on EACCES; `all` uses
  `std.os.sync` (fsync/F_FULLFSYNC on Darwin), `data`/`filesystem` return ENOTSUP 45 as the macOS
  reference does (Linux-only `fdatasync`/`syncfs`).
- `bytes.write_at(path, offset, data, create=false, regular=false)` and
  `bytes.resize(path, size, create=false, exclusive=false, regular=false)`: negative offset/size
  and `exclusive` without `create` rejected (`bytes-write-at`/`bytes-resize`), `O_NOFOLLOW` opens
  via `std.sys.OpenHow`, post-open `stat_fd` regular-file guard, `write_at` returns bytes written,
  `resize` uses `ftruncate` (reference `bytes.rs`).
- `Path.kind(follow_symlinks=false)`: `Result[Option[Str], Error]`; lstat/stat modes mapped to
  `file|dir|symlink|fifo|char|block|socket|other`; ENOENT/ENOTDIR -> `Ok(null)`; other errors
  `fs-stat`; checker typing added.
- `Path.copy(to:, overwrite=false)`: `Result[Unit, Error]`; lstat source regular file only,
  destination symlink refused, existing destination refused without `overwrite`, created with
  source mode & 0o777, error kind `fs-copy` with `source -> dest: ...` prefix; checker typing added.
- `Str.byte_len()`, `Bytes.decode_lossy()` (UTF-8 replacement matching Rust `from_utf8_lossy`
  byte-for-byte on probes), `Bytes.slice(offset, length)` named-argument fix (was `start`).
- `json.set(value, path, replacement)` and `json.remove(value, path)`: path is a list of `Str`/`Int`
  segments; non-list paths, non-Str/Int segments, negative indices, out-of-bounds list indices,
  missing leaf/intermediate keys, and non-object/non-list intermediates return `json-path` with
  the exact reference messages; copy-on-write map/list rebuild; empty path returns the replacement
  (`set`) or `null` (`remove`); JSON-incompatible input/replacement returns
  `CodecError.UnsupportedValue`.
- `time.format(epoch_ns, format, utc=false)`, `time.format_ms`, `time.to_calendar`,
  `time.to_calendar_ms`, `time.from_calendar(..., utc, normalize)`, `time.duration_compact`:
  process-backed local timezone via `/bin/date -r <secs> +%z:%Z` and `date -j -f` for
  `from_calendar` local conversion; UTC civil arithmetic for `to_calendar`/`format`; format
  directive handling for flags (`- _ 0 ^ # +`), widths, `%E/%O`, `%N` widths, `%s`, `%q`,
  `%z/%:z/%::z/%:::z`, `%Z`, `%k/%l/%P`, ISO `%V/%G/%g`, invalid directives passed through
  literally, and 65536 output/width limits with `time-format` errors; `from_calendar` rejects
  year < 1900, impossible dates/times and out-of-range nanosecond timestamps with `time-calendar`.
- `process.script_path()`: returns the entry operand recorded by `load_program`
  (`Program.entry_operand` propagated to `Machine.script_operand`, nested runners record their
  temp script path); errors `script-path` `"this process was not started from a script"` when no
  entry script exists (e.g. `load_source` programs).
- `process.list()`: snapshots `/bin/ps -axwwo user=,pid=,ppid=,pgid=,uid=,stat=,etime=,command=`
  into `ProcessEntry` records (`pid`, `parent_pid`, `command` basename of `argv0`, `argv`, `argv0`,
  `user`, `uid`, `status` first stat character, ISO-8601 UTC `start_time`, `start_time_ms`,
  `runtime_seconds`; optional tick/rss/vsz/pgrp/session/tty/nice/priority/thread_count fields are
  `None` as in the macOS reference). Shared key/none templates keep live-value count below the
  65536 limit; returns `Result[List, Error]`.
- `process.wait_timeout(handles, timeout)`: polls WNOHANG over live process handles every 5ms and
  returns `Ok(null)` at the deadline (including 0ms), or `Ok({index, pid, status})` for the first
  exited/signaled handle, marking it consumed; enforces per-handle deadlines; error kinds `unknown`
  for dead handles/empty/mistyped lists.
- `time.measure(command, quiet=false)`: spawns with the Command plan (quiet routes unredirected
  stdout/stderr to `Stream.Null`, preserving explicit redirections); no-timeout plans reap with
  `std.perf.wait4_rusage` and report real `user_ns`/`system_ns`; timeout plans poll and report
  `status`/`wall_ns`/`duration_ms` with `user_ns`/`system_ns` 0. Returns `Result[MeasureRecord,
  Error]` and maps timeout to kind `timeout`, message `process timed out`.

`regex.find_bytes`/`regex.captures_bytes` were already working on the base main (`0a18af1c`);
probes against the reference binary match and the lane did not change them.

## Reference evidence

Probes (`<MAIN>/.work/ref/xsh` versus `<WT>/.work/chain/out/xsh`, sanitized outputs):

- `time.format` matrix (34 cases: `%F/%T/%D/%r/%c/%+`, `%q`, `%j`, `%U/%W/%V/%G/%g/%u/%w`,
  names and `%p/%P`, `%C/%y/%e/%k/%l/%s`, `%z/%:z/%::z/%:::z/%Z`, `%3N/%9N/%12N`,
  `%_d/%-m/%0e/%^a/%#p`, `%E%O`, `%n%t%%`, `%!x`, `%65536Y`, `%1200Y`, negative epochs,
  nanosecond fractions, durations and calendar round trips) is identical on both binaries.
- DST/timezone probe with `TZ=EST5EDT,M3.2.0,M11.1.0`: `time.from_calendar(2024,7,1,12)` ->
  `12:00 -0400` and `to_calendar` `offset_seconds == -14400`; winter `-0500`; spring-forward
  `from_calendar(2024,3,10,2,30)` errors unless `normalize: true`; identical.
- `from_calendar` year boundaries: years 0..1899 `invalid calendar date`, 1900
  `-2208988800000000000`, 2500/9999 `timestamp out of nanosecond range`; identical.
- `json` path error messages: 13 of 14 messages identical (`path segments must be Str or Int,
  found Float`, `path list indexes must be non-negative`, `list index 2 out of bounds`,
  `missing object key ...`, `missing intermediate object key ...`, `expected object at key ...,
  found ...`, `expected list at index ..., found ...`); the remaining unsupported-value message
  differs (see Gaps).
- `fs.dev_major/dev_minor/makedev`: `makedev(3,5)==50331653`, `dev_major(16777221)==1`,
  `dev_minor(16777221)==5`, `makedev(255,16777215)==-1`, `dev_major(-1)==255`,
  `dev_minor(-1)==16777215`; identical.
- `fs.mkfifo`, `Path.kind`, `Path.copy`, `fs.copy_tree`, `fs.xattr_*`, `fs.sync_path` (including
  FIFO `all=ok`, `data=errno 45`), `process.list` (`pid`, `parent_pid`, `command`, `argv0`, `argv`,
  `user`, `uid`, `status`, 20-char `start_time`, `start_time_ms>0`, `runtime_seconds>=0`,
  `process.list()? |> any .pid == me`), `process.script_path` (script path, missing-script error),
  `process.wait_timeout`, `time.measure` (status/wall/user/sys nanoseconds for non-timed plans),
  `regex.find_bytes`/`captures_bytes` probes match the reference behavior.

## Gates (merged `af65d8e9` tree)

| Gate | Result |
| --- | --- |
| `dev-apps-build` | `dev-store HIT 5e9418e7...`, `bxsh.main` and `bxsht.main` `ok: true`, `diagnostics: []` (81 s) |
| `stage4 --json check` (fresh DB `db-check-merged`) | `ok: true`, 0 diagnostics |
| `stage4 --json test bxsh` uncached (fresh DB `db-test-merged`) | picked **285**, executed 285, cached 0, passed **285**, failed 0, skipped 0, refused 0 |
| S1 oracle (`scripts/oracle.py verify`, sanitized) | `pass: true`, problems `[]`, verdicts `{"match": 7}` (`receipts/runtime-std/verify-s1.json`) |
| x12a parity (`apps/bxsh/parity/x12a-selection.tsv`) | `pass: true`, problems `[]`, verdicts `{"match": 2}` (`receipts/runtime-std/verify-x12a.json`) |
| x10cli argv parity (`apps/bxsh/parity/x10cli-argv-selection.tsv`) | `pass: true`, problems `[]`, verdicts `{"match": 12}` (`receipts/runtime-std/verify-argv.json`) |
| Protected strict-v2 sweep (`--baseline apps/bxsh/compat/frontier/baseline.json --jobs 4 --timeout 10 --memory-mb 512`, 231 files / 2,561 tests, elapsed 188.9 s) | `problems: []`, refused 0, matched 1,264 (1,244 passed + 20 skipped), differ 1,297, timeouts excluded 17; **protected: count 882, matched 882, regressed `[]`** (`.work/frontier/runtime-std-protected`) |

`stage4 --json test bxsh` contains 280 main tests plus the 5 new `runtime_std_*` tests.

## Targeted strict-v2 affected-file sweep (before / after)

Scope: 165 files selected from the main sweep
(`<MAIN>/.work/frontier/main-84c-run-b/frontier.tsv`, and the d4b baseline) whose `detail`
mentions an implemented family (`fs.mkfifo`, `fs.xattr_*`, `fs.copy_tree`, `fs.dev_major/minor`,
`fs.sync_path`, `bytes.write_at`, `bytes.resize`, `process.wait_timeout/list/script_path`,
`time.measure/format/to_calendar/from_calendar/duration_compact`, `json.set/remove`,
`regex.find_bytes/captures_bytes`, methods `copy/slice/push/kind/remove/byte_len/decode_lossy`).
Command per run: `python3 scripts/frontier.py run --candidate <out>/xsht --candidate-xsh <out>/xsh
--source <MAIN>/.work/xsh-ref --jobs 4 --timeout 10 --memory-mb 512 --file <each of 165 files>`.
Before (elapsed 503.8 s) ran the frozen d4b binaries (`xsh ddba7ca3...`, `xsht 9c69d10b...`), after (elapsed 580.1 s) ran the merged
tree binaries (`xsh e26a0d1d...`, `xsht 956daf22...`); both runs: 5,625 tests, problems `[]`,
refused 0.

| Metric | Before (d4b) | After (merged) |
| --- | --- | --- |
| matched | 595 (passed 422, skipped 173) | **829** (passed 653, skipped 175, failed 1) |
| differ | 5030 | 4796 |
| unknown (`bxsh.unsupported`) rows | 2699 | **1573** (-1126) |
| passed | 422 | 657 (+235) |
| timed_out (candidate) | 45 | 79 |
| error (host/runner) | 26 | 36 |

Row-level flips: **213** previously-unsupported rows now pass; **234** new matches (211 of them
were previously unsupported rows); match-to-differ regressions **0**; 868 previously-unsupported
rows now fail at a deeper cause; 34 previously-unsupported rows hit a 10 s candidate timeout
(exposed FIFO/pipe/tail-follow applet paths; all still non-matches); 10 previously-unsupported
rows hit the 512 MiB memory cap (`memory cap exceeded`, `test-uu-split-2`/`test-core-cases`).

| Family (`bxsh.unsupported` detail) | Before | After |
| --- | ---: | ---: |
| `method copy` (mostly Path.copy in applets) | 1253 | **0** |
| `fs.mkfifo` | 104 | **0** |
| `process.script_path` | 85 | **0** |
| `method kind` | 19 | **0** |
| `process.wait_timeout` | 18 | **0** |
| `fs.copy_tree` | 16 | **0** |
| `time.measure` | 16 | **0** |
| `fs.xattr_set` | 16 | **0** |
| `json.set` | 14 | **0** |
| `process.list` | 11 | **0** |
| `time.format` | 8 | **0** |
| `bytes.write_at` | 7 | **0** |
| `time.to_calendar` | 6 | **0** |
| `fs.dev_major` | 6 | **0** |
| `time.from_calendar` | 3 | **0** |
| `bytes.resize` | 3 | **0** |
| `method decode_lossy` | 3 | **0** |
| `method byte_len` | 3 | 2 (non-Str receivers, e.g. `Bytes` where reference also has no `byte_len`) |
| `json.remove` | 2 | **0** |
| `fs.xattr_list` | 2 | **0** |
| `fs.sync_path` | 1 | **0** |
| `time.format_ms` | 1 | **0** |
| `time.to_calendar_ms` | 1 | **0** |
| `regex.find_bytes` / `captures_bytes` | 25 / 2 (84c main) | already fixed on d4b; probe parity verified |

Deeper `bxsh.unsupported` families that rose after the lane cleared the earlier blocker are
unimplemented modules outside this slice (`cli.applet` 807 -> 1240, `test.linux_fake` 64,
`system.format_long_double` 51, `unix.tty_table` 45, `fs.umask` 13, `bytes.read_at` 1 -> 15, and
others). They stay fail-closed.

## Negative controls

- `runtime_std_negative_controls_unimplemented_stay_unsupported`: `time.clock_resolution()` still
  lowers and fails at runtime with `bxsh.unsupported: unsupported module call
  time.clock_resolution`.
- `runtime_std_time_measure_and_wait_timeout`: `process.threads()` still
  `EVAL_UNSUPPORTED` (`unsupported module call process.threads`).
- `frontier_std_module_more_negative_controls`: `fs.watch` still
  `EVAL_UNSUPPORTED` (`unsupported module call fs.watch`).
- `fail_closed_tests` remain green in the 285-test `bxsh` run.

## Gaps / deferred

- `time.measure` with a timeout-armed `Command`: reports `status`, `wall_ns`, `duration_ms` and
  `user_ns`/`system_ns` as 0 (the no-timeout path uses `std.perf.wait4_rusage` and reports real
  rusage); the reference measures child CPU via the process policy for both.
- `json.set`/`json.remove` JSON-incompatible value/replacement message is
  `JSON encoding does not support this value`; the reference runtime message is
  `<Type> is not JSON-compatible; convert Path, Bytes, Status, Result, and errors explicitly`
  (the error kind `CodecError.UnsupportedValue` matches, and JSON-compatible values behave
  identically).
- `bytes.write_at`/`bytes.resize` with `regular: true` do not add `O_NONBLOCK` at open; the
  post-open `stat_fd` guard rejects non-regular descriptors, but opening a FIFO without a peer
  could block before the guard (reference sets `O_NONBLOCK` and fails ENOTSUP).
- `process.list` derives status/start time/runtime from `/bin/ps` `stat=`, `etime=` and the
  wall clock rather than Darwin `KERN_PROC_ALL` start microseconds; optional sampling fields are
  `None` as on the macOS reference. Under the frontier sandbox `/bin/ps` exec is denied, so
  `process.list` fails with `process.list failed` (the reference rows for these tests are
  host-blocked `process-list-denied` and never match regardless).
- `fs.xattr_*` and `fs.mkfifo` use host tools (`/usr/bin/xattr`, `/usr/bin/mkfifo`) at the OS
  boundary like the existing `xa_fs_xattr_*`/host helpers; binary payload hex encoding, symlink
  `-s` flag, mode checks and errno mapping are covered by probes/tests.
- Not implemented, still fail-closed `bxsh.unsupported`: `fs.access`, `fs.umask`, `fs.lock`,
  `fs.watch`, `fs.scan`, `fs.fsync`, `fs.statvfs`, `time.clock_resolution`, `process.threads`,
  `process.stats`, `process.signals`, `process.spawn`, `bytes.read_at`, `cli.applet`, and other
  members reported in the affected sweep.
- 34 previously-unsupported rows now hit the 10 s per-test timeout under concurrent main sweeps
  (FIFO/pipe/tail-follow applets, e.g. `test_uu_cp_cp_fifo`, `test_uu_yes_*`,
  `test_uu_tail_follow_*`); no protected baseline match was lost, and they remain differ rows.
- Linux/musl/ELF qualification is not claimed. The `data`/`filesystem` modes of `fs.sync_path`
  return ENOTSUP on macOS by design, matching the reference's Linux-only paths.
- Standards gate: `standards select --base af65d8e9` lists `executable-contracts`,
  `lifecycle-concurrency`, `os-boundaries`, `typed-values`; reviewed the diff against them.
  No comments were added, no new abstraction or dependency was introduced, tests cover the new
  behavior and negative controls. The evaluator's existing string module/member dispatch and
  error-kind strings are the repository's established evaluator convention, so `typed-values`
  is not applied as a rewrite of that dispatch.
