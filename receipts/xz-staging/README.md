# xz-staging — stage upstream `pkg/xz` instead of duplicating it under `libs/`

Scope: **macOS arm64** (`aarch64-apple-darwin`) only. Linux/musl/ELF qualification is
deferred and unrun. Branch `lane/xz-staging`, based on `origin/main` at `a90d4a13` and
merged with `origin/main` `c938b9d7` (strict-v2 baseline ratcheted to **10,893**
protected ids) before the landing gate.

Owner steering (2026-12-28, 9daea56c, review of `a90d4a13`): stop retaining a second copy
of upstream XZ source. `libs/xz` duplicated six files from `upstream/blood/pkg/xz`
alongside Transfusion's own `xz/lzma1.blood`. The package is now staged directly from the
pristine pinned snapshot during workspace construction and the narrow LZMA1 extension is
applied separately.

## Inputs and environment

| Input | Value |
| --- | --- |
| Base main | `a90d4a13`; merged `origin/main` `c938b9d7` (includes `ba8712c9` bootstrap closure provenance regen, untouched by this lane) |
| Branch | `lane/xz-staging` |
| Frontier baseline | `apps/bxsh/compat/frontier/baseline.json` (strict-v2, **10,893** protected ids, SHA-256 `0a5f821baa4098814a84fbd9908826ef3e4f893ce115d6e176c0daa26a32dbec`) |
| New dev-build identity | `4213651914397fbafd55f0d02f652ca55d59029e227f71330567ecbed132b0cc` |
| Sealed entry | `<CACHE>/devbuild/entries/4213651914397fbafd55f0d02f652ca55d59029e227f71330567ecbed132b0cc` |
| Host | Apple M5 Max arm64, macOS 27.3.1 (build 26C91), Darwin 27.3.0, Apple clang 21.0.0.0 (clang-2100.4.1.1) |
| SDKs installed | `/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk -> MacOSX27.3.sdk` (27.3, default for `/usr/bin/clang`); `/Applications/Xcode.app/Contents/Developer/Platforms/MacOSX.platform/Developer/SDKs/MacOSX.sdk` (27.2, Xcode 27.2) |
| Candidate `xsh` (SDK 27.2) | 4,695,120 B, SHA-256 `8772cac43ae9129ba124cc7736700f2f8ced37edecc6536aa96477dcafc3f60a` |
| Candidate `xsht` (SDK 27.2) | 5,307,185 B, SHA-256 `0d39a573e24807659e7fddd56b2e4c119595850cd2f46421a9290153c0afe4c4` |

`<MAIN>` in commands below is the common checkout `/Users/josh/repos/laputa-systems/transfusion`,
`<WT>` is this lane worktree, `<CACHE>` is the shared `.work/cache`.

## What changed

### Removed duplicated upstream copy from `libs/xz/`

Deleted 7 files that were byte-identical copies of `upstream/blood/pkg/xz` (verified by
`shasum -a 256` against the pristine tree and `provenance/blood-source.manifest.tsv`):

| File | Lines | Bytes |
| --- | ---: | ---: |
| `libs/xz/README.md` | 58 | 6,164 |
| `libs/xz/package.blood` | 8 | 338 |
| `libs/xz/xz.blood` | 233 | 10,521 |
| `libs/xz/xz/check.blood` | 184 | 5,543 |
| `libs/xz/xz/encode.blood` | 164 | 5,873 |
| `libs/xz/xz/lzma2.blood` | 490 | 18,273 |
| `libs/xz/xz/lzma_encode.blood` | 608 | 23,032 |
| **total** | **1,745** | **69,744** |

`libs/xz/` is gone; no copy of any upstream `pkg/xz` source remains under `libs/`.

### Kept the narrow extension at `libs/xz-ext/` (non-package)

| File | Notes |
| --- | --- |
| `libs/xz-ext/lzma1.blood` | moved from `libs/xz/xz/lzma1.blood`; 224 lines / 11,361 B (was 223 / 11,264; one added doc line noting MIT licensing and Transfusion ownership); still `namespace xz` and compiled only when staged as `libs/xz/xz/lzma1.blood` |
| `libs/xz-ext/LICENSE` | MIT license, unchanged (git rename from `libs/xz/LICENSE`) |
| `libs/xz-ext/PROVENANCE.md` | rewritten: staged from `upstream/blood/pkg/xz` at pin `anomalyco/blood@427981f4d5a53da52eaa1f70b75170bd23c2de46` (v0.0.25) by `scripts/bootstrap-chain.sh apps_build_with`; only `lzma1.blood` is Transfusion-owned; no copy retained under `libs/` |
| `libs/xz-ext/README.md` | new: `libs/xz-ext` has no `package.blood`, is never a workspace member on its own, and is applied over the staged upstream package |

`libs/xz-ext` has no `package.blood`; the `libs/*` loop in `apps_build_with` skips it by
name and any other real directory without `package.blood` still fails the step.

### Staging in `scripts/bootstrap-chain.sh` `apps_build_with`

The `libs/*` loop still stages `compress`, `formats`, `unicode` to `apps-ws/libs/<name>`
and skips `xz-ext`. An explicit step (lines 554–583) then:

```sh
apps_xz_pkg=$root/upstream/blood/pkg/xz
apps_xz_ext=$root/libs/xz-ext/lzma1.blood
[ -d "$apps_xz_pkg" ] && [ ! -L "$apps_xz_pkg" ] ||
    die "missing pristine upstream xz package at $apps_xz_pkg"
[ -f "$apps_xz_pkg/package.blood" ] && [ ! -L "$apps_xz_pkg/package.blood" ] ||
    die "upstream xz package has no regular package.blood at $apps_xz_pkg"
apps_xz_link=$(find "$apps_xz_pkg" -type l -print 2>/dev/null | head -n 1)
[ -z "$apps_xz_link" ] || die "upstream xz package contains a symlink: $apps_xz_link"
[ -f "$apps_xz_ext" ] && [ ! -L "$apps_xz_ext" ] ||
    die "missing LZMA1 extension at $apps_xz_ext"
mkdir -p -- "$chain/apps-ws/libs/xz"
cp -R "$apps_xz_pkg/." "$chain/apps-ws/libs/xz/"
cp "$apps_xz_ext" "$chain/apps-ws/libs/xz/xz/lzma1.blood"
apps_members='"libs/*", "bxsh", "bxsht"'
```

It writes `Workspace { members: ["libs/*", "bxsh", "bxsht"] }`, records the SHA-256 of
`apps/bxsh/package.blood`, `apps/bxsht/package.blood`, the staged library manifests,
`upstream/blood/pkg/xz/package.blood`, `libs/xz-ext/lzma1.blood` and the staged
`libs/xz/{package.blood,xz/lzma1.blood}` with `note`, and appends the sorted digest list of
every file under staged `libs/xz` plus `staged-xz-tree-sha256`. Plain `cp -R`; no symlinks
into `upstream/` are created.

`libs/compress/package.blood` and `docs/toolchain.md` (workspace table, staging
paragraphs, identity-input note) now describe the staged package; historical receipts
(`receipts/compression`, `receipts/consolidation-slice1`) were not rewritten.

### Staged tree and digests (after the sealed build)

`.work/chain/apps-ws/libs/xz` has 9 files: the 8 pristine upstream files plus
`xz/lzma1.blood`. `diff -r upstream/blood/pkg/xz .work/chain/apps-ws/libs/xz` reports only
`Only in ...: xz/lzma1.blood`; `cmp libs/xz-ext/lzma1.blood
.work/chain/apps-ws/libs/xz/xz/lzma1.blood` is identical. All 8 upstream files match
`provenance/blood-source.manifest.tsv` byte-for-byte (`all_upstream_staged_match_manifest
True`). Full list in [`staged-xz-digests.txt`](staged-xz-digests.txt); staged tree digest
`staged-xz-tree-sha256 35f7e3ab1a5c23a9b3e2ddf6c6e9e31161af36d751625c87a3e0148e3c758c1d`.
`libs/xz-ext/lzma1.blood` = `038b903393d4c03c2b9ba17019843613ea500be2453253aa6c2cd4965785c586`.

`stage4 --json check` packages: `["bxsh", "bxsht", "compress", "formats", "unicode", "xz"]`
— `xz` and `compress` present, `xz-ext` absent.

### Fail-closed staging controls

A dry run of the exact `apps_build_with` staging block against a scratch root
(`.work/tmp/fake-root`, removed afterwards) recorded in
[`staging-controls.txt`](staging-controls.txt):

| Case | Result |
| --- | --- |
| positive (pristine `pkg/xz` + `libs/xz-ext/lzma1.blood`) | rc=0; staged tree = upstream + `xz/lzma1.blood`; workspace `["libs/*", "bxsh", "bxsht"]` |
| upstream `pkg/xz/package.blood` missing | rc=1 `chain: upstream xz package has no regular package.blood at <WT>/…/upstream/blood/pkg/xz` |
| symlink inside upstream `pkg/xz` | rc=1 `chain: upstream xz package contains a symlink: <WT>/…/upstream/blood/pkg/xz/link.blood` |
| `libs/xz-ext/lzma1.blood` missing | rc=1 `chain: missing LZMA1 extension at <WT>/…/libs/xz-ext/lzma1.blood` |
| real `libs/broken/` without `package.blood` | rc=1 `chain: libs/broken has no regular package.blood` |

## Dev-build identity and chain replay

Editing `scripts/bootstrap-chain.sh` changes the devbuild identity (it is hashed by
`dev_identity_compute`). The new identity is
`4213651914397fbafd55f0d02f652ca55d59029e227f71330567ecbed132b0cc`
([`dev-identity.tsv`](dev-identity.tsv)); its only difference from the previous
`4146322f…` record is `input scripts/bootstrap-chain.sh d48138e5…` (was `0f59d89d…`).
No pin, lock, expected digest or identity check was modified.

### SDK 27.2 vs 27.3 finding (host CLT changed since the T06 pins)

The first `apps/build` (plain env, no `SDKROOT`) missed the store, replayed the full chain
in 645 s (all 13 steps rc=0, `reproduce` PASS), then **refused to seal**:

```text
dev-store: REFUSE SEAL: stage3 sha256 7e803ff81de622051d738bdf5b38575e5006c21232ab435c7308a5aa5d6f3c3c != expected 1cce6b1bc2161f3242bdd49728b234fef257e862625613d1cf0371dd4feb0268
```

Stage3/stage4 were 44,267,267 B each and content-identical to each other; the only
non-signature difference from the pinned binaries was the `LC_BUILD_VERSION` `sdk` field at
file offset `0x6b9`: `0x03` (SDK 27.3) versus `0x02` (SDK 27.2), confirmed with `otool -l`
(`sdk 27.3` vs `sdk 27.2`). The host CommandLineTools SDK was updated to
`MacOSX27.3.sdk` (symlink `MacOSX.sdk`, mtime 2026-12-27 19:45), and `/usr/bin/clang`
links against it by default; the pinned T06 expected digests were qualified with Xcode 26.3
/ MacOSX SDK 27.2 (still installed inside Xcode 27.2).

With `SDKROOT=/Applications/Xcode.app/Contents/Developer/Platforms/MacOSX.platform/Developer/SDKs/MacOSX.sdk`
(SDK 27.2) the chain reproduces the pinned artifacts exactly and seals:

- full chain (with `SDKROOT`): **549 s**, all 13 steps rc=0; stage3
  `1cce6b1bc2161f3242bdd49728b234fef257e862625613d1cf0371dd4feb0268`, stage4
  `ab9059cb3614d3b8d735ef48814c7b4c8a365dece59193b570322916046bb798`, std-store manifest
  `f7e86653…`, `sysroot.k2` 9,529 B `42d41703…`; sealed entry `42136519…` in 3 s;
  `dev-apps-build` total 594 s. Step times in [`chain-steps.tsv`](chain-steps.tsv).
- Warm `apps/build` (plain env): verified store **HIT** in 38 s (`post-build-verify OK`);
  links apps with the default CLT SDK 27.3 → `xsh cae1a987…`, `xsht 8b3e967b…`.
- Warm `apps/build` with `SDKROOT` (SDK 27.2): verified store **HIT** in 38 s → `xsh
  8772cac4…` (4,695,120 B), `xsht 0d39a573…` (5,307,185 B), identical to the seal-run
  outputs. **Every check/test/oracle/gate below used these SDK 27.2 binaries.**

This is a host-SDK selection workaround, not a change to the identity check or pins.
Removal condition: when the default host SDK matches the pinned digests (or the T06 pins
and expected constants are re-qualified for SDK 27.3), drop `SDKROOT`.

## Verification

All commands used `HOME="$WT/.work/home" TMPDIR="$WT/.work/tmp" BLOOD_COLOR=never`,
`XDG_CACHE_HOME`/`TRANSFUSION_CACHE=<CACHE>`, and the sealed entry's stage4 with
`BLOOD_STD_STORE="$WT/.work/chain/dev-std-store" BLOOD_OBJ_CACHE=0
BLOOD_NO_VERDICT_CACHE=1` from `.work/chain/apps-ws`.

| Gate | Result |
| --- | --- |
| `apps/build` (cold, `SDKROOT` SDK 27.2) | store miss → full chain 549 s → sealed entry `42136519…` 3 s; total 594 s; `bxsh.main`/`bxsht.main` query-v2 ok |
| `apps/build` (warm, plain env; `SDKROOT`) | verified store HIT 38 s, `post-build-verify OK`, binaries as above |
| `stage4 --json check` (fresh DB) | `ok: true`, `diagnostics: []` (0), `route: query-v2`, packages `bxsh, bxsht, compress, formats, unicode, xz` |
| `stage4 --json test bxsh` (fresh DB) | `ok: true`, picked 394, executed 394, cached 0, **passed 394**, failed 0, skipped 0, refused 0 |
| `stage4 --json test formats` | `ok: true`, picked 222, **passed 222**, failed 0, refused 0 |
| `stage4 --json test unicode` | `ok: true`, picked 229, **passed 229**, failed 0, refused 0 |
| `stage4 --json test libs/compress` | `ok: true`, picked 127, **passed 127**, failed 0, refused 0 |
| `stage4 --json test compress` | rc=2 **refused ambiguous**: `std.compress.gzip.compress, std.compress.zstd.compress, std.simd.u8x16.compress, std.simd.u8x32.compress, std.simd.u8x64.compress, xz.compress`; `libs/compress` has no `test` blocks of its own |
| `stage4 --json test xz` | `ok: true`, picked 152, executed 152, **passed 152**, failed 0, refused 0 — includes the 25 upstream `xz.*` tests from staged `libs/xz/xz_tests.blood` |
| `stage4 --json test xz_tests` | rc=2 refused `unknown test target` (the file is a package test file, not a target name) |
| Oracles (`scripts/oracle.py verify`) | s1 **7/7**, x12a **2/2**, argv **12/12**, all `pass: true`, `problems: []` |
| Compression probe | reference `.work/ref/xsh` and candidate `out/xsh` both rc=0; 22-line outputs byte-identical to each other and to `receipts/compression/probes/compression_probe.{reference,candidate}.txt` |
| Scoped frontier probe | 5 compression test files (`core/tests/test-compress.xsh`, `test-unlzma.xsh`, `test-bb-unlzma.xsh`, `dev/tests/test-compression.xsh`, `tests/xsh/stdlib/compression.xsh`): 76 tests, protected in_scope 76, **matched 76**, regressed `[]`, problems `[]`, rc=0 |
| Landing gate, 10,893 protected ids | see below |

### Landing gate (10,893 protected ids, main baseline `0a5f821b…`)

Command (from `<WT>`):

```sh
env HOME="$PWD/.work/home" TMPDIR="$PWD/.work/tmp" BLOOD_COLOR=never \
  python3 <MAIN>/scripts/frontier.py run \
  --candidate "$PWD/.work/chain/out/xsht" --candidate-xsh "$PWD/.work/chain/out/xsh" \
  --source <MAIN>/.work/xsh-ref \
  --protected-baseline "$PWD/apps/bxsh/compat/frontier/baseline.json" \
  --jobs 8 --timeout 120 --memory-mb 4096 --out-dir "$PWD/.work/tmp/gate"
```

| Run | Command settings | Elapsed | matched | differ | protected matched | regressed (infra) | problems |
| --- | --- | ---: | ---: | ---: | ---: | --- | --- |
| gate 1 | `--jobs 8 --timeout 120 --memory-mb 4096` | 489.3 s | 10,891 | 2 | 10,891 / 10,893 | `test-dd.xsh::test_dd_streams_output_records_to_a_fifo` (timeout/candidate, watchdog), `test-tail.xsh::test_tail_last_lines_of_a_large_file_seek_backward_across_chunks` (error/memory-limit, 4096 MB cap) | `[]` |
| gate 2 | `--jobs 8 --timeout 180 --memory-mb 8192` | 499.4 s | 10,892 | 1 | 10,892 / 10,893 | `test-dd.xsh::test_dd_streams_output_records_to_a_fifo` (timeout/candidate, watchdog) | `[]` |
| recheck (2 ids) | `--jobs 1 --timeout 180 --memory-mb 2048` | 2.28 s | 1 / 2 | 1 | 1 / 2 | tail row memory-limit; dd row **matched** | `[]` |
| recheck (2 ids) | `--jobs 1 --timeout 180 --memory-mb 4096` | 4.25 s | 1 / 2 | 1 | 1 / 2 | tail row memory-limit; dd row **matched** | `[]` |
| recheck (2 ids) | `--jobs 1 --timeout 180 --memory-mb 8192` | 7.68 s | **2 / 2** | 0 | **2 / 2** | **`[]`** | `[]` |

Both full-gate runs were incomplete only by infrastructure: gate 1 had 1 watchdog timeout and 1 memory-cap kick
(`timeouts_excluded` 1 on each gate run, never matched); gate 2 matched the tail row at 8192 MB and timed out
only on the `dd` FIFO test under 8-job load. The two-id recheck (`recheck-2.json`: a copy of
`baseline.json` with `protected` filtered to those two ids) matched `test_dd_streams_output_records_to_a_fifo`
at 180 s / 2048 MB, 4096 MB and 8192 MB, and matched
`test_tail_last_lines_of_a_large_file_seek_backward_across_chunks` at 180 s / 8192 MB. Manually running that
tail test (`xsht test --exact-id …` in a copy of `.work/xsh-ref`) passes in 7.7 s with peak RSS
3,965,452,288 B (3,781 MiB), i.e. just under the 4096 MiB cap and marginal under 8-job load.

Union of gate 2 and the 2-id 180 s / 8192 MB recheck covers all **10,893 / 10,893** protected ids with
**0 genuine regressions** (`matched_by_outcome`: passed 9,684, skipped 1,195, failed 13; refused 0; `problems []`
in every run). Evidence summary in [`gate-summary.json`](gate-summary.json). Gate 2 `matched_sha256`
`9e29e3131d9470baaf0088a8efaa0ee6ece3d87a240d149f866b45fd2d7a3948`; gate 1 `matched_sha256`
`9cb1ab0f7262d75a907dae4b02fdc4b8be44e0bf9a3845368fd0d7085889dc10`.

## Gaps and notes

- macOS arm64 only; Linux/musl/ELF builds and qualification remain deferred and unrun.
- Host SDK drift: the unmodified full chain cannot seal on this host once the default CLT
  SDK moved to 27.3, because `scripts/bootstrap-chain.sh` pins the T06 stage3/stage4
  digests built with SDK 27.2; `SDKROOT` selects the installed Xcode 27.2 SDK as recorded
  above. `dev_identity_compute` records `Darwin/arm64` and the `/usr/bin/clang --version`
  line, neither of which changed, so the identity hash does not distinguish the two SDKs.
- `stage4 test compress` is ambiguous because `compress` also matches `std.compress.*` and
  `xz.compress` symbols; `libs/compress` has no test blocks, so `test libs/compress`
  (127/127) is the usable target and the compression behavior is covered by the probe,
  `test bxsh`, the xz package tests (`test xz`) and the compression frontier rows.
- `libs/xz-ext/lzma1.blood` gained one doc-comment line (MIT/ownership) relative to the
  file previously at `libs/xz/xz/lzma1.blood`; code is unchanged.
- Historical receipts `receipts/compression/README.md` and
  `receipts/consolidation-slice1/README.md` still describe the old `libs/xz` copy and were
  not rewritten (historical records).
- `provenance/blood-bootstrap-closure.json`, `provenance/blood-package-{classification,graph}.tsv`
  and `scripts/{bootstrap-closure.sh,refresh.py}` differ from `a90d4a13` only by the
  merged `origin/main` commit `ba8712c9`; this lane did not touch `provenance/`, `locks/`,
  `upstream/blood`, `docs/roadmap.md`, `TODO.md` or `scripts/frontier.py`.
