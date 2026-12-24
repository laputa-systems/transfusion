Prefix: TRF
Next: 39

Transfusion campaign backlog (macOS arm64 pass, 2026-12-22). Tickets mirror docs/roadmap.md; the roadmap owns gate definitions. Every gate claim is scoped to macOS arm64; Linux qualification is deferred.

### TRF-30 · P1 · D10/S2 first unchanged Buildlib CI-filter operation on macOS arm64

- **Area:** Campaign D10 S2
- **Where:** apps/bxsh/, scripts/, receipts/D10/
- **Problem:** No unchanged real fleet operation has run end to end on BXSH with native macOS arm64 artifacts.
- **Recommendation:** Run the unchanged Buildlib CI-filter operation from BPOZ's pinned zxsh-fleet.py contract with the same consumer revision and input fixture, locked consumer commit and tool digests, exact args/expected streams/status, no production writes, no modified XSH source and no interpreter fallback. Compare output/effects and record a scoped qualification receipt for macOS arm64 only. Then inventory the next unchanged Repomod workflow operations.
- **Fix with:** reference-parity
- **Effort:** L
- **Blocked by:** TRF-23, TRF-27

### TRF-38 · P1 · Dev-build fast path: reuse verified immutable compiler and std-store keyed by input digests

- **Area:** Campaign build
- **Where:** build.xsh, scripts/bootstrap-chain.sh, docs/, receipts/
- **Problem:** Every apps/build replays the full seed→stage4 compiler chain (~11 min, ~14 GiB scratch) even when Blood inputs and the locked toolchain are unchanged, so each implementation iteration and each parallel lane pays qualification cost. Principal review (2026-12-24, P1) requires separating ordinary development builds from compiler qualification.
- **Recommendation:** Make ordinary app builds reuse a verified, immutable stage4 compiler and sealed std-store from a content-addressed store whose identity hashes the pinned Blood source snapshot, seed/toolchain locks, chain scripts and expected compiler/std-store digests. Verify stored artifact digests before every use; on missing or mismatched store, or when identity inputs change, fall back to the full chain and seal the verified artifacts. Keep bootstrap/build as the explicit full-chain qualification path that never reads the dev store. Prove: first apps build populates the store, a second apps build runs in seconds and produces identical xsh/xsht digests, identity changes when a Blood input/lock/script changes, tampered or missing store entries are rejected and rebuilt, and the full-chain qualification task remains green. Document the store location and environment overrides; macOS arm64 only.
- **Fix with:** architect
- **Effort:** L

### TRF-10 · P2 · L10 collections, bytes, numeric, Unicode, time and hashes (macOS arm64)

- **Area:** Campaign L10
- **Where:** libs/, apps/bxsh/, tests/
- **Problem:** No macOS arm64 library substrate exists for collections, bytes, numeric, Unicode, time and hashes.
- **Recommendation:** Port the smallest tested vertical contracts needed by BXSH and early consumers, using Blood donors where they meet the contract and known-answer tests; do not qualify unrelated packages.
- **Fix with:** reference-parity
- **Effort:** L

### TRF-11 · P2 · L11 rooted fs, transfer, metadata, walking and atomic publication (macOS arm64)

- **Area:** Campaign L11
- **Where:** libs/, apps/bxsh/, tests/
- **Problem:** No macOS arm64 rooted filesystem, metadata, walking or atomic publication substrate exists.
- **Recommendation:** Implement and test the rooted fs contracts, metadata and transfer semantics, walking, atomic publication and confinement with deterministic fixtures and negative controls.
- **Fix with:** reference-parity
- **Effort:** L

### TRF-12 · P2 · L12 process argv/status, supervision, pipes, timeouts and cancellation (macOS arm64)

- **Area:** Campaign L12
- **Where:** libs/, apps/bxsh/, tests/
- **Problem:** No macOS arm64 process, supervision, pipe or cancellation substrate exists.
- **Recommendation:** Implement process argv/status, supervision, pipes, timeouts and cancellation contracts with native macOS tests, including cleanup and negative controls.
- **Fix with:** reference-parity
- **Effort:** L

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
- **Blocked by:** TRF-10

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
- **Blocked by:** TRF-22, TRF-24, TRF-25, TRF-26, TRF-28, TRF-29, TRF-30

### TRF-32 · P2 · P10 startup/preparation/runtime attribution and matched benchmarks

- **Area:** Campaign P10
- **Where:** benchmarks/, docs/performance.md, receipts/P10/
- **Problem:** No macOS arm64 baseline or attribution exists for startup, preparation, runtime or representative operations.
- **Recommendation:** Establish cold/warm wall/CPU, peak RSS, allocations, artifact size and p50/p95 from raw alternating samples on an isolated native host against Rust XSH at compatible pins; attribute preparation stages before optimizing stable kernels; compare cache-disabled results and record no-regression evidence.
- **Fix with:** make-it-fast
- **Effort:** L

### TRF-37 · P2 · T06 review follow-ups: oracle relative scratch, canonical replay receipt, RUSTC_WRAPPER and receipt hygiene

- **Area:** Campaign T06
- **Where:** scripts/oracle.py, scripts/reference-recheck.py, receipts/, docs/
- **Problem:** Independent T06 review (PASS WITH FINDINGS) found non-blocking tooling and receipt-hygiene defects: F1 oracle.py accepts a relative --scratch and pollutes the observed filesystem (false invalid-reference/self-test failure); F2 committed S1/T06 receipts lack the canonical stage4-binary differential replay (now in receipts/T06-review/evidence); F3 S1 README timing note is stale and raw hash is informational; F4 ambient RUSTC_WRAPPER changes the xsh-test-helper rebuild digest; F5 classification heuristic notes/timeout delta; F6 committed receipts retain absolute home paths and T06 README sanitization wording overstates.
- **Recommendation:** Fix F1 with an absolute-path normalization at the single scratch entry point plus a relative-scratch regression test; commit a sanitized canonical stage4 replay receipt referenced from S1/T06 READMEs (F2); correct S1 README timing note and mark raw_sha256 informational for xsht-test cases (F3); document RUSTC_WRAPPER="" and add an optional helper-digest preflight (F4); record fixture reasons, fix the atime wording, make the failed-rerun host-limit branch strict with a negative control, and note the 60s→120s timeout delta (F5); sanitize new receipts and state exactly what was sanitized in T06 README without rewriting historical evidence unless explicitly verified (F6). Keep frozen compatibility receipts and pins unchanged.
- **Fix with:** root-cause
- **Effort:** M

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

