# TRF-33 Phase 2: apps/libs refresh from re-anchored main and candidate rebuild

Base main: `origin/main` `bddb9eab0ac6ef7358bf18446dcfd839ffa56817`
(`chore(frontier): re-anchor baseline on real-execution main (#37)`), merged into
`lane/blood-promote` at `0f17c99`. `main-head.txt` = `bddb9ea...`;
`merged-worktree-head.txt` = merge commit. (Captain later noted main advanced by docs-only
commit `41319c2`; `apps/`, `libs/`, `scripts/`, `locks/`, `provenance/`, `bootstrap/`,
`build.xsh` are byte-identical to `bddb9ea`, so this refresh remains valid; the promotion
branch base is `41319c2`.)

## Refresh

- Exported `apps/bxsh`, `apps/bxsht`, `libs` from `bddb9ea` into `<WT>/.work/candidate/root`
  (`diff -rq` vs main checkout = 0); 177 files, digests in `current-apps-source-sha256.tsv`;
  previous 7f77f86 snapshot in `previous-7f77f86-apps-source-sha256.tsv`.
- Re-anchored baseline carried in the snapshot: `apps/bxsh/compat/frontier/baseline.json`
  sha256 `cd3f245b375dff69c5e4d4b2718576d29a4cd82015fd2ea5bf87d3ea6b24dfd0`, protected 486
  (469 passed + 17 failed), recorded artifacts `xsh` `4f36bda7...` / `xsht` `8e9fd812...`
  from main's qualified v0.0.19 compiler on `48edd20`.

## Candidate rebuild (stage4 + std-store-stage3, isolated)

Command: `TRANSFUSION_CHAIN=<CAND>/chain TRANSFUSION_CACHE=<CAND>/cache
TRANSFUSION_TMP=<CAND>/tmp sh <CAND>/root/scripts/bootstrap-chain.sh apps-build`.

- Workspace `Workspace { members: ["libs/*", "bxsh", "bxsht"] }`; `BLOOD_STD_STORE=<CAND>/chain/std-store-stage3`,
  `BLOOD_OBJ_CACHE=0`. rc=0, xsh 7 s (peak 424 MB), xsht 11 s (peak 1150 MB), no diagnostics
  (`apps-build.log`).
- Binaries (`binary-digests.txt`, 2026-12-25T19:59:07Z):
  - `out/xsh` sha256 `7d3027a088c46864fac120c18e2d950049139ec1eb50119b60570785bff12ccf`, 931792 B
  - `out/xsht` sha256 `078ba10df66467ca4636fb3f9a2438ee536394edc984ecf7155b7153551d5fdb`, 1431809 B
- Both Mach-O arm64, only `/usr/lib/libSystem.B.dylib`, pie true, minos 15.0, sdk 27.2.

## Oracle on these binaries (`../oracle-final/`)

| Suite | Result | Receipt |
| --- | --- | --- |
| S1 | 7/7 `match`, `pass: true`, `problems: []` | `oracle-final/s1/verify.json` (2026-12-25T19:58:20Z) |
| X10 | 14/14 `match` | `oracle-final/x10/verify.json` (19:58:23Z) |
| CPU | 4/4 `match` | `oracle-final/cpu/verify.json` (19:58:24Z) |

## Candidate frontier against the re-anchored 486 baseline

See `../frontier-final/README.md`: two complete runs, both matched 486 (469 passed + 17
failed), refused 14266, differ 3077, problems `[]`, protected 486/486 matched, regressed `[]`,
`matched_sha256` `9d10d1251b76cc6380084729d229206bd52b40ea0508fcd678f25eb420e7896d` equal to
the baseline.
