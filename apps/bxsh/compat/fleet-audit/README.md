# XSH fleet surface audit (bxsh lane, fleet-surface-audit)

Scope: **macOS arm64 only** (`aarch64-apple-darwin`). Linux/musl/ELF results
are not claimed. Bounded research campaign: authoritative static surface
extraction through the Rust XSH frontend (`xsht surface`), with the BXSH
frontend/checker/typed IR scan kept as a selection-biased cross-check, runtime
API frequency through the pinned Rust XSH reference tracer, tier classification
A/B/C/D, a BXSH qualification metric on the strict protected baseline, and
amplification-blocker findings. No roadmap/TODO/pin changes and no fleet
repository modifications were made.

> **Rust-authoritative results (lane `fleet-audit-rust-surface`).** The Rust
> XSH frontend (`xsht surface`, XSH PR #1699) is now the authoritative static
> extractor; its extraction, re-tier, qualified fractions and blockers are
> under [`results-rust/`](results-rust/). The BXSH static scan and the
> BXSH-derived tiers/qualified fractions retained below are a **cross-check
> only**: BXSH saw 1,321 checked files while Rust accepts 2,778 of 3,546
> matched fleet files cleanly (78.34%) and accepts 1,639 of the 2,367 files
> BXSH refused to check or lower (69.24%). See [Rust-authoritative re-run
>](#rust-authoritative-re-run-lane-fleet-audit-rust-surface).

## Rust-authoritative re-run (lane fleet-audit-rust-surface)

Branch `lane/fleet-audit-rust-surface`, base `origin/main` `84c2208b` (the
earlier fallback round `lane/fleet-audit-rust` was merged into main at
`84c2208b`). This round replaces the pre-`xsht surface` fallback with
authoritative extraction from the Rust XSH frontend. Scope **macOS arm64
only**; the XSH repository was read-only and unmodified; no fleet repository
was modified; no roadmap/TODO/pin edits; no PR.

### XSH captain decision and PR #1699

The XSH captain (`b559b4e3-c7e3-41e3-811a-cc742703cd93`; replies to request
`9674b09c` on 2026-12-26 at 16:52Z and 17:54Z/17:56Z) accepted the requested
extractor shape and permanent placement:

- **Permanent home:** `xsht surface` in the XSH repository, with the pinned
  `tools/fleet-audit/fleet-manifest.json` (schema
  `xsh-fleet-surface/manifest/v1`) + README recipe and a short
  `docs/fleet-surface-audit.md`; Transfusion/lab keeps the BXSH/ZXSH
  qualified-fraction measurement and the BXSH cross-check under
  `apps/bxsh/compat/fleet-audit/`. The XSH manifest carries the same 25 pins
  and roles as [`fleet-manifest.json`](fleet-manifest.json), in the XSH
  schema.
- **Command:** `xsht surface --format jsonl FILE...` or `xsht surface --format
  jsonl --root DIR`; one JSON object per input file on stdout in argument or
  sorted discovery order; exit 0 when every file produced a row (including
  parse/check errors), exit 2 only for bad arguments, configuration or
  discovery; `--format jsonl` is the only format. Row keys: `file`, `status`
  (`ok`/`parse_error`/`check_error`), `diagnostics` (`[{code,severity}]`,
  codes matching `xsht check --format json`; uncoded diagnostics use
  `diagnostic.uncoded`; unreadable files yield `parse_error` with
  `io.read-error`), `imports` (direct resolved source paths), `deps`
  (transitive closure including direct imports, excluding the file itself and
  embedded standard-library modules), `api` (`[{id,kind,count}]` in the
  canonical `xsht api` namespace: `module.<module>`, `module.<module>.<fn>`,
  `method.<Receiver>.<method>`, `record.<Name>`, `enum.<Name>`,
  `error.<Name>`, `language.<group>.<item>`), `language` (`[{id,kind}]`;
  construct tags live in the `language.<category>.<name>` namespace with kind
  `construct`; effect tags reuse catalog `language.effect.<family>` with kind
  `effect`), `effects` (capability families), `type_forms`. `repo` is omitted
  and attached by the consumer.
- **Landed on PR `laputa-systems/xsh#1699` (`feat/xsht-surface`)** at commits
  `72b4db90e` (`feat(xsht): add surface command for static script audit`),
  `9086e8b4b` (`docs(fleet-audit): pin the 25-repo fleet manifest`) and
  `257a96396` (`fix(xsht): record specialized module factories in surface
  rows`), base `cbfcff179`; CI was still running when this lane extracted.
  The merged SHA and release binary are pending from the XSH captain.
- **Extraction binary:** temporary macOS arm64 branch build
  `<XSH>/target/xsht-surface-257a96396`, SHA-256
  `20f1f3f375311bf059c4633ba8850fbc57be1b772b0c658e06073361358db01a`
  (210,200,208 bytes, debug build from `cbfcff179` + `257a96396`). The first
  extraction with `72b4db90e` missed specialized module factories
  (`set.empty`/`map.empty`): the fixed binary now emits `module.set` and
  `module.set.empty` for `buildlib/src/buildlib/xsh/safe_extract.xsh` and 179
  fleet files in total (verified with `use set; proc empty() -> Set[Str] {
  set.empty() }`). The driver's `--xsht` and `--mode
  auto|surface|fallback` remain configurable so the audit can be refreshed
  with the merged/release binary.
- The stale prebuilt `<XSH>/target/release/xsht` (SHA-256
  `198f731943fb1d02...`, built 2026-12-24 21:55) predated master and had no
  `surface` or `module-graph`. The earlier fallback round used that binary;
  its numbers are superseded by this run (see the status note below).

### Pinned manifest and driver

- [`fleet-manifest.json`](fleet-manifest.json) (schema
  `bxsh-fleet-surface/fleet-manifest/v1`): 25 repositories, 24 fleet
  repositories with 3,547 `.xsh` files, exact revisions/trees/roles/origins
  and `$HOME`-relative path placeholders; `xsh` is listed with role
  `reference` (3,931 files) and excluded from the fleet total. The driver
  verifies every pin again at run time and records observed revisions,
  current HEAD, snapshot digests and `pin_match` in
  `results-rust/rust-staged-repos.tsv` (no host paths).
- [`rust_surface_inventory.py`](rust_surface_inventory.py): configurable
  `--xsht` binary and `--mode auto|surface|fallback`. It stages pinned
  snapshots read-only into disposable scratch using the same `git archive` /
  worktree snapshot helpers as `static_inventory.py`, probes `xsht surface
  --format jsonl`, and runs the surface extractor per repository (optionally
  chunk-parallel with `--surface-workers`/`--surface-chunk`). Row fields are
  normalized and aggregated into `rust-api-usage.tsv`,
  `rust-module-usage.tsv`, `rust-constructs.tsv`, `rust-effects.tsv`,
  `rust-type-forms.tsv`, `rust-imports.tsv`, `rust-dependencies.tsv.gz`,
  `rust-dependency-files.tsv` and `rust-dependency-summary.json`, with
  per-file rows in `rust-surface-files.jsonl.gz` and status rows in
  `rust-status-files.tsv.gz`. Fallback mode remains available (per-file `xsht
  check --format json` + `xsht api` inventory) and marks the surface fields
  under `extractor.awaiting`; it is not used when `surface` is available.
- [`rust_tier_analysis.py`](rust_tier_analysis.py): authoritative re-tier
  over the Rust inventory and surface usage, with the same tier rules,
  approximate test-tier mapping, strict protected baseline, frontier blocker
  accounting and BXSH comparison as `analyze_surface.py`.

### Commands run (sanitized)

Run from `<WT>`; the Rust extractor ran with
`PATH=/usr/bin:/bin:/usr/sbin:/sbin`, `HOME=<scratch>/home`,
`TMPDIR=<scratch>/tmp`, `LC_ALL=C.UTF-8`, `NO_COLOR=1` (offline, no network):

```sh
# 1. Authoritative `xsht surface` extraction over pinned fleet snapshots
python3 apps/bxsh/compat/fleet-audit/rust_surface_inventory.py \
  --manifest apps/bxsh/compat/fleet-audit/fleet-manifest.json \
  --xsht <XSH>/target/xsht-surface-257a96396 --mode surface --reuse-stage \
  --surface-workers 8 --surface-chunk 16 \
  --scratch .work/tmp/fleet-audit-rust-surface \
  --out apps/bxsh/compat/fleet-audit/results-rust --repo-timeout 1800

# 2. Authoritative tiers, qualified fractions and blockers
python3 apps/bxsh/compat/fleet-audit/rust_tier_analysis.py \
  --rust-results apps/bxsh/compat/fleet-audit/results-rust \
  --bxsh-results apps/bxsh/compat/fleet-audit/results \
  --inventory-dir apps/bxsh/compat/inventory \
  --frontier apps/bxsh/compat/frontier/frontier.tsv.gz \
  --baseline apps/bxsh/compat/frontier/baseline.json \
  --xsh-source <MAIN>/.work/xsh-ref \
  --out apps/bxsh/compat/fleet-audit/results-rust

# 3. Negative control: `--mode surface` with the surface-less binary must fail
python3 apps/bxsh/compat/fleet-audit/rust_surface_inventory.py \
  --manifest .work/tmp/smoke/manifest.json \
  --xsht <XSH>/target/release/xsht --mode surface \
  --scratch .work/tmp/neg-scratch --out .work/tmp/neg-out
# exit 1: `xsht surface is not available: xsht: unknown command 'surface'`
```

The chunk-parallel surface run re-executes each file through the same
`xsht surface` protocol (each chunk is an independent invocation; per-repo
counts matched the sequential run exactly).

### Staging coverage

`rust-staged-repos.tsv` records 25 manifest entries at run time: **22
pinned-match `staged`** git/worktree snapshots (3,506 files), **1
`pin_mismatch`** (`xinfer`, non-git worktree snapshot observed
`worktree:6268d798e7a96f739915d76a278d6732b2adbec0` vs pinned
`worktree:c8ad665f1e222a7941747bf162ac4d0f3f707bff`, 40 files), **1
`missing_repo`** (`mdevd-rs`, local checkout `$HOME/repos/laputa-systems/mdevd-rs`
absent, 1 file `examples/xinit-mdevd.xsh`), and **1 `skipped_role`** (`xsh`
reference, not extracted). Extraction covered **3,546 of 3,547** fleet files:
3,506 pinned-match + 40 drifted snapshot; 1 missing.

### Rust-authoritative status (`xsht surface`)

`results-rust/rust-summary.json`, `rust-repo-summary.{tsv,json}`,
`rust-status-files.tsv.gz`, `rust-surface-files.jsonl.gz`,
`rust-refusals.tsv`, `rust-diagnostic-codes.tsv`. Extractor mode `surface`,
`surface_probe.available: true`; 3,546 rows in 345.1 s wall (branch debug
binary, chunk-parallel, no timing conclusion).

| Role | Files extracted | ok | check_error | parse_error | tool_error |
| --- | ---: | ---: | ---: | ---: | ---: |
| automation (8 repos) | 1,401 | 1,025 (73.16%) | 376 (26.84%) | 0 | 0 |
| software (14 repos; xinfer drifted, mdevd-rs missing) | 1,855 | 1,481 (79.84%) | 374 (20.16%) | 0 | 0 |
| donor (big-pile-of-xsh) | 201 | 199 (99.00%) | 2 (1.00%) | 0 | 0 |
| campaign (transfusion) | 89 | 73 (82.02%) | 14 (15.73%) | 2 (2.25%) | 0 |
| **total** | **3,546** | **2,778 (78.34%)** | **766 (21.60%)** | **2 (0.06%)** | **0** |
| pinned-match subset only | 3,506 | 2,766 (78.89%) | 738 (21.05%) | 2 (0.06%) | 0 |
| drifted xinfer snapshot only | 40 | 12 | 28 | 0 | 0 |

Top entry-first refusal codes (768 refused files; `rust-refusals.tsv`):
`check.unknown-module` 414 files, `check.unknown-namespace` 245,
`check.missing-module-doc` 36, `check.const` 27,
`check.positional-error-arguments` 11, `check.unknown-type` 7,
`check.unknown-module-api` 6, `check.ambiguous-grouping` 3,
`check.unresolved-name` 3, `check.type-mismatch` 2, `check.unknown-method` 2,
`lex.invalid-escape` 2 (`parse_error`), and ten codes with 1 file each
(`check.arity`, `check.bare-print-ident`, `check.display-conversion`,
`check.duplicate-name`, `check.effect-violation`, `check.membership-type`,
`check.module-member`, `check.named-arg`, `check.recursive-type`,
`compact.main-missing-spread`). Surface diagnostics carry stable codes and
severities but no message text, so `rust-refusals.tsv` records codes and
examples. Top diagnostic-code file counts across all diagnostics (including
loaded imports; `rust-diagnostic-codes.tsv`, occurrences in parentheses):
`check.unknown-module` 690 (5,785), `check.unresolved-name` 689 (15,585),
`check.unknown-namespace` 417 (8,021), `check.match-value-exhaustive` 304
(1,265), `check.type-mismatch` 267 (1,991), `check.result-fallback` 228
(811), `check.pattern-type` 216 (1,265), `check.for-iterator` 161 (360),
`check.irrefutable-pattern-condition` 122 (309), `check.infer-param` 120
(120), `check.null-safe-field` 103 (416), `check.unknown-method` 94 (320);
per-entry checking counts loaded-module diagnostics against the entry.

Status compared with the earlier fallback round (stale prebuilt release
binary, 2,532 ok / 1,012 check_error / 2 parse_error): **246 files flipped
`check_error -> ok`** under the surface binary and **0 flipped to a worse
status** — `stuff` 223, `xsqlite` 14, `xd` 6, `usr` 2, `laputa` 1. The earlier
fallback numbers are superseded, not a regression.

### Cross-check against the BXSH static scan (selection bias)

`results-rust/rust-crosscheck-bxsh.{json,tsv}` joins all 3,546 matched
`(repo, path)` files against `results/static-files.tsv.gz` (BXSH total 3,547;
the 1 unmatched BXSH file is missing `mdevd-rs/examples/xinit-mdevd.xsh`).
Two views are recorded: all matched files (3,546; includes the drifted
xinfer snapshot) and the pinned-match subset (3,506).

| BXSH stage (all matched, 3,546 files) | Files | Rust ok | Rust check_error | Rust parse_error |
| --- | ---: | ---: | ---: | ---: |
| accepted (`checked` + `lower=ok`) | 1,179 | 1,139 (96.61%) | 40 | 0 |
| checked, lower refused | 141 | 130 (92.20%) | 11 | 0 |
| check_refused | 968 | 941 (97.21%) | 27 | 0 |
| parse/load_refused | 1,258 | 568 (45.15%) | 688 | 2 |
| **all matched** | **3,546** | **2,778** | **766** | **2** |

Pinned-match subset (3,506 files): accepted 1,173 → Rust ok 1,133 / check
40; lower refused 140 → 129 / 11; check_refused 961 → 939 / 22;
parse/load_refused 1,232 → 565 ok / 665 check / 2 parse; total ok 2,766.
Drifted xinfer snapshot (40 files): accepted 6 → ok 6; lower refused 1 → ok
1; check_refused 7 → ok 2 / check 5; parse/load_refused 26 → ok 3 / check 23.

Selection-bias quantification:

- BXSH status `checked` (1,321 files; 1,320 matched): Rust ok 1,269
  (96.14% of matched checked), check_error 51.
- BXSH refused to check or lower (2,367 matched files = 968 + 1,258 + 141):
  Rust ok **1,639 (69.24%)**, check_error 726, parse_error 2. Rust clean
  coverage is **2,778 / 3,546 (78.34%)** vs BXSH's 1,321 checked (37.2%) /
  1,180 lower-ok (33.3%); 1,639 clean Rust-valid files were omitted from
  BXSH's static API scan, 1.39× the BXSH matched lower-ok set (1,179).
- Of the **1,258 BXSH parse/load-refused files**, Rust **parses 1,256** (only
  2 `lex.invalid-escape` parse errors), **568 are check-clean (45.15%)**, and
  688 fail later check (unresolved module/namespace/name dominated). Of the
  968 BXSH check-refused files, 941 (97.21%) are clean in Rust; of the 141
  lower-only-refused files, 130 (92.20%) are clean.

### Rust API inventory (built binary)

`results-rust/rust-api-summary.json`, `rust-api-items.tsv`,
`rust-api-inventory.jsonl.gz`, `rust-api-inventory-summary.json`.

- **1,172 queryable items**: 45 standard modules, 570 module functions (589
  overloads), 30 method receivers, 299 methods (309 overloads), 111 records,
  147 language reference items.
- Vs pinned `6aa5a740` inventory (1,075): **+97 items, 0 removed** — 38 new
  module functions and 59 new methods; modules (45), records (111) and
  language items (147) unchanged. Method receivers 25 → 30 adding `FsFile`
  (9 methods), `FsTree` (5), `Http2Connection` (10), `HttpStream` (3),
  `SharedMap` (8); added methods on `Int` (6), `ProcessHandle` (5),
  `TcpConnection` (5), `Path` (5), `Float` (3). Added module functions by
  module: `bytes` 9, `fs` 7, `process` 5, `crypto`/`net`/`sqlite`/`unix` 3
  each, `compression` 2, `json`/`module`/`random` 1 each. Full sorted list in
  `rust-api-inventory-summary.json`.
- `xsht api` query status for the 1,172 items: **1,116 exact**, 45 module rows
  not queried, 11 constructor-alias selectors unqueryable; effect/tag metadata
  saved per item in `rust-api-inventory.jsonl.gz`.
- The 97 new items land Tier A 14 / B 40 / C 9 / D 34 under Rust surface
  usage; see below.

### Surface usage aggregates (Rust-authoritative)

`rust-api-usage.tsv`, `rust-module-usage.tsv`, `rust-constructs.tsv`,
`rust-effects.tsv`, `rust-type-forms.tsv`, `rust-imports.tsv`,
`rust-dependencies.tsv.gz`, `rust-dependency-files.tsv`,
`rust-dependency-summary.json`.

- **761 distinct API ids referenced** in surface rows: 749 are `rust-api-items`
  inventory items (383 module functions, 243 methods, 63 language items, 43
  modules, 17 records) plus 12 non-inventory `enum.*`/`error.*` ids (7 enum, 5
  error; recorded in `tier-summary.json.non_inventory_api_ids`, not tiered
  because `xsht api summary` does not enumerate them). The XSH captain
  confirmed those 12 are queryable `xsht api` items (e.g. `xsht api
  enum:archive.Format`) not counted by `xsht api summary`; they stay in `api`
  and this driver keeps them out of the tiered inventory.
- **43 of 45 modules** have direct surface references (`module.set` via
  137 automation files calling `set.empty`, `module.map` via 1 automation/20
  software files; `module.error` is Tier C with no resolved calls and test
  mentions, `module.syntax` Tier D). `module.set`/`module.set.empty` appear in
  179 files (137 automation, 36 software, 6 donor/campaign) after the
  `257a96396` fix.
- **2,486 files import resolved source files** and are counted with
  transitive deps; **28,339 dependency references** to **1,257 unique
  repo-relative dependency files** (keyed by repo + path). Top referenced
  dependencies: `stuff/xsh/fleet/intent.xsh` 423 files,
  `laputa/pm/types.xsh` 339, `laputa/pm/util.xsh` 328,
  `stuff/xsh/repomod/casefold.xsh` 279, `laputa/pm/recipe_hooks.xsh` 256,
  `laputa/pm/recipe.xsh` 255, `stuff/xsh/repomod/ownedpolicy.xsh` 249,
  `laputa/pm/sources.xsh` 237, `laputa/pm/local.xsh` 228.
- **85 construct tags** in `language.<category>.<name>`; **42 type forms**;
  **7 effect families** across files: `fs` 2,368, `process` 1,427, `error`
  1,383, `env` 1,182, `time` 740, `net` 463, `io` 334.
- **Language catalog items:** 63 of 147 are directly referenced by surface
  `api` rows (53 Tier A, 9 Tier B, 1 only donor/campaign); 14 trace-group
  items are Tier A via observed runtime event kinds; the remaining 70 have no
  fleet reference and fall to Tier C 68 / Tier D 2 by the frozen test mention
  map (the 10 `language.cli.*` items are CLI help topics, not code constructs;
  all C).

### Authoritative tier classification and qualification

`results-rust/tiers.tsv`, `results-rust/tier-summary.json`,
`results-rust/blockers.tsv`, `results-rust/test-tier-map.tsv.gz`. Tier rules
are unchanged from `analyze_surface.py`: A = referenced by a surface row in an
automation-role repository (or reachable from a `cli-main` entry through
`deps`) or observed in a traced automation workload; B = not A, referenced in
a software-role repository; C = not A/B with an approximate native-test
mention or module test proxy; D = no fleet or approximate test consumer
(candidate for deprioritization, **not** removal). Reachability uses
`language.decl.cli-main` entries and surface `deps` per repository;
repositories without a cli-main entry treat all files as reachable. Language
items use direct `language.*` references from surface `api` rows (plus
runtime events for trace items). Test-tier mapping is the same approximate
method over the frozen `6aa5a740` XSH source and `native-tests.tsv`.

| Tier | API items | module fns | methods | records | modules | language items |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| A — fleet automation | **508** | 212 | 189 | 6 | 34 | 67 |
| B — Laputa software stack | **214** | 141 | 46 | 11 | 7 | 9 |
| C — general-purpose | **404** | 193 | 46 | 93 | 3 | 69 |
| D — unused / no consumer | **46** | 24 | 18 | 1 | 1 | 2 |

Modules by tier: A (34) `applet archive bytes cli codec compression cpu csv
diff dns env fs hash io json linux map module net path process random regex
set shlex sqlite system test time toml tui unix user yaml`; B (7) `crypto elf
group patch ssh template utils`; C (3) `error ini mime`; D (1) `syntax`.
Versus the BXSH-derived baseline (A 459 / B 179 / C 425 / D 12 over 1,075
items): the 928 common items move B→A 28, C→A 22, C→B 18, A→C 15, B→C 8,
A→B 5, A→D 1; the 97 new items land A 14 / B 40 / C 9 / D 34 (e.g. FsFile,
Int word operations, ProcessHandle stream methods, SharedMap, bytes pack
helpers in B; `module.process.capture`/`module.module.path`/`module.fs.discover`
in A; Path byte spellings and `bytes.read_*`/`with_*`, `json.schema`,
`sqlite.check`, crypto hmac/pbkdf2, compression compress/decompress in D).
Module tier moves vs BXSH: `diff`, `dns`, `map` C/B → A; `patch` C → B;
`error` A → C (no resolved `error.*` calls in the Rust surface; test mentions
remain). The Tier D list (46 items) is in `tier-summary.json`
(`api_items.tier_d_items`).

Secondary metric: strict protected baseline 882 / 17,829 native tests
(`strict-v1`, measured); test-tier denominators are **estimates** from the
approximate test-tier map:

| Tier | Estimated tests | Protected | Qualified fraction | BXSH baseline |
| --- | ---: | ---: | ---: | ---: |
| A — fleet automation | 5,108 | 708 | **13.86%** | 9.50% |
| B — Laputa software stack | 702 | 103 | **14.67%** | 23.28% |
| A+B | 5,810 | 811 | **13.96%** | 13.03% |
| C — general-purpose | 12,019 | 71 | **0.59%** | 1.40% |
| all XSH parity | 17,829 | 882 | **4.95%** | 4.95% |

Denominators shift vs the BXSH baseline (A +1,068, B −690, C −378) because
module and method tiers moved under the Rust usage data (`diff`/`dns`/`map` to
A, `error` to C, `patch` to B) and 1,901 estimated test rows changed tier;
fractions remain approximate estimates of the shared protected tests, not
per-test API attribution. API-item proxy (protected test mentions): A
317/508 (62.4%), B 87/214 (40.7%), C 133/404 (32.9%), D 0/46. **ZXSH: not
measured** (no ZXSH qualification data exists in receipts/docs/roadmap).

### Amplification blockers (frontier first causes, 882 protected baseline)

Overall non-matching rows (16,947; unchanged frontier):

| First cause | Tests | Share |
| --- | ---: | ---: |
| `refused/lower.unsupported` | 9,231 | 54.5% |
| `outcome/passed-to-failed` | 3,518 | 20.8% |
| `refused/check.type-mismatch` | 2,384 | 14.1% |
| `refused/check.display-conversion` | 595 | 3.5% |
| `refused/check.unknown-field` | 591 | 3.5% |
| `refused/check.unresolved-call` | 151 | 0.9% |
| `outcome/skipped-to-failed` | 106 | 0.6% |

Top `lower.unsupported` families: `NK_CALL: standard module call is not
lowered` 7,167 tests; `NK_SPAWN: spawn/wait forms are not lowered` 1,217;
`NK_SPREAD` 133; `NK_RUN` 123; `NK_PIPE: where stage requires a callable` 120;
`NK_IS: type test target is not resolved` 92; `NK_PAT` 78; `NK_IS: binding
pattern` 54; `NK_YIELD` 43; `NK_TRY` 41; `NK_IDENT` 37; `NK_WITH` 22. The two
dominant primitives (standard module call lowering and spawn/wait) account
for 8,384/16,947 non-matching tests (49.5%).

By estimated tier (from `results-rust/blockers.tsv`): **Tier A (4,400
non-matching rows)** leads with **`outcome/passed-to-failed` 2,241 (50.9%)**,
then `refused/lower.unsupported` 952 (21.6%; NK_CALL 502, NK_IS target 92,
NK_IS binding 42, NK_SPREAD 41), `refused/check.type-mismatch` 602 (13.7%),
`refused/check.unresolved-call` 145 (3.3%), `refused/check.unknown-field` 110
(2.5%), `refused/check.display-conversion` 102 (2.3%), `check.slice-type` 50,
`check.unknown-method` 48, `check.unknown-type` 46. Tier B (599 rows): passed-
to-failed 274 (45.7%), type-mismatch 199 (33.2%), lower.unsupported 123
(20.5%). Tier C (11,948 rows): lower.unsupported 8,156 (68.3%),
type-mismatch 1,583 (13.2%), passed-to-failed 1,003 (8.4%). The qualitative
priority ordering holds: evaluator outcome parity first for Tier A, then
lowering, then checker type/display/field diagnostics; lowering dominates C.

### Findings

1. **Rust frontend coverage and selection bias.** `xsht surface` checks 2,778
   of 3,546 matched fleet files cleanly (78.34%) vs BXSH's 1,321 checked
   (37.2%). The Rust frontend accepts 1,639 of the 2,367 files BXSH refused
   to check or lower (69.24%): 941/968 check-refused (97.21%), 130/141
   lower-only-refused (92.20%), and 568/1,258 parse/load-refused (45.15%;
   Rust parses 1,256/1,258, only 2 lex errors). 40 of 1,179 BXSH-accepted
   matched files fail Rust check. BXSH-based utilization therefore omitted
   1,639 clean Rust-valid files (1.39× its matched lower-ok set); the BXSH
   scan remains a selection-biased cross-check.
2. **Authoritative utilization expands the required surface.** Tier A grows
   459 → 508 items and Tier B 179 → 214 over the 1,172-item Rust inventory
   (B→A 28, C→A 22 common moves; 14 new items A, 40 B). 43 of 45 modules are
   directly referenced; 63 language items are directly referenced plus 14
   trace items via runtime events. Tier D shrinks relative to inventory
   growth (46 items, including 34 new APIs), while Tier C falls 425 → 404.
   Redundancy/overlap candidates from Rust usage: `fs` module functions (606
   automation files; 1,193 function-reference hits across 48 functions) vs
   `FsRoot` methods (323 automation files across 24 methods) and `FsFile`
   (new; 4 automation/14 software files); `hash` module (149 automation
   files) vs `Bytes.sha*` methods (72 automation files; `Bytes.md5` 3
   software files); `codec` (179 automation files) vs `json` 507 / `toml` 57 /
   `ini` 0 / `csv` 1 automation files; `path` functions (64 automation files)
   vs 46 `Path` methods (974 automation files); `map` module (1 automation/20
   software) vs `Map` methods (795 automation files), `Set` methods (186
   automation files), `set` module (137 automation files, 179 files total
   with `set.empty`). `patch` is Tier B (2
   software files); `error` Tier C; `syntax` Tier D.
3. **Candidates for deprioritization (no cuts).** Tier D is 46 items: 24
   module functions, 18 methods, 1 record (`record.Uname`), 1 module
   (`module.syntax`), 2 language items (`language.core.list-concatenation`,
   `language.stream.bytes-chunks`). It includes the previous D arms
   (`module.applet.test_host`, `module.codec.formats`, `module.fs.scan`,
   `module.hash.checksum_stdin`/`digest_stdin`, `module.linux.module_plan`,
   `module.net.download_at`, `module.syntax`/`syntax.inspect`) plus 34 of the
   97 new APIs (Path byte spellings, `bytes.read_*`/`with_*`, `json.schema`,
   `sqlite.check`, crypto hmac/pbkdf2, compression compress/decompress,
   process cgroup/confinement, Float trig, FsTree/Http2/TcpConnection
   additions). Utilization is not grounds for cuts and pinned fleet
   repositories may predate new APIs; D is evidence for prioritization only.
4. **Language items are now directly evidenced.** BXSH's heuristic language
   classification had 3 D language items; Rust surface directly references 63
   items and runtime trace events add 14 `trace.*` items: language items are A
   67 / B 9 / C 69 / D 2. The 10 `language.cli.*` catalog entries are CLI help
   topics, not language constructs, and all fall C via test mentions.
5. **Extractor gap found and fixed during the audit.** With `72b4db90e`,
   `buildlib/src/buildlib/xsh/safe_extract.xsh` (status `ok`) called
   `set.empty()` but its row emitted no `module.set.empty`/any `module.set.*`
   id. The XSH captain fixed it in `257a96396` (module function ids now come
   from `checked.api_calls` mapped through the static signature table, with
   `standard_call_spans` kept for error paths and a
   `records_specialized_module_factories` test). Re-extraction with
   `257a96396` added `module.set` and `module.set.empty` (179 files: 137
   automation, 36 software, 6 donor/campaign); statuses, tiers and qualified
   fractions were unchanged. Surface rows also emit 12 `enum.*`/`error.*` ids
   outside the `xsht api summary` inventory (queryable `xsht api` items; kept
   in `api`, recorded separately, not tiered).

### Permanent tool placement

Agreed with the XSH captain and landed on PR #1699: permanent home is the XSH
repository (`xsht surface`, pinned `tools/fleet-audit/fleet-manifest.json` +
README recipe, short `docs/fleet-surface-audit.md`); Transfusion/lab keeps the
BXSH/ZXSH qualified-fraction measurement and BXSH cross-check under
`apps/bxsh/compat/fleet-audit/`. This lane made no XSH repository edits; the
driver switches to the release binary with `--xsht`/`--mode auto` once the XSH
captain publishes the merged SHA and binary.

### Gates (lane fleet-audit-rust-surface)

macOS arm64 only. This linked worktree needed both `XDG_CACHE_HOME` and
`TRANSFUSION_CACHE` pointed at `<MAIN>/.work/cache`; with only `XDG_CACHE_HOME`
set, `scripts/bootstrap-chain.sh` defaulted its cache to the worktree
`.work/cache` and the bootstrap-macho note failed (see `docs/toolchain.md`).

- Build (`sh bootstrap/buildlib-tasks build.xsh run apps/build`): `dev-store
  HIT 5e9418e7…`; `xsh` SHA-256
  `821ec04c3ed1b429ac9039c2a846edc0ab567ebb9d243290d413be77820d87ee`
  (2,757,248 B); `xsht` SHA-256
  `c5592500d8a8ef70ab196d1772922985a135334521cd0cae53ef7d1853bf2a87`
  (3,237,217 B); `stage4` SHA-256
  `c3ee21e946aedfb12469d5bb210bc942593ff98e915c6a04df65faba6e66e348`;
  std-store manifest SHA-256
  `345972e6124c3c35dcfa9df5095890a7af920673349419a5362148a933efc83d`;
  staged `sysroot.k2` SHA-256
  `76653b87d6afc0ea716b385377d17257d6b012ccf1c10673d25b5f5ae229786a`; exit 0.
- `stage4 --json check` (fresh DB, `BLOOD_STD_STORE=.work/chain/dev-std-store`,
  `BLOOD_OBJ_CACHE=0`): `ok: true`, `diagnostics: []`, exit 0.
- `stage4 --json test bxsh` (fresh DB, uncached): `picked 240`, `executed 240`,
  `cached 0`, `passed 240`, `failed 0`, `skipped 0`, `refused 0`, `exit_code 0`,
  `ok: true`.
- Scripts: `rust_surface_inventory.py` ran end to end in surface mode over
  3,546 files (345.1 s, 0 tool errors, 2,778 ok / 766 check_error / 2
  parse_error); `rust_tier_analysis.py` ran end to end over 1,172 items and
  17,829 native tests; negative control `--mode surface` against the stale
  surface-less binary exited 1 with `xsht surface is not available: xsht:
  unknown command 'surface'`. Recorded in `results-rust/gates.json`.
- No `apps/bxsh/src/` changes, so the full S1/x12a/argv/protected strict-882
  sweep was not rerun (prior baseline retained in `results/gates.json`).

### Standards gate (lane fleet-audit-rust-surface)

`standards select --base 84c2208b` selected `cli-interrupt`, `design-cli`,
`executable-contracts`, `lifecycle-concurrency`, `python`, `typed-values`.
The gate brief for the committed change was reviewed directly (delegated
worker; the review worktree was retired). Disposition is recorded in
`results-rust/gates.json` and mirrors the earlier lane: `typed-values` is
handled at the external `xsht` protocol boundary in the untyped audit scripts;
`python` keeps the existing unannotated Python 3.9 style (no formatter; no
`ty`/`ruff` pinned; `python3 -m py_compile` and end-to-end runs verify
syntax); `cli-interrupt`/`design-cli` apply as considerations only (research
drivers with disposable scratch); `executable-contracts` and
`lifecycle-concurrency` are skips (prose is evidence/recipe backed by executed
checks; subprocesses are bounded and joined in a context manager).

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
re-run above for the selection-bias matrix (Rust surface accepts 1,639 of
2,367 BXSH-refused files cleanly, 69.24%).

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
