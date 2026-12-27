---
name: blood-rebase
description: Refresh Transfusion's pinned Blood compiler, stdlib and package snapshot, migrate owned code, eliminate redundant implementations and qualify the new toolchain without weakening XSH parity. Use for new Blood releases, upstream API drift, or donor consolidation.
---

# Blood rebase

Read `AGENTS.md`, `docs/roadmap.md`, `docs/blood-corpus.md`, `build.xsh`, `scripts/refresh.py` and the previous promotion receipt in `receipts/TRF-33/promotion/`. This is the R10 workflow, not a second toolchain system. Use the existing Buildlib bootstrap, refresh planner/verifier, isolated stores, and strict frontier runner. Do not reset the ratchet or alter the XSH semantic target. Current qualification scope is macOS arm64; Linux/musl remains deferred.

## 1. Freeze inputs and establish the control

- Coordinator owns pin/lock/manifest/workspace edits, snapshot and integration; one candidate branch, one writer per shared implementation file. Preserve the prior compiler/source/seed/store identity and rollback receipt. Record current main and current protected-baseline digest; do not reuse stale historical gates.
- Resolve the selected release tag to its immutable source commit and Git tree. Read release notes, UPGRADE.md, migration rules and actual package/API changes since the current qualified pin. Inspect the candidate's own seed manifest; the release artifact and bootstrap seed can be different versions. Lock exact source/tree, seed URL, size and SHA-256, toolchain, sysroot, closure and migration inputs. Acquire explicitly; ordinary checks/builds run offline.
- On current main with old Blood, run a clean build, uncached owned tests, current protected-only gate, S1/X12a/argv and qualified Buildlib/Repomod workloads. Diagnose genuine failures before switching compilers; never attribute a dirty control to upstream. Keep qualification capacity separate from heavy implementation lanes.
- Generate the existing refresh plan from a local upstream Git checkout. Inspect `python3 scripts/refresh.py plan --help` and use its candidate-commit/tree/git/source, seed and archive flags. Include full Git inventory (not the truncated GitHub compare response). Keep preliminary plans distinct from completed promotion evidence.

## 2. Stage and migrate

- Import exactly one pristine `upstream/blood/` snapshot with source manifest and notices. Replay only still-required ordered patches; drop patches absorbed upstream with evidence. Do not hand-edit pristine source or layer old/new stdlibs together.
- Apply the upstream version-specific migration rules to owned code in the isolated candidate worktree; dry-run first, review every rewrite, manually resolve local vendored workspace members not covered by the migrator. Use the locked offline toolchain, not an implicit package update or system Blood. Report compiler/checker failures separately from BXSH semantic failures.
- Build the native chain with `sh bootstrap/buildlib-tasks build.xsh run bootstrap/build`; follow the existing seed, stage1–4, std-store, identity and normalized reproducibility contracts. Use a distinct candidate store identity. Do not bless a reused old store, relax ownership, widen capabilities or bypass verification.

## 3. Converge rather than accumulate

Create a reviewable inventory per owned implementation and donor slice: current callers, source/LOC, upstream candidate symbols and version, semantic differences, license, qualification tests, disposition (replace / thin adapter / retain with reason / catalog-only), deletion target and owner. Compare actual implementations and public signatures, not names alone. Start independent discovery while the bootstrap runs, but switch consumers only after candidate compiler gates.

Priority order:
1. Pure primitives in `libs/bytes`, collections, numeric, unicode, time, hash: use std facilities where equivalent; delete duplicate byte/encoding/hash/math/Unicode code, retaining only XSH semantics. Audit duplicates in `apps/bxsh/src/x12a_std.blood` and evaluator helpers too.
2. `libs/formats/{regex,json,ini,table}.blood`: evaluate `pkg/regex`, `std/json`, `pkg/config`, `pkg/toml`, `pkg/yaml`, `pkg/csv` and `pkg/diff`. XSH regex-lite dialect, byte regex, invalid-input diagnostics, JSON numeric/ordering semantics, INI and table edge cases require differential tests. Retain only the narrow mismatches; do not substitute a similar API with incompatible behavior.
3. `libs/fsroot`, `libs/proc`: adopt `std/sys`, upstream process/IO/task primitives and appropriate `pkg/walk` helpers. Preserve rooted confinement, raw path/argv, fd ownership, timeout, cancellation, process group, reaping and stream cleanup contracts. Never weaken rooted safety for fewer LOC.
4. Prefer upstream `std/compress`, archive packages and `pkg/bsqlite` for remaining archive/SQLite work rather than growing parallel engines. Evaluate local HTTP/PTY needs via upstream packages. Crypto/TLS remains unaudited upstream: no production approval or silent trust change.
5. Audit `corpus/blood/sources.json` and vendored donor slices for duplicated upstream source or superseded implementations. Keep registry/provenance, notices, distinctive compiler-regression fixtures and useful original code. Remove redundant acquired source only after confirming no unique contract or dependency is lost; catalog-only is valid. Do not delete a donor just because upstream offers a similarly named package.

Use narrow semantic adapters, no second generic abstraction layer. Each deletion lands with its caller migration, unchanged XSH contract tests, upstream package tests for the consumed surface, negative controls and before/after production LOC/source bytes/dependency closure. Report actual deletions separately from upstream snapshot growth and generated files. Do not target an arbitrary LOC quota.

## 4. Qualify and promote

- First qualify the compiler/stdlib migration with the owned implementations unchanged except necessary API/ownership migration. Keep consolidation commits separately reviewable and bisectable. Stage the shared package/manifest changes once, then parallelize independent replacements; coordinator integrates small tested commits.
- Run current protected-only gate on every integrated candidate (full current count, no out-of-scope IDs); run uncached owned tests, stage checks, donor and consumed-package tests, S1/X12a/argv, unchanged D10 and all previously qualified Repomod workloads. Check exact streams/exit/effects and nested-interpreter tripwires. New tests do not excuse old regressions. Timeouts are not matches; rerun isolated with explicit limits, record both results.
- For promotion require two agreeing complete strict-v2 native sweeps, preserved current protected set, no spurious matches, bootstrap reproducibility and relocation, and verified sealed candidate compiler/std-store. Run the existing refresh planner with actual promotion receipts and `--promotion-gates`, then `refresh-verify` via Buildlib (or explicit `scripts/refresh.py verify` with recorded paths). Run refresh selftest and negative controls; update hardcoded digest/identity expectations and ratchet receipt defaults only from measured results. Do not reuse old receipts as new evidence.
- Show rollback to old qualified source/seed/store and workload result. Promote only a reviewed exact revision; maintain old store until rollback verified. If blocked, preserve old pin and record smallest reproducer/upstream issue; continue independent BXSH work. No force-push or destructive rebase of main.

## 5. Cadence and handoff

Daily release/tip/API metadata discovery, one active candidate, normally review new stable releases within the existing R10 48–72h candidate cadence; allow urgent reviewed fixes. Never auto-promote a moving tip. Track newer tips without interrupting an active immutable candidate. Report old/new pins and stores, patch drops, donor dispositions, LOC/closure deltas, oracle results, ratchet (passes/skips/failure matches separately), skipped gates, blockers and rollback. Update docs/corpus/locks together when qualified; do not change XSH target or qualification platform during this operation.
