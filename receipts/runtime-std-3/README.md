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
| Merged main | `e4d5dab102e8f08a2b0930fb0e44304e61e0460c` (`Merge remote-tracking branch 'origin/main' into verify/rs2`) merged in `11c594513858f27ec0a0480ee86356edf5ea33dd` (clean auto-merge); `origin/main` re-fetched before final gates and unchanged |
| Implementation commits | `1e7561e4d68f86f5c411e9ee51f61b922e709928` (`feat(bxsh): add Tier A runtime locks, bytes, mocks and fakes`); `ab93bbc65401093f547d638592ef4d22c4cba82a` (`fix(bxsh): keep errdefer fail-closed in resource release`); `cacd3f08042bf2f226916d314ea3b5caa3c2de14` (`test(bxsh): refresh fail-closed controls for implemented runtime std`); `8c3eac4c8b9e450a63bc94a27d25be17fdc0aa8b` (`fix(bxsh): honor Path.mkdir parents argument`) |
| Branch | `lane/tier-a-runtime-std3` |
| Base binaries | xsh `3d60eca31be20ab3fe117f58f03af0cb98e523d59833f176e062e256252ac78d` (3,468,848 B), xsht `521705e58020c92d3f9ab0c49222e51e36eb2891d2ac8065ddea0461d32347db` (4,048,033 B) |
| Compiler identity | `5e9418e7aad93f581ccfa2e62e9f1ac3c62b936e1dc39af84679fa0d7eeedb1c` (`dev-store HIT`) |
| Shared dev-store entry | `<CACHE>/devbuild/entries/5e9418e7aad93f581ccfa2e62e9f1ac3c62b936e1dc39af84679fa0d7eeedb1c` |
| `stage4` SHA-256 | `c3ee21e946aedfb12469d5bb210bc942593ff98e915c6a04df65faba6e66e348` |
| Entry manifest SHA-256 | `7236e6d11d820ddc56d0ebd86547eae91bc05d21c0ad98357b74f7904e019274` |
| Built `xsh` (merged tree) | 3,568,400 B, SHA-256 `2c39a357f9b312590d1e62d9db83e019a57fa78b3233e8a239a4d62765c2ba7e` |
| Built `xsht` (merged tree) | 4,164,033 B, SHA-256 `fe1245f441e0e61326a4793a8237941b2c4091313725d2c39ba8b18a0fa3dcc3` |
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
(`2c39a357…`); the xsht test probe ran in a scratch directory with the reference root entries
symlinked, on `<MAIN>/.work/ref/xsht` and the final candidate `xsht` (`fe1245f4…`).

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
(`2c39a357…`/`fe1245f4…`), `--jobs 8 --timeout 30 --memory-mb 1024`
(`<WT>/.work/frontier/std3-after`). Both strict-v2, `problems []`.

| Measure | Before | After |
| --- | ---: | ---: |
| reference tests | 2130 | 2130 |
| matched | 478 (passed 371, skipped 106, failed 1) | **589** (passed 482, skipped 106, failed 1) |
| differ | 1652 | 1541 |
| refused | 0 | 0 |
| timeouts excluded | 58 | 42 |
| elapsed | 985.4 s | 976.6 s |
| problems | `[]` | `[]` |

Net: **113 differ→match flips** (97 of them rows whose before detail was `unsupported
module call …`, plus 16 non-target rows in the same files), **2 before-match→after-differ
rows, both load timeouts** (`core/tests/test-uu-mkdir.xsh::test_uu_mkdir_mkdir_reserved_device_names`
and `core/tests/test-uu-rm.xsh::test_uu_rm_fifo_removal`); both pass directly with the final
candidate `xsht` (6 s and 1 s). The after sweep's `protected` block (in-scope 478, matched
472, regressed 6) consists only of 30 s-timeout rows under host load 90-130: the two above,
`core/tests/test-gnu-rm.xsh::test_gnu_rm_hash_log` (passes directly in 55-133 s) and three
`tests/xsh/within.xsh` tests (matched at 120 s / 2048 MiB in `<WT>/.work/frontier/infra-recheck`).

Flip files: `test-uu-chmod` 24, `test-uu-mkdir` 13, `test-chmod` 11,
`tests/xsh/with-resource.xsh` 9, `test-uu-rm` 7, `test-uu-shuf` 7, `tests/xsh/stdlib/linux.xsh` 5,
`test-gnu-chmod` 4, `test-gnu-rm` 4, `tests/xsh/stdlib/fs.xsh` 4, `test-gnu-mkdir` 3,
`tests/xsh/stdlib/bytes_files.xsh` 3, `tests/xsh/stdlib/fs_control.xsh` 3,
`tests/xsh/stdlib/unix.xsh` 3, `test-uu-sync` 2, `dev/tests/test-tokei-scenario.xsh` 2, and
one each in `test-bb-mkdir`, `test-compress`, `test-hwclock`, `test-sysctl`,
`dev/tests/test-performance-laputa-plan.xsh`, `tests/xsh/full-inference-bodies.xsh`,
`tests/xsh/full-inference-fsroot-calls.xsh`, `tests/xsh/stdlib/linux_namespaces.xsh`,
`tests/xsh/stdlib/test.xsh`.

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

Result on the final merged tree (`2c39a357…` / `fe1245f4…`): **exit 1**,
`elapsed_seconds` 3393.465, `problems []`, `counts`: reference 5355, matched 5272
(passed 4251, skipped 1020, failed 1), differ 58, refused 25, timeouts_excluded 45;
`protected`: count 5355, in_scope 5355, matched 5272, out_of_scope 0, **regressed 83**.
Host load during the gate was 110-180 (other lanes' sweeps running concurrently).

The 83 regressed ids split into two classes, both checked against `<MAIN>`'s own binaries
built from `e4d5dab1` (`xsh` `4cc07c443617380b687c11bae0a6d033bbaaa0a59f4c9752e1f345068326a833`,
`xsht` `305b0c9234ed9d5fa6c36c8c693a9b37eb656d0f8036214abb2aa9291463e606`):

1. **29 deterministic protected regressions that reproduce identically on main's binaries**
   (main drift between the 16:30 `eab780d6` 5,355 ratchet and `e4d5dab1`;
   `<WT>/.work/frontier/main-drift-check`, 15 files, `--timeout 120 --jobs 4 --memory-mb 2048
   --baseline <baseline>`: 88 protected in scope, 59 matched, the same 29 regressed):
   - `core/tests/test-kill.xsh` ×5: `check.pure-effect` — the reference test's
     `pure last_signal()` calls `process.signals()`, which `pure_effect_module_api`
     (main `94a9aad8`) classifies as effectful.
   - `dev/tests/test-performance-{check,core-bench,focused,owned-case,owned-containers}.xsh`
     ×19: `check.effect-violation` — `declared effect bound does not cover used effects`.
   - `core/tests/test-uu-stdbuf.xsh::test_uu_stdbuf_permission` ×1: expected status 126, got 127.
   - `showcase/tests/test-px.xsh::test_px_returns_one_when_no_process_matches` ×1:
     `err[check.type-mismatch]: type mismatch`.
   - `tests/xsh/run-accept-stream-capture.xsh` ×2: assertion `"timeout" in output.stderr` failed.
   - `tests/xsh/run-accept.xsh::test_accept_owned_child_keeps_a_validated_snapshot` ×1:
     `err[lower.unsupported]: unsupported construct NK_RUN: spawn run accept option is not lowered`.
   None of the 29 is in this lane's changed runtime families; all 29 reproduce with
   `<MAIN>`'s `e4d5dab1` binaries.

2. **54 load/infrastructure rows at 30 s / 1024 MiB** (45 `timeout/candidate`, 4
   `signaled/signal-9`, plus 5 tests failing inside their own timeouts: `test-tee` assertion
   mismatch while a child was starved, `test-uu-rm::fifo_removal` and
   `test-uu-seq-1::wrong_arg_floats` `process timed out`, `test-core-cases` ×2
   `value store not clean after function`). Re-run with the final binaries at
   `--timeout 120 --jobs 4 --memory-mb 2048` over the 33 files containing them
   (`<WT>/.work/frontier/infra-recheck`; 405 protected in scope, 968 tests, `problems []`):
   402 protected matched, the same 3 ids still hit the 120 s watchdog; all 3 pass when run
   directly with the candidate `xsht` outside the loaded sweep:
   - `core/tests/test-gnu-rm.xsh::test_gnu_rm_hash_log`: ok, 133 s
   - `dev/tests/test-ci-changes.xsh::test_a_push_onto_a_passing_tip_is_diffed_and_everything_else_runs_in_full`: ok, 20 s
   - `tests/xsh/test-selection-cli.xsh::test_exact_ids_file_accepts_selection_larger_than_argument_limit`: ok, 71 s
   The 5 suspect ids all matched in the 120 s recheck with the final binaries (no lane
   regression).

Net: the lane's final binaries match every protected id that passes on main's binaries
(5,355 − 29 = 5,326). The 30 s gate does **not** meet exit 0 / `protected.regressed == []`
until the 29-id main drift is fixed in main or the protected baseline is re-anchored; this
is reported to the captain as a landing blocker.

## Gates (merged tree)

| Gate | Result |
| --- | --- |
| `apps/build` | `dev-store HIT 5e9418e7…`, `rc=0`, 0 diagnostics; final binaries `2c39a357…` (xsh) / `fe1245f4…` (xsht) |
| `stage4 --json check` (fresh DB `db-std3-check2`) | `ok: true`, `diagnostics: []`, 11 packages |
| `stage4 --json test bxsh` uncached (fresh DB `db-std3-test4`, `BLOOD_NO_VERDICT_CACHE=1`, `BLOOD_OBJ_CACHE=0`) | picked **307**, executed 307, cached 0, passed **307**, failed 0, skipped 0, refused 0, exit 0 |
| S1 oracle (`scripts/oracle.py verify`, sanitized) | `pass: true`, problems `[]`, verdicts `{"match": 7}` (`verify-s1.json`) |
| x12a parity (`x12a-selection.tsv`, `receipts/TRF-23/reference-set.json`) | `pass: true`, problems `[]`, verdicts `{"match": 2}` (`verify-x12a.json`) |
| x10cli argv parity (`x10cli-argv-selection.tsv`, `receipts/TRF-39/argv-reference-set.json`) | `pass: true`, problems `[]`, verdicts `{"match": 12}` (`verify-argv.json`) |
| Protected-only landing gate (`--protected-baseline <MAIN>/apps/bxsh/compat/frontier/baseline.json`, `--timeout 30 --jobs 8 --memory-mb 1024`) | exit 1; elapsed 3393.465 s; reference 5355, matched 5272, differ 83, refused 25; protected count 5355 / in_scope 5355 / matched 5272 / regressed 83; problems `[]`; 83 = 29 main drift (reproduced on `<MAIN>` `e4d5dab1` binaries) + 54 load rows (51 matched at 120 s/2048 MiB in `infra-recheck`, 3 pass directly at 133 s / 20 s / 71 s) |
| Infra recheck of the 54 load rows (33 files, final binaries, `--timeout 120 --jobs 4 --memory-mb 2048`, `--baseline`) | 968 tests, 405 protected in scope, 402 matched; 3 watchdog timeouts pass when run directly with candidate `xsht` (133 s / 20 s / 71 s); `problems []` |
| Main-binary drift check (`<MAIN>/.work/chain/out/{xsh,xsht}` at `e4d5dab1`; 15 files, `--timeout 120 --jobs 4 --memory-mb 2048`, `--baseline`) | 88 protected in scope, 59 matched, the same 29 deterministic ids regress; `problems []` |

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
  (load average 120-180 from other lanes); timeout counts are load-sensitive.
- The 231-file/882-id historical subset was not used as the landing gate; the gate below is
  the latest 5,355-id ratchet from `<MAIN>`.
- Linux/musl/ELF qualification is not claimed; all evidence is macOS arm64 native.
- Standards gate: `standards select --base a2b52ab7` selects `executable-contracts` and
  `typed-values` for the lane diff; met by the six native tests, reference probes and
  frontier rows, with closed sets kept to reference error kinds and messages asserted by
  tests.
