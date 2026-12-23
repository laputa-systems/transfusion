# T02b — B1 native compiler chain on macOS arm64

Scope: macOS arm64 (`aarch64-apple-darwin`) only. No Linux, musl, glibc, Alpine, ELF or
cross-target claim is made by this receipt.

## Host

Same host as [`receipts/T02a/host.log`](../T02a/host.log): macOS 27.3 (build `26C62`),
`Darwin 27.3.0 arm64`, Apple M5 Max, 18 CPUs. Apple clang 21.0.0 (`clang-2100.4.1.1`), target
`arm64-apple-darwin27.3.0`, SDK 27.2, `ld-27106.1`.

All work ran in the uncommitted working state `.work/b1/` with isolated `HOME`, `TMPDIR`,
`BLOOD_OBJ_CACHE`, `BLOOD_COLOR=never` and per-step `--db` stores; `BLOOD_QUERY_V2` and
`BLOOD_STD_STORE` were unset unless stated. The stage-2 gate script additionally unsets
`BLOOD_QUERY_V2`/`B2_QUERY_V2` itself, so its pass exercises the default K2 route.

## Inputs

- Blood source pin: `anomalyco/blood@06a10fe07f89afd88bc2e7619cfab16b74f80ce7`, materialized
  pristine in `upstream/blood/` ([`receipts/T01/`](../T01/)).
- Seed compiler: `blood 0.0.19 (#54f5e63e, store vintage #c0ae8ad1)` at `.work/seed-root/blood`.
- Staged bootstrap closure workspace `.work/b1/ws` via
  `sh upstream/blood/tools/stage-bootstrap-ws.sh .work/b1/ws upstream/blood`
  (`members = ["std", "compiler", "pkg/*"]`). It contains the closure packages only:
  `pkg/binfmt`, `pkg/core`, `pkg/diff`, `pkg/verify`.

Version strings recorded in [`versions.log`](versions.log),
[`stage3-version.log`](stage3-version.log), [`stage4-version.log`](stage4-version.log),
[`stage3-ctdiff-version.log`](stage3-ctdiff-version.log):

| Compiler | `--version` |
| --- | --- |
| seed | `blood 0.0.19 (#54f5e63e, store vintage #c0ae8ad1)` |
| stage1 | `blood 0.0.19 (#cb3dbbb3, store vintage #1a6fb9cf)` |
| stage2 (`k2/blood-stage2`) | `blood 0.0.19 (#a70d5e36, store vintage #1a6fb9cf)` |
| stage3 | `blood 0.0.19 (#a70d5e36, store vintage #1a6fb9cf)` |
| stage4 | `blood 0.0.19 (#a70d5e36, store vintage #1a6fb9cf)` |
| stage3-ctdiff | `blood 0.0.19 (#a70d5e36, store vintage #1a6fb9cf)` |

## Chain

| Step | Compiler | Command (cwd `.work/b1/ws` unless noted) | Result | Receipts |
| --- | --- | --- | --- | --- |
| load | seed | `seed-root/blood --db db-seed load .` | `ok: load`, rc=0, 28.84s | [`stage1-build.log`](stage1-build.log) |
| stage1 build | seed | `seed-root/blood --db db-seed build --dev --target aarch64-apple-darwin blood.drive.main -o stage1` | `ok: built`, rc=0, 42.45s | [`stage1-build.log`](stage1-build.log) |
| stage1 check | stage1 | `stage1 --db db-stage1 check .` (fresh db) | `ok: check`, rc=0, 173s | [`stage1-check.log`](stage1-check.log) |
| stage1 std-store | stage1 | `stage1 build --std-store std-store-stage1` | 369 source files sealed in a K2 sysroot, rc=0, 35.67s | [`stage1-std-store.log`](stage1-std-store.log) |
| stage2 gate | stage1 | `sh upstream/blood/tools/k2-stage2.sh stage1 k2` | `k2-stage2: pass`, rc=0, 184s | [`stage2-gate.log`](stage2-gate.log), [`stage2-gate-full.log`](stage2-gate-full.log), [`gate/`](gate/) |
| stage2 check | stage2 | `k2/blood-stage2 --db db-stage2-check check .` (fresh db) | `ok: check`, rc=0, 33s | [`stage2-check.log`](stage2-check.log) |
| stage2 fresh-db check | stage2 | `BLOOD_STD_STORE=k2/std-store BLOOD_OBJ_CACHE=0 k2/blood-stage2 --db db-stage2-check2 check .` | `ok: check`, rc=0, 34s | [`check-stage2-fresh.log`](check-stage2-fresh.log) |
| stage3 build | stage2 | `k2/blood-stage2 --db db-stage3 --json build blood.drive.main -o stage3` | ok `query-v2`, rc=0, 60s | [`stage3-build.log`](stage3-build.log), [`stage3-version.log`](stage3-version.log) |
| stage3 std-store | stage3 | `stage3 build --std-store std-store-stage3` (`BLOOD_DB=db-stage3-stdstore`) | 369 source files sealed, rc=0, 10s | [`stage3-std-store.log`](stage3-std-store.log) |
| stage4 build | stage3 | `stage3 --db db-stage4 --json build blood.drive.main -o stage4` | ok `query-v2`, rc=0, 71s | [`stage4-build.log`](stage4-build.log), [`stage4-compiler-build.json`](stage4-compiler-build.json), [`stage4-version.log`](stage4-version.log) |

`stage2-gate.log` is a filtered view (`k2-stage2:` markers, `query files=` witnesses, JSON
receipts, `rc=`) of the raw gate run in [`stage2-gate-full.log`](stage2-gate-full.log). The gate
reported:

- `stage2-build` peak RSS `12448792576` bytes (`11872 MiB / 14336 MiB`, 11.59 GiB of the 14 GiB
  ceiling); `query files=2834 records=103819 roots=1 completed=1 failed_roots=0 checks=42321
  producers=268312 retries=23375 projected=61014 pages=0 blobs=0 refused=0 blocked=0`.
- `app-build`: a fresh app built and exited 37 (want 37); `query files=4 records=18373 roots=1
  completed=1 failed_roots=0 checks=1 producers=459 retries=909 projected=454 pages=58 blobs=2726
  refused=0 blocked=0`.
- one passing test, one failing test, an empty selection, a refused edit leaving the accepted
  K2 head unchanged, and a restored source that still builds and exits 37
  (`app-build-restored`).

The gate's typed receipts are copied verbatim to [`gate/`](gate/) (`stage2-build.json`,
`app-build.json`, `app-build-restored.json`, `test-pass.json`, `test-fail.json`,
`test-empty.json`; byte-identical to the files in `.work/b1/k2/`).

## Consumer build/test matrix

Fixture in [`consumer/`](consumer/): `package.blood` (package `app`, `src: "src"`) and
[`consumer/src/`](consumer/src/) — `main.blood` returns `37`, `main_tests.blood` asserts
`main() == 37`, `fail_tests.blood` asserts `main() == 0`, `expect.blood` holds the assertion
helper. Driver: [`tools/run-consumer-tests.sh`](tools/run-consumer-tests.sh).

| Stage | Compiler | std-store | build | app run (want 37) | test-pass (rc / counts) | test-fail (rc / counts) | test-empty (rc / counts) | Receipts |
| --- | --- | --- | ---: | ---: | --- | --- | --- | --- |
| 1 | `stage1` | `std-store-stage1` | 0 | 37 | 0 / passed 1, failed 0 | 1 / passed 0, failed 1 | 2 / refused 1, executed 0 | [`tests-stage1.log`](tests-stage1.log), [`consumer-builds.log`](consumer-builds.log), [`consumer-test-matrix.log`](consumer-test-matrix.log) |
| 2 | `k2/blood-stage2` | `k2/std-store` | 0 | 37 | 0 / passed 1, failed 0 | 1 / passed 0, failed 1 | 2 / refused 1, executed 0 | [`tests-stage2.log`](tests-stage2.log), [`consumer-builds.log`](consumer-builds.log), [`consumer-test-matrix.log`](consumer-test-matrix.log) |
| 3 | `stage3` | `std-store-stage3` | 0 | 37 | 0 / passed 1, failed 0 | 1 / passed 0, failed 1 | 2 / refused 1, executed 0 | [`tests-stage3.log`](tests-stage3.log), [`consumer-builds.log`](consumer-builds.log), [`consumer-test-matrix.log`](consumer-test-matrix.log) |
| 4 | `stage4` | `std-store-stage3` | 0 | 37 | 0 / passed 1, failed 0 | 1 / passed 0, failed 1 | 2 / refused 1, executed 0 | [`tests-stage4.log`](tests-stage4.log), [`consumer-stage4-driver.log`](consumer-stage4-driver.log), [`stage4-test-pass.json`](stage4-test-pass.json), [`stage4-test-fail.json`](stage4-test-fail.json), [`stage4-test-empty.json`](stage4-test-empty.json), [`stage4-consumer-build.json`](stage4-consumer-build.json), [`app-stage4-run.log`](app-stage4-run.log), [`macho-app-stage4.txt`](macho-app-stage4.txt) |

Notes:

- `consumer-test-matrix.log` holds the summaries for stages 1–3, which ran in one driver loop;
  the stage-4 matrix summary is in `consumer-stage4-driver.log` (plus `tests-stage4.log` and
  `stage4-consumer-build.json`).
- The stage-4 consumer build used `std-store-stage3` because the stage-4 compiler is
  content-identical to stage 3 (same `normalized_sha256` and `content_sha256`, see below).
- JSON `compiler_hash` recorded in the test receipts differs per executing compiler:
  stage1 `cb3dbbb3...`, stage2 `7189922e...`, stage3 and stage4 `e79b4cc9...` (recorded field
  values; not the same identifiers as the `--version` revision strings).

## Compiler own tests

`compiler/drive/query_v2_tests.blood` (97 test choices) was tested with `BLOOD_OBJ_CACHE=0` in
two workspaces. Logs and JSON in [`own/`](own/), driver helper [`tools/b1-own-test.sh`](tools/b1-own-test.sh).

1. **Staged bootstrap workspace `ws`** (`pkg/{binfmt,core,diff,verify}` only), stage2 compiler,
   [`own/own-q2v2.json`](own/own-q2v2.json), [`own/own-q2v2.log`](own/own-q2v2.log):
   `ok: false`, `exit_code: 1`, 97 choices with 96 `Complete` and 1 `Failed`
   (`stage2 label=q2v2 rc=1 elapsed=98`):
   - `blood.drive.query checks keep the native grant across the watch to walk edge` —
     `blood failure: test ... returned error std.sys.IoError (tag 2), propagated by '?' or 'fail'`.
   - Cause: that test reads `pkg/walk/package.blood` and `pkg/watch/package.blood` from disk via
     `std.sys.SystemFs` (`std.sys.Fs.read`). The bootstrap closure staged by
     `tools/stage-bootstrap-ws.sh` does not contain upstream's `pkg/walk` or `pkg/watch`
     packages, so the files are absent. This is a workspace fixture gap, not a compiler verdict.
   - A probe with only the two `package.blood` files copied into `ws-fixture`
     ([`own/own-q2v2-fixture.json`](own/own-q2v2-fixture.json)) was refused at workspace discovery:
     `package pkg/walk/package.blood:0: 'pkg/walk/' matched no files` (`ok: false`, `exit_code: 2`,
     `refused: 1`), showing the full package directories are required.
2. **`ws-own` = `ws` plus the full upstream `pkg/walk` and `pkg/watch` directories**
   (`diff -qr` against `upstream/blood/pkg/{walk,watch}` identical):
   - stage2 compiler, [`own/own-q2v2-full.json`](own/own-q2v2-full.json): `ok: true`,
     `exit_code: 0`, 97/97 `Complete`.
   - stage3 compiler, [`own/own-q2v2-stage3.json`](own/own-q2v2-stage3.json): `ok: true`,
     `exit_code: 0`, 97/97 `Complete`.
   - The two runs have the same 97 choice names with 0 differing observations (`stop` and
     `detail`); only `compiler_hash` differs (`7189922e...` vs `e79b4cc9...`).

No own-test run was recorded under stage1, stage4 or stage3-ctdiff.

## Mach-O inspection and reproducibility

All artifacts are thin `arm64` `MH_EXECUTE`, 64-bit PIE, platform `macos`, minos `15.0`,
sdk `27.2`, no rpaths, one dependency `/usr/lib/libSystem.B.dylib`, valid ad-hoc signature
([`stage1-macho.txt`](stage1-macho.txt), [`macho-stages.txt`](macho-stages.txt),
[`macho-consumers.txt`](macho-consumers.txt), [`macho-app-test.txt`](macho-app-test.txt),
[`macho-app-stage4.txt`](macho-app-stage4.txt)).

| Artifact | Bytes | SHA-256 | normalized_sha256 |
| --- | ---: | --- | --- |
| `stage1` | 101166851 | `17fd7b6dccc6b632b84f5ba735c62d11ed593867009902d8e6e5f55b068be70c` | `7c2dd70263328c5ac7ad2dc44a07ce909cef2692dd868230bafd39329b9876b0` |
| `k2/blood-stage2` | 41742041 | `0577e82d6737d4382636121393806bc11878c438d16af9dc3946bc217f235df0` | `0eb60a1fa525ce36e4128fa79fdfe17315835909fa58069752d1f5df2bbc5c58` |
| `stage3` | 41742035 | `dc15d7b97f9bcb880e17801fffe954809796992ae91091d446ae8307f6413ce4` | `68f21fa7fa6969e2681a30f6670e32dd82e6a40ed88bef761abdf27063678a79` |
| `stage4` | 41742035 | `fc7812caebd233a66e066c2f31e897b6e431e97f6e432f02fb8704d0f7a75435` | `68f21fa7fa6969e2681a30f6670e32dd82e6a40ed88bef761abdf27063678a79` |
| `stage3-ctdiff` | 41742042 | `5639351ff511a263102265e07c74f30823b9a0d1362c035f6d1700e6feeb70ad` | `25aad08b92a4d4b8a5e2ffa4144c464ab7b9eda7950897fc6d4b20458696c23c` |

Content comparisons use [`tools/macho-content.py`](tools/macho-content.py): besides zeroing
`LC_UUID` and the code-signature tail, it zeroes the code-signature size fields (`__LINKEDIT`
filesize, `LC_CODE_SIGNATURE` dataoff/datasize) so images with identical compiled bytes compare
equal even when macOS embedded a different signature identifier.

- **stage3 vs stage4** ([`macho-content.txt`](macho-content.txt)): identical size, identical
  `normalized_sha256` and identical `content_sha256`
  (`894f69e5af29b0954a551412ad005b0e5fc8ed4e3a57b0581a1d5df018331f9f`); raw digests differ only in
  `LC_UUID` and signature bytes. `stage3 -> stage4` is content-reproducible.
- **stage2 vs stage3** ([`macho-content.txt`](macho-content.txt),
  [`diff-stage2-stage3.txt`](diff-stage2-stage3.txt)): **not byte-identical**. Sizes differ by 6
  bytes (`41742041` vs `41742035`). `ncmds`/`sizeofcmds` are equal; `__PAGEZERO`, `__TEXT`,
  `__DATA_CONST` and `__DATA` segments are `SAME`; the bytes differ only in metadata before
  `__LINKEDIT` — 17 differing bytes total: `__LINKEDIT` filesize (1 byte, `470745` vs `470739`),
  `LC_UUID` payload (15 of 16 bytes), `LC_CODE_SIGNATURE` datasize (1 byte, `323705` vs
  `323699`). The embedded ad-hoc signature identifier string is `blood-stage2` (12 chars) vs
  `stage3` (6 chars); `sig covers eof? True`. Total differing bytes aligned by file offset
  (including the shifted signature tail): `322316`. `content_sha256` consequently differs
  (`fb1fdcdc...` vs `894f69e5...`).
- **stage3 vs stage3-ctdiff** ([`macho-ctdiff.txt`](macho-ctdiff.txt)): `stage3-ctdiff` is
  41,742,042 bytes (7 bytes longer than `stage3`); the content normalizer reports different
  `normalized_sha256`/`content_sha256` and does not diff unequal lengths further. Not claimed
  content-identical.

Consumer artifacts ([`macho-consumers.txt`](macho-consumers.txt),
[`macho-content-consumers.txt`](macho-content-consumers.txt),
[`macho-app-stage4.txt`](macho-app-stage4.txt),
[`macho-content-stage4.txt`](macho-content-stage4.txt)):

| Artifact | Bytes | raw SHA-256 | content_sha256 |
| --- | ---: | --- | --- |
| `app-stage1/2/3` | 135639 | `b460b795...` / `a4884367...` / `c01e5a89...` | `5682199f...` (all three identical) |
| `app-stage4` | 135639 | `20d55ab784db8899878c716f3f0fac660206f1d2013ec510c640421b31e0e44e` | `5682199f1170012d58f206917f9b9f7e5f8957d6a01d2bdc70014538e03ac262` (identical to stages 1–3) |
| `app-test-stage1/2/3` | 135644 | `bed96581...` / `5695de46...` / `46695945...` | `a73b1848...` (all three identical) |
| `app-test-stage4` | 135644 | `ee27de91f83a5d19a698b7d18336f790c751f2e82045951abc9c120576ba41f2` | `a73b18483bd725eedeea6957509db3204416618ac82eb0ca7e511d326b94d5f5` (identical to stages 1–3) |
| `app-helper-stage3` | 135646 | `09d3d2e2abd0ccca58ccb8d26bdd69a2afb82c6da6809261bacaec40442ce930` | `e39e3754...` |

All four consumer app builds (`app-stage1/2/3/4`) compare as identical content bytes after
zeroing signatures (135639 bytes); all four `app-test-stage*` builds (stages 1–4) likewise
compare as identical content bytes (135644 bytes). `app-stage4` ran with exit code 37
([`app-stage4-run.log`](app-stage4-run.log)).

C compiler helper: setting `BLOOD_CC` to [`tools/cc-log.sh`](tools/cc-log.sh) wraps
`/usr/bin/clang` and records each invocation argv; [`cc-helper-stage3.log`](cc-helper-stage3.log)
and [`cc-helper-recheck.log`](cc-helper-recheck.log) show `clang --version` followed by
`-c -O3 -mcpu=apple-m1 -ffp-contract=off -Wno-override-module -ffunction-sections
-fdata-sections -Werror=frame-larger-than --target=arm64-apple-macosx15.0 -o <tmp>.o -- <tmp>.ll`
per compiled unit. Only this C-compiler helper was captured.

## std stores

[`store-comparison.txt`](store-comparison.txt) compares the three sealed stores:

| Store | Compiler | Files | Bytes |
| --- | --- | ---: | ---: |
| `std-store-stage1` | stage1 | 34 | 172470879 |
| `k2/std-store` | stage2 (gate) | 34 | 172470461 |
| `std-store-stage3` | stage3 | 34 | 172470082 |

Identical across all three stores:

- `std-archive/lib.a` three archives: `4877448` B `a2386fe90758acb179c9b7bcd108c759ca365fd4caaa8b7d6d085d535a2c8eb0`,
  `4910192` B `c56c683810f47237a372b7341aae29cad4c083644d6a9e61bfc50aac18fec95a`,
  `7660064` B `afc23372be12b55416b8226b26c6d3d1860794bedcf381ff4b64b0062565dfbe`;
- all 17 `proof/behavior` blobs (multiset digest
  `3fc603d7a01f92e6406e12533ca3b6435ac6a97c35e6fb26f9c8a159dc76ce7b`, count 17);
- `std.sources` (`3535491` B `b826d9fa6bee6d951d8965943f8add106ecab556cc56aee4be991124039c6c8d`);
- `std.names` (`9296559` B `a15be7fb343b832b69e9572825a5ef91d591b09b3683c91b2fe17775b634e91b`);
- `proof/std.front` (`9666292` B `f407ce6863fde8fbff53136be7284243ca1d5cb23aab6e853d03f22040f8282a`);
- `proof/intern.pack` (`2541421` B `b7384e986f51d0c48f0e6609562ca12f2c40450b5f71165192cdee3fea4404ca`).

Differ across stages (bytes and/or length, recorded but not further explained here):
`backing.pack` (17192866 B, three digests), `genesis.k2` (3037334 / 3037330 / 3037329 B),
`std.pack` (37195771 / 37195402 / 37195033 B), `std.paths` (8777 / 8776 / 8775 B),
`sysroot.k2` (9053 / 9053 / 9049 B), `proof/memo.pack` (44549831 / 44549784 / 44549784 B),
`proof/std.proof` (1443681 / 1443684 / 1443683 B), and `std-archive/index.pack` entries. Total
store byte counts above reflect these differences.

## Compile-time diff cross-check

Upstream docs (`upstream/blood/docs/compiler-workflow.md`) define `BLOOD_COMPTIME_DIFF=1` as
running comptime both ways (VM and native) and refusing any disagreement; upstream CI seals a
std-store under it.

- Store seal under `BLOOD_COMPTIME_DIFF=1` ([`comptime-diff.log`](comptime-diff.log)):
  `BLOOD_COMPTIME_DIFF=1 ../stage3 --db db-ctdiff build --std-store std-store-ctdiff` sealed 369
  source files in a K2 sysroot, rc=0, 16s, `sysroot.k2` 9049 bytes. Under the documented
  semantics, rc=0 means no VM/native disagreement was refused during this seal; no per-constant
  parity report was captured.
- Compiler build under `BLOOD_COMPTIME_DIFF=1` ([`comptime-diff-build.log`](comptime-diff-build.log),
  [`stage3-ctdiff-version.log`](stage3-ctdiff-version.log)):
  `BLOOD_COMPTIME_DIFF=1 ../stage3 --db db-ctdiff-build --json build blood.drive.main -o stage3-ctdiff`
  returned ok `query-v2` (`head 26569ff5...`), rc=0, 78s, peak RSS 11948441600 bytes; the binary
  runs `--version` rc=0 and is 41742042 bytes.
- No VM/native comptime parity comparison beyond the rc=0 outcome above was captured.

## Recorded gaps and differences

- macOS arm64 only; Linux/musl/Alpine/ELF qualification is unrun and unclaimed.
- stage2 and stage3 compiler binaries are not byte-identical: 17 metadata bytes differ before
  `__LINKEDIT` (the ad-hoc signature identifier `blood-stage2` vs `stage3` and the size fields it
  shifts), plus the shifted signature tail; all section content is the same. stage3 and stage4
  are content-identical. Differences are recorded for review; byte identity across stage2→stage3
  is not claimed.
- The three sealed std stores differ in the files listed above; the std library archives, 17
  proof behavior blobs, `std.sources`, `std.names`, `proof/std.front` and `proof/intern.pack`
  are identical across stages. Not investigated further in this receipt.
- Compiler own tests: 1 of 97 failed in the bootstrap-closure workspace because the test reads
  `pkg/walk/package.blood` and `pkg/watch/package.blood`, which the bootstrap closure does not
  include; with the full upstream package directories present, 97/97 pass under stage2 and
  stage3. No own-test run under stage1 or stage4.
- Compile-time diff evidence is limited to the rc=0 std-store seal and a `BLOOD_COMPTIME_DIFF=1`
  compiler build; no detailed parity report was captured, and `stage3-ctdiff` was not shown
  content-identical to `stage3`.
- The `stage4-consumer-build.json` receipt is the `stage4-build.json` file present in the
  working `.work/b1/logs/`; the raw stage-4 compiler build JSON is preserved separately as
  [`stage4-compiler-build.json`](stage4-compiler-build.json) (identical to the first JSON line of
  [`stage4-build.log`](stage4-build.log)).
- Helper-process inspection covers the Apple clang invocations recorded through `BLOOD_CC=`
  [`tools/cc-log.sh`](tools/cc-log.sh) during consumer builds; no other helper process was
  captured.

## Result

On native macOS arm64, the pinned seed builds a native stage1 compiler; stage1 checks the
bootstrap closure, seals its own std-store, and passes the upstream `k2-stage2.sh` gate (stage1
builds stage2; stage2 builds and tests a fresh app that exits 37) with rc=0; stage2 builds
stage3; stage3 seals its own std-store; stage3 builds stage4; the consumer fixture builds and
runs (exit 37) and its pass/fail/empty test matrix matches expectations under stages 1–4; the
compiler's `query_v2_tests.blood` suite passes 97/97 under stage2 and stage3 once the workspace
includes `pkg/walk` and `pkg/watch`; all artifacts are inspected as valid thin arm64 Mach-O
executables with one `libSystem` dependency. Recorded differences (stage2/stage3 metadata and
signature identifier, std-store non-identical files, missing walk/watch in the bootstrap
workspace) remain listed above for B1 review; no Linux/musl/ELF claim is made.
