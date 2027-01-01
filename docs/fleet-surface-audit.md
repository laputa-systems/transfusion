# XSH fleet surface audit

Scope: **macOS arm64 only**. This audit combines the authoritative static
inventory of pinned fleet repositories from the Rust XSH frontend (`xsht
surface`, XSH PR #1699) with the pinned reference API inventory (`xsht api`,
XSH target pin `6aa5a740`) and runtime frequency from reference `xsht trace
--raw --trace-format jsonl` over the five Repomod workloads, D10 Buildlib
`ci_filter` workloads, and small buildlib/usr entry workloads. The earlier
BXSH-frontend scan and the BXSH-derived tier/qualified-fraction numbers below
are retained as a **cross-check only**; the Rust-authoritative re-run section
immediately follows and quantifies their selection bias. Receipts and
reproduction commands live in
[apps/bxsh/compat/fleet-audit/README.md](../apps/bxsh/compat/fleet-audit/README.md).

## Rust-authoritative re-run (lane fleet-audit-rust-surface)

Published from `lane/fleet-audit-rust-surface` (base `origin/main` `84c2208b`);
the XSH repository was read-only and unmodified, no fleet repository was
modified, no roadmap/TODO/pin edits, no PR. Receipt and reproduction commands:
[`apps/bxsh/compat/fleet-audit/README.md`](../apps/bxsh/compat/fleet-audit/README.md);
results: [`results-rust/`](../apps/bxsh/compat/fleet-audit/results-rust/). This
round replaces the earlier fallback round (`lane/fleet-audit-rust`, merged at
`84c2208b`) with extraction from the Rust XSH frontend.

- **Extractor state and placement.** The XSH captain (`b559b4e3`, replies to
  request `9674b09c` on 2026-12-26 at 16:52Z, 17:54Z and 17:56Z) accepted the
  requested shape and placement. `xsht surface --format jsonl FILE...` (or
  `--root DIR`) emits one JSON object per file (`file`, `status` =
  `ok`/`parse_error`/`check_error`, `diagnostics` `[{code,severity}]` with
  `xsht check --format json` codes, `imports`, `deps`, `api`
  `[{id,kind,count}]` canonical ids, `language` `[{id,kind}]` construct+
  effect tags, `effects`, `type_forms`), exit 0 when every file produced a
  row and exit 2 only on tool/argument/config/discovery failure; `repo` is
  omitted and joined from the manifest. It landed on PR
  `laputa-systems/xsh#1699` (`feat/xsht-surface`) at commits `72b4db90e`,
  `9086e8b4b` (pinned `tools/fleet-audit/fleet-manifest.json`, schema
  `xsh-fleet-surface/manifest/v1`, same 25 pins/roles; README recipe and
  short `docs/fleet-surface-audit.md`) and `257a96396` (specialized module
  factories fix) on base `cbfcff179`; CI was still running and the merged
  SHA/release binary are pending. Extraction used the temporary macOS arm64
  branch debug build `<XSH>/target/xsht-surface-257a96396` (SHA-256
  `20f1f3f375311bf059c4633ba8850fbc57be1b772b0c658e06073361358db01a`,
  210,200,208 bytes; the first pass with `72b4db90e` missed `set.empty`/
  `map.empty` module ids and was re-extracted after the `257a96396` fix); the
  stale prebuilt `<XSH>/target/release/xsht`
  (`198f7319…`) predated master and lacked `surface`/`module-graph`, so the
  earlier fallback numbers are superseded (246 files flipped `check_error ->
  ok` under the surface binary, 0 reversed: stuff 223, xsqlite 14, xd 6, usr 2,
  laputa 1).
- **Manifest and coverage.** [`fleet-manifest.json`](../apps/bxsh/compat/fleet-audit/fleet-manifest.json)
  pins 25 repositories (24 fleet + `xsh` reference separately), 3,547 fleet
  `.xsh` files. Runtime staging: 22 pin-matched repos (3,506 files), one
  drifted non-git snapshot (`xinfer`, observed `worktree:6268d798…` vs pinned
  `worktree:c8ad665f…`, 40 files, `pin_match=no`), one missing checkout
  (`mdevd-rs`, 1 file `examples/xinit-mdevd.xsh`). Extraction covered
  **3,546 of 3,547** files.
- **Rust-authoritative status.** **2,778 ok (78.34%)**, **766 check_error
  (21.60%)**, **2 parse_error (0.06%)**, 0 tool errors. Pinned-match subset:
  2,766 ok / 738 check_error / 2 parse_error; drifted `xinfer`: 12 ok / 28
  check_error. By role: automation 1,025/1,401 ok (73.16%); software
  1,481/1,855 (79.84%); donor 199/201 (99.00%); campaign 73/89 (82.02%, plus 2
  parse errors). Top entry-first refusals (768 files): `check.unknown-module`
  414, `check.unknown-namespace` 245, `check.missing-module-doc` 36,
  `check.const` 27, `check.positional-error-arguments` 11,
  `check.unknown-type` 7, `check.unknown-module-api` 6; only parse failures
  are 2 `lex.invalid-escape` (`transfusion` standalone reject cases).
  Diagnostic-code totals across entries lead with `check.unknown-module` 690
  files / 5,785 occurrences, `check.unresolved-name` 689 / 15,585,
  `check.unknown-namespace` 417 / 8,021, `check.match-value-exhaustive` 304 /
  1,265, `check.type-mismatch` 267 / 1,991.
- **Cross-check vs BXSH — selection bias.** Over 3,546 matched files: BXSH
  accepted 1,179 → Rust ok 1,139 (96.61%) / check_error 40; BXSH checked
  lower-refused 141 → 130 ok (92.20%) / 11; BXSH check_refused 968 → **941 ok
  (97.21%)** / 27; BXSH parse/load_refused 1,258 → **568 ok (45.15%)** / 688
  check_error / 2 parse_error. BXSH's 1,321 checked files (1,320 matched; Rust
  ok 1,269 = 96.14%) omitted **1,639 of 2,367 BXSH-refused files (69.24%)**
  that Rust accepts cleanly (1.39× its matched lower-ok set); Rust clean
  coverage **2,778/3,546 (78.34%)** vs BXSH's 1,321 checked (37.2%) / 1,180
  lower-ok (33.3%). Of the 1,258 BXSH parse/load-refused files, Rust parses
  1,256 (only 2 lex errors) and checks clean 568; 941/968 BXSH check-refused
  and 130/141 lower-only-refused are clean.
- **Rust API inventory (built binary).** 45 modules, 570 module functions (589
  overloads), 30 receivers, 299 methods (309 overloads), 111 records, 147
  language items = **1,172 queryable items** vs pinned `6aa5a740` 1,075:
  **+97** (38 module functions, 59 methods), 0 removed. New receivers `FsFile`
  (9), `FsTree` (5), `Http2Connection` (10), `HttpStream` (3), `SharedMap`
  (8); new methods on `Int` 6, `ProcessHandle` 5, `TcpConnection` 5, `Path` 5,
  `Float` 3. `xsht api` query status: 1,116 exact, 45 module rows not queried,
  11 constructor-alias selectors unqueryable. The 97 new items land A 14 / B
  40 / C 9 / D 34.
- **Surface usage aggregates.** 761 distinct API ids referenced (749 inventory
  items + 12 non-inventory `enum.*`/`error.*` ids): 383 module functions, 243
  methods, 63 language items, 43 modules, 17 records (plus 7 enums, 5 errors);
  43 of 45 modules have direct references (`module.set`/`module.set.empty` now
  directly referenced in 179 files: 137 automation, 36 software, 6
  donor/campaign; `module.error` C, `module.syntax` D). 2,486 files import resolved source
  files with 28,339 transitive dependency references to 1,257 unique
  dependency files (top: `stuff/xsh/fleet/intent.xsh` 423,
  `laputa/pm/types.xsh` 339, `laputa/pm/util.xsh` 328,
  `stuff/xsh/repomod/casefold.xsh` 279). 85 construct tags, 42 type forms, 7
  effect families: `fs` 2,368 files, `process` 1,427, `error` 1,383, `env`
  1,182, `time` 740, `net` 463, `io` 334. 63 language items directly
  referenced (53 A, 9 B, 1 only donor/campaign); 14 trace items A via runtime
  event kinds; 10 `language.cli.*` entries are CLI help topics (all C).
- **Authoritative tiers (1,172 items).** Same tier rules as the BXSH analysis;
  usage from `rust-surface-files.jsonl.gz` (cli-main reachability via deps),
  language items from direct surface `language.*` references plus runtime
  events for trace items, approximate test map from frozen `6aa5a740` source
  and `native-tests.tsv`:

| Tier | API items | module fns | methods | records | modules | language |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| A — fleet automation | **508** | 212 | 189 | 6 | 34 | 67 |
| B — Laputa software stack | **214** | 141 | 46 | 11 | 7 | 9 |
| C — general-purpose | **404** | 193 | 46 | 93 | 3 | 69 |
| D — unused / no consumer | **46** | 24 | 18 | 1 | 1 | 2 |

  Modules: A (34) `applet archive bytes cli codec compression cpu csv diff dns
  env fs hash io json linux map module net path process random regex set shlex
  sqlite system test time toml tui unix user yaml`; B (7) `crypto elf group
  patch ssh template utils`; C (3) `error ini mime`; D (1) `syntax`. Vs BXSH
  baseline (459/179/425/12 over 1,075): common items move B→A 28, C→A 22,
  C→B 18, A→C 15, B→C 8, A→B 5, A→D 1; new items A 14 / B 40 / C 9 / D 34.
  Module moves: `diff`, `dns`, `map` → A; `patch` → B; `error` → C.
- **Qualified fractions (strict protected baseline 882/17,829; test-tier
  denominators are estimates):** A **13.86%** (708/5,108; BXSH baseline 9.50%),
  B **14.67%** (103/702; baseline 23.28%), A+B **13.96%** (811/5,810;
  baseline 13.03%), C **0.59%** (71/12,019; baseline 1.40%), all **4.95%**
  (882/17,829). Denominators shift (A +1,068, B −690, C −378; 1,901 test rows
  changed tier) from module/method tier moves under Rust usage. API-item
  proxy (protected mentions): A 317/508 (62.4%), B 87/214 (40.7%), C 133/404
  (32.9%), D 0/46. **ZXSH: not measured** (no qualification data exists).
- **Amplification blockers.** Overall 16,947 non-matching rows unchanged:
  `lower.unsupported` 9,231 (54.5%; NK_CALL 7,167, NK_SPAWN 1,217, NK_SPREAD
  133, NK_RUN 123, NK_PIPE 120, NK_IS type 92), `passed-to-failed` 3,518
  (20.8%), `check.type-mismatch` 2,384 (14.1%), `display-conversion` 595,
  `unknown-field` 591, `unresolved-call` 151. Tier A (4,400 rows) leads with
  **passed-to-failed 2,241 (50.9%)**, `lower.unsupported` 952 (21.6%; NK_CALL
  502), `check.type-mismatch` 602 (13.7%), unresolved-call 145, unknown-field
  110, display-conversion 102. Tier B (599): passed-to-failed 274 (45.7%),
  type-mismatch 199 (33.2%), lower.unsupported 123 (20.5%). Tier C (11,948):
  lower.unsupported 8,156 (68.3%), type-mismatch 1,583 (13.2%),
  passed-to-failed 1,003 (8.4%).
- **Findings.** (1) Selection bias: 1,639 clean Rust files (69.24% of BXSH
  refusals) omitted from the BXSH scan; (2) authoritative usage grows Tier
  A/B (508/214) and reveals overlaps (`fs` 606 automation files vs `FsRoot`
  323 files / `FsFile` 4; `hash` 149 vs `Bytes.sha*` 72; `codec` 179 vs `json`
  507/`toml` 57/`ini` 0/`csv` 1; `path` 64 vs `Path` methods 974; `map` 1/20
  vs `Map` 795; `set` module 137 automation files, 179 files with
  `set.empty`); (3) Tier D 46 items (`module.syntax`/
  `syntax.inspect`, `module.applet.test_host`, `module.codec.formats`,
  `module.fs.scan`, `module.hash.checksum_stdin`/`digest_stdin`,
  `module.linux.module_plan`, `module.net.download_at`, `record.Uname`,
  `language.core.list-concatenation`, `language.stream.bytes-chunks`, plus 34
  new APIs: Path byte spellings, `bytes.read_*`/`with_*`, `json.schema`,
  `sqlite.check`, crypto hmac/pbkdf2, compression compress/decompress, process
  cgroup/confinement, Float trig, FsTree/Http2 additions); utilization is not
  grounds for cuts; (4) extractor gap found and fixed: with `72b4db90e`,
  `buildlib/src/buildlib/xsh/safe_extract.xsh` (ok) called `set.empty()` but
  its row had no `module.set.empty`/any `module.set.*` id while runtime trace
  recorded `module.set.empty` 2 calls in `repomod-languages`; XSH captain
  fixed it in `257a96396` (module function ids from `checked.api_calls`), and
  re-extraction added `module.set`/`module.set.empty` (179 files) with
  statuses/tiers/fractions unchanged.
- **Gates.** macOS arm64 only: `dev-store HIT 5e9418e7…`, built `xsh`
  `821ec04c…` (2,757,248 B), `xsht` `c5592500…` (3,237,217 B); `stage4 --json
  check` `ok: true`, `diagnostics: []`; `stage4 --json test bxsh` fresh DB
  uncached `240/240 passed` (`picked 240`, `executed 240`, `cached 0`, `failed
  0`, `skipped 0`, `refused 0`); `rust_surface_inventory.py` ran end to end in
  surface mode over 3,546 files; `rust_tier_analysis.py` ran end to end;
  negative control (`--mode surface` with the stale surface-less binary)
  exited 1 as expected. Details in `results-rust/gates.json` and README
  gates. No `apps/bxsh/src/` changes, so the full S1/x12a/argv/strict-882 sweep
  was not rerun (prior baseline retained).
- **Limitations.** The extraction used the PR #1699 branch debug binary; the
  merged/release binary and merged SHA are pending. `mdevd-rs` is missing
  (1 fleet file) and the `xinfer` non-git snapshot drifted (40 files,
  `pin_match=no`). Frozen test-mention map and test-tier denominators are
  from `6aa5a740`, so the 97 new APIs have no corpus mentions (their tiers
  come from Rust surface usage; D/C assignments for new APIs are provisional
  pending a refreshed test corpus). ZXSH is not measured. The `set.empty`
  static-extraction gap above needs XSH follow-up. macOS arm64 only.

## Headline numbers (BXSH-derived baseline; cross-check)

- **Reference API inventory**: 45 standard modules, 532 module functions
  (551 overloads), 240 methods (249 overloads), 111 records, 147 language
  reference items = **1,075 queryable items** at pinned XSH `6aa5a740`.
  XSH master `2be6974b1` is reported by the XSH captain as 45 modules, 570
  module functions, 299 methods, 111 records; those master numbers are reported
  from the captain note, not measured offline here (new APIs include
  `Path.name_bytes`/`ext_bytes`, `FsEntry.name_bytes`, `bytes.read_le`/
  `read_be`/`read_signed`/`with_*`/`with_bytes`, dense scalar list storage).
- **Static inventory**: 25 pinned repositories (8 automation, 14 software
  stack, 1 donor, 1 campaign, 1 reference). 24 non-reference repositories
  contain 3,547 `.xsh` files; xsh itself is recorded separately (3,931 files
  at checkout pin `12107b5f`; frozen reference source `6aa5a740` has 3,630
  `.xsh` files and 17,829 native test bodies). BXSH checked 1,321 files (37.2%),
  check-refused 968 (27.3%) and load/parse-refused 1,258 (35.5%); 1,180 checked
  files lowered and verified, 140 checked files refused lowering, 1 invalid IR.
  566 distinct standard API ids were referenced by the parseable subset, and
  1,410 files load transitive module dependencies (7,244 dependency references
  to 699 unique repo-relative dependency files).
- **Runtime**: 11 traced workloads (5 Repomod, 3 D10 ci_filter, 2 buildlib,
  1 usr) with 52,000+ trace events and 14,000+ call events; all workloads
  matched their expected exit status, and all five Repomod workloads plus all
  three ci_filter workloads were byte-identical to the recorded reference
  stdout/stderr. **42 distinct API ids** were observed at runtime (40 are
  reference inventory items; `core.print` and `core.eprint` are trace ids
  outside the inventory); the top counts are `Path.name` 4,961, `List.len`
  2,526, `Path.relative_to` 2,099, `Str.lower` 926, `Regex.matches` 791,
  `Map.get` 655, `bytes.from_text` 544.
- **Reference fallback on refused files**: each of 2,367 BXSH-refused files
  was re-checked individually with pinned reference `xsht check` and judged by
  its own exit status: **673 accepted (28.4%)** and **1,694 rejected (71.6%)**.
  Accepted splits by BXSH refusal stage: 69/1,258 load/parse-refused (5.5% —
  parser/loader gaps), 479/968 check-refused (49.5% — checker gaps), and
  125/141 lower-only-refused (88.7% — lowerer/IR gaps, including buildlib
  5/5). Reference rejections are recorded by diagnostic code only.

## Static inventory coverage and refusals (BXSH cross-check; selection-biased)

These are BXSH-frontend figures kept as the cross-check; see the
Rust-authoritative re-run above for the selection-bias matrix (Rust surface
accepts 1,639 of the 2,367 files BXSH refused to check or lower, 69.24%).

| Role | Files | Checked | Check refused | Parse/load refused | Lower ok |
| --- | ---: | ---: | ---: | ---: | ---: |
| automation (8 repos) | 1,401 | 434 | 234 | 733 | 409 |
| software stack (14 repos) | 1,856 | 753 | 591 | 512 | 637 |
| donor (big-pile-of-xsh) | 201 | 60 | 132 | 9 | 60 |
| campaign (transfusion) | 89 | 74 | 11 | 4 | 74 |
| **total** | **3,547** | **1,321** | **968** | **1,258** | **1,180** |
| reference (xsh, separate) | 3,931 | not BXSH-extracted | — | — | — |

Top BXSH refusal causes: `load.file-not-found` 1,022 files,
`parse.unexpected-token` 234, `check.display-conversion` 228,
`check.unknown-method` 190, `check.unknown-module-api` 145,
`check.unresolved-name` 106, `check.unknown-type` 76,
`check.effect-violation` 67, `check.type-mismatch` 47, `check.ignored-result` 38.
Lowering refusals after a successful check: 140 files, led by
`NK_CALL: standard module call is not lowered` (standard-module calls that the
checker knows but the lowerer does not implement); one invalid-IR file.

BXSH-required effects: capability clauses across 3,547 files are `error` (743
files), `fs` (694), `process` (397), `env` (330), `time` (154), `io` (110),
`net` (100). API-inventory effects used by automation omit `error` only because
module effects are catalogued per function; the static capability clauses show
all seven effect families are present in fleet code.

## Tier classification (API items; BXSH-derived baseline)

These tiers are derived from the BXSH scan, which saw only 1,321 checked files;
they are retained as the BXSH-derived baseline/cross-check only (the
Rust-authoritative re-tier is in the section above). Tiers are per queryable
API item (1,075 items). Basis: Tier A = statically
referenced in an automation-role repository (including check-refused syntactic
references) or observed in a traced automation workload; Tier B = not A,
statically referenced in a software-stack repository; Tier C = remaining
general-purpose surface with an approximate native-test or non-fleet reference;
Tier D = no observed fleet or approximate test consumer (candidate for
deprioritization, **not** a removal recommendation). Language reference items
are classified heuristically from AST constructs, capability clauses,
used-API effects, runtime trace event kinds and test keyword mentions; see the
`rationale` column in `results/tiers.tsv`.

| Tier | API items | module fns | methods | records | modules | language items |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| A — fleet automation | **459** | 180 | 166 | 20 | 32 | 61 |
| B — Laputa software stack | **179** | 127 | 30 | 13 | 8 | 1 |
| C — general-purpose | **425** | 217 | 44 | 78 | 4 | 82 |
| D — unused / no consumer | **12** | 8 | 0 | 0 | 1 | 3 |

Modules by tier: A (32) `applet archive bytes cli codec compression cpu csv
env error fs hash io json linux module net path process random regex set shlex
sqlite system test time toml tui unix user yaml`; B (8) `crypto dns elf group
map ssh template utils`; C (4) `diff ini mime patch`; D (1) `syntax`.

Tier D candidates (12 items): `module.syntax`,
`module.syntax.inspect`, `module.applet.test_host`, `module.codec.formats`,
`module.fs.scan`, `module.hash.checksum_stdin`, `module.hash.digest_stdin`,
`module.linux.module_plan`, `module.net.download_at`,
`language.ProcessFailure`, `language.block-parameters`,
`language.bytes-chunks`. The three language items are heuristic and need manual
confirmation before any conclusion.

## Secondary compatibility metric: BXSH qualified fraction (BXSH-derived baseline)

Measured numerator: strict protected baseline (882 / 17,829 native test bodies,
all `passed`, `strict-v1`). Test-tier denominator is an **estimate** from the
frozen inventory: `tests/xsh/stdlib/<module>.xsh` follows the module item tier;
other `tests/xsh/*.xsh` files follow the dominant API symbol mention tier;
`core/tests`, `dev/tests`, showcase/bench/formal are mapped to Tier C because no
fleet-automation invocation of core utilities or dev tooling was observed in
the static API inventory or runtime traces.

| Tier | Estimated tests | Protected | Qualified fraction |
| --- | ---: | ---: | ---: |
| A — fleet automation | 4,040 | 384 | **9.50%** |
| B — Laputa software stack | 1,392 | 324 | **23.28%** |
| A+B | 5,432 | 708 | **13.03%** |
| C — general-purpose | 12,397 | 174 | **1.40%** |
| all XSH parity | 17,829 | 882 | **4.95%** |

Subsystem-bucket baseline from the frozen inventory (measured protected
outcomes): `tests/xsh` (language/runtime/stdlib/tooling) 818/6,032 (13.56%),
`core/tests` (core utilities/applets) 40/10,374 (0.39%), `dev/tests` (dev
infra) 20/1,216 (1.64%), `showcase` + `bench` + `formal` (other) 4/207 (1.93%).
As a separate API-item proxy, 284/459 (61.9%) Tier A items, 81/179 (45.2%) Tier
B items, 160/425 (37.6%) Tier C items, and 0/12 Tier D items are named in at
least one strict-protected test file; this is a coverage proxy, not a claim
that the whole item is qualified.

## Amplification blockers (frontier first causes, 882 protected baseline; BXSH-derived tiers)

Overall non-matching rows (16,947):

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
lowered` **7,167** tests; `NK_SPAWN: spawn/wait forms are not lowered` **1,217**;
`NK_SPREAD` 133; `NK_RUN` 123; `NK_PIPE: where stage requires a callable` 120;
`NK_IS: type test target is not resolved` 92; `NK_PAT` 78; `NK_IS: binding
pattern` 54; `NK_YIELD` 43; `NK_TRY: retry form` 41; `NK_IDENT` 37;
`NK_WITH` 22. The two dominant primitives (standard module call lowering and
spawn/wait) account for 8,384 of 16,947 non-matching tests (49.5%).

For the estimated Tier A test surface (4,040 tests, 3,656 non-matching rows):
**`outcome/passed-to-failed` 1,646 (45.0%) is the top blocker**,
`refused/lower.unsupported` 782 (21.4%; NK_CALL 489, NK_IS binding 51,
NK_SPAWN 41, NK_SPREAD 41, NK_IDENT 33, NK_IS type 30, NK_RUN 25, NK_WITH 20,
NK_WAIT_UNTIL 19, NK_YIELD 11, NK_PAT 9, NK_CALL write 5),
`refused/check.type-mismatch` 645 (17.6%), `refused/check.unresolved-call` 145,
`refused/check.display-conversion` 117, `refused/check.unknown-field` 101,
`refused/check.slice-type` 50, `refused/check.unknown-method` 48,
`refused/check.unknown-type` 29. Tier B (1,068 non-matching rows) leads with
passed-to-failed 591 (55.3%), lower.unsupported 253, check.type-mismatch 194.
Tier C (12,223 non-matching rows) leads with lower.unsupported 8,196 (67.1%),
check.type-mismatch 1,545, passed-to-failed 1,281. Tier A qualification is
therefore gated first by evaluator outcome parity, then lowering, then checker
type/display/field conversion and unresolved-call diagnostics; lowering is
49.5% overall vs 21.4% of Tier A non-matching rows.

## Findings (BXSH-derived baseline; cross-check)

1. **The fleet uses a concentrated but broad stdlib surface.** Active
   automation statically references 361 distinct API ids (343 in reachable CLI
   closure) and 32 of 45 modules; 180 of 532 module functions are Tier A.
   Including the Laputa software stack (483 API ids) raises coverage to 40 of 45
   modules and 307 of 532 module functions (Tier A+B). Runtime frequency is far
   more concentrated: 42 API ids observed with Path/Str/List/Map/Regex/Bytes/Fs
   dominating; tracing is only on 11 workloads so static reachability remains
   the broader signal. The usr `usage --help` workload adds `io.write_stdout`
   and `List.join` calls.
2. **BXSH frontend/checker is the first fleet-adoption bottleneck.** Only
   37.2% of pinned fleet `.xsh` files check cleanly; 27.3% are check-refused and
   35.5% parse/load-refused. Per-entry reference fallback on 2,367 refused files
   accepts 673 (28.4%): 69/1,258 load/parse-refused (5.5%), 479/968 check-refused
   (49.5%), and 125/141 lower-only-refused (88.7%). The reference also rejects
   1,694 refused files (71.6%) with recorded diagnostic codes; the largest
   single BXSH refusal is `load.file-not-found` (1,022 files), followed by
   parser gaps (`parse.unexpected-token` 234) and checker conversion/method/
   module gaps (`display-conversion` 228, `unknown-method` 190,
   `unknown-module-api` 145). BXSH covers a minority of the fleet source today;
   the runtime trace on unchanged Repomod/ci_filter workloads still works
   because the reference workload graph is within the supported subset.
3. **Amplification blockers are primitive-shaped overall, tier-dependent for the fleet.**
   Two lowering primitives (`NK_CALL` standard module call lowering and
   `NK_SPAWN` spawn/wait) block 8,384 of 16,947 non-matching tests (49.5%)
   overall and dominate Tier C (8,196/12,223, 67.1%), while for Tier A the top
   blocker is evaluator outcome parity (`passed-to-failed` 1,646/3,656, 45.0%),
   then lowering (782, 21.4%), checker type mismatch (645, 17.6%), unresolved
   calls (145), display conversion (117), and unknown fields (101); Tier B
   likewise leads with passed-to-failed 591/1,068 (55.3%). Priorities: for
   fleet-critical Tier A, (1) evaluator outcome parity, (2) lowering, (3)
   checker typing/display/field diagnostics; for general Tier C surface,
   standard-module-call lowering and spawn/wait first.
4. **Redundancy / alternate-implementation candidates.** `fs` module functions
   and `FsRoot` methods overlap (277 automation files reference an `fs` module
   function directly, vs 516 function-reference file hits summed across the 42
   `module.fs.*` functions; `FsRoot.close` 123); `hash` functions overlap
   `Bytes.md5/sha1/sha256/sha512` methods; `codec` overlaps
   `json`/`toml`/`ini`/`csv`; `path` functions overlap the 50 `Path` methods
   (20 automation files reference `path.*` functions); `map`/`set` modules
   overlap `Map`/`Set` methods. Two modules are not referenced by any static
   fleet file: `patch` (only non-fleet/tests) and `syntax` (no observed
   consumer); `module.syntax` and `syntax.inspect` are the only module entries
   in Tier D.
5. **Deprioritization, not deletion.** Tier D is intentionally small (12 API
   items; 8 module functions, 1 module, 3 heuristic language items). Evidence
   is absence from fleet static/runtime use and from the approximate test mention
   map; because test mapping is approximate and ambitious XSH scope is
   intentional, D is empirical evidence for prioritizing alternatives or
   challenging features with no credible consumer, never a recommendation to cut
   features solely on current utilization. In particular `module.hash.checksum_stdin`
   and `module.hash.digest_stdin` may be exercised indirectly by shell pipelines
   not captured by the API mention map, and the three language items reflect
   observability gaps in the AST/event heuristics.

## Limitations / gaps

- **Rust-authoritative extractor is a branch build:** PR #1699 (`feat/xsht-surface`)
  was not merged when this lane extracted; the extraction binary was the
  temporary debug build `<XSH>/target/xsht-surface-257a96396` (SHA-256
  `20f1f3f3...`, base `cbfcff179` + `257a96396`). The merged SHA/release binary
  are pending; rerun `rust_surface_inventory.py --mode auto --xsht <binary>`
  when published. The stale prebuilt release binary from the earlier fallback
  round was superseded (246 files flipped `check_error -> ok`, 0 reversed).
- **Resolved extractor gap:** with `72b4db90e`, `safe_extract.xsh` called
  `set.empty()` without a `module.set.*` id; fixed in `257a96396` and the
  extraction was rerun (761 distinct API ids, 43 modules; statuses, tiers and
  fractions unchanged). Surface rows emit 12 `enum.*`/`error.*` ids outside
  the `xsht api summary` inventory: the XSH captain confirmed they are
  queryable `xsht api` items; they stay in `api`, recorded as
  `non_inventory_api_ids`, not tiered.
- **Staging gaps:** `mdevd-rs` local checkout missing (1 fleet file skipped);
  `xinfer` non-git snapshot drifted from its pinned digest (40 files extracted
  and flagged `pin_match=no`); all other 22 repos staged at exact pins (3,506
  files).
- **Frozen test corpus:** the test-mention map and native-test denominators are
  from pinned `6aa5a740` (`xsh-ref`, 17,829 tests); the 97 new APIs added to
  the Rust inventory have no corpus mentions, so their tiers come from Rust
  surface usage and their C/D assignments are provisional until the test
  corpus is refreshed. Test-tier mapping remains approximate (1,901 estimated
  test rows changed tier vs the BXSH baseline).
- **ZXSH: not measured**; no ZXSH qualification data exists in the repository.
- macOS arm64 only; Linux/musl/ELF outcomes are deferred and unqualified.
- BXSH static extraction covers 3,547 non-reference fleet files, not the 3,931
  `xsh` reference checkout files; xsh itself is recorded separately at its pin
  and via the frozen inventory (3,630 `.xsh`, 17,829 native tests).
- Parse/load-refused files contribute no API ids; check-refused files contribute
  syntactic AST ids without full type confidence. 566 API ids are therefore a
  lower bound on static fleet references. Reference fallback records per-entry
  acceptance and reference diagnostic codes, not an independent reference API
  inventory for refused files.
- Runtime tracing ran only 11 offline workloads under sandbox; full CI suites
  and 17,829 native test bodies were not traced. `xsht trace` adds overhead and
  is not used for timing conclusions. Some fleet scripts invoke external tools
  or require network/credentials and were not run.
- BXSH-baseline language reference items were heuristic (cross-check only);
  the Rust-authoritative run uses direct surface `language.*` references plus
  runtime trace events for trace items. Test-tier denominators remain
  approximate estimates, not measured per-test API attribution.
- Core utilities/applets and dev-infra tests map to Tier C by default; no
  conclusive fleet automation invocation of XSH core applets was observed.
- Independent review round 1 findings (Path/Option receiver join, per-entry
  reference fallback, Tier A blocker counts, dependency dedupe, List.join,
  fs distinct files, inventory selectors) were addressed before re-pushing;
  the updated receipt and `results/` carry the corrected numbers. Independent
  re-review by the captain is pending (no PR opened, no roadmap/TODO/pin edits).

## Blood donor mapping (preparation 2027-01)

This audit remains the XSH surface/API-usage view. The revision-bound
bidirectional Blood-donor capability map for Tier 1/2 consumers lives in
[fleet-donor-map.md](fleet-donor-map.md), generated by
[`scripts/corpus/fleet_map.py`](../scripts/corpus/fleet_map.py) from
[`corpus/blood/fleet-mapping.json`](../corpus/blood/fleet-mapping.json) and
[`corpus/blood/capabilities.json`](../corpus/blood/capabilities.json).
Candidate pairs are not drop-in claims; unaudited crypto, unconfirmed licenses
and GPL donors are study-only.
