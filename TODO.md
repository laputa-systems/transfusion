Prefix: TRF
Next: 45

Transfusion campaign backlog (macOS arm64 pass, 2026-12-22). Tickets mirror docs/roadmap.md; the roadmap owns gate definitions. Every gate claim is scoped to macOS arm64; Linux qualification is deferred.

### TRF-43 · P1 · C10 pinned external Blood corpus intake and initial consumer receipts

- **Area:** Blood ecosystem corpus (independent lane)
- **Where:** corpus/blood/, scripts/, build.xsh, receipts/corpus/, docs/blood-corpus.md
- **Problem:** No verified external Blood consumer corpus; compiler and std/package testing currently relies predominantly on first-party code and BXSH.
- **Recommendation:** Use seeded sources.json (30 pinned repositories, 4,376 Blood files in P0/P1/P2 tiers; P0 BXSH donors uq, bjsonpath, jsonschema-blood, bson.blood, bproc), audit licenses/notices and source closure, verify immutable manifests and intake the smallest useful portable slices or P0/P1 regression workloads (btorrent 0.0.19-only, bgpu, marrow). Buildlib corpus/acquire/check/test/progress; actual offline compiler and test receipts, controlled fixtures, clear host-deferred classifications. Component-level license audit before any vendoring; GPL projects study-only unless cleared; review-needed (libwayland-blood) and unconfirmed (normadb) entries are ineligible for acquisition. No unreviewed project scripts or live installs/actions. Do not count Blood tests as XSH parity.
- **Fix with:** architect
- **Effort:** L

### TRF-44 · P2 · C10 recurring ecosystem discovery and corpus differential tracking

- **Area:** Blood ecosystem corpus
- **Where:** corpus/blood/, scripts/, build.xsh, receipts/corpus/
- **Problem:** Public Blood ecosystem expands rapidly; no durable acquisition queue or compiler-versus-corpus regression matrix.
- **Recommendation:** Implement explicit network corpus/discover, daily metadata scans and weekly admission review, deduplicated canonical sources and pins, structured per-project results and old/new compiler comparison on unchanged fixtures. Permanent discovery methodology: combine README references, .blood extensions verified from the Git tree, package.blood/workspace.blood manifests, ecosystem topics, recent activity and the awesome-blood catalogue; never rely on GitHub's language:Blood classifier alone. Registry tracks tier (P0 BXSH donors, P1 compiler regression and fleet research, P2 broader), license_status/review flags, package manifests, compiler constraints and reuse policy. Feed useful verified language examples and actual donor opportunities into BXSH work without expanding D10 scope. Keep external source refresh independent of compiler updates.
- **Fix with:** architect
- **Effort:** M
- **Blocked by:** TRF-43

### TRF-30 · P1 · D10/S2 first unchanged Buildlib CI-filter operation on macOS arm64

- **Area:** Campaign D10 S2
- **Where:** apps/bxsh/, scripts/, receipts/D10/
- **Problem:** No unchanged real fleet operation has run end to end on BXSH with native macOS arm64 artifacts.
- **Recommendation:** Run the unchanged Buildlib CI-filter operation from BPOZ's pinned zxsh-fleet.py contract with the same consumer revision and input fixture, locked consumer commit and tool digests, exact args/expected streams/status, no production writes, no modified XSH source and no interpreter fallback. Compare output/effects and record a scoped qualification receipt for macOS arm64 only. Then inventory the next unchanged Repomod workflow operations.
- **Fix with:** reference-parity
- **Effort:** L
- **Blocked by:** TRF-23, TRF-27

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

### TRF-23 · P2 · X12a minimal shell/fs/process/stdlib surface for the early consumer

- **Area:** Campaign X12a
- **Where:** apps/bxsh/src/, apps/bxsh/parity/
- **Problem:** The early fleet consumer's minimal shell, filesystem, process and stdlib surface is unimplemented.
- **Recommendation:** Implement the minimal surface needed for the unchanged Buildlib CI-filter operation, with exact behavior against pinned Rust XSH and no special-cased script implementation.
- **Fix with:** reference-parity
- **Effort:** L
- **Blocked by:** TRF-21, TRF-12, TRF-13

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

### TRF-39 · P2 · X10 CLI: xsh top-level option and script-argument surface parity

- **Area:** Campaign X10
- **Where:** apps/bxsh/src/main.blood, apps/bxsh/tests/, apps/bxsh/parity/
- **Problem:** The candidate xsh CLI treats its first argument as a script path with a main.xsh default and has no option parsing, so reference top-level behavior is missing: `xsh --help` is misread as a filename and fails with err[load.file-not-found] exit 2 where the pinned Rust xsh prints the help text exit 0; no-argument help, `-h`, `-V/--version`, `--startup`, `-- SCRIPT`, `SCRIPT -- ARGS...`, unknown-option diagnostics and missing-script refusal are all unimplemented. P10 recorded the `xsh --help` cell as a gap.
- **Recommendation:** Match the pinned Rust xsh top-level argument contract exactly on stdout, stderr and status: no arguments and `-h/--help` print the reference help text and exit 0; `-V/--version` prints the reference version text and exits 0, rejecting extra arguments; `--startup` boots and exits 0 without running a program; `--` may precede an ambiguous script path or first script argument and `SCRIPT -- ARGS...` passes trailing arguments; unknown options print the reference diagnostic and exit 2; a script argument is required (no default). Add paired parity cases and negative controls against the pinned reference binary; leave evaluator semantics untouched.
- **Fix with:** reference-parity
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

### TRF-33 · P1 · R10 rolling Blood refresh: planner, isolated upgrade and rollback

- **Area:** Campaign R10 (active independent lane)
- **Where:** scripts/, build.xsh, locks/, provenance/, docs/blood-corpus.md
- **Problem:** Qualified Blood source 06a10fe / v0.0.19 is 1,573 commits behind observed dev 8b39d92 with seed v0.0.22; no rolling refresh qualification exists.
- **Recommendation:** Implement refresh-plan/refresh-verify per docs/blood-corpus.md, daily metadata scan and 48–72h candidate cadence. Start exact 8b39d92952b9cbf980d6fa9e0684d8e3df0d76fe with its verified release metadata/seed digest; acquire bytes and validate before use. Separate pristine snapshot, integration patches, locks and evidence. Replay full native B1, own/donor tests, relocated artifacts, S1 and current paired/native ratchet, qualified consumer and admitted corpus gates; preserve old pin until reviewed upgrade and rollback. No full XSH parity prerequisite and no Linux scope change.
- **Fix with:** architect
- **Effort:** L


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

