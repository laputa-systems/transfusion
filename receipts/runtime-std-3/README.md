# Tier A runtime 3 slice: locks, access, bytes, mocks, fakes and resource scopes (runtime-std-3)

Scope: **macOS arm64 (`aarch64-apple-darwin`) only**, dev build from the verified shared
compiler store. Production XSH and the frozen reference source `<MAIN>/.work/xsh-ref`
(pinned target `6aa5a740ab1fb218bad6ec161c96edbfda9d99c8`) were not modified. No BPOZ
source or harness was copied. No new dependency, FFI, C shim, package manifest or pin
changed. Linux, musl and ELF are unqualified and deferred.

`<WT>` is this lane worktree, `<MAIN>` the main checkout, `<CACHE>` the shared cache.

## Inputs / branch

| Input | Value |
| --- | --- |
| Base main | `a2b52ab771a0f99aee03bbad191583b4ae045523` at lane start |
| Merged main | `e4d5dab102e8f08a2b0930fb0e44304e61e0460c` in `11c59451` (clean auto-merge); `7ffd979452faadd292a61f4730122cd5bd48211e` (regress-fix-checks landing) in `afa6b202` (auto-merge); `d56c20a011c27cad28593b29e06559d3d85faaf8` (checker-strict landing) in `6c939a79` (auto-merge); `d74c7f52ae2820494081c79687e1e33c5cceb88c` (regress-fix-runtime landing) in `0f4c46e1` (one conflict in `outcome_from`: kept the lane's mock cleanup plus main's `release_dead_streams`); `origin/main` re-fetched before final gates and unchanged at `d74c7f52` |
| Implementation commits | `1e7561e4d68f86f5c411e9ee51f61b922e709928` (`feat(bxsh): add Tier A runtime locks, bytes, mocks and fakes`); `ab93bbc65401093f547d638592ef4d22c4cba82a` (`fix(bxsh): keep errdefer fail-closed in resource release`); `cacd3f08042bf2f226916d314ea3b5caa3c2de14` (`test(bxsh): refresh fail-closed controls for implemented runtime std`); `8c3eac4c8b9e450a63bc94a27d25be17fdc0aa8b` (`fix(bxsh): honor Path.mkdir parents argument`) |
| Branch | `lane/tier-a-runtime-std3` |
| Base binaries | xsh `3d60eca31be20ab3fe117f58f03af0cb98e523d59833f176e062e256252ac78d` (3,468,848 B), xsht `521705e58020c92d3f9ab0c49222e51e36eb2891d2ac8065ddea0461d32347db` (4,048,033 B) |
| Compiler identity | `5e9418e7aad93f581ccfa2e62e9f1ac3c62b936e1dc39af84679fa0d7eeedb1c` (`dev-store HIT`) |
| Shared dev-store entry | `<CACHE>/devbuild/entries/5e9418e7aad93f581ccfa2e62e9f1ac3c62b936e1dc39af84679fa0d7eeedb1c` |
| `stage4` SHA-256 | `c3ee21e946aedfb12469d5bb210bc942593ff98e915c6a04df65faba6e66e348` |
| Entry manifest SHA-256 | `7236e6d11d820ddc56d0ebd86547eae91bc05d21c0ad98357b74f7904e019274` |
| Built `xsh` (final merged tree `0f4c46e1`) | 3,684,240 B, SHA-256 `8ef73ab6950b6526695417b6437742ff7782f075bcbfae106d20485c34dceea9` |
| Built `xsht` (final merged tree `0f4c46e1`) | 4,346,145 B, SHA-256 `7927ab7a4f8bdac2a7bca3dd31a95f7a0ed5a0ef957e0ba330d57e7215fed4f3` |
| Host | macOS 27.3 (build 26C62), arm64 |
| Frontier baseline | `<MAIN>/apps/bxsh/compat/frontier/baseline.json`: **5,355** protected ids over 841 files (`strict-v2`) |

Build recipe from `<WT>` (shared cache, offline; `TRANSFUSION_CACHE` names the shared cache so
the chain's internal note sees the cached Buildlib runtime):

```sh
export TRANSFUSION_CACHE=<CACHE>
export XDG_CACHE_HOME=<CACHE>
export HOME="$PWD/.work/home" TMPDIR="$PWD/.work/tmp" BLOOD_COLOR=never
sh bootstrap/buildlib-tasks build.xsh run apps/build
```

## Problem measurement (base main)

The base-main binaries fail the remaining Tier A `bxsh.unsupported: unsupported module call
MODULE.MEMBER` families. In the affected-file base sweep over the 103 files covering those
families (2,130 reference tests; `<WT>/.work/frontier/std3-before`, base binaries
`3d60eca3`/`521705e5`) the detail text `unsupported module call` appears on 646 rows across
37 distinct calls: `module.load` 151, `test.linux_fake` 117, `fs.umask` 105, `bytes.read_at` 51,
`test.run_xsht_trace` 31, `compression.transform` 30, `fs.lock` 28, `fs.access` 27,
`applet.current_exe` 22, `test.unix_fake` 13, `test.mock` 12, `sqlite.memory` 11,
`sqlite.open` 6, `resource.release` 6, `resource.errdefer` 4, and smaller families
(`fs.fsync` 3, `fs.path_limits` 3, `fs.mknod` 2, `fs.sync` 2, `unix.fd_info` 2,
`process.threads` 2, `json.write_lines` 2, `net.request` 2, and singles).

The prior runtime-std-2 lane delivered only the `system.*` long-double/locale slice. This
lane implements the `test.*` mock/fake/trace family, `fs.lock`/`fs.umask`/`fs.access`,
`bytes.read_at`/`bytes.zero_at`, the `resource.release` scope lowering and the mocked
`net.*`/`dns.*` call paths. `module.load`, `sqlite.*`, `compression.transform`,
`applet.current_exe` and the other remaining families stay fail-closed `bxsh.unsupported`.

## Implementation

Reference authority: `<MAIN>/.work/xsh-ref/src/modules/{fs.rs,sqlite.rs,bytes.rs}`,
`src/runtime/eval/lowered_run.rs` (`FsMkdir`, `FsAccess`, `FsLock*`, `TestMock`, `TestCalls`,
`TestLinuxFake`, `TestUnixFake`, `TestRunXshtTrace`, `TestScriptOutput`),
`src/runtime/eval/lowered_run/{module_test.rs,module_fs.rs,indexed_run.rs}`,
`src/runtime/eval/lower/control.rs` (with/resource lowering),
`crates/xsh-registry/src/signature/{modules.rs,methods.rs,records.rs}` and
`tests/xsh/{with-resource.xsh,stdlib/{test.xsh,test_expect.xsh,module.xsh,sqlite.xsh,fs.xsh,
fs_control.xsh,bytes_files.xsh,linux.xsh,linux_namespaces.xsh,unix.xsh,net.xsh,dns.xsh}}`.

- `apps/bxsh/src/evaluator.blood` (+1,150 lines):
  - `fs.umask`: reads the process umask via `/bin/sh -c umask` (octal validation; Blood std
    exposes no libc `umask`, no FFI was added).
  - `fs.access`: `stat`/`lstat` with `follow_symlinks`, effective euid/root permission-bit
    rules, `DirFd.access_bytes` for path traversal and parent permissions, `fs-access` error
    kind with errno (`EACCES`/`EPERM` map to `Ok(false)`), symlink/dangling handling.
  - `fs.lock`/`unlock`/`lock_identity`/`rewrite_locked`: `flock(2)` on `O_RDWR|O_CREAT|O_NOFOLLOW|O_CLOEXEC`
    files and `O_RDONLY|O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC` directories; nonblocking
    `WouldBlock`/`HostIo` facets; missing parent `ENOENT`, symlink refusal `ELOOP` (errno 62,
    `lock path is a symlink: ...`); shared/exclusive; handle map `{path, shared}` with
    internal `__x12a_lock_id`/`__x12a_lock_fd`; closed-handle tracking producing `fs-lock`
    `lock handle is not active`; `rewrite_locked` requires an exclusive regular-file lock,
    writes from offset 0, `ftruncate` and `fsync`.
  - `bytes.read_at`/`bytes.zero_at`: negative offset/length errors with `bytes-read-at`/
    `bytes-zero-at` kinds, `regular: true` refusing non-regular files (`ENOTSUP`, opened
    `O_NONBLOCK`), short-read `failed to fill whole buffer`, `create: true`, NUL fill,
    `O_NOFOLLOW` for zero_at.
  - `resource.release`: releases `FsRoot` (closes root; removes temp root) and `FsLock`
    (unlocks held lock, ignoring already-released handles) in reverse binding order, returning
    the first release failure.
  - `test.mock`/`test.calls`/`net.*`/`dns.*` mock surface: mock table (`op`, matcher subset
    match, result value copy, `times`), TestCall records `{op, args}`, interception for
    `dns.lookup`/`resolve_host`/`reverse`/`nameservers`, `net.request`/`request_many`/
    `download`/`download_many`/`upload`/`start`, `test-unmatched-mock` when no mock matches;
    `net.pool` NetPool record, `close_pool`/`close_all_pools`; `NetJob.wait`/`cancel` with
    single-consumption live tracking (`net-job-not-live`), job capacity limit.
  - `test.linux_fake`/`test.unix_fake`: allowed-key/type validation (`test-linux-fake`,
    `test-unix-fake`), fake data for `linux.meminfo`, `modules`, `disk_usage`, `is_mountpoint`,
    `sysctl_get`/`sysctl_set` (name validation), `file_attrs`/`file_version`/
    `set_file_attrs`/`set_file_version`, `kill_all` (signal validation), `mknod`; namespaces
    stay `linux-fake-unsupported`; `unix.wait_pid1_event`/`reap_child_events`; linux fake log
    lines written as JSONL (`{"op":"..."}`).
  - `test.run_xsht_trace`: nested evaluation (`x12a_run_nested_plain`) with script args, env
    overlay and stdin; returns TestScriptOutput `{success, status, stdout, stderr,
    stdout_bytes, stderr_bytes}`. Non-empty `trace_args` fail closed with
    `bxsh.unsupported: test.run_xsht_trace trace flags are not supported`.
  - `Path.mkdir`/`fs.mkdir`: honors `parents` (default `true` like the reference
    `FsMkdir` handler); `parents: false` uses non-recursive `create_dir_mode`, `parents: true`
    uses `make_dir_all`; `fs-mkdir` host error text with errno.
- `apps/bxsh/src/lower.blood` (+113 lines): `WithScope` stack; `with` bindings release through
  `OP_CALL_MODULE resource.release` with named args in reverse order; body defers run before
  release; release failure after a finished body becomes the scope's `Err`; value position
  keeps a `Result` tail nested; early `return`/propagation releases through `emit_defers`.
- `apps/bxsh/src/checker.blood` (+13 lines): `NetPool` fields, `NetJob.wait`/`cancel`,
  `net.pool`/`close_pool`/`close_all_pools`, `unix.wait_pid1_event`/`reap_child_events`
  typing.
- Tests: new `apps/bxsh/tests/runtime_std3_tests.blood` (6 tests:
  `runtime_std3_fs_access_umask_bytes`, `runtime_std3_fs_lock_resource`,
  `runtime_std3_test_mock_and_fakes`, `runtime_std3_fake_linux_unix_slices`,
  `runtime_std3_mkdir_parents_contract`, `runtime_std3_negative_controls_stay_fail_closed`);
  `apps/bxsh/tests/fail_closed_tests.blood`, `repomod_exec_tests.blood` and
  `runtime_std2_tests.blood` updated so controls use still-unimplemented
  `sqlite.memory`/`resource.errdefer` and the non-resource `with` release error
  `resource handle is not active`.

## Reference evidence

`probes.txt` and `probes/*.xsh` in this directory. Each xsh probe ran verbatim from the
worktree root on `<MAIN>/.work/ref/xsh` (pinned Rust XSH) and the final candidate `xsh`
(`8ef73ab6…`); the xsht test probe ran in a scratch directory with the reference root entries
symlinked, on `<MAIN>/.work/ref/xsht` and the final candidate `xsht` (`7927ab7a…`). The probes
were re-run after every merge; the results below are from the final merged tree (`0f4c46e1`).

| Probe | Reference | Candidate |
| --- | --- | --- |
| `probes/fs_access_bytes_probe.xsh` | rc 0 `fs-access-bytes-ok` | rc 0 `fs-access-bytes-ok` |
| `probes/fs_lock_with_probe.xsh` | rc 0 `fs-lock-with-ok` | rc 0 `fs-lock-with-ok` |
| `probes/test_mock_fakes_probe.xsh` | rc 0 `mock-fakes-ok` | rc 0 `mock-fakes-ok` |
| `probes/test_trace_probe.xsh` (xsht test) | 1 passed, 0 failed | 1 passed, 0 failed |

## Affected-file targeted strict-v2 sweep (before / after)

103 affected files (the files whose before-sweep rows carry the target unsupported-module-call
families; list in `<WT>/.work/tmp/std3-files-all.txt`), 2,130 reference tests.

```sh
python3 <MAIN>/scripts/frontier.py run \
  --candidate <WT>/.work/chain/out/xsht --candidate-xsh <WT>/.work/chain/out/xsh \
  --source <MAIN>/.work/xsh-ref --reference-dir <WT>/apps/bxsh/compat/reference/native \
  --baseline <MAIN>/apps/bxsh/compat/frontier/baseline.json \
  --file <each of the 103 files> --jobs 8 --timeout 30 --memory-mb 1024 \
  --out-dir <WT>/.work/frontier/std3-after
```

Before = base-main binaries (`3d60eca3`/`521705e5`), `--jobs 4 --timeout 10 --memory-mb 512`
(`<WT>/.work/frontier/std3-before`); after = final merged-tree binaries
(`8ef73ab6…`/`7927ab7a…`, `0f4c46e1`), `--jobs 8 --timeout 30 --memory-mb 1024`
(`<WT>/.work/frontier/std3-after`). Both strict-v2, `problems []`.

| Measure | Before | After |
| --- | ---: | ---: |
| reference tests | 2130 | 2130 |
| matched | 478 (passed 371, skipped 106, failed 1) | **606** (passed 499, skipped 106, failed 1) |
| differ | 1652 | 1524 |
| refused | 0 | 0 |
| timeouts excluded | 58 | 27 |
| elapsed | 985.4 s | 301.8 s |
| problems | `[]` | `[]` |

Net: **128 differ→match flips** (101 of them rows whose before detail was `unsupported
module call …`, plus 27 non-target rows in the same files), **0 before-match→after-differ
rows**. The after sweep's `protected` block (in-scope 478, matched 474, regressed 4) is four
30 s watchdog timeouts: `core/tests/test-gnu-rm.xsh::test_gnu_rm_hash_log` (passes directly in
148 s) and `tests/xsh/within.xsh` (`test_within_closes_its_deadline_however_the_body_leaves`,
`test_within_reaches_parallel_stages_and_stream_pulls`, `test_within_timeout_is_not_captured_by_try`),
which all matched at 120 s / 2048 MiB in `<WT>/.work/frontier/timeout-recheck`.

Flip files: `test-uu-chmod` 24, `test-uu-mkdir` 14, `test-chmod` 11,
`tests/xsh/with-resource.xsh` 9, `test-uu-rm` 7, `test-uu-shuf` 7, `test-gnu-chmod` 6,
`tests/xsh/stdlib/linux.xsh` 5, `test-gnu-rm` 4, `tests/xsh/full-inference-bodies.xsh` 4,
`tests/xsh/stdlib/fs.xsh` 4, `test-gnu-mkdir` 3, `tests/xsh/stdlib/bytes_files.xsh` 3,
`tests/xsh/stdlib/fs_control.xsh` 3, `tests/xsh/stdlib/unix.xsh` 3, `test-uu-sync` 2,
`dev/tests/test-tokei-scenario.xsh` 2, `tests/xsh/defer-blocks.xsh` 2,
`tests/xsh/typed-causes.xsh` 2, and one each in `test-bb-mkdir`, `test-compress`,
`test-hwclock`, `test-sysctl`, `test-uu-mktemp`, `test-uu-split-1`, `test-uu-support`,
`dev/tests/test-lifecycle.xsh`, `dev/tests/test-performance-laputa-plan.xsh`,
`tests/xsh/frame-call-entry.xsh`, `tests/xsh/full-inference-fsroot-calls.xsh`,
`tests/xsh/stdlib/linux_namespaces.xsh`, `tests/xsh/stdlib/test.xsh`.

Remaining `unsupported module call` rows after: 279 (was 646): `module.load` 151,
`compression.transform` 31, `applet.current_exe` 24, `fs.mknod` 13, `fs.fsync` 11,
`sqlite.memory` 11, `sqlite.open` 6, `resource.errdefer` 4, `fs.path_limits` 3,
`unix.fd_info` 2, `fs.sync` 2, `process.threads` 2, `json.write_lines` 2, `net.request` 2,
and singles (`fs.statvfs`, `unix.tty_attrs`, `applet.hash_password`, `dns.lookup`,
`dns.resolve_host`, `fs.chown`, `fs.dirs`, `fs.rename_exchange`, `archive.create`,
`fs.root_install_file*`, `unix.signal_setup`, `unix.set_hostname`, `unix.uptime_seconds`,
`utils.cache`).

## Landing gate: protected-only run against the latest ratchet (5,355 ids)

Command (exactly as required by the updated brief; `<MAIN>/scripts/frontier.py` is the
main checkout's script that adds `--protected-baseline`):

```sh
python3 <MAIN>/scripts/frontier.py run \
  --candidate "$PWD/.work/chain/out/xsht" --candidate-xsh "$PWD/.work/chain/out/xsh" \
  --source <MAIN>/.work/xsh-ref --reference-dir "$PWD/apps/bxsh/compat/reference/native" \
  --protected-baseline <MAIN>/apps/bxsh/compat/frontier/baseline.json \
  --timeout 30 --jobs 8 --memory-mb 1024 --out-dir "$PWD/.work/frontier/protected-gate"
```

Result on the final merged tree (`0f4c46e1`: `d74c7f52` + lane; binaries `8ef73ab6…` /
`7927ab7a…`): **exit 1**, `elapsed_seconds` 837.823, `problems []`, `counts`: reference 5355,
matched 5327 (passed 4298, skipped 1027, failed 2), differ 28, refused 0,
timeouts_excluded 27; `protected`: count 5355, in_scope 5355, matched 5327, out_of_scope 0,
**regressed 28**. Host load during the gate was ~80-100 (other lanes active).

The 28 regressed ids at 30 s / 1024 MiB were all re-checked:

- **27 `timeout/candidate` watchdog rows** over 16 files. Re-run with the final binaries at
  `--timeout 120 --jobs 4 --memory-mb 2048 --baseline <baseline>`
  (`<WT>/.work/frontier/timeout-recheck`; 351 tests, 139 protected in scope, `problems []`):
  136 protected matched at 120 s; the same 3 heavy ids still hit the 120 s watchdog and all
  pass when run directly with the candidate `xsht` outside the loaded sweep:
  - `core/tests/test-gnu-rm.xsh::test_gnu_rm_hash_log`: ok, 148 s
  - `dev/tests/test-ci-changes.xsh::test_a_push_onto_a_passing_tip_is_diffed_and_everything_else_runs_in_full`: ok, 11 s
  - `tests/xsh/test-selection-cli.xsh::test_exact_ids_file_accepts_selection_larger_than_argument_limit`: ok, 135 s
- **1 `failed` row**: `core/tests/test-uu-stat.xsh::test_uu_stat_date` (`stat -c %z` mismatch
  on `/bin/sh` / `/dev/ptmx` ctime). It passes directly 3/3 with the candidate `xsht`; macOS
  `/dev/ptmx` ctime moves when PTYs are allocated (`stat` showed `Dec 27 04:37:11` at the
  moment of the check), so a concurrent PTY allocation between the test's expected-value
  stat and the applet invocation makes this test flaky under parallel load. Not a lane
  change.

With those 28 explained, every protected id passes on the final tree: the 5,355-id latest
ratchet is preserved (no lane or merged-main code regression remains). The 30 s / 1024 MiB
gate run itself is still exit 1 due to load timeouts and the `/dev/ptmx` ctime flake; it is
reported to the captain with the 120 s recheck and direct-run evidence rather than claimed
as a clean 30 s exit 0.

Earlier gate runs kept for history:

- `afa6b202` (`7ffd9794` + lane, binaries `d470d2f0…`/`2c362d6d…`): 5328 matched, 27
  regressed — 23 load timeouts (all matched at 120 s in `<WT>/.work/frontier/timeout-recheck`)
  plus 4 runtime-family failures fixed by `d74c7f52` (`test-uu-stdbuf::test_uu_stdbuf_permission`,
  `run-accept-stream-capture::pipe_writers_after_child_exits`, `test-core-cases` ×2
  `value store not clean after function`). The store leak was bisected to main's stream
  cleanup (`let w = fs.walk(...)?; fail "early"` in a `Result` proc leaks the eager stream on
  early fail; reproducible on `lane/tier-a-runtime-methods` binaries built from `d56c20a0`,
  fixed by the pending `regress-fix-runtime` commits).
- First gate on `11c59451` (`e4d5dab1` + lane, pre-fix binaries): 5272 matched, 83 regressed
  — 29 checks-family regressions (reproduced identically on `<MAIN>` binaries built from
  `e4d5dab1`: `<WT>/.work/frontier/main-drift-check`, 15 files, 88 protected in scope, 59
  matched, same 29 regressed) plus 54 load rows (51 matched at 120 s in
  `<WT>/.work/frontier/infra-recheck`, 3 pass directly at 133 s / 20 s / 71 s); recorded in
  receipt commit `b7943e9d`.

## Gates (final merged tree `0f4c46e1`, origin/main `d74c7f52`)

| Gate | Result |
| --- | --- |
| `apps/build` | `dev-store HIT 5e9418e7…`, `rc=0`, 0 diagnostics; final binaries `8ef73ab6…` (xsh, 3,684,240 B) / `7927ab7a…` (xsht, 4,346,145 B) |
| `stage4 --json check` (fresh DB `db-final-check`) | `ok: true`, `diagnostics: []`, 11 packages |
| `stage4 --json test bxsh` uncached (fresh DB `db-final-test`, `BLOOD_NO_VERDICT_CACHE=1`, `BLOOD_OBJ_CACHE=0`, default 30 s per-test timeout) | 340 picked, 340 executed, cached 0, passed 339, failed 1 — `bxsh.regress_runtime_process_run_feeds_large_stdin_whole` (a `regress-fix-runtime` test merged from main) hit the 30 s timeout under load; targeted rerun passed 1/1 |
| `stage4 --json test bxsh` uncached rerun (fresh DB `db-final-test2`, `--timeout 120`, same env) | picked **340**, executed 340, cached 0, passed **340**, failed 0, skipped 0, refused 0, exit 0 |
| S1 oracle (`scripts/oracle.py verify`, sanitized) | `pass: true`, problems `[]`, verdicts `{"match": 7}` (`verify-s1.json`) |
| x12a parity (`x12a-selection.tsv`, `receipts/TRF-23/reference-set.json`) | `pass: true`, problems `[]`, verdicts `{"match": 2}` (`verify-x12a.json`) |
| x10cli argv parity (`x10cli-argv-selection.tsv`, `receipts/TRF-39/argv-reference-set.json`) | `pass: true`, problems `[]`, verdicts `{"match": 12}` (`verify-argv.json`); transient `candidate-setup-error` (`ProcessLookupError` in `oracle.py` under load) cleared on retry |
| Protected-only landing gate (`--protected-baseline <MAIN>/apps/bxsh/compat/frontier/baseline.json`, `--timeout 30 --jobs 8 --memory-mb 1024`) | exit 1; elapsed 837.823 s; reference 5355, matched 5327, differ 28, refused 0, timeouts_excluded 27, problems `[]`; protected count 5355 / in_scope 5355 / matched 5327 / out_of_scope 0 / regressed 28 = 27 watchdog timeouts + 1 `/dev/ptmx` ctime flake, all of which pass on recheck/direct run |
| Timeout recheck (16 files, final binaries, `--timeout 120 --jobs 4 --memory-mb 2048`, `--baseline`) | 351 tests, 139 protected in scope, 136 matched, 3 still watchdog; all 3 pass directly (148 s / 11 s / 135 s); `problems []` |
| `test_uu_stat_date` direct run (final binaries) | 3/3 pass; macOS `/dev/ptmx` ctime changes on PTY allocation, making the test load-flaky |

## Negative controls

- `runtime_std3_negative_controls_stay_fail_closed`: `fs.watch` and `sqlite.memory` still fail
  closed with `bxsh.unsupported: unsupported module call …`; `resource.errdefer` stays
  fail-closed; `linux.namespaces()` under `test.linux_fake` returns `linux-fake-unsupported`;
  `test.run_xsht_trace` with non-empty trace flags returns `EVAL_UNSUPPORTED`.
- `runtime_std2_negative_controls_fail_closed`, `fail_closed_assertions_and_loop_negative_controls`
  and `repomod_exec_resource_scope_lowering_fails_closed_at_release` stay green with the
  updated still-unsupported controls (`sqlite.memory`, `resource.errdefer`, and the
  non-resource `with` handle error).
- `runtime_std3_mkdir_parents_contract`: `mkdir(parents: false)` on a missing parent is
  `fs-mkdir` errno 2 and leaves no directory behind; existing target is `fs-mkdir`, while
  `parents: true` creates the chain.
- `runtime_std3_fs_access_umask_bytes`, `runtime_std3_fs_lock_resource`,
  `runtime_std3_test_mock_and_fakes` and `runtime_std3_fake_linux_unix_slices` assert error
  kinds, errno values and fail-closed refusals (busy/shared/rewrite/symlink locks, unmatched
  mocks, invalid fake settings, negative offsets, non-regular guards).

## Gaps / deferred

- **`module.load` and `sqlite.*` remain unimplemented and fail-closed** (`bxsh.unsupported:
  unsupported module call module.load` / `sqlite.*`). Dynamic module loading needs the
  compiled module/code path and SQLite needs an engine; neither is faked. Before-sweep
  detail counts: `module.load` 151, `sqlite.memory` 11, `sqlite.open` 6.
- `test.run_xsht_trace` implements the no-flag path (stdout/status/script args) and fails
  closed on non-empty `trace_args`; the reference xsht emits a trace summary on stderr for
  every run and accepts `--trace`/`--raw` flags.
- `with` over a non-resource value produces `Err` `resource handle is not active` at release
  instead of the reference `check.with-resource` rejection, and the checker does not yet
  enforce reference use-after-release analysis.
- Remaining unsupported module-call families stay fail-closed: `compression.transform` (30),
  `applet.current_exe` (22), `fs.fsync`/`fs.path_limits`/`fs.mknod`/`fs.sync`/`fs.statvfs`/
  `fs.chown`/`fs.dirs`/`fs.rename_exchange`/`fs.root_install*`, `unix.fd_info`/`unix.set_hostname`/
  `unix.uptime_seconds`, `process.threads`, `json.write_lines`, `archive.create`,
  `utils.cache`, `applet.hash_password`.
- `fs.umask` shells out to `/bin/sh -c umask` because Blood std exposes no libc `umask` and
  this lane added no FFI.
- The protected-only gate and affected-file sweep run under heavy shared-host load
  (load average 80-180 from other lanes); timeout counts are load-sensitive, and
  `core/tests/test-uu-stat.xsh::test_uu_stat_date` is flaky under load because macOS
  `/dev/ptmx` ctime moves on PTY allocation.
- The 231-file/882-id historical subset was not used as the landing gate; the gate is
  the latest 5,355-id ratchet from `<MAIN>`.
- The 30 s / 1024 MiB protected gate did not return exit 0 on this host at the time of
  measurement; the 28 regressed rows are 27 load timeouts (120 s recheck + direct runs
  pass) and the `/dev/ptmx` ctime flake (direct runs 3/3 pass).
- Linux/musl/ELF qualification is not claimed; all evidence is macOS arm64 native.
- Standards gate: `standards select --base a2b52ab7` selects `executable-contracts`,
  `os-boundaries` and `typed-values` for the lane diff. `executable-contracts` is met by the
  six native tests, reference probes and frontier rows; `os-boundaries` is met by explicit
  symlink policy per operation (`follow_symlinks`, `O_NOFOLLOW`, `ELOOP` refusal, non-regular
  guards with `O_NONBLOCK`), handle-relative `DirFd.access_bytes` traversal checks, and
  real-filesystem tests (symlinks, FIFOs, `/dev/null`, missing parents); `typed-values` is met
  within the evaluator's established string module/member dispatch convention with closed
  sets kept to reference error kinds and messages asserted by tests.
