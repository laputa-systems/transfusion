# TRF-41: R10 refresh-plan / refresh-verify automation (Blood v0.0.22 state)

Scope: **macOS arm64 (`aarch64-apple-darwin`) only**. No Linux/musl/ELF qualification;
the Linux seed assets in `locks/blood.json` remain deferred and unacquired. Everything
below ran offline with `git version 2.54.0 (Apple Git-157)` and Python 3.9.6 on the
macOS 27.3 arm64 host (`Darwin 27.3.0`, Apple clang 21.0.0). No source pin, semantic pin,
lock, provenance file, pristine snapshot, bootstrap script behavior, frontier baseline,
`TODO.md` or `docs/roadmap.md` was changed.

Lane: `lane/refresh-plan`, worktree `<WT>`, based on `origin/main` `daf342f6`.
The prior TRF-41 dev-store repeated-build reconfirmation receipt (a different, closed
ticket that reused this ticket number) is preserved at
[`devbuild-reconfirmation.md`](devbuild-reconfirmation.md); its `runs/`, `controls.log`
and `trf41-*.sh` scripts remain in place and still resolve `ROOT=receipts/TRF-41`'s `../..`.

## What changed

| File | Change |
| --- | --- |
| `scripts/refresh.py` | New offline, stdlib-only `plan` / `verify` / `selftest`: pure-Python Git tree-hash verification, full Git diff inventory, drift classes, input digests, bootstrap closure inputs, rollback pointer, sealed dev-store entry verification, TRF-33 promotion gate consistency checks and negative controls. |
| `build.xsh` | Task wiring only: `refresh-plan` → `python3 scripts/refresh.py plan`, `refresh-verify` → `python3 scripts/refresh.py verify` (effects `.Write`, summaries updated). No other step or task changed. |
| `docs/blood-corpus.md` | Brief R10 refresh-plan/refresh-verify automation paragraph appended; existing R10 text kept. |
| `receipts/TRF-41/` | This receipt, sanitized v0.0.22 plan/verify samples, selftest, `controls.sh` + `control-mutations.py`, negative controls, task logs and dev-apps-build HIT evidence; prior README renamed `devbuild-reconfirmation.md`. |

## Inputs

| Input | Value |
| --- | --- |
| Base | `origin/main` `daf342f639969cc148eab3852b2d8007c8e71986` |
| Promoted pin | `anomalyco/blood@8b39d92952b9cbf980d6fa9e0684d8e3df0d76fe`, tree `e433279a5724ed89b2e9dec4590b3aa63919412c` (7441 files) |
| Seed | `v0.0.22`, `blood-0.0.22-macos-arm64.tar.gz`, 128252662 B, sha256 `c25990eff1787df0a1be04a66173f5f46c32d0c9c90766ec3b28a70d6f17d5c4` |
| Promoted dev-store entry | identity `6b2ddd248b46432b8963289ab38ba552fe9b0e332ca375b7b29b043523e1a7b5`; stage4 45679059 B sha256 `c3ee21e9…`; sealed std-store manifest `345972e6…`, `sysroot.k2` 9295 B `76653b87…` |
| Preserved rollback entry | identity `c580e06dc39b6550c04071477f3f0db493c24fd50b55a7bf7194e15fa868c770` (v0.0.19); stage4 41742035 B `fc7812ca…`; std-store manifest `f644ab0b…`; seed `blood-0.0.19-macos-arm64.tar.gz` 121604720 B sha256 `7cbb55da…` |
| Working-tree input digest | 35 files (`locks/`, `provenance/`, `scripts/`, `bootstrap/`, `build.xsh`), `240f78f74df87f777419626b03876a0d3b7a10cb5efbb2f1005e79b07331827a` |
| Bootstrap closure | 6 packages (`std`, `compiler`, `pkg/{binfmt,core,diff,verify}`), 2984 files, digest `ddbc23fddfa7934b2c87725b0547558350e6ee2fb0144792426f086be9ad3823` |

## Commands and results

### Sample v0.0.22 plan and verify

```sh
python3 scripts/refresh.py plan \
  --out receipts/TRF-41/plan-v0.0.22.json \
  --inventory-out receipts/TRF-41/plan-v0.0.22-inventory.tsv \
  --preserved-tag v0.0.19 \
  --preserved-commit 06a10fe07f89afd88bc2e7619cfab16b74f80ce7 \
  --preserved-identity c580e06dc39b6550c04071477f3f0db493c24fd50b55a7bf7194e15fa868c770 \
  --preserved-seed-name blood-0.0.19-macos-arm64.tar.gz \
  --preserved-seed-size 121604720 \
  --preserved-seed-sha256 7cbb55dae59d7224e2d1fb1c6a204a4d360105c258f7a8a0e463637ced922128 \
  --recorded-utc 2026-12-25T22:34:23Z
python3 scripts/refresh.py verify --plan receipts/TRF-41/plan-v0.0.22.json \
  --out receipts/TRF-41/verify-v0.0.22.json --recorded-utc 2026-12-25T22:34:23Z
```

- `refresh-plan`: rc=0, `kind: noop` (candidate commit/tree/tag/seed metadata equal the
  promoted lock pin), diff 0 changed paths, all drift classes 0, notices unchanged.
  Plan [`plan-v0.0.22.json`](plan-v0.0.22.json) sha256
  `e2ebf7735784d5efcd238517036b4e36c484383b42ce4ef54eea01140dd2906e`;
  inventory [`plan-v0.0.22-inventory.tsv`](plan-v0.0.22-inventory.tsv) sha256
  `e32ed26157e5a80e2b955ad2d888adef50cbfa71f844cd3df9b7075fe8c9b32a` (25 bytes, header
  only, 0 entries). Rollback pointer: current v0.0.22 identity `6b2ddd24…` plus preserved
  v0.0.19 identity `c580e06d…`; promotion identity `6b2ddd24…`; five oracle receipts,
  two agreeing frontier runs (`matched_sha256`
  `9d10d1251b76cc6380084729d229206bd52b40ea0508fcd678f25eb420e7896d`, protected 486/486,
  baseline sha256 `cd3f245b37…`, baseline-used/copy digest equal, columns 1-7 digest
  agreement), protected subset 8/8, bootstrap/dev-store/app logs, check and bxsh test
  receipts. Log: [`logs/sample-plan.log`](logs/sample-plan.log).
- `refresh-verify`: rc=0 `PASS`, 16/16 checks, receipt
  [`verify-v0.0.22.json`](verify-v0.0.22.json) sha256
  `f624942ef6a1c9250dd89f01bc2069c7e4afff4a280bd499f9c1220a80b6246d`; promoted entry
  `6b2ddd24…` verified sealed (manifest, stage4, std-store tree digest, identity-record
  hash and committed promotion record bytes) and preserved rollback entry `c580e06d…`
  plus v0.0.19 seed archive verified. Log: [`logs/sample-verify.log`](logs/sample-verify.log).
- `python3 scripts/refresh.py selftest --out receipts/TRF-41/selftest.json`: rc=0,
  **28/28 checks pass** ([`selftest.json`](selftest.json)). Fixture candidate plans
  (synthetic local Git repo and extracted source tree: 13 changed paths, 6 added, 5
  modified, 1 removed, 1 renamed; per-class drift counts; notices change; closure drift)
  agree between Git and source modes and are byte-deterministic; same-pin metadata
  mismatch, missing local source, seed-manifest mismatch, tampered source tree and
  candidate-plan verify all fail closed; fixture dev-store entries accept pristine and
  reject writable, tampered stage4, extra file, tampered std-store, symlink, missing
  identity record, tampered identity record and missing entry; real-root tampered plan
  input/gate/frontier/identity/missing-rollback controls all exit 1.

### Buildlib tasks

```sh
export XDG_CACHE_HOME=<COMMON>/.work/cache TRANSFUSION_CACHE=<COMMON>/.work/cache \
       HOME=<WT>/.work/home TMPDIR=<WT>/.work/tmp BLOOD_COLOR=never
sh bootstrap/buildlib-tasks build.xsh tasks --json
sh bootstrap/buildlib-tasks build.xsh plan refresh-plan --json
sh bootstrap/buildlib-tasks build.xsh run refresh-plan
sh bootstrap/buildlib-tasks build.xsh run refresh-verify
TRANSFUSION_REFRESH_PLAN=.work/tmp/refresh-neg/plan-tampered-input.json \
  TRANSFUSION_REFRESH_VERIFY_OUT=.work/tmp/refresh-neg/task-tampered-verify.json \
  sh bootstrap/buildlib-tasks build.xsh run refresh-verify
TRANSFUSION_REFRESH_PLAN=.work/tmp/refresh-neg-missing.json \
  sh bootstrap/buildlib-tasks build.xsh run refresh-verify
```

- `tasks --json` lists both refresh tasks with effect `write`; `plan refresh-plan --json`
  selects `argv: ["python3","scripts/refresh.py","plan"]`.
- `run refresh-plan`: rc=0, no-op plan written to `.work/refresh/plan.json`
  ([`logs/task-refresh-plan.log`](logs/task-refresh-plan.log)).
- `run refresh-verify`: rc=0 `PASS`, 16/16 checks, `.work/refresh/verify.json` sha256
  `8059a22d9d0cc1ee4252417a888df54135c5d3941f2c9633ec56c9592f30fa16`
  ([`logs/task-refresh-verify.log`](logs/task-refresh-verify.log)).
- Tampered plan through the task: rc=1, `inputs/working-tree` mismatch
  ([`logs/task-refresh-verify-tampered.log`](logs/task-refresh-verify-tampered.log));
  missing plan: rc=1, `plan receipt is missing or a symlink`
  ([`logs/task-refresh-verify-missing.log`](logs/task-refresh-verify-missing.log)).

### Negative controls (end to end)

`sh receipts/TRF-41/controls.sh` rc=0: **8/8 controls exit 1**; sanitized verify receipts
and logs are in [`negative/`](negative/) and [`negative/controls.log`](negative/controls.log).
`controls.sh` is POSIX sh and calls `control-mutations.py` for disposable JSON/source
mutations, so it carries no inline interpreter code.

| Control | Mutation | Observed failure |
| --- | --- | --- |
| `tampered-plan-input` | `plan.inputs.digest` zeroed | `inputs/working-tree` digest mismatch |
| `tampered-plan-gate` | oracle receipt sha256 zeroed in plan | `gates/receipts` record differs (oracles) |
| `tampered-plan-frontier` | `expected_matched_sha256` zeroed | `gates/receipts` record differs (frontier) |
| `tampered-plan-identity` | promotion identity zeroed | identity-record/entry/gates/rollback failures |
| `missing-rollback-entry` | preserved v0.0.19 identity zeroed | `rollback/preserved` entry missing |
| `missing-store-entry` | `--dev-store <empty dir>` | `dev-store/entry` and `rollback/current` missing |
| `tampered-tree-locks` | clone copy with `locks/blood.json` newline appended | `inputs/working-tree` mismatch |
| `tampered-tree-gate` | clone copy with oracle receipt case verdict/pass mutated | `gates/receipts` failure |

The selftest above adds the independent fixture controls (source/Git candidate
differences, no-source fail closed, store tamper/writable/symlink/identity-record and
candidate-plan rejection).

### dev-apps-build HIT `6b2ddd24…` confirmation

`build.xsh` task wiring is an input of the dev-build identity, so the promoted
`6b2ddd24…` identity was confirmed with only the task-wiring `build.xsh` bytes reverted to
the promoted v0.0.22 `build.xsh` (sha256 `8dbba03de4f7529ed4e679b113ae7096639c01343f1f2b7685af5c755115040d`),
then the wired `build.xsh` was restored (sha256
`92fea2d202ab62f12f565a814730b8e2f9add7f2177452337e8c18e42e597545`):

```sh
cp build.xsh <tmp>/build.xsh.wired && git show HEAD:build.xsh > build.xsh
export XDG_CACHE_HOME=<COMMON>/.work/cache TRANSFUSION_CACHE=<COMMON>/.work/cache \
       HOME=<WT>/.work/home TMPDIR=<WT>/.work/tmp BLOOD_COLOR=never
sh scripts/bootstrap-chain.sh dev-apps-build
cp <tmp>/build.xsh.wired build.xsh
```

- Result: rc=0, identity `6b2ddd24…`, `dev-store HIT …/entries/6b2ddd24…`, 27 s,
  `post-build-verify OK`; log [`dev-apps-build-hit.log`](dev-apps-build-hit.log),
  output [`dev-apps-build-hit.out`](dev-apps-build-hit.out). Built `out/xsh` 1233280 B
  sha256 `bec7121f299646f9f7b4312efea891d1e82b481eb311ea3cd529408b3210ec8b` and
  `out/xsht` 1481505 B sha256 `ad3abfa0989ee3a62fdca1b47d58880cf37471ea7fbfa4cdcf6fa3f88e421a86`
  (current main `daf342f6` apps; they differ from the TRF-33 promotion binaries
  `1116cc31…`/`d4dd0727…` because `apps/bxsh` changed in PR #42/#43 after `083608b` —
  not an identity or regression claim). In a linked worktree `bootstrap-macho.sh` needs
  `TRANSFUSION_CACHE` as well as `XDG_CACHE_HOME` pointing at the shared cache (first
  attempt without it hit the store and built both binaries, then failed at the
  `bootstrap-macho.sh` note; rerun with both variables rc=0).
- With the wired `build.xsh`, only the computed identity changes:
  `dev-store-check` reports `REJECTED identity=5e9418e7aad93f581ccfa2e62e9f1ac3c62b936e1dc39af84679fa0d7eeedb1c`
  ([`dev-store-check-wired.log`](dev-store-check-wired.log),
  [`dev-store-check-wired.err`](dev-store-check-wired.err)). The `6b2ddd24…` entry is
  untouched and no full-chain rebuild was run.

## Gates

| Gate | Status | Evidence |
| --- | --- | --- |
| Plan on promoted v0.0.22 state is a clean no-op | PASS | `plan-v0.0.22.json`, `logs/sample-plan.log`, `logs/task-refresh-plan.log` |
| Verify passes on current state | PASS 16/16 | `verify-v0.0.22.json`, `logs/sample-verify.log`, `logs/task-refresh-verify.log` |
| Verify fails closed on tampered copy | PASS 8/8 rc=1 | `negative/*`, `logs/task-refresh-verify-tampered.log`, `selftest.json` |
| Other inputs of `6b2ddd24…` untouched (HIT still works) | PASS | `dev-apps-build-hit.log` rc=0 HIT, post-build verify OK |
| Build.xsh task wiring tested through Buildlib | PASS | `tasks --json`, `run refresh-plan`, `run refresh-verify` |

## Limits, deferrals and gaps

- macOS arm64 only. Linux x86-64/arm64 musl seeds stay deferred and unacquired.
- `refresh-verify` is offline and requires the shared dev store (entry `6b2ddd24…` and
  preserved `c580e06d…`) and the shared seed cache; a missing store/entry/archive fails
  closed. It never reaches the network.
- `refresh-plan` candidate mode requires a local `--candidate-git` clone containing the
  current pin and candidate commits, or an extracted `--candidate-source` tree whose Git
  tree hash matches the supplied tree; a missing local source fails closed. The capped
  GitHub API file list is refused, and no network fetch or tarball extraction is built in.
- Pre-promotion candidate plans are planning receipts; `refresh-verify` rejects
  `kind: candidate`. Post-promotion verification needs a no-op plan regenerated on the
  promoted tree with `--identity-record` and `--preserved-*` flags for the rollback entry.
  Automating that hand-off (and a Blood metadata observation receipt producer) is not
  done here; the `transfusion.refresh.observation/v1` input is accepted but no producer
  exists yet.
- Drift classes are path-based review signals, not semantic ABI/ownership/effect analysis;
  semantic review remains reviewer work.
- **Decision needed on `build.xsh`/dev identity coupling**: task wiring changes the
  identity (`5e9418e7…`). Merging this branch means `apps/build` misses until a new
  identity is sealed by one full-chain run (~16 min; artifacts identical), or a separately
  reviewed change exempts `build.xsh` from the identity inputs (not in this lane:
  `scripts/bootstrap-chain.sh` is immutable). The `6b2ddd24…` entry remains valid for the
  promoted v0.0.22 input set.
- `docs/toolchain.md` still describes `refresh-plan`/`refresh-verify` as unimplemented
  and carries a stale v0.0.19 dev-store digest sentence; left unchanged as out of lane
  scope. `TODO.md`/`docs/roadmap.md` were not edited per brief.
- The old TRF-41 receipt README was renamed to `devbuild-reconfirmation.md` (files kept
  in place); no content of that prior receipt was changed.
- Standards gate (`standards select --base daf342f6`): applied atomic receipt writes,
  explicit symlink/non-writable policies, macOS arm64 host guard, signal-death interrupt
  handling, POSIX `sh` with no inline interpreter code in `controls.sh` (`shellcheck`
  clean). Not adopted in this narrow lane: repository-wide Python annotations/ty/ruff
  (tools absent, Python 3.9 floor), full `design-cli` help examples/version/footer and
  enum-typed JSON wire keys, matching existing `scripts/{frontier,oracle,corpus}.py`
  conventions; no formatters or CI changes were run.
- No PR opened per lane brief.
