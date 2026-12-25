# TRF-44: marrow corpus slice, offline compiler differential tracking and recurring cadence

Scope: macOS arm64 (`aarch64-apple-darwin`) only, on the Apple M5 Max host running macOS 27.3 (build 26C62), `Darwin 27.3.0 arm64`. Corpus results are separate from the XSH semantic frontier; no Linux/musl/ELF qualification is claimed. Everything below ran offline except the explicit exact-pin `corpus.py acquire` fetch noted under inputs; no third-party script, installer, CI recipe or package manager was executed. Paths in this receipt are sanitized: `<WT>` is the lane worktree, `<CACHE>` the shared dev/corpus cache, `<COMMON>` the main checkout, and `<SCRATCH>` isolated temporary scratch.

Base: `origin/main` `ce669e9d85e79ebfc2dc0033254d86598f4873a7`. Branch: `lane/corpus-p1`.

## Inputs and toolchain

- Qualified dev compiler: `blood 0.0.19 (#a70d5e36, store vintage #1a6fb9cf)`, dev-store identity `c580e06dc39b6550c04071477f3f0db493c24fd50b55a7bf7194e15fa868c770`.
  - Entry: `<CACHE>/devbuild/entries/c580e06dc39b6550c04071477f3f0db493c24fd50b55a7bf7194e15fa868c770/stage4`
  - stage4 sha256 `fc7812caebd233a66e066c2f31e897b6e431e97f6e432f02fb8704d0f7a75435`
  - entry manifest sha256 `d9f72b2f606afc5028947c869bd5aff580a354d3db711b2035a5e91d2b405383`
  - staged std-store copy `<WT>/.work/chain/dev-std-store`: sha256 `1a31e8af916bc78d91c5e832eadb96f29263b21c268033bc6877a6c31f850269` (tree digest), 34 files, 172,470,082 bytes.
  - `sh scripts/bootstrap-chain.sh dev-apps-build` reported `dev-store HIT` (identity above, 42 s total) and staged `<WT>/.work/chain/apps-ws` and `<WT>/.work/chain/dev-std-store`.
- Marrow pin: `MarrowMC/marrow@a4a04fddf156f69022f5aeac2fb8deac3352740f`, tree `4d821bd0b6098d8932c25a37043e4968ab2ab2e5`.
  - The shared verified corpus store was absent from `<CACHE>`, `<COMMON>/.work/wt/*/.work/cache` and other caches during this lane. The pinned tree was therefore re-acquired with the explicit exact-pin `corpus.py acquire --project MarrowMC/marrow` path into `<CACHE>/corpus/store` (unauthenticated read-only GitHub API + codeload; no user credentials used; archive sha256 `df10a91665d92f741c23b05aecbc49b994bbd8ab81d231e7dbbf65c9854c6254`, 83,564,482 bytes; tree verified; manifest sha256 `635180bd516eae74cd4c3624b725ac0d0c5eb4ed74bd7c68b688e59883854dfa`, 1,318 files / 132,152,982 bytes / 696 `.blood` files / 33,728,882 bytes — identical to the recorded TRF-43 manifest). The historical `receipts/TRF-43/manifests/MarrowMC__marrow.json` timestamp was left unchanged.
- Recorded old/candidate smoke inputs: `receipts/TRF-33/corpus-smoke/` from `origin/lane/blood-toolchain` commit `2c98c63f0bf0cd4bf05665b6123ce4cde6a8c4f1` (corpus-smoke content is identical to `17934e3`; the TRF-33 directory is not present on this branch and was not edited). It was extracted read-only with `git archive 2c98c63 receipts/TRF-33/corpus-smoke` into `<WT>/.work/tmp/trf44-input/`.
  - old compiler: stage4 sha256 `fc7812caebd233a66e066c2f31e897b6e431e97f6e432f02fb8704d0f7a75435`, sysroot sha256 `406c1d601230325576353580fb6dfc27002513f1512ac60c38565b01275b1d2a`, std-store manifest sha256 `d8fd02760bc5f8a0570a086f85bfa8dd99e1cd93b424f5d5e7d00cd00c4ef9fd`.
  - candidate: stage4 sha256 `c3ee21e946aedfb12469d5bb210bc942593ff98e915c6a04df65faba6e66e348`, sysroot sha256 `76653b87d6afc0ea716b385377d17257d6b012ccf1c10673d25b5f5ae229786a`, std-store manifest sha256 `df99c1cadcf03a8e3a94f3a8877d3d8bd06e79366700ca7e25ecb9ee28329e07`. The candidate binary was not re-run by this lane.

## 1. Marrow slice vendor (`packages/core`)

- Vendor path: `corpus/blood/vendor/MarrowMC/marrow` — 153 files, 4,901,055 bytes (under the 5 MiB per-donor default).
- Manifest: `corpus/blood/marrow.manifest.json` (sha256 `6e47ef35667a442006118a3af123f794144a75f0ea5e45c6d7b0d12675e28114`), with per-file `sha256`, size and Git blob oid; `file_count: 153`, `total_bytes: 4901055`.
- Contents: all 17 pure-Blood packages under `packages/core` (`abi_vtable`, `bcfg`, `diag`, `expr`, `glsl`, `http`, `image`, `manifest`, `math`, `nbt`, `pack`, `prim`, `save`, `semver`, `text`, `wire`, `zip`; 150 files), root `LICENSE` and `README.md` (152 upstream files), plus a slice-local `workspace.blood` (556 bytes, sha256 `9175152aaae09da57ff7bbecfa8257916e803866333795c46910f258eb82f7e3`) listing only the 17 included packages.
- Verification: every one of the 152 imported upstream files matches `receipts/TRF-43/manifests/MarrowMC__marrow.tsv` (sha256, size and Git blob oid) and the vendor manifest; the manifest header `repo`/`commit`/`tree`, file count and total bytes match; `workspace.blood` is declared in `slice_local_files` and is the only slice-local adaptation. Self-check is executable via `verify_vendor_slice("MarrowMC/marrow")` and the selftest controls below.
- Audit exclusions honored: `site/` (OFL fonts, media, docs site), `assets/` (brand media), `.github/` workflows, `cli/`, `host/`, `kits/`, `examples/`, `tests/`, non-core packages (`agent`, `engine`, `game`, `runtime`, `sdk`) and the upstream root `workspace.blood` (67-member manifest) are absent. GPL/LGPL/AGPL strings in `packages/agent/importer` and `cli/cmd_fuse_inspect` are outside the slice (upstream policy fixtures only). Root MIT `LICENSE` retained.
- Why the slice-local `workspace.blood`: the upstream root `workspace.blood` lists all 67 workspace members and the compiler refuses a checkout with missing members (`packages/game/world_pool: is not a directory inside the checkout`); with no workspace manifest it refuses `manifest missing: package.blood`. The slice manifest keeps original paths and members within `packages/core`, and the pinned upstream file is recorded as excluded/replaced.

Slice probe command (offline, `sandbox-exec` denies network and confines writes to scratch; verified dev compiler; manifest-verified vendor copy):

```
cd <WT>
export XDG_CACHE_HOME=<CACHE> TRANSFUSION_CACHE=<CACHE> HOME="$PWD/.work/home" TMPDIR="$PWD/.work/tmp" BLOOD_COLOR=never
python3 scripts/corpus/corpus.py check --project MarrowMC/marrow --vendor --receipts-dir receipts/TRF-44/marrow
python3 scripts/corpus/corpus.py test --project MarrowMC/marrow --vendor \
  --targets packages/core/image/quality.blood --receipts-dir receipts/TRF-44/marrow
```

Results:

- `check`: pass (exit 0, 1,536 ms), 17 packages checked, no diagnostics. Receipt `receipts/TRF-44/marrow/checks/MarrowMC__marrow.json`.
- `test`: pass (exit 0, 4,803 ms), selected target `packages/core/image/quality.blood`: 1 case picked, 1 passed, 0 failed, 0 refusals (`image.IEC 61966-2-1 sRGB round-trip, OKLab white neutrality, SSIM identity, and frame quality audit`). Receipt `receipts/TRF-44/marrow/tests/MarrowMC__marrow.json`.
- Both receipts record `source.pristine_source_copied_from: vendored slice (manifest-verified)`, `vendor_manifest_sha256`, `store_manifest_verified: true`, `upstream_files_verified: 152`, `slice_local_files: ["workspace.blood"]`, and the qualified toolchain identity above.

`sources.json` records the marrow vendoring fields (`status: vendored-slice`, path, manifest, counts, scope, exclusions, slice probe); no source pin changed. `python3 scripts/corpus/corpus.py progress --out receipts/TRF-43/progress.json` regenerated with `totals_consistent: true`, `counts.projects: 31`, `acquired_manifest_verified: 8`, `vendored_slices: 7` (was 6), `check_attempted: 8`, `check_passed: 6`, `test_attempted: 8`, `test_passed: 5`; marrow `vendored_slice: true` with state `source-imported` added.

## 2. Offline old/new compiler differential

New `scripts/corpus/corpus.py differential` subcommand (also `check`/`test --vendor`, manifest verification helpers, and the `receipts_rel` path fix so custom receipt directories record correct log paths). No implicit downloads and no network.

- Recorded-receipts mode: `--recorded-dir <dir> --recorded-project SHORT=OWNER/REPO` (repeatable), with `--old-prefix`/`--new-prefix` (default `old`/`candidate`), optional `--old-compiler`/`--new-compiler` explicit paths cross-checked against `compilers.tsv` stage4 sha256. Reads `compilers.tsv`, `sources.tsv`, `timing.tsv` and per-project result JSON; verifies each recorded fixture digest against the current vendored slice using the exact TRF-33 `tree_digest` algorithm and refuses comparison on mismatch. Outcome fields compared: verdict, `ok`, exit code, passed/failed/picked/executed/skipped/refused/omitted/listed, refusals, error, message, diagnostics. Internal compiler work counters (e.g. `records`) are not outcomes and are ignored.
- Live mode: requires explicit `--old-compiler` and `--new-compiler` (stage4 binary or entry directory) and explicit `--old-std-store`/`--new-std-store` copies; runs each side in the existing confined/offline scratch flow and records raw compiler receipts. Missing paths or missing explicit arguments are refusals.
- Output: `receipts/TRF-44/differential/<date>.json` (or `--out`) with per row: project, pin, verb, unchanged fixture digest, old compiler identity + outcome, new compiler identity + outcome, changed-outcome flag, changed fields, receipt references and receipt sha256; summary counts changed rows.

### First real row set: TRF-33 corpus smoke

```
cd <WT>
export XDG_CACHE_HOME=<CACHE> HOME="$PWD/.work/home" TMPDIR="$PWD/.work/tmp" BLOOD_COLOR=never
python3 scripts/corpus/corpus.py differential --date 2026-12-25 \
  --out receipts/TRF-44/differential/2026-12-25.json \
  --recorded-dir .work/tmp/trf44-input/receipts/TRF-33/corpus-smoke \
  --recorded-source-ref receipts/TRF-33/corpus-smoke \
  --recorded-revision 2c98c63f0bf0cd4bf05665b6123ce4cde6a8c4f1 \
  --recorded-project uq=kaumnen/uq --recorded-project bjsonpath=vedantdadhich21/bjsonpath \
  --recorded-project bson=infinitytmbots/bson.blood \
  --recorded-project jsonschema=Hebilicious/jsonschema-blood \
  --recorded-project bproc=maria-rcks/bproc --recorded-project blood-pdf=luisfelipeluis49/blood-pdf \
  --old-compiler <CACHE>/devbuild/entries/c580e06dc39b6550c04071477f3f0db493c24fd50b55a7bf7194e15fa868c770/stage4
```

Result: 12 rows (6 projects × check/test), 6 fixtures unchanged (all digests match), **0 changed outcomes**. Old compiler's explicit stage4 sha256 matched `compilers.tsv` (`explicit_path_checked: true`); the candidate's binary was absent after toolchain workspace cleanup, so its recorded identity comes from `compilers.tsv` (`explicit_path_checked: false`) and it was not executed. Receipt `receipts/TRF-44/differential/2026-12-25.json` (sha256 `256bc96971ffa3af58f86de3787d0917ec57cff6c22b89c115fdeb8cfbbdb3cd`).

| Project | Pin | old check | candidate check | old test | candidate test | changed |
| --- | --- | --- | --- | --- | --- | --- |
| `kaumnen/uq` | `05da296b...` | pass | pass | pass 20/20 | pass 20/20 | no |
| `vedantdadhich21/bjsonpath` | `14fac08c...` | pass | pass | pass 4/4 | pass 4/4 | no |
| `infinitytmbots/bson.blood` | `0c068371...` | pass | pass | pass 86/86 | pass 86/86 | no |
| `Hebilicious/jsonschema-blood` | `26eb4635...` | fail (`workspace_refused`: package.lock: external dependency needs blood pkg lock) | same | no-matching-tests (0/0) | same | no |
| `maria-rcks/bproc` | `fc973fd2...` | pass | pass | no-matching-tests (0/0) | same | no |
| `luisfelipeluis49/blood-pdf` | `de60e540...` | pass | pass | no-matching-tests (0/0) | same | no |

### Self-control: same compiler both sides

Live mode with the qualified compiler as both `--old-compiler` and `--new-compiler` on `MarrowMC/marrow` (verified store tree, unchanged fixture):

```
python3 scripts/corpus/corpus.py differential --date 2026-12-25 \
  --out receipts/TRF-44/differential/2026-12-25-live-selfcontrol.json \
  --old-compiler <CACHE>/devbuild/entries/c580e06dc39b6550c04071477f3f0db493c24fd50b55a7bf7194e15fa868c770/stage4 \
  --new-compiler <CACHE>/devbuild/entries/c580e06dc39b6550c04071477f3f0db493c24fd50b55a7bf7194e15fa868c770/stage4 \
  --old-std-store <WT>/.work/chain/dev-std-store --new-std-store <WT>/.work/chain/dev-std-store \
  --project MarrowMC/marrow --test-targets packages/core/image/quality.blood --timeout 180 --confinement sandbox
```

Result: 2 rows (check and test), both sides identical compiler identity (`fc7812ca...`, std-store digest `1a31e8af...`), check pass and test pass 2/2 both sides, **0 changed outcomes**, fixtures unchanged. Receipt `receipts/TRF-44/differential/2026-12-25-live-selfcontrol.json` (sha256 `5990327856c0dbd77b65671e15f5ce4260971b3612636949d258c20d2f9ada67`) and raw receipts under `receipts/TRF-44/differential/2026-12-25-live-selfcontrol/`.

### Negative controls and selftest

`receipts/TRF-44/selftest.json` (20 controls, `all_passed: true`), run with `python3 scripts/corpus/corpus.py selftest --out receipts/TRF-44/selftest.json`:

- Existing 12 intake/confinement controls all pass unchanged.
- `vendor-manifest-selfcheck-marrow`: pass — 153 files, 4,901,055 bytes, 152 upstream files verified against the pinned store manifest, slice-local `workspace.blood`, `store_manifest_verified: true`.
- `vendor-manifest-tamper-detected`: pass — appending bytes to a scratch copy of `packages/core/math/lib.blood` is refused with `vendor manifest mismatch for packages/core/math/lib.blood: size 4841 != 4828`.
- `differential-same-outcomes-zero-changes`: pass — synthetic recorded pair with same outcomes reports 2 rows, 0 changed, fixture unchanged.
- `differential-same-compiler-zero-changes`: pass — same compiler identity on both sides reports 0 changed outcomes.
- `differential-mutated-outcome-detected`: pass — mutating a test outcome (`passed` 20 → 19) is reported as changed (`changed_rows=kaumnen/uq:test`, `changed_fields=passed`; the check row stays unchanged).
- `differential-missing-receipt-refused`: pass — missing candidate receipt refuses the comparison.
- `differential-explicit-compiler-required`: pass — live mode without explicit compiler paths is refused.
- `differential-explicit-compiler-path-refused`: pass — explicit nonexistent compiler path is refused (`compiler path missing`) without implicit lookup or network.

## 3. Recurring cadence (daily scan / weekly review)

Procedure documented in `docs/blood-corpus.md` and above:

- Daily metadata scan command (explicit network, read-only GitHub metadata; never edits `corpus/blood/sources.json`, locks or pins):
  `python3 scripts/corpus/corpus.py discover --out receipts/TRF-44/discovery/<YYYY-MM-DD>.json --queue-out receipts/TRF-44/discovery/queue.md`
- Durable queue: `receipts/TRF-44/discovery/queue.md`; dated scan JSON beside it. Historical initial queue: `receipts/TRF-43/discovery/queue.md`.
- Weekly admission review: review verified new candidates/license status/component audit from the queue, pick a bounded batch of exact pins, then use explicit `corpus.py acquire --project owner/repo`, vendor a manifest-verified slice where cleared, and regenerate `receipts/TRF-43/progress.json`. Pins are never advanced by a scan; any pin change is a separate reviewed registry edit.
- Differential receipts: per-date `receipts/TRF-44/differential/<date>.json`; tracked separately from the XSH semantic frontier.
- **Daily network scan status: first scan run 2026-12-25 from the main checkout:** `python3 scripts/corpus/corpus.py discover --out receipts/TRF-44/discovery/2026-12-25.json --queue-out receipts/TRF-44/discovery/queue.md` (exit 0; 243 discovered candidates, 24 verified this scan, 15 new candidates, 18 registry drift repos; read-only, pins unchanged). Scan receipts are committed under `receipts/TRF-44/discovery/`. The lane's isolated HOME had no authenticated `gh`, which is why the lane recorded the command as deferred; the operator checkout ran it.
- **Weekly admission review status: first weekly review run 2026-12-25 for the 2026-12-25 scan:** 15 verified new candidates audited (14 cleared, 1 license-pending `0xZKnw/bloodc`); 14 cleared P2 entries added to `corpus/blood/sources.json` with exact pins and audit receipts under `receipts/TRF-44/weekly/2026-12-25/`, and their pinned trees/manifests acquired and verified into the verified corpus store; `receipts/TRF-43/progress.json` regenerated (45 projects, totals consistent); recommended priorities `0xZKnw/blood-metal`, `adonm/blood-just`, `adonm/duckblood`; see `receipts/TRF-44/weekly/README.md`.

## Files changed

- `corpus/blood/vendor/MarrowMC/marrow/**` — new vendored slice (153 files: 152 upstream files + slice-local `workspace.blood`).
- `corpus/blood/marrow.manifest.json` — new verified manifest.
- `corpus/blood/sources.json` — marrow vendoring fields only; no pin changes.
- `scripts/corpus/corpus.py` — `differential` subcommand; `check`/`test --vendor`; vendor manifest verification; explicit stage4 path support; `receipts_rel` receipt log path fix; 8 new selftest controls.
- `docs/blood-corpus.md` — marrow vendored status and recurring cadence/differential procedure.
- `receipts/TRF-43/progress.json` — regenerated progress (7 vendored slices; totals consistent).
- `receipts/TRF-44/README.md`, `receipts/TRF-44/selftest.json`, `receipts/TRF-44/marrow/{checks,tests}/…`, `receipts/TRF-44/differential/2026-12-25.json`, `receipts/TRF-44/differential/2026-12-25-live-selfcontrol.json` and its raw receipt directory — new receipts.

## Gaps and deferred work

- Daily metadata scan: first scan ran 2026-12-25 from the main checkout (receipts committed under `receipts/TRF-44/discovery/`); subsequent daily scans run the recorded command.
- Shared verified corpus store was absent; marrow was re-acquired explicitly into `<CACHE>/corpus/store` with verified archive/tree/manifest digests matching TRF-43. The historical TRF-43 manifest timestamp and other projects' receipts were not rewritten.
- Marrow slice is `packages/core` only, not the full 67-package compiler workspace: other packages, `tests/`, `cli/`, `host/`, `kits/`, `examples/` and `site/`/`assets/` are excluded; `workspace.blood` is slice-local (declared in the manifest), and only the selected pure image-quality test ran (1/1 in this slice versus 2/2 in the TRF-43 full-workspace run; the extra `gpu.static proof` case lives outside the slice). No host/GPU/media tests are claimed.
- The TRF-33 smoke row set predates the marrow slice, so it contains the 6 prior vendored slices, not marrow. Marrow's old-vs-candidate differential row is deferred to the next candidate run; this lane did not run the unqualified candidate. The candidate stage4 binary was no longer present in the retired toolchain worktree, so its recorded identity is `compilers.tsv` only.
- References to `receipts/TRF-33/corpus-smoke/...` resolve once `lane/blood-toolchain` (`2c98c63`) is merged; this lane did not edit `receipts/TRF-33/**`.
- `receipts/TRF-43/README.md` and the historical `receipts/TRF-43/workloads/MarrowMC__marrow.json` still describe marrow as unvendored in that earlier pass; this receipt, `docs/blood-corpus.md` and regenerated `progress.json` record the new state. `TODO.md` and `docs/roadmap.md` were not edited.
- No PR opened; branch `lane/corpus-p1` is pushed for captain validation/merge.
