# XSH fleet surface audit

Scope: **macOS arm64 only**. This audit combines a static inventory of pinned
fleet repositories using BXSH's frontend/checker/typed IR (`xsht surface`), the
pinned reference API inventory (`xsht api`, XSH target pin `6aa5a740`), and
runtime frequency from reference `xsht trace --raw --trace-format jsonl` over
the five Repomod workloads, D10 Buildlib `ci_filter` workloads, and small
buildlib/usr entry workloads. The BXSH-frontend inventory and tier/qualified-
fraction numbers below are retained as a **cross-check only**; the
Rust-authoritative re-run section immediately follows and quantifies their
selection bias. Receipts and reproduction commands live in
[apps/bxsh/compat/fleet-audit/README.md](../apps/bxsh/compat/fleet-audit/README.md).

## Rust-authoritative re-run (lane fleet-audit-rust)

Published from `lane/fleet-audit-rust` (base `origin/main` `7bea17a7`); the XSH
repository was read-only and unmodified, no fleet repository was modified, no
roadmap/TODO/pin edits, no PR. Receipt and reproduction commands:
[`apps/bxsh/compat/fleet-audit/README.md`](../apps/bxsh/compat/fleet-audit/README.md);
results: [`results-rust/`](../apps/bxsh/compat/fleet-audit/results-rust/).

- **Extractor state.** The XSH captain (`b559b4e3`, reply `b439c61f` at
  2026-12-26T16:52Z) accepted the requested command shape and permanent
  placement: `xsht surface --format jsonl <file>...` emits one JSON object per
  file (`file`, `repo`, `status` = `ok`/`parse_error`/`check_error`,
  `diagnostics` stable codes with severity, `imports`, `deps`, `api` canonical
  ids with kind/count, `language`, `effects`, `type_forms`), exit 0 when all
  rows emit, plus `--root`/`--manifest`; ids are the `xsht api summary`
  namespace (`module.*`, `method.<Receiver>.*`, `record.*`, `language.<group>.*`,
  ...); status codes mirror `xsht check --format json`. `xsht surface` is not
  on a branch yet (next PR after an XLD-blocking runtime fix). The local
  prebuilt `<XSH>/target/release/xsht` (SHA-256 `198f731943fb1d02...`, built
  2026-12-24 21:55) has no `surface` command (`unknown command`), also lacks
  master's `module-graph`, and predates master `96ab6516f`: it reports 556
  module functions / 286 methods versus master-reported 570 / 299. A refreshed
  binary with `xsht surface` is required for the authoritative usage run; the
  approved fallback used per-file `xsht check --format json` status plus
  `xsht api summary`/`xsht api` inventory.
- **Manifest and coverage.** [`fleet-manifest.json`](../apps/bxsh/compat/fleet-audit/fleet-manifest.json)
  pins 25 repositories (24 fleet + `xsh` reference analysed separately) with
  exact revisions, trees, roles and 3,547 fleet `.xsh` files. Runtime staging
  recorded 22 pin-matched repos (3,506 files), one drifted non-git snapshot
  (`xinfer`, observed `worktree:6268d798…` vs pinned `worktree:c8ad665f…`, 40
  files) and one missing checkout (`mdevd-rs`, 1 file
  `examples/xinit-mdevd.xsh`). Rust extraction covered **3,546 of 3,547** files
  (3,506 pinned-match + 40 drifted).
- **Rust status (fallback; surface absent).** **2,532 ok (71.41%)**, **1,012
  check_error (28.53%)**, **2 parse_error (0.06%)**, 0 tool errors. Pinned-match
  subset: 2,520 ok / 984 check_error / 2 parse_error; drifted `xinfer`: 12 ok /
  28 check_error. By role: automation 800/1,401 ok; software 1,460/1,855 (plus
  the 1 missing file); donor 199/201; campaign 73/89 plus 2 parse errors. Top
  entry-first refusal codes (1,014 refused files): `check.unknown-module` 639,
  `check.unknown-namespace` 245, `check.missing-module-doc` 36, `check.const`
  27, `check.unknown-type` 20, `check.unknown-module-api` 14,
  `check.positional-error-arguments` 11; the only parse failures are 2
  `lex.invalid-escape` files (`transfusion` standalone reject cases).
  Diagnostic-code totals (all diagnostics including loaded imports) lead with
  `check.unresolved-name` 927 files / 17,856 occurrences,
  `check.unknown-module` 915 / 3,154, `check.unknown-namespace` 417 / 8,021,
  `check.match-value-exhaustive` 318 / 2,339, `check.type-mismatch` 283 /
  2,012, `check.pattern-type` 257 / 1,836; per-entry checks count loaded-module
  diagnostics against the entry.
- **Cross-check vs BXSH — selection bias.** Over the 3,546 matched files:
  BXSH accepted 1,179 → Rust ok 1,139 (96.61%) / check_error 40; BXSH checked
  lower-refused 141 → 130 ok (92.20%) / 11; BXSH check_refused 968 → **929 ok
  (95.97%)** / 39; BXSH parse/load_refused 1,258 → **334 ok (26.55%)** / 922
  check_error / 2 parse_error. BXSH's 1,321 checked files (1,320 matched; Rust
  ok 1,269 = 96.14%) therefore omitted **1,393 of 2,367 BXSH-refused files
  (58.85%)** that Rust accepts cleanly; Rust clean coverage is **2,532/3,546
  (71.41%)** versus BXSH's 1,321 checked (37.2%) / 1,180 lower-ok (33.3%). Of
  the 1,258 BXSH parse/load-refused files, Rust **parses 1,256** (only 2 lex
  errors) and **checks clean 334** (922 fail later check); 929/968 BXSH
  check-refused and 130/141 lower-only-refused are clean. The pinned-reference
  (`6aa5a740`) fallback had accepted 673 of those 2,367; all 673 are still ok
  and the newer built binary accepts 720 more (1,393 total; version drift
  disclosed).
- **Rust API inventory (built binary).** 45 modules, 556 module functions (575
  overloads), 29 receivers, 286 methods (296 overloads), 111 records, 147
  language items = **1,145 queryable items** vs pinned `6aa5a740` 1,075:
  **+70** (24 module functions, 46 methods), 0 removed. New receivers `FsFile`
  (9), `FsTree` (5), `Http2Connection` (10), `HttpStream` (3); new methods on
  `Int` (6), `ProcessHandle` (5), `TcpConnection` (5), `Float` (3). `xsht api`
  query status: 1,090 exact, 45 module rows not queried, 10 constructor-alias
  selectors unqueryable. The inventory is older than master `96ab6516f`
  (reported 570 functions / 299 methods) and must be rerun with the refreshed
  binary.
- **Re-tier and qualified fractions — blocked on `xsht surface`.** Authoritative
  usage fields (api/imports/deps/language/effects/type_forms) await the
  command. A provisional preview over the Rust inventory with BXSH-inherited
  usage (`results-rust/provisional-tier-preview/`, `provisional: true`) gives
  Tier A 459, B 179, C 443, D 64 (BXSH baseline 459/179/425/12; +52 new items
  land D, +18 new methods C via frozen test mentions) and approximate qualified
  fractions A 9.64% (3,983 estimated tests, 384 protected), B 23.28% (1,392,
  324), A+B 13.17% (5,375, 708), C 1.40% (12,454, 174), all 4.95% (17,829, 882)
  versus BXSH baseline A 9.50%, B 23.28%, A+B 13.03%, C 1.40%, all 4.95%
  (test-tier mapping shifts 57 tests A→C). **This preview is not
  Rust-authoritative and must not be used as fleet requirements.** **ZXSH: not
  measured** (no ZXSH qualification data exists in receipts/docs/roadmap). An
  authoritative tier table, BXSH qualified fractions per tier, and tier
  blockers await the `xsht surface` run; the BXSH tier/fraction tables below
  remain the BXSH-derived cross-check.
- **Permanent tool placement (agreed with XSH captain).** The XSH repository
  becomes the permanent home for `xsht surface`, the pinned
  `tools/fleet-audit/fleet-manifest.json` + recipe and a short
  `docs/fleet-surface-audit.md`; Transfusion/lab keeps the BXSH/ZXSH
  qualified-fraction measurement and the BXSH cross-check under
  `apps/bxsh/compat/fleet-audit/`. No XSH repository edits were made; this
  lane's driver (`rust_surface_inventory.py --mode auto`) runs `xsht surface`
  automatically once a binary with the command lands.
- **Gates.** macOS arm64 only: `stage4 --json check` `ok: true`, `diagnostics:
  []`; `stage4 --json test bxsh` fresh DB uncached `232/232 passed` (`cached 0`,
  `failed 0`, `skipped 0`, `refused 0`); `rust_surface_inventory.py` ran end to
  end over 3,546 files; negative control (`--mode surface` on the surface-less
  binary) exited 1 as expected; mock `xsht surface` protocol test exited 0.
  Details/digests in `results-rust/gates.json` and the README gates section.
  No `apps/bxsh/src/` changes, so the full S1/x12a/argv/strict-882 sweep was
  not rerun (prior baseline retained).

## Headline numbers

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
Rust-authoritative re-run above for the selection-bias matrix (Rust accepts
1,393 of the 2,367 files BXSH refused to check or lower).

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
they are the BXSH baseline/cross-check until `xsht surface` enables the
Rust-authoritative re-tier (see the provisional preview above, explicitly not
authoritative). Tiers are per queryable API item (1,075 items). Basis: Tier A = statically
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

## Amplification blockers (frontier first causes, 882 protected baseline)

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

## Findings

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

- **Rust-authoritative re-run blocked on `xsht surface`:** the local prebuilt
  `xsht` lacks the command (XSH captain's next PR); authoritative usage fields,
  re-tier, per-tier qualified fractions and tier blockers are not recomputed
  yet. The provisional preview is non-authoritative. The built binary also
  predates XSH master `96ab6516f` (inventory 1,145 vs reported 1,172; lacks
  `module-graph` and Path byte/`bytes.read_le` APIs).
- **Staging gaps:** `mdevd-rs` local checkout missing (1 fleet file skipped);
  `xinfer` non-git snapshot drifted from its pinned digest (40 files extracted
  and flagged `pin_match=no`); all other 22 repos staged at exact pins (3,506
  files). Fallback status uses entry-level `xsht check`, so loaded-module
  diagnostics count against the entry and no per-file api/imports/deps/
  constructs/effects/type_forms exist until `xsht surface`.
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
- Language reference items are heuristic; Tier D language items and test-tier
  denominators are estimates, not measured per-test API attribution.
- Core utilities/applets and dev-infra tests map to Tier C by default; no
  conclusive fleet automation invocation of XSH core applets was observed.
- Independent review round 1 findings (Path/Option receiver join, per-entry
  reference fallback, Tier A blocker counts, dependency dedupe, List.join,
  fs distinct files, inventory selectors) were addressed before re-pushing;
  the updated receipt and `results/` carry the corrected numbers. Independent
  re-review by the captain is pending (no PR opened, no roadmap/TODO/pin edits).
