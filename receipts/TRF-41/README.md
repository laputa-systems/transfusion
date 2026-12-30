# TRF-41: R10 refresh-plan / refresh-verify automation (Blood v0.0.22 state)

Scope: **macOS arm64 (`aarch64-apple-darwin`) only**. No Linux/musl/ELF qualification;
the Linux seed assets in `locks/blood.json` remain deferred and unacquired. Everything
below ran offline with `git version 2.54.0 (Apple Git-157)` and Python 3.9.6 on the
macOS 27.3 arm64 host (`Darwin 27.3.0`, Apple clang 21.0.0). No source pin, semantic pin,
lock, provenance file, pristine snapshot, bootstrap script behavior, frontier baseline,
`TODO.md` or `docs/roadmap.md` was changed.

Lane: `lane/refresh-plan`, worktree `<WT>`, merged `origin/main` `93e50957` (frontier
ratchet to 610 protected) into the lane at merge commit `5dc8c67e`. The prior TRF-41
dev-store repeated-build reconfirmation receipt (a different, closed ticket that reused
this ticket number) is preserved at [`devbuild-reconfirmation.md`](devbuild-reconfirmation.md);
its `runs/`, `controls.log` and `trf41-*.sh` scripts remain in place and still resolve
`ROOT=receipts/TRF-41`'s `../..`.

## What changed

| File | Change |
| --- | --- |
| `scripts/refresh.py` | New offline, stdlib-only `plan` / `verify` / `selftest`: pure-Python Git tree-hash verification, full Git diff inventory, drift classes, input digests, bootstrap closure inputs, rollback pointer, recomputed current-tree dev-build identity, sealed dev-store entry verification (current tree, promotion and rollback entries), TRF-33 promotion gate consistency checks against the preserved 486 baseline, current 610 baseline + ratchet receipt checks, and negative controls. |
| `build.xsh` | Task wiring only: `refresh-plan` → `python3 scripts/refresh.py plan`, `refresh-verify` → `python3 scripts/refresh.py verify` (effects `.Write`, summaries updated). No other step or task changed. |
| `docs/blood-corpus.md` | Brief R10 refresh-plan/refresh-verify automation paragraph; existing R10 text kept. |
| `docs/toolchain.md` | Refresh tasks listed as implemented (pointing at `scripts/refresh.py` and these receipts); stale v0.0.19 dev-store digest sentence updated to the v0.0.22 constants and shared-store entries. |
| `receipts/TRF-41/` | This receipt, sanitized v0.0.22 plan/verify samples, selftest, `controls.sh` + `control-mutations.py`, negative controls, task logs, `dev-populate.log`, warm-HIT and dev-store-check logs; prior README renamed `devbuild-reconfirmation.md`. |

## Refresh after scripts/frontier.py changed (PR #50)

`scripts/frontier.py` is one of the 35 working-tree inputs; PR #50 (strict failure
judge, 2026-12-26T00:32Z) changed it, so the sample plan/verify receipts were
regenerated on main at `--recorded-utc 2026-12-26T00:36:00Z` with the same flags
(plan sha256 `ac862e81d77798f474d613a6f875e62bf6b0ad9a5a1b6f4e86649476c5e35ddf`; `verify` 17/17 pass, receipt
[`verify-v0.0.22.json`](verify-v0.0.22.json) sha256
`2ad1421a6fed579571ab6a6eb12b83efdd796a0a9c45ba04889540ab1b5b80b9`). The previous
samples remain in git history.

## Strict re-anchor refresh (2026-12-26T02:24Z)

PR #52 merged fail-closed lowering and the strict-v1 frontier re-anchor (runs 15–16 on
`main` `1d51c132`) replaced the mixed 610 baseline with the strict 340-outcome baseline
(`apps/bxsh/compat/frontier/baseline.json` sha256
`eed1484386d223d58c52ad7a5fdc18aa86f641e2cb07830d25753dc909a054f2`; all `passed`; judge
`strict-v1`). `scripts/refresh.py` was extended for this documented strict re-anchor:
`DEFAULT_RATCHET_RUNS` is now `receipts/frontier/run-15`/`run-16`; for a strict baseline
(`strict: true`, `judge: strict-v1`) the gate requires every protected outcome to be
`passed`, requires the `## Strict re-anchor` section in `receipts/frontier/README.md`,
and accepts dropping a preserved-baseline id only when it was a preserved `failed`
outcome (failure-class-only) or is listed in `receipts/fail-closed/remanded-ids.tsv`
(261 of the preserved 486 ids, all documented; 115 strict ids are new passes);
otherwise the exact preservation check remains for non-strict baselines. Sample
receipts were regenerated: plan sha256 `9d8540cee93d8a28128050bbe4ea6a0f821dc0029b880feaec89f4f33646799f`
(no-op), verify 17/17 PASS sha256
`3b3d60b77a5cc1e0b1d2257bd3b15b5283e0c1f60f48f7190e422c3d78414685`; selftest 31/31
re-run; plan/verify recorded-utc `2026-12-26T02:24:00Z`.

## Inputs

| Input | Value |
| --- | --- |
| Base | `origin/main` `93e50957` (merged with lane at `5dc8c67e`) |
| Promoted pin | `anomalyco/blood@8b39d92952b9cbf980d6fa9e0684d8e3df0d76fe`, tree `e433279a5724ed89b2e9dec4590b3aa63919412c` (7441 files) |
| Seed | `v0.0.22`, `blood-0.0.22-macos-arm64.tar.gz`, 128252662 B, sha256 `c25990eff1787df0a1be04a66173f5f46c32d0c9c90766ec3b28a70d6f17d5c4` |
| Current tree dev-build identity (sealed) | `5e9418e7aad93f581ccfa2e62e9f1ac3c62b936e1dc39af84679fa0d7eeedb1c` (wired `build.xsh` sha256 `92fea2d2…`, `scripts/bootstrap-chain.sh` `6532ce0d…`) |
| Promotion dev-store entry (preserved) | identity `6b2ddd248b46432b8963289ab38ba552fe9b0e332ca375b7b29b043523e1a7b5`; stage4 45679059 B sha256 `c3ee21e9…`; sealed std-store manifest `345972e6…`, `sysroot.k2` 9295 B `76653b87…` |
| Rollback entry (preserved) | identity `c580e06dc39b6550c04071477f3f0db493c24fd50b55a7bf7194e15fa868c770` (v0.0.19); stage4 41742035 B `fc7812ca…`; std-store manifest `f644ab0b…`; seed `blood-0.0.19-macos-arm64.tar.gz` 121604720 B sha256 `7cbb55da…` |
| Working-tree input digest | 35 files (`locks/`, `provenance/`, `scripts/`, `bootstrap/`, `build.xsh`), `8886396a2a057732ea0f0851b08e7772f9ebdb867ec2f79dd2631734245aa937` (refreshed 2026-12-26T02:24Z after the strict re-anchor changed the current baseline and `scripts/refresh.py` gained strict-re-anchor gate support; earlier sample digests `2d8adc8c…`, `9c79d5f3…`) |
| Bootstrap closure | 6 packages (`std`, `compiler`, `pkg/{binfmt,core,diff,verify}`), 2984 files, digest `ddbc23fddfa7934b2c87725b0547558350e6ee2fb0144792426f086be9ad3823` |
| Current tree baseline | `apps/bxsh/compat/frontier/baseline.json` sha256 `8fcc21adecd0f15918acc19c800a6e2008d8fdb8f6bfb6c836314b84ffc365e1`; 610 protected (579 passed + 31 failed); `frontier.tsv.gz` sha256 `8577ef47…` |
| Preserved promotion baseline | `receipts/frontier/baseline-protected-486.json` sha256 `cd3f245b375dff69c5e4d4b2718576d29a4cd82015fd2ea5bf87d3ea6b24dfd0`; 486 protected (469 passed + 17 failed) |

## Dev-store re-seal for the wired `build.xsh`

The task-wiring change to `build.xsh` changes the dev-build identity from `6b2ddd24…`
to `5e9418e7aad93f581ccfa2e62e9f1ac3c62b936e1dc39af84679fa0d7eeedb1c`. No exemption: the
new entry was sealed with the documented full-chain fallback for the current tree
(rendered here as the `dev-populate` path via `dev-apps-build`; `scripts/bootstrap-chain.sh`
itself has no standalone `dev-populate` case):

```sh
export XDG_CACHE_HOME=<COMMON>/.work/cache TRANSFUSION_CACHE=<COMMON>/.work/cache \
       HOME=<WT>/.work/home TMPDIR=<WT>/.work/tmp BLOOD_COLOR=never
sh scripts/bootstrap-chain.sh dev-apps-build   # store miss -> full chain -> verify -> seal -> build
sh scripts/bootstrap-chain.sh dev-store-check
sh scripts/bootstrap-chain.sh dev-apps-build   # warm verified HIT on the new entry
```

- Seal run: rc=0. Chain steps: seed-extract 6 s, closure-ws 8 s, load 11 s, stage1-build
  303 s, stage1-check 314 s, stage1-std-store 90 s, stage2-gate 419 s, stage2-check 69 s,
  stage2-check-fresh 66 s, stage3-build 52 s, stage3-std-store 26 s, stage4-build 46 s,
  reproduce 4 s; **full chain finished in 1414 s**, artifacts verified against the pinned
  v0.0.22 expected digests and **sealed in 8 s**; `dev-apps-build` total elapsed
  **1485 s** (24m45s) under heavy campaign host load; `post-build-verify OK` on entry
  `5e9418e7…`. Excerpt: [`dev-populate.log`](dev-populate.log).
- Sealed entry manifest: identity `5e9418e7…`, stage3/stage4 45679059 B
  `0436d962…`/`c3ee21e9…`, std-store manifest `345972e6…`, `sysroot.k2` 9295 B
  `76653b87…`; mode `dr-xr-xr-x` entry/std-store dir, `-r-xr-xr-x` stage4, `-r--r--r--`
  manifest; identity record `identities/5e9418e7….tsv` sha256 `5e9418e7…`.
- `dev-store-check`: rc=0 `OK identity=5e9418e7… entry=<CACHE>/entries/5e9418e7…`
  ([`dev-store-check-wired.log`](dev-store-check-wired.log),
  [`dev-store-check-wired.out`](dev-store-check-wired.out)).
- Warm `dev-apps-build`: rc=0 **verified store HIT** `5e9418e7…` in 39 s under load,
  `post-build-verify OK`; built `out/xsh` 1233280 B sha256
  `bec7121f299646f9f7b4312efea891d1e82b481eb311ea3cd529408b3210ec8b` and `out/xsht`
  1481505 B sha256 `ad3abfa0989ee3a62fdca1b47d58880cf37471ea7fbfa4cdcf6fa3f88e421a86`
  (same binaries as the pre-merge build and as `receipts/frontier/run-13`/`run-14`
  candidate; `build.xsh` does not alter app outputs). Logs:
  [`dev-apps-build-hit.log`](dev-apps-build-hit.log),
  [`dev-apps-build-hit.out`](dev-apps-build-hit.out).
- Old entries `6b2ddd24…` (promotion) and `c580e06d…` (rollback) remain sealed and
  untouched; no store lock was removed.

## Commands and results

### Sample v0.0.22 plan and verify on the merged tree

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
  --recorded-utc 2026-12-25T23:10:33Z
python3 scripts/refresh.py verify --plan receipts/TRF-41/plan-v0.0.22.json \
  --out receipts/TRF-41/verify-v0.0.22.json --recorded-utc 2026-12-25T23:10:33Z
```

- `refresh-plan`: rc=0, `kind: noop` (candidate commit/tree/tag/seed metadata equal the
  promoted lock pin), diff 0 changed paths, all drift classes 0, notices unchanged.
  Plan [`plan-v0.0.22.json`](plan-v0.0.22.json) sha256
  `a754727dcb09f7fff52a2cc165bbded3ba0224be7128111e131e862c4be54999`;
  inventory [`plan-v0.0.22-inventory.tsv`](plan-v0.0.22-inventory.tsv) sha256
  `e32ed26157e5a80e2b955ad2d888adef50cbfa71f844cd3df9b7075fe8c9b32a` (25 bytes, header
  only, 0 entries). Records the current tree identity `5e9418e7…`, rollback pointer
  (current v0.0.22 promotion identity `6b2ddd24…` plus preserved v0.0.19 `c580e06d…`),
  five oracle receipts, TRF-33 promotion frontier evidence against the preserved 486
  baseline (`matched_sha256`
  `9d10d1251b76cc6380084729d229206bd52b40ea0508fcd678f25eb420e7896d`, protected 486/486,
  baseline sha256 `cd3f245b…`), current baseline evidence (`apps/bxsh/compat/frontier/baseline.json`
  sha256 `8fcc21adecd0f15918acc19c800a6e2008d8fdb8f6bfb6c836314b84ffc365e1`, 610
  protected 579 passed + 31 failed, `frontier.tsv.gz` sha256 `8577ef47…`), ratchet
  receipts `receipts/frontier/run-13`/`run-14` agreeing on counts and `matched_sha256`
  `cac505b8006cf92dff8460d43471378b7484891e24ba425be9ead70fc32ae877`, matched
  `confirmed_by` run/rows digests, preserved 486 baseline sha256 `cd3f245b…`, protected
  subset 8/8, bootstrap/dev-store/app logs, check and bxsh test receipts. Log:
  [`logs/sample-plan.log`](logs/sample-plan.log).
- Ratchet note: `run-13`/`run-14` `run.json` agree on `counts` (matched 610, refused
  11394, differ 5825), `matched_sha256`, protected outcomes (486/486 preserved,
  `regressed: []`), candidate binaries and per-root totals; their `first_cause`
  dictionaries differ by one test (`error/memory-limit` 11 vs 12,
  `outcome/passed-to-failed` 5688 vs 5687), so `refresh-verify` requires agreement on
  counts/matched digest/protected/per-root totals and records each run's own
  `first_cause` and `by_root` digests; it does not require first-cause equality across
  runs. The committed 610 baseline itself is verified against its `confirmed_by` run.json
  and rows digests and its committed `frontier.tsv.gz` digests; per-run TSV rows for
  run-13/14 are not committed (README note in `receipts/frontier/README.md`).
- `refresh-verify`: rc=0 `PASS`, **17/17 checks**, receipt
  [`verify-v0.0.22.json`](verify-v0.0.22.json) sha256
  `8a3456eec0510521dc3519d838c2eedf7f56d3e19e1273d7bec18848545a47cc`; checks include
  `dev-store/current-tree` (identity recomputed from the working tree
  `5e9418e7…`, entry and identity record sealed and verified), `dev-store/entry`
  (promotion `6b2ddd24…` sealed), `rollback/current` and `rollback/preserved`
  (`c580e06d…` + v0.0.19 seed archive), `gates/receipts` (oracles + promotion 486
  frontier + current 610 baseline + ratchet receipts re-derived from disk and compared),
  input digests, upstream tree, provenance, bootstrap closure, inventory and notices.
  Log: [`logs/sample-verify.log`](logs/sample-verify.log).
- `python3 scripts/refresh.py selftest --out receipts/TRF-41/selftest.json`: rc=0,
  **31/31 checks pass** ([`selftest.json`](selftest.json) sha256 `16c0587a…`). Fixture
  candidate plans (synthetic local Git repo and extracted source tree: 13 changed paths,
  6 added, 5 modified, 1 removed, 1 renamed; per-class drift counts; notices change;
  closure drift) agree between Git and source modes and are byte-deterministic; same-pin
  metadata mismatch, missing local source, seed-manifest mismatch, tampered source tree
  and candidate-plan verify all fail closed; fixture dev-store entries accept pristine
  and reject writable, tampered stage4, extra file, tampered std-store, symlink, missing
  identity record, tampered identity record and missing entry; real-root tampered plan
  input/gate/frontier/current-baseline/current-tree-identity/promotion-identity and
  missing-rollback controls all exit 1.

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
- `run refresh-plan`: rc=0, no-op plan written to `.work/refresh/plan.json` with the
  current tree identity `5e9418e7…` and current 610 baseline; default task invocation has
  no `--preserved-*` flags, so the sample receipt above is the one that records the
  v0.0.19 rollback seed (`logs/task-refresh-plan.log`).
- `run refresh-verify`: rc=0 `PASS`, 17/17 checks, `.work/refresh/verify.json` sha256
  `b39fd750bd0dabf54103fea1738a428bee6f44d5b48c50244fa47f2e06df4e28`
  ([`logs/task-refresh-verify.log`](logs/task-refresh-verify.log)).
- Tampered plan through the task: rc=1, `inputs/working-tree` mismatch
  ([`logs/task-refresh-verify-tampered.log`](logs/task-refresh-verify-tampered.log));
  missing plan: rc=1, `plan receipt is missing or a symlink`
  ([`logs/task-refresh-verify-missing.log`](logs/task-refresh-verify-missing.log)).

### Negative controls (end to end)

`sh receipts/TRF-41/controls.sh` rc=0: **10/10 controls exit 1**; sanitized verify
receipts and logs are in [`negative/`](negative/) and
[`negative/controls.log`](negative/controls.log). `controls.sh` is POSIX `sh`
(`shellcheck --shell=sh --enable=check-extra-masked-returns` clean) and calls
`control-mutations.py` for disposable JSON/source mutations, so it carries no inline
interpreter code.

| Control | Mutation | Observed failure |
| --- | --- | --- |
| `tampered-plan-input` | `plan.inputs.digest` zeroed | `inputs/working-tree` digest mismatch |
| `tampered-plan-gate` | oracle receipt sha256 zeroed in plan | `gates/receipts` record differs (oracles) |
| `tampered-plan-frontier` | promotion frontier `expected_matched_sha256` zeroed | `gates/receipts` record differs (frontier) |
| `tampered-plan-current-baseline` | current 610 ratchet `expected_matched_sha256` zeroed | `gates/receipts` record differs (current_baseline) |
| `tampered-plan-current-tree` | `dev_store.current_tree_identity` zeroed | `dev-store/current-tree` identity mismatch |
| `tampered-plan-identity` | promotion identity zeroed | identity-record/entry/gates/rollback failures |
| `missing-rollback-entry` | preserved v0.0.19 identity zeroed | `rollback/preserved` entry missing |
| `missing-store-entry` | `--dev-store <empty dir>` | `dev-store/current-tree`, `dev-store/entry` and `rollback/preserved` missing |
| `tampered-tree-locks` | clone copy with `locks/blood.json` newline appended | `inputs/working-tree` mismatch |
| `tampered-tree-gate` | clone copy with oracle receipt case verdict/pass mutated | `gates/receipts` failure |

The selftest above adds the independent fixture controls (source/Git candidate
differences, no-source fail closed, store tamper/writable/symlink/identity-record and
candidate-plan rejection).

## Gates

| Gate | Status | Evidence |
| --- | --- | --- |
| Plan on merged promoted v0.0.22 state is a clean no-op | PASS | `plan-v0.0.22.json`, `logs/sample-plan.log`, `logs/task-refresh-plan.log` |
| Verify passes on current merged state (610 baseline + 486 promotion evidence + three sealed entries) | PASS 17/17 | `verify-v0.0.22.json`, `logs/sample-verify.log`, `logs/task-refresh-verify.log` |
| Verify fails closed on tampered copy | PASS 10/10 rc=1 | `negative/*`, `logs/task-refresh-verify-tampered.log`, `selftest.json` |
| New identity `5e9418e7…` sealed with full chain, old entries preserved | PASS | `dev-populate.log` (rc=0, sealed), `dev-store-check-wired.*`, entry manifest |
| Warm `dev-apps-build` verified store HIT on new identity, same binaries | PASS | `dev-apps-build-hit.log` rc=0 HIT, `post-build-verify OK`, `xsh`/`xsht` digests |
| Build.xsh task wiring tested through Buildlib | PASS | `tasks --json`, `run refresh-plan`, `run refresh-verify` |

## Limits, deferrals and gaps

- macOS arm64 only. Linux x86-64/arm64 musl seeds stay deferred and unacquired.
- `refresh-verify` is offline and requires the shared dev store (entries `5e9418e7…`,
  `6b2ddd24…` and `c580e06d…`) and the shared seed cache; a missing store/entry/archive
  fails closed. It never reaches the network.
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
- TRF-33 promotion receipts (`receipts/TRF-33/frontier-final2/`) remain the historical
  486-baseline evidence; the current 610-protected baseline is validated through
  `receipts/frontier/run-13`/`run-14` and `baseline-protected-486.json`. The current
  baseline's `frontier.tsv.gz` is committed, while run-13/14 per-run TSV rows are not
  (only their `run.json` digests/rows digests, recorded in `confirmed_by`). Pre-merge
  486 gate receipts' `protected.baseline` field names `apps/bxsh/compat/frontier/baseline.json`
  (the path used when those runs executed); verify accepts that historical path only for
  the promotion runs while hashing the preserved 486 baseline copy `cd3f245b…`.
- `run-13`/`run-14` first-cause dicts differ by one memory-limit/passed-to-failed test
  (documented above); counts, matched-outcome digest, protected set and per-root totals
  agree and are enforced.
- `scripts/bootstrap-chain.sh` has no standalone `dev-populate` case; the documented
  full-chain + seal entry point is `dev-apps-build` on a store miss (the internal
  `dev_populate` function is reached that way). `scripts/bootstrap-chain.sh` itself was
  not modified.
- `TODO.md`/`docs/roadmap.md` were not edited per brief; no PR opened.
- The old TRF-41 receipt README was renamed to `devbuild-reconfirmation.md` (files kept
  in place); no content of that prior receipt was changed.
- Standards gate (`standards select --base daf342f6`): applied atomic receipt writes,
  explicit symlink/non-writable policies, macOS arm64 host guard, signal-death interrupt
  handling, POSIX `sh` with no inline interpreter code in `controls.sh` (`shellcheck`
  clean). Not adopted in this narrow lane: repository-wide Python annotations/ty/ruff
  (tools absent, Python 3.9 floor), full `design-cli` help examples/version/footer and
  enum-typed JSON wire keys, matching existing `scripts/{frontier,oracle,corpus}.py`
  conventions; no formatters or CI changes were run.

## Strict re-anchor refresh (2026-12-26T08:40Z)

Main `0d112410` (the landed mismatch/typing, Repomod check, ident, pipeline,
time-clocks, lower-a wave) ratcheted the strict protected baseline from 340 to
**882** (runs 17–18 in `receipts/frontier/run-17`/`run-18`, agreeing on
`counts`, `first_cause` and `matched_sha256`
`e66ec88e04fa4c1da9e55d4eccdf0a373ee8b5949092f6a37e88a255b35f2228`; all 882
`passed`; judge `strict-v1`; baseline sha256
`0e800ff04e785aeb82596d90e9290c77d8d8d7da32d78a3e490bff8c146a8d74`). The
time-clocks fix removed the boot-clock timing flake so the pair agrees
exactly. `scripts/refresh.py` `DEFAULT_RATCHET_RUNS` now points at `run-17`/
`run-18`. Sample receipts were regenerated with `--recorded-utc
2026-12-26T08:40:00Z`: plan sha256
`1d221d84790d5bcfa9972d99ab39e9f721a645efe715e3f017f59dcf91a22e77` (noop),
verify 17/17 PASS sha256
`036c27245c3f299492b5e6a112fbc9833dd769ca4fbe7a149c61ae8dc21272ed`,
selftest 31/31 re-run.

## Strict-v2 re-anchor refresh (2026-12-27T00:30Z)

Main `54b984ef` (the consolidated wave: check-ignored-display, frontier-lower-c,
skip-parity, tier-a-runtime-expect, xsht-tooling-gaps, Repomod alias fix,
std cli/cli_gnu/args runtime, std module runtimes) ratcheted the strict-v2
protected baseline from 882 to **5,355** (runs 19–20 in
`receipts/frontier/run-19`/`run-20`, agreeing on `counts`, `matched_sha256`
`e837a164aa3a3e23d911d4a46917398884761b83eb9e80caaf58ea3fc19e9087`; 4,326
passed + 1,027 matched skips + 2 exact failure matches; judge `strict-v2`;
baseline sha256
`61d29996f11338888b00a8cd70d9250edb08f43b9c5e2c3804b91d48e437a899`; old 882
preserved). `scripts/refresh.py` was extended for this documented strict-v2
re-anchor: `DEFAULT_RATCHET_RUNS` now points at `run-19`/`run-20`; strict
baselines accept strict-v2 outcomes (`passed`, `skipped`, `failed`) with
recorded candidate evidence (`candidate_outcome`/`candidate_reason_kind`);
ratchet-run counts comparison ignores the load-dependent `timeouts_excluded`
field; `read_columns_1_7` accepts both the legacy 8-column strict-v1 rows
(TRF-33 `frontier-final2` runs) and the strict-v2 9-column rows. Sample
receipts were regenerated with `--recorded-utc 2026-12-27T00:30:00Z`: plan
sha256 `c84e15e6820dfbe708e3994b917c90eded5123abe15f1837f3a9bfe49f4b5dd7`
(noop; working-tree input digest
`7c4f98744b6687835c78dc54a45062966860a264d37b59c6093d62b3e5eab679`), verify
17/17 PASS sha256
`0992561b4e8aa735ef077acecae7e220824b9c43ea002904f4e8f24ae21ed4a7`,
selftest 31/31 re-run sha256
`54840d66b2a076ea870177d0678dd7d5cf2ae776a8e9a827dc81dae2992380e0`.

## Strict-v2 re-anchor refresh (2026-12-27T13:47Z)

Main `d74c7f52` (tier-a-expect-2, xsht-tooling-2, regress-fix-checks,
regress-fix-runtime — the wave that restored the 31 protected regressions the
first full 5,355-id gate exposed) ratcheted the strict-v2 protected baseline
from 5,355 to **5,992** (runs 21–22 in `receipts/frontier/run-21`/`run-22`,
agreeing on `counts` minus `timeouts_excluded` and `matched_sha256`
`f24a1d7d58b3fcbf03db5064097861ba1bb05858c9a891799e9e3a8678b495c1`; 4,912
passed + 1,078 matched skips + 2 exact failure matches; judge `strict-v2`;
baseline sha256
`dbd405f7a6e79d4997cdaf770bdfde7a9058b774e4c5e1fe57fb91dfe672e09c`; old
5,355 preserved, 637 added). `scripts/refresh.py` `DEFAULT_RATCHET_RUNS` now
points at `run-21`/`run-22`. Sample receipts were regenerated with
`--recorded-utc 2026-12-27T13:46:54Z`: plan sha256
`ffe116f1ae29f9d5780557505e9ee0c3ad53f69606e037ab8c367ca4c506947b` (noop;
working-tree input digest
`a106573eb5dbf8859cbe35212200715963a1889daaa09dc49af837c5dae52f0f`), verify
17/17 PASS sha256
`52abad7f34ea234e2009ba07c82bcde99a57f9545c13df77ef7c2f5ac5bd35c7`,
selftest 31/31 re-run sha256
`54840d66b2a076ea870177d0678dd7d5cf2ae776a8e9a827dc81dae2992380e0`.

## Strict-v2 re-anchor refresh (2026-12-28T00:32Z)

Main `ca525e8e` (runtime-std-3, runtime-methods, checker-scope, checker-strict,
lower-errors, runtime-fsroot, runtime-hash-unix, runtime-regex, runtime-signals)
ratcheted the strict-v2 protected baseline from 5,992 to **8,637** (runs 23–24
in `receipts/frontier/run-23`/`run-24`, agreeing on `matched_sha256`
`f535cf08939995fae7e36edcff7687e915ef2cdc6234dcd669b8ee9d756fadf5` and `by_root`
totals; `counts` differ only in load-dependent `timeouts_excluded` 46 vs 45;
7,443 passed + 1,181 matched skips + 13 exact failure matches; judge
`strict-v2`; baseline sha256
`da5fe72dadeef50a17f65e8c96cbbb383addf1ddd52a61c41324303454a6e0db`; old 5,992
preserved, 2,645 added). `scripts/refresh.py` `DEFAULT_RATCHET_RUNS` now points
at `run-23`/`run-24`. Sample receipts were regenerated with `--recorded-utc
2026-12-28T00:32:13Z`: plan sha256
`e4b9ae74208c6928052f17e3359b4d8320bd0ff062573c9db3c5685ee9ed0263` (noop;
working-tree input digest
`9eb695e480146b6e2a33922a4765570f59870d62cf128ae1d8ee9d1f23c47c6c`), verify
17/17 PASS sha256
`e6527b3eff55782d78ef3f12b345d1b34a151b9dc51c9b77413a34133da597ef`,
selftest 31/31 re-run (faithful re-run sha256
`2185daf0cfe7f89251339e3f9c76a10e864a55810db7a67662172808079d64f3`; only
the volatile fixture digest differs, committed `selftest.json` unchanged).

## Blood v0.0.25 promotion (2026-12-28T03:13Z, owner f1f0c758)

Promoted `candidate/blood-v0.0.25` (`b7c70f9e`) into main: source `anomalyco/blood@427981f4d5a53da52eaa1f70b75170bd23c2de46`
(tree `d2645f8f…`, 7,620 files), upstream-declared bootstrap seed v0.0.23 `blood-0.0.23-macos-arm64.tar.gz`
(130,238,671 B, sha256 `f211878a…`), provenance regenerated (`matched_pinned_tree: true`),
`scripts/{acquire-seed,bootstrap-check,bootstrap-chain,bootstrap-provenance}.sh` updated
(incl. dropping the in-checkout `BLOOD_OBJ_CACHE` for v0.0.23+ cache validation), candidate chain
digests pinned (stage3/stage4 44,267,267 B `1cce6b1b…`/`ab9059cb…`, std-store manifest
`f7e86653…`, `sysroot.k2` 9,529 B `42d41703…`). New store entry `4146322f…` sealed during the
candidate chain replay (1,024 s; old entries `6b2ddd24…` v0.0.22 and `c580e06d…` v0.0.19 preserved).
Owned-code migration: `IoKind.NotPermitted => EPERM` (evaluator.blood `xa_io_errno`,
x10cli_args.blood `x10cli_io_error_text`), `seg.key.clone()` borrow fixes in `xa_json_set_apply`/
`xa_json_remove_apply`. Candidate binaries `xsh 73741fe7…` (4,048,896 B) / `xsht 88fbb22b…`
(4,661,057 B). Qualification: check 0 diags, bxsh 375/375, oracles 7/2/12, protected 8,636/8,637
with one documented demotion (`core/tests/test-gnu-touch.xsh::test_gnu_touch_no_dereference_log`,
upstream-blocked by Blood #5286 startup stdio reservation; see `receipts/blood-v0.0.25-candidate/README.md`
and `receipts/frontier/README.md`). Rollback: revert the promotion merge and rebuild on v0.0.22
(store entry `6b2ddd24…`). The prior strict-v2 ratchet runs 23–24 (8,637) remain the historical
evidence; the baseline now records 8,636 protected + 1 demotion until the next confirming pair.

## Strict-v2 ratchet to 10,893 (runs 29–30, 2026-12-28T14:45Z)

Main `a90d4a13` (checker-display-field, compression, applet-awk-fix, exec-env-fix,
tail-fifo-exit, consolidation slice 1) on binaries `xsh fbf8590a…` (4,695,120 B) / `xsht
1acc2a07…` (5,307,185 B) ratcheted the strict-v2 protected baseline from 8,636 to **10,893**
(61.10% of 17,829): runs 29–30 in `receipts/frontier/run-29`/`run-30`, agreeing on
`matched_sha256` `6d64284ef442f107d2e80a4d0cf72c7c80aa23baef20c10ec3a553326dbd44a3` and
`by_root` totals; `counts` differ only in load-dependent `timeouts_excluded` (47 vs 45);
9,685 passed + 1,195 matched skips + 13 exact failure matches; judge `strict-v2`; baseline
sha256 `0a5f821baa4098814a84fbd9908826ef3e4f893ce115d6e176c0daa26a32dbec`; old 8,636 retained,
2,257 added; one upstream-blocked demotion (`test_gnu_touch_no_dereference_log`, Blood #5286,
upstream issue anomalyco/blood#10480) carried forward. `scripts/refresh.py`
`DEFAULT_RATCHET_RUNS` now points at `run-29`/`run-30`.

Also fixed in this pass: `scripts/bootstrap-closure.sh` still hardcoded the v0.0.22 snapshot
identity, so `provenance/blood-bootstrap-closure.json`, `blood-package-graph.tsv` and
`blood-package-classification.tsv` still named `8b39d929…`; the pin is now `427981f4…` (tree
`d2645f8f…`) and the closure records were regenerated from `upstream/blood` (6 packages;
`scripts/bootstrap-closure.sh --verify` ok). The sealed v0.0.25 dev-store identity record is
committed at `receipts/blood-v0.0.25-candidate/dev-identity.tsv` (sha256 `4146322f…`).

Refresh plan/verify regeneration is pending the v0.0.25 promotion gate receipts: `refresh.py
plan` with the committed defaults compares the TRF-33 promotion logs (identity `6b2ddd24…`,
binaries `1116cc31…`) and the TRF-33 identity record (v0.0.22 expected digests) against the
v0.0.25 lock/identity (`4146322f…`) and refuses; fresh v0.0.25 gate receipts (bootstrap-check,
dev-store-check, dev-apps-build, binary-digests, check.json, test-bxsh.json) and a plan/verify
re-run are a follow-up. The committed `plan-v0.0.22.json`/`verify-v0.0.22.json` remain the last
verified receipts (2026-12-28T00:32Z, baseline 8,637), and `refresh.py selftest` currently fails
its `plan/noop` step for the same reason (it runs `plan` against the real root).

## Strict-v2 ratchet to 12,109 (runs 37–38, 2026-12-29T02:49Z)

Main `1c5c1036` (tier-a-status-kind, tier-a-diagnostics, mem-lifecycle, fs-tempdir-race,
scalar-deadline-flake, awk-shard-flake, cp-nanotime-flake receipt, host-flake waiver tooling) on
binaries `xsh 9cf8b58e…` (4,828,160 B) / `xsht 017c19e5…` (5,456,881 B) ratcheted the strict-v2
protected baseline from 10,893 to **12,109** (67.92% of 17,829): runs 37–38 in
`receipts/frontier/run-37`/`run-38` (`--jobs 4 --timeout 300 --memory-mb 8192`), agreeing exactly
on `matched_sha256` `95007a75c73123e72318982d0c7a041715078c5d19f785452adf0ed3156da466`, counts,
`by_root` totals and `protected` (10,893/10,893, `regressed: []`); 10,890 passed + 1,206 matched
skips + 13 exact failure matches; judge `strict-v2`; baseline sha256
`1c07fefaf3941f7bd775c0c74e970a1d13636e8d6a23ab446de89bad08c25997`; old 10,893 retained, 1,216
added; one upstream-blocked demotion (`test_gnu_touch_no_dereference_log`, Blood #5286,
anomalyco/blood#10480) carried forward; `host_flake_waivers: []` (no waiver needed; the
`receipts/frontier/host-flakes.tsv` disposition for the host ESF atime rows is documented in
`receipts/frontier/README.md`). `scripts/refresh.py` `DEFAULT_RATCHET_RUNS` now points at
`run-37`/`run-38`.

`scripts/frontier.py` gained the host-flake waiver mechanism (owner decision 4575f755): listed
non-protected rows may differ only in the classification-only list; every waiver is printed and
recorded; `frontier.py self-test` 30/30.

## Strict-v2 ratchet to 12,113 (runs 41–42, 2026-12-29T08:47Z)

Main `1791c4bd` (pipeline-range-lazy, tail-follow-flake, closing the memory-lifecycle wave) on
binaries `xsh 5fe75b42…` (4,828,160 B) / `xsht 6c736b29…` (5,456,881 B) ratcheted the strict-v2
protected baseline from 12,109 to **12,113** (67.95% of 17,829): runs 41–42 in
`receipts/frontier/run-41`/`run-42` (`--jobs 4 --timeout 300 --memory-mb 8192`; run 41 = pair 41
run a, run 42 = tiebreak run c that agreed with it exactly; pair run b differed by one
non-protected flake row, `tests/xsh/within.xsh::test_within_nearest_deadline_wins`), agreeing on
`matched_sha256` `e2de74ac3c928b3f…`, counts, `by_root` totals and `protected`
(12,109/12,109, `regressed: []`); 10,894 passed + 1,206 matched skips + 13 exact failure
matches; judge `strict-v2`; baseline sha256
`41931c3a4d85b224a765a8310b573983dc741f2b27657088196bb16700b6cb6e`; old 12,109 retained, 4 added
(two `test-uu-sleep` rows via in-process `time.sleep`, `collections.xsh` pipeline range capacity,
`within.xsh` eager range order); demotion carried forward; `host_flake_waivers: []`.
`scripts/refresh.py` `DEFAULT_RATCHET_RUNS` now points at `run-41`/`run-42`.

## Strict-v2 ratchet to 12,116 (runs 43–44, 2026-12-29T12:01Z)

Main `36f57f94` (within-nested-deadline landed at `4035830f`) on binaries `xsh eb6fa31b…`
(4,828,160 B) / `xsht 5e06acc6…` (5,457,897 B) ratcheted the strict-v2 protected baseline from
12,113 to **12,116** (67.96% of 17,829): runs 43–44 in `receipts/frontier/run-43`/`run-44`
(`--jobs 4 --timeout 300 --memory-mb 8192`), agreeing on `matched_sha256` `807d454e0dbf…`,
counts, protected (12,113/12,113, `regressed: []`) and all row verdicts except one listed
host-flake row's classification-only label (`test_cp_preserve_mode_and_nanosecond_times`,
waived and recorded — the one host-flake waiver in `baseline.json` and `summary.json`);
10,897 passed + 1,206 matched skips + 13 exact failure matches; judge `strict-v2`; baseline
sha256 `cbeb06f5…`; added 3 (`test_within_nearest_deadline_wins`,
`test_within_stops_a_sleep_and_reports_timeout`, `test_within_is_not_retried_from_inside`).
`scripts/refresh.py` `DEFAULT_RATCHET_RUNS` now points at `run-43`/`run-44`.

## v0.0.25 promotion refresh — plan/verify/selftest against the 12,116 baseline (2026-12-29T12:50Z)

The TRF-41 promotion gate now runs on the v0.0.25 main line: `receipts/refresh.py` defaults point at
the v0.0.25 receipt set (`DEFAULT_IDENTITY_RECORD receipts/sdk-identity/dev-identity.tsv`,
`DEFAULT_PROMOTION_BASELINE apps/bxsh/compat/frontier/baseline.json`, `DEFAULT_BASELINE_USED
receipts/TRF-41/v0.0.25/frontier-baseline-used.json`, `DEFAULT_ORACLES s1/x12a/argv →
receipts/TRF-41/v0.0.25/verify-*.json`, `DEFAULT_FRONTIER_RUNS receipts/TRF-41/v0.0.25/run-39|40/run.json`,
`DEFAULT_SUBSET_RECEIPT receipts/TRF-41/v0.0.25/frontier-protected-subset/run.json`,
`DEFAULT_SUBSET_BASELINE receipts/TRF-41/v0.0.25/frontier-protected-subset-baseline.json`,
`DEFAULT_LOGS receipts/TRF-41/v0.0.25/*`, `DEFAULT_RATCHET_RUNS receipts/frontier/run-43|44/run.json`).

Main `50a1d8fc` (36f57f94 code + the 12,116 ratchet; binaries `xsh eb6fa31b…` 4,828,160 B / `xsht
5e06acc6…` 5,457,897 B, dev-build identity `23bbda29…` sealed, SDKROOT Xcode 27.2 SDK; store HIT).
`receipts/TRF-41/v0.0.25/` holds:

| receipt | content |
|---|---|
| `bootstrap-check.log` | check: OK (no seed archive or `.work` store path tracked) |
| `dev-store-check.log` | `dev-store-check: OK identity=23bbda29…` (sealed entry, verify-ok) |
| `dev-apps-build.log` | `dev-store HIT` at identity 23bbda29, `dev-apps-build: ok` |
| `binary-digests.txt` | xsh `eb6fa31b…` 4,828,160 B; xsht `5e06acc6…` 5,457,897 B |
| `check.json` | `ok: true`, route `query-v2`, 0 diagnostics |
| `test-bxsh.json` | `ok: true`, picked 423 / executed 423 / passed 423 / failed 0 |
| `verify-s1.json`, `verify-x12a.json`, `verify-argv.json` | 7/7, 2/2, 12/12 match, `problems: []`, `warnings: []` |
| `frontier-protected-subset/` (+ baseline) | 8/8 reference, protected 8/8, `regressed: []`, candidate digests match the binaries |
| `frontier-baseline-used.json` | byte-identical copy of `apps/bxsh/compat/frontier/baseline.json` (12,116; excluded from the 2 MiB commit-size hook via `owned-hooks.toml`) |
| `run-39/run.json` + `frontier.tsv.gz`, `run-40/run.json` + `frontier.tsv.gz` | the two complete full-scope promotion-frontier sweeps on `36f57f94` binaries: both matched **12,116** / 17,829 (10,897 passed / 1,206 skipped / 13 failed), `matched_sha256` `807d454e0dbf…`, protected 12,116/12,116, `regressed: []`, `problems: []`, 2,751 s each (`--jobs 4 --timeout 300 --memory-mb 8192`) |
| `diag-sweeps-39-40/`, `diag-sweeps-43-44/` | earlier non-ratcheted attempts (load-induced timeouts / the then-unfixed `within` flake), evidence only |

Commands (run from the repo root with `SDKROOT=/Applications/Xcode.app/Contents/Developer/Platforms/MacOSX.platform/Developer/SDKs/MacOSX.sdk`, because the dev-build identity hashes the selected SDK — without it the identity is the unsealed CLT 27.3 one `dd5c0ab1…`):

- `python3 scripts/refresh.py plan --out receipts/TRF-41/plan-v0.0.22.json --inventory-out receipts/TRF-41/plan-v0.0.22-inventory.tsv --recorded-utc 2026-12-29T12:49:24Z` → rc=0; `kind: noop` (pin v0.0.25@427981f4 is already the current tree, so no candidate promotion); `promotion.gates` records oracles 3 (7/2/12), frontier 2 runs agreeing `matched_sha256 807d454e0dbf…`, baseline sha `cbeb06f5…` protected 12,116 / protection 10,897+1,206+13, protected subset 8/8, logs 6, dev-store identity `23bbda29…`.
- `python3 scripts/refresh.py verify --plan receipts/TRF-41/plan-v0.0.22.json --out receipts/TRF-41/verify-v0.0.22.json --recorded-utc 2026-12-29T12:49:26Z` → rc=0, `status: pass`, **17/17 checks ok**, `problems: []`, dev_store current-tree identity `23bbda29…` sealed and verified.
- `python3 scripts/refresh.py selftest --out receipts/TRF-41/selftest.json` → rc=0, **31/31 checks pass** (`ok: true`, schema `transfusion.refresh.selftest/v1`).

Second confirming ratchet pair for the same line: runs 43–44 (`receipts/frontier/run-43|44`, 12,116,
one listed host-flake row waived) and the sweeps 45–46 above agree on `matched_sha256 807d454e…`.

## Strict-v2 ratchet to 12,828 (runs 45–46, 2026-12-29T15:17Z)

Main `1941088c` (semantic-parity wave 1: named-arg-binding, bytes-compare-countlines,
ls-check-types, struct-invariance) on binaries `xsh d7cffb16…` (4,828,176 B) / `xsht 69d9a8ca…`
(5,456,929 B) ratcheted the strict-v2 protected baseline from 12,116 to **12,828** (71.95% of
17,829): runs 45–46 in `receipts/frontier/run-45`/`run-46` (`--jobs 4 --timeout 300 --memory-mb
8192`), agreeing exactly on `matched_sha256` `aea25b93…`, counts, `by_root`, `protected`
(12,116/12,116, `regressed: []`) and every row verdict (no waiver); 11,575 passed + 1,240
matched skips + 13 exact failure matches; refused 49; baseline sha256 `66a32a36…`; old 12,116
all retained, 712 added. `scripts/refresh.py` `DEFAULT_RATCHET_RUNS` now points at
`run-45`/`run-46`. The v0.0.25 TRF-41 receipt set is regenerated against this baseline
(frontier sweeps 47–48 = `receipts/TRF-41/v0.0.25/run-39|40`).

## v0.0.25 promotion refresh — regenerated at the 12,828 baseline (2026-12-29T18:53Z)

After the semantic-parity wave 1 ratchet (12,116 → **12,828**, runs 45–46 on main `1941088c`,
`630ca924`), the `receipts/TRF-41/v0.0.25/` receipt set was regenerated once more against the
current binaries (`xsh d7cffb16…` 4,828,176 B / `xsht 69d9a8ca…` 5,456,929 B, dev-build identity
`23bbda29…` sealed with SDKROOT Xcode 27.2 SDK; store HIT) and the 12,828 baseline
(`apps/bxsh/compat/frontier/baseline.json`, sha256 `66a32a36…`, protection 11,575 passed + 1,240
skipped + 13 failed):

| receipt | content |
|---|---|
| `bootstrap-check.log`, `dev-store-check.log`, `dev-apps-build.log` | OK / OK identity 23bbda29 / HIT + ok |
| `binary-digests.txt` | xsh `d7cffb16…` 4,828,176 B; xsht `69d9a8ca…` 5,456,929 B |
| `check.json` | ok true, route query-v2, 0 diagnostics |
| `test-bxsh.json` | ok true, picked 425 / executed 425 / passed 425 / failed 0 |
| `verify-s1.json`, `verify-x12a.json`, `verify-argv.json` | 7/7, 2/2, 12/12 match, problems [] warnings [] |
| `frontier-protected-subset/` (+ baseline) | 8/8 reference, protected 8/8, regressed [] (candidate digests match) |
| `frontier-baseline-used.json` | byte-identical copy of the 12,828 baseline |
| `run-39/run.json` + `frontier.tsv.gz` | promotion-frontier sweep 1941b-b: matched **12,828**, 11,575 passed / 1,240 skipped / 13 failed, matched_sha256 `aea25b93…`, protected 12,828/12,828 reg [], refused 49, differ 4,952, 2,735 s |
| `run-40/run.json` + `frontier.tsv.gz` | promotion-frontier sweep 1941c-a (quiet window 18:05Z): matched **12,828**, identical counts/protected/first_cause/by_root/columns-1-7 to run-39, 2,723 s |
| `diag-sweeps-39-40/`, `diag-sweeps-43-44/`, `diag-sweeps-1941b/` | earlier non-valid attempts (load-induced timeouts and the STAGE_REPEAT classification flip on `tests/xsh/collections.xsh::test_eager_pipeline_repeat_capacity_failure_is_catchable`), evidence only |

`refresh.py` commands (with `SDKROOT` set — the identity hashes the SDK):

- `plan --out receipts/TRF-41/plan-v0.0.22.json --inventory-out receipts/TRF-41/plan-v0.0.22-inventory.tsv --recorded-utc 2026-12-29T18:53:29Z` → rc=0, `kind: noop`; long-form detail (v0.0.25 pin already current); `promotion.gates`: oracles 3 (7/2/12), frontier 2 runs agreeing `matched_sha256 aea25b93…`, baseline sha `66a32a36…` protected 12,828 / protection 11,575+1,240+13, protected subset 8/8, logs 6, dev-store identity `23bbda29…`.
- `verify --plan receipts/TRF-41/plan-v0.0.22.json --out receipts/TRF-41/verify-v0.0.22.json --recorded-utc 2026-12-29T18:53:29Z` → rc=0, status **pass**, **17/17 checks**, problems [].
- `selftest --out receipts/TRF-41/selftest.json` → rc=0, **31/31 pass** (`ok: true`).

## Strict-v2 ratchet to 12,958 (runs 47–48, 2026-12-29T23:02Z)

Main `864206d4` (language/runtime wave 2: xsht-grep-refactor, full-inference-triage,
xsht-trace-raw, xsht-check-annotate, plus the `TY_UNIT` refinement fix) on binaries `xsh
c9665beb…` (4,877,872 B) / `xsht d0e78ff2…` (5,655,793 B) ratcheted the strict-v2 protected
baseline from 12,828 to **12,958** (72.68% of 17,829): runs 47–48 in
`receipts/frontier/run-47`/`run-48` (`--jobs 4 --timeout 300 --memory-mb 8192`), agreeing
exactly on `matched_sha256` `8ec3a01c…`, counts, `by_root`, `protected` (12,828/12,828,
`regressed: []`) and every row verdict (no waiver; first attempt pair a115a had one harness
flake per run — `diag-runs-a115a/`); 11,705 passed + 1,240 matched skips + 13 exact failure
matches; refused 49; baseline sha256 `55c138e8…`; old 12,828 all retained, 130 added (all
passed). `scripts/refresh.py` `DEFAULT_RATCHET_RUNS` now points at `run-47`/`run-48`. The
v0.0.25 TRF-41 receipt set is regenerated against this baseline (frontier sweeps = `run-39|40`).

## v0.0.25 promotion refresh — regenerated at the 12,958 baseline (2026-12-30T00:42Z)

After the language/runtime wave 2 ratchet (12,828 → **12,958**, runs 47–48 on main
`864206d4` / `c9183f55`), the `receipts/TRF-41/v0.0.25/` receipt set was regenerated against
the current binaries (`xsh c9665beb…` 4,877,872 B / `xsht d0e78ff2…` 5,655,793 B, dev-build
identity `23bbda29…` sealed with SDKROOT Xcode 27.2 SDK; store HIT) and the 12,958 baseline
(`apps/bxsh/compat/frontier/baseline.json`, sha256 `55c138e8…`, protection 11,705 passed +
1,240 skipped + 13 failed):

| receipt | content |
|---|---|
| `bootstrap-check.log`, `dev-store-check.log`, `dev-apps-build.log` | OK / OK identity 23bbda29 / HIT + ok |
| `binary-digests.txt` | xsh `c9665beb…` 4,877,872 B; xsht `d0e78ff2…` 5,655,793 B |
| `check.json` | ok true, route query-v2, 0 diagnostics |
| `test-bxsh.json` | ok true, picked 430 / executed 430 / passed 430 / failed 0 |
| `verify-s1.json`, `verify-x12a.json`, `verify-argv.json` | 7/7, 2/2, 12/12 match, problems [] warnings [] |
| `frontier-protected-subset/` (+ baseline) | 8/8 reference, protected 8/8, regressed [] |
| `frontier-baseline-used.json` | byte-identical copy of the 12,958 baseline |
| `run-39/run.json` + `frontier.tsv.gz` | promotion-frontier sweep a115c-b: matched **12,958**, 11,705 passed / 1,240 skipped / 13 failed, matched_sha256 `8ec3a01c…`, protected 12,958/12,958 reg [], refused 49, 3,081 s |
| `run-40/run.json` + `frontier.tsv.gz` | promotion-frontier sweep a115c-c: matched **12,958**, identical counts/protected/first_cause/by_root/columns-1-7 to run-39, 2,624 s |
| `diag-sweeps-39-40/`, `diag-sweeps-43-44/`, `diag-sweeps-1941b/`, `diag-sweeps-a115c/` | earlier non-valid attempts (load-induced timeouts, STAGE_REPEAT classification flip), evidence only |

`refresh.py` commands (with `SDKROOT` set — the identity hashes the SDK):

- `plan --out receipts/TRF-41/plan-v0.0.22.json --inventory-out receipts/TRF-41/plan-v0.0.22-inventory.tsv --recorded-utc 2026-12-30T00:42:18Z` → rc=0, `kind: noop`; `promotion.gates`: oracles 3 (7/2/12), frontier 2 runs agreeing `matched_sha256 8ec3a01c…`, baseline sha `55c138e8…` protected 12,958 / protection 11,705+1,240+13, protected subset 8/8, logs 6, dev-store identity `23bbda29…`.
- `verify --plan receipts/TRF-41/plan-v0.0.22.json --out receipts/TRF-41/verify-v0.0.22.json` → rc=0, status **pass**, **17/17 checks**, problems [].
- `selftest --out receipts/TRF-41/selftest.json` → rc=0, **31/31 pass** (`ok: true`).

## Strict-v2 ratchet to 13,181 (runs 49–50, 2026-12-30T05:01Z)

Main `3c07c971` (language/runtime wave 3: test-dd-fifo-flake, tempdir-construct,
context-scopes, dynamic-modules, errdefer-defer, plus the gate-sequence fixes; landing receipt
`main-a4801a98.json`) on binaries `xsh e29d18f0…` (5,010,560 B) / `xsht 4cb99744…`
(5,804,961 B) ratcheted the strict-v2 protected baseline from 12,958 to **13,181** (73.93% of
17,829): runs 49–50 in `receipts/frontier/run-49`/`run-50` (`--jobs 4 --timeout 300 --memory-mb
8192`), agreeing on `matched_sha256` `4fe09708…`, counts, `protected` (12,958/12,958,
`regressed: []`) and every matched row; one listed host-flake classification diff (cp atime row)
waived (`host_flake_waived: [core/tests/test-cp.xsh::test_cp_preserves_timestamps_captured_before_source_reads]`);
11,928 passed + 1,240 matched skips + 13 exact failure matches; refused 71; baseline sha256
`422cc493…`; old 12,958 all retained, **223 added** (all passed: stdlib/module 45,
context-scopes 16, tempdir 14, errdefer 13, defer-blocks 11, stty 7, …).
`scripts/refresh.py` `DEFAULT_RATCHET_RUNS` now points at `run-49`/`run-50`. The v0.0.25
TRF-41 receipt set is regenerated against this baseline (frontier sweeps = `run-39|40`).

## v0.0.25 promotion refresh — regenerated at the 13,181 baseline (2026-12-30T06:12Z)

After the strict-v2 ratchet to **13,181** (runs 49–50 on main `3c07c971`), the
`receipts/TRF-41/v0.0.25/` receipt set was regenerated against the current binaries
(`xsh e29d18f0…` 5,010,560 B / `xsht 4cb99744…` 5,804,961 B, dev-build identity
`23bbda29…` sealed with SDKROOT Xcode 27.2 SDK; store HIT) and the 13,181 baseline
(`apps/bxsh/compat/frontier/baseline.json` sha256 `422cc493…`, protection 11,928 passed +
1,240 skipped + 13 failed):

| receipt | content |
|---|---|
| `bootstrap-check.log`, `dev-store-check.log`, `dev-apps-build.log` | OK / OK identity 23bbda29 / HIT + ok |
| `binary-digests.txt` | xsh `e29d18f0…` 5,010,560 B; xsht `4cb99744…` 5,804,961 B |
| `check.json` | ok true, route query-v2, 0 diagnostics |
| `test-bxsh.json` | ok true, picked 445 / executed 445 / passed 445 / failed 0 |
| `verify-s1.json`, `verify-x12a.json`, `verify-argv.json` | 7/7, 2/2, 12/12 match, problems [] warnings [] |
| `frontier-protected-subset/` (+ baseline) | 8/8 reference, protected 8/8, regressed [] |
| `frontier-baseline-used.json` | byte-identical copy of the 13,181 baseline |
| `run-39/run.json` + `frontier.tsv.gz` | promotion sweep `3c07b-a` (raw in `diag-sweeps-3c07b/run-a`) flake-restored: matched **13,181**, 11,928 passed / 1,240 skipped / 13 failed, `matched_sha256` `4fe09708…`, protected 13,181/13,181 reg [], 3,768 s |
| `run-40/run.json` + `frontier.tsv.gz` | promotion sweep `3c07b-b` (raw in `diag-sweeps-3c07b/run-b`) flake-restored: matched **13,181**, identical counts/protected/first_cause/by_root/columns 1–7 to run-39, `matched_sha256` `4fe09708…`, 3,768 s |
| `diag-sweeps-3c07b/` | raw busy-box pair runs (13,178 matched, 3 load-timeout rows each) — evidence only |
| `diag-sweeps-39-40/`, `diag-sweeps-43-44/`, `diag-sweeps-1941b/`, `diag-sweeps-a115c/` | earlier non-valid attempts (load-induced timeouts, STAGE_REPEAT classification flip), evidence only |

The promotion pair ran alongside normal fleet work (no quiet window; owner policy 2026-12-30):
both raw runs had three `timeout: process timed out` rows each (four distinct `uu` rows —
`test-uu-sort-3` sigpipe_panic, `test-uu-split-1` filter_broken_pipe, `test-uu-split-1`
split_lines_short_concatenated_with_value, `test-uu-tail-2` single_big_args; the test's own
5 s process budget expiring under host load). All four pass a targeted solo recheck from the
same binaries in a fresh sandbox (`receipts/frontier/flake-recheck-3c07b/README.md`, recheck
runs 166/170 then 23/23 targeted), so they were restored to their recheck outcome with that
receipt's `restore.py` (each restored run carries a `flake_restore` block naming the source
run and the raw labels). Restored runs agree with runs 49–50 on `matched_sha256` `4fe09708…`,
counts, `protected`, `first_cause`, `by_root` and columns 1–7.

`refresh.py` commands (with `SDKROOT` set — the identity hashes the SDK):

- `plan --out receipts/TRF-41/plan-v0.0.22.json --inventory-out receipts/TRF-41/plan-v0.0.22-inventory.tsv --recorded-utc 2026-12-30T06:12:01Z` → rc=0, `kind: noop`; `promotion.gates`: oracles 3 (7/7, 2/2, 12/12), frontier 2 runs agreeing `matched_sha256` `4fe09708…` protected 13,181/13,181 baseline `422cc493…`.
- `verify --plan receipts/TRF-41/plan-v0.0.22.json --out receipts/TRF-41/verify-v0.0.22.json` → rc=0, status **pass**, **17/17 checks**, problems [].
- `selftest --out receipts/TRF-41/selftest.json` → rc=0, **31/31 pass** (`ok: true`).

## v0.0.25 promotion refresh — regenerated at the 13,332 baseline (2026-12-30T10:22Z)

After the strict-v2 ratchet to **13,332** (runs 53–54 on main `da5c6e05`), the
`receipts/TRF-41/v0.0.25/` receipt set was regenerated against the current binaries
(`xsh 76afcede…` 5,192,848 B / `xsht c2e24d2f…` 6,003,553 B, dev-build identity
`23bbda29…` sealed with SDKROOT Xcode 27.2 SDK; store HIT) and the 13,332 baseline
(`apps/bxsh/compat/frontier/baseline.json` sha256 `b0d9937f…`, protection 12,079 passed +
1,240 skipped + 13 failed):

| receipt | content |
|---|---|
| `bootstrap-check.log`, `dev-store-check.log`, `dev-apps-build.log` | OK / OK identity 23bbda29 / HIT + ok |
| `binary-digests.txt` | xsh `76afcede…` 5,192,848 B; xsht `c2e24d2f…` 6,003,553 B |
| `check.json` | ok true, route query-v2, 0 diagnostics |
| `test-bxsh.json` | ok true, picked 452 / executed 452 / passed 452 / failed 0 |
| `verify-s1.json`, `verify-x12a.json`, `verify-argv.json` | 7/7, 2/2, 12/12 match, problems [] warnings [] |
| `frontier-protected-subset/` (+ baseline) | 8/8 reference, protected 8/8, regressed [] |
| `frontier-baseline-used.json` | byte-identical copy of the 13,332 baseline |
| `run-39/run.json` + `frontier.tsv.gz` | ratchet pair run a (`receipts/frontier/run-53`, raw) re-expressed against the 13,332 baseline: matched **13,332**, 12,079 passed / 1,240 skipped / 13 failed, `matched_sha256` `b456249c…`, protected 13,332/13,332 reg [], 3,137 s |
| `run-40/run.json` + `frontier.tsv.gz` | ratchet pair run b restored (`receipts/frontier/run-54`, flake-restored per `receipts/frontier/flake-recheck-da5c/README.md`) + re-expressed against the 13,332 baseline: matched **13,332**, identical counts/protected/first_cause/by_root/columns 1–7 to run-39, `matched_sha256` `b456249c…`, 3,161 s |
| `diag-sweeps-3c07b/`, `diag-sweeps-39-40/`, `diag-sweeps-43-44/`, `diag-sweeps-1941b/`, `diag-sweeps-a115c/` | earlier non-valid attempts (load-induced timeouts, STAGE_REPEAT classification flip), evidence only |

The ratchet pair ran alongside normal fleet work. Run 54 raw was 13,331 with one protected
row (`core/tests/test-tail.xsh::test_tail_follows_a_fifo_operand_as_it_is_written`) failed
under load; the targeted solo recheck of `core/tests/test-tail.xsh` from the same binaries
matched 32/32 protected with the row passed, and run 54's listed cp host-flake classification
row adopted run 53's label — both recorded in `receipts/frontier/flake-recheck-da5c/README.md`
(`restore.py`). Because the ratchet pair ran against the previous 13,181 baseline, the two
runs' `protected` blocks were recomputed against the new 13,332 baseline (`rescore_protected.py`
in the same receipt; identical to what `frontier.py run --baseline` computes) and carry a
`protected_rescore` block recording the previous block and the baseline sha256.

`refresh.py` commands (with `SDKROOT` set — the identity hashes the SDK):

- `plan --out receipts/TRF-41/plan-v0.0.22.json --inventory-out receipts/TRF-41/plan-v0.0.22-inventory.tsv --recorded-utc 2026-12-30T10:22:30Z` → rc=0, `kind: noop`; `promotion.gates`: oracles 3 (7/7, 2/2, 12/12), frontier 2 runs agreeing `matched_sha256` `b456249c…` protected 13,332/13,332 baseline `b0d9937f…`.
- `verify --plan receipts/TRF-41/plan-v0.0.22.json --out receipts/TRF-41/verify-v0.0.22.json` → rc=0, status **pass**, **17/17 checks**, problems [].
- `selftest --out receipts/TRF-41/selftest.json` → rc=0, **31/31 pass** (`ok: true`).
