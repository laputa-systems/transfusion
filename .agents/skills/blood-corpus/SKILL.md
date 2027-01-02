---
name: blood-corpus
description: Discover, license-audit, vendor, check and qualify Blood ecosystem projects in the three-layer corpus/blood/ registry, and match candidate donors to fleet consumers using generated inventories. Use for corpus intake, provenance/licensing questions, donor matching or compiler-regression workloads.
---

# Blood ecosystem corpus (C10)

Read `AGENTS.md`, `docs/blood-corpus.md`, `docs/provenance.md` and `corpus/blood/sources.json`. Corpus results are separate from the XSH semantic frontier: Blood programs never increase the XSH denominator. Qualify a donor on the host you run on (Linux x86-64 in the current pass) and name that host; a result from one host says nothing about another. Never run a third-party project's scripts, installers, CI recipes or package managers.

## Three layers (keep them distinct)

1. **Discovery index** — everything discoverable, revision-bound, machine-readable (`corpus/blood/discovery.json`), with provenance (snapshot capturedAt/commit, query list, retrieval date). Refresh from: `anomalyco/blood-watch` `data/latest.json` (`gh api repos/anomalyco/blood-watch/contents/data/latest.json -H "Accept: application/vnd.github.raw"`), awesome-blood (`hashgraph-online/awesome-blood` README links and its generated `blood.json`), the HOL Blood registry (hol.org/blood-lang), bounded GitHub discovery queries, Blood monorepo packages/apps (`upstream/blood/pkg`, `upstream/blood/apps`), and transitive references from package manifests. Catalog everything; selectively acquire; qualify what matters — never vendor the world.
2. **Curated donor corpus** — `corpus/blood/sources.json` (currently schema `transfusion.blood-corpus.sources/v2`, keys `totals`/`sources`), tiers P0 (BXSH implementation donors) / P1 (compiler-regression workloads, fleet research) / P2 (broader coverage). Each row: canonical repo, exact commit, license metadata/status, reuse policy, package manifests, compiler constraint, tags, disposition and intake receipts. Keep `totals` consistent. A pin or row change is a separate reviewed registry edit, never a scan side effect.
3. **Qualification corpus** — the subset actually acquired/checked/tested/qualified (`receipts/TRF-43/progress.json`, `receipts/TRF-43/{checks,tests,workloads}`, `receipts/TRF-44/`). Keep dispositions explicit and separate: discovery-only, acquired/manifest-verified, vendored slice, check-passed, test-passed, compiler-incompatible, test-refused, blocked, study-only, host-deferred.

## Licensing and provenance

- Root SPDX metadata is preliminary. A component-level license/notice audit is required before any vendoring, recorded under `receipts/TRF-43/license-audit/<owner>__<repo>.json`; record exclusions and retain LICENSE/NOTICE files and original paths.
- GPL projects (`maria-rcks/bit`, `maria-rcks/brep`) are study-only unless licensing is explicitly cleared. `review-needed` (e.g. `libwayland-blood`: NOASSERTION, OFL fonts) and `unconfirmed` (no LICENSE/COPYING/NOTICE, e.g. `normadb`) are ineligible for acquisition/import until resolved. Unaudited crypto/TLS packages are study-only with no production adoption. Missing fields are resolved during intake, never invented.
- Never copy unlicensed code into this repository. Donor algorithms promoted into `libs/` need separately reviewed provenance and an actual XSH contract gap. Catalogued entries are not evidence that a project builds; record negative results and exclusion reasons.

## Tooling

`scripts/corpus/corpus.py` is dev-only, Python stdlib only; inspect `--help` for the exact flags. Network is limited to `discover` (read-only GitHub metadata) and `acquire` (exact-pin fetch); `check`/`test`/`differential` are offline and refuse unverified stores or missing explicit inputs, and `progress` is offline.

- `discover --out receipts/TRF-44/discovery/<YYYY-MM-DD>.json --queue-out receipts/TRF-44/discovery/queue.md` — explicit read-only metadata scan; never edits `sources.json`, locks or pins. The durable admission queue is `receipts/TRF-44/discovery/queue.md`.
- `acquire --project owner/repo [--tier P0|P1|P2]` — explicit exact-pin acquisition into the verified store with manifest and license inventory (default receipts `receipts/TRF-43`).
- `check` / `test` — offline confined compiler check or selected tests of an acquired project or manifest-verified vendored slice (`--vendor`, `--entry`, per-worktree `--std-store` copy, `--confinement sandbox`, `--targets`, `--filter`, `--timeout`). Never point `--std-store` at the sealed dev-store entry.
- `progress [--json]` — structured per-project status/reconciliation (`receipts/TRF-43/progress.json`).
- `differential --date <YYYY-MM-DD> --recorded-dir ...` — old/new compiler outcome comparison from recorded receipts (offline), or live with explicit `--old-compiler`/`--new-compiler` stage4 paths and `--old-std-store`/`--new-std-store` copies. Writes `receipts/TRF-44/differential/<date>.json`; same-compiler self-control and mutated-outcome controls live in `corpus.py selftest`.
- `selftest` — negative controls for intake gates and confinement.

## Vendoring thresholds and manifests

- Vendor license-cleared slices at `corpus/blood/vendor/<owner>/<repo>/` at the pinned revision, once (never copies in `libs/`), with a manifest `corpus/blood/<name>.manifest.json` recording each file's SHA-256 and Git blob oid plus exclusions.
- Default to a small coherent slice: 5 MiB per donor unless explicitly reviewed; preserve required manifests/tests/fixtures. Exclude generated artifacts, binaries, bulky assets, unrelated languages and third-party harnesses unless an exact fixture needs them; record exclusions and required dependency closure. Large or multi-language projects may stay pinned external read-only inputs with a verified source manifest.
- Evidence, commands, exclusions and gaps go in `receipts/TRF-43/README.md` / `receipts/TRF-44/README.md` and the per-project check/test receipts.

## Donor matching

- Read the generated inventories `corpus/blood/fleet-mapping.json` and `corpus/blood/capabilities.json`; regenerate docs with `scripts/corpus/census.py` and `scripts/corpus/fleet_map.py` (`fleet_map.py --check` for staleness) — never hand-write inventories or tables.
- Candidate donors are not drop-in claims. Every mapping cites both sides' revisions, confidence (low/medium/high), license status/caveats, semantic differences and qualification requirements; proposed disposition is `adopt-donor`, `study-only`, `retain-owned` or `catalog-only`. Conservative language only ("candidate donor", "potential implementation/design/contract transfer"); crypto stays study-only; never propose Blood as a production dependency of consumers — Transfusion transfers implementations/designs/contracts into the XSH stack.

## Cadence and handoff

- Daily metadata scan; weekly admission review of the queue (license status, component audit, bounded batch of exact pins). Acquisition/vendoring is explicit and per-project. Corpus expansion must not consume the critical path for the compiler refresh or D10.
- Report separately: corpus project counts (discovered / curated / acquired / vendored / check-passed / test-passed / study-only / blocked) and the actual matched native XSH count; never blend them. Record platform limits truthfully (a case not run on this host is not a pass).
