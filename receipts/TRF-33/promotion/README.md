# TRF-33 promotion: Blood compiler pin v0.0.19 → v0.0.22 (8b39d92)

Scope: macOS arm64 (`aarch64-apple-darwin`) only. Authorized by Chief of Staff decision 152d0d18
(conditional promotion after re-anchoring the frontier baseline on real-execution main and
re-verifying the candidate against it); captain confirmed main `bddb9ea` re-anchor and then
current `origin/main` as base. Branch `lane/blood-promote-final` is based on `origin/main`
`083608bc7b33a3f7ea0d0aa65960576e72dc32aa` (PR #38); after this base, main advanced to
`6d53445` (docs/corpus PR #39 only — `apps/`, `libs/`, `scripts/`, `locks/`, `provenance/`,
`bootstrap/`, `build.xsh` byte-identical to `083608b`).

## Pin change

- Source commit: `06a10fe07f89afd88bc2e7619cfab16b74f80ce7` → `8b39d92952b9cbf980d6fa9e0684d8e3df0d76fe`
- Source tree: `daf01859ab6254bdf7c78f3d1af015a462da1a2e` → `e433279a5724ed89b2e9dec4590b3aa63919412c` (7441 files)
- Seed: `v0.0.19` → `v0.0.22` (`blood-0.0.22-macos-arm64.tar.gz`, 128252662 B, sha256 `c25990eff1787df0a1be04a66173f5f46c32d0c9c90766ec3b28a70d6f17d5c4`)
- Candidate stage3/stage4 digests: stage3 `0436d9625a4d1892e2b7555a3d0708945e3a73ae3e566bdea2596e8be79ac5a9`, stage4 `c3ee21e946aedfb12469d5bb210bc942593ff98e915c6a04df65faba6e66e348` (45679059 B, identical normalized/content); std-store-stage3 sysroot `76653b87d6afc0ea716b385377d17257d6b012ccf1c10673d25b5f5ae229786a` (9295 B)
- Dev-store identity: `6b2ddd248b46432b8963289ab38ba552fe9b0e332ca375b7b29b043523e1a7b5` (sealed into `<CACHE>` next to preserved v0.0.19 entry `c580e06dc39b6550c04071477f3f0db493c24fd50b55a7bf7194e15fa868c770`)

## Applied changes

- `receipts/TRF-33/promotion-proposed-1.diff` + `-2.diff` applied cleanly on `083608b` (14 files:
  `locks/blood.json`, `provenance/blood-*`, `scripts/{acquire-seed,bootstrap-chain,bootstrap-check,bootstrap-closure,bootstrap-provenance}.sh`).
- **Supplementary fix required**: the stored `promotion-proposed-2.diff` omitted the candidate
  `dev_expected_*` digest updates in `scripts/bootstrap-chain.sh`; this promotion sets the seven
  expected values (stage3 45679059/`0436d962...`, stage4 45679059/`c3ee21e9...`, std-store
  manifest `345972e6...`, sysroot 9295/`76653b87...`) so `scripts/bootstrap-chain.sh` sha256 is
  `6532ce0dcd51f41500b0c4b047b99f2830660c9f3cff19918db915ba193d7730` and dev identity is
  `6b2ddd24...` (without this it would be `6df5444c...` and refuse to seal).
- `upstream/blood` replaced with the candidate pristine snapshot (7441 files, 104 executable)
  from `git archive 8b39d92952b9cbf980d6fa9e0684d8e3df0d76fe`.
- `owned-hooks.toml` added at repo root excluding three upstream test-fixture files that hold
  PEM test keys (`upstream/blood/pkg/http/h3/conn_tests.blood`,
  `upstream/blood/pkg/quic/conn_tests.blood`, `upstream/blood/pkg/tls/server_config_tests.blood`);
  they already existed at the v0.0.19 snapshot but trip the owned pre-commit private-key check
  when re-staged as part of the snapshot replacement. This is the hook's documented exclude
  mechanism.

## Gates on the promotion tree

| Gate | Result | Evidence |
| --- | --- | --- |
| `sh scripts/bootstrap-check.sh` (with candidate seed archive cached) | 23 PASS, `check: OK`, rc 0 | `bootstrap-check.log` |
| `scripts/bootstrap-chain.sh dev-store-check` | OK identity `6b2ddd24...` | `dev-store-check.log` |
| `scripts/bootstrap-chain.sh dev-apps-build` | verified store HIT `6b2ddd24...`, built from sealed entry in 18 s | `dev-apps-build.log`, `dev-apps-build.out` |
| `dev-identity.tsv` | identity `6b2ddd24...`, inputs match qualified candidate | `dev-identity.tsv` |
| Built binaries | `out/xsh` sha256 `1116cc31e9ba3209d3fc0153025b9349dc8f22baf143f39888c6d4c06050bea2` (1167088 B); `out/xsht` sha256 `d4dd072716b1da6eba1cb3a9ff9ed1d246307029a9de5d8da21342463c8ac855` (1431809 B) — byte-identical to the candidate binaries verified in Phase 2b | `binary-digests.txt` |
| `scripts/macho-content.py` on binaries | Mach-O arm64, only `/usr/lib/libSystem.B.dylib`, pie, minos 15.0, sdk 27.2 | `macho-content.txt` |
| Oracle S1 (`selection.tsv`, `--sanitize-receipts`) | 7/7 `match`, `pass: true`, `problems: []` | `verify-s1.json`, `verify-s1/` |
| x12a selection oracle (`x12a-selection.tsv`, reference `receipts/TRF-23/reference-set.json`) | 2/2 `match` | `verify-x12a.json`, `verify-x12a/` |
| stage4 `--json check` on `apps-ws` (promoted stage4, per-worktree std-store copy) | `ok: true`, 0 diagnostics, packages `bxsh, bxsht, bytes, collections, formats, fsroot, hash, numeric, proc, time, unicode` | `check.json` |
| stage4 `--json test bxsh` on fresh DB | picked 61, executed 61, passed 61, failed 0, skipped 0, refused 0 (includes #38 argv tests) | `test-bxsh.json` |
| Protected-subset frontier (5 files, scoped baseline of the 8 protected ids from main's 486 baseline) | matched 8, protected 8/8, `regressed: []`, `problems: []` | `frontier-protected-subset.json`, `frontier-protected-subset.tsv`, `frontier-protected-subset-baseline.json` |

Phase 2b full evidence (two complete frontier runs on these exact binaries against the re-anchored
486-protected baseline: matched 486 = 469 passed + 17 failed, refused 14266, differ 3077, problems
`[]`, protected 486/486, `regressed: []`, `matched_sha256` `9d10d1251b76cc6380084729d229206bd52b40ea0508fcd678f25eb420e7896d`) is recorded on branch `lane/blood-promote`
under `receipts/TRF-33/apps-refreshed4/`, `oracle-final2/`, `frontier-final2/`, together with
Phase 1 chain re-verification under `logs/chain2/`, `apps-refreshed2/`, `oracle2/`.

## Rollback

The v0.0.19 qualified artifacts remain intact:

- Git history keeps the v0.0.19 `locks/blood.json` (commit `06a10fe...`, tree `daf01859...`, tag
  `v0.0.19`), provenance files and the 6994-file v0.0.19 `upstream/blood` snapshot; reverting this
  promotion commit restores them (and `scripts/` to the v0.0.19 expectations).
- The shared dev-store still holds the v0.0.19 entry `c580e06dc39b6550c04071477f3f0db493c24fd50b55a7bf7194e15fa868c770`
  under `<CACHE>/entries/` and its identity under `<CACHE>/identities/` (untouched); the seed
  archive `blood-0.0.19-macos-arm64.tar.gz` remains in the cache.
- After reverting the promotion commit, `sh bootstrap/buildlib-tasks build.xsh run apps/build`
  verifies and HITs the preserved `c580e06d...` entry (previously verified: stage3 `dc15d7b9...`,
  stage4 `fc7812ca...`, std-store `406c1d60...`).
- To roll forward again, the sealed candidate entry `6b2ddd24...` remains in the shared cache.
