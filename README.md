# Transfusion

Transfusion is a maintained, offline Blood ecosystem for Laputa: a **Blood distribution and
qualification infrastructure** (pinned compiler/stdlib/seed, reproducibility and refresh gates),
an **ecosystem corpus** with a donor index, and an **alternative implementation substrate**
(`bxsh`, `bxsht` — an independent Blood implementation of XSH — and transferred donor
implementations for the rest of the fleet). It follows
[big-pile-of-zig](https://github.com/joshuarli/big-pile-of-zig)'s import, compatibility,
ratchet and qualification strategy: sources, seeds and tools are pinned; imports and upstream
refreshes are explicit, reviewed operations; Buildlib is the build and release substrate.

## True state (2027-01-02)

- **Status: running, on Linux x86-64.** R0-R2 (bounded `read_prefix`, Blood v0.0.30, the new XSH
  epoch's census) were done on macOS arm64. R3 (TRF-48) has its
  Linux x86-64 baseline; adopting the epoch is still open. R4 (parity weighted by
  real consumers, donor adoption, deletion) goes on. Start from the
  [runbook](docs/resuming.md).
- **Pinned Blood**: v0.0.30 (`anomalyco/blood@c28f0905…`, upstream bootstrap seed v0.0.29;
  `locks/blood.json`, and `locks/blood-linux-x86_64.json` for the Linux seed). v0.0.25 stays the
  rollback.
- **Semantic oracle epoch**: XSH `6aa5a740` (`apps/bxsh/compat/epochs/epochs.json`), strict-v2
  native ratchet at **13,332 / 17,829 (74.78%)** protected outcomes: 12,079 genuine passing
  tests, 1,240 correctly matched skips, 13 exact failure matches (two agreeing complete sweeps
  runs 53–54; `receipts/frontier/README.md`), macOS arm64. The next epoch, `xsh-252324ac`, has
  19,351 test bodies. Linux x86-64 protects the 16,559
  that matched in all five complete runs, no two of which agreed exactly
  ([record](apps/bxsh/compat/epochs/xsh-252324ac/linux-x86_64/README.md)); macOS arm64 has a
  separate provisional set ([record](apps/bxsh/compat/epochs/xsh-252324ac/README.md)).
- **Code state**: main carries the wave-5 `bxsh`/`bxsht` work (landed through `16a8e0de`, docs at
  `b2225935`) plus the preparation commits (R0 bounded `read_prefix`, epochs, corpus data,
  skills, docs, tickets). All gate evidence is recorded under `receipts/`.
- **Corpus**: three layers — discovery index, curated donor corpus, qualification corpus — in
  `corpus/blood/` (`sources.json`, `capabilities.json`, `fleet-mapping.json`, vendored slices in
  `vendor/`); generated reports in `docs/blood-corpus.md` and `docs/fleet-donor-map.md`.
- **Scope**: Linux x86-64 for the current pass, with macOS arm64 recorded as a separate host
  baseline. Linux arm64 and musl guest qualification wait for an owner decision. See the
  [scope decision](docs/roadmap.md#linux-x86-64-scope-decision-2027-01-01).
- **What remains unqualified**: Blood itself is pre-alpha (ownership and cryptography
  limitations); Rust XSH remains the production default. Nothing here claims Blood is
  production-ready or that donor code is a drop-in replacement.

## What to read first

- [docs/roadmap.md](docs/roadmap.md) — pins, scope, sequence (R0–R4), readiness checklist.
- [docs/resuming.md](docs/resuming.md) — how to resume: state, commands, candidate inputs, gates.
- [docs/blood-corpus.md](docs/blood-corpus.md) — corpus layers, discovery, licensing, intake.
- [docs/fleet-donor-map.md](docs/fleet-donor-map.md) — generated bidirectional Blood↔fleet donor map.
- `.agents/skills/` — [blood-rebase](.agents/skills/blood-rebase/SKILL.md) (compiler refresh),
  [blood-corpus](.agents/skills/blood-corpus/SKILL.md) (discovery/donor corpus),
  [xsh-retarget](.agents/skills/xsh-retarget/SKILL.md) (semantic epoch / frontier re-anchoring).
