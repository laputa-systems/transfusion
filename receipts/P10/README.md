# P10 benchmark baseline receipt (TRF-32)

Bounded startup/preparation/runtime baseline for the Blood-native `bxsh`
binaries (`out/xsh`, `out/xsht`) against the pinned Rust XSH reference. Baseline
only: no source was changed and no optimization is claimed.

## Scope and inputs

- Scope: macOS arm64 (`aarch64-apple-darwin`) only. No Linux, musl or ELF
  qualification is claimed or implied.
- Base main SHA: `93601aa9201f78c725d5a80598592880b7766492`
  (`docs(todo): close TRF-36 after normalizer fix merged`), branch `lane/p10`.
- Generated: `2026-12-24T08:40:55Z` (run started `2026-12-24T08:40:43Z`).
- Host: macOS 27.3 (build 26C62), Darwin 27.3.0 arm64, Apple M5 Max,
  18 logical CPUs, 51,539,607,552 bytes RAM, Python 3.9.6.
- Host load average recorded at start `12.96 / 17.38 / 22.93` and at end
  `12.17 / 16.99 / 22.69`. The host is shared and loaded; no page-cache drop or
  CPU pinning was performed. Prefer CPU/RSS ratios; wall time is conditional on
  these recorded conditions and is not a stable or release claim.
- All paths in raw/summary receipts are sanitized with `<WT>` / `<SCRATCH>`
  placeholders. Binaries are never committed.

### Binary identities

| Role | Binary | Bytes | SHA-256 |
|---|---|---|---|
| Candidate | `<WT>/.work/chain/out/xsh` | 384,192 | `9eac94fbcdc142d810e1fa30167bacb184410570d85be2e22a1453992bfe31de` |
| Candidate | `<WT>/.work/chain/out/xsht` | 450,577 | `8fbf4a7560568bb7d3101de6af82ba07d2d143b9c44425eb87c6070a7f5f96e1` |
| Reference | `<WT>/.work/ref/xsh` | 48,232,880 | `8e73634a55cc904b7373f4cebe94939064c84646c6436ae6e8dfac010259352c` |
| Reference | `<WT>/.work/ref/xsht` | 57,352,688 | `8e283d2be24ab41e2c4bc2ed97039bfe984a869a0e83be0e69e8179a3eaecce7` |

Candidate digests match the T06 canonical `out/xsh` / `out/xsht` digests.
Reference source pin is `laputa-systems/xsh@6aa5a740ab1fb218bad6ec161c96edbfda9d99c8`;
the binaries were copied from an existing digest-verified worktree copy
(`<MAIN>/.work/wt/x10/.work/ref/{xsh,xsht}`, identical to `<MAIN>/.work/wt/x15a/.work/ref/`
and matching `receipts/S1/README.md`). `xsh-test-helper` was neither copied nor
needed for these cells.

### Candidate build identity (shared verified dev store)

Shared cache entry: `<MAIN>/.work/cache/devbuild/entries/bc3c026944837cfa542270be0393086821e60ec1b5d5ab69a35cda7d1e2dc1c7`
(`dev-store HIT`).

| Entry digest | Value |
|---|---|
| Dev identity | `bc3c026944837cfa542270be0393086821e60ec1b5d5ab69a35cda7d1e2dc1c7` |
| `manifest.tsv` SHA-256 | `6f45727d5be183e2ee310808d0feff5edb55904842fb6b51322edae4bb06d739` |
| `stage4` SHA-256 / bytes | `fc7812caebd233a66e066c2f31e897b6e431e97f6e432f02fb8704d0f7a75435` / 41,742,035 |
| `std_store_manifest_sha256` | `f644ab0b46cd11626f363c01de581f6512504cd9b3078c02d183e18acd6c28bb` |
| `std-store/sysroot.k2` SHA-256 / bytes | `406c1d601230325576353580fb6dfc27002513f1512ac60c38565b01275b1d2a` / 9,049 |

### ZXSH availability

ZXSH at the roadmap pin `joshuarli/big-pile-of-zig@3e795e6a627c17e33281a61492c70d92f6bedb00`
was not available offline on this host. A local build exists at
`<HOME>/repos/big-pile-of-zig/zig-out/bin/{zxsh,zxsht}` from checkout HEAD
`74888c8285d1ce3755d98e1b16963627732a7f30` (not the roadmap pin); it was not
used as a comparator and no ZXSH comparison is claimed. No network fetch was
performed.

## Exact commands and results

Run from `<WT>` (the lane worktree):

```sh
export XDG_CACHE_HOME=<MAIN>/.work/cache
export HOME="$PWD/.work/home" TMPDIR="$PWD/.work/tmp" BLOOD_COLOR=never
mkdir -p .work/home .work/tmp
sh bootstrap/buildlib-tasks build.xsh run apps/build
```

Result: `dev-store HIT` for identity `bc3c0269…1c7`; log
`.work/chain/logs/dev-apps-build.log`; candidate digests above unchanged from
T06 canonical.

```sh
mkdir -p .work/ref
cp <MAIN>/.work/wt/x10/.work/ref/xsh <MAIN>/.work/wt/x10/.work/ref/xsht .work/ref/
shasum -a 256 .work/ref/xsh .work/ref/xsht
```

Result: digests match the reference identities in the table above.

```sh
python3 benchmarks/run.py run --pairs 9 --timeout 30
python3 benchmarks/run.py verify --summary receipts/P10/summary.json --check-binaries
python3 benchmarks/selfcheck.py
```

Results:

- `run`: wrote `receipts/P10/summary.json` and 21 raw JSONL files (378 samples:
  7 main cells × 2 modes × 9 pairs × 2 roles, 2 cache workloads × 9 pairs × 2
  variants, 5 stage sizes × 9 pairs × 2 roles). Elapsed ~12 s.
- `verify --check-binaries`: `verify: OK (21 raw files, 378 samples, 7 main
  cells, 2 cache workloads, 5 stage sizes)` (rc=0).
- `selfcheck`: baseline accepted, 6 tampered receipts rejected (rc=0); full
  output saved in `receipts/P10/selfcheck.txt`.

## Workloads and compatibility

Each cell was run in both `cold` (fresh isolated `HOME`/`TMPDIR` per sample) and
`warm` (warmup then reuse of the same `HOME` and work path; reference prepared
cache enabled). All cell runs are 9 alternating candidate/reference pairs.
Environment per sample is minimal (`PATH`, `LANG=C`, `LC_ALL=C`, `TZ=UTC`,
`BLOOD_COLOR=never`, isolated `HOME` and `TMPDIR`); per-sample timeout 30 s.

| Cell | Binary / argv | Workload | Definition |
|---|---|---|---|
| `xsh-trivial` | `xsh main.xsh` | `trivial` | 1-line pure function definition, no output (`pure noop() -> Int { 0 }`) |
| `xsh-small` | `xsh main.xsh` | `small` | S1 `s1-arithmetic`-equivalent arithmetic/function script |
| `xsh-medium` | `xsh main.xsh` | `medium` | modules (`use helper`, `use shapes`), typed functions, `Result`/error and diagnostic string patterns |
| `xsh-fs-tree` | `xsh main.xsh` | `fs-tree` | S1 `s1-host-service`-equivalent reads of two files and writes `data/result.txt` (mode 0600) |
| `xsht-test` | `xsht test` | `test-fixture` | one test declaration (`tests/p10_test_decl.xsh`) |
| `xsht-test-list-json` | `xsht test --list-json` | `test-fixture` | reference supports; candidate ignores the flag |
| `xsh-help` | `xsh --help` | `empty` | reference supports; candidate refuses |

Workload manifest SHA-256 (from `summary.json`):

| Workload | Manifest SHA-256 |
|---|---|
| `trivial` | `705e377fcd346b868828c6ccc0a52c014402e60de75ce245283693c818f5450d` |
| `small` | `250256d7b00dd6e4b5f741fe2764ac966560928ec402484ccdb50eedeb1c7486` |
| `medium` | `38f359a377c52eb7e786f79eb9b10c4a8f280ad7bddbe4fc3bff0f2179f92b4c` |
| `fs-tree` | `0a86f58ac5a7c06f65a069b5f3471833ab630c7478cf6279a473b46eea221aec` |
| `test-fixture` | `27e36e95c183dd776a0b8d510d518f17148fafcf6675dcfea8c43607b4e160d8` |
| `empty` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |

Compatibility outcome:

- `xsh-trivial`, `xsh-small`, `xsh-medium`, `xsh-fs-tree`, `xsht-test`: both
  roles exit 0. `xsh-fs-tree` stdout/stderr and `data/result.txt` agree
  (`20 bytes`, SHA-256 `265e3712e65f0aea287de7a7573183de33fcecef19d0f8181168d54229938f84`).
  `xsht-test` stdout differs (reference emits a `running 1 tests` header and
  per-test timing; candidate omits it), recorded as `stdout_match=false`.
- `xsh-help`: **refused** by candidate (exit 2,
  `err[load.file-not-found]: cannot read entry file --help`); reference exits 0
  with help text. Excluded from speed ratios.
- `xsht-test-list-json`: candidate **ignores the flag** (exit 0 but prints test
  output, not JSON); reference exits 0 printing a JSON array. Excluded from
  speed ratios.

## Baseline results (9 pairs per cell/mode; nearest-rank p50/p95)

| Cell | Mode | Role | n | Wall p50 | Wall p95 | CPU p50 | CPU p95 | RSS p50 | RSS p95 |
|---|---|---|---|---|---|---|---|---|---|
| xsh-trivial | cold | candidate | 9 | 17.90 ms | 40.20 ms | 1.94 ms | 2.22 ms | 1.94 MiB | 1.94 MiB |
| xsh-trivial | cold | reference | 9 | 26.66 ms | 40.39 ms | 8.85 ms | 9.02 ms | 17.98 MiB | 18.09 MiB |
| xsh-trivial | warm | candidate | 9 | 16.06 ms | 18.18 ms | 1.99 ms | 2.22 ms | 1.94 MiB | 1.94 MiB |
| xsh-trivial | warm | reference | 9 | 25.04 ms | 29.67 ms | 6.11 ms | 6.86 ms | 9.73 MiB | 9.77 MiB |
| xsh-small | cold | candidate | 9 | 16.44 ms | 22.69 ms | 2.00 ms | 2.18 ms | 1.98 MiB | 2.00 MiB |
| xsh-small | cold | reference | 9 | 25.26 ms | 41.11 ms | 8.78 ms | 9.11 ms | 19.89 MiB | 19.95 MiB |
| xsh-small | warm | candidate | 9 | 21.55 ms | 31.97 ms | 1.99 ms | 2.42 ms | 1.97 MiB | 1.98 MiB |
| xsh-small | warm | reference | 9 | 22.45 ms | 37.56 ms | 6.37 ms | 6.59 ms | 11.20 MiB | 11.27 MiB |
| xsh-medium | cold | candidate | 9 | 17.97 ms | 51.03 ms | 2.26 ms | 2.68 ms | 2.08 MiB | 2.09 MiB |
| xsh-medium | cold | reference | 9 | 26.76 ms | 45.95 ms | 10.57 ms | 11.65 ms | 23.25 MiB | 23.33 MiB |
| xsh-medium | warm | candidate | 9 | 17.53 ms | 33.95 ms | 2.21 ms | 2.32 ms | 2.08 MiB | 2.11 MiB |
| xsh-medium | warm | reference | 9 | 22.63 ms | 28.41 ms | 6.98 ms | 7.56 ms | 14.27 MiB | 14.33 MiB |
| xsh-fs-tree | cold | candidate | 9 | 15.70 ms | 26.53 ms | 2.37 ms | 2.45 ms | 2.02 MiB | 2.02 MiB |
| xsh-fs-tree | cold | reference | 9 | 27.15 ms | 40.18 ms | 9.87 ms | 10.97 ms | 22.22 MiB | 22.33 MiB |
| xsh-fs-tree | warm | candidate | 9 | 16.70 ms | 37.74 ms | 2.41 ms | 2.65 ms | 2.00 MiB | 2.03 MiB |
| xsh-fs-tree | warm | reference | 9 | 24.81 ms | 38.50 ms | 7.70 ms | 8.02 ms | 16.81 MiB | 16.92 MiB |
| xsht-test | cold | candidate | 9 | 19.32 ms | 26.49 ms | 2.50 ms | 2.78 ms | 2.05 MiB | 2.06 MiB |
| xsht-test | cold | reference | 9 | 33.28 ms | 52.90 ms | 11.57 ms | 12.32 ms | 21.80 MiB | 21.88 MiB |
| xsht-test | warm | candidate | 9 | 20.60 ms | 42.77 ms | 2.21 ms | 2.65 ms | 2.06 MiB | 2.06 MiB |
| xsht-test | warm | reference | 9 | 36.54 ms | 47.06 ms | 11.57 ms | 12.11 ms | 21.78 MiB | 21.89 MiB |
| xsht-test-list-json | cold | candidate | 9 | 15.08 ms | 33.34 ms | 2.23 ms | 2.60 ms | 2.06 MiB | 2.06 MiB |
| xsht-test-list-json | cold | reference | 9 | 26.52 ms | 48.94 ms | 10.55 ms | 11.22 ms | 20.38 MiB | 20.45 MiB |
| xsht-test-list-json | warm | candidate | 9 | 17.54 ms | 40.86 ms | 1.95 ms | 2.48 ms | 2.05 MiB | 2.06 MiB |
| xsht-test-list-json | warm | reference | 9 | 28.31 ms | 53.77 ms | 10.31 ms | 11.16 ms | 20.41 MiB | 20.47 MiB |
| xsh-help | cold | candidate | 9 | 15.32 ms | 31.52 ms | 1.95 ms | 2.11 ms | 1.83 MiB | 1.83 MiB |
| xsh-help | cold | reference | 9 | 21.62 ms | 36.67 ms | 5.59 ms | 7.02 ms | 4.83 MiB | 4.86 MiB |
| xsh-help | warm | candidate | 9 | 15.40 ms | 25.14 ms | 1.87 ms | 2.25 ms | 1.83 MiB | 1.83 MiB |
| xsh-help | warm | reference | 9 | 19.41 ms | 31.29 ms | 5.10 ms | 5.61 ms | 4.83 MiB | 4.86 MiB |

Candidate/reference p50 ratios (`candidate / reference`; lower is candidate
faster; excluded cells have `null` ratio in `summary.json`):

| Cell | Mode | Wall ratio | CPU ratio | RSS ratio |
|---|---|---|---|---|
| xsh-trivial | cold | 0.671 | 0.219 | 0.108 |
| xsh-trivial | warm | 0.642 | 0.327 | 0.199 |
| xsh-small | cold | 0.651 | 0.228 | 0.100 |
| xsh-small | warm | 0.960 | 0.313 | 0.176 |
| xsh-medium | cold | 0.672 | 0.214 | 0.089 |
| xsh-medium | warm | 0.774 | 0.317 | 0.146 |
| xsh-fs-tree | cold | 0.578 | 0.240 | 0.091 |
| xsh-fs-tree | warm | 0.673 | 0.313 | 0.119 |
| xsht-test | cold | 0.581 | 0.216 | 0.094 |
| xsht-test | warm | 0.564 | 0.191 | 0.095 |
| xsht-test-list-json | cold | excluded | excluded | excluded |
| xsht-test-list-json | warm | excluded | excluded | excluded |
| xsh-help | cold | excluded | excluded | excluded |
| xsh-help | warm | excluded | excluded | excluded |

Note: candidate wall p50 includes process launch/scheduling latency and is much
larger than candidate CPU p50 on this loaded host; treat wall ratios as
secondary to CPU/RSS on these micro workloads. `xsht-test` is included but its
stdout formatting differs as noted above.

Raw samples: `receipts/P10/raw/<cell>.<mode>.jsonl` for the 14 main cell files,
`receipts/P10/raw/cache-{small,medium}.jsonl`, and
`receipts/P10/raw/stage-prep-{0,8,32,128,512}.jsonl` (21 files total; rows are
JSONL with schema `p10-bench-sample/1`). Each row records cell/mode/role, seq,
pair and order-in-pair, binary identity, sanitized argv/cwd/env, exit code,
timeout, wall/CPU user/sys/CPU total ns, peak RSS bytes, stdout/stderr digests
and previews, isolated home cache file count, and optional artifact digest.

## Cache-disabled comparison

`bxsh` has no runtime on-disk cache: `apps/bxsh/src` has no cache read/write
path, and all candidate warm runs created zero files under the isolated
`HOME`/`TMPDIR` for every main cell (counts: `xsh-trivial=0`, `xsh-small=0`,
`xsh-medium=0`, `xsh-fs-tree=0`, `xsht-test=0`, `xsht-test-list-json=0`,
`xsh-help=0`). `BLOOD_NO_VERDICT_CACHE` is not applicable to the runtime
benchmark (no verdict cache exists).

The Rust reference does have an on-disk prepared cache under
`$HOME/Library/Caches/xsh/prepared`; `XSH_PREPARED_CACHE=off` suppressed cache
file creation in the disabled samples (observed home cache count 0 in all
disabled rows), while enabled warm samples kept 2 files (manifest + whole)
stable across samples. Measured on `small` and `medium` (reference only, 9
alternating enabled/disabled pairs):

| Workload | Variant | n | Wall p50 | Wall p95 | CPU p50 | CPU p95 | RSS p50 | RSS p95 |
|---|---|---|---|---|---|---|---|---|
| small | enabled | 9 | 23.71 ms | 39.88 ms | 6.23 ms | 6.92 ms | 11.19 MiB | 11.22 MiB |
| small | disabled | 9 | 22.69 ms | 46.87 ms | 7.74 ms | 8.38 ms | 19.31 MiB | 19.38 MiB |
| medium | enabled | 9 | 24.04 ms | 38.15 ms | 6.82 ms | 7.42 ms | 14.23 MiB | 14.28 MiB |
| medium | disabled | 9 | 26.14 ms | 40.99 ms | 8.42 ms | 9.20 ms | 22.77 MiB | 22.84 MiB |

Enabled/disabled p50 ratios: small wall 1.045, CPU 0.805, RSS 0.579; medium
wall 0.920, CPU 0.810, RSS 0.625. The prepared cache reduces reference CPU and
peak RSS on both workloads; wall is noisy on this host (small enabled slightly
slower). Cache file identities recorded in `summary.json`:
small manifest 165 bytes `e909d882…2179c`, whole 2,394 bytes `9aecbebf…5dc3`;
medium manifest 437 bytes `78d5706a…2be6`, whole 10,537 bytes `42da2c0e…25925`.
Raw rows: `receipts/P10/raw/cache-small.jsonl`, `receipts/P10/raw/cache-medium.jsonl`.

## Stage attribution (method and limits)

`bxsh` has no stage-timing hook (and none was added; this lane does not edit
`apps/bxsh/src`). True lex/parse/check/lower/verify/registration attribution is
therefore **not** claimed. Instead the harness estimates fixed startup vs
script-size cost with deterministic warm scripts containing `defs` pure
functions (`pure fI(x: Int) -> Int { x + I }`) plus `print f"{defs}"` for
`defs` = 0, 8, 32, 128 and 512, 9 alternating pairs each. Source bytes and
SHA-256 are recorded per size in `summary.json`.

| defs | source bytes | candidate wall p50/p95 | candidate CPU p50/p95 | candidate RSS p50 | reference wall p50/p95 | reference CPU p50/p95 | reference RSS p50 |
|---|---|---|---|---|---|---|---|
| 0 | 11 | 15.46 / 20.53 ms | 1.99 / 2.23 ms | 1.94 MiB | 20.72 / 25.41 ms | 6.18 / 6.70 ms | 9.95 MiB |
| 8 | 275 | 15.56 / 32.12 ms | 2.04 / 2.39 ms | 2.03 MiB | 21.19 / 39.26 ms | 6.09 / 6.51 ms | 10.63 MiB |
| 32 | 1,112 | 14.07 / 35.80 ms | 1.99 / 2.33 ms | 2.13 MiB | 21.15 / 36.90 ms | 6.47 / 6.95 ms | 10.89 MiB |
| 128 | 4,529 | 13.48 / 23.27 ms | 2.31 / 2.45 ms | 2.50 MiB | 20.62 / 24.43 ms | 7.12 / 7.48 ms | 11.41 MiB |
| 512 | 18,737 | 17.30 / 32.98 ms | 2.81 / 3.44 ms | 4.05 MiB | 23.30 / 39.98 ms | 8.45 / 8.86 ms | 13.03 MiB |

Least-squares fit over warm p50s (`ns = intercept + slope * defs`):

| Fit | intercept | slope (ns/def) | R² |
|---|---|---|---|
| candidate wall | 14.563 ms | 4,494.3 | 0.426 |
| candidate CPU | 2.009 ms | 1,593.0 | 0.968 |
| reference wall | 20.767 ms | 4,629.2 | 0.837 |
| reference CPU | 6.261 ms | 4,424.6 | 0.961 |

Interpretation: the candidate's CPU cost is dominated by fixed startup
(2.0 ms intercept) with a small per-definition preparation slope; reference CPU
has a 6.3 ms intercept and much steeper slope. This is an **estimate** that
conflates all preparation stages and script-size effects; candidate wall fit is
poorly explained (R² 0.43) and must not be read as stage timing. A `p10`
stage-timing hook in `bxsh` is recommended for X10. The reference's
`xsht runtime-stats`/`profile` tools exist for the reference only and were not
used to claim bxsh stage attribution. Raw rows:
`receipts/P10/raw/stage-prep-{0,8,32,128,512}.jsonl`.

## Verifier and negative controls

`benchmarks/run.py verify --summary receipts/P10/summary.json --check-binaries`
validates required summary keys, binary digests, raw-references, raw sample
schema/fields, alternating role order, numeric sanity, recomputed per-role
p50/p95/exit/timeout distributions, speed ratios, cache comparison invariants,
stage fits, and path sanitization. `benchmarks/selfcheck.py` copies the receipt
into an isolated scratch directory, confirms the baseline verifies, then
applies one tamper at a time and requires a nonzero verify exit with the
expected diagnostic. Output (`receipts/P10/selfcheck.txt`):

- `tampered_wall_ns`: PASS (rc=1; `wall_ns mismatch`)
- `tampered_missing_field`: PASS (rc=1; `missing field maxrss_bytes`)
- `tampered_order`: PASS (rc=1; `breaks alternating order`)
- `tampered_row_count`: PASS (rc=1; `row count 17 != 18`)
- `tampered_summary_p50`: PASS (rc=1; `wall_ns mismatch`)
- `tampered_binary_digest`: PASS (rc=1; `binary sha256 mismatch <WT>/.work/chain/out/xsh`)
- Baseline: PASS (rc=0); summary: `selfcheck: OK (baseline accepted, 6 tampered receipts rejected)`.

## Gaps and deferred items

- Allocation counts are not measured (no portable stdlib allocator counter in
  the harness; peak RSS is recorded). Would need a lane-local measurement seam
  or allocator instrumentation.
- Build/check timing and the wider roadmap workload set (large import graph,
  process pipelines, codecs, unchanged Buildlib CI-filter and Repomod
  operations) are deferred beyond this bounded vertical slice.
- No OS page-cache purge, CPU pinning, or idle-host control; shared host load is
  recorded (~13–23) and numbers are conditional.
- ZXSH comparator unavailable offline at the roadmap pin; not claimed.
- `xsh --help` is refused by the candidate CLI (`load.file-not-found`) and
  `xsht test --list-json` is ignored by the candidate; both cells are excluded
  from speed ratios and reported as gaps for the owner/CLI lane.
- `xsht-test` output formatting differs from reference (missing header/timing);
  included in ratios as the same work but noted.
- Stage attribution is only a file-size regression estimate; no true per-stage
  breakdown without a bxsh stage-timing hook (recommend X10 ticket).
- The reference prepared-cache comparison covers only `small` and `medium`; no
  bxsh cache exists to compare.

## Files changed

- New `benchmarks/run.py`: deterministic stdlib benchmark driver, summary and
  verifier.
- New `benchmarks/selfcheck.py`: verifier negative-control suite.
- New `benchmarks/workloads/{trivial,small,medium,fs-tree,test-fixture}/…`:
  deterministic workload fixtures (all included in `summary.json` digests).
- New `docs/performance.md`: methodology, rerun instructions, baseline table,
  caveats and attribution gaps.
- New `receipts/P10/README.md`, `receipts/P10/summary.json`,
  `receipts/P10/selfcheck.txt`, and `receipts/P10/raw/*.jsonl` (21 files).
- No changes to `apps/bxsh/src/`, existing `scripts/`, `build.xsh`, `locks/`,
  `provenance/`, `bootstrap/`, `TODO.md`, `docs/roadmap.md`, or existing receipts.
