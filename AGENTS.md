# Agent guide

Read [docs/roadmap.md](docs/roadmap.md) first: it fixes source pins, scope, the readiness
checklist and the sequence. Then [docs/resuming.md](docs/resuming.md) is the runbook for picking
the campaign up again.

- **State.** The owner paused implementation pending Blood language stabilization; a 2027-01-01
  preparation pass left the repo ready to resume (R0–R4 in the roadmap, tickets TRF-45..).
  Do not run sweeps, qualification or pin promotion while paused; do the preparation repairs and
  docs as directed. macOS arm64 (`aarch64-apple-darwin`) only; Linux/musl deferred; never claim
  Linux qualification.
- **Pins.** Blood pinned in `locks/blood.json` (v0.0.25); the next candidate lives in
  `locks/blood-candidate.json` (v0.0.30, unacquired). XSH semantic epochs are in
  `apps/bxsh/compat/epochs/epochs.json` (active `xsh-6aa5a740`, candidate `xsh-252324ac`).
  Never change source or semantic pins during feature work; a refresh and an epoch migration are
  separate reviewed operations.
- **Skills.** Use [blood-rebase](.agents/skills/blood-rebase/SKILL.md) for compiler/stdlib/package
  refresh and promotion, [blood-corpus](.agents/skills/blood-corpus/SKILL.md) for discovery,
  provenance, licensing, donor matching and corpus qualification, and
  [xsh-retarget](.agents/skills/xsh-retarget/SKILL.md) for semantic epoch refreshes and frontier
  re-anchoring.
- **Corpus and donor map.** `corpus/blood/{sources,capabilities,fleet-mapping}.json` are the
  machine-readable records; `docs/blood-corpus.md` and `docs/fleet-donor-map.md` are generated
  from them (run the generators, never hand-write inventories). Donors are candidate
  implementation/design/contract transfers into the XSH stack, not drop-ins; keep license flags
  (GPL and unconfirmed = study-only, unaudited crypto = no production adoption; do not add Blood
  as a production dependency of consumers).
- **Evidence.** Keep receipts under `receipts/`, runnable gates under `scripts/` (frontier,
  refresh, oracle, corpus) and the protected frontier at
  `apps/bxsh/compat/frontier/` (13,332 / 17,829). Executable contracts first; Rust XSH at the
  epoch pin is the primary oracle; no hidden fallback; timeouts are not matches; two agreeing
  complete runs before promotion or ratcheting; never silently advance pins.
- **Resources.** Locked toolchain and Buildlib tasks only, no implicit downloads or fallback;
  isolated stores; bounded resources. `scripts/frontier.py run --memory-mb N` caps candidate
  children (0.2 s sampling) — always pass it on sweeps so a runaway test cannot exhaust the host.
- **Lanes on "continue the campaign".** Read the tickets and roadmap, pick the first unblocked
  ticket, run independent lanes in separate worktrees, commit coherent Conventional Commits and
  fast-forward main. Keep production XSH unchanged.
