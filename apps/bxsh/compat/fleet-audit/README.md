# XSH fleet surface audit (bxsh lane, fleet-surface-audit)

Scope: **macOS arm64 only** (`aarch64-apple-darwin`). Linux/musl/ELF results
are not claimed. Bounded research campaign: static surface extraction through
BXSH's frontend/checker/typed IR, runtime API frequency through the pinned Rust
XSH reference tracer, tier classification A/B/C/D, a BXSH qualification metric
on the strict protected baseline, and amplification-blocker findings. No
roadmap/TODO/pin changes and no fleet repository modifications were made.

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

## Static inventory results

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
