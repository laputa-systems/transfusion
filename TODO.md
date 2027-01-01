Prefix: TRF
Next: 55

Transfusion campaign backlog (macOS arm64 pass, 2026-12-22). Tickets mirror docs/roadmap.md; the roadmap owns gate definitions. Every gate claim is scoped to macOS arm64; Linux qualification is deferred.

### TRF-14 · P2 · L13b remaining JSON/YAML/TOML/INI/CSV, regex/diff/patch

- **Area:** Campaign L13b
- **Where:** libs/, apps/bxsh/, tests/
- **Problem:** The remaining data and text formats have no implemented contracts.
- **Recommendation:** Fill the remaining exact format and regex/diff/patch contracts after L13a, without bespoke reimplementations where a Blood donor meets the contract.
- **Fix with:** reference-parity
- **Effort:** L

### TRF-15 · P2 · L14 compression/archive and verified extraction

- **Area:** Campaign L14
- **Where:** libs/, apps/bxsh/, tests/
- **Problem:** Compression and archive support, including confined extraction, is unimplemented.
- **Recommendation:** Verify availability of gzip/zstd/bzip2/CPIO and archive formats, fill missing contracts, and route extraction through confined fs with negative controls.
- **Fix with:** reference-parity
- **Effort:** L

### TRF-16 · P2 · L15 SQLite storage and semantic contracts

- **Area:** Campaign L15
- **Where:** libs/, apps/bxsh/, tests/
- **Problem:** SQLite storage contracts are unimplemented.
- **Recommendation:** Implement the SQLite storage and semantic contracts admitted by the roadmap, with narrow audited linkage if required, and known-answer tests.
- **Fix with:** reference-parity
- **Effort:** L

### TRF-17 · P2 · L16a local sockets/DNS/HTTP contracts with deterministic fixtures

- **Area:** Campaign L16a
- **Where:** libs/, apps/bxsh/, tests/
- **Problem:** Local sockets, DNS and HTTP contracts have no implementation or deterministic fixtures.
- **Recommendation:** Implement the local socket, DNS and HTTP contracts with deterministic fixtures and bounded timeouts/cancellation.
- **Fix with:** reference-parity
- **Effort:** L
- **Blocked by:** TRF-12

### TRF-18 · P2 · L16b trust and TLS experimental qualification

- **Area:** Campaign L16b
- **Where:** libs/, apps/bxsh/, docs/
- **Problem:** Trust and TLS have no experimental qualification.
- **Recommendation:** Implement trust and TLS contracts, keeping them experimental pending owner review and explicit sign-off; no live credentials or production endpoints; record known-answer and negative tests.
- **Fix with:** reference-parity
- **Effort:** L
- **Blocked by:** TRF-17

### TRF-20 · P2 · L17b SSH interoperability and transport contracts

- **Area:** Campaign L17b
- **Where:** libs/, apps/bxsh/, tests/
- **Problem:** SSH interoperability and transport contracts are unimplemented.
- **Recommendation:** Port required transport, host-key, agent and channel semantics from the pinned XSH/ZXSH design with interoperability fixtures and no live credentials.
- **Fix with:** reference-parity
- **Effort:** L
- **Blocked by:** TRF-18, TRF-19

### TRF-21 · P2 · X10 syntax, type/effect checking, modules and typed evaluator in vertical semantic families

- **Area:** Campaign X10
- **Where:** apps/bxsh/src/, apps/bxsh/tests/, scripts/parity*
- **Problem:** No vertical semantic families exist for BXSH syntax, checking, modules and typed evaluation.
- **Recommendation:** Implement the tree-to-IR path from the first vertical slice; add semantic families against pinned Rust XSH behavior with paired cases and controls; do not maintain a second interpreter.
- **Fix with:** reference-parity
- **Effort:** L

### TRF-22 · P2 · X11 remaining pure language/runtime: closures, matches, streams, defer, tests, lifecycle

- **Area:** Campaign X11
- **Where:** apps/bxsh/src/, apps/bxsh/tests/
- **Problem:** Remaining pure language and runtime surfaces are unimplemented.
- **Recommendation:** Implement closures, matches, streams, defer, tests and lifecycle semantics with verification before execution and bounds on resource use; prove with paired cases.
- **Fix with:** reference-parity
- **Effort:** L
- **Blocked by:** TRF-21

### TRF-24 · P2 · X12b complete fs/process/effects and core shell forms

- **Area:** Campaign X12b
- **Where:** apps/bxsh/src/, apps/bxsh/tests/
- **Problem:** Complete filesystem, process, effects and core shell forms are unimplemented.
- **Recommendation:** Implement the remaining fs/process/effects and shell forms on top of the shared contracts, with paired tests and liveness/cleanup checks.
- **Fix with:** reference-parity
- **Effort:** L
- **Blocked by:** TRF-22

### TRF-25 · P2 · X13 codecs/regex/archive/SQLite registration and unchanged native suites

- **Area:** Campaign X13
- **Where:** apps/bxsh/, tests/
- **Problem:** Codecs, regex, archive and SQLite registration and their unchanged native suites are not integrated.
- **Recommendation:** Register the codecs, regex, archive and SQLite libraries and run their unchanged native suites through BXSH; match pinned Rust behavior.
- **Fix with:** reference-parity
- **Effort:** L
- **Blocked by:** TRF-22, TRF-14, TRF-15, TRF-16

### TRF-26 · P2 · X14 networking/SSH/interactive and remaining native surface

- **Area:** Campaign X14
- **Where:** apps/bxsh/, tests/
- **Problem:** Networking, SSH, interactive and remaining native surfaces are unimplemented.
- **Recommendation:** Implement the remaining native surface against pinned behavior, keeping crypto/TLS/SSH experimental pending owner review.
- **Fix with:** reference-parity
- **Effort:** L
- **Blocked by:** TRF-24, TRF-17, TRF-18, TRF-19, TRF-20

### TRF-28 · P2 · X15b all remaining target-pinned tool/embedding contracts

- **Area:** Campaign X15b
- **Where:** apps/bxsh/, scripts/
- **Problem:** Remaining target-pinned tool and embedding contracts are unimplemented.
- **Recommendation:** Implement the rest of the xsht tool and embedding contracts; never claim parity for CLI features absent at the frozen target.
- **Fix with:** reference-parity
- **Effort:** L
- **Blocked by:** TRF-22, TRF-24, TRF-25, TRF-26

### TRF-31 · P2 · X17 complete required parity, unchanged Buildlib/Repomod, full exact-revision qualification

- **Area:** Campaign X17
- **Where:** apps/bxsh/, receipts/, docs/qualification.md
- **Problem:** Full exact-revision qualification has not been reached.
- **Recommendation:** Complete required parity and unchanged Buildlib/Repomod operations, with no unexplained discrepancies or unsupported required cases, nonzero suite, no missing/extra IDs, all required capabilities measured or explicitly scoped, native artifact checks, isolated unpacked runs and exact green CI. Qualify the tested exact revision on macOS arm64 only.
- **Fix with:** reference-parity
- **Effort:** L
- **Blocked by:** TRF-22, TRF-24, TRF-25, TRF-26, TRF-28, TRF-29

### TRF-19 · P3 · L17a terminal/PTY and identity contracts (Linux/ELF parts deferred)

- **Area:** Campaign L17a
- **Where:** libs/, apps/bxsh/, tests/
- **Problem:** Terminal/PTY and identity contracts are unimplemented; Linux/ELF-specific contracts are deferred and unrun under the macOS arm64 scope decision.
- **Recommendation:** Implement macOS-applicable terminal/PTY and identity contracts with real PTY behavior and native tests; record Linux/ELF/identity specifics as deferred and unrun without claiming qualification.
- **Fix with:** reference-parity
- **Effort:** L

### TRF-29 · P3 · X16 Linux-specific guest/PID1 tests (deferred; macOS arm64 pass records them unrun)

- **Area:** Campaign X16
- **Where:** tests/, docs/
- **Problem:** Linux-specific and PID1 guest tests exist as a roadmap requirement but are deferred under the macOS arm64 scope decision.
- **Recommendation:** Keep this ticket open with an explicit deferred/unrun disposition for the macOS arm64 pass; do not claim Linux qualification. Run host-dependent cases distinctly when Linux scope is resumed.
- **Fix with:** reference-parity
- **Effort:** L
- **Blocked by:** TRF-24, TRF-19

### TRF-34 · P3 · R11 XSH drift review and separately qualified target update

- **Area:** Campaign R11
- **Where:** apps/bxsh/compat/, scripts/
- **Problem:** No XSH drift review or target update procedure exists.
- **Recommendation:** Inventory added/changed APIs, native tests and semantics since the frozen target; replay old/new Rust references; migrate the target only after a reviewed baseline transition preserving old receipts; never combine with a Blood refresh.
- **Fix with:** architect
- **Effort:** L

### TRF-40 · P3 · P10 measurement seams: bxsh stage timing and allocation counts

- **Area:** Campaign P10
- **Where:** apps/bxsh/src/, benchmarks/
- **Problem:** The P10 baseline measures wall/CPU/peak RSS but cannot attribute startup to parse/check/lower/verify stages or report allocation counts; stage attribution is a file-size estimate only, so optimization work has weak attribution evidence. P10 recommends a stage-timing hook ticket.
- **Recommendation:** Add an opt-in, zero-cost-when-off stage-timing seam in bxsh (for example a hidden flag or environment flag that reports parse/check/lower/verify/eval timings on stderr without changing normal streams or status) and a portable allocation counter in the bxsh runtime; extend benchmarks/run.py to record the fields, keep the existing receipt format backwards compatible and add selfcheck negative controls. No semantic or default-output changes; macOS arm64 scoped.
- **Fix with:** architect
- **Effort:** M

## Resumption tickets (preparation pass, 2027-01-01; campaign paused for implementation)

The owner paused implementation pending Blood language stabilization. These tickets are ordered for the resuming agent; read `docs/roadmap.md` (Resume-readiness) and `docs/resuming.md` first. Gates referenced as gate 1..9 are the readiness checklist in the roadmap.

### TRF-45 · P0 · R0 restore: rebuild the paused tree and verify the bounded read_prefix repair

- **Area:** Campaign R0
- **Where:** scripts/target_runner.py, apps/bxsh/src/evaluator.blood, apps/bxsh/tests/runtime_methods_tests.blood
- **Problem:** The pause cleanup deleted `.work/` (build store, std store, reference inputs). The committed bounded `Path.read_prefix` fix (`b296889e`) and its regression test have not been compiled since; pre-pause evidence matched 6/6 on `tests/xsh/stdlib/path_read_prefix.xsh` with the same bounded reader.
- **Recommendation:** Recreate the locked seed/store/reference inputs per `docs/resuming.md`; rebuild `bxsh`/`bxsht`; run `runtime_methods_tests.blood` (`runtime_methods_read_prefix_is_bounded`), `tests/xsh/stdlib/path_read_prefix.xsh` (6/6), check with 0 diagnostics, and the full bxsh suite. Confirm `scripts/target_runner.py` memory cap (`--memory-mb`, 0.2 s sampling) stops a runaway child end-to-end. Record a receipt and tick gate 1 on a rebuilt tree.
- **Acceptance:** rebuilt binaries; read_prefix rows 6/6 matched (`regressed: []`); new regression test passes; memory-cap negative control recorded.
- **Fix with:** reference-parity
- **Effort:** S

### TRF-46 · P0 · R1 Blood refresh v0.0.25 -> v0.0.30 against the active epoch frontier

- **Area:** Campaign R1
- **Where:** locks/, upstream/blood/, receipts/, apps/bxsh/
- **Problem:** Blood v0.0.30 (source `c28f09053cb2fdabfd3bd6ee6aa8222ad3614309`, upstream seed v0.0.29, 3,563 commits ahead) is recorded in `locks/blood-candidate.json` but unacquired and unqualified. The pin stays v0.0.25.
- **Recommendation:** Use `.agents/skills/blood-rebase/SKILL.md`. One coalesced candidate (do not qualify superseded releases); apply intermediate migration rules in order; new ownership checks and AArch64 Clang requirements matter; macOS arm64 only. Score against epoch `xsh-6aa5a740` unchanged: protected 13,332 must not regress; two agreeing complete sweeps with `--memory-mb`; rollback retained; review before promotion. Record bare `review`/`promotion` receipts and update `locks/blood.json` only after promotion.
- **Acceptance:** promoted pin with refresh-verify receipt, 13,332 protected preserved, two agreeing complete runs, rollback proven.
- **Fix with:** blood-rebase
- **Effort:** L
- **Blocked by:** TRF-45

### TRF-47 · P1 · R2 XSH 252324ac8 census and differential inventory (new epoch input)

- **Area:** Campaign R2
- **Where:** apps/bxsh/compat/epochs/, receipts/
- **Problem:** XSH master `252324ac8` (3,326 commits ahead of 6aa5a740) has no test census or differential against the active epoch; the epoch record is `candidate-unqualified` with no denominator.
- **Recommendation:** Use `.agents/skills/xsh-retarget/SKILL.md`. Freeze the commit, build reference xsh/xsht natively (macOS arm64), enumerate every test id, record reference outcomes with the strict-v2 judge, produce `added/removed/unchanged/changed-verdict/superseded` with explicit attribution per change. Align with ZXSH (big-pile-of-zig) semantic target where practical and record divergences.
- **Acceptance:** census + differential receipts committed; every difference attributed; epoch record updated with the candidate denominator.
- **Fix with:** xsh-retarget
- **Effort:** L

### TRF-48 · P1 · R3 establish the new immutable XSH semantic epoch

- **Area:** Campaign R3
- **Where:** apps/bxsh/compat/epochs/, apps/bxsh/compat/frontier*/, receipts/
- **Problem:** The new epoch needs its own denominator, reference outcomes and protected baseline; the old epoch must remain independently reproducible as a regression suite.
- **Recommendation:** Choose the protected baseline from the R2 census (unchanged inherited ids with identical reference outcome + newly passing boundary rows), confirm with two agreeing complete runs (with `--memory-mb`), write the new records path (`apps/bxsh/compat/epochs/<id>/` or `frontier-<id>/`), update `epochs.json` and `pins.json`. Keep `xsh-6aa5a740` records untouched and verifiable; `scripts/frontier.py verify` green for both.
- **Acceptance:** new epoch active with own baseline, two agreeing runs, attributed differential, old epoch verify still green.
- **Fix with:** xsh-retarget
- **Effort:** L
- **Blocked by:** TRF-47

### TRF-49 · P1 · R4 resume implementation: consumer-weighted parity, donor adoption, duplicate deletion

- **Area:** Campaign R4
- **Where:** apps/bxsh/src/, libs/, corpus/blood/fleet-mapping.json
- **Problem:** After R0–R3 the BXSH implementation cages resume against the new epoch; parity work must be weighted by XSH fleet consumers and donor adoption.
- **Recommendation:** Speed up free-form hillclimb on the new epoch; pick highest-value consumer surfaces first using `corpus/blood/fleet-mapping.json` (consumer → candidate donors, confidence, disposition); adopt donor implementations/designs/contracts via `blood-corpus` + `blood-rebase`; delete duplicates with the subsumption audit (TRF-53). Independent lanes: TRF-50/51/52/53.
- **Acceptance:** per-lane receipts; no protected regression; owned-code deletions recorded.
- **Fix with:** hillclimb
- **Effort:** L
- **Blocked by:** TRF-46, TRF-48

### TRF-50 · P2 · Independent lane: ecosystem census refresh (three layers)

- **Area:** Campaign C10/R10
- **Where:** corpus/blood/, scripts/corpus/census.py, docs/blood-corpus.md
- **Problem:** Discovery changes continuously; the 2027-01-01 census is a snapshot.
- **Recommendation:** Refresh discovery (`anomalyco/blood-watch` `data/latest.json`, awesome-blood, HOL registry, GitHub discovery, Blood monorepo packages/apps, transitive refs); catalog everything, selectively acquire, qualify what matters; keep license flags (GPL/unconfirmed study-only; crypto unaudited = study-only); regenerate `docs/blood-corpus.md` with the generator; never hand-write the inventory.
- **Acceptance:** refreshed data + regenerated doc + provenance digests; no silent pin changes.
- **Fix with:** blood-corpus
- **Effort:** M

### TRF-51 · P2 · Independent lane: fleet donor map refresh (bidirectional)

- **Area:** Campaign R4
- **Where:** corpus/blood/fleet-mapping.json, capabilities.json, scripts/corpus/fleet_map.py, docs/fleet-donor-map.md
- **Problem:** The donor map is revision-bound; fleet repos and Blood repos move.
- **Recommendation:** Re-scan Tier 1/2 XSH consumers (`stuff/fleet/catalog.toml`), resolve candidates via `gh api`, update mappings + capability backlinks, regenerate `docs/fleet-donor-map.md`. Candidate donors are not drop-in claims; no Blood production dependency for consumers.
- **Acceptance:** regenerated data + doc; confidence and revision on each mapping.
- **Fix with:** blood-corpus
- **Effort:** M

### TRF-52 · P2 · Python-to-XSH elimination (dogfood): retire `scripts/*.py` on a canonical Rust-XSH runtime

- **Area:** Campaign dogfood
- **Where:** scripts/*.py (frontier, refresh, oracle, reference-recheck, target_*, macho-content, corpus/*)
- **Problem:** The qualification harness is Python; the fleet has XSH. The principal wants Python eliminated onto XSH so Transfusion dogfoods the implementation.
- **Recommendation:** First inventory every `scripts/*.py` entry point with its callers, fixtures and exit/receipt contract. Build the canonical Rust-XSH runtime harness (ported to XSH), run old Python and new XSH on identical fixtures, compare receipts and exit codes, then delete the Python once equivalent. Do this as an independent lane; do not rewrite now.
- **Acceptance:** inventory + parity harness + deletion receipts; `scripts/` Python closure empty when done.
- **Fix with:** make-code-search-a-reliable-navigation-boundary
- **Effort:** L

### TRF-53 · P2 · Independent lane: owned-code subsumption and deletion audit (tick gate 8)

- **Area:** Campaign R4
- **Where:** libs/, apps/bxsh/src/, corpus/blood/fleet-mapping.json, receipts/
- **Problem:** Readiness gate 8 (identify upstream implementations permitting owned code deletion) is unticked: only candidate dispositions exist in the donor map.
- **Recommendation:** Walk every owned implementation slice (libs/bytes, formats, fsroot, proc, sqlite, net, etc.) against donor implementations/candidates per `blood-rebase` §3; record callers, LOC, donor symbols/version, semantic differences, license, qualification tests, disposition (replace / thin adapter / retain with reason / catalog-only), deletion target and owner. Do not delete before the replacement is qualified.
- **Acceptance:** audit inventory committed with dispositions; tick gate 8; every proposed deletion has a ticket.
- **Fix with:** blood-rebase
- **Effort:** L

### TRF-54 · P1 · Confirm protected frontier at resume (redo the voided w5 ratchet pair)

- **Area:** Campaign R10
- **Where:** receipts/frontier/, apps/bxsh/compat/frontier/
- **Problem:** The wave-5 confirming pair was voided by the read_prefix runaway; the baseline remains 13,332 from runs 53–54, and the wave-5 landing gate showed 13,327/13,332 with 5 load-flaked timeouts rechecked individually. TRF-41 was regenerated at the old baseline.
- **Recommendation:** After TRF-45 rebuild, run two agreeing complete strict-v2 sweeps on current main (timeout 300, `--memory-mb 4096`, jobs 4), recheck any host flake, and if the confirmed matched count differs from 13,332 ratchet + regenerate TRF-41; otherwise record the confirming pair as evidence and keep the baseline.
- **Acceptance:** two agreeing complete runs with no unexplained regression; ratchet/TRF-41 receipts consistent.
- **Fix with:** xsh-retarget
- **Effort:** M
- **Blocked by:** TRF-45
