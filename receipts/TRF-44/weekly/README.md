# TRF-44 weekly admission review — 2026-12-25 scan

Scope: macOS arm64 (`aarch64-apple-darwin`) campaign; this review is read-only metadata and exact-pin tree inspection with a reviewed registry edit and explicit exact-pin acquisition into the verified corpus store. Corpus results are separate from the XSH semantic frontier; no Linux/musl/ELF qualification is claimed. No third-party project script, installer, CI recipe or package manager was executed, and no source was vendored or copied into this repository.

Base: `origin/main` `41319c20357e62959947ffc7d5c1b3c97f84a4a6`; branch `lane/corpus-weekly`. Paths are sanitized: `<WT>` is the lane worktree and `<CACHE>` the shared corpus/dev cache.

## Inputs

- Discovery queue: `receipts/TRF-44/discovery/queue.md` (observed `2026-12-25T19:58:09Z`, sha256 `967a820bb2d25685aaccf09fbb0d9bbe294ff9284230df0389e4d2fa39f1a751`).
- Scan receipt: `receipts/TRF-44/discovery/2026-12-25.json` (sha256 `6420a68a2e57eb05ab41d2170f77e4398b687a871e5b78991d70a9dfca44cf08`); 15 verified new candidates pending weekly review.
- Existing registry: `corpus/blood/sources.json` 31 pins, totals 4,403 `.blood` files / 77,020,201 bytes (untouched pins).
- Method: `docs/blood-corpus.md#discovery-methodology` and the weekly admission-review procedure in `docs/blood-corpus.md` / `receipts/TRF-44/README.md`.

## Result

- 15 verified new candidates audited: **14 cleared** (13 `cleared`, 1 `cleared-with-exclusions`), **1 license-pending** (`0xZKnw/bloodc`).
- 14 cleared candidates added to `corpus/blood/sources.json` as reviewed P2 entries (exact pins, tree SHA, license audit references under `receipts/TRF-44/weekly/2026-12-25/license-audit/`); totals regenerated: **45 repositories, 4,729 `.blood` files, 96,874,591 bytes** (`P0` 5, `P1` 11, `P2` 29). Existing 31 entries and pins are unchanged.
- 14 exact-pin archives acquired and verified into `<CACHE>/corpus/store` with `corpus.py acquire`: all archive/tree digests verified against the pinned commit tree SHA, manifests written under `receipts/TRF-44/weekly/2026-12-25/manifests/`; every `blood_inventory_matches_registry` and `registry_commit_date_matches` is `true`. Totals: 462 files, 20,941,818 bytes in the 14 verified manifests (326 `.blood` files / 19,854,390 bytes among them).
- `receipts/TRF-43/progress.json` regenerated with `python3 scripts/corpus/corpus.py progress --out receipts/TRF-43/progress.json`: `totals_consistent: true`, 45 projects, 33 `discovered` (+14), existing 31 project rows byte-identical.
- No `check`/`test` attempted (bounded weekly review; most `package.lock` files pin Blood `v0.0.22`/`v0.0.23` std packages newer than the qualified 0.0.19 toolchain, and `bloodgate` declares toolchain `0.0.23`). No source vendored. Recommended next-batch priorities: `0xZKnw/blood-metal`, `adonm/blood-just`, `adonm/duckblood`.

## Per-candidate table

Root license is the pinned tree's root LICENSE SPDX (see audit JSON for full sha256 and component notes). `Manifest sha256` / `Archive sha256` are the first 16 hex of the verified acquire receipt values.

| Repository | Pin | `.blood` files / bytes | Root license | Audit result | Disposition | Manifest sha256 | Archive sha256 |
| --- | --- | ---: | --- | --- | --- | --- | --- |
| `0xZKnw/blood-metal` | `bea2805845553347b49a84c7d8587ea07be5619a` | 17 / 192101 | MIT | cleared | admitted P2 registry; recommended compiler-regression priority (macOS arm64 Metal FFI workload, README targets qualified Blood 0.0.19; MIT LICENSE, README and Rust Cargo.toml; Objective-C shim/C ABI/Python/Rust own code, no third-party notices) | `b456be83ab6038d7` | `97063ab53d06983f` |
| `0xZKnw/bloodc` | `8d243a03420f62513ece072a543bfd4ada2068ab` | 37 / 136363 | MIT (LICENSE-bpack only) | license-pending | **not admitted**; README states only `assembly/` sources and included upstream tests come from `anomalyco/bpack` `apps/assembly@a4d2b79290c24c6a9cd91a9be79a07276f36d039` under MIT (`LICENSE-bpack`); own Rust compiler/runtime (`src/`, `rt/`, `Cargo.toml`, `tests/`) have no license file or statement (NOASSERTION) | not acquired | — |
| `adonm/blood-aws` | `e03c024e9a3692ea6ab9dc8ba4625bb9022a3676` | 6 / 112760 | Apache-2.0 | cleared | admitted P2 registry; standard Apache-2.0, pure-Blood SigV4/S3/S3 Tables with tests; test-only `verify` locked to Blood v0.0.22 | `57964f261117a46a` | `2c240df3802ebc70` |
| `adonm/blood-bm25` | `7da001b277103525d61445c207882d551a3fe806` | 4 / 68816 | Apache-2.0 | cleared | admitted P2 registry; standard Apache-2.0, pure-Blood BM25 + Roaring bitmap index and Zstd segments; `bitmap`/`verify` locked v0.0.22 | `37078173fc147633` | `b1c9c33ba9c08ec3` |
| `adonm/blood-font-raster` | `9f78a7db8f50108a78f4fb5a64e647ddb3996192` | 6 / 302993 | Apache-2.0 | cleared | admitted P2 registry; standard Apache-2.0, own pure-Blood TTF/OTF/WOFF rasterizer/shaper; synthetic test fonts plus optional Linux host-path tests that skip, no bundled fonts; external `font`/`shape` at knot1.tangled.sh rev `ae37ad24cc92` and `woff`/`brotli` not in tree/unaudited | `f7384da0f48b02e3` | `ee4ea600326faa34` |
| `adonm/blood-geo` | `aec84b57b6df7e00f70cdb0a060e439dc50d835e` | 26 / 690930 | Apache-2.0 | cleared | admitted P2 registry; standard Apache-2.0, 26 pure-Blood geospatial files (`geo`, `geoio`, `pmtiles`: geometry/CRS/H3/MVT/GeoJSON/FlatGeobuf/GeoPackage/GeoParquet/GeoTIFF/Shapefile/KML/GPX/PMTiles/MBTiles); externals `s3fifo` (blood-data v0.1.1), `bsqlite`/`xml` (Blood v0.0.22) not in tree | `4b5c790de269c87b` | `58f8b80ff6c3c5a4` |
| `adonm/blood-hnsw` | `801b36e94423212eb2e3a702973a40591ac10e5e` | 4 / 97802 | Apache-2.0 | cleared | admitted P2 registry; standard Apache-2.0, pure-Blood HNSW/SIMD ANN index; test-only `verify` locked v0.0.22 | `dbb2f35372a3d2e5` | `c7edf7c8c524e64b` |
| `adonm/blood-inet` | `65245e506887ab89ebb8a5e10f573fb37a9cc142` | 3 / 25765 | Apache-2.0 | cleared | admitted P2 registry; standard Apache-2.0, small pure-Blood IPv4/IPv6 CIDR/subnet math; test-only `verify` locked v0.0.22 | `67feb630f3cc884d` | `2d73754d5747d672` |
| `adonm/blood-just` | `aa9f9d9140c28e2ba5a107bb4161dae86af2dab9` | 113 / 3975314 | Apache-2.0 | cleared-with-exclusions | admitted P2 registry; recommended compiler-regression priority (clean-room pure-Blood `just` CLI, 113 files / 3.98 MB, 329 tests); README attributes upstream `just` 1.60 changelog/completions/man page to CC0-1.0 (attribution retained); exclusions: `vendor/regex` is the vendored first-party Blood 0.0.22 regex package (MIT, no local notice) — exclude from donor slices or add MIT notice (already in `upstream/blood` corpus) | `b63210e1f7289f55` | `5e13b28d32dc5ea3` |
| `adonm/blood-qr` | `2217c21b689f0c13e5918e736987560db1455128` | 3 / 23905 | Apache-2.0 | cleared | admitted P2 registry; standard Apache-2.0, compact pure-Blood QR encoder with tests; zero external deps | `194d3b65e7de1c0c` | `832373fc73d2b8ce` |
| `adonm/blood-wayland-shm` | `1468aa312c127105f27c60f50eb7f602a5bfedec` | 6 / 297456 | Apache-2.0 | cleared | admitted P2 registry; standard Apache-2.0; own `c/wayland_shm.c` dlopen Wayland/XKB shim (no libwayland headers/source copied) and own `c/wayland_stub.c` C23 stub; Linux desktop runtime path deferred/out of macOS arm64 scope; externals `ui`/`brotli` v0.0.22, `font_raster` v0.2.0, `woff` v0.1.1, knot1 `font`/`shape` not audited | `f2825dd8669edd00` | `3c09ecb07c0ea283` |
| `adonm/blood-woff` | `a5b95cecb4bca4eb07c23c631095463c92a81317` | 5 / 136533 | Apache-2.0 | cleared | admitted P2 registry; standard Apache-2.0, pure-Blood WOFF 1.0/2.0 decoder with synthetic fixtures; optional real system/third-party font tests read Linux host paths and skip, no fonts bundled; `brotli` locked Blood v0.0.22 | `a6831b43c0359626` | `78e859210e60961f` |
| `adonm/blood-xlsx` | `bd8933bd3c8e06b2ed99930b9a4b99a9ef154c0a` | 4 / 81589 | Apache-2.0 | cleared | admitted P2 registry; standard Apache-2.0, pure-Blood `.xlsx` OOXML reader/writer and own ZIP32/ZIP64 codec with tests; `xml`/`verify` locked v0.0.22 | `3ab8da430d07dd57` | `d82ba98e77b1e96f` |
| `adonm/bloodgate` | `04d9615080cebe5b649685b5bb3eb8b739af9030` | 32 / 1256934 | Apache-2.0 | cleared | admitted P2 registry; standard Apache-2.0 text with whitespace-only leading/trailing blank-line digest difference (`c95bae1d…`); own pure-Blood CLI/server + `install.sh`/`SKILL.md`/SVG docs; declares toolchain 0.0.23 and locks 8 std deps at Blood v0.0.23, so compiler-incompatible with qualified 0.0.19 until a reviewed toolchain upgrade | `cbbaa2e3c8fe73c3` | `928464df9d26c4ed` |
| `adonm/duckblood` | `9b75b310af6841d91a8103421d5898abb1539d81` | 97 / 12591492 | Apache-2.0 | cleared | admitted P2 registry; recommended compiler-regression priority pending dependency closure (pure-Blood OLAP/geospatial engine, 97 files / 12.59 MB, own Go `database/sql` bindings, generated C ABI header, scripts/thorn tooling); 35 locked external deps across Blood v0.0.22 std packages, adonm/blood-data v0.1.1, blood-sql v0.1.2, blood-geo v0.3.1 and leaf packages not in tree/unaudited | `70fd29292fef6467` | `e2f3da25f2748092` |

Totals admitted this review: 14 repositories, 326 `.blood` files, 19,854,390 `.blood` bytes; 462 files / 20,941,818 total bytes in the verified manifests.

## Evidence map

- `receipts/TRF-44/weekly/2026-12-25/license-audit/<owner>__<repo>.json` — 15 component-level audit records (schema `transfusion.blood-corpus.license-audit/v1`): exact commit, tree SHA, manifest sha256 (null for the un-acquired license-pending repo), root LICENSE path/sha256/SPDX, components, external dependency closure, exclusions, notices, negative results and disposition.
- `receipts/TRF-44/weekly/2026-12-25/manifests/<owner>__<repo>.{tsv,json}` — 14 exact-pin verified store manifests and acquire summaries (archive URL/sha256/bytes, tree SHA, manifest sha256, file/blood counts, license files, package manifests, registry inventory reconciliation).
- `receipts/TRF-44/discovery/2026-12-25.json` and `queue.md` — discovery scan and durable queue source.
- Scratch read-only text snapshots and Git tree listings were fetched into `<WT>/.work/tmp/trf44-weekly/` (disposable, not committed); their derived digests and findings are recorded in the committed audit JSONs.

## Commands and verification

1. Read-only exact-pin inspection (explicit network metadata only; no third-party script):
   - recursive Git tree listing per candidate via read-only GitHub API at the pinned commit/tree;
   - raw text file fetch at the pinned commit to `<WT>/.work/tmp/trf44-weekly/raw/` for LICENSE/NOTICE/README/manifests/source header scan (no source kept);
   - verified scan counts (`.blood` files/bytes, manifests, license files) equal the pinned tree listings for all 15 candidates.
2. Reviewed registry edit: appended 14 cleared P2 entries with exact pins, tree SHA, license audit reference and license review status to `corpus/blood/sources.json`; regenerated totals. Existing 31 entries and pins unchanged (verified: only totals fields and appended entries differ from base).
3. Explicit exact-pin acquisition into `<CACHE>/corpus/store`:

```
cd <WT>
export PATH=/usr/bin:/bin:/usr/sbin:/sbin
export XDG_CACHE_HOME=<CACHE> HOME="$PWD/.work/home" TMPDIR="$PWD/.work/tmp" BLOOD_COLOR=never
python3 scripts/corpus/corpus.py acquire \
  --project 0xZKnw/blood-metal \
  --project adonm/blood-aws --project adonm/blood-bm25 --project adonm/blood-font-raster \
  --project adonm/blood-geo --project adonm/blood-hnsw --project adonm/blood-inet \
  --project adonm/blood-just --project adonm/blood-qr --project adonm/blood-wayland-shm \
  --project adonm/blood-woff --project adonm/blood-xlsx --project adonm/bloodgate \
  --project adonm/duckblood \
  --receipts-dir receipts/TRF-44/weekly/2026-12-25
```

   Result: `ok: true`, 14/14 `NEW` verified store entries (`store_hit: false`), 0 failed; every tree SHA matched the pinned commit tree, every manifest sha256 recorded, `blood_inventory_matches_registry: true` and `registry_commit_date_matches: true` for all 14. First attempt with `gh` on PATH failed because the isolated HOME has no authenticated `gh`; the tool was rerun with `gh` hidden from PATH so it used its unauthenticated read-only `urllib` path (14 GitHub API commit lookups, public read-only, no credentials used). Acquire summaries' `manifest_path` fields were sanitized to `<WT>/receipts/TRF-44/weekly/2026-12-25/manifests/...`; no absolute host paths remain in `receipts/TRF-44/weekly/`.
4. Progress regeneration:

```
python3 scripts/corpus/corpus.py progress --out receipts/TRF-43/progress.json
```

   Result: exit 0, `totals_consistent: true`, `projects: 45`, `acquired_manifest_verified: 8`, `vendored_slices: 7`, `check_attempted: 8`, `test_attempted: 8`, `by_disposition.discovered: 33`.

## Recommendations for the next intake batch

1. **`0xZKnw/blood-metal` — recommended priority compiler-regression workload.** Small (17 `.blood` files / 192 KB) native macOS arm64 Metal compute library whose README targets the qualified Blood 0.0.19 toolchain and whose `metal/package.blood` compiles an Objective-C FFI shim (`c_sources: ["shim/metal_shim.m"]`, frameworks Metal/Foundation). It exercises FFI, C ABI cdylib/header generation and macOS-specific compiler paths on the current qualified toolchain; run bounded offline `check`/`test` under isolated scratch as the first next-batch action.
2. **`adonm/blood-just` — recommended priority compiler-regression workload and CLI/parser donor.** Clean-room Apache-2.0 pure-Blood implementation of `just` with 113 `.blood` files / 3.98 MB and 329 native tests; no external package dependencies (`package.lock` empty) apart from the audit-excluded vendored first-party `vendor/regex`. Run bounded `check`/`test` for regression evidence and evaluate parser/CLI slices for BXSH.
3. **`adonm/duckblood` — recommended priority compiler-regression workload once dependency closure is available.** Largest candidate (97 `.blood` files / 12.59 MB, vectorized OLAP/geospatial engine); it is not self-contained: 35 locked dependencies span four adonm monorepos plus Blood v0.0.22 std packages. Only admit a bounded source slice or run check/test after auditing/fetching that closure; too heavy to vendor whole.
4. **Small pure-Blood codec/library donors for BXSH and structured-data surfaces.** `blood-woff` (WOFF 1/2), `blood-xlsx` (ZIP32/64 + OOXML), `blood-qr`, `blood-inet`, `blood-bm25`, `blood-hnsw`, `blood-aws` are small, single-license pure-Blood donors with tests; good next candidates for bounded acquisition `check`/`test` and selective slices, noting `package.lock` targets Blood v0.0.22 (`verify` test dep and std packages like `xml`, `bitmap`, `brotli`).
5. **Larger/constrained candidates:** `blood-geo` (690 KB geospatial workspace with `s3fifo`/`bsqlite` external deps) and `blood-font-raster` (external `font`/`shape` at knot1.tangled.sh rev `ae37ad24cc92`) are useful donors after auditing their external dependency closures; `blood-wayland-shm` has no macOS desktop runtime (headless stub only; Linux deferred/out of scope); `bloodgate` requires toolchain 0.0.23 and is study-only until a reviewed toolchain upgrade reaches the protected frontier.
6. **Registry/evidence follow-up (not owned by this lane):** `progress` reads manifests/audits only from `receipts/TRF-43/manifests/` and `receipts/TRF-43/license-audit/`, so the 14 weekly-acquired/audited entries currently show `manifest_verified: false` and `license_audit: null` in `receipts/TRF-43/progress.json` (derived disposition `discovered`) even though the registry records `intake.license_audit` receipts and verified manifests live under `receipts/TRF-44/weekly/2026-12-25/`. The intake lane/coordinator can promote those receipts into the TRF-43 receipt directories (or extend `progress` to read the weekly receipt path) if progress should reflect `acquired_manifest_verified` and audit states. `scripts/corpus/corpus.py` was not edited by this lane.

## Validation and negative controls

- Existing 31 registry entries and pins verified identical to base (`corpus/blood/sources.json` diff is only the recomputed totals and the 14 appended entries); `P0` 5 / `P1` 11 pins unchanged.
- Negative control: `python3 scripts/corpus/corpus.py acquire --project 0xZKnw/bloodc` exits 1 with `corpus: error: repo 0xZKnw/bloodc is not in corpus/blood/sources.json`, confirming the license-pending candidate is not admitted; `<CACHE>/corpus/store/verified/` has entries for the 14 cleared candidates and none for `0xZKnw/bloodc`; no files added under `corpus/blood/vendor/`.
- Sanitization check passed over the 47 new/changed receipt and registry files: valid JSON and no absolute host home paths, checkout owner names or host temp paths.
- Progress reconciliation: `python3 scripts/corpus/corpus.py progress` exits 0 with `totals_consistent: true`; only the 14 appended projects are new, and the original 31 progress rows are byte-identical to base.

## Deferred, excluded and gaps

- **License-pending (excluded from registry, store and vendoring):** `0xZKnw/bloodc` — only `LICENSE-bpack` (MIT, (c) 2026 Anomaly) covers bpack-derived `assembly/` sources and included upstream tests; its own Rust compiler/runtime (`src/`, `rt/`, tests) has no license file or statement. Revisit only if the author clarifies repo-wide licensing; the bpack `assembly/` subtree alone is MIT-cleared.
- **Exclusions recorded:** `adonm/blood-just` `vendor/regex` (first-party Blood 0.0.22 regex package; exclude from donor slices or retain upstream MIT notice), tooling/docs/assets outside source slices.
- **External dependency closures not in tree and not audited here:** knot1.tangled.sh `font`/`shape` rev `ae37ad24cc92e8dc81012828b6f8009e7d03afa7` (blood-font-raster, blood-wayland-shm); `adonm/blood-data` v0.1.1, `adonm/blood-sql` v0.1.2, `adonm/blood-geo` v0.3.1 and leaf adonm packages (duckblood 35-dep lock; blood-geo `s3fifo`); `adonm/blood-woff` v0.1.1 and `adonm/blood-font-raster` v0.2.0 tags; `anomalyco/blood` std packages at v0.0.22/v0.0.23; Cargo crates and six pinned upstream repos in `bloodc` `tests/corpus.json`. No third-party dependency source was fetched or executed.
- **Compiler/toolchain gaps:** no `check`/`test` was run in this review. `package.lock` std-dep pins target Blood v0.0.22 for most adonm candidates, and `bloodgate` declares toolchain 0.0.23 with v0.0.23 deps; the qualified toolchain remains 0.0.19. `blood-metal` README targets 0.0.19 and `blood-woff` README targets 0.0.19 while its lock pins `brotli` v0.0.22 — check/test outcomes are deferred to the next bounded intake batch.
- **Platform gaps:** `adonm/blood-wayland-shm` Linux Wayland/XKB runtime path is unqualified on macOS arm64 (only the headless stub applies); optional real-font tests in `blood-font-raster`/`blood-woff` reference Linux host paths and no font fixtures were bundled/imported.
- **Tooling observation:** `corpus.py acquire` with `gh` available but unauthenticated in an isolated HOME raises instead of falling back to unauthenticated `urllib`; workaround was hiding `gh` from PATH. Not fixed in `scripts/corpus/` (outside this lane's paths).
- No PR opened; branch `lane/corpus-weekly` is pushed for captain validation/merge.
