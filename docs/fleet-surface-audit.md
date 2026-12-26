# XSH fleet surface audit

Scope: **macOS arm64 only**. This audit combines a static inventory of pinned
fleet repositories using BXSH's frontend/checker/typed IR (`xsht surface`), the
pinned reference API inventory (`xsht api`, XSH target pin `6aa5a740`), and
runtime frequency from reference `xsht trace --raw --trace-format jsonl` over
the five Repomod workloads, D10 Buildlib `ci_filter` workloads, and small
buildlib/usr entry workloads. Receipts and reproduction commands live in
[apps/bxsh/compat/fleet-audit/README.md](../apps/bxsh/compat/fleet-audit/README.md).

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
  `.xsh` files and 17,829 native test bodies). BXSH checked 1,312 files (37.0%),
  check-refused 977 (27.5%) and load/parse-refused 1,258 (35.5%); 1,137 checked
  files lowered and verified, 174 checked files refused lowering, 1 invalid IR.
  504 distinct standard API ids were referenced by the parseable subset, and
  1,410 files load transitive module dependencies (7,244 dependency references
  to 697 unique dependency files).
- **Runtime**: 11 traced workloads (5 Repomod, 3 D10 ci_filter, 2 buildlib,
  1 usr) with 52,000+ trace events and 14,000+ call events; all workloads
  matched their expected exit status, and all five Repomod workloads plus all
  three ci_filter workloads were byte-identical to the recorded reference
  stdout/stderr. **42 distinct APIs** were observed at runtime; the top counts
  are `Path.name` 4,961, `List.len` 2,526, `Path.relative_to` 2,099,
  `Str.lower` 926, `Regex.matches` 791, `Map.get` 655, `bytes.from_text` 544.
- **Reference fallback on refused files**: 2,410 files refused by BXSH were
  re-checked with pinned reference `xsht check`: 1,290 (53.5%) are accepted by
  the pinned reference (BXSH frontend/checker gaps) and 1,120 (46.5%) are
  rejected by the pinned reference too, mostly because pinned fleet HEADs have
  moved to newer XSH syntax/modules than target pin `6aa5a740`.

## Static inventory coverage and refusals

| Role | Files | Checked | Check refused | Parse/load refused | Lower ok |
| --- | ---: | ---: | ---: | ---: | ---: |
| automation (8 repos) | 1,401 | 434 | 234 | 733 | 406 |
| software stack (14 repos) | 1,856 | 747 | 597 | 512 | 602 |
| donor (big-pile-of-xsh) | 201 | 60 | 132 | 9 | 60 |
| campaign (transfusion) | 89 | 71 | 14 | 4 | 69 |
| **total** | **3,547** | **1,312** | **977** | **1,258** | **1,137** |
| reference (xsh, separate) | 3,931 | not BXSH-extracted | — | — | — |

Top BXSH refusal causes: `load.file-not-found` 1,022 files,
`parse.unexpected-token` 234, `check.display-conversion` 231,
`check.unknown-method` 190, `check.unknown-module-api` 145,
`check.unresolved-name` 106, `check.unknown-type` 76,
`check.effect-violation` 67, `check.type-mismatch` 47, `check.ignored-result` 44.
Lowering refusals after a successful check: 174 files, led by
`NK_CALL: standard module call is not lowered` (standard-module calls that the
checker knows but the lowerer does not implement).

BXSH-required effects: capability clauses across 3,547 files are `error` (743
files), `fs` (694), `process` (397), `env` (330), `time` (154), `io` (110),
`net` (100). API-inventory effects used by automation omit `error` only because
module effects are catalogued per function; the static capability clauses show
all seven effect families are present in fleet code.

## Tier classification (API items)

Tiers are per queryable API item (1,075 items). Basis: Tier A = statically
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
| A — fleet automation | **411** | 180 | 118 | 20 | 32 | 61 |
| B — Laputa software stack | **170** | 127 | 23 | 11 | 8 | 1 |
| C — general-purpose | **482** | 217 | 99 | 80 | 4 | 82 |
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

## Secondary compatibility metric: BXSH qualified fraction

Measured numerator: strict protected baseline (882 / 17,829 native test bodies,
all `passed`, `strict-v1`). Test-tier denominator is an **estimate** from the
frozen inventory: `tests/xsh/stdlib/<module>.xsh` follows the module item tier;
other `tests/xsh/*.xsh` files follow the dominant API symbol mention tier;
`core/tests`, `dev/tests`, showcase/bench/formal are mapped to Tier C because no
fleet-automation invocation of core utilities or dev tooling was observed in
the static API inventory or runtime traces.

| Tier | Estimated tests | Protected | Qualified fraction |
| --- | ---: | ---: | ---: |
| A — fleet automation | 3,953 | 382 | **9.66%** |
| B — Laputa software stack | 1,395 | 324 | **23.23%** |
| A+B | 5,348 | 706 | **13.20%** |
| C — general-purpose | 12,481 | 176 | **1.41%** |
| all XSH parity | 17,829 | 882 | **4.95%** |

Subsystem-bucket baseline from the frozen inventory (measured protected
outcomes): `tests/xsh` (language/runtime/stdlib/tooling) 818/6,032 (13.56%),
`core/tests` (core utilities/applets) 40/10,374 (0.39%), `dev/tests` (dev
infra) 20/1,216 (1.64%), `showcase` + `bench` + `formal` (other) 4/207 (1.93%).
As a separate API-item proxy, 244/411 (59.4%) Tier A items, 75/170 (44.1%) Tier
B items, 206/482 (42.7%) Tier C items, and 0/12 Tier D items are named in at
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

For the estimated Tier A test surface (3,953 tests): `lower.unsupported` 6,318
(NK_CALL 4,901, NK_SPAWN 933, NK_SPREAD 105, NK_RUN 96, NK_PIPE 81),
`outcome/passed-to-failed` 2,324, `check.type-mismatch` 1,869,
`check.display-conversion` 550, `check.unknown-field` 465. Tier A qualification
is therefore gated first by standard-module-call lowering and spawn/wait, then
checker typing/display/field conversion, then evaluator correctness.

## Findings

1. **The fleet uses a concentrated but broad stdlib surface.** Active
   automation statically references 314 distinct API ids; 32 of 45 modules and
   180 of 532 module functions are Tier A. Including the Laputa software stack
   raises coverage to 40 of 45 modules and 307 of 532 module functions
   (Tier A+B). Runtime frequency is far more concentrated: 42 APIs observed with
   Path/Str/List/Map/Regex/Bytes.Fs dominating; tracing is only on 11 workloads
   so static reachability remains the broader signal. The usr `usage --help`
   workload adds `io.write_stdout` and `List.join` calls.
2. **BXSH's frontend is the first fleet-adoption bottleneck.** Only 37.0% of
   pinned fleet `.xsh` files check cleanly; 27.5% are check-refused and 35.5%
   parse/load-refused. On the 2,410 refused files, pinned reference accepts
   1,290 (53.5%) — those are BXSH frontend/checker gaps — while 1,120 are
   rejected by the pinned reference too, because pinned fleet repositories have
   drifted to newer XSH syntax/modules beyond target `6aa5a740`. The largest
   single refusal is `load.file-not-found` (1,022 files), followed by parser
   unfamilies (`parse.unexpected-token` 234) and checker conversion/method/
   module gaps (`display-conversion` 231, `unknown-method` 190,
   `unknown-module-api` 145). BXSH covers a minority of the fleet source today;
   the runtime trace on unchanged Repomod/ci_filter workloads still works
   because the reference workload graph is within the supported subset.
3. **Amplification blockers are single-primitive.** Two lowering primitives
   (`NK_CALL` standard module call lowering and `NK_SPAWN` spawn/wait) block
   49.5% of all non-matching tests and a comparable share of Tier A tests.
   `outcome/passed-to-failed` (evaluator) is the next largest bucket, with
   checker `type-mismatch`/`display-conversion`/`unknown-field` next. Priorities:
   (1) standard-module-call lowering, (2) spawn/wait, (3) checker display/field
   conversion and type mismatch, (4) evaluator outcome parity.
4. **Redundancy / alternate-implementation candidates.** `fs` module functions
   and `FsRoot` methods overlap (`fs` module 516 automation files, `FsRoot.close`
   123); `hash` functions overlap `Bytes.md5/sha1/sha256/sha512` methods;
   `codec` overlaps `json`/`toml`/`ini`/`csv`; `path` functions overlap the 50
   `Path` methods; `map`/`set` modules overlap `Map`/`Set` methods. Two modules
   are not referenced by any static fleet file: `patch` (only non-fleet/tests)
   and `syntax` (no observed consumer). `module.syntax` and `syntax.inspect`
   are the only module entries in Tier D.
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

- macOS arm64 only; Linux/musl/ELF outcomes are deferred and unqualified.
- BXSH static extraction covers 3,547 non-reference fleet files, not the 3,931
  `xsh` reference checkout files; xsh itself is recorded separately at its pin
  and via the frozen inventory (3,630 `.xsh`, 17,829 native tests).
- Parse/load-refused files contribute no API ids; check-refused files contribute
  syntactic AST ids without full type confidence. 504 API ids are therefore a
  lower bound on static fleet references. Reference fallback records acceptance
  and reference diagnostic codes, not an independent reference API inventory for
  refused files.
- Runtime tracing ran only 11 offline workloads under sandbox; full CI suites
  and 17,829 native test bodies were not traced. `xsht trace` adds overhead and
  is not used for timing conclusions. Some fleet scripts invoke external tools
  or require network/credentials and were not run.
- Language reference items are heuristic; Tier D language items and test-tier
  denominators are estimates, not measured per-test API attribution.
- Core utilities/applets and dev-infra tests map to Tier C by default; no
  conclusive fleet automation invocation of XSH core applets was observed.
- Independent review of this audit is pending; the captain has been asked to
  spin a review thread after push (no PR opened, no roadmap/TODO/pin changes).
