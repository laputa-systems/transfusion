# runtime-hash-unix: std hash / unix / applet functions (WIP receipt, wind-down)

Scope: **macOS arm64 (`aarch64-apple-darwin`) only**; Linux, musl and ELF are
unqualified and deferred. Production XSH and the frozen reference source
`<MAIN>/.work/xsh-ref` (pinned target `6aa5a740ab1fb218bad6ec161c96edbfda9d99c8`)
were not modified. No BPOZ source or harness was copied. `<WT>` is this lane
worktree, `<MAIN>` the main checkout, `<CACHE>` the shared cache.

State at wind-down (2026-12-27 15:36Z): implementation, probes, compile gates
and the new test file are in place on `lane/runtime-hash-unix`; the full
landing gate and the final full `bxsh` test run were **not** completed before
the host restart order and remain for the next session. `wip(...)` commit.

## Inputs

| Input | Value |
| --- | --- |
| Base main | `3883038d` (`origin/main` unchanged at wind-down) |
| Base binaries (before sweep) | `xsh` SHA-256 `edf21217ab45cd57b34638cf80f86f91609f1790036f90d527aea69779b2b19f`; `xsht` SHA-256 `c998f7fc5a29eba28e03f5652d15e7b82a1fddeafdc60842f97becbe3ed5fd11` |
| Compiler identity | `5e9418e7aad93f581ccfa2e62e9f1ac3c62b936e1dc39af84679fa0d7eeedb1c` (`dev-store HIT`) |
| Shared dev-store entry | `<CACHE>/devbuild/entries/5e9418e7aad93f581ccfa2e62e9f1ac3c62b936e1dc39af84679fa0d7eeedb1c` |
| Built binaries (build5, sources incl. checker/evaluator fixes) | `xsh` 4,081,664 B SHA-256 `16383f628b920f95d08c83cbd4f87bb3a27f72ca81fd059590532f3ce806909d`; `xsht` 4,710,241 B SHA-256 `305bd4b71f7e0bcfbcf555f4ca37afb70f3893af2333e21d8d2b9ec5e87c60c2` |
| Host | Darwin 27.3.0 arm64 (macOS 27.3, build 26C62) |
| Frontier baseline | `<MAIN>/apps/bxsh/compat/frontier/baseline.json` (strict-v2, **5,992** protected ids) |

Build recipe from `<WT>` (shared cache, offline):

```sh
export XDG_CACHE_HOME=<MAIN>/.work/cache
export HOME="$PWD/.work/home" TMPDIR="$PWD/.work/tmp" BLOOD_COLOR=never
sh bootstrap/buildlib-tasks build.xsh run apps/build
```

## Implemented (reference-faithful per `<MAIN>/.work/xsh-ref`)

- `hash.digest_stdin(algorithm, length=0)` and `hash.digest_file(path, algorithm, length=0)`
  (`hash.checksum` 40 rows, `hash.digest_stdin` 89 rows):
  `x12a_std.blood` `x12a_hash_validate`/`x12a_hash_named` covers md5, sha1,
  sha224 (pure Blood, new), sha256, sha384, sha512, blake2b (variable output
  8..=512 bits, default 512), sha3 (224/256/384/512), shake128/shake256
  (default 256/512 bits, bit-truncated non-byte lengths), sm3 (pure Blood, new),
  blake3 (default 256 bits, variable multiples of 8); reference `hash-algorithm`
  and `hash-length` error kinds and exact messages. `digest_file` now returns
  the real OS errno and `hash-read` kind (ENOENT 2, EISDIR 21) instead of a
  fixed message.
- `hash.checksum(path, algorithm)` and `hash.checksum_stdin(algorithm)`
  (`hash.checksum` 40 rows, `hash.checksum_stdin` 9 rows): crc (POSIX cksum),
  crc32b, bsd, sysv into `{checksum: Int, size: Int}`; `hash-algorithm`
  `unsupported numeric checksum algorithm` for other names.
- `hash.digest_stream(stream, algorithm, length=0)` (3 rows): streams chunks
  into the same engine, propagates producer failures (and runs producer defers),
  rejects non-Bytes chunks with `type-error` `hash.digest_stream chunks must be
  Bytes, found <T>`, cancels the stream on algorithm errors before pulling.
- `unix.fd_info(fd=0)` (47 rows): `fcntl(F_GETFL)` + `fstat`; `{access, flags,
  kind, dev, ino}` with `access` = read/write/read_write, `flags` in reference
  order (macOS: nofollow, directory, dsync, sync, append, nonblock, noctty),
  `kind` via `st_mode`, `dev` as signed i32 (matches reference `/dev/null`
  `-33303164`), errors `invalid-argument` `fd must be a non-negative descriptor
  number` and `unix-fd-info` + errno (EBADF 9).
- `unix.tty_table()` (46 rows): macOS table probed from the reference (62
  flags, 18 chars, 23 speeds including 7200/14400/76800/230400), records with
  `{field, mask, name, sane, value}` and `{index, name, sane}`.
- `applet.current_exe()` (51 rows): `std.sys.Process.self_path()` (canonical
  path on macOS) into `Result[Path, Error]`, `applet.current_exe` error kind.
- `checker.blood`: `UnixFdInfo` record + `unix.fd_info -> Result[UnixFdInfo, Error]`;
  `std_module_arg_type` for `hash.digest_stream` (`Stream[Bytes]`), `digest_file`
  (`Path`), `digest_stdin`/`checksum`/`checksum_stdin` args and `unix.fd_info`
  (`Int`).
- `evaluator.blood`: `?` error inside a stream producer frame now jumps to
  `fn_stream_off` so function-level producer defers run before the stream is
  reported failed (fixes `hash.digest_stream` producer-failure cleanup).

## Files changed

- `apps/bxsh/src/x12a_std.blood`: hash engines (pure sha224/sm3, blake2b/sha3/
  shake via donor `std.crypto`, blake3 via donor `std.hash.Blake3`), numeric
  checksums.
- `apps/bxsh/src/evaluator.blood`: hash module members (digest_file rewrite,
  digest_stdin, digest_stream, checksum, checksum_stdin), unix.fd_info,
  unix.tty_table, applet.current_exe, stream `?` cleanup dispatch.
- `apps/bxsh/src/checker.blood`: `UnixFdInfo`, `fd_info` result type, hash and
  fd_info argument types.
- `apps/bxsh/tests/runtime_hash_unix_tests.blood` (new, 7 tests): digest_stdin
  vectors (20 algorithm/length cases + empty input), digest_stdin error kinds
  and stdin preservation, digest_file/checksum/checksum_stdin vectors and
  error kinds, digest_stream (chunks, empty, producer failure + defer marker,
  algorithm rejected before pulling), fd_info (file/dir/char kinds, flags
  order, append/nonblock, read_write, /dev/null dev sign, closed EBADF, negative
  fd), tty_table full 103-line signature vs reference probe, current_exe
  canonical path/executable check. Negative controls: checker type-mismatch
  for `hash.digest_file(1, …)`, `hash.digest_stdin(1)`, `hash.digest_stream`
  with `Stream[Str]` and Int algorithm, `unix.fd_info("zero")`, typed
  `unix.tty_table()`, `applet.current_exe()` as Path, unknown method
  `Path.nope`, unknown module API `applet.current_exe_nope`; runtime error
  kinds (`hash-algorithm`, `hash-length`, `hash-read` ENOENT/EISDIR,
  `unix-fd-info` EBADF, `invalid-argument`, `checksum-line`).
- `receipts/runtime-hash-unix/`: this README, `probes/probes.xsh`,
  `probes/stdin.xsh`, `probes.txt`.

## Probes (reference `<MAIN>/.work/ref/xsh` vs candidate)

`receipts/runtime-hash-unix/probes/probes.xsh` (digest_file, checksum,
digest_stream, fd_info, tty_table, current_exe) run from a scratch cwd:
reference and build5 candidate outputs are byte-identical (`cmp` empty;
`probes.txt` is the sanitized output, 135 lines). `probes/stdin.xsh` looped
over 24 arguments (all 12 algorithms at defaults and variable lengths, plus 6
error cases) with `abc` on stdin: identical to reference. `tty_table` signature
diff empty. `fd_info` `dev` signedness fixed after a probe showed the reference
prints `-33303164` for `/dev/null`; bxsh `fs.stat` still reports its pre-existing
unsigned `dev` (separate gap).

## Gates run (build5 unless stated)

- Build: `dev-store HIT 5e9418e7…`; both `bxsh.main` and `bxsht.main` `rc=0`,
  `diagnostics: []`; `xsh` `16383f62…`, `xsht` `305bd4b7…`. (`chain: note failed:
  bootstrap-macho.sh` is the known non-fatal note step when run without
  `XDG_CACHE_HOME` in the note subprocess.)
- `stage4 --json check` (fresh DB `db-check-final`, staged workspace,
  `BLOOD_OBJ_CACHE=0`): `ok: true`, 0 diagnostics.
- Filtered `stage4 --json test bxsh -k runtime_hash_unix` (fresh DB
  `db-filter-3`, `BLOOD_OBJ_CACHE=0`): picked 7, executed 7, passed 7, failed
  0, `ok: true`.

## Not run (wind-down order at 15:36Z; remaining work)

- Full `stage4 --json test bxsh` on the final tree (fresh DB, uncached): the
  run on `db-test-final` was stopped mid-flight by the host wind-down order.
- Protected landing gate (`frontier.py run --protected-baseline
  <MAIN>/apps/bxsh/compat/frontier/baseline.json --timeout 30 --jobs 8
  --memory-mb 1024 --out-dir <WT>/.work/frontier/protected-gate`) and the
  `--timeout 180 --jobs 4 --memory-mb 2048` recheck of `timeouts_excluded`.
- Targeted before/after sweep over affected files (before binaries snapshotted
  at `<WT>/.work/tmp/base`).
- Oracles S1 (7), x12a (2), x10cli argv (12).
- Receipt JSON copies (`protected-gate.json`, `recheck-180.json`,
  `verify-*.json`) and full README gate numbers.

## Known gaps

- bxsh `fs.stat` reports `dev` as unsigned (`4261664132`) where the reference
  reports signed i32 (`-33303164`); `unix.fd_info` here matches the reference
  sign. Fixing `fs.stat` is outside this lane's files.
- Block-scoped (non-function-level) `defer` inside a stream producer is still
  skipped on the `?` error path; only function-level defers now run through
  `fn_stream_off`.
- `hash.digest_stdin`/`digest_file`/`checksum` read the whole input in memory;
  the reference reads in 64 KiB chunks. Same results and bounded by the same
  `BLOOD` limits; streaming chunking is deferred.
