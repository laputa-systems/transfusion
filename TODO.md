Prefix: TRF
Next: 37

Transfusion campaign backlog (macOS arm64 pass, 2026-12-22). Tickets mirror docs/roadmap.md; the roadmap owns gate definitions. Every gate claim is scoped to macOS arm64; Linux qualification is deferred.

### TRF-8 · P0 · T05/S1 real end-to-end paired language slice and app exports

- **Area:** Campaign T05 S1
- **Where:** apps/bxsh/src/, apps/bxsh/parity/, scripts/parity*, receipts/S1/
- **Problem:** No real end-to-end language slice runs through BXSH on macOS arm64 and matches pinned Rust XSH.
- **Recommendation:** Run named S1 IDs from T03a unchanged: arithmetic, a typed function, module import, one Result error path, one diagnostic rejection, a tiny test declaration and a host service with deterministic observation, all through parse/check/lower/independent verify/eval. Record unsupported cases without claiming parity, compare exit/streams/fs/effects/cleanup, and keep Rust XSH the primary oracle.
- **Fix with:** reference-parity
- **Effort:** L
- **Blocked by:** TRF-7

### TRF-7 · P1 · T04 shared value/host/IR contract and ownership probes

- **Area:** Campaign T04
- **Where:** apps/bxsh/src/, apps/bxsh/tests/, docs/architecture.md
- **Problem:** There is no shared value, host or typed-IR contract for BXSH, so no end-to-end slice can be built without lane-local clones.
- **Recommendation:** Define the shared contract per the roadmap semantics: source/span/lexer/parser -> AST -> loader/module graph -> type/effect checker -> indexed typed IR -> independent verifier -> evaluator/host registry, with dense IDs, arena-owned immutable graphs and owned runtime handles. Demonstrate identity/aliasing for mutable containers and closures, nested Result/Optional values, arena lifetime and explicit resource destruction, re-entrant host calls, cancellation and error cleanup in isolated tests.
- **Fix with:** architect
- **Effort:** L

### TRF-9 · P1 · T06 native toolchain and app relocation, external sentinel, standalone consumer, independent B1/S1 review

- **Area:** Campaign T06
- **Where:** scripts/, docs/, receipts/T06/
- **Problem:** The T06 milestone gate has not been evidenced: stable native compiler, real S1 witness, failure controls and isolated build must all be shown before increasing lanes. The successful B1 compiler chain lives only in disposable .work/b1 scratch, the reproducible bootstrap task is not wired into Buildlib, and the 77 failed / 299 host-blocked / 11 timed-out reference dispositions have not been classified (sandbox-induced failures must not become required BXSH behavior).
- **Recommendation:** Make the successful compiler chain reproducible from a clean checkout through the canonical Buildlib task entrypoint (a real build.xsh task replacing scratch-only execution; no new build system) and prove it there. Classify the 77 failed, 299 host-blocked and 11 timed-out pinned-reference dispositions (sweep and native), preserving the original receipts; improve the qualification environment where the reference failure is environmental and independently review the affected dispositions before promoting the first compatibility ratchet, so sandbox/process-list/setid/xcrun-cache denials are never enshrined as language contracts BXSH must reproduce. Relocate the native toolchain and apps, prove the external compiler sentinel and a standalone consumer build/run, then commission an independent fresh-context review of B1 and S1 evidence (including failure controls and isolated build). Record exact evidence and reconcile blocked or parked tickets before opening the next gate.
- **Fix with:** review
- **Effort:** L
- **Blocked by:** TRF-8

### TRF-30 · P1 · D10/S2 first unchanged Buildlib CI-filter operation on macOS arm64

- **Area:** Campaign D10 S2
- **Where:** apps/bxsh/, scripts/, receipts/D10/
- **Problem:** No unchanged real fleet operation has run end to end on BXSH with native macOS arm64 artifacts.
- **Recommendation:** Run the unchanged Buildlib CI-filter operation from BPOZ's pinned zxsh-fleet.py contract with the same consumer revision and input fixture, locked consumer commit and tool digests, exact args/expected streams/status, no production writes, no modified XSH source and no interpreter fallback. Compare output/effects and record a scoped qualification receipt for macOS arm64 only. Then inventory the next unchanged Repomod workflow operations.
- **Fix with:** reference-parity
- **Effort:** L
- **Blocked by:** TRF-23, TRF-27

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
- **Blocked by:** TRF-9, TRF-22, TRF-24, TRF-25, TRF-26, TRF-28, TRF-29, TRF-30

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

### TRF-34 · P3 · R11 XSH drift review and separately qualified target update

- **Area:** Campaign R11
- **Where:** apps/bxsh/compat/, scripts/
- **Problem:** No XSH drift review or target update procedure exists.
- **Recommendation:** Inventory added/changed APIs, native tests and semantics since the frozen target; replay old/new Rust references; migrate the target only after a reviewed baseline transition preserving old receipts; never combine with a Blood refresh.
- **Fix with:** architect
- **Effort:** L

### TRF-36 · P3 · T03b harness self-test normalizer control is checkout-directory-name coupled

- **Area:** Campaign T03b harness
- **Where:** scripts/target_native.py
- **Problem:** The native negative-control self-test `normalizer/host-paths-redacted` hardcodes the sample path `.work/t03b/na…` and expects `<lane-scratch>/na`, while `<lane-scratch>` is substituted for `<REPO_ROOT>/.work/<REPO_ROOT.name>`. It passes in a worktree named `t03b` but fails in any fresh worktree with another name (observed 11/12 during PR #1 fresh-worktree validation at d96fa22). The native verify gate is unaffected.
- **Recommendation:** Build the sample from the actual worktree/scratch root rather than a hardcoded `.work/t03b` literal, then rerun `python3 scripts/target_native.py self-test --root tests/xsh` in a fresh worktree named other than t03b and expect 12/12 pass. Do not alter recorded reference outcomes or receipts.
- **Fix with:** root-cause
- **Effort:** S

