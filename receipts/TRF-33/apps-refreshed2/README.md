# TRF-33 re-verification Phase 1: fresh candidate rebuild and apps replay on main 7f77f86

Worktree `<WT>` = `.work/wt/toolchain2` (branch `lane/blood-promote`, base `origin/main`
`7f77f865ffd05af871fec9b20e82ff514074893d`, after PR #34/#35). Previous scratch was deleted;
candidate source, seed archive, chain and stores were re-acquired/rebuilt from scratch under
`<WT>/.work/candidate/`.

## Inputs (re-acquired, verified)

- Source: `git fetch --depth 1 origin 8b39d92952b9cbf980d6fa9e0684d8e3df0d76fe` from
  `https://github.com/anomalyco/blood.git`; commit `8b39d92952b9cbf980d6fa9e0684d8e3df0d76fe`,
  tree `e433279a5724ed89b2e9dec4590b3aa63919412c`, `git ls-tree -r` 7441 files; `git archive`
  snapshot 7441 files (104 executable).
- Seed: `blood-0.0.22-macos-arm64.tar.gz` from GitHub release `v0.0.22`, 128252662 bytes,
  sha256 `c25990eff1787df0a1be04a66173f5f46c32d0c9c90766ec3b28a70d6f17d5c4` (verified before
  use and again by `bootstrap-check.sh`).
- Candidate root projection `<WT>/.work/candidate/root`: `git archive 7f77f86` of the repo +
  `receipts/TRF-33/promotion-proposed-1.diff` and `-2.diff` + candidate `upstream/blood`
  snapshot (`root/.work/blood-git -> ../../source-git`). Because the stored
  `promotion-proposed-2.diff` did not include the candidate `dev_expected_*` digest updates,
  `root/scripts/bootstrap-chain.sh` was updated in scratch to the candidate expected values
  (stage3 45679059 / `0436d962...`, stage4 45679059 / `c3ee21e9...`, std-store manifest
  `345972e6...`, sysroot 9295 / `76653b87...`), giving `bootstrap-chain.sh` sha256
  `6532ce0dcd51f41500b0c4b047b99f2830660c9f3cff19918db915ba193d7730` and dev-store identity
  `6b2ddd248b46432b8963289ab38ba552fe9b0e332ca375b7b29b043523e1a7b5` (Phase 3 must include
  these seven expected-digest lines in the promotion commit).
- Candidate `bootstrap-check.sh` (`TRANSFUSION_CACHE=<CAND>/cache`): 23 PASS, `check: OK`.

## Chain rebuild (isolated, single-job)

Command per step: `TRANSFUSION_CHAIN=<CAND>/chain TRANSFUSION_CACHE=<CAND>/cache
TRANSFUSION_TMP=<CAND>/tmp sh <CAND>/root/scripts/bootstrap-chain.sh STEP`; sanitized step logs in
`../logs/chain2/` (`candidate-bootstrap-check.log`, `candidate-dev-store-check.log`).

| Step | Result | Digest |
| --- | --- | --- |
| seed-extract | PASS | seed `blood 0.0.22 (#609f4152, store vintage #97d9c993)`, seed-root binary `ebe937ef...` |
| closure-ws | PASS | `Workspace { members: ["std", "compiler", "pkg/*"] }`, `stage-bootstrap-ws.sh` `34cd8f5b...` |
| load (`--stage-only`) | PASS | `ok: load` |
| stage1-build | PASS | `61171b7157d207a99576ac1b3f595b714db2a3a1c326a237aa51926f7a7f4e18`, 108024995 B, 47 s |
| stage1-check | PASS | `ok: check`, 226 s |
| stage1-std-store | PASS | `std-store-stage1/sysroot.k2` `99f62674c1e8adbfcfbaaf10fe4d65c28c1ccf953edddf68ea788c6cf3a42a31`, 379 source files, 37 s |
| stage2-gate | PASS | `k2/blood-stage2` `f53a3c6012fe0e9911904466ebcfaf4f0b33636b3e8d664764d5514fb6535cd7`, 45679065 B, peak RSS 12770 MiB / 14336 MiB, fresh app exited 37, 298 s |
| stage2-check / fresh | PASS | `ok: check` with and without fresh K2 std-store, 59 s / 60 s |
| stage3-build | PASS | `0436d9625a4d1892e2b7555a3d0708945e3a73ae3e566bdea2596e8be79ac5a9`, 45679059 B, 48 s |
| stage3-std-store | PASS | `std-store-stage3/sysroot.k2` `76653b87d6afc0ea716b385377d17257d6b012ccf1c10673d25b5f5ae229786a`, 9295 B, 379 source files, 19 s |
| stage4-build | PASS | `c3ee21e946aedfb12469d5bb210bc942593ff98e915c6a04df65faba6e66e348`, 45679059 B, 46 s |
| reproduce | PASS | `macho-content.py --require-identical` PASS: stage3 vs stage4 identical content bytes (45679059 B); `bootstrap-macho.sh` all arm64/pie/macos/only libSystem (`reproduce` initially failed because `<CAND>/cache/buildlib-xsh` was absent; copied `buildlib-xsh` from `<REPO>/.work/cache` and reran: PASS) |
| apps-build on main `7f77f86` apps/libs | PASS | `out/xsh` `de22ff6fd8a6a599fe37eead01b1e278868fa156e24b244627538791fd5d26e6` 699936 B; `out/xsht` `b00f6fabcc1dd34838d8f51ed721bcc012e345c2cd33ed229bffe2f6851d131e` 964785 B; xsh 2 s, xsht 5 s (474 MB / 1017 MB peaks) |

All pinned digests match the previously qualified v0.0.22 chain exactly. Apps/libs snapshot is
main `7f77f86` (170 files, `current-apps-source-sha256.tsv`; `diff -rq` vs main = 0).

## Dev-store identity and scratch entry

- Computed dev identity: `6b2ddd248b46432b8963289ab38ba552fe9b0e332ca375b7b29b043523e1a7b5`
  (`dev-identity.tsv` identical to the previously qualified inputs).
- Assembled scratch entry under `<CAND>/devtest/store/entries/6b2ddd24...` from `chain/stage4`
  and `chain/std-store-stage3` (std-store manifest `345972e6...`):
  `dev-store-check: OK identity=6b2ddd24...` (`../logs/candidate-dev-store-check.log`). Not
  sealed into the shared cache yet (Phase 3).
- Re-ran the 10 scratch store controls (`../logs/candidate-dev-store-controls-reverify.log`):
  assembled entry accepted; writable `intern.pack` mode tamper, one-byte content tamper,
  manifest tamper, writable entry directory, symlinked entry and missing entry all rejected;
  every restore accepted. The earlier detailed control log remains at
  `../logs/candidate-dev-store-controls.log`.

## Oracle on candidate binaries (`oracle2/`)

| Suite | Result | Receipt |
| --- | --- | --- |
| S1 (`selection.tsv`, reference `apps/bxsh/compat/reference/reference-set.json`) | 7/7 `match`, `pass: true`, `problems: []` | `oracle2/s1/verify.json` (2026-12-25T19:22:25Z) |
| X10 (`x10-selection.tsv`, reference `receipts/TRF-21/reference-set.json`) | 14/14 `match` | `oracle2/x10/verify.json` (19:22:26Z) |
| CPU (`cpu-selection.tsv`, reference `receipts/TRF-21/cpu/reference-set.json`) | 4/4 `match` | `oracle2/cpu/verify.json` (19:22:27Z) |

Reference dir `<REPO>/.work/ref`, candidate dir `<CAND>/chain/out`; candidate receipts record
xsh sha256 `de22ff6f...`; staged with `--sanitize-receipts`.

## Phase 1 status

Green. Awaiting confirmed post-X12a re-anchored main SHA for Phase 2 (refresh apps/libs, rebuild
binaries, rerun oracle, two complete frontier runs against the re-anchored baseline).
