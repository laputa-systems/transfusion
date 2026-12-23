Prefix: TRF
Next: 35

Transfusion campaign backlog (macOS arm64 pass, 2026-12-22). Tickets mirror docs/roadmap.md; the roadmap owns gate definitions. Every gate claim is scoped to macOS arm64; Linux qualification is deferred.
### TRF-3 · P0 · T02a/B0 macOS arm64 seed check and native executable probes

- **Area:** Campaign T02a B0
- **Where:** bootstrap/, scripts/, receipts/T02a/, docs/toolchain.md
- **Problem:** There is no native macOS arm64 B0 evidence: the pinned seed has not loaded the bootstrap closure, checked a representative package, emitted a native executable or probed services and ABI.
- **Recommendation:** On the Apple M5 Max macOS 27.3 (26C62) host, run the pinned macOS arm64 seed against the bootstrap closure, check a representative package, emit and execute a trivial native aarch64-apple-darwin binary, inspect its Mach-O, probe filesystem, process, threads, libc/FFI and cancellation, and record exact receipts naming host, toolchain, source and artifact digests. macOS arm64 only.
- **Fix with:** root-cause
- **Effort:** L
- **Blocked by:** TRF-2

### TRF-5 · P0 · T03a macOS arm64 oracle adapter, small reference selection and negative controls

- **Area:** Campaign T03a
- **Where:** apps/bxsh/compat/, apps/bxsh/parity/, scripts/oracle*, receipts/oracle/, docs/compatibility.md
- **Problem:** There is no executable oracle on macOS arm64: no pinned Rust XSH reference build, receipt format, small selected case set, candidate adapter, nested-interpreter sentinel or negative controls, so no lane can claim parity or an S1 witness.
- **Recommendation:** Pin Rust XSH 6aa5a740 and build xsh/xsht natively for aarch64-apple-darwin on this host; write a small Transfusion adapter for binary names, candidate provenance, refusal labels and receipt paths that runs the externally pinned BPOZ harness at 3e795e6a without copying it (redistribution not authorized); select a small pinned reference slice (arithmetic, typed function, module import, Result error path, diagnostic rejection, tiny test declaration, host service observation); record exact receipts; and prove negative controls (mutated candidate/reference, nested-interpreter sentinel, PATH selection) make gates red.
- **Fix with:** reference-parity
- **Effort:** L

### TRF-8 · P0 · T05/S1 real end-to-end paired language slice and app exports

- **Area:** Campaign T05 S1
- **Where:** apps/bxsh/src/, apps/bxsh/parity/, scripts/parity*, receipts/S1/
- **Problem:** No real end-to-end language slice runs through BXSH on macOS arm64 and matches pinned Rust XSH.
- **Recommendation:** Run named S1 IDs from T03a unchanged: arithmetic, a typed function, module import, one Result error path, one diagnostic rejection, a tiny test declaration and a host service with deterministic observation, all through parse/check/lower/independent verify/eval. Record unsupported cases without claiming parity, compare exit/streams/fs/effects/cleanup, and keep Rust XSH the primary oracle.
- **Fix with:** reference-parity
- **Effort:** L
- **Blocked by:** TRF-7, TRF-5

### TRF-1 · P1 · T00 fleet bootstrap, approved pins, task contracts, provenance and isolated stores

- **Area:** Campaign T00
- **Where:** bootstrap/, buildlib.toml, build.xsh, Makefile, scripts/bootstrap*, provenance/, docs/toolchain.md, docs/provenance.md
- **Problem:** The repository has only roadmap docs and the approved bootstrap launcher/lock. It has no buildlib.toml, task catalog exposing the roadmap's single local and CI task path, provenance or source locks, isolated per-worktree stores, or Stuff enrollment record.
- **Recommendation:** Complete the T00 coordinator wiring using the approved Buildlib bootstrap pins (never Buildlib HEAD): add buildlib.toml and a task catalog for bootstrap/acquire, check, lint, test-unit, graph, export-check, parity, progress, frontier, qualify, bench, refresh-plan, refresh-verify and dist (unimplemented steps must fail visibly, not fake a pass); define provenance, source/tool locks and isolated stores; verify the aarch64-apple-darwin XSH runtime resolves; record the Stuff enrollment/catalog change needed without editing Stuff.
- **Fix with:** architect
- **Effort:** L

### TRF-2 · P1 · T01 verified Blood seed and source snapshot, bootstrap closure and notices

- **Area:** Campaign T01
- **Where:** locks/, upstream/blood/, provenance/, scripts/acquire*, receipts/T01/
- **Problem:** The pinned Blood source (anomalyco/blood@06a10fe07f89afd88bc2e7619cfab16b74f80ce7) and macOS arm64 seed (v0.0.19, 121604720 bytes, SHA-256 7cbb55dae59d7224e2d1fb1c6a204a4d360105c258f7a8a0e463637ced922128) are not acquired or recorded, and the bootstrap package closure and notice inventory are unmaterialized.
- **Recommendation:** Import the pristine pinned Blood source snapshot with tree inventory (tree SHA, paths, sizes, digests, modes, symlinks, exclusions); acquire the macOS arm64 seed into a locked cache with exact byte size and SHA-256; verify the tools/bootstrap-members.txt bootstrap closure; inventory notices and licenses; record provenance and receipts in the repo; keep generated stores and seed archives out of git and use isolated stores.
- **Fix with:** do
- **Effort:** L
- **Blocked by:** TRF-1

### TRF-4 · P1 · T02b/B1 native macOS arm64 stage1/2/3 compiler and std-store

- **Area:** Campaign T02b B1
- **Where:** scripts/, patches/blood/, receipts/T02b/, docs/toolchain.md
- **Problem:** Blood's seed has not been shown to build a native macOS arm64 stage1 compiler, an independent std-store, stage2 or stage3. B1 is a real feasibility decision.
- **Recommendation:** Build stage1 with explicit native aarch64-apple-darwin target and link configuration; generate an independent stage1 std-store (not the seed store); check and compile the bootstrap closure; produce stage2; compare stage1/stage2 behavior and codegen; run stage3 self-build; inspect Mach-O artifacts and record a native toolchain receipt. After two bounded attempts without a new observable result, park with the smallest failing upstream repro.
- **Fix with:** root-cause
- **Effort:** L
- **Blocked by:** TRF-3

### TRF-7 · P1 · T04 shared value/host/IR contract and ownership probes

- **Area:** Campaign T04
- **Where:** apps/bxsh/src/, apps/bxsh/tests/, docs/architecture.md
- **Problem:** There is no shared value, host or typed-IR contract for BXSH, so no end-to-end slice can be built without lane-local clones.
- **Recommendation:** Define the shared contract per the roadmap semantics: source/span/lexer/parser -> AST -> loader/module graph -> type/effect checker -> indexed typed IR -> independent verifier -> evaluator/host registry, with dense IDs, arena-owned immutable graphs and owned runtime handles. Demonstrate identity/aliasing for mutable containers and closures, nested Result/Optional values, arena lifetime and explicit resource destruction, re-entrant host calls, cancellation and error cleanup in isolated tests.
- **Fix with:** architect
- **Effort:** L
- **Blocked by:** TRF-3

### TRF-9 · P1 · T06 native toolchain and app relocation, external sentinel, standalone consumer, independent B1/S1 review

- **Area:** Campaign T06
- **Where:** scripts/, docs/, receipts/T06/
- **Problem:** The T06 milestone gate has not been evidenced: stable native compiler, real S1 witness, failure controls and isolated build must all be shown before increasing lanes.
- **Recommendation:** Relocate the native toolchain and apps, prove the external compiler sentinel and a standalone consumer build/run, then commission an independent fresh-context review of B1 and S1 evidence (including failure controls and isolated build). Record exact evidence and reconcile blocked or parked tickets before opening the next gate.
- **Fix with:** review
- **Effort:** L
- **Blocked by:** TRF-4, TRF-8

### TRF-30 · P1 · D10/S2 first unchanged Buildlib CI-filter operation on macOS arm64

- **Area:** Campaign D10 S2
- **Where:** apps/bxsh/, scripts/, receipts/D10/
- **Problem:** No unchanged real fleet operation has run end to end on BXSH with native macOS arm64 artifacts.
- **Recommendation:** Run the unchanged Buildlib CI-filter operation from BPOZ's pinned zxsh-fleet.py contract with the same consumer revision and input fixture, locked consumer commit and tool digests, exact args/expected streams/status, no production writes, no modified XSH source and no interpreter fallback. Compare output/effects and record a scoped qualification receipt for macOS arm64 only. Then inventory the next unchanged Repomod workflow operations.
- **Fix with:** reference-parity
- **Effort:** L
- **Blocked by:** TRF-23, TRF-27

### TRF-6 · P2 · T03b full frozen macOS arm64 target inventory and reference outcomes

- **Area:** Campaign T03b
- **Where:** apps/bxsh/compat/inventory/, apps/bxsh/compat/reference/, scripts/parity*, receipts/T03b/
- **Problem:** The full frozen XSH target inventory and reference outcome classification is not recorded for macOS arm64; BPOZ Linux passes are context only and not inherited.
- **Recommendation:** Recreate native macOS arm64 reference outcomes for tests/xsh, core/tests and the pinned BPOZ sweep roots with separate denominators, a disposition for every omitted case, frozen baseline receipts before new tests, and closing/witness sets. Do not promote timeouts or setup errors.
- **Fix with:** reference-parity
- **Effort:** L
- **Blocked by:** TRF-5

### TRF-10 · P2 · L10 collections, bytes, numeric, Unicode, time and hashes (macOS arm64)

- **Area:** Campaign L10
- **Where:** libs/, apps/bxsh/, tests/
- **Problem:** No macOS arm64 library substrate exists for collections, bytes, numeric, Unicode, time and hashes.
- **Recommendation:** Port the smallest tested vertical contracts needed by BXSH and early consumers, using Blood donors where they meet the contract and known-answer tests; do not qualify unrelated packages.
- **Fix with:** reference-parity
- **Effort:** L
- **Blocked by:** TRF-9

### TRF-11 · P2 · L11 rooted fs, transfer, metadata, walking and atomic publication (macOS arm64)

- **Area:** Campaign L11
- **Where:** libs/, apps/bxsh/, tests/
- **Problem:** No macOS arm64 rooted filesystem, metadata, walking or atomic publication substrate exists.
- **Recommendation:** Implement and test the rooted fs contracts, metadata and transfer semantics, walking, atomic publication and confinement with deterministic fixtures and negative controls.
- **Fix with:** reference-parity
- **Effort:** L
- **Blocked by:** TRF-9

### TRF-12 · P2 · L12 process argv/status, supervision, pipes, timeouts and cancellation (macOS arm64)

- **Area:** Campaign L12
- **Where:** libs/, apps/bxsh/, tests/
- **Problem:** No macOS arm64 process, supervision, pipe or cancellation substrate exists.
- **Recommendation:** Implement process argv/status, supervision, pipes, timeouts and cancellation contracts with native macOS tests, including cleanup and negative controls.
- **Fix with:** reference-parity
- **Effort:** L
- **Blocked by:** TRF-9

### TRF-13 · P2 · L13a JSON/INI/regex subset required for the early fleet consumer

- **Area:** Campaign L13a
- **Where:** libs/, apps/bxsh/, tests/
- **Problem:** The early fleet consumer's JSON, INI and regex subset is unimplemented.
- **Recommendation:** Implement only the contract surface the early fleet consumer (Buildlib CI-filter operation) requires, with exact parsing/default/error rules and paired tests.
- **Fix with:** reference-parity
- **Effort:** M
- **Blocked by:** TRF-10

### TRF-14 · P2 · L13b remaining JSON/YAML/TOML/INI/CSV, regex/diff/patch

- **Area:** Campaign L13b
- **Where:** libs/, apps/bxsh/, tests/
- **Problem:** The remaining data and text formats have no implemented contracts.
- **Recommendation:** Fill the remaining exact format and regex/diff/patch contracts after L13a, without bespoke reimplementations where a Blood donor meets the contract.
- **Fix with:** reference-parity
- **Effort:** L
- **Blocked by:** TRF-13

### TRF-15 · P2 · L14 compression/archive and verified extraction

- **Area:** Campaign L14
- **Where:** libs/, apps/bxsh/, tests/
- **Problem:** Compression and archive support, including confined extraction, is unimplemented.
- **Recommendation:** Verify availability of gzip/zstd/bzip2/CPIO and archive formats, fill missing contracts, and route extraction through confined fs with negative controls.
- **Fix with:** reference-parity
- **Effort:** L
- **Blocked by:** TRF-10, TRF-11

### TRF-16 · P2 · L15 SQLite storage and semantic contracts

- **Area:** Campaign L15
- **Where:** libs/, apps/bxsh/, tests/
- **Problem:** SQLite storage contracts are unimplemented.
- **Recommendation:** Implement the SQLite storage and semantic contracts admitted by the roadmap, with narrow audited linkage if required, and known-answer tests.
- **Fix with:** reference-parity
- **Effort:** L
- **Blocked by:** TRF-10

### TRF-17 · P2 · L16a local sockets/DNS/HTTP contracts with deterministic fixtures

- **Area:** Campaign L16a
- **Where:** libs/, apps/bxsh/, tests/
- **Problem:** Local sockets, DNS and HTTP contracts have no implementation or deterministic fixtures.
- **Recommendation:** Implement the local socket, DNS and HTTP contracts with deterministic fixtures and bounded timeouts/cancellation.
- **Fix with:** reference-parity
- **Effort:** L
- **Blocked by:** TRF-10, TRF-12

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
- **Blocked by:** TRF-9, TRF-10

### TRF-22 · P2 · X11 remaining pure language/runtime: closures, matches, streams, defer, tests, lifecycle

- **Area:** Campaign X11
- **Where:** apps/bxsh/src/, apps/bxsh/tests/
- **Problem:** Remaining pure language and runtime surfaces are unimplemented.
- **Recommendation:** Implement closures, matches, streams, defer, tests and lifecycle semantics with verification before execution and bounds on resource use; prove with paired cases.
- **Fix with:** reference-parity
- **Effort:** L
- **Blocked by:** TRF-21

### TRF-23 · P2 · X12a minimal shell/fs/process/stdlib surface for the early consumer

- **Area:** Campaign X12a
- **Where:** apps/bxsh/src/, apps/bxsh/parity/
- **Problem:** The early fleet consumer's minimal shell, filesystem, process and stdlib surface is unimplemented.
- **Recommendation:** Implement the minimal surface needed for the unchanged Buildlib CI-filter operation, with exact behavior against pinned Rust XSH and no special-cased script implementation.
- **Fix with:** reference-parity
- **Effort:** L
- **Blocked by:** TRF-21, TRF-11, TRF-12, TRF-13

### TRF-24 · P2 · X12b complete fs/process/effects and core shell forms

- **Area:** Campaign X12b
- **Where:** apps/bxsh/src/, apps/bxsh/tests/
- **Problem:** Complete filesystem, process, effects and core shell forms are unimplemented.
- **Recommendation:** Implement the remaining fs/process/effects and shell forms on top of the shared contracts, with paired tests and liveness/cleanup checks.
- **Fix with:** reference-parity
- **Effort:** L
- **Blocked by:** TRF-22, TRF-23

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

### TRF-27 · P2 · X15a target-pinned xsht check/test/api discovery basics

- **Area:** Campaign X15a
- **Where:** apps/bxsh/, scripts/
- **Problem:** Target-pinned xsht check/test/api discovery basics are unimplemented.
- **Recommendation:** Implement xsht check/test/api discovery basics pinned to the frozen target, matching Rust xsht observable streams and status.
- **Fix with:** reference-parity
- **Effort:** L
- **Blocked by:** TRF-9

### TRF-28 · P2 · X15b all remaining target-pinned tool/embedding contracts

- **Area:** Campaign X15b
- **Where:** apps/bxsh/, scripts/
- **Problem:** Remaining target-pinned tool and embedding contracts are unimplemented.
- **Recommendation:** Implement the rest of the xsht tool and embedding contracts; never claim parity for CLI features absent at the frozen target.
- **Fix with:** reference-parity
- **Effort:** L
- **Blocked by:** TRF-27, TRF-22, TRF-24, TRF-25, TRF-26

### TRF-31 · P2 · X17 complete required parity, unchanged Buildlib/Repomod, full exact-revision qualification

- **Area:** Campaign X17
- **Where:** apps/bxsh/, receipts/, docs/qualification.md
- **Problem:** Full exact-revision qualification has not been reached.
- **Recommendation:** Complete required parity and unchanged Buildlib/Repomod operations, with no unexplained discrepancies or unsupported required cases, nonzero suite, no missing/extra IDs, all required capabilities measured or explicitly scoped, native artifact checks, isolated unpacked runs and exact green CI. Qualify the tested exact revision on macOS arm64 only.
- **Fix with:** reference-parity
- **Effort:** L
- **Blocked by:** TRF-6, TRF-9, TRF-22, TRF-24, TRF-25, TRF-26, TRF-28, TRF-29, TRF-30

### TRF-32 · P2 · P10 startup/preparation/runtime attribution and matched benchmarks

- **Area:** Campaign P10
- **Where:** benchmarks/, docs/performance.md, receipts/P10/
- **Problem:** No macOS arm64 baseline or attribution exists for startup, preparation, runtime or representative operations.
- **Recommendation:** Establish cold/warm wall/CPU, peak RSS, allocations, artifact size and p50/p95 from raw alternating samples on an isolated native host against Rust XSH at compatible pins; attribute preparation stages before optimizing stable kernels; compare cache-disabled results and record no-regression evidence.
- **Fix with:** make-it-fast
- **Effort:** L
- **Blocked by:** TRF-8

### TRF-19 · P3 · L17a terminal/PTY and identity contracts (Linux/ELF parts deferred)

- **Area:** Campaign L17a
- **Where:** libs/, apps/bxsh/, tests/
- **Problem:** Terminal/PTY and identity contracts are unimplemented; Linux/ELF-specific contracts are deferred and unrun under the macOS arm64 scope decision.
- **Recommendation:** Implement macOS-applicable terminal/PTY and identity contracts with real PTY behavior and native tests; record Linux/ELF/identity specifics as deferred and unrun without claiming qualification.
- **Fix with:** reference-parity
- **Effort:** L
- **Blocked by:** TRF-12

### TRF-29 · P3 · X16 Linux-specific guest/PID1 tests (deferred; macOS arm64 pass records them unrun)

- **Area:** Campaign X16
- **Where:** tests/, docs/
- **Problem:** Linux-specific and PID1 guest tests exist as a roadmap requirement but are deferred under the macOS arm64 scope decision.
- **Recommendation:** Keep this ticket open with an explicit deferred/unrun disposition for the macOS arm64 pass; do not claim Linux qualification. Run host-dependent cases distinctly when Linux scope is resumed.
- **Fix with:** reference-parity
- **Effort:** L
- **Blocked by:** TRF-24, TRF-19

### TRF-33 · P3 · R10 Blood refresh planner, isolated upgrade branch and rollback proof

- **Area:** Campaign R10
- **Where:** scripts/, docs/provenance.md
- **Problem:** There is no Blood refresh planner or upgrade evidence; the Blood tip changes rapidly.
- **Recommendation:** Implement the R10 refresh planner: inventory commits and changed files since the frozen pin, generate candidate source SHA, seed/tool lock changes, dependency/API/syntax/ownership/target drift, notices, patch applicability and test changes; stage an isolated upgrade branch and rollback proof without auto-advancing main. Refresh promotion only after B1.
- **Fix with:** architect
- **Effort:** L
- **Blocked by:** TRF-2

### TRF-34 · P3 · R11 XSH drift review and separately qualified target update

- **Area:** Campaign R11
- **Where:** apps/bxsh/compat/, scripts/
- **Problem:** No XSH drift review or target update procedure exists.
- **Recommendation:** Inventory added/changed APIs, native tests and semantics since the frozen target; replay old/new Rust references; migrate the target only after a reviewed baseline transition preserving old receipts; never combine with a Blood refresh.
- **Fix with:** architect
- **Effort:** L
- **Blocked by:** TRF-6

