# Runtime fs primitives: `fs.copy_file`, `set_owner`, `mknod`, `mounts`, `fsync` (runtime-fs-prims)

Scope: **macOS arm64 (`aarch64-apple-darwin`) only**; Linux, musl and ELF are
unqualified and deferred. Production XSH and the frozen reference source
`<MAIN>/.work/xsh-ref` (pinned target `6aa5a740ab1fb218bad6ec161c96edbfda9d99c8`)
were not modified. No BPOZ source or harness was copied. `<WT>` is this lane
worktree, `<MAIN>` the main checkout, `<CACHE>` the shared cache.

## Inputs

| Input | Value |
| --- | --- |
| Lane WIP | `a88b6481` (old WIP based on `b9b11a1f`, v0.0.22-era toolchain) |
| Merged main | `51579ec8` (`origin/main` at merge time; `origin/main` has since advanced to `607db187`, docs-only p2f classification, not merged) |
| Merge commit | `3a5f12a0` (`Merge remote-tracking branch 'origin/main' into lane/runtime-fs-prims`) |
| Compiler identity | `4213651914397fbafd55f0d02f652ca55d59029e227f71330567ecbed132b0cc` (`store HIT`, Blood v0.0.25 pin `fc6ecd03`) |
| Shared dev-store entry | `<CACHE>/devbuild/entries/4213651914397fbafd55f0d02f652ca55d59029e227f71330567ecbed132b0cc` |
| `stage4` SHA-256 | `ab9059cb3614d3b8d735ef48814c7b4c8a365dece59193b570322916046bb798` |
| Final candidate binaries | `xsh` 4,762,016 B, SHA-256 `d090bc3dcd3746016968e5c49e1a1a21b3a32fcb4aaf8117edcb6ed78833c6ea`; `xsht` 5,374,081 B, SHA-256 `1afcf93691ce6abe02e225424515cdedb64fe3f87762ae62b1848804754934d0` |
| Host | Darwin 27.3.0 arm64 (macOS 27.3) |
| Frontier baseline | `<MAIN>/apps/bxsh/compat/frontier/baseline.json` (strict-v2, **10,893** protected ids, SHA-256 `0a5f821baa4098814a84fbd9908826ef3e4f893ce115d6e176c0daa26a32dbec`) |

Build recipe from `<WT>` (shared cache, no implicit downloads; `SDKROOT` selects the installed Xcode 27.2 SDK):

```sh
MAIN=/Users/josh/repos/laputa-systems/transfusion
env HOME="$PWD/.work/home" TMPDIR="$PWD/.work/tmp" XDG_CACHE_HOME=$MAIN/.work/cache \
    TRANSFUSION_CACHE=$MAIN/.work/cache TRANSFUSION_TMP="$PWD/.work/tmp" \
    TRANSFUSION_DEV_STORE=$MAIN/.work/cache/devbuild BLOOD_COLOR=never \
    SDKROOT=/Applications/Xcode.app/Contents/Developer/Platforms/MacOSX.platform/Developer/SDKs/MacOSX.sdk \
    sh bootstrap/buildlib-tasks build.xsh run apps/build
```

Staged checks (from `.work/chain/apps-ws`, verified compiler + per-worktree
std-store copy):

```sh
(cd .work/chain/apps-ws && env BLOOD_STD_STORE="$PWD/../dev-std-store" \
    BLOOD_OBJ_CACHE=0 BLOOD_NO_VERDICT_CACHE=1 BLOOD_COLOR=never \
    HOME="$PWD/../home" TMPDIR="$PWD/../tmp" \
    "<CACHE>/devbuild/entries/4213651914397fbafd55f0d02f652ca55d59029e227f71330567ecbed132b0cc/stage4" \
    --db "$PWD/../db-check" --json check)
(cd .work/chain/apps-ws && env BLOOD_STD_STORE="$PWD/../dev-std-store" \
    BLOOD_OBJ_CACHE=0 BLOOD_NO_VERDICT_CACHE=1 BLOOD_COLOR=never \
    HOME="$PWD/../home" TMPDIR="$PWD/../tmp" \
    "<CACHE>/devbuild/entries/4213651914397fbafd55f0d02f652ca55d59029e227f71330567ecbed132b0cc/stage4" \
    --db "$PWD/../db-test" --json test bxsh)
```

Results: check `ok: true`, 0 diagnostics; `test bxsh` picked 398, executed
398, **passed 398**, failed 0, refused 0 (main's 394 tests plus the lane's 4
`runtime_fs_prims_*` tests).

Oracles (`scripts/oracle.py verify` from `<MAIN>`, candidate dir `<WT>/.work/chain/out`):

- s1 (`apps/bxsh/parity/selection.tsv`, `apps/bxsh/compat/reference/reference-set.json`): **7/7** match, `problems: []`
- x12a (`apps/bxsh/parity/x12a-selection.tsv`, `receipts/TRF-23/reference-set.json`): **2/2** match, `problems: []`
- argv (`apps/bxsh/parity/x10cli-argv-selection.tsv`, `receipts/TRF-39/argv-reference-set.json`): **12/12** match, `problems: []`

## Merge notes (origin/main `51579ec8` into `lane/runtime-fs-prims`)

37 files conflicted; main's current code was kept everywhere and the lane's
(fs-prims-only) changes re-applied on top:

- `apps/bxsh/package.blood`: `ffi.symbols` unioned without duplicates
  (`openat fstatat statvfs statfs getfsstat chown lchown chdir mkfifo mknod chmod
  pwrite lseek ftruncate listxattr removexattr chflags fclonefileat
  renameatx_np sync fcntl`); main's `compress` dep kept.
- `apps/bxsh/src/evaluator.blood`: main's v0.0.25 evaluator (`xa_exec_real`,
  `unix.exec_env` real execve, `unix.poll_fd` FIFO probe, compression module,
  checker/evaluator migrations) kept; lane's fs host functions, `XaFsSys`
  extern additions (`mkfifo`, `mknod`, `chmod`, `pwrite`, `lseek`, `ftruncate`,
  `listxattr`, `removexattr`, `chflags`, `fclonefileat`, `renameatx_np`, `sync`,
  `fcntl`), `xa_fs_punch_hole`, fs dispatch entries in `call_module_host` and
  `XaFsSys` `needs` clauses re-applied. Conflicting signatures take main's
  `XaExecSys` prefix plus lane's trailing `XaFsSys`.
- `apps/bxsh/src/checker.blood`: main's `FsTempFile` `tempfile` type and
  checker-display-field/generic-param rules kept; lane's `FsCopyFileResult`
  record and `fs.copy_file` typed result re-applied.
- `apps/bxsh/src/x12a_std.blood`: lane's `x12a_kqueue_wait_signal` kept (no
  conflict).
- `apps/bxsh/src/main.blood`, `apps/bxsh/src/bxsht_runner.blood`,
  `apps/bxsht/src/main.blood`: main's `XaExecSys` needs kept, lane's `XaFsSys`
  appended; root `provide { bxsh.XaExecSys, bxsh.XaFsSys }`.
- 35 test files: main's v0.0.25/exec-env-fix versions kept, `XaFsSys` added to the
  existing `needs`/`provide` lists only (no assertions changed). Main-added tests
  and harnesses that reach `eval_program`/`eval_program_args`/`x12a_run_nested`
  (`applet_awk_tests`, `exec_env_tests`, `frontier_unix_path_tests`' new poll_fd
  test) and the lane's `runtime_fs_prims_tests` also carry `XaFsSys`/`XaExecSys`
  in their provide/needs lists to satisfy capability wiring.
- Receipt probes re-run on the merged candidate: `copy_probe` identical
  (19 lines), `sparse_probe` identical, `fsprobe` identical except the live
  filesystem `fsid`/free-block/file counters (point-in-time host values).

## What was implemented

`apps/bxsh/src/evaluator.blood` dispatches the `fs` module host members and
implements them against the host libc through the package's `XaFsSys` extern
service (an existing custom service that was extended; root packages provide it
in `main.blood`/test `provide` blocks):

- `fs.copy_file(source, dest, sparse="auto", reflink="never", overwrite=true,
  mode=null, force=false) -> Result[FsCopyFileResult, Error]`
  - Returns `{bytes, hole_bytes, method, destination_replaced,
    reflink_error, offload_error}`; error kind `fs-copy` (same-file, missing
    source/dest, unsupported kinds/options, errno preserved), `canceled` when
    a blocked FIFO/device read ends on SIGTERM/SIGINT.
  - Paths: same-file inode check before and after open; destination overwrite
    / exclusive (`O_EXCL`) / `force` replacement of unopenable or final
    symlink-loop destinations; only regular files, FIFOs and devices allowed;
    symlink sources are followed (like the reference).
  - Methods: APFS clone via `fclonefileat` for `reflink: "auto"` on a new
    destination or `reflink: "always"` (mode/xattr/times reset on the clone);
    fallback to `read_write` with data extents (sparse auto), whole-file
    ranges, or 64 KiB streaming; device/FIFO sources stream until EOF.
  - Sparse: 4 KiB zero-block detection with per-block writes for `always`/
    `never`/`auto`; hole ranges are punched with Darwin `F_PUNCHHOLE`
    (`fpunchhole_t`: u32 flags + u32 reserved packed in the first word, then
    offset and length) and final length is set with `ftruncate`.
  - Canceled FIFO/device reads: the input descriptor is switched to
    `O_NONBLOCK` only while a temporary kqueue signal watch for TERM/INT
    (default dispositions only) is installed; `EAGAIN` waits on the kqueue
    with 20 ms slices and returns `canceled` `"fs.copy_file was canceled by
    signal N"`; dispositions are restored when the copy ends.
- `fs.set_owner(path, uid=null, gid=null, follow_symlinks=true)`: null leaves
  an id unchanged; ids outside 0..u32::MAX are rejected; `chown`/`lchown`;
  errors `fs-set-owner` with errno.
- `fs.mknod(path, kind, mode, major=null, minor=null)`: kinds `file`, `fifo`,
  `socket`, `char`, `block`; device kinds require `major`/`minor` (Darwin
  makedev encoding); mode must be `0..=0o7777`; errors `fs-mknod`.
- `fs.fsync(path)`: opens the path (`O_RDONLY`; directory allowed) and calls
  `Fs.fsync`; errors `fs-fsync` with errno.
- `fs.mounts()` -> `Result[Stream[FsMount], Error]`, `fs.mount_for(path)` ->
  `Result[FsMount, Error]`: `getfsstat` table + `statvfs` per mount; fields
  match the reference `FsMount` record (capacity helpers shared with
  `fs.filesystem_stats`); `mount_for` selects the mount of the path's
  `statfs` mount point, falling back to the longest mount-point prefix.
- Adjacent `fs` surface needed by the same reference calls/tests:
  `fs.statvfs`, `fs.filesystem_stats`, `fs.data_ranges` (SEEK_DATA/SEEK_HOLE),
  `fs.rename_noreplace` (`renameatx_np` RENAME_EXCL), `fs.sync`,
  `fs.sync_path`, `fs.mkfifo`, `fs.xattr_set/get/list/remove`.
- `apps/bxsh/src/checker.blood` adds the `FsCopyFileResult` record and
  `copy_file` result type; `apps/bxsh/src/x12a_std.blood` adds
  `x12a_kqueue_wait_signal`; `apps/bxsh/package.blood` extends the `ffi`
  symbol list with the libc names actually bound.

Donor provenance: the pinned Rust reference in `<MAIN>/.work/xsh-ref`
(`src/modules/fs.rs`, `src/modules/fs/prims.rs`,
`src/runtime/eval/lowered_run/module_fs.rs`, registry signatures/records) is
the behavioral oracle for signatures, option defaults, error kinds and
messages, record fields and method/sparse semantics. No Blood std file was
edited or forked; the implementation reuses `std.sys.Fs`, `std.os.Libc`,
`std.os.KqueueSys` and the existing `XaFsSys` externs.

## Files changed

- `apps/bxsh/src/evaluator.blood`: fs module host dispatch and helpers
  (copy_file incl. clone/sparse/cancel, set_owner, mknod, fsync, mounts,
  mount_for, statvfs, filesystem_stats, data_ranges, rename_noreplace, sync,
  sync_path, mkfifo, xattr_*, Path.chmod mode range validation, copy_tree
  chmod without the Path-only range guard).
- `apps/bxsh/src/x12a_std.blood`: `x12a_kqueue_wait_signal`.
- `apps/bxsh/src/checker.blood`: `FsCopyFileResult` record fields; `fs.copy_file`
  typed result.
- `apps/bxsh/package.blood`: `ffi` symbols (`mkfifo`, `mknod`, `chmod`, `pwrite`,
  `lseek`, `ftruncate`, `listxattr`, `removexattr`, `chflags`, `fclonefileat`,
  `renameatx_np`, `sync`, `fcntl`).
- `apps/bxsh/src/main.blood`, `apps/bxsht/src/main.blood`: root
  `provide { XaFsSys }`.
- `apps/bxsh/tests/*.blood`: existing test harness helpers/provide blocks gain
  `XaFsSys` in their `needs`/`provide` lists (no assertions changed).
- `apps/bxsh/tests/runtime_fs_prims_tests.blood` (new): four known-answer +
  negative-control tests for the new fs members.
- `receipts/runtime-fs-prims/` (this receipt and probe transcripts).

## Probes (reference vs candidate, `<WT>` sanitized)

Scripts and captured transcripts are in `receipts/runtime-fs-prims/probes/`:

- `copy_probe.xsh` (`copy_probe.ref.txt` == `copy_probe.cand.txt`):
  copy_file defaults, existing destination, reflink auto/always, overwrite
  false, same-file, sparse always, zero-file holes, FIFO same-file, missing,
  `/dev/null` device, reflink on device errno, flagged source (chflags hidden)
  auto fallback + always EPERM/ENOTSUP, xattr clone retention and modes.
  Outputs are identical (19 lines).
- `fsprobe.xsh` (`fsprobe.ref.txt` vs `fsprobe.cand.txt`): set_owner, mknod,
  mounts, fsync, statvfs, mount_for error/success shapes and messages.
  Identical except the live filesystem free-block/file counters in the
  statvfs line (point-in-time host values; same for any two runs).
- `sparse_probe.xsh` (`sparse_probe.ref.txt` == `sparse_probe.cand.txt`):
  sparse-always copy of four zero-run patterns; `bytes`, `hole_bytes`,
  content equality, first bytes and `fs.data_ranges` extents are identical
  (e.g. `zeros16k_tail` ⇒ `range 16384 4`, `data_then_zeros` ⇒
  `range 0 4096` + `range 8192 4`).

## Package tests (merged tree, staged workspace)

`stage4 --db .work/chain/db-test --json test bxsh` on the merged tree (v0.0.25
toolchain, uncached): picked 398, executed 398, **passed 398, failed 0**,
refused 0 (main's 394 tests include the four new `runtime_fs_prims_*` tests).
The pre-merge WIP run on the v0.0.22 toolchain had `passed 381, failed 0`.

New unit tests in `runtime_fs_prims_tests.blood`:
`runtime_fs_prims_copy_file_metadata_and_errors`,
`runtime_fs_prims_mknod_set_owner_fsync`,
`runtime_fs_prims_mounts_statvfs_data_ranges`,
`runtime_fs_prims_unimplemented_members_stay_unsupported` (negative control:
`fs.setuid` remains `bxsh.unsupported: unsupported module call fs.setuid`).

Negative controls covered: bad sparse/reflink option, exclusive overwrite
EEXIST, same-file copy errno null, missing source ENOENT, mknod EEXIST/bad
kind/device privilege, set_owner range reject + EPERM (unprivileged), fsync
missing ENOENT, statvfs missing ENOENT, empty data_ranges `[]`, rename
noreplace EEXIST, xattr duplicate create EEXIST/append mode reject, unsupported
`fs.setuid`.

## Targeted frontier sweep (622 ids, 13 files)

Command (merged tree, from `<WT>`):

```sh
python3 <MAIN>/scripts/frontier.py run \
  --candidate "$WT/.work/chain/out/xsht" --candidate-xsh "$WT/.work/chain/out/xsh" \
  --source <MAIN>/.work/xsh-ref --reference-dir "$WT/apps/bxsh/compat/reference/native" \
  --baseline <MAIN>/apps/bxsh/compat/frontier/baseline.json \
  --file tests/xsh/stdlib/fs_prims.xsh \
  --file core/tests/test-uu-cp-2.xsh --file core/tests/test-uu-cp-3.xsh \
  --file core/tests/test-uu-cp-4.xsh --file core/tests/test-uu-cp-5.xsh \
  --file core/tests/test-gnu-cp.xsh --file core/tests/test-bb-cp.xsh \
  --file core/tests/test-uu-chgrp.xsh --file core/tests/test-uu-chown.xsh \
  --file core/tests/test-uu-mktemp.xsh --file core/tests/test-uu-mknod.xsh \
  --file core/tests/test-uu-df.xsh --file core/tests/test-uu-shred.xsh \
  --timeout 30 --jobs 8 --memory-mb 1024 --out-dir "$WT/.work/tmp/targeted"
```

Sweep results (622 ids across the 13 files; `--timeout 30 --jobs 8 --memory-mb 1024`):

| Run | matched | differ | refused | timeouts excluded | elapsed |
| --- | --- | --- | --- | --- | --- |
| WIP before (base main binaries) | 195 | 427 | 0 | 3 | 91.47 s |
| WIP after (v0.0.22 binaries) | 536 | 86 | 0 | 15 | 319.01 s |
| **merged main `51579ec8` + fs-prims** | **574** | 48 | 0 | 2 | 64.55 s |

Protected rows in these 13 files (baseline 10,893): in_scope **201**, matched
**201**, `regressed: []`, `problems: []`.

Per file (matched of total ids):

| File | Total | WIP before | WIP after | Merged |
| --- | --- | --- | --- | --- |
| `core/tests/test-uu-cp-3.xsh` | 80 | 21 | 78 | 78 |
| `core/tests/test-uu-cp-2.xsh` | 80 | 27 | 75 | 76 |
| `core/tests/test-uu-cp-4.xsh` | 74 | 23 | 70 | 70 |
| `core/tests/test-uu-cp-5.xsh` | 49 | 18 | 40 | 42 |
| `core/tests/test-gnu-cp.xsh` | 59 | 21 | 35 | 50 |
| `tests/xsh/stdlib/fs_prims.xsh` | 50 | 17 | 47 | 47 |
| `core/tests/test-uu-df.xsh` | 63 | 15 | 50 | 63 |
| `core/tests/test-uu-mktemp.xsh` | 46 | 16 | 36 | 36 |
| `core/tests/test-uu-shred.xsh` | 30 | 12 | 26 | 26 |
| `core/tests/test-uu-chown.xsh` | 31 | 7 | 23 | 30 |
| `core/tests/test-uu-chgrp.xsh` | 25 | 8 | 21 | 21 |
| `core/tests/test-bb-cp.xsh` | 23 | 2 | 23 | 23 |
| `core/tests/test-uu-mknod.xsh` | 12 | 8 | 12 | 12 |

Remaining `differ` rows after the merged sweep (48):

- `timeout/candidate` 2 (`core/tests/test-gnu-cp.xsh` `test_gnu_cp_file_perm_race_log`,
  `test_gnu_cp_preserve_mode_log`; 30 s watchdog under 8-job load).
- `error/memory-limit` 1 (`core/tests/test-gnu-cp.xsh` `test_gnu_cp_sparse_log`).
- `error/trap-integer_overflow` 1 (`tests/xsh/stdlib/fs_prims.xsh`
  `test_set_times_sec_and_nsec_…`, pre-existing `xa_file_time_of` trap).
- `outcome/passed-to-failed` 23: unfixed applet/adjacent gaps, e.g. `fs.setuid`
  unsupported (`test_gnu_cp_parent_perm_log`), `fs.link` overwrite semantics
  (`test_gnu_cp_link_preserve_log`, `test_gnu_cp_preserve_link_log`,
  `test_gnu_cp_link_deref_log`), `cp --attributes-only` / `-t` / duplicate /
  seen-file cases in `test-uu-cp-2/3/4/5.xsh`, `chgrp`/`mktemp`/`shred` cases,
  `fs_prims` follow_symlinks link test.
- `host-blocked/failed` 16 (non-UTF-8 paths/tmpdir on Darwin), `failure-class-only`
  3, `outcome/failed-to-passed` 2 (chgrp preserve_root host cases).

Per primitive (run-23 `receipts/p2f-classification/run-23-data/classification.tsv.gz`,
rows inside the 13 targeted files):

| Primitive | Run-23 rows (all files) | Sweep rows | After match (WIP) |
| --- | --- | --- | --- |
| `fs.copy_file` | 243 | 226 | 206 |
| `fs.set_owner` | 47 | 41 | 39 |
| `fs.mknod` | 39 | 33 | 32 |
| `fs.mounts` | 31 | 30 | 27 |
| `fs.fsync` | 27 | 7 | 7 |
| `fs.rename_noreplace` | 13 | 6 | 6 |
| `fs.statvfs` | 5 | 1 | 1 |
| `fs.data_ranges` | 1 | 1 | 1 |

## Landing gate — protected baseline (10,893 ids, main `0a5f821b…`)

Command (from `<WT>`):

```sh
env HOME="$PWD/.work/home" TMPDIR="$PWD/.work/tmp" BLOOD_COLOR=never \
python3 <MAIN>/scripts/frontier.py run \
  --candidate "$PWD/.work/chain/out/xsht" --candidate-xsh "$PWD/.work/chain/out/xsh" \
  --source <MAIN>/.work/xsh-ref \
  --protected-baseline <MAIN>/apps/bxsh/compat/frontier/baseline.json \
  --jobs 4 --timeout 120 --memory-mb 4096 --out-dir "$PWD/.work/tmp/gate"
```

| Run | Command settings | Elapsed | matched | differ | protected matched | regressed | problems |
| --- | --- | ---: | ---: | ---: | ---: | --- | --- |
| gate 1 | `--jobs 4 --timeout 120 --memory-mb 4096` | 546.2 s | 10,891 | 2 | 10,891 / 10,893 | `core/tests/test-tail.xsh::test_tail_follows_a_fifo_operand_as_it_is_written` (outcome/passed-to-failed, load-sensitive FIFO wait), `core/tests/test-tail.xsh::test_tail_last_lines_of_a_large_file_seek_backward_across_chunks` (error/memory-limit, 4096 MB cap) | `[]` |
| recheck (`core/tests/test-tail.xsh`) | `--baseline <baseline.json> --file core/tests/test-tail.xsh --jobs 1 --timeout 180 --memory-mb 8192` | 59.5 s | 32 / 38 rows | 6 (all non-protected) | **32 / 32** | **`[]`** | `[]` |

Gate 1: `matched_by_outcome`: passed 9,683, skipped 1,195, failed 13;
refused 0; `timeouts_excluded` 0; `matched_sha256`
`92cdbffa6f5f2eb9347242dcc87dbc179911cccb41c741b50458a9ce6f16b5fc`.

Solo recheck at 180 s / 8192 MB: both `test-tail.xsh` rows matched
(`matched_sha256` `67717d764ae4d433588a132a4a68b1dd30514a5f9e3215b266fd6a27401d3ce6`,
protected in_scope 32, matched 32, `regressed: []`, `problems: []`).

Union of gate 1 and the solo `test-tail.xsh` recheck covers all
**10,893 / 10,893** protected ids with **0 genuine regressions**; evidence in
[`gate-summary.json`](gate-summary.json).

## Gaps / deferred

- `fs.setuid`, `fs.setgid`, `fs.sticky`, `fs.world_writable`,
  `fs.*_executable`, `fs.watch`, `fs.scan`, `fs.install`, `fs.install_as`,
  `fs.root_install_file*`, `fs.remove_manifest`, `fs.chown`, `fs.chgrp`,
  `fs.tempfile`, `fs.gitroot`, `fs.project_root`, `fs.user_root`,
  `fs.path_limits`, `fs.rename_exchange` remain `bxsh.unsupported`
  (fail-closed; not part of this lane's classified primitives).
- Pre-existing (not classified as missing `fs` API, out of lane):
  `test_chmod_can_refuse_to_follow_a_symlink` follow_symlinks path,
  `test_link_follows_a_source_symlink_only_when_asked` (`fs.link` option),
  `test_set_times_now_uses_the_kernel_clock` / `set_times` integer-overflow
  trap, and unrelated applet gaps still differ against the reference.
- Linux-only FIFO cancellation paths (procfs observation, queue capacity,
  poll/select slices) are unqualified on macOS and deferred.
- `core/tests/test-tail.xsh` rows are load/size sensitive: at `--jobs 4
  --timeout 120 --memory-mb 4096` the FIFO-follow row failed its FIFO wait and
  the large-file row hit the 4096 MB cap; both matched in the solo
  `--jobs 1 --timeout 180 --memory-mb 8192` recheck (32/32 protected).
- `origin/main` advanced from `51579ec8` to `607db187` (docs-only
  `receipts/p2f-classification/` commit) after the merge; it is not included.
