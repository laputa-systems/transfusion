# XSH fleet surface audit (bxsh lane, fleet-surface-audit)

Scope: **macOS arm64 only** (`aarch64-apple-darwin`). Linux/musl/ELF results
are not claimed. Bounded research campaign: static surface extraction through
BXSH's frontend/checker/typed IR, runtime API frequency through the pinned Rust
XSH reference tracer, tier classification A/B/C/D, a BXSH qualification metric
on the strict protected baseline, and amplification-blocker findings. No
roadmap/TODO/pin changes and no fleet repository modifications were made.

> **Cross-check warning (lane `fleet-audit-rust`).** The BXSH static scan and
> the BXSH-derived tier/qualified-fraction numbers retained below are now a
> **cross-check only**. They are selection-biased: the Rust frontend accepts
> 1,393 of the 2,367 files BXSH refused to check or lower (58.85%), while 40 of
> 1,179 matched BXSH-accepted files fail Rust check. See [Rust-authoritative
> re-run](#rust-authoritative-re-run-lane-fleet-audit-rust) and
> [`results-rust/`](results-rust/). Authoritative usage tiers await `xsht
> surface`.

## Rust-authoritative re-run (lane fleet-audit-rust)

Branch `lane/fleet-audit-rust`, base `origin/main` `7bea17a7`. This re-run
establishes the Rust XSH frontend as the authoritative static extractor for the
pinned fleet and records everything the current prebuilt binary can produce;
no XSH repository edits, fleet repository modifications, roadmap/TODO/pin
edits or PR were made.

### XSH captain decision (request 9674b09c, reply 2026-12-26T16:52Z)

The XSH captain (`b559b4e3-c7e3-41e3-811a-cc742703cd93`) accepted the requested
extractor shape and permanent placement:

- **Permanent home:** `xsht surface` (Rust command) in the XSH repository, with
  the pinned fleet manifest + recipe under `tools/fleet-audit/`
  (`fleet-manifest.json` with 25 repos + SHAs + roles, README/recipe) and a
  short `docs/fleet-surface-audit.md` pointing at them. The XSH copy is the
  reproducible reference; Transfusion/lab keeps the BXSH cross-check and
  qualified-fraction measurement. The manifest hardware/pins may be shared.
- **Command:** `xsht surface --format jsonl <file>...` emits one JSON object per
  file in argument order on stdout, exit 0 when all rows are emitted (non-zero
  only on tool failure), plus `--root DIR` and `--manifest FILE`; row keys:
  `file`, `repo`, `status` (`ok`/`parse_error`/`check_error`), `diagnostics`
  (stable code strings + severity), `imports` (direct loader-resolved
  repo-relative paths), `deps` (transitive closure), `api` (canonical ids with
  kind and optional count), `language` (construct ids), `effects` (capability
  families), `type_forms`.
- **Canonical namespace:** `xsht api summary --format jsonl` ids —
  `module.<module>.<function>`, `module.<module>`, `method.<Receiver>.<method>`,
  `record.<Name>`, `enum.<Name>`, `error.<Name>`, `language.<group>.<item>`.
  The built binary emits group-qualified language ids (`language.core.assert`,
  `language.effect.fs`); the old pinned `api-items.tsv` used bare
  `language.<item>`.
- **Status semantics:** mirror `xsht check --format json`; parse/load failures
  → `parse_error`, type/check/lowering failures → `check_error`, clean → `ok`;
  the same diagnostic code strings (`parse.*`, `check.*`, `lex.*`, ...). Exact
  field details will be documented in `xsht surface --help` and
  `tools/fleet-audit/README`.
- **Timing:** `xsht surface` was not on a branch yet; the captain was finishing
  an XLD-blocking runtime fix and `xsht surface` is the next PR. The fallback
  was approved; the captain will message the branch/PR head and built binary
  path when it exists.

Open state at this lane's run: the local XSH checkout is `master`
`96ab6516f87a40bd270b0a628098ff9135f590c6` (read-only, unmodified), but the
prebuilt `<XSH>/target/release/xsht` (SHA-256
`198f731943fb1d02f4f4a5db8242941b9cf61d6b21bff6f5c11817b6ce962e5e`, mtime
2026-12-24 21:55) predates that master: `xsht surface --help` and
`xsht help module-graph` both exit 2 (`unknown command` / `unknown command or
help topic`), `xsht -V` reports only `xsht 0.0.1`, and its `api summary`
reports 556 module functions / 286 methods versus master-reported 570 / 299
(it lacks the Path byte spelling and `bytes.read_le` family reported by the
XSH captain at `2be6974b1`). A refreshed binary with `xsht surface` is required
for the authoritative usage extraction.

### Pinned manifest and driver

- [`fleet-manifest.json`](fleet-manifest.json) (schema
  `bxsh-fleet-surface/fleet-manifest/v1`): 25 repositories, 24 fleet
  repositories with 3,547 `.xsh` files, exact revisions/trees/roles/origins and
  `$HOME`-relative path placeholders; `xsh` is listed with role `reference`
  (3,931 files) and excluded from the fleet total. The driver verifies every
  pin again at run time and records observed revisions, current HEAD, snapshot
  digests and `pin_match` in `results-rust/rust-staged-repos.tsv` (no host
  paths).
- [`rust_surface_inventory.py`](rust_surface_inventory.py): configurable
  `--xsht` binary and `--mode auto|surface|fallback`. It stages pinned
  snapshots read-only into disposable scratch using the same `git archive` /
  worktree snapshot helpers as `static_inventory.py`, probes `xsht surface
  --format jsonl`, and runs the surface extractor per repository when
  available. In fallback mode it runs one `xsht check --format json <file>` per
  staged file (entry-level diagnostic codes, including diagnostics from
  loaded imports, matching `reference_fallback.py` semantics) plus `xsht api
  summary --format jsonl` and per-item `xsht api` queries as the Rust API
  inventory. In surface mode it writes normalized
  `rust-surface-files.jsonl.gz` and aggregates `rust-api-usage.tsv`,
  `rust-module-usage.tsv`, `rust-constructs.tsv`, `rust-effects.tsv`,
  `rust-type-forms.tsv`, `rust-imports.tsv`, `rust-dependencies.tsv.gz`,
  `rust-dependency-files.tsv` and `rust-dependency-summary.json`. In fallback
  mode those surface fields are explicitly listed under `extractor.awaiting`
  in `rust-summary.json`.
- [`rust_tier_preview.py`](rust_tier_preview.py): provisional tier preview under
  `results-rust/provisional-tier-preview/`; usage is inherited from the BXSH
  scan and it is **not Rust-authoritative** (see below).

### Commands run (sanitized)

Run from `<WT>`; the Rust extractor ran with
`PATH=/usr/bin:/bin:/usr/sbin:/sbin`, `HOME=<scratch>/home`,
`TMPDIR=<scratch>/tmp`, `LC_ALL=C.UTF-8`, `NO_COLOR=1` (offline, no network):

```sh
# 1. Rust-authoritative fallback extraction (auto-detects surface, falls back)
python3 apps/bxsh/compat/fleet-audit/rust_surface_inventory.py \
  --manifest apps/bxsh/compat/fleet-audit/fleet-manifest.json \
  --xsht <XSH>/target/release/xsht --mode auto \
  --scratch .work/tmp/fleet-audit-rust \
  --out apps/bxsh/compat/fleet-audit/results-rust \
  --workers 8 --timeout 60

# 2. Provisional tier preview (explicitly non-authoritative usage)
python3 apps/bxsh/compat/fleet-audit/rust_tier_preview.py \
  --rust-results apps/bxsh/compat/fleet-audit/results-rust \
  --bxsh-results apps/bxsh/compat/fleet-audit/results \
  --xsh-source <MAIN>/.work/xsh-ref

# 3. Negative control: --mode surface must fail when the binary lacks surface
python3 apps/bxsh/compat/fleet-audit/rust_surface_inventory.py \
  --manifest .work/tmp/rust-driver-test-fb/manifest.json \
  --xsht <XSH>/target/release/xsht --mode surface \
  --scratch .work/tmp/neg-control-scratch --out .work/tmp/neg-control-out
# exit 1: xsht surface is not available: ... unknown command 'surface'

# 4. Mock surface protocol test (3 synthetic files, fake xsht stub)
python3 apps/bxsh/compat/fleet-audit/rust_surface_inventory.py \
  --manifest .work/tmp/rust-driver-test/manifest.json \
  --xsht .work/tmp/rust-driver-test/fake-xsht --mode surface --skip-api-queries \
  --scratch .work/tmp/rust-driver-test/scratch --out .work/tmp/rust-driver-test/out
# exit 0; ok=2 parse_error=1; usage/deps/effects/type-form TSVs written
```

### Staging coverage

`rust-staged-repos.tsv` records 25 manifest entries at run time: **22
pinned-match `staged`** git/worktree snapshots (3,506 files), **1
`pin_mismatch`** (`xinfer`, non-git worktree snapshot observed
`worktree:6268d798e7a96f739915d76a278d6732b2adbec0` vs pinned
`worktree:c8ad665f1e222a7941747bf162ac4d0f3f707bff`, 40 files), **1
`missing_repo`** (`mdevd-rs`, local checkout `$HOME/repos/laputa-systems/mdevd-rs`
absent, 1 file `examples/xinit-mdevd.xsh`), and **1 `skipped_role`** (`xsh`
reference, current checkout `96ab6516f`, not extracted). Rust extraction
covered **3,546 of 3,547** fleet files: 3,506 pinned-match + 40 drifted
snapshot; 1 missing.

### Rust-authoritative status (fallback; `xsht surface` absent)

`results-rust/rust-summary.json`, `rust-repo-summary.{tsv,json}`,
`rust-status-files.tsv.gz`, `rust-refusals.tsv`, `rust-diagnostic-codes.tsv`.
Extractor mode `fallback`: per-file `xsht check --format json <file>`; entry
status uses the first diagnostic family (`parse.*`/`lex.*`/`load.*` →
`parse_error`; `check.*`/other diagnostics → `check_error`; exit 0 with no
diagnostics → `ok`). `surface_probe` is `available: false`, exit 2, reason
`xsht: unknown command 'surface'`.

| Role | Files extracted | ok | check_error | parse_error | tool_error |
| --- | ---: | ---: | ---: | ---: | ---: |
| automation (8 repos) | 1,401 | 800 | 601 | 0 | 0 |
| software (14 repos, xinfer drifted, mdevd-rs missing) | 1,855 | 1,460 | 395 | 0 | 0 |
| donor (big-pile-of-xsh) | 201 | 199 | 2 | 0 | 0 |
| campaign (transfusion) | 89 | 73 | 14 | 2 | 0 |
| **total** | **3,546** | **2,532 (71.41%)** | **1,012 (28.53%)** | **2 (0.06%)** | **0** |
| pinned-match subset only | 3,506 | 2,520 (71.88%) | 984 | 2 | 0 |
| drifted xinfer snapshot only | 40 | 12 | 28 | 0 | 0 |

Top entry-first refusal codes (1,014 refused files; `rust-refusals.tsv`):
`check.unknown-module` 639 files, `check.unknown-namespace` 245,
`check.missing-module-doc` 36, `check.const` 27, `check.unknown-type` 20,
`check.unknown-module-api` 14, `check.positional-error-arguments` 11,
`check.ambiguous-grouping` 3, `check.unresolved-name` 3, `check.type-mismatch`
2, `check.unknown-method` 2, `lex.invalid-escape` 2 (`parse_error`), and ten
codes with 1 file each. Top diagnostic-code file counts (all diagnostics, not
only first; `rust-diagnostic-codes.tsv`, occurrences in parentheses):
`check.unresolved-name` 927 (17,856), `check.unknown-module` 915 (3,154),
`check.unknown-namespace` 417 (8,021), `check.match-value-exhaustive` 318
(2,339), `check.type-mismatch` 283 (2,012), `check.pattern-type` 257 (1,836),
`check.result-fallback` 253 (898), `check.for-iterator` 167 (366),
`check.field-access` 125 (145), `check.irrefutable-pattern-condition` 122
(309), `check.infer-param` 120 (120), `check.null-safe-field` 105 (419),
`check.local-inference` 95 (351), `check.unknown-method` 94 (320). Per-entry
`xsht check` counts diagnostics in loaded imports against the entry, so
diagnostic-file counts overcount across entries; first-code counts are
entry-level.

### Cross-check against the BXSH static scan (selection bias)

`results-rust/rust-crosscheck-bxsh.{json,tsv}` joins all 3,546 matched
`(repo, path)` files against `results/static-files.tsv.gz` (BXSH total 3,547;
the 1 unmatched BXSH file is missing `mdevd-rs/examples/xinit-mdevd.xsh`).
Two nearly identical views are recorded: all matched files (3,546; includes
xinfer drifted) and the pinned-match subset (3,506).

| BXSH stage (all matched, 3,546 files) | Files | Rust ok | Rust check_error | Rust parse_error |
| --- | ---: | ---: | ---: | ---: |
| accepted (`checked` + `lower=ok`) | 1,179 | 1,139 (96.61%) | 40 | 0 |
| checked, lower refused | 141 | 130 (92.20%) | 11 | 0 |
| check_refused | 968 | 929 (95.97%) | 39 | 0 |
| parse/load_refused | 1,258 | 334 (26.55%) | 922 | 2 |
| **all matched** | **3,546** | **2,532** | **1,012** | **2** |

Pinned-match subset (`pin_match=yes`, 3,506 files): accepted 1,173 → Rust ok
1,133 / check_error 40; lower refused 140 → 129 / 11; check_refused 961 → 927 /
34; parse/load_refused 1,232 → 331 ok / 899 check_error / 2 parse_error;
total ok 2,520. Drifted xinfer snapshot (40 files): accepted 6 → ok 6; lower
refused 1 → ok 1; check_refused 7 → ok 2 / check_error 5; parse/load_refused 26
→ ok 3 / check_error 23.

Selection-bias quantification:

- BXSH status `checked` (1,321 files total; 1,320 matched): Rust ok 1,269
  (96.14% of matched checked), check_error 51.
- BXSH refused to check or lower (2,367 files = 968 + 1,258 + 141): Rust ok
  **1,393 (58.85%)**, check_error 972, parse_error 2. Rust clean coverage is
  **2,532 / 3,546 (71.41%)** vs BXSH's 1,321 checked (37.2%) / 1,180 lower-ok
  (33.3%); i.e. 1,393 clean Rust-valid files were omitted from BXSH's static
  API scan (2.15× the BXSH lower-ok set).
- Of the specific **1,258 BXSH parse/load-refused files**: Rust **parses 1,256**
  (only 2 `lex.invalid-escape` parse errors), **334 are check-clean**, and 922
  fail later check (unresolved module/namespace/name dominated). Of the 968
  BXSH check-refused files, 929 (95.97%) are clean in Rust; of the 141
  lower-only-refused files, 130 (92.20%) are clean.
- Cross-check against the old pinned-reference fallback (pinned
  `6aa5a740` on the same 2,367 BXSH-refused files): all **673** files accepted
  by pinned reference are still `ok` with the current built `xsht` (0
  regressions); the current binary accepts those 673 plus **720** more
  (1,393 total), 972 check_error, 2 parse_error. The built binary is newer than
  pinned `6aa5a740` (API inventory 1,145 vs 1,075 items), so the extra
  acceptances are version drift, disclosed as a gap rather than claimed as
  pinned behavior.

### Rust API inventory (built binary)

`results-rust/rust-api-summary.json`, `rust-api-items.tsv`,
`rust-api-inventory.jsonl.gz`, `rust-api-inventory-summary.json`.

- **1,145 queryable items**: 45 standard modules, 556 module functions (575
  overloads), 29 method receivers, 286 methods (296 overloads), 111 records,
  147 language reference items.
- Vs pinned `6aa5a740` inventory (1,075): **+70 items, 0 removed** — 24 new
  module functions and 46 new methods; modules (45), records (111) and
  language items (147) unchanged. Method receivers 25 → 29: added `FsFile`
  (9 methods), `FsTree` (5), `Http2Connection` (10), `HttpStream` (3); added
  methods on `Int` (6), `ProcessHandle` (5), `TcpConnection` (5), `Float` (3).
  Added module functions by module: `fs` 6, `bytes`/`crypto`/`net`/`sqlite` 3
  each, `process` 2, `json`/`module`/`random`/`unix` 1 each. Full sorted list
  in `rust-api-inventory-summary.json`.
- `xsht api` query status for the 1,145 items: **1,090 exact**, 45 module rows
  not queried, 10 constructor-alias selectors unqueryable; effect/tag metadata
  saved per item in `rust-api-inventory.jsonl.gz`.
- This inventory is authoritative for the local prebuilt binary's frontend only;
  it is older than XSH master `96ab6516f` (master reported 570 module
  functions / 299 methods, plus `Path.name_bytes`/`bytes.read_le` APIs absent
  here). Re-run with the refreshed binary/`xsht surface` before pinning
  inventory differences.

### Provisional tier preview (non-authoritative)

[`results-rust/provisional-tier-preview/`](results-rust/provisional-tier-preview/)
(`tiers.tsv`, `tier-summary.json`, `blockers.tsv`, `test-tier-map.tsv.gz`)
applies the same tier rules, test-tier mapping, strict protected baseline and
frontier blocker accounting as `analyze_surface.py`, over the **Rust inventory
(1,145 items)** but with **usage inherited from the BXSH static/runtime scan**
(`results/static-api-usage.tsv`, `results/runtime-api-counts.tsv`) because
`xsht surface` usage is unavailable. `rust_tier_preview.py` and the preview
JSON mark it `provisional: true`; **it is not the Rust-authoritative re-tier
and must not be quoted as fleet requirements.**

| Preview (Rust inventory, BXSH usage) | A | B | C | D |
| --- | ---: | ---: | ---: | ---: |
| API items (1,145) | 459 | 179 | 443 | 64 |
| BXSH baseline items (1,075) | 459 | 179 | 425 | 12 |
| Change | 0 | 0 | +18 | +52 |

All 24 added module functions and 28 of the 46 added methods have no BXSH usage
and no frozen-test mention, so they land Tier D; 18 added methods land Tier C
via test mentions. Tier A/B unchanged (usage inherited). Approximate
qualified-fraction preview (test-tier mapping shifts 57 estimated tests A→C
because added generic method names affect mention scoring): A 9.64% (3,983
estimated tests, 384 protected), B 23.28% (1,392, 324), A+B 13.17% (5,375, 708),
C 1.40% (12,454, 174), all 4.95% (17,829, 882), vs BXSH baseline A 9.50%, B
23.28%, A+B 13.03%, C 1.40%, all 4.95%. Top blockers under this preview remain
primitive-shaped overall and tier-dependent as in the BXSH baseline (see
`provisional-tier-preview/blockers.tsv`). **ZXSH: not measured** (no ZXSH
qualification data exists in receipts/docs/roadmap; report not measured).

### Permanent tool placement

Agreed with the XSH captain: permanent home is the XSH repository (`xsht
surface`, pinned `tools/fleet-audit/fleet-manifest.json` + recipe, short
`docs/fleet-surface-audit.md`); Transfusion keeps the BXSH/ZXSH qualified-
fraction measurement and BXSH cross-check under `apps/bxsh/compat/fleet-
audit/`. This lane recorded the open proposal in its README/docs and made no
XSH repository edits; `xsht surface` is the captain's next PR and this driver
will switch to it automatically (`--mode auto`) once a binary with the command
lands.

### Gates (lane fleet-audit-rust)

macOS arm64 only. This linked worktree needed both `XDG_CACHE_HOME` and
`TRANSFUSION_CACHE` pointed at `<MAIN>/.work/cache`; with only `XDG_CACHE_HOME`
set, `scripts/bootstrap-chain.sh` defaulted its cache to the worktree
`.work/cache` and the bootstrap-macho note failed (see `docs/toolchain.md`).

- Build (`sh bootstrap/buildlib-tasks build.xsh run apps/build`): `dev-store
  HIT 5e9418e7…`; `xsh` SHA-256
  `95d3ff374959cac8aaac426c2930b252325a249bfa7502164ba17d26108447b9`
  (2,724,080 B); `xsht` SHA-256
  `06e1a53c08b8e425e85e5e2b965c09b27d5ae1a08304f7499c613bbebc2584e6`
  (3,187,521 B); `stage4` SHA-256
  `c3ee21e946aedfb12469d5bb210bc942593ff98e915c6a04df65faba6e66e348`;
  std-store manifest SHA-256
  `345972e6124c3c35dcfa9df5095890a7af920673349419a5362148a933efc83d`;
  staged `sysroot.k2` SHA-256
  `76653b87d6afc0ea716b385377d17257d6b012ccf1c10673d25b5f5ae229786a`; exit 0.
- `stage4 --json check` (fresh DB, `BLOOD_STD_STORE=.work/chain/dev-std-store`,
  `BLOOD_OBJ_CACHE=0`): `ok: true`, `diagnostics: []`, exit 0.
- `stage4 --json test bxsh` (fresh DB, uncached): `picked 232`, `executed 232`,
  `cached 0`, `passed 232`, `failed 0`, `skipped 0`, `refused 0`, `exit_code 0`,
  `ok: true`.
- Scripts: `rust_surface_inventory.py` ran end to end (3,546 files, fallback
  mode, 218.5 s, `ok 2,532 / check_error 1,012 / parse_error 2 / tool_error 0`);
  `rust_tier_preview.py` ran end to end (provisional preview); negative control
  `--mode surface` against the current binary exited 1 with `xsht surface is
  not available: xsht: unknown command 'surface'`; mock `xsht surface` protocol
  test exited 0 (`ok 2 / parse_error 1`, usage/deps/effects/type-form outputs
  written). Recorded in `results-rust/gates.json`.
- No `apps/bxsh/src/` changes, so the full S1/x12a/argv/protected strict-882
  sweep was not rerun (deferred; prior baseline in `results/gates.json`).

### Standards gate (lane fleet-audit-rust)

`standards select --base 7bea17a7` selected `cli-interrupt`, `design-cli`,
`durable-state`, `executable-contracts`, `lifecycle-concurrency`, `python`,
`typed-values`. The gate brief for committed change `44ab3fab` was reviewed
directly (delegated worker; review worktree retired). Disposition:

- **typed-values — fixed:** removed the free-form stderr text branch from
  `check_one`; a diagnostic-free exit 2 now maps to `check_error` with code
  `stderr.unclassified` instead of inspecting stderr text. The external
  `xsht` status/diagnostic-code fields are validated/centralized at the
  extractor boundary; remaining string status comparisons are the external
  `xsht` protocol fields in an untyped audit script (consistent with the
  existing fleet-audit scripts). The fleet results had no diagnostic-free
  exit-2 rows, so regenerated results are unchanged.
- **python — consider, not applied:** the audit scripts keep the existing
  unannotated Python 3.9 style of `apps/bxsh/compat/fleet-audit/*.py`; no
  formatter was run. `ty`/`ruff` are not pinned in this repository and were not
  run (missing gate reported); `python3 -m py_compile` verifies 3.9 syntax and
  the scripts ran end to end on the system Python 3.9.
- **cli-interrupt / design-cli — consider, not applied:** these are
  deterministic, disposable-scratch, re-runnable research drivers with
  argparse defaults/choices and usage exit 2, not shipped CLIs; they do not
  install a SIGINT handler or per-command help example/version. Interrupted
  runs may leave partial files under disposable `results-rust/` that a rerun
  overwrites (no durable state is mutated), matching the prior
  `fleet-surface-audit` gate disposition.
- **durable-state — skip:** the trigger is the `schema_version` field read
  from the `xsht api summary` JSON boundary and versioned audit JSON outputs;
  the lane writes no migration, transaction, lease, database or durable job
  state.
- **executable-contracts — skip:** the docs record audit evidence and a
  reproduction recipe; manifest verification and driver behavior are executed
  by `rust_surface_inventory.py` and were exercised by the fallback run,
  negative control and mock surface test. No prose-only behavioral guarantee
  was added.
- **lifecycle-concurrency — skip:** subprocess calls are owned with bounded
  timeouts and joined by `ThreadPoolExecutor`/`as_completed` in a `with`
  block; there are no orphaned background tasks, queues or locks.

## Branch / tree

- Base: `origin/main` `052413b3` initially, merged with `origin/main` `7efd6b0e`
  (merge commit `131b2752`) before review fixes; branch `lane/fleet-surface-audit`.
- New audit export in `apps/bxsh/src/surface.blood` and dispatch/help in
  `apps/bxsh/src/bxsht_runner.blood` (`xsht surface [PATH...]`). The export
  walks the existing Program AST after load/check/lower/verify and emits one
  JSON line per entry file; it adds no evaluator fallback and does not change
  `xsh` runtime behavior. `std_method_lookup` in `apps/bxsh/src/checker.blood`
  is `pub` so the exporter resolves Path methods/Option/Result receivers and
  records through the same receiver naming as the checker; built-in generic
  `require`/`require_exact`/`require_stripped` methods are not reported as
  unknown. Regression test: `apps/bxsh/tests/fleet_surface_tests.blood`.
- Audit scripts, pins, results and this receipt are under
  `apps/bxsh/compat/fleet-audit/`; the short summary is
  [`docs/fleet-surface-audit.md`](../../../docs/fleet-surface-audit.md).

## Pinned inputs

Fleet repository pins are captured in [`repo-pins.tsv`](repo-pins.tsv)
(revisions and git trees for git repositories; worktree snapshot digest for
non-git `boxes` and `lab/xinfer`; dirty flags recorded; only tracked HEAD trees
are staged, never working-tree edits). Summary: 25 repositories — 8 automation
(`stuff`, `buildlib`, `usr`, `cmake-build`, `bun-build`, `node-build`,
`ffmpeg-build`, `zig-build`), 14 software stack (`laputa`, `boxes`, `xsqlite`,
`xgit`, `xfx`, `fx`, `xd`, `xld`, `xts`, `xinfer`, `mdevd-rs`, `forge`,
`freight`, `rattle`), 1 donor (`big-pile-of-xsh`), 1 campaign (`transfusion`),
1 reference (`xsh`). Pinned file counts total 7,478 tracked `.xsh` files;
reference `xsh` has 3,931 at checkout pin `12107b5fc0521a0770e2167ee600b6b8b25e1bbc`
(analysed separately), `xgit` has 0, and the other 23 staged repositories have
3,547 files.

Reference pin: Rust XSH `6aa5a740ab1fb218bad6ec161c96edbfda9d99c8`. Reference
binaries in `<MAIN>/.work/ref`:

| Binary | Bytes | SHA-256 |
| --- | ---: | --- |
| reference `xsh` | 48,232,880 | `8e73634a55cc904b7373f4cebe94939064c84646c6436ae6e8dfac010259352c` |
| reference `xsht` | 57,352,688 | `8e283d2be24ab41e2c4bc2ed97039bfe984a869a0e83be0e69e8179a3eaecce7` |

Candidate/tested build pair (this branch):

| Artifact | Bytes | SHA-256 |
| --- | ---: | --- |
| `xsh` | 2,724,080 | `95d3ff374959cac8aaac426c2930b252325a249bfa7502164ba17d26108447b9` |
| `xsht` | 3,187,521 | `06e1a53c08b8e425e85e5e2b965c09b27d5ae1a08304f7499c613bbebc2584e6` |

Build identity: `dev-store HIT` entry `5e9418e7aad93f581ccfa2e62e9f1ac3c62b936e1dc39af84679fa0d7eeedb1c`;
`stage4` SHA-256 `c3ee21e946aedfb12469d5bb210bc942593ff98e915c6a04df65faba6e66e348`;
std-store manifest SHA-256 `345972e6124c3c35dcfa9df5095890a7af920673349419a5362148a933efc83d`;
staged `sysroot.k2` SHA-256 `76653b87d6afc0ea716b385377d17257d6b012ccf1c10673d25b5f5ae229786a`.
Host: macOS arm64 (Darwin), Apple clang 21.0.0.

## Reference API inventory

`xsht api summary --format jsonl` on pinned `6aa5a740`: 45 standard modules,
532 module functions (551 overloads), 240 methods (249 overloads), 111 standard
records, 147 language reference items, 1,075 queryable items. XSH master
`2be6974b1` as reported by the XSH captain (not measured offline): 45 modules,
570 module functions, 299 methods, 111 records; new APIs include
`Path.name_bytes`/`basename_bytes`/`ext_bytes`/`ext_bytes_or`/`with_ext_bytes`,
`FsEntry.name_bytes`, `bytes.read_le`/`read_be`/`read_signed`/`with_le`/
`with_be`/`with_bytes`, and dense scalar list storage. See
[`results/api-inventory-summary.json`](results/api-inventory-summary.json) and
`results/api-inventory.jsonl.gz` (per-item effects/tags; 875 exact, 46 matches,
146 missing — all `language.*` selectors — and 8 unqueryable constructor-alias
rows such as `FsRoot.constructor -> module.fs.open_root`). Path method rows are
queried under their canonical reference selector (`method:Path.name`), matching
the runtime trace ids; the raw frozen summary displays the receiver as
`Path methods`.

## Commands run (sanitized)

Run from `<WT>` with shared offline cache (`XDG_CACHE_HOME=<CACHE>`,
`HOME=$PWD/.work/home`, `TMPDIR=$PWD/.work/tmp`, `BLOOD_COLOR=never`):

```sh
# 1. Build candidate pair (dev-store HIT 5e9418e7…)
sh bootstrap/buildlib-tasks build.xsh run apps/build

# 2. Pin fleet manifest and stage xsh-only snapshots
python3 apps/bxsh/compat/fleet-audit/capture_pins.py \
  --out apps/bxsh/compat/fleet-audit/repo-pins.tsv
python3 apps/bxsh/compat/fleet-audit/static_inventory.py stage \
  --scratch .work/tmp/fleet-audit \
  --manifest apps/bxsh/compat/fleet-audit/repo-pins.tsv

# 3. Static extraction (BXSH frontend/checker/lower/verify; reference repo xsh
#    handled separately, so --skip-roles reference)
python3 apps/bxsh/compat/fleet-audit/static_inventory.py extract \
  --bxsht .work/chain/out/xsht --scratch .work/tmp/fleet-audit \
  --out apps/bxsh/compat/fleet-audit/results --skip-roles reference
python3 apps/bxsh/compat/fleet-audit/static_dependencies.py \
  --scratch .work/tmp/fleet-audit --results apps/bxsh/compat/fleet-audit/results

# 4. Reference API inventory and per-item effects
python3 apps/bxsh/compat/fleet-audit/reference_inventory.py \
  --ref-xsht <MAIN>/.work/ref/xsht \
  --out apps/bxsh/compat/fleet-audit/results

# 5. Runtime traces (reference xsht trace; sandbox cells)
python3 apps/bxsh/compat/fleet-audit/runtime_trace.py \
  --ref-xsht <MAIN>/.work/ref/xsht \
  --stuff-repo <HOME>/repos/laputa-systems/stuff \
  --buildlib-repo <HOME>/repos/laputa-systems/buildlib \
  --usr-repo <HOME>/usr --fixtures receipts/D10/fixtures \
  --scratch .work/tmp/fleet-audit-runtime \
  --out apps/bxsh/compat/fleet-audit/results \
  --extra apps/bxsh/compat/fleet-audit/extra-workloads.json

# 6. Reference fallback check of BXSH-refused files
python3 apps/bxsh/compat/fleet-audit/reference_fallback.py \
  --ref-xsht <MAIN>/.work/ref/xsht --scratch .work/tmp/fleet-audit \
  --results apps/bxsh/compat/fleet-audit/results --workers 8 --timeout 60

# 7. Tiers, qualification metric, blockers, xsh reference summary
python3 apps/bxsh/compat/fleet-audit/analyze_surface.py \
  --results apps/bxsh/compat/fleet-audit/results \
  --inventory-dir apps/bxsh/compat/inventory \
  --frontier apps/bxsh/compat/frontier/frontier.tsv.gz \
  --baseline apps/bxsh/compat/frontier/baseline.json \
  --xsh-source <MAIN>/.work/xsh-ref
python3 apps/bxsh/compat/fleet-audit/xsh_reference.py \
  --out apps/bxsh/compat/fleet-audit/results/xsh-reference.json
```

`static_inventory.py stage` verifies each git revision/tree and stages only
tracked `.xsh` files plus `xsht-config.ini` via batched `git archive` (no fleet
working-tree writes; non-git trees snapshot `.xsh` + config only).
`static_dependencies.py` derives both the dependency closure and distinct
module-usage file counts from the raw `xsht surface` JSONL logs.
`reference_fallback.py` runs one pinned reference `xsht check --format json`
per refused file and uses each process exit status, so diagnostics in loaded
modules count against the entry.
`runtime_trace.py` stages the D10 pins `stuff 3bc0b34c…` and
`buildlib 57aabfcf…` from their repositories and verifies the recorded archive
tar SHA-256 digests. Reference `xsht trace` does not read `xsht-config.ini`
project roots, so the tracer is launched with `XSH_MODULE_PATH` set to the
pinned tree's module root (for Repomod: `<stuff-d10>/xsh`; for `tasks.xsh`:
`<buildlib-d10>/src/buildlib/xsh`) and the D10 ci_filter fixtures live in the
sandbox work directory. Raw traces stay in `.work/tmp/fleet-audit-runtime`;
only aggregate counts and sanitized workload metadata are committed.

## Static inventory results (BXSH frontend cross-check; selection-biased)

These BXSH results are retained as the cross-check; see the Rust-authoritative
re-run above for the selection-bias matrix (Rust accepts 1,393 of 2,367
BXSH-refused files cleanly).

Detailed files: `results/static-repo-summary.tsv`,
`results/static-summary.json`, `results/static-api-usage.tsv`,
`results/static-module-usage.tsv`, `results/static-constructs.tsv`,
`results/static-caps.tsv`, `results/static-refusals.tsv`,
`results/static-unknown-api.tsv`, `results/static-files.tsv.gz`,
`results/staged-repos.tsv`, `results/reference-fallback.tsv`,
`results/reference-fallback-files.tsv.gz`, `results/xsh-reference.json`.

- 3,547 files across 24 staged non-reference repos (xsh separate: 3,931 file
  pin at `12107b5f`; frozen reference source `6aa5a740` has 3,630 `.xsh` files
  and 17,829 native test bodies).
- File outcomes: **checked 1,321 (37.2%)**, **check_refused 968 (27.3%)**,
  **load/parse_refused 1,258 (35.5%)**. Checked lower/verify: **lower_ok 1,180**,
  **lower_unsupported 140**, **invalid IR 1**.
- 566 distinct standard API ids referenced by the parseable subset: 335
  module-function ids, 195 method ids, 36 record ids. Unknown/unresolved
  syntactic references are kept in `static-unknown-api.tsv` (unresolved
  method/module names on partially typed receivers, not a Path-method gap:
  Path and Option receivers are resolved through the same
  `std_method_lookup` as the checker).
- Transitive dependencies through imported modules (BXSH loader-resolved file
  closure per entry, including direct and transitive imports): 1,410 of 3,547
  files load dependencies, with 7,244 dependency references to 699 unique
  repo-relative dependency files (keyed by repo + path, so same-named files in
  different repos are not merged); top referenced dependencies are
  `laputa/pm/types.xsh` (185 files), `laputa/pm/util.xsh` (175),
  `laputa/pm/recipe_hooks.xsh` (130), `laputa/pm/recipe.xsh` (129),
  `stuff/xsh/fleet/intent.xsh` (126), `laputa/pm/sources.xsh` (118),
  `xld/src/contracts/failure.xsh` (118). Per-file imports/deps are in
  `results/static-dependencies.tsv.gz`; repository and file summaries are in
  `results/static-dependency-summary.{tsv,json}`,
  `results/static-dependency-files.tsv`, `results/static-imports.tsv`.
- Constructs and capabilities are aggregated in `static-constructs.tsv` and
  `static-caps.tsv`; all seven effect families appear in static capability
  clauses: error 743 files, fs 694, process 397, env 330, time 154, io 110,
  net 100.
- Refusal causes (top): `load.file-not-found` 1,022,
  `parse.unexpected-token` 234, `check.display-conversion` 228,
  `check.unknown-method` 190, `check.unknown-module-api` 145,
  `check.unresolved-name` 106, `check.unknown-type` 76,
  `check.effect-violation` 67, `check.type-mismatch` 47,
  `check.ignored-result` 38, `lower.unsupported` 140.
- Reference fallback (per-entry `xsht check` exit status; 2,367 BXSH-refused
  files): pinned reference **accepts 673 (28.4%)** and **rejects 1,694
  (71.6%)**. The accepted set splits by BXSH refusal stage: **69/1,258
  load/parse-refused** (5.5% — BXSH parser/loader gaps), **479/968
  check-refused** (49.5% — BXSH checker gaps), and **125/141 lower-only-refused**
  (88.7% — 124 `lower.unsupported` plus the single `invalid IR`, BXSH
  lowerer/IR gaps; buildlib 5/5 accepted). Reference rejections are recorded by
  diagnostic code only (top codes in `results/reference-fallback.tsv`; per-file
  in `results/reference-fallback-files.tsv.gz`). By role: automation 992
  refused / 214 accepted / 778 rejected; software stack 1,219 / 451 / 768;
  donor 141 / 8 / 133; campaign 15 / 0 / 15.

## Runtime frequency results

Files: `results/runtime-workloads.json`, `results/runtime-traces.tsv`,
`results/runtime-api-counts.tsv`, `results/runtime-summary.json`.

11 traced workloads, 52,432 trace events, 14,476 call events, **42 distinct
API ids** observed (40 are reference inventory items; `core.print` and
`core.eprint` are trace event ids outside the queryable API inventory). All
workloads matched their expected exit status; all five Repomod workloads and
all three ci_filter workloads matched the recorded reference stdout/stderr
bytes (`stdout_match`/`stderr_match` true).

| Workload | Exit | Events | Call events | Unique APIs |
| --- | ---: | ---: | ---: | ---: |
| repomod-workflows | 0 | 10,414 | 2,436 | 15 |
| repomod-languages | 0 | 21,596 | 6,290 | 18 |
| repomod-substitute | 0 | 2,854 | 934 | 19 |
| repomod-missing | 1 | 3,030 | 992 | 20 |
| repomod-titles | 0 | 14,234 | 3,719 | 13 |
| d10-ci-filter-paths | 0 | 196 | 82 | 7 |
| d10-ci-filter-aggregate-success | 0 | 28 | 6 | 3 |
| d10-ci-filter-aggregate-failure | 1 | 30 | 7 | 4 |
| buildlib-tasks-help | 0 | 26 | 6 | 5 |
| buildlib-usage | 0 | 4 | 1 | 1 |
| usr-usage-help | 0 | 20 | 3 | 2 |

Top runtime APIs: `method.Path.name` 4,961; `method.List.len` 2,526;
`method.Path.relative_to` 2,099; `method.Str.lower` 926; `method.Regex.matches`
791; `method.Map.get` 655; `module.bytes.from_text` 544; `method.Str.trim` 404;
`module.fs.children` 377; `method.List.is_empty` 286; `method.Regex.replace`
212; `method.Str.count_chars` 128; `method.Str.split` 100;
`method.Regex.captures` 97; `method.Map.is_empty` 70; `method.List.to_set` 67;
`method.List.join` 41; `module.regex.compile` 36; `method.Set.to_list` 34;
`module.toml.declared_keys` 32.

Not traced: full Buildlib CI suites (network/gh/process effects), the 17,829
native test bodies, and fleet scripts requiring external CLIs or credentials.
`xsht trace` adds overhead; no timing conclusions are drawn from trace counts.

## Tier classification and qualification (BXSH-derived baseline; cross-check)

These tiers and qualified fractions are derived from the BXSH scan, which saw
only 1,321 checked files; they remain the BXSH baseline until `xsht surface`
enables the authoritative re-tier. ZXSH is not measured (no data exists).

Files: `results/tiers.tsv`, `results/tier-summary.json`,
`results/blockers.tsv`, `results/test-tier-map.tsv.gz`.

Tier A = API item statically referenced in an automation-role repository or
observed in a traced automation workload; Tier B = not A, statically referenced
in a software-stack repository; Tier C = remaining general-purpose surface with
approximate native-test/non-fleet reference; Tier D = no observed fleet or
approximate test consumer (candidate for deprioritization, not deletion).
Language items are heuristic from constructs, capabilities, effects, runtime
event kinds and test keyword mentions (rationale column in `tiers.tsv`).

| Tier | API items | module fn | method | record | module | language |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| A | 459 | 180 | 166 | 20 | 32 | 61 |
| B | 179 | 127 | 30 | 13 | 8 | 1 |
| C | 425 | 217 | 44 | 78 | 4 | 82 |
| D | 12 | 8 | 0 | 0 | 1 | 3 |

Tier D items: `module.syntax`, `module.syntax.inspect`,
`module.applet.test_host`, `module.codec.formats`, `module.fs.scan`,
`module.hash.checksum_stdin`, `module.hash.digest_stdin`,
`module.linux.module_plan`, `module.net.download_at`,
`language.ProcessFailure`, `language.block-parameters`,
`language.bytes-chunks`.

Secondary metric (measured strict protected outcomes 882/17,829; test-tier
denominators are approximate estimates):

| Tier | Estimated tests | Protected | Qualified |
| --- | ---: | ---: | ---: |
| A | 4,040 | 384 | 9.50% |
| B | 1,392 | 324 | 23.28% |
| A+B | 5,432 | 708 | 13.03% |
| C | 12,397 | 174 | 1.40% |
| all | 17,829 | 882 | 4.95% |

Subsystem baseline (measured): `tests/xsh` 818/6,032 (13.56%),
`core/tests` 40/10,374 (0.39%), `dev/tests` 20/1,216 (1.64%), other 4/207
(1.93%). API-item proxy: protected-test mentions cover 284/459 Tier A items
(61.9%), 81/179 Tier B (45.2%), 160/425 Tier C (37.6%), 0/12 Tier D.

Top blockers overall (frontier first causes, non-matching 16,947):
lower.unsupported 9,231 (NK_CALL 7,167, NK_SPAWN 1,217, NK_SPREAD 133,
NK_RUN 123, NK_PIPE 120, NK_IS 146, NK_PAT 78, NK_YIELD 43, NK_TRY 41,
NK_IDENT 37, NK_WITH 22), passed-to-failed 3,518, check.type-mismatch 2,384,
check.display-conversion 595, check.unknown-field 591,
check.unresolved-call 151, skipped-to-failed 106, check.unresolved-name 92,
check.slice-type 69, check.unknown-method 48, check.unknown-type 46.

Tier A (3,656 non-matching rows): **passed-to-failed 1,646 (45.0%)** is the top
blocker, then lower.unsupported 782 (21.4%: NK_CALL 489, NK_IS binding 51,
NK_SPAWN 41, NK_SPREAD 41, NK_IDENT 33, NK_IS type 30, NK_RUN 25, NK_WITH 20,
NK_WAIT_UNTIL 19, NK_YIELD 11, NK_PAT 9, NK_CALL write 5), check.type-mismatch
645 (17.6%), check.unresolved-call 145, check.display-conversion 117,
check.unknown-field 101, check.slice-type 50, check.unknown-method 48,
check.unknown-type 29. Tier B (1,068 non-matching): passed-to-failed 591
(55.3%), lower.unsupported 253, check.type-mismatch 194. Tier C (12,223
non-matching): lower.unsupported 8,196 (67.1%), check.type-mismatch 1,545,
passed-to-failed 1,281. See `results/blockers.tsv` for all splits.

## Findings

1. Fleet automation statically uses 361 API ids (343 in reachable CLI closure)
   and 32 of 45 modules; the software stack references 483 API ids and adds
   coverage to 40/45 modules (A+B). Runtime on 11 workloads is concentrated in
   42 API ids, dominated by Path/Str/List/Map/Regex/Bytes/Fs.
2. BXSH frontend/checker covers only 37.2% of pinned fleet `.xsh` files
   cleanly; refusal is dominated by `load.file-not-found` 1,022 and parser
   gaps. Per-entry reference fallback on 2,367 refused files accepts 673
   (28.4%): 69/1,258 load/parse-refused (5.5%), 479/968 check-refused (49.5%),
   and 125/141 lower-only-refused (88.7%). The reference also rejects 1,694
   refused files (71.6%); reference diagnostic codes are recorded without a
   per-repo drift classification.
3. Amplification is primitive-shaped overall, but different by tier: two
   lowering features (standard module call lowering and spawn/wait) block
   8,384 of 16,947 non-matching tests (49.5%) overall and dominate Tier C
   (8,196/12,223, 67.1%), while for Tier A evaluator outcome parity is the top
   blocker (passed-to-failed 1,646/3,656, 45.0%) followed by lowering 782
   (21.4%), checker type mismatch 645 (17.6%), unresolved-call 145,
   display conversion 117, and unknown-field 101; Tier B similarly leads with
   passed-to-failed 591/1,068 (55.3%).
4. Redundancy / alternate implementation candidates: `fs` module vs `FsRoot`
   methods (277 automation files reference an `fs` module function directly,
   versus 516 function-reference file hits summed across 42 `module.fs.*`
   functions), `hash` vs `Bytes` digest methods, `codec` vs
   `json`/`toml`/`ini`/`csv`, `path` vs 50 `Path` methods (20 automation files
   reference `path.*` functions), `map`/`set` modules vs collection methods;
   `patch` is only exercised outside fleet automation/software and `syntax` has
   no observed consumer.
5. Deprioritization candidates are the 12 Tier D items; because "do not cut
   features solely on current utilization" applies, D is evidence for
   challenging/deprioritizing, not a removal recommendation.

## Gates

Run after final changes (macOS arm64, shared cache, verified dev-store entry):

- Build: `dev-store HIT 5e9418e7…`, `xsh`/`xsht` digests above; audit scripts
  ran end to end (static 3,547 files, runtime 11 workloads, reference fallback
  2,367 files, tier analysis).
- `stage4 --json check` (fresh DB, `BLOOD_OBJ_CACHE=0`): `ok: true`,
  `diagnostics: []`.
- `stage4 --json test bxsh` (fresh DB, uncached): `picked 232`, `executed 232`,
  `cached 0`, `passed 232`, `failed 0`, `skipped 0`, `refused 0`,
  `exit_code 0`, `ok: true` (includes the new `fleet_surface_tests` regression
  and merged-main tests).
- S1 oracle (`scripts/oracle.py verify`, reference dir `<MAIN>/.work/ref`):
  `pass: true`, `problems: []`, `verdicts: {"match": 7}`.
- x12a parity (`apps/bxsh/parity/x12a-selection.tsv`): `pass: true`,
  `problems: []`, `verdicts: {"match": 2}`.
- x10cli argv parity (`apps/bxsh/parity/x10cli-argv-selection.tsv`):
  `pass: true`, `problems: []`, `verdicts: {"match": 12}`.
- Protected scoped strict-882 sweep (231 baseline files from
  `apps/bxsh/compat/frontier/baseline.json`, jobs 8, timeout 10, memory 512,
  `.work/frontier/fleet-audit-protected2`): `problems: []`, `protected: count
  882, matched 882, regressed []`; scope totals reference 2,561, matched 1,033
  (all passed), refused 0, differ 1,528, timeouts_excluded 14, judge
  `strict-v2` (elapsed 440.7 s). Summary in `results/gates.json` and
  `results/gates/protected-sweep.json`; raw gate receipts live in disposable
  `.work/tmp`.
- Standards gate (`standards select --base 7efd6b0e` and
  `standards gate --base 7efd6b0e` after the review-fix commit): selected
  `cli-interrupt`, `design-cli`, `executable-contracts`, `lifecycle-concurrency`,
  `os-boundaries`, `platform`, `portability`, `python`, `typed-values`;
  the gate produced a review brief reviewed directly (no separate reviewer
  under the campaign policy) and its detached worktree was retired. Recorded
  considerations not applied to keep the audited binaries/gates unchanged:
  `xsht surface` has no top-level help entry or example (`design-cli`), audit
  scripts have no SIGINT handling (`cli-interrupt`) and mostly lack Python
  annotations (`python`); audit scripts are deterministic and re-runnable, and
  only write results after completion; macOS-only sandbox/PATH use is the
  documented campaign scope (`portability`).

## Independent review round 1 disposition

Review of `lane/fleet-surface-audit` @ `8fa43445` returned 3 blockers and 4
must-fix findings; all were addressed and the affected results regenerated:

- **Blocker 1 (reference-fallback inflated/mislabeled):** `reference_fallback.py`
  now runs one reference `xsht check --format json` per refused file and uses
  each process exit status (diagnostics in loaded modules count against the
  entry). New results: 2,367 refused files, 673 accepted (28.4%) / 1,694
  rejected (71.6%); accepted split 69/1,258 parse-refused, 479/968
  check-refused, 125/141 lower-only-refused (124 `lower.unsupported` + 1
  invalid IR; buildlib 5/5). `results/reference-fallback.{tsv,json}` and
  `results/reference-fallback-files.tsv.gz` carry the split; docs/README no
  longer call accepted files a frontend/checker-only gap.
- **Blocker 2 (Path methods absent/mis-joined):** `surface.blood` now reuses a
  `pub std_method_lookup` (checker receiver naming for Path methods, Option and
  Result inner-type resolution, NonEmpty/Int/Float fallbacks) and emits
  canonical `method.Path.<member>` IDs; built-in generic `require` methods are
  not reported unknown. Analyzer and reference inventory canonicalize frozen
  `Path methods.*`/`Path constructor.*` rows to `method.Path.*`; Path methods
  now tier A 42 / B 3 / C 6 with usage/runtime joined (`method.Path.name`
  4,961 calls), and `static-unknown-api.tsv` has zero `unknown.method.Path.*`.
  Regression test `fleet_surface_path_option_receivers_and_unknown_methods`
  covers Path/Option naming, unknown-method emission and the require guard.
- **Blocker 3 (Tier A blockers impossible):** corrected from committed
  `blockers.tsv`: Tier A non-matching rows 3,656 — `outcome/passed-to-failed`
  1,646 (45.0%) top, `lower.unsupported` 782 (21.4%; NK_CALL 489),
  `check.type-mismatch` 645 (17.6%), unresolved-call 145, display-conversion
  117, unknown-field 101. Docs priority ordering now puts evaluator outcome
  parity first for Tier A and notes lowering is 49.5% overall vs 21.4% of
  Tier A non-matching rows.
- **Must-fix — `List.join` count:** README now says 41 (matches
  `runtime-api-counts.tsv`/`runtime-summary.json`).
- **Must-fix — `fs` 516 automation files:** now described as 516
  function-reference file hits summed across 42 `module.fs.*` functions, with
  distinct module files from new `results/static-module-usage.tsv` (277
  automation files reference an `fs` module function).
- **Must-fix — 697 dependency files:** `static_dependencies.py` keys by
  repo-relative file; result is 699 unique dependency files (xld and xsqlite
  `src/contracts/failure.xsh` no longer merged; top list updated).
- **Must-fix — unqueryable/missing inventory rows:** `reference_inventory.py`
  queries Path methods under `method:Path.*`; status is 875 exact, 46 matches,
  146 missing (all `language.*`) and 8 unqueryable constructor-alias rows.
- **Nice-to-have:** dead `automation_tokens` loop and
  `core_command_token_evidence` claim removed from `analyze_surface.py`;
  runtime 42-API basis documented (40 inventory items + `core.print`/
  `core.eprint`); rejected-set drift inference removed (diagnostic codes
  only); `static-unknown-api.tsv` wording corrected; `surface.blood` comment
  block removed and targeted tests added.

## Limitations / gaps

- macOS arm64 only; Linux/musl/ELF deferred and unqualified.
- `xsh` reference repository (3,931 files) was not BXSH-extracted; it is
  recorded separately in `results/xsh-reference.json` (pin + frozen inventory +
  protected baseline by root). BXSH extraction covers 3,547 non-reference files.
- 1,258 parse/load-refused files contribute no API ids and 968 check-refused
  files contribute syntactic, partially typed references; static API counts
  are a lower bound. Reference fallback records acceptance and diagnostic codes
  only; it is not a reference API extractor for refused files.
- Language items are heuristic; test-tier denominators and API test mentions
  are approximate estimates, not per-test API attribution. Core utilities and
  dev-infra tests are mapped to Tier C by default because no fleet invocation
  evidence was observed for XSH core applets/dev tooling.
- Runtime tracing covers 11 offline workloads only; full CI and native tests
  are untraced; `xsht trace` counts carry overhead and are never used for timing.
- Independent review: **pending** — request a review thread from the captain
  after this branch is pushed (no PR opened; no roadmap/TODO/pin edits).
- Standards gate self-review findings are considerations, not applied fixes; the
  independent review thread can confirm or require follow-up.
