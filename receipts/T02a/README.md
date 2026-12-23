# T02a — B0 feasibility on native macOS arm64

Scope: macOS arm64 (`aarch64-apple-darwin`) only. No Linux, musl, glibc, Alpine, or
cross-target claim is made by this receipt; those inputs are deferred and unrun.

## Host

Captured in [`host.log`](host.log):

- macOS 27.3 (build `26C62`), `Darwin 27.3.0 arm64`, Apple M5 Max, 18 CPUs, 48 GiB RAM.
- Xcode at `/Applications/Xcode.app/Contents/Developer`; Apple clang 21.0.0
  (`clang-2100.4.1.1`), target `arm64-apple-darwin27.3.0`; SDK 27.2; ld `ld-27106.1`.
- `xcrun version 72`, Python 3.9.6 (not used by the compiler), `shasum` 6.02.

## Inputs

Captured in [`seed-and-closure.log`](seed-and-closure.log):

- Blood source pin: `anomalyco/blood@06a10fe07f89afd88bc2e7619cfab16b74f80ce7` (materialized
  pristine in `upstream/blood/`, see `receipts/T01/`).
- Seed archive: `blood-0.0.19-macos-arm64.tar.gz`, `121604720` bytes, SHA-256
  `7cbb55dae59d7224e2d1fb1c6a204a4d360105c258f7a8a0e463637ced922128` (matches
  `locks/blood.json`, upstream `.github/release/seed.json`, and `receipts/T01/verify.log`).
- Seed compiler: `blood 0.0.19 (#54f5e63e, store vintage #c0ae8ad1)` from the extracted
  seed at `.work/seed-root/` (isolated cache `.work/cache/seed/`).
- Bootstrap closure (`upstream/blood/tools/bootstrap-members.txt`): `std`, `compiler`,
  `pkg/binfmt`, `pkg/core`, `pkg/diff`, `pkg/verify`.
- Staged closure workspace: `sh upstream/blood/tools/stage-bootstrap-ws.sh .work/b0/ws upstream/blood`
  (2855 files, real copies, workspace `members = ["std", "compiler", "pkg/*"]`, root
  `package.blood` entry `blood.drive.main`).

## Closure load and check

[`closure-load.log`](closure-load.log) and [`closure-check.log`](closure-check.log), run from
`.work/b0/ws` with an isolated cold store `.work/b0/cold-db` (no pre-existing state):

```
../../seed-root/blood --db "$PWD/../cold-db" load .        -> ok: load   rc=0  real 25.19
../../seed-root/blood --db "$PWD/../cold-db" check pkg/verify -> ok: check rc=0  real 0.37
../../seed-root/blood --db "$PWD/../cold-db" check .       -> ok: check  rc=0  real 0.15
```

The load consumed the pinned closure only (std, compiler, pkg/* in the staged workspace),
and `check .` checks the whole staged closure after the warm store.

## Trivial native executable

Probe source preserved in [`probes/b0probe/`](probes/b0probe/) (`workspace.blood`,
`package.blood`, `src/main.blood`). `std` in `.work/b0/probe-ws/std` was a byte-identical real
copy of `upstream/blood/std` (`diff -qr` rc=0, no symlinks).

Command (from `.work/b0/probe-ws`; env `BLOOD_COLOR=never TMPDIR=$PWD/../tmp
BLOOD_OBJ_CACHE=$PWD/../probe-objcache`):

```
../../seed-root/blood --db "$PWD/../probe-db" build b0probe.main \
    -o "$PWD/../probe-out/b0probe" --target aarch64-apple-darwin
```

- Result: `ok: built b0probe.main`, rc=0.
- Native run: `b0probe: hello aarch64-apple-darwin`, rc=0
  ([`probe-run.log`](probe-run.log)).
- Mach-O: `118532` bytes, SHA-256
  `3fff38c53de1765309680b9d05c41b21e7939337e5073d0544bb092480844cf0`,
  normalized SHA-256 `bd02320d704fb0fdd35fa89c93b25801ba17b0b72f07ce12ede137daffc9cff0`;
  thin `arm64` `execute`, 64-bit, PIE, platform `macos`, minos `15.0`, sdk `27.2`, no rpaths,
  one dependency `/usr/lib/libSystem.B.dylib`, `codesign --verify --strict` valid
  ([`macho.log`](macho.log)).

## Minimal service/ABI probes

Six native packages in [`probes/b0ws/`](probes/b0ws/) (workspace members `std` + the six
probes; `std` is a real copy of `upstream/blood/std`). Built with
`../seed-root/blood --db "$PWD/../b0db" build <pkg>.main -o "$PWD/../out/<pkg>" --target aarch64-apple-darwin`
([`emit-build.log`](emit-build.log)); executed natively ([`probe-run.log`](probe-run.log));
inspected as Mach-O ([`macho.log`](macho.log)).

| Probe | What it exercises | Native run | rc |
| --- | --- | --- | --- |
| `glue` | compiler/runtime glue, `std.sys.Stdio`, `std.sys.Env` (`B0_MARKER`) | `b0glue: native aarch64-apple-darwin`, `b0glue: marker=unset`; with `B0_MARKER=observed`: `marker=observed` | 0 |
| `ffi` | package `extern service` against libc (`getpid`, `strlen`) vs `std.sys.Process.pid()` | `b0ffi: ok extern-service getpid+strlen matches std pid` | 0 |
| `fs` | `std.os.temp_dir`, `std.sys.Fs` make_dir_all/write_text/read_text/stat/exists/list/remove_tree, `std.sys.FileKind` | `b0fs: ok temp dir write/read/stat/list/exists/cleanup` | 0 |
| `tasks` | `std.tasks` PoolTasks width, `par_map`, `scope`+`fork`+`join_ok`, `for_n_bounded` | `b0tasks: ok PoolTasks width/par_map/scope+fork/for_n_bounded` | 0 |
| `proc` | `std.sys.Process.run_status` spawn/capture/exit code, missing binary `NotFound`, timeout `TimedOut`; `run_batch` timed_out + SIGKILL (signal 9) | `b0proc: ok spawn/capture/exit/NotFound/TimedOut+batch timeout+SIGKILL` | 0 |
| `cancel` | `std.tasks.scope_token`, `cancel`, `is_cancelled`, `scope_cancelled`, drained `for_n_bounded` slots | `b0cancel: ok scope_token cancel/is_cancelled/scope_cancelled/drained slots` | 0 |

Initial runs of `ffi`, `fs` and `proc` exited 1. All three were probe expectation bugs, not
seed/target defects: `strlen("aarch64-apple-darwin")` is 20 (probe checked 18); the payload
`"b0fs payload\n"` is 13 bytes (probe checked 12); and `Process.run_status` reports a timeout
by failing `IoError { kind: IoKind.TimedOut }` (batch `run_batch` reports `Output.timed_out`
with `Exit.Signal { number: 9 }`), as documented in `std/sys/process.blood`. The probes were
corrected to the documented contract, reloaded, rebuilt, and all six now exit 0 with the
outputs above.

## Mach-O inspection summary

From [`macho.log`](macho.log) (parse by pinned Buildlib `macho_file`, plus `file`, `otool -hv`,
`otool -L`, `lipo -info`, `codesign --verify --strict`):

All seven artifacts are thin `arm64` `MH_EXECUTE`, 64-bit PIE, platform `macos`, minos `15.0`,
sdk `27.2`, no rpaths, exactly one dependency `/usr/lib/libSystem.B.dylib`, valid ad-hoc
signature.

| Artifact | Bytes | SHA-256 |
| --- | ---: | --- |
| `b0probe` | 118532 | `3fff38c53de1765309680b9d05c41b21e7939337e5073d0544bb092480844cf0` |
| `glue` | 151665 | `6d010e2bf3993f447670e3e9686e9bd72e33cb94f3bdfdb2afaed27e9c55a5d7` |
| `ffi` | 118400 | `465a30faf3032b5b5c1f9f441cb5ccda58d6afa5bc6e7470e76ce51ef43af265` |
| `fs` | 252223 | `f1322ca29227c9c64f17f6f32d898f6e432c3ee7dbc61eef14058349ba0ebc11` |
| `tasks` | 368882 | `2cd40dac977edd5a4c6ea7eab44d92611b513e8739d0914e4ca9b1a34ab1a012` |
| `proc` | 420113 | `4beaa9aac60df4085f33dc4213081a9714d12fda487ad0872b5bc7893e780a61` |
| `cancel` | 368819 | `dffafd63a15794f7144394f1acf645553a1720ab454c78c7d580efedacd8b0fc` |

`normalized_sha256` zeroes `LC_UUID` and the code-signature tail; it is recorded in
`macho.log` for later stage1/stage2/stage3 comparison. Per-link UUID and ad-hoc signature
bytes mean raw digests are not expected to repeat across rebuilds.

## Result

B0 passes on native macOS arm64 with the pinned seed and bootstrap closure: load, check,
native emit, native execution, Mach-O inspection, and libc/cancellation/tasks/fs/process/
runtime-glue probes all succeeded. B0 does not establish B1 (stage1/2/3 compiler chain); see
`receipts/T02b/` for that gate.
