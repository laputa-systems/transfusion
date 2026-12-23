# Transfusion roadmap

Status: proposed, 2026-12-22. This is an implementation campaign, not evidence that any Blood product is qualified. Rust XSH remains production. Transfusion is the maintained offline Blood ecosystem; `apps/bxsh` is its principal consumer, an independent XSH implementation (development binaries bxsh and bxsht). Do not fork the XSH language.

## Immutable starting inputs

| Input | Revision |
| --- | --- |
| Blood source | anomalyco/blood@06a10fe07f89afd88bc2e7619cfab16b74f80ce7 |
| Blood seed | v0.0.19, as pinned in Blood .github/release/seed.json |
| Seed Linux x86_64 SHA-256 | 1ed9c1a22f26a5de04901a0cd2ac4e5dc86fc74dc1151231d30cc01f88a1b9c8 |
| Seed macOS arm64 SHA-256 | 7cbb55dae59d7224e2d1fb1c6a204a4d360105c258f7a8a0e463637ced922128 |
| BPOZ strategy and ZXSH donor/reference harness | joshuarli/big-pile-of-zig@3e795e6a627c17e33281a61492c70d92f6bedb00 |
| XSH foundation (historical BPOZ inventory) | laputa-systems/xsh@88c37ad65c5261e6b0ca11ace62347496119a425 |
| XSH first compatibility target (same as ZXSH) | laputa-systems/xsh@6aa5a740ab1fb218bad6ec161c96edbfda9d99c8 |
| XSH observed tip for drift review only | laputa-systems/xsh@547ec45af98d0bb3c66563b7d1bc0f740ea268ff |
| Buildlib source | laputa-systems/buildlib@d144c814190ae21bed6c5e24176218b451284cbd |

See [BPOZ roadmap](https://github.com/joshuarli/big-pile-of-zig/blob/3e795e6a627c17e33281a61492c70d92f6bedb00/docs/roadmap.md), [Blood target policy](https://github.com/anomalyco/blood/blob/06a10fe07f89afd88bc2e7619cfab16b74f80ce7/docs/targets.md), [Blood compiler workflow](https://github.com/anomalyco/blood/blob/06a10fe07f89afd88bc2e7619cfab16b74f80ce7/docs/compiler-workflow.md). These are source pins, not claims that matching release assets exist. Resolve exact seed asset names and toolchain/sysroot digests from the pinned release scripts before acquisition; never substitute latest. Record them in locks. Buildlib bootstrap and XSH release pins are separate from the XSH semantic oracle. Use the existing exact release if verified or build the pinned source and record the receipt. Do not silently use current HEAD.

## Architecture and scope

Linux x86-64 musl native first (Alpine), then Linux arm64 musl native, macOS arm64 incidental second-tier development host. Asterinas qualification and Crabc native linkage follow verified Linux compatibility, not prerequisites. No glibc runtime dependency in delivered Linux artifacts, no system Blood fallback, no implicit network fetch, no Node/Python runtime dependency, no OpenSSL production dependency. Temporary glibc seed bootstrap in isolated build environment is explicitly permitted and is not qualification. Keep required compiler/linker/sysroot inputs locked; prefer fleet-owned LLVM/Clang/musl artifacts where available. Do not infer static PIE, hardening, ownership safety or reproducibility from the language's marketing; inspect the actual binary and test. Blood is pre-alpha with known ownership gaps and unaudited crypto/TLS; no production promotion without explicit sign-off.

Proposed tree:
- upstream/blood/: pristine full pinned source snapshot (including std, compiler, pkg, apps, docs, tests, skills, notices and relevant build/release scripts); generated bulky artifacts are explicitly inventoried and excluded only with justification.
- patches/blood/: ordered integration/port patches, separately reviewed from snapshots. A materialized working tree under .work/ preserves Blood's workspace and package layout; no manual edits to pristine upstream. Preserve component-level licensing. 
- libs/: Transfusion-owned reusable adapters and missing substrate, not copied forks of existing std/pkg; upstream code stays in its native package layout. No app dependency from a library.
- apps/bxsh/: independent frontend, typed semantics, IR, verifier, runtime, CLI/tools; compat/{pins.json,inventory,reference,progress}, parity/{cases,controls,selection.tsv,links.tsv}.
- scripts/: XSH buildlib task entry, imports, oracle, parity, frontier, drift, qualification. Reuse BPOZ machinery rather than starting a second framework; replace language-specific launcher/build paths, not evidence semantics. Existing BPOZ Python harness can be an explicitly pinned temporary dev-only bridge; port to XSH with output equivalence before full fleet-compliance gate.
- docs/: roadmap, commands, architecture, testing, provenance, toolchain, compatibility, qualification, performance. TODO.md managed by fleet todo; one integrator owns it.
- provenance.json, source/tool locks, buildlib.toml, native task catalog, fleet-standard CI/actions.lock and release manifests; exact names/schema follow pinned Buildlib and Stuff contract.

Use Buildlib's XSH locks, safe_extract, tool_cache/tool_install/tool_lock, task_runner, check_graph/readiness, elf_file, release_assets, release_gate and ci_filter. Read docs/bootstrap.md and docs/tasks.md at the pinned Buildlib source, and pin the corresponding fleet policy revision during T0. Expose one local and CI task path (thin Makefile convenience only if required by policy): bootstrap/acquire, check, lint, test-unit, graph, export-check, parity, progress, frontier, qualify, bench, refresh-plan, refresh-verify, dist. Ordinary builds/tests are network disabled after acquisition. A local ./blood launcher selects only the verified compiler, package root, sysroot/linker and per-worktree store; refuses absent/mismatched inputs. Buildlib remains on Rust XSH; candidate bxsh is tested only as an opt-in consumer, never its own bootstrap dependency.

## Donor map (prescriptive)

Import the Blood monorepo as one coherent version instead of mixing arbitrary package revisions. First-party source at the pin is MIT with Unicode and other third-party notices; preserve all applicable notices and audit per-component redistribution. Full snapshot is not the set of compiled dependencies. Derive exact transitive package/file closure from package.blood/workspace.blood and compiler discovery; record dependency edges and qualification status (imported / builds / donor tests / XSH contract / native qualified / blocked). No bespoke implementation where a Blood donor meets the contract.

| Surface | Primary donor at Blood pin | Required work |
| --- | --- | --- |
| Values, memory, strings, collections | std/core, arena, heap, mem, bytes, map, btree, num, Unicode | typed handles, exact XSH value/equality/hash/number rules |
| Lexer, source maps, parsing | compiler/syntax, ingest, resolve, diag, print; pkg/syntax, grammar; compiler/check, cfg, bir, prove, ir | reuse algorithms/idioms, not Blood's grammar or ownership rules |
| Process, OS, fs, cancellation | std/sys, fs_ops, io, tasks, time, ffi; pkg/walk, watch, pty | XSH adapters for process groups, signals, fd lifetime, root confinement, publication/metadata, Linux syscalls |
| Encodings, JSON, YAML, TOML, CSV, INI | std/enc, json; pkg/yaml,toml,csv,config; apps/bjq,btoml,bcsv | exact parsing/default/error rules; INI gap implementation if absent |
| Regex, text, patch, Unicode | pkg/regex,diff,trie; std bytes/Unicode; apps/bgrep,bdiff,bsed,bawk2 | match semantics, POSIX regex gap if needed, text/byte boundaries |
| Hash, randomness, math, dates | std/hash,crypto,math,time; pkg/time,decimal,rational,uint; apps/bhash | known-answer tests, no trust in unaudited crypto |
| Compression & archives | std/compress; pkg/xz,tar,zip,lz4,brotli,snappy; apps/bfd and archive-relevant source as appropriate | verify actual gzip/zstd/bzip2/CPIO availability, fill missing contracts; extraction through confined fs |
| SQLite | pkg/bsqlite,sql; apps/bsqlite | use BPOZ/Rust SQL contract, verify SQLite semantics, on-disk interoperability; pinned SQLite fallback only if necessary |
| Network | std/sys/io/tasks; pkg/http,tls,quic,jsonrpc; HTTP package dependencies | TCP/UDP/DNS, HTTP 1.1/2, deadlines, pooling, trust; loopback-only fixtures by default |
| SSH | pkg/pty and existing transport/crypto where applicable | no assumed SSH donor; port required transport/host-key/agent/channel semantics from pinned XSH oxish-client or ZXSH design, test interoperability |
| Linux/ELF, system, users | pkg/abi,binfmt; std/sys,ffi | Linux-specific calls, namespace, mount, account and ELF contracts |
| Terminal/interactive | pkg/terminal,pty,vt,tui; apps/bterm | real PTY behavior and tools, interactive semantics |
| Verification | pkg/verify, compiler/prove, built-in seeded tests | port narrow invariants, reuse XSH Lean corpora; not a proof of all bxsh |
| Tooling | compiler/drive, query, lint, find, lsp; skills/blood; apps/bdev | local guide/version pin, tooling algorithms, not substitution of Blood CLI for XSH CLI |

The actual full std/pkg inventory is retained, including transitive dependencies. UI/GPU/audio/database servers/ML packages are not required qualification surfaces unless a dependency or real consumer proves otherwise. Missing donors are explicit implementation tickets. No C/Rust/Zig hidden interpreter fallback; a narrow audited FFI dependency with documented necessity may be admitted separately (e.g. libc or qualified SQLite). Crypto/TLS/SSH stay experimental pending owner review; no live credentials or production endpoints.

## Semantics

Follow BPOZ apps/zxsh boundaries, adapted to Blood: source/span/lexer/parser -> AST -> loader/module graph -> type/effect checker -> indexed typed IR -> independent verifier -> evaluator/host registry. Implement tree-to-IR path from first vertical slice; do not maintain a second interpreter. Use dense IDs and arena-owned immutable program/type/module graphs, owned runtime values and explicit resource handles; choose representation after small ownership/aliasing probes. Shared semantic contracts belong to coordinator, not lane-local clones. Blood service substitution is a host capability seam, not XSH's effect semantics. Preserve evaluation order, mutable aliases, closures, error identity, integer/float semantics, effect admission, resource cleanup and cancellation as observed in Rust XSH. Never turn a Blood trap into a successful XSH result. Verify IR before execution, bound resource use, retain source provenance and reject unsupported constructs with stable bxsh.unsupported labels. No transpilation-to-Blood or JIT as initial path. Keep CLI, builtin/API metadata, stdlib and native registration generated or checked from pinned XSH inputs where practical. Rust SPEC/Lean describes intent; pinned observed Rust behavior determines compatibility until explicit pin review. Report contradictions, do not fix reference by stealth.

## Dependency-driven sequence

All gates begin proposed. Do not delay core frontend until every library is finished. Each ID below is a seed ticket to enter into TODO.md with explicit after dependencies; expand only from evidence. Independent lanes start after shared workspace interfaces exist; one writer per overlapping module.

| ID | Deliverable | After |
| --- | --- | --- |
| T00 | Fleet bootstrap, lock and task contracts, provenance/importer, isolated stores | none |
| T01 | Acquire verified Blood seed, full source snapshot, donor tests and license inventory | T00 |
| T02 | Native musl compiler/bootstrap/linker proof: build stage1, stage2 and minimal native executable; compare stage2/stage3 behavior; inspect ELF, loader, dependencies | T01 |
| T03 | BPOZ oracle, negative controls, target inventory, native reference receipts, paired runner and frozen closing sets | T00 |
| T04 | Blood ownership/service/cancellation/ABI probes; freeze shared value, host and test interfaces | T01 |
| T05 | Minimal bxsh and bxsht end-to-end parse/check/lower/verify/eval/print + rejection; app package exports | T04,T03 |
| T06 | Hermetic relocation, failing external compiler sentinel, standalone consumer and native toolchain qualification | T02,T05 |
| L10 | collections, bytes, numeric, Unicode, time, hashes | T04,T03 |
| L11 | rooted fs, transfer, metadata, walking, atomic publication | T04,T03 |
| L12 | process argv/status, supervision, pipes, timeouts/cancellation | T04,T03 |
| L13 | JSON, YAML/TOML/INI/CSV, regex/diff/patch | L10,T03 |
| L14 | compression/archive and verified extraction | L10,L11 |
| L15 | SQLite storage and semantic contracts | L10,T03 |
| L16 | network/DNS/HTTP/trust/TLS, loopback fixtures | L10,L12 |
| L17 | SSH/PTY/terminal and Linux/ELF/identity contracts (split into independent tickets) | L12,T03; SSH also L16 |
| X10 | syntax/checker closure: types, patterns, Results/Optional, functions, effects, modules, nested diagnostics | T05,L10 |
| X11 | typed runtime: closures, control flow, defer, pipelines/streams, tests and lifecycle | X10 |
| X12 | fs/process/effects and core shell forms; use unchanged stdlib | X11,L11,L12 |
| X13 | codecs/regex/archive/SQLite registration and unchanged native suites | X11,L13,L14,L15 |
| X14 | networking/SSH/interactive and remaining native surface | X12,L16,L17 |
| X15 | xsht tools: check/test/fmt/lint/api/guide/trace and all commands from target inventory; xshi/embedding boundary inventory and implementation | T05; features integrate against X10-X14 |
| X16 | Linux-specific and PID1 tests in disposable native guests; host-dependent cases distinctly measured | X12,L17 |
| X17 | complete parity, unchanged Buildlib/Repomod, exact revision release gate | T06,X10-X16 |
| P10 | startup/preparation/runtime attribution and matched benchmarks, verified optimization slices | T05, stable kernels as available |
| R10 | upstream Blood refresh planner, isolated upgrade branch and rollback proof | T01 |
| R11 | XSH drift review and separately qualified target update | T03; promotion after X17 or explicit owner decision |

T0 gate: isolated build and oracle controls; native toolchain qualification remains explicit T06. Library gates: L10-L13 local substrate, L14-L15 codecs/storage, L16 network, L17 SSH/Linux/terminal. X gates: X10 pure language; X11 evaluator; X12-X13 systems core; X14-X16 complete application; X17 release. At each freeze closing sets by native reference pass/skip and capability labels, permit moving a case later only with explicit dependency evidence. If no open ticket and closing set incomplete, select file with fewest remaining gaps, ties by most case IDs then path. Close semantic families not individual fixtures. No donor rabbit holes disconnected from XSH.

## Oracle, ratchets, and proof

Port BPOZ scripts/zxsh-inventory.py, zxsh-parity.py, zxsh-drift.py and zxsh-fleet.py contracts, paired cases/controls and inventory at the source pin, respecting license. Use pinned Rust xsh/xsht as primary executable oracle; ZXSH as an additional differential comparator, never majority vote. Build/reference receipt records source commit, compiler/lock hashes, target/flags, executable digests, fixture versions, host capabilities and native/emulated attestation. Recreate native outcomes on this host; BPOZ's 16,591/17,829 protected outcomes and a181c6c5 trial are useful context, not inherited passes. Include tests/xsh, core tests, native Rust-host integration cases as portable black-box contracts, showcases, dev tests, API/schema and CLI inventory, Lean corpora and unchanged consumers. Every omitted case has a disposition. Compare exit, stdout/stderr (structured diagnostics where needed), fs tree and metadata, effects, subprocess lifecycle and cleanup, not just pass counters. Fixtures isolated with bounded watchdog and no external writes. Explicit unsupported is not a pass; no silent skip, timeout or setup error promotion. Expected-failure cases require evidence of correct failure cause. Negative controls mutate return values/diagnostic/runner selection and demonstrate red gates.

Keep target-scoped immutable inventory, generated passing.txt/frontier.tsv, closing/witness sets and raw receipt hashes. Protect passing and correctly skipped IDs after two agreeing complete native runs of the exact artifact. Baseline ratchet only grows except independently reviewed spurious pass repair. Frontier can unmask additional gaps; never hide them. Full qualification independently requires no unexplained discrepancies or unsupported required cases, nonzero suite, no missing/extra IDs, all required capabilities measured (or explicit release scope restriction), native artifact checks, isolated unpacked product runs and exact green CI. Never call an emulated or fixture-limited run native full qualification. Promote only exact tested revisions. Preserve receipts outside disposable scratch. Linux amd64 first, then separate arm64 ratchet. Linux host constraints must not block unrelated lanes.

Use Blood seeded tests and deterministic services for negative/edge contracts (short I/O, error propagation, allocation failure where injectable, cancellation, partial progress, resource cleanup), property tests for parser/value/IR and existing Lean corpus comparisons. Independent verifier mutation tests and small finite model checking pilots for lifecycle transitions and typed IR invariants. Keep proof scope explicit.

## Performance and agent work

First establish a benchmark baseline with Rust and ZXSH at compatible source pins: empty startup, parser/check/lower/verify by stage, small script, large import graph, process pipelines, filesystem tree, codecs, unchanged Buildlib and Repomod operations. Record cold/warm wall/CPU, peak RSS, allocations, artifact size, build/check time, p50/p95 and raw alternating samples on an isolated native machine. Target Rust parity on representative CPU/RSS and no regression of correctness; not a release promise. Optimize measured stable kernels without waiting for all features. No speculative cache/AOT/JIT; if preparation dominates, test immutable verified artifacts with full transitive inputs, target and compiler identity, atomic publication and corrupt-cache fallback. Compare cache-disabled results.

Use vendored Blood skill, local guide/map, compiler workflow and private worktree stores. Record repeated agent friction and offer minimal upstream repros; optionally use lab to compare cost per verified Blood vs Zig/Rust task using fresh matched slices, not as a blocking dependency. No model fine-tuning during bootstrap. Integrator owns interfaces, package graph, locks, ratchets, TODO and integration. Use usr orchestrate/worktrees, bounded worker lanes with inexpensive routine workers and stronger reviewers on semantic/ownership/ABI problems. Follow current fleet routing rather than hardcoding historical BPOZ models. Respect agent-admit/host resource constraints; reserve capacity for builds and gates; no benchmarks on contended hosts. Small tested merges, reassign unblocked workers, no bespoke coordination infrastructure.

## Upstream refresh

Blood tip changes rapidly; review weekly and after relevant upstream fixes, but never auto-advance main. R10 generates candidate source SHA, seed/tool lock changes, package dependency/API/syntax/ownership/target drift, new notices, patch applicability, tests added/removed and impact report. Fetch into immutable staged source, verify digests and license, commit pristine snapshot separately, then replay integration patches; run donor tests, stage1/2/3 bootstrap checks, musl ELF checks, relocation/export, complete parity/ratchet and unchanged consumer gates; compare performance and codegen regressions. Keep previous source, compiler and release receipts for rollback; update toolchain pin only in a reviewed green upgrade PR. An upstream failure parks refresh, not feature development. Never combine Blood refresh and XSH semantic pin bump in one change. XSH drift separately inventories added/changed APIs, native tests and semantics and replays old/new Rust references; migrate target only after reviewed baseline transition preserving old receipts. Do not chase both upstream tips per ticket.

## Working loop and definition of done

Read this roadmap, todo list --json, current pins and gate evidence. Pick first unblocked ready ticket; run independent lanes in worktrees. Cases first, then smallest implementation; import donors as pristine snapshot, port/build integration, semantic fixes in separate commits. For every change run focused tests, whole selected paired sweep, app tests, check/lint, standards select --base, and relevant library/export/native gates. Coordinator alone updates generated ratchets and closing sets after clean batch verification; no manual edits. If a new reachable case diverges, fix or explicitly refuse (never regress protected outcomes). Report exact commands/counts/status and unresolved skips, source revision, artifact digest and raw receipt. Three consecutive implementation commits without ratchet/family/witness progress -> park with evidence and smallest open question; move to next ready ticket. Infrastructure deliverables exempt. Missing capability blocks only dependent lane. Reference defects are reproduced locally at pinned and current tip, documented and filed in XSH if appropriate; match pinned behavior unless owner authorizes difference. Upstream Blood ownership unsoundness or toolchain corruption blocks affected qualification; isolate and record minimal repro, don't bypass checks to pass. External upstream changes and production adoption require separate approval. At milestone gate independent fresh-context review, reconcile all blocked/parked tickets, record exact evidence and open next gate. Do not claim completion based on prose, static check alone or green test subsets.

## First dispatch

Coordinator T00; oracle lane T03 immediately after task contract; bootstrap lane T01/T02; runtime architecture lane T04/T05 with fixture interfaces; donor lane dependency graph and L10, then L11/L12; independent verification lane negative controls and native qualification. Start first meaningful unchanged XSH pure-language case as soon as T05 runs; do not await network/SSH. Before any full-scale campaign verify native toolchain viability and first end-to-end slice; if musl compiler fails keep explicit temporary seed bridge and advance independent host-neutral tests while fixing toolchain. Production stays Rust. No vendor import, test run or qualification has occurred merely by committing this plan.
