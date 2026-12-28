# Blood v0.0.25 candidate attempt (R10 refresh) — BLOCKED on 1 protected outcome

Scope: macOS arm64 (`aarch64-apple-darwin`) only. Branch `candidate/blood-v0.0.25` (not promoted).
Pin/lock/provenance edits live on this branch only; `main` stays at v0.0.22 (`locks/blood.json`
unchanged on main).

## Inputs (frozen)

| Input | Value |
| --- | --- |
| Candidate source | `anomalyco/blood@427981f4d5a53da52eaa1f70b75170bd23c2de46`, tree `d2645f8f6e8825259deb1effe81929de3c09bb8d` (7,620 files, 239,008,408 B) |
| Upstream-declared bootstrap seed | `v0.0.23` `blood-0.0.23-macos-arm64.tar.gz`, 130,238,671 B, sha256 `f211878a859e2c230a952092a10b07979783afc18d68ab321f4ea927c3e34355` (seed ≠ release tag) |
| Current qualified pin (preserved) | `v0.0.22@8b39d92952b9cbf980d6fa9e0684d8e3df0d76fe`, tree `e433279a5724ed89b2e9dec4590b3aa63919412c`, seed `v0.0.22` |
| Candidate qualification baseline | strict-v2 protected 8,637 (runs 23–24 on `ca525e8e`; `main` ratchet) |
| Candidate branch base | `main` `9a395128` merged into candidate (`97cec8da`) |
| Sealed candidate store entry | `4146322fddf656edc823cf824b7d0e214b8c72ed44dd3f84c5a7330d8b342aeb` (preserved: `5e9418e7…` dev, `6b2ddd24…` v0.0.22 rollback, `c580e06d…` v0.0.19) |
| Provenance | `provenance/blood-source.*` regenerated from the pinned Git tree (`matched_pinned_tree: true`); `upstream/blood` is the pristine v0.0.25 tree |
| Migration rules | `releases/migrations/to-0.0.24.blood` (135 rules): zero hits in `apps/bxsh` + `libs` |
| Chain digests pinned on the branch | stage3/stage4 44,267,267 B `1cce6b1b…` / `ab9059cb…`; std-store manifest `f7e86653…`; `sysroot.k2` 9,529 B `42d41703…` |

## Steps executed

1. `scripts/bootstrap-chain.sh` full bootstrap with the v0.0.23 seed: `seed-extract` 1 s, `closure-ws`
   1 s, `load` 3 s, `stage1-build` 27 s, `stage1-check` 278 s, `stage1-std-store` 72 s,
   `stage2-gate` 254 s, `stage2-check` 119 s, `stage2-check-fresh` 99 s, `stage3-build` 74 s,
   `stage3-std-store` 42 s, `stage4-build` 48 s, `reproduce` 6 s (stage3/stage4 content-identical,
   `blood 0.0.25 (#6a981bec, store vintage #e480e909)`); `dev_populate` sealed the new store entry
   in 9 s (total chain 1,024 s).
2. Bootstrap-script migration on the branch: `scripts/{acquire-seed,bootstrap-check,bootstrap-chain,bootstrap-provenance}.sh`
   updated for the v0.0.23 seed and v0.0.25 pin; `BLOOD_OBJ_CACHE=$chain/obj-cache` removed from the
   chain environment (`bbe36c7d`) because v0.0.23+ refuses a cache directory inside the checkout.
3. Owned-code migration for v0.0.25 (`e2fc995a`, `abaeeba4`):
   - `std.sys.IoKind` gained `NotPermitted` → `evaluator.blood` `xa_io_errno` and `x10cli_args.blood`
     `x10cli_io_error_text` gained `NotPermitted => std.os.EPERM`.
   - v0.0.24 borrow rules (moving out of a read-borrowed string) → `keys.push(seg.key.clone())` in
     `xa_json_set_apply` (leaf + nested) and `xa_json_remove_apply`.
4. Candidate app build with the sealed v0.0.25 entry: `check` ok 0 diagnostics; `build bxsh.main` /
   `bxsht.main` ok.
   - candidate `xsh` `73741fe7918ed2707cdcdf9623e643960933ded949ad29687769d0c5b5bd775f` (4,048,896 B)
   - candidate `xsht` `88fbb22be77d846e7ebecbb9ef60f425a6d3d6c25f98632c3f704cade8e373b7` (4,661,057 B)

## Candidate gates (main `97cec8da` binaries, v0.0.25 compiler)

| Gate | Result |
| --- | --- |
| `stage4 check` | ok, 0 diagnostics |
| `stage4 test bxsh` (fresh DB) | picked 375, passed 375, failed 0 |
| Oracles S1 / X12a / argv | 7/7, 2/2, 12/12 (problems []) |
| Protected-only gate, 8,637 ids (`--timeout 30 --jobs 8 --memory-mb 1024`) | elapsed 1,260.0 s; matched 8,606; refused 0; differ 31; `problems` []; 31 protected ids non-matching |
| Infra recheck (31 ids @ `--timeout 180 --jobs 4 --memory-mb 2048`) | 30 infra matched 28 (2 `dev/tests/test-stdlib-port.xsh` fixture/unicode tests are genuine ~3 GB RSS tests) |
| Second recheck (2 ids @ `--timeout 180 --jobs 2 --memory-mb 4096`) | 2/2 matched |

Net: **8,636 / 8,637 protected ids match on the Blood v0.0.25 candidate; exactly one genuine
protected regression.**

## The single blocker: `core/tests/test-gnu-touch.xsh::test_gnu_touch_no_dereference_log`

```
AssertionError.Failed: assertion failed: r.status == code: touch -h -: expected status 1, got 0; stderr
```

Minimal reproducer (from the test's `descriptor_touch` helper, `core/tests/test-gnu-touch.xsh:105`):

```sh
sh -c 'exec "$@" 1>&-;' touch-descriptor <xsh> <ascii> <touch.xsh> -- -h -
```

- On main (Blood v0.0.22) `xsh core/touch.xsh -- -h -` with fd 1 closed prints
  `touch: setting times of '-': Bad file descriptor` and exits **1** (reference behavior).
- On the v0.0.25 candidate the same invocation exits **0** with empty stderr. Probe:
  `unix.duplicate_fd(1)` returns `Ok(fd)` with closed stdout (main: `Err`); `unix.fd_info(1)`
  reports `kind=char access=write dev=-33303164 ino=336` — the same inode as fd 0, i.e. `/dev/null`.

Root cause is an upstream Blood v0.0.24/25 change:
`da2e07787 fix(llvm): reserve closed stdio descriptors on POSIX startup (#5286)`.
`@__blood_rt_init` (registered in `@llvm.global_ctors` for every executable) calls
`@__blood_reserve_stdio_fds` (`compiler/llvm/llvm_crash_unwind.blood`), which probes fds 0, 1, 2 with
`fcntl(fd, F_GETFD)` and reopens every closed one onto `/dev/null` (`fd 0` `O_RDONLY`, `fd 1/2`
`O_WRONLY`, without `O_CLOEXEC`) **before `main` and before the `BLOOD_BACKTRACE=0` early return**
(there is no environment opt-out; the reservation is skipped only for cdylib/library builds).

Consequence: a child process started with stdout closed no longer sees `EBADF`; fd 1 is a valid
descriptor on `/dev/null`. `core/touch.xsh` (unchanged reference script) validates `-` with
`unix.duplicate_fd(1)` and proceeds instead of failing. bxsh cannot compensate: the reserved
`/dev/null` is indistinguishable from a legitimate `/dev/null` redirection.

## Disposition — PROMOTED with a documented 1-id demotion (owner f1f0c758, option (a))

Owner decision (2026-12-28T03:10Z, relayed by the Chief of Staff, request 295a5ebc): accept the
documented 1-id demotion (8,636 preserved; the id recorded as upstream-blocked with its
reproducer, re-instate when upstream allows) and promote the v0.0.25 candidate.

- **Promoted** into `main` by merging `candidate/blood-v0.0.25` (`b7c70f9e`): `upstream/blood`
  (v0.0.25 pristine tree), `locks/blood.json` (commit 427981f4, tree d2645f8f, seed v0.0.23),
  `provenance/blood-source.*` (matched_pinned_tree true), `scripts/{acquire-seed,bootstrap-check,bootstrap-chain,bootstrap-provenance}.sh`,
  `apps/bxsh/src/{evaluator,x10cli_args}.blood` migration, `docs/toolchain.md` pins, this receipt.
  Store entry `4146322f…` sealed and preserved alongside `6b2ddd24…` (v0.0.22 rollback) and
  `c580e06d…` (v0.0.19 rollback); rollback = revert the promotion merge and rebuild with the old
  pin (old store entries untouched).
- **Demotion recorded** in `apps/bxsh/compat/frontier/baseline.json` (`demotions[]`, `protected`
  8,636, `protection.passed` 7,442) and `frontier.tsv.gz`/`summary.json` (row verdict `differ`,
  first cause `demoted/upstream-blocked`):
  `core/tests/test-gnu-touch.xsh::test_gnu_touch_no_dereference_log` — upstream-blocked by
  Blood #5286; reproducer above; **re-instate** when upstream Blood allows an opt-out of the
  startup stdio reservation or changes the behavior back.
- **Upstream report**: filed as https://github.com/anomalyco/blood/issues/10480 (2026-12-28T04:10Z, "feat(llvm): add an opt-out or detection API for the startup stdio descriptor reservation"; verified with the pinned v0.0.25 release binary `d480f13c…` vs v0.0.22 `c25990ef…`: `fcntl(1, F_GETFL)` = 1 vs EBADF 9, exit 0 vs 1). Draft below:

```
Title: Startup stdio reservation makes closed-stdout children observe /dev/null on fd 1 (breaks EBADF probes)

Blood v0.0.24/25 (da2e07787, #5286) emits @__blood_rt_init -> @__blood_reserve_stdio_fds in every
executable, reopening closed fds 0/1/2 onto /dev/null before main (no opt-out; skipped only for
cdylib/library builds). A child started with stdout closed (`sh -c 'exec "$@" 1>&-;' ...`) now
sees fd 1 as a valid /dev/null descriptor: fcntl(1, F_GETFD) succeeds instead of EBADF.

Reproducer (XSH/shell, macOS arm64):
  sh -c 'exec "$@" 1>&-;' probe xsh -c 'unix.duplicate_fd(1)'
  # expected: Err(EBADF); observed on v0.0.25: Ok(fd)
Impact in Transfusion: protected test core/tests/test-gnu-touch.xsh::test_gnu_touch_no_dereference_log
fails (`touch -h -` with closed stdout exits 0 instead of 1 "setting times of '-': Bad file descriptor").
Request: an opt-out (build flag or env knob consulted before the reservation) or documented
behavior/guidance for programs that probe stdio liveness.
```
