# Lane record-types — typed builtin records for the strict dynamic-boundary rule

Branch `lane/record-types`, base `6e3a1f7c`.

## What changed

- `apps/bxsh/src/checker.blood`
  - Added the reference record schemas missing from `add_builtin_record_fields` (split into
    `add_extra_builtin_record_fields` to keep the function's local count bounded): `LinuxReceivedMessage`
    (with `size`, `address`, `flags`, `control`, `rights_closed`), `LinuxSocketAddress`,
    `LinuxControlMessage`, `LinuxAcceptedSocket`, `LinuxSgIo`, `LinuxAtaResult`, `LinuxAtaSmartStatus`,
    `LinuxStorageCandidate`, `LinuxCpuSample`, `LinuxDiskSample`, `LinuxProcessSample`, `LinuxSample`,
    `LinuxRfkill`, `LinuxNamespace`, `LinuxFsck`, `LinuxSystemVSemaphoreElement`, `UnixPollEntry`,
    `FsRootFilesystemStats`, `FsRemoveManifestResult`, `ProcessScheduler`, `ProcessSchedulerRange`,
    `ProcessIoPriority`, `UnixLoggedProcessGroup`, `UnixKillAllResult`, `MeasuredCommand`, `PatchResult`.
  - Aligned existing records: `LinuxMeminfo`/`LinuxMemInfo` adds `sreclaimable`; `ProcessEntry` adds
    `user_ticks` and `vsize_bytes`; alias branches (`LinuxSocketAddress`/`AddressRecord`,
    `LinuxAcceptedSocket`/`AcceptRecord`, `UnixId`/`Identity`, `UnixGroupId`/`IdentityGroup`,
    `ProcessPort`/`PortEntry`, `MeasuredCommand`/`MeasureRecord`, `UnixWindowSize`/`WindowSize`).
  - Typed module results that fell back to `Any`: `linux.recvfrom` (LinuxReceivedMessage),
    `linux.getsockname`/`getpeername` (LinuxSocketAddress), `linux.accept` (LinuxAcceptedSocket),
    `linux.sg_io`/`sg_io_command` (LinuxSgIo), `linux.ata_*` (LinuxAtaResult/LinuxAtaSmartStatus),
    `linux.storage_candidates` (List[LinuxStorageCandidate]), `linux.sample`, `linux.fsck`,
    `linux.root_device`, `linux.posix_*`, `linux.system_v_semaphore_element`, `linux.dmesg`,
    `linux.rfkill_list`, `linux.meminfo` (canonical LinuxMemInfo), `unix.poll_fds` (List[UnixPollEntry]),
    `fs.root_install_file`, `fs.root_install_file_sha256` (Digest), `fs.remove_manifest`.
    `linux.modules`/`disk_usage`/`dmesg`/`rfkill_list` stay typed as lists to match the candidate
    runtime's list representation (`List.collect()` is supported).
  - Fixed `FsRoot` method results: `read_chunks` -> `Result[Stream[Bytes], Error]`,
    `filesystem_stats` -> `Result[FsRootFilesystemStats, Error]`, `write_atomic`/`syncfs` ->
    `Result[Unit, Error]`, `metadata` -> `FsEntry`.
  - `cli.parse`/`parse_full` with a non-literal schema now return a `Record` (not `Any`), so
    `dynamic.get(...)` is a method call on `Record` instead of an unchecked `Any` receiver.
- `apps/bxsh/src/lower.blood`
  - The exit-unwind epilogue now guards defers with the runtime defer-count slot
    (`emit_cleanup_actions` count check no longer limited to primary cleanups), so a `defer`
    lexically after an early `exit` from a callee is not executed unregistered. This was exposed
    by `core/tests/test-smartctl.xsh` once the storage record types let the test file compile
    (`defer unix.close_fd(fd)` after a failed `unix.open_fd` in `main`, exit from `finish`).
- `apps/bxsh/tests/record_types_tests.blood`
  - Focused checker tests for typed Linux receive/storage/sampling records, FsRoot chunks/stats,
    `unix.poll_fds`, dynamic-schema `cli.parse`, and negative type-mismatch controls.

## Commands and results

Build (shared store HIT, identity `23bbda29cabbb774133e1eae8dc5eb7200ef6efbce6c4a430de88f5794247ca0`):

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

- `stage4 --json check`: `ok: true`, `diagnostics: []`.
- `stage4 --json test bxsh`: `ok: true`, picked 476, passed 476, failed 0, skipped 0.

Targeted frontier (15 files: the 14 files with dynamic-boundary rows plus
`tests/xsh/stdlib/linux_sampling.xsh`):

```sh
python3 /Users/josh/repos/laputa-systems/transfusion/scripts/frontier.py run \
  --candidate "$PWD/.work/chain/out/xsht" --candidate-xsh "$PWD/.work/chain/out/xsh" \
  --source /Users/josh/repos/laputa-systems/transfusion/.work/xsh-ref \
  --baseline /Users/josh/repos/laputa-systems/transfusion/apps/bxsh/compat/frontier/baseline.json \
  --jobs 4 --timeout 120 --memory-mb 4096 --out-dir "$PWD/.work/tmp/frontier-targeted2" \
  --file tests/xsh/stdlib/linux_net.xsh --file tests/xsh/stdlib/linux.xsh \
  --file tests/xsh/stdlib/linux_storage.xsh --file tests/xsh/stdlib/linux_netlink_fake.xsh \
  --file tests/xsh/stdlib/fs_root_methods.xsh --file tests/xsh/stdlib/fs_root_search_permissions.xsh \
  --file tests/xsh/stdlib/hash_stream.xsh --file tests/xsh/stdlib/process_prims.xsh \
  --file tests/xsh/stdlib/cli_constants.xsh --file core/tests/test-nc.xsh \
  --file core/tests/test-traceroute.xsh --file core/tests/test-procps.xsh \
  --file core/tests/test-smartctl.xsh --file formal/tests/scripts/test-check-fresh.xsh \
  --file tests/xsh/stdlib/linux_sampling.xsh
```

Results: `protected.regressed == []`, `problems == []`, protected in scope 190/190 matched
(186/186 dynamic-boundary rows + 4 previously refused rows that now pass), `refused == 0`,
targeted rows 283 total: 196 matched, 87 differ (all outside the protected baseline scope and
pre-existing unrelated causes; 0 newly failing vs the wave5-gate snapshot).

### Before / after per file (dynamic-boundary rows from `wave5-gate-frontier.tsv`)

| file | refused before | matched after |
|---|---:|---:|
| core/tests/test-nc.xsh | 24 | 24 |
| core/tests/test-procps.xsh | 36 | 36 |
| core/tests/test-smartctl.xsh | 19 | 19 |
| core/tests/test-traceroute.xsh | 13 | 13 |
| formal/tests/scripts/test-check-fresh.xsh | 3 | 3 |
| tests/xsh/stdlib/cli_constants.xsh | 3 | 3 |
| tests/xsh/stdlib/fs_root_methods.xsh | 17 | 17 |
| tests/xsh/stdlib/fs_root_search_permissions.xsh | 1 | 1 |
| tests/xsh/stdlib/hash_stream.xsh | 3 | 3 |
| tests/xsh/stdlib/linux.xsh | 11 | 11 |
| tests/xsh/stdlib/linux_net.xsh | 26 | 26 |
| tests/xsh/stdlib/linux_netlink_fake.xsh | 5 | 5 |
| tests/xsh/stdlib/linux_storage.xsh | 19 | 19 |
| tests/xsh/stdlib/process_prims.xsh | 6 | 6 |
| **total** | **186** | **186** |

### Sub-cause table

| family | fix | rows |
|---|---|---:|
| Linux socket/recvfrom fields (`flags`, `control`, `rights_closed`, socket address) | LinuxReceivedMessage/ControlMessage/SocketAddress/AcceptedSocket schemas and canonical results | 98 |
| Linux storage records | LinuxSgIo/AtaResult/AtaSmartStatus/StorageCandidate + sg_io/ata_*/storage_candidates results | 38 |
| Linux sample / process entries | LinuxSample/Cpu/Disk/ProcessSample, ProcessEntry fields, sample result | 36 |
| FsRoot + hash stream/chunks | read_chunks/filesystem_stats/write_atomic/syncfs/metadata, fs.root_install_file(_sha256)/remove_manifest, FsRootFilesystemStats/FsRemoveManifestResult | 21 |
| Unix poll_fds | UnixPollEntry + unix.poll_fds result | 9 |
| CLI dynamic schema | cli.parse returns Record instead of Any | 3 |
| Linux misc module results | dmesg/rfkill_list/fsck/namespace/meminfo/list results | 11 |

Oracles (run from `/Users/josh/repos/laputa-systems/transfusion`, candidate dir
`<WT>/.work/chain/out`):

- s1: 7/7 match, `pass: true`, `problems: []`.
- x12a: 2/2 match, `pass: true`, `problems: []`.
- argv: 12/12 match, `pass: true`, `problems: []`.

## Negative controls

- 192 rows flipped from refused/differ to match; 0 rows that matched in the wave5 snapshot
  became non-matching in the targeted files.
- Record tests include negative controls: assigning `Str` to `got.flags`, `snapshot.processes.len()`,
  `chunks[0]`, `ready[0].events`, and `parsed.jobs` are all rejected with `check.type-mismatch`.

## Remaining gaps

- Targeted frontier still has 87 differing rows in the 15 files; all are outside protected baseline
  scope and pre-existing unrelated runtime/fake/process-list gaps (verified none newly failing vs
  the wave5 snapshot). The brief-listed `test-stty.xsh`, `test-uu-stty.xsh`, `test-udevadm.xsh`,
  and `pattern-conditionals.xsh` rows are `outcome/passed-to-failed` runtime cases, not
  `check.dynamic-boundary`.
- No full strict-v2 sweep was run (captain runs the pair); no `docs/roadmap.md` or shared script edits.
- The exit-unwind guard covers the direct-root defer-count slot used by the exposed smartctl case;
  broader conditional-defer/exit combinations were not audited in this lane.
