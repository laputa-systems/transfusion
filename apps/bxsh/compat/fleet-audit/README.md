# XSH fleet surface audit (bxsh lane, fleet-surface-audit)

Scope: **macOS arm64 only** (`aarch64-apple-darwin`). Linux/musl/ELF results
are not claimed. Bounded research campaign: static surface extraction through
BXSH's frontend/checker/typed IR, runtime API frequency through the pinned Rust
XSH reference tracer, tier classification A/B/C/D, a BXSH qualification metric
on the strict protected baseline, and amplification-blocker findings. No
roadmap/TODO/pin changes and no fleet repository modifications were made.

## Branch / tree

- Base: `origin/main` `052413b32291f3335650ed22838dbfd2af6a60ea`; branch
  `lane/fleet-surface-audit`.
- New audit export in `apps/bxsh/src/surface.blood` and dispatch/help in
  `apps/bxsh/src/bxsht_runner.blood` (`xsht surface [PATH...]`). The export
  walks the existing Program AST after load/check/lower/verify and emits one
  JSON line per entry file; it adds no evaluator fallback and does not change
  `xsh` runtime behavior.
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
| `xsh` | 2,508,656 | `ce26b6f1814b0067deaa27d1ae0dd4584cc003381200e20bb0133bd604c68bbf` |
| `xsht` | 2,972,161 | `773a96815086c08fd48bd3009b11023a8de9ad756c1343d1c30c066b474f3940` |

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
`results/api-inventory.jsonl.gz` (per-item effects/tags; 824 exact, 46 matches,
146 missing mostly language keyword selectors, 59 unqueryable constructor rows).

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
  --results apps/bxsh/compat/fleet-audit/results

# 7. Tiers, qualification metric, blockers, xsh reference summary
python3 apps/bxsh/compat/fleet-audit/analyze_surface.py \
  --results apps/bxsh/compat/fleet-audit/results \
  --inventory-dir apps/bxsh/compat/inventory \
  --frontier apps/bxsh/compat/frontier/frontier.tsv.gz \
  --baseline apps/bxsh/compat/frontier/baseline.json \
  --xsh-source <MAIN>/.work/xsh-ref \
  --scratch .work/tmp/fleet-audit
python3 apps/bxsh/compat/fleet-audit/xsh_reference.py \
  --out apps/bxsh/compat/fleet-audit/results/xsh-reference.json
```

`static_inventory.py stage` verifies each git revision/tree and stages only
tracked `.xsh` files plus `xsht-config.ini` via batched `git archive` (no fleet
working-tree writes; non-git trees snapshot `.xsh` + config only).
`runtime_trace.py` stages the D10 pins `stuff 3bc0b34c…` and
`buildlib 57aabfcf…` from their repositories and verifies the recorded archive
tar SHA-256 digests. Reference `xsht trace` does not read `xsht-config.ini`
project roots, so the tracer is launched with `XSH_MODULE_PATH` set to the
pinned tree's module root (for Repomod: `<stuff-d10>/xsh`; for `tasks.xsh`:
`<buildlib-d10>/src/buildlib/xsh`) and the D10 ci_filter fixtures live in the
sandbox work directory. Raw traces stay in `.work/tmp/fleet-audit-runtime`;
only aggregate counts and sanitized workload metadata are committed.

## Static inventory results

Detailed files: `results/static-repo-summary.tsv`,
`results/static-summary.json`, `results/static-api-usage.tsv`,
`results/static-constructs.tsv`, `results/static-caps.tsv`,
`results/static-refusals.tsv`, `results/static-unknown-api.tsv`,
`results/static-files.tsv.gz`, `results/staged-repos.tsv`,
`results/reference-fallback.tsv`, `results/xsh-reference.json`.

- 3,547 files across 24 staged non-reference repos (xsh separate: 3,931 file
  pin at `12107b5f`; frozen reference source `6aa5a740` has 3,630 `.xsh` files
  and 17,829 native test bodies).
- File outcomes: **checked 1,312 (37.0%)**, **check_refused 977 (27.5%)**,
  **load/parse_refused 1,258 (35.5%)**. Checked lower/verify: **lower_ok 1,137**,
  **lower_unsupported 174**, **invalid IR 1**.
- 504 distinct standard API ids referenced by the parseable subset: 335
  module-function ids, 138 method ids, 31 record ids (plus module derivations
  in the tier table). Unknown/unresolved syntactic references are kept in
  `static-unknown-api.tsv` as a checker-gap diagnostic.
- Transitive dependencies through imported modules (BXSH loader-resolved file
  closure per entry, including direct and transitive imports): 1,410 of 3,547
  files load dependencies, with 7,244 dependency references to 697 unique
  dependency files; top referenced dependencies are `./src/contracts/failure.xsh`
  (208 files), `./pm/types.xsh` (185), `./pm/util.xsh` (175),
  `./pm/recipe_hooks.xsh` (130), `./xsh/fleet/intent.xsh` (126). Per-file
  imports/deps are in `results/static-dependencies.tsv.gz`; repository and file
  summaries are in `results/static-dependency-summary.{tsv,json}`,
  `results/static-dependency-files.tsv`, `results/static-imports.tsv`.
- Constructs and capabilities are aggregated in `static-constructs.tsv` and
  `static-caps.tsv`; all seven effect families appear in static capability
  clauses: error 743 files, fs 694, process 397, env 330, time 154, io 110,
  net 100.
- Refusal causes (top): `load.file-not-found` 1,022,
  `parse.unexpected-token` 234, `check.display-conversion` 231,
  `check.unknown-method` 190, `check.unknown-module-api` 145,
  `check.unresolved-name` 106, `check.unknown-type` 76,
  `check.effect-violation` 67, `check.type-mismatch` 47,
  `check.ignored-result` 44, `lower.unsupported` 174.
- Reference fallback: of 2,410 BXSH-refused files, pinned reference accepts
  **1,290 (53.5%)** and rejects **1,120 (46.5%)** (diagnostic codes recorded in
  `results/reference-fallback.tsv`). The rejected set is dominated by newer XSH
  syntax/modules beyond target `6aa5a740`; the accepted set is BXSH frontend/
  checker gap. By role, automation is 995 refused / 567 reference-accepted /
  428 reference-rejected; software stack 1,254 / 660 / 594; donor 141 / 58 /
  83; campaign 20 / 5 / 15.

## Runtime frequency results

Files: `results/runtime-workloads.json`, `results/runtime-traces.tsv`,
`results/runtime-api-counts.tsv`, `results/runtime-summary.json`.

11 traced workloads, 52,432 trace events, 14,476 call events, **42 distinct
API ids** observed. All workloads matched their expected exit status; all five
Repomod workloads and all three ci_filter workloads matched the recorded
reference stdout/stderr bytes (`stdout_match`/`stderr_match` true).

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
`method.List.join` 39; `module.regex.compile` 36; `method.Set.to_list` 34;
`module.toml.declared_keys` 32.

Not traced: full Buildlib CI suites (network/gh/process effects), the 17,829
native test bodies, and fleet scripts requiring external CLIs or credentials.
`xsht trace` adds overhead; no timing conclusions are drawn from trace counts.

## Tier classification and qualification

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
| A | 411 | 180 | 118 | 20 | 32 | 61 |
| B | 170 | 127 | 23 | 11 | 8 | 1 |
| C | 482 | 217 | 99 | 80 | 4 | 82 |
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
| A | 3,953 | 382 | 9.66% |
| B | 1,395 | 324 | 23.23% |
| A+B | 5,348 | 706 | 13.20% |
| C | 12,481 | 176 | 1.41% |
| all | 17,829 | 882 | 4.95% |

Subsystem baseline (measured): `tests/xsh` 818/6,032 (13.56%),
`core/tests` 40/10,374 (0.39%), `dev/tests` 20/1,216 (1.64%), other 4/207
(1.93%). API-item proxy: protected-test mentions cover 244/411 Tier A items
(59.4%), 75/170 Tier B (44.1%), 206/482 Tier C (42.7%), 0/12 Tier D.

Top blockers (frontier first causes, non-matching 16,947): lower.unsupported
9,231 (NK_CALL 7,167, NK_SPAWN 1,217, NK_SPREAD 133, NK_RUN 123, NK_PIPE 120,
NK_IS 146, NK_PAT 78, NK_YIELD 43, NK_TRY 41, NK_IDENT 37, NK_WITH 22),
passed-to-failed 3,518, check.type-mismatch 2,384, check.display-conversion
595, check.unknown-field 591, check.unresolved-call 151, skipped-to-failed 106,
check.unresolved-name 92, check.slice-type 69, check.unknown-method 48,
check.unknown-type 46. See `results/blockers.tsv` for tier A/B/C splits.

## Findings

1. Fleet automation statically uses 314 API ids / 32 of 45 modules; the
   software stack brings that to 40/45 modules (A+B). Runtime on 11 workloads
   is concentrated in 42 APIs, dominated by Path/Str/List/Map/Regex/Bytes/Fs.
2. BXSH frontend/checker covers only 37.0% of pinned fleet `.xsh` files
   cleanly; refusal is dominated by `load.file-not-found` 1,022 and parser
   gaps, and 53.5% of refused files are accepted by pinned reference (BXSH
   gaps), while 46.5% are rejected by pinned reference as well (fleet repos
   ahead of target pin `6aa5a740`).
3. Amplification is primitive-shaped: two lowering features (standard module
   call lowering and spawn/wait) block 8,384 of 16,947 non-matching tests
   (49.5%); evaluator outcome parity (3,518) and checker type/display/field
   conversion (3,570 combined) follow.
4. Redundancy / alternate implementation candidates: `fs` module vs `FsRoot`
   methods, `hash` vs `Bytes` digest methods, `codec` vs `json`/`toml`/`ini`/
   `csv`, `path` vs 50 `Path` methods, `map`/`set` modules vs collection methods;
   `patch` is only exercised outside fleet automation/software and `syntax` has
   no observed consumer.
5. Deprioritization candidates are the 12 Tier D items; because "do not cut
   features solely on current utilization" applies, D is evidence for
   challenging/deprioritizing, not a removal recommendation.

## Gates

Run after final changes (macOS arm64, shared cache, verified dev-store entry):

- Build: `dev-store HIT 5e9418e7…`, `xsh`/`xsht` digests above; audit scripts
  ran end to end (static 3,547 files, runtime 11 workloads, reference fallback
  2,410 files, tier analysis).
- `stage4 --json check` (fresh DB, `BLOOD_OBJ_CACHE=0`): `ok: true`,
  `diagnostics: []`.
- `stage4 --json test bxsh` (fresh DB, uncached): `picked 228`, `executed 228`,
  `cached 0`, `passed 228`, `failed 0`, `skipped 0`, `refused 0`,
  `exit_code 0`, `ok: true`.
- S1 oracle (`scripts/oracle.py verify`, reference dir `<MAIN>/.work/ref`):
  `pass: true`, `problems: []`, `verdicts: {"match": 7}`.
- x12a parity (`apps/bxsh/parity/x12a-selection.tsv`): `pass: true`,
  `problems: []`, `verdicts: {"match": 2}`.
- x10cli argv parity (`apps/bxsh/parity/x10cli-argv-selection.tsv`):
  `pass: true`, `problems: []`, `verdicts: {"match": 12}`.
- Protected scoped strict-882 sweep (231 baseline files from
  `apps/bxsh/compat/frontier/baseline.json`, jobs 8, timeout 10, memory 512,
  `.work/frontier/fleet-audit-protected`): `problems: []`, `protected: count
  882, matched 882, regressed []`; scope totals reference 2,561, matched 1,011
  (1,010 passed + 1 timed_out), refused 0, differ 1,550 (elapsed 494.4 s).
  Summary in `results/gates.json` and `results/gates/protected-sweep.json`; raw
  gate receipts live in disposable `.work/tmp`.
- Standards gate (`standards select --base 052413b3`): selected
  `cli-interrupt`, `design-cli`, `executable-contracts`, `lifecycle-concurrency`,
  `os-boundaries`, `platform`, `portability`, `python`, `typed-values`;
  `standards gate --base 052413b3` produced a review brief that the delegated
  worker reviewed directly (no separate reviewer under the campaign policy) and
  its detached worktree was retired. Recorded considerations not applied to
  keep the audited binaries/gates unchanged: `xsht surface` has no top-level
  help entry or example (`design-cli`), audit scripts have no SIGINT handling
  (`cli-interrupt`) and mostly lack Python annotations (`python`); audit scripts
  are deterministic and re-runnable, and only write results after completion;
  macOS-only sandbox/PATH use is the documented campaign scope (`portability`).

## Limitations / gaps

- macOS arm64 only; Linux/musl/ELF deferred and unqualified.
- `xsh` reference repository (3,931 files) was not BXSH-extracted; it is
  recorded separately in `results/xsh-reference.json` (pin + frozen inventory +
  protected baseline by root). BXSH extraction covers 3,547 non-reference files.
- 1,258 parse/load-refused files contribute no API ids and 977 check-refused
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
