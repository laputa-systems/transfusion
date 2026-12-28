# Runtime fs primitives: `fs.copy_file`, `set_owner`, `mknod`, `mounts`, `fsync` (runtime-fs-prims)

Scope: **macOS arm64 (`aarch64-apple-darwin`) only**; Linux, musl and ELF are
unqualified and deferred. Production XSH and the frozen reference source
`<MAIN>/.work/xsh-ref` (pinned target `6aa5a740ab1fb218bad6ec161c96edbfda9d99c8`)
were not modified. No BPOZ source or harness was copied. `<WT>` is this lane
worktree, `<MAIN>` the main checkout, `<CACHE>` the shared cache.

## Inputs

| Input | Value |
| --- | --- |
| Base main (lane start) | `b9b11a1f91f8fb572b2fb1727709212981379fc8` |
| Compiler identity | `5e9418e7aad93f581ccfa2e62e9f1ac3c62b936e1dc39af84679fa0d7eeedb1c` (`dev-store HIT`) |
| Shared dev-store entry | `<CACHE>/devbuild/entries/5e9418e7aad93f581ccfa2e62e9f1ac3c62b936e1dc39af84679fa0d7eeedb1c` |
| `stage4` SHA-256 | `c3ee21e946aedfb12469d5bb210bc942593ff98e915c6a04df65faba6e66e348` |
| `manifest.tsv` SHA-256 | `7236e6d11d820ddc56d0ebd86547eae91bc05d21c0ad98357b74f7904e019274` |
| Final candidate binaries | `xsh` 4,247,936 B, SHA-256 `988178f499c6560071c0b2a01ad2c9942c555accc000c27f928f385679cf0cf1`; `xsht` 4,859,985 B, SHA-256 `c81a3238aff41e164fa6f4a09fe1c64b36bbe3252f7ffa99b75140ee8eb24dcc` |
| Host | Darwin 27.3.0 arm64 (macOS 27.3) |
| Frontier baseline | `<MAIN>/apps/bxsh/compat/frontier/baseline.json` (strict-v2, **8,637** protected ids, SHA-256 `da5fe72dadeef50a17f65e8c96cbbb383addf1ddd52a61c41324303454a6e0db`) |

Build recipe from `<WT>` (shared cache, no implicit downloads):

```sh
export XDG_CACHE_HOME=<MAIN>/.work/cache
export HOME="$PWD/.work/home" TMPDIR="$PWD/.work/tmp" BLOOD_COLOR=never
sh bootstrap/buildlib-tasks build.xsh run apps/build
```

Staged checks (from `.work/chain/apps-ws`, verified compiler + per-worktree
std-store copy):

```sh
(cd .work/chain/apps-ws && env BLOOD_STD_STORE="$OLDPWD/.work/chain/dev-std-store" \
    BLOOD_OBJ_CACHE=0 "<CACHE>/devbuild/entries/<identity>/stage4" \
    --db "$OLDPWD/.work/chain/db-libs-check" --json check)
(cd .work/chain/apps-ws && env BLOOD_STD_STORE="$OLDPWD/.work/chain/dev-std-store" \
    BLOOD_OBJ_CACHE=0 "<CACHE>/devbuild/entries/<identity>/stage4" \
    --db "$OLDPWD/.work/tmp/db-test-final3" --json test bxsh)
```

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

## Package tests (fresh DB, staged workspace)

`stage4 --db .work/tmp/db-test-final3 --json test bxsh` (uncached fresh DB):
`passed 381, failed 0` (includes the four new `runtime_fs_prims_*` tests; ran twice, final run on the final tree).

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

Command (before and after):

```sh
python3 <MAIN>/scripts/frontier.py run \
  --candidate "$WT/.work/chain/out/xsht" --candidate-xsh "$WT/.work/chain/out/xsh" \
  --source <MAIN>/.work/xsh-ref --reference-dir "$WT/apps/bxsh/compat/reference/native" \
  --file tests/xsh/stdlib/fs_prims.xsh \
  --file core/tests/test-uu-cp-2.xsh --file core/tests/test-uu-cp-3.xsh \
  --file core/tests/test-uu-cp-4.xsh --file core/tests/test-uu-cp-5.xsh \
  --file core/tests/test-gnu-cp.xsh --file core/tests/test-bb-cp.xsh \
  --file core/tests/test-uu-chgrp.xsh --file core/tests/test-uu-chown.xsh \
  --file core/tests/test-uu-mktemp.xsh --file core/tests/test-uu-mknod.xsh \
  --file core/tests/test-uu-df.xsh --file core/tests/test-uu-shred.xsh \
  --timeout 30 --jobs 8 --memory-mb 1024 --out-dir "$WT/.work/frontier/targeted-after2"
```

Sweep results (622 ids across the 13 files, `--timeout 30 --jobs 8 --memory-mb 1024`):

| Run | matched | differ | refused | timeouts excluded | elapsed |
| --- | --- | --- | --- | --- | --- |
| before (base main binaries) | 195 | 427 | 0 | 3 | 91.47 s |
| after (final binaries) | **536** | 86 | 0 | 15 | 319.01 s |

Per file (matched before → after of total ids):

| File | Total | Match before | Match after |
| --- | --- | --- | --- |
| `core/tests/test-uu-cp-3.xsh` | 80 | 21 | 78 |
| `core/tests/test-uu-cp-2.xsh` | 80 | 27 | 75 |
| `core/tests/test-uu-cp-4.xsh` | 74 | 23 | 70 |
| `core/tests/test-uu-cp-5.xsh` | 49 | 18 | 40 |
| `core/tests/test-gnu-cp.xsh` | 59 | 21 | 35 |
| `tests/xsh/stdlib/fs_prims.xsh` | 50 | 17 | 47 |
| `core/tests/test-uu-df.xsh` | 63 | 15 | 50 |
| `core/tests/test-uu-mktemp.xsh` | 46 | 16 | 36 |
| `core/tests/test-uu-shred.xsh` | 30 | 12 | 26 |
| `core/tests/test-uu-chown.xsh` | 31 | 7 | 23 |
| `core/tests/test-uu-chgrp.xsh` | 25 | 8 | 21 |
| `core/tests/test-bb-cp.xsh` | 23 | 2 | 23 |
| `core/tests/test-uu-mknod.xsh` | 12 | 8 | 12 |

Per primitive (run-23 `receipts/p2f-classification/run-23-data/classification.tsv.gz`,
rows inside the 13 targeted files):

| Primitive | Run-23 rows (all files) | Sweep rows | After match |
| --- | --- | --- | --- |
| `fs.copy_file` | 243 | 226 | 206 |
| `fs.set_owner` | 47 | 41 | 39 |
| `fs.mknod` | 39 | 33 | 32 |
| `fs.mounts` | 31 | 30 | 27 |
| `fs.fsync` | 27 | 7 | 7 |
| `fs.rename_noreplace` | 13 | 6 | 6 |
| `fs.statvfs` | 5 | 1 | 1 |
| `fs.data_ranges` | 1 | 1 | 1 |

Remaining `differ` rows after the sweep (86):

- `timeout/candidate` 15 (all `core/tests/test-gnu-cp.xsh` "watchdog expired"
  log tests; the longer-timeout rerun was started but terminated by the
  wind-down, so these are not claimed as matches).
- `outcome/passed-to-failed` 48: unfixed applet/adjacent gaps, e.g. `fs.setuid`
  unsupported (`test_gnu_cp_parent_perm_log`), `fs.link` overwrite semantics
  (`test_gnu_cp_link_preserve_log`, `test_gnu_cp_preserve_link_log`), `id`
  applet failures in `test-uu-chown.xsh` (7), `cp -t` / attributes-only /
  duplicate-file / seen-file cases in `test-uu-cp-2/3/4/5.xsh`, `df`
  block-size option cases (3), `mktemp` dir-permission cases (2), `shred`
  cases (3), `fs_prims` follow_symlinks link test (1).
- `error/memory-limit` 1 (`test_gnu_cp_sparse_log`), `error/trap-integer_overflow`
  1 (`test_set_times_sec_and_nsec_…`, pre-existing `xa_file_time_of` trap),
  `failure-class-only` 3, `outcome/failed-to-passed` 2 (chgrp preserve_root
  host cases), `host-blocked/failed` 16 (non-UTF-8 paths/tmpdir on Darwin).

## Landing gate — latest protected baseline (8,637 ids)

Command:

```sh
python3 <MAIN>/scripts/frontier.py run \
  --candidate "$WT/.work/chain/out/xsht" --candidate-xsh "$WT/.work/chain/out/xsh" \
  --source <MAIN>/.work/xsh-ref --reference-dir "$WT/apps/bxsh/compat/reference/native" \
  --protected-baseline <MAIN>/apps/bxsh/compat/frontier/baseline.json \
  --timeout 30 --jobs 8 --memory-mb 1024 --out-dir "$WT/.work/frontier/protected-gate"
```

**Not completed in this session.** The protected-only gate was started with
the exact command above (`--timeout 30 --jobs 8 --memory-mb 1024`), but the
host was heavily loaded (load average ~32 on 18 cores from concurrent lanes)
and the process was terminated by the campaign wind-down before it wrote
`run.json`. No protected-gate numbers (matched/refused/differ/timeouts/
regressed) are claimed; the captain must rerun the gate after the host
restart. No `protected.regressed` or `problems` result exists yet.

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
