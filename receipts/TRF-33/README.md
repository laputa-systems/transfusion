# TRF-33: R10 rolling Blood refresh qualification — candidate 8b39d92 / seed v0.0.22

## Promotion to v0.0.22 (branch `lane/blood-promote-final`, base `origin/main` `083608b`)

This branch promotes the Blood compiler pin from v0.0.19 (`06a10fe`) to v0.0.22 `8b39d92952b9cbf980d6fa9e0684d8e3df0d76fe` (tree `e433279a5724ed89b2e9dec4590b3aa63919412c`, 7441 files; seed `v0.0.22` archive sha256 `c25990ef...`), after the re-anchor PR #37 (`bddb9ea`, protected 486 baseline) and re-verification on latest main apps (`083608b`, PR #38): two complete agreeing frontier runs with matched 486 (469 passed + 17 failed), refused 14266, differ 3077, `problems: []`, protected 486/486, `regressed: []`, `matched_sha256` `9d10d125...` equal to the baseline; oracle S1 7/7, X10 14/14, CPU 4/4; candidate chain stage1 `61171b71...`, stage2 `f53a3c60...`, stage3 `0436d962...`, stage4 `c3ee21e9...`, std-store `76653b87...`; dev identity `6b2ddd24...`.

Evidence: `promotion/README.md` on this branch (promoted-tree gates: bootstrap-check 23 PASS, dev-store HIT `6b2ddd24...`, binaries `1116cc31...`/`d4dd0727...`, S1 7/7, x12a 2/2, check 0 diagnostics, bxsh tests 61/61, protected-subset frontier 8/8, macho-content). Phase 1/2 re-verification receipts are on branch `lane/blood-promote` (`receipts/TRF-33/{logs/chain2,apps-refreshed2,oracle2,apps-refreshed3,oracle-final,frontier-final,apps-refreshed4,oracle-final2,frontier-final2}`).

Rollback: revert the promotion commit restores v0.0.19 `locks/`, `provenance/`, `scripts/` and the v0.0.19 6994-file `upstream/blood` snapshot from git history; the v0.0.19 shared dev-store entry `c580e06d...` (and seed archive) stays preserved in `<MAIN>/.work/cache/devbuild` and re-HITs via `sh bootstrap/buildlib-tasks build.xsh run apps/build`. The candidate entry `6b2ddd24...` remains sealed for roll-forward.

The sections below are the PR #34 qualification receipt retained for history.

## Re-verification and conditional promotion (2026-12-25, worktree `.work/wt/toolchain2`, branch `lane/blood-promote`)

The qualification below was re-verified from scratch after PR #34 deleted the old scratch, per
Chief of Staff decision 152d0d18 (hold promotion until the frontier baseline is re-anchored on
real-execution main, then re-verify the candidate against the corrected baseline).

- **Re-acquisition + chain rebuild (Phase 1)**: source `anomalyco/blood` @ `8b39d92952b9cbf980d6fa9e0684d8e3df0d76fe` (tree `e433279a5724ed89b2e9dec4590b3aa63919412c`, 7441 files); seed `v0.0.22` 128252662 B sha256 `c25990ef...`; rebuilt chain digests all match: stage1 `61171b71...`, stage2 `f53a3c60...`, stage3 `0436d962...`, stage4 `c3ee21e9...`, std-store-stage3 `76653b87...`; dev identity `6b2ddd24...`; scratch entry `dev-store-check: OK`; 10 store controls pass. Evidence: `logs/chain2/`, `logs/candidate-dev-store-check.log`, `logs/candidate-dev-store-controls-reverify.log`, `logs/dev-identity.tsv`, `apps-refreshed2/`.
- **Phase 1 apps + oracle on main `7f77f86`**: apps 170 files, binaries `de22ff6f...`/`b00f6fab...`; S1 7/7, X10 14/14, CPU 4/4 (`oracle2/`).
- **Note on promotion patch**: the stored `promotion-proposed-2.diff` does not update the seven candidate `dev_expected_*` digest lines in `scripts/bootstrap-chain.sh`; applying only the stored diffs yields dev identity `6df5444c...`. The promotion change must also set those values (stage3 45679059/`0436d962...`, stage4 45679059/`c3ee21e9...`, std-store manifest `345972e6...`, sysroot 9295/`76653b87...`) so `bootstrap-chain.sh` sha256 is `6532ce0d...` and identity `6b2ddd24...`.
- **Phase 2 (re-anchored main `bddb9eab0ac6ef7358bf18446dcfd839ffa56817`, PR #37; docs-only `41319c2` identical for apps/scripts/locks/provenance/bootstrap)**: apps/libs refreshed (177 files, baseline sha256 `cd3f245b...` protected 486 = 469 passed + 17 failed); candidate stage4 rebuilt binaries `xsh` `7d3027a0...` (931792 B), `xsht` `078ba10d...` (1431809 B); oracle S1 7/7, X10 14/14, CPU 4/4 (`oracle-final/`); two complete frontier runs against the corrected baseline both complete and agreeing (matched 486 = 469 passed + 17 failed, refused 14266, differ 3077, unmatched 17343, `problems: []`, protected 486/486, `regressed: []`, `matched_sha256` `9d10d125...` equal to baseline; first 7 TSV columns identical to baseline rows; rows sha differs only via per-run scratch path embedded in the `detail` column). Evidence: `apps-refreshed3/`, `frontier-final/`. **Decision: GREEN — proceed to promotion on `lane/blood-promote-final`.**
- **Phase 2b (latest main `083608bc7b33a3f7ea0d0aa65960576e72dc32aa`, PR #38 app change; `41319c2` docs; later `6d53445` docs-only)**: re-refreshed apps/libs (178 files; `apps/bxsh/src/main.blood` etc.), rebuilt candidate binaries `xsh` `1116cc31...` (1167088 B) / `xsht` `d4dd0727...` (1431809 B), oracle S1 7/7, X10 14/14, CPU 4/4 (`oracle-final2/`), two complete agreeing frontier runs against the 486 baseline (matched 486 = 469 passed + 17 failed, refused 14266, differ 3077, problems `[]`, protected 486/486, `regressed: []`, `matched_sha256` `9d10d125...` equal to baseline; columns 1-7 identical to baseline rows). Evidence: `apps-refreshed4/`, `frontier-final2/`. Promotion branch base: `083608b`.
- **Rollback**: v0.0.19 pin/seed/provenance stay in git history and the old shared dev-store entry `c580e06d...` remains in `<MAIN>/.work/cache/devbuild`; revert the promotion commit restores `locks/`, `provenance/`, `scripts/` and the v0.0.19 `upstream/blood` snapshot, then `sh bootstrap/buildlib-tasks build.xsh run apps/build` HITs the preserved `c580e06d...` entry.

The sections below are the original PR #34 qualification receipt retained for history.

---

Scope: macOS arm64 (`aarch64-apple-darwin`) only. No Linux/musl/ELF claim. All candidate acquisition, builds, stores, tests and relocation checks ran offline in isolated scratch (`<WT>/.work/candidate/`); no shared pin, lock, provenance, upstream snapshot, bootstrap, script or build file was modified in this lane. Qualified pin remains `locks/blood.json` commit `06a10fe07f89afd88bc2e7619cfab16b74f80ce7` / seed `v0.0.19`.

Base: `origin/main` `349420c2f9d8b316fbf1fa1d72f1c4215cd472ab`, merged into `lane/blood-toolchain` at `d3e62ae` (with checkpoint `75c963f`). BXSH replay uses current main apps/libs refreshed from `ce669e9d85e79ebfc2dc0033254d86598f4873a7` (see `apps-refreshed/`); the earlier `edd3238` replay is retained under `oracle-edd3238/`, `frontier-edd3238/`, `apps-refreshed-edd3238/` (superseded), and the pre-TRF-27 replay under `oracle-stale-apps/` and `frontier-stale-apps/` (superseded). Host: macOS 27.3 arm64, Apple clang 21.0.0 (`clang-2100.4.1.1`), `Darwin/arm64`.

## Summary

| Gate | Status | Evidence |
| --- | --- | --- |
| 1. Inputs, notices, changed-file inventory | PASS | `inventory/summary.json`, `inventory/changed-files.name-status.tsv`, `logs/candidate-bootstrap-check.log` |
| 2. B0/B1 native chain stage1–stage4, stage3/stage4 normalized content | PASS | `logs/chain/*`, `logs/dev-identity.tsv` |
| 3. Own compiler tests (targeted) | PASS with classification and scope gap | `logs/own-tests/*`, `logs/tmpdir-repro/*`, `logs/tmpdir-repro-orig/*`, `logs/tmpdir-repro-old-pin/*` |
| 4. Sealed store verification and negative controls | PASS | `logs/candidate-dev-store-check.log`, `logs/candidate-dev-store-controls.log` |
| 5. Relocation / standalone consumer / sentinel | PASS on refreshed ce669e9 binaries (shared `scripts/relocation-check.sh` bare-`xsht` step stale for main CLI; see note) | `logs/relocation-refreshed/*`, `logs/relocation-edd3238/*`, `logs/relocation-attempt/*` |
| 6. Native dependency inspection | PASS | `logs/native-inspect.txt`, `logs/chain/reproduce.log` |
| 7. BXSH replay on current main apps (`ce669e9`), oracle S1/X10/CPU, two agreeing complete frontier runs | PASS: oracle 7/7, 14/14, 4/4; frontier complete, both runs identical, matched 342, refused 14395, differ 3092, protected 149/149, problems []; baseline NOT ratcheted | `apps-refreshed/*`, `oracle/{s1,x10,cpu}/verify.json`, `frontier/comparison.md`, `frontier/run-{1,2}/run.json`, `frontier/selftest.json` |
| 8. Admitted corpus smoke (old vs candidate) | PASS on admitted vendored slices | `corpus-smoke/*` |
| 9. Rollback proof (old pin intact and reproducible) | PASS | `logs/rollback-*`, `logs/rollback/dev-identity.tsv` |
| 10. Proposed promotion diff (unapplied) | READY, validated in scratch | `promotion-proposed-1.diff`, `promotion-proposed-2.diff`, `logs/promotion-sim-bootstrap-check.log` |
| 11. Independent fresh-context review and upgrade PR | DEFERRED to captain/coordinator | this lane may not open PRs and is not an independent reviewer |

Candidate is promotable from this lane's evidence, subject to the coordinator's independent fresh-context review and sign-off of this ce669e9 replay. The pin was not promoted.

## Candidate identity

| Field | Value |
| --- | --- |
| Source repository | `anomalyco/blood` |
| Source commit | `8b39d92952b9cbf980d6fa9e0684d8e3df0d76fe` |
| Source tree | `e433279a5724ed89b2e9dec4590b3aa63919412c` (7441 files) |
| Seed tag | `v0.0.22` |
| Seed archive | `blood-0.0.22-macos-arm64.tar.gz`, 128252662 bytes, sha256 `c25990eff1787df0a1be04a66173f5f46c32d0c9c90766ec3b28a70d6f17d5c4` |
| Seed manifest | `.github/release/seed.json` (macOS arm64 digest `c25990ef...`) |
| Qualified pin (unchanged) | commit `06a10fe07f89afd88bc2e7619cfab16b74f80ce7`, tree `daf01859ab6254bdf7c78f3d1af015a462da1a2e` (6994 files), seed `v0.0.19` archive 121604720 bytes sha256 `7cbb55dae59d7224e2d1fb1c6a204a4d360105c258f7a8a0e463637ced922128` |

Changed-file inventory (`inventory/summary.json`, full `git diff --name-status` in `inventory/changed-files.name-status.tsv`):

- 3611 changed paths: 3096 modified, 481 added in manifest, 34 removed, 1 renamed (`pkg/http/fetch.blood` → `pkg/http/h1/fetch.blood`, R090).
- Top-level: added mostly `site` 212, `compiler` 122, `pkg` 105, `std` 23; modified `compiler` 1334, `pkg` 1187, `std` 272, `apps` 185; removed `compiler` 14, `apps` 8.
- Notices unchanged from the pinned source: `LICENSE` 1064 B sha256 `b1fe69af...`, `THIRD-PARTY-NOTICES.md` 24586 B sha256 `c1034ffa...`, `UNICODE-LICENSE.txt` 1995 B sha256 `e7a93b00...`, `editors/textmate/LICENSE` 1064 B sha256 `b1fe69af...`.
- `logs/candidate-bootstrap-check.log`: 23 checks PASS, `check: OK`, rc=0 (candidate locks/provenance/upstream match, 7441 manifest files, executable bits, cached seed size/sha256).

Acquisition was from the pinned commit and release tag only; no floating HEAD. The candidate repo projection lives in scratch `<WT>/.work/candidate/root`; pristine source in `<WT>/.work/candidate/source` (git clone `<WT>/.work/candidate/source-git` with `origin` `anomalyco/blood.git`).

## 1. B0/B1 native chain

Commands run from the candidate root projection through the Buildlib launcher (`sh bootstrap/buildlib-tasks build.xsh run ...`) and the candidate chain scripts; per-step logs under `logs/chain/` (`*.log` with matching `*.log.out`).

| Step | Result | Digest / notes |
| --- | --- | --- |
| Seed extract and `--version` | PASS | `seed-root/blood` sha256 `ebe937efe9b4639d2767c8978a81a69ca41f9a3b7ffab14624a953df24d551c4`, `blood 0.0.22 (#609f4152, store vintage #97d9c993)` |
| Bootstrap closure workspace | PASS | `tools/stage-bootstrap-ws.sh` sha256 `34cd8f5b69e35b6e8247209ae1b92dd22893e0f59fa7be228c80f82fbf663207`; `Workspace { members: ["std", "compiler", "pkg/*"] }` |
| Seed load | PASS | `ok: load`, 2 s |
| stage1 build | PASS | `61171b7157d207a99576ac1b3f595b714db2a3a1c326a237aa51926f7a7f4e18`, 108024995 B, normalized `a83f931d...`, content `b23f922f...`; `blood 0.0.22 (#d24502c9, store vintage #7efeac89)` |
| stage1 check | PASS | `ok: check`, 190 s |
| stage1 std-store | PASS | `std-store-stage1/sysroot.k2` sha256 `99f62674c1e8adbfcfbaaf10fe4d65c28c1ccf953edddf68ea788c6cf3a42a31`, 379 source files sealed, 31 s |
| stage2 build (`k2-stage2.sh`) | PASS | `k2/blood-stage2` sha256 `f53a3c6012fe0e9911904466ebcfaf4f0b33636b3e8d664764d5514fb6535cd7`, 45679065 B, normalized `6ea808b5...`, content `ebc9796a...`; `blood 0.0.22 (#cb4d6d9f, store vintage #7efeac89)`; check 202 s, peak RSS 12083 MiB / 14336 MiB cap |
| stage2 check (fresh) | PASS | `ok: check`, 38 s |
| stage3 build (stage2 → stage3) | PASS | `0436d9625a4d1892e2b7555a3d0708945e3a73ae3e566bdea2596e8be79ac5a9`, 45679059 B, normalized `8d00f15a...`, content `49293495...`; 34 s |
| stage3 std-store | PASS | `std-store-stage3/sysroot.k2` sha256 `76653b87d6afc0ea716b385377d17257d6b012ccf1c10673d25b5f5ae229786a` (9295 B, 379 source files sealed) |
| stage4 build (stage3 → stage4) | PASS | `c3ee21e946aedfb12469d5bb210bc942593ff98e915c6a04df65faba6e66e348`, 45679059 B, normalized `8d00f15a...`, content `49293495...`; 26 s |
| stage3 vs stage4 content | PASS | `macho-content.py --require-identical`: identical content bytes (45679059 B, signature UUID/tail and size fields zeroed) |
| `bootstrap-macho.sh` on stage1–4 | PASS | all `arm64`, `execute`, `is_64`, `pie`, `platform macos`, `minos 15.0`, `sdk 27.2`, 1 dependency `/usr/lib/libSystem.B.dylib`, `rpaths 0`, `codesign_valid true` |
| BXSH/BXSH tests from stage4 (current main apps `ce669e9`) | PASS | `out/xsh` sha256 `de22ff6fd8a6a599fe37eead01b1e278868fa156e24b244627538791fd5d26e6` (699936 B), `out/xsht` sha256 `b00f6fabcc1dd34838d8f51ed721bcc012e345c2cd33ed229bffe2f6851d131e` (964785 B); `BLOOD_STD_STORE=<WT>/.work/candidate/chain/std-store-stage3 BLOOD_OBJ_CACHE=0`, xsh 7 s / xsht 7 s (`apps-refreshed/`); edd3238 `9a020d08...` and pre-TRF-27 `8c67e4d4...` builds superseded |

Evidence: `logs/chain/{seed-extract,closure-ws,load,stage1-build,stage1-check,stage1-std-store,stage2-gate,stage2-check,stage2-check-fresh,stage3-build,stage3-std-store,stage4-build,reproduce,apps-build}.log`.

New candidate dev-store identity (from `logs/dev-identity.tsv` and `logs/candidate-dev-store-check.log`): `6b2ddd248b46432b8963289ab38ba552fe9b0e332ca375b7b29b043523e1a7b5`, verified on an isolated assembled store entry (`<WT>/.work/candidate/devtest/store`); it has not been sealed into the shared cache in this lane (promotion step).

## 2. Own compiler tests and the 99/100 `query_v2_tests` classification

Command (candidate stage4, isolated clean DB, canonical TMPDIR):

```sh
(cd <WT>/.work/candidate/own-ws && env -u BLOOD_STD_STORE \
  HOME=<WT>/.work/candidate/home TMPDIR=<WT>/.work/candidate/tmpdir-canon \
  XDG_CACHE_HOME=<WT>/.work/candidate/cache BLOOD_COLOR=never \
  BLOOD_OBJ_CACHE=0 BLOOD_JOBS=2 \
  <WT>/.work/candidate/chain/stage4 --db <WT>/.work/candidate/own-db-clean \
  --json test compiler/drive/query_v2_tests.blood)
```

- Clean run `logs/own-tests/own-q2v2-clean.json` (+ `.log`): picked 100, executed 100, passed 100, failed 0, exit 0 (209 s).
- Confirm run `logs/own-tests/own-q2v2-rerun.json`: picked 100, executed 100, passed 100, failed 0, exit 0.
- Std-store refusal e2e check `logs/own-tests/own-e2e.json`: test id `7:20175` picked 1, passed 1, exit 0.
- Initial run `logs/own-tests/own-q2v2-stage4.json` (+ `.err`): picked 100, executed 100, passed 99, failed 1, exit 1. Failing id `7:24991` "query root keeps non-member package as its own root and checks its code": `assert failed compiler/drive/query_v2_tests.blood:2411: assert blood.drive_core.pkg_root_above(mut disk, slash_dir) == Option.Some(bs_ws.clone())`. Its `.err` also records `blood: ignoring XDG_CACHE_HOME (must be an absolute path without dot segments or padding)` (sanitized to `<TMP>/blood-cache-<UID>/toolchain` in the receipt), showing the initial invocation used a non-canonical relative XDG path.

Classification: **host path-shape environment issue, not a candidate compiler regression.** The test builds `dir = std.os.temp_dir(sse_tmp(), "qv2-non-member-pkg")` from `TMPDIR` as-is; with a relative, `//` or `./` TMPDIR the raw path returned by `pkg_root_above` keeps that shape while the expected root is the canonicalized path, so the equality assertion fails. Evidence:

- `logs/tmpdir-repro-orig/repro-original-env.json` (+ `.log`): reproducing the relative environment (`TMPDIR=../tmp`, `XDG_CACHE_HOME=../cache`) yields the identical assertion at line 2411, rc=1.
- `logs/tmpdir-repro/matrix.tsv` (candidate stage4, single test): clean canonical `<WT>/.work/candidate/tmpdir-matrix-clean` exit 0; `TMPDIR` unset exit 0; `/tmp` exit 0; `/private/tmp` exit 0; `/tmp/` exit 0; `/tmp//` exit 1; `/tmp/./` exit 1; `../tmpdir-matrix-clean` exit 1.
- `logs/tmpdir-repro/final3-summary.tsv`: canonical exit 0; host `/tmp/...` exit 0; `//double` exit 1; relative refused exit 2 (missing dir). `logs/tmpdir-repro/final3-dslash.json` records the same line-2411 assert; `final3-canonical.json` and `final3-hosttmp*.json` pass.
- `logs/tmpdir-repro-old-pin/canonical.{json,log}`: the qualified v0.0.19 compiler also passes the same test under a canonical TMPDIR; the identical assertion exists in the old source (`compiler/drive/query_v2_tests.blood:2348` in the pinned snapshot vs `:2411` in the candidate after 141/22 lines of test edits). No candidate-only behavior is implicated.

## 3. Sealed store verification and negative controls

- `logs/candidate-dev-store-check.log`: assembled candidate entry `dev-store-check OK`, identity `6b2ddd248b46432b8963289ab38ba552fe9b0e332ca375b7b29b043523e1a7b5`; expected stage3/stage4 45679059 B sha256 `0436d962...` / `c3ee21e9...`; std-store sysroot 9295 B sha256 `76653b87...`; manifest sha256 `345972e6124c3c35dcfa9df5095890a7af920673349419a5362148a933efc83d`.
- `logs/candidate-dev-store-controls.log`: 10 controls — (1) assembled entry accepted; (2) writable `intern.pack` mode tamper rejected; (3) restore accepted; (4) appended byte to `intern.pack` rejected; (5) restore accepted; (6) manifest tamper rejected; (7) restore accepted; (8) writable entry directory rejected; (9) symlinked entry rejected; (10) missing entry rejected; every rejection is rc=1 with the specific reason and every restore returns accepted rc=0.
- `logs/relocation-refreshed/probe.log` (also `logs/relocation-edd3238/probe.log`, `logs/relocation-attempt/probe.log`): bare-name forbidden interpreters/compilers `xsh`, `xsht`, `zxsh`, `rustc`, `cargo`, `blood` all refused with exit 97 (`transfusion: sentinel refused ...`); no hidden fallback.
- `frontier/selftest.json`: 12/12 frontier checks ok, including ratchet refusals and memory-cap kill.

## 4. Relocation, standalone consumer and native dependency inspection

Refreshed rerun on the ce669e9-apps candidate toolchain (stage4 `c3ee21e9...`, xsh `de22ff6f...`, xsht `b00f6fab...`, std-store `76653b87...`) to `<REL>` with isolated `HOME`/`TMPDIR`/`XDG_CACHE_HOME`; logs under `logs/relocation-refreshed/` and notes in `logs/relocation-refreshed/NOTE.md` (`logs/relocation-edd3238/` and `logs/relocation-attempt/` retain earlier runs):

- `relocate` OK (`relocation-refreshed/relocate.log`): relocated `toolchain/bin/blood` sha256 `c3ee21e9...`, `apps/xsh` `de22ff6f...`, `apps/xsht` `b00f6fab...`; `blood --version` → `blood 0.0.22 (#cb4d6d9f, store vintage #7efeac89)`.
- `sentinel` OK (`relocation-refreshed/sentinel.log`): forwarding `clang cc c++ ld xcrun`, refusing `rustc cargo rustup xsh xsht zxsh blood`.
- `probe` OK (`relocation-refreshed/probe.log`): six bare-name forbidden interpreters/PATH compilers refused exit 97; no hidden fallback.
- `consumer` OK (`relocation-refreshed/consumer.log`, `consumer.sentinel.log`, `consumer-build.json`, `consumer-run.out`): standalone consumer built with relocated `blood` + relocated std-store + sentinel `clang` (`BLOOD_CC=<REL>/sentinel/bin/clang BLOOD_DIRECT_LD=0 BLOOD_STD_STORE=<REL>/toolchain/std-store BLOOD_OBJ_CACHE=0`), sentinel forwarded 27 clang invocations refused 0, built `<REL>/out/consumer` sha256 `c578e33e...` (Mach-O arm64, only `/usr/lib/libSystem.B.dylib`) ran `consumer: 42`.
- `apps` xsh smoke OK: relocated `xsh arith.xsh` → `14|42|` (`apps-xsh.out`). The shared script's bare `xsht` invocation now prints current main xsht help (TRF-27 CLI expects `xsht test`) and the script stops at that assertion; `scripts/relocation-check.sh` was not edited in this lane. Manual relocated `xsht test` in `apps-cwd` passed 1 test (`apps-xsht-test.out`, rc 0); `sentinel/sentinel.log` has 6 refusals, all from the intentional `probe` controls.
- Native dependency inspection (`logs/native-inspect.txt`, also `logs/chain/reproduce.log` and `logs/chain/*-build.log`): stage1–stage4, `out/xsh`, `out/xsht` are all `Mach-O 64-bit executable arm64`; `otool -L` lists only `/usr/lib/libSystem.B.dylib`; `lipo`/macho inspection: `is_64 true`, `pie true`, `platform macos`, `minos 15.0`, `sdk 27.2`, `install_name none`, `rpaths 0`, `codesign_valid true`.

## 5. BXSH replay on current main apps, oracle witnesses and frontier

Current main apps/libs (`ce669e9d85e79ebfc2dc0033254d86598f4873a7`; 170 files, digests in `apps-refreshed/current-apps-source-sha256.tsv`, previous snapshot in `previous-edd3238-apps-source-sha256.tsv`) were built by candidate stage4 with `BLOOD_STD_STORE=<WT>/.work/candidate/chain/std-store-stage3 BLOOD_OBJ_CACHE=0` (`apps-refreshed/apps-build.log`, rc=0, xsh 7 s / xsht 7 s). New artifacts pinned 2026-12-25T18:19:20Z (`apps-refreshed/binary-digests.txt`): `xsh` sha256 `de22ff6fd8a6a599fe37eead01b1e278868fa156e24b244627538791fd5d26e6` (699936 B), `xsht` sha256 `b00f6fabcc1dd34838d8f51ed721bcc012e345c2cd33ed229bffe2f6851d131e` (964785 B). The earlier `edd3238` replay (`xsht` `9a020d08...`, with PR #20 `refused/diagnostic`) is retained only for history in `oracle-edd3238/`, `frontier-edd3238/`, `apps-refreshed-edd3238/` (see their `SUPERSEDED.md`), and the pre-TRF-27 stale replay in `oracle-stale-apps/`/`frontier-stale-apps/`; neither is current evidence.

- Oracle witnesses on the refreshed binaries (`--sanitize-receipts`): `oracle/s1/verify.json` 7/7 `match`, `oracle/x10/verify.json` 14/14 `match`, `oracle/cpu/verify.json` 4/4 `match`; `pass: true`, `problems: []`, pins foundation `88c37ad65c5261e6b0ca11ace62347496119a425`, target `6aa5a740ab1fb218bad6ec161c96edbfda9d99c8`; reference build sha256 `c359af5a1b74401121dfb24447846c2f87b1f6c5ecf431bdb7c13a318cbcab39`; candidate receipts record binary sha256 `de22ff6f...` (xsh); reference records `fbc1c24e...` (S1), `37d4fbfa...` (X10), `03637ca9...` (CPU); recorded UTC 2026-12-25T18:19:32Z / 18:19:36Z / 18:19:38Z. Paired case receipts under `oracle/<suite>/cases/{candidate,reference}/`.
- Frontier on the refreshed `xsh`/`xsht` (`--timeout 10 --jobs 2 --memory-mb 512 --baseline receipts/TRF-33/frontier/baseline-protected-149.json`): `frontier/run-1/run.json`, `frontier/run-2/run.json`, `frontier/run-{1,2}/frontier.tsv.gz`, logs `frontier/logs/run-{1,2}.std{out,err}`, full analysis in [frontier/comparison.md](frontier/comparison.md). Both complete runs agree row-for-row: 1235 files, 17829 reference tests, matched 342 (319 passed, 23 failed), refused 14395, differ 3092, unmatched 17487, `problems: []`, `rows` sha256 `a8d6073af861d87e1411896377e5b6814cc8085eb28af0ecd1aefc4475403c5d` (3927492 B) and `frontier.tsv.gz` sha256 `e1849eda...`; elapsed 640.082 s / 627.070 s; protected 149/149 matched, `regressed: []`; matched_sha256 `5844ce54...`. First-cause distribution: `match` 342, `error/trap-bounds_check` 3, `outcome/passed-to-failed` 3008, `outcome/skipped-to-failed` 73, `outcome/skipped-to-passed` 8, `refused/check.argument-name` 1310, `refused/check.display-conversion` 968, `refused/check.duplicate-name` 106, `refused/check.membership-type` 351, `refused/check.not-callable` 4, `refused/check.type-mismatch` 2848, `refused/check.unknown-method` 218, `refused/check.unknown-module-api` 35, `refused/check.unknown-type` 5726, `refused/check.unknown-variant` 70, `refused/check.unresolved-call` 2038, `refused/check.unresolved-name` 689, `refused/parse.unexpected-token` 32.
- Baseline: main's `apps/bxsh/compat/frontier/baseline.json` at `ffead90` (protected 149, sha256 `f0c60852...`) copied verbatim to `frontier/baseline-protected-149.json`; its recorded artifacts were main's qualified build (`xsh` `f0f1ddbd...`, `xsht` `e9fa0f7f...`) on `3f40962` apps (`frontier.tsv_sha256` `393e7795...`). This candidate replay on `ce669e9` apps has different artifact/row digests (`rows` `a8d6073a...` vs `393e7795...`) but preserves all 149 protected outcomes; the baseline was **not modified or ratcheted**. The 3 `error/trap-bounds_check` rows are `tests/xsh/stdlib/codec.xsh` app-side lowerer traps (`bxsh/src/lower.blood:546`), not protected and not candidate compiler crashes. No historical receipt under `receipts/frontier/` was modified.
- `frontier/selftest.json` 12/12 checks ok (ratchet, memory-cap kill, tamper controls).

## 6. Admitted corpus smoke (old vs candidate)

`corpus-smoke/run.sh` ran every admitted vendored slice (`corpus/blood/vendor/`) with the old qualified compiler entry (`c580e06d...`, stage4 sha256 `fc7812ca...`, sysroot `406c1d60...`) and the candidate stage4 (`c3ee21e9...`, sysroot `76653b87...`) on identical copied fixtures under an offline sandbox, with source tree digests recorded in `corpus-smoke/sources.tsv` and compiler identities in `compilers.tsv`.

| Project | Old check / test | Candidate check / test | Classification |
| --- | --- | --- | --- |
| `uq` | check rc=0 ok; test rc=0 20 passed 0 failed | check rc=0 ok; test rc=0 20 passed 0 failed | same; pass |
| `bjsonpath` | check rc=0 ok; test rc=0 4 passed 0 failed | check rc=0 ok; test rc=0 4 passed 0 failed | same; pass |
| `bson` | check rc=0 ok; test rc=0 86 passed 0 failed | check rc=0 ok; test rc=0 86 passed 0 failed | same; pass |
| `jsonschema` | check rc=1 `workspace_refused` `package.lock: external dependency needs blood pkg lock`; test rc=2 no tests | identical | application manifest/lock incompatibility, not compiler |
| `bproc` | check rc=0 ok; test rc=2 refused `no matching tests` | identical | fixture/platform scope (Linux FFI not exercised on macOS), not compiler |
| `blood-pdf` | check rc=0 ok; test rc=2 refused `no matching tests` | identical | fixture/scope limitation, not compiler |

Old and candidate outcomes and rc are identical for all 6 slices (`corpus-smoke/detail.txt`, per-run JSONs); no compiler regression. Remaining corpus projects that are not vendored/admitted (including discovery-only and host-deferred ones) were not run and do not veto promotion. Timings recorded in `corpus-smoke/timing.tsv` (e.g. uq test 31 s old / 34 s candidate; bjsonpath 8/9 s; bson 112/139 s; check ≤1 s).

## 7. Rollback proof and procedure

Old qualified pin (`06a10fe07f89afd88bc2e7619cfab16b74f80ce7` / seed `v0.0.19`, archive 121604720 B sha256 `7cbb55dae59d7224e2d1fb1c6a204a4d360105c258f7a8a0e463637ced922128`) remains intact and reproducible:

- `git diff` over `locks/ provenance/ bootstrap/ scripts/ build.xsh` is empty in this lane (`locks/blood.json` still pins `06a10fe...`, tree `daf01859...`, tag `v0.0.19`).
- `logs/rollback-bootstrap-check.log`: 23 checks PASS, `check: OK` against the old pin, including cached seed archive `blood-0.0.19-macos-arm64.tar.gz` size/sha256 and 6994-file manifest.
- `logs/rollback/dev-identity.tsv` and `logs/rollback-dev-store-check.log`: old dev-store entry `c580e06dc39b6550c04071477f3f0db493c24fd50b55a7bf7194e15fa868c770` verifies OK; expected stage3 `dc15d7b9...`, stage4 `fc7812ca...`, std-store sysroot 9049 B `406c1d60...`, manifest `f644ab0b...`.
- `logs/rollback-dev-apps-build.out`: old store entry `c580e06d...` is a verified store `HIT`; `apps/build` with the old compiler built `xsh` and `xsht` from current main sources rc=0 (11 s total; hashes `7e45f1c2...` / `73868373...` differ from the baseline artifacts `7b562401...` / `4eb869f4...` only because app sources advanced on main after the baseline, not because of compiler drift).
- Old chain evidence remains in scratch `<WT>/.work/candidate/rollback-chain` and `<WT>/.work/chain`; candidate builds never reused the sealed shared std-store or the old compiler, and the candidate std-store is a separate copy (`std-store-stage3`).

Rollback procedure if a future promotion must be reverted: revert the promotion commit (locks/provenance/scripts and candidate `upstream/blood` snapshot, restoring the v0.0.19 snapshot/manifest), then run `sh bootstrap/buildlib-tasks build.xsh run apps/build`; the content-addressed old entry `c580e06d...` verifies and hits as shown above, and the old seed archive remains cached.

## 8. Proposed promotion diff (unapplied)

`promotion-proposed-1.diff` + `promotion-proposed-2.diff` are one proposed diff against the worktree base (`d3e62ae`), **not applied**; they are split at a file boundary only because the pre-commit hook refuses a single file over 2048 KiB. Concatenated in order they are byte-identical to the 2358064-byte original diff. `git apply --check receipts/TRF-33/promotion-proposed-1.diff receipts/TRF-33/promotion-proposed-2.diff` passes. It changes 14 tracked integration files (19110 lines, 7248 insertions, 6325 deletions):

- `locks/blood.json` — source commit/tree to `8b39d92...`/`e433279a...`, tag `v0.0.22`, archive size 128252662 / sha256 `c25990ef...`, seed manifest hash, and deferred target digests;
- `provenance/blood-bootstrap-closure.json`, `blood-notices.md`, `blood-package-classification.tsv`, `blood-package-graph.tsv`, `blood-source.executable.txt`, `blood-source.json`, `blood-source.manifest.tsv`, `blood-source.sha256` — candidate source provenance, notices, closure and package inventories;
- `scripts/acquire-seed.sh`, `bootstrap-chain.sh`, `bootstrap-check.sh`, `bootstrap-closure.sh`, `bootstrap-provenance.sh` — candidate seed size/sha256, expected stage3/stage4 digests (`0436d962...`/`c3ee21e9...`), std-store manifest/sysroot expectations, lock pins (`8b39d92...`, `e433279a...`, `v0.0.22`, 128252662, `c25990ef...`).

`build.xsh` and `bootstrap/buildlib-tasks*` are identical between the candidate projection and the worktree, so the diff does not touch them. `scripts/frontier.py` and `scripts/target_runner.py` in the candidate projection predate main's memory-cap landings and are deliberately excluded from the diff; no change to them is proposed.

The diff cannot embed the 7441-file `upstream/blood` snapshot. Promotion must replace `upstream/blood` with the candidate pristine snapshot in the same commit. Verified in isolated scratch: extracted `HEAD` (`d3e62ae`) into `<WT>/.work/candidate/promoted-tree`, applied the proposed diff, replaced `upstream/blood` with the candidate snapshot (7441 files), ran `scripts/bootstrap-check.sh` → **23 PASS, `check: OK`, rc=0** (`logs/promotion-sim-bootstrap-check.log`). Promotion should also seal the new dev-store entry identity `6b2ddd24...` in the shared store via the normal verified build path.

Recommendation to coordinator: this ce669e9 replay on current main apps preserves all 149 protected outcomes with 342 matched, 14395 refused, 3092 differ (`problems: []`, two identical complete runs); the pin stays `v0.0.19` pending coordinator sign-off. To promote, apply the proposed diff together with the candidate `upstream/blood` snapshot import, run `sh bootstrap/buildlib-tasks build.xsh run bootstrap/build` (full chain) and `apps/build` to record the shared candidate dev-store entry, and obtain the independent fresh-context review before merging/PR.

## Resource use

- Stage2 build gate: peak RSS 12083 MiB / 14336 MiB cap (11.80 GiB); stage3 build peak `peak_rss_bytes` 14864973824 (13839 MiB); stage4 build peak 12217040896 (11384 MiB); ce669e9 `apps-build` peaks 365 MB (xsh check) / 1003 MB (xsht check). Chain steps ran single-job; `--jobs 2` only for frontier and own tests; `BLOOD_JOBS=2`/`BLOOD_OBJ_CACHE=0` in bounded runs.
- Elapsed highlights: stage1 build 32 s, stage1 check 190 s, stage2 gate 202 s, stage3 build 34 s, stage4 build 26 s, ce669e9 BXSH build 7 s + 7 s, own query_v2 full run 209 s, ce669e9 complete frontier runs 640 s / 627 s, edd3238 earlier frontier runs 1312 s / 1148 s, pre-TRF-27 stale-apps frontier 59 s per run (not comparable).

## Issues, gaps and deferred items

- Only targeted own compiler tests were run: `compiler/drive/query_v2_tests.blood` (100 tests, 100/100 pass under canonical TMPDIR) and the std-store refusal e2e test (1/1). The full own test suite was not run in this pass (gap; recommend as promotion follow-up).
- The initial 99/100 `query_v2_tests` run is classified as a non-canonical TMPDIR environment artifact (relative/`//`/`./`), reproducible across old and candidate sources; not a candidate regression. Evidence above.
- macOS arm64 only; Linux/musl/ELF were not built or qualified (campaign scope).
- Corpus smoke covers the 6 vendored slices on main; the rest of the 31-project registry (unvendored P1 `bgpu`/`btorrent` license-pending, `marrow`, etc.) was not run and is deferred.
- BXSH replay is on current main apps `ce669e9` (170 files), superseding the `edd3238` replay (PR #20 `refused/diagnostic` 11797) and the pre-TRF-27 stale-apps replay; both are kept under `*-edd3238` / `*-stale-apps` as history. The ce669e9 frontier is complete and identical across two runs with protected 149/149 matched, `regressed: []`, matched 342, refused 14395, differ 3092, `problems: []`; the baseline was not ratcheted or modified (`rows` `a8d6073a...` vs baseline `393e7795...` because app sources advanced past `3f40962`). 3 `error/trap-bounds_check` rows are app-side lowerer traps in `tests/xsh/stdlib/codec.xsh` (`bxsh/src/lower.blood:546`), not protected and not candidate compiler crashes.
- The shared `scripts/relocation-check.sh` `apps` step runs bare `xsht` and expects the old smoke output; current main `xsht` (TRF-27 CLI) prints help unless given `xsht test`. The script was not edited in this lane; the refreshed relocation evidence substitutes a manual relocated `xsht test` pass (`logs/relocation-refreshed/apps-xsht-test.out`).
- Independent fresh-context review of this evidence and the reviewed upgrade PR are coordinator/captain responsibilities and remain deferred; this lane opened no PR and applied no pin change.
- Candidate dev-store identity `6b2ddd24...` is verified from an isolated assembled store entry; sealing it into the shared verified store and migration of feature lanes at integration boundaries is a promotion-step action.
- `promotion-proposed-{1,2}.diff` excludes the 7441-file `upstream/blood` snapshot; the promotion commit must include the candidate snapshot import (simulated bootstrap-check passes with it).

## Receipt map

- `inventory/` — candidate identity, changed-file name-status (3611 paths), notices and top-level inventory.
- `apps-refreshed/` — ce669e9 main apps/libs snapshot digests, refreshed build log, binary digests and pinning time; `apps-refreshed-edd3238/` retains the previous snapshot.
- `oracle/{s1,x10,cpu}/` — refreshed pinned Rust XSH witness verification and paired case receipts (binaries `de22ff6f...`/`b00f6fab...`); `oracle-edd3238/` retains the previous replay.
- `oracle-stale-apps/`, `frontier-stale-apps/` — earlier pre-TRF-27 stale-apps replay retained for history with `SUPERSEDED.md`.
- `frontier/` — two complete ce669e9 frontier runs, logs, selftest, `baseline-protected-149.json` and `comparison.md`; `frontier-edd3238/` retains the previous replay.
- `corpus-smoke/` — old/candidate corpus runs, source and compiler digests, timings and `detail.txt`.
- `logs/chain/` — native chain step logs (seed through stage4, pre-refresh BXSH build, reproduce content check).
- `logs/own-tests/` — own compiler test receipts and initial failure evidence.
- `logs/tmpdir-repro/`, `logs/tmpdir-repro-orig/`, `logs/tmpdir-repro-old-pin/` — TMPDIR shape repro matrix, original environment reproduction, old-pin canonical probe.
- `logs/candidate-bootstrap-check.log`, `logs/candidate-dev-store-check.log`, `logs/candidate-dev-store-controls.log`, `logs/dev-identity.tsv` — candidate bootstrap/store checks, controls, identity.
- `logs/relocation-refreshed/` — ce669e9 relocation, sentinel, consumer, xsh/xsht smoke logs and `NOTE.md`; `logs/relocation-edd3238/` and `logs/relocation-attempt/` retain earlier runs.
- `logs/native-inspect.txt` — native dependency inspection.
- `logs/rollback-bootstrap-check.log`, `logs/rollback-dev-store-check.log`, `logs/rollback-dev-apps-build.out`, `logs/rollback/dev-identity.tsv` — rollback evidence.
- `logs/promotion-sim-bootstrap-check.log` — simulated promotion tree `bootstrap-check` result.
- `promotion-proposed-1.diff`, `promotion-proposed-2.diff` — unapplied proposed promotion diff, split at a file boundary (concatenate in order for the original 2358064-byte diff).
