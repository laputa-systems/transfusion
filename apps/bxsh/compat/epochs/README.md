# BXSH semantic epochs

A **semantic epoch** is one frozen Rust XSH test corpus that BXSH compatibility is scored
against: a commit of `laputa-systems/xsh`, the complete set of test ids in that tree (the
**denominator**), the recorded reference outcomes for every id, and the **protected baseline**
(the outcomes the strict-v2 ratchet preserves). `epochs.json` is the machine-readable index;
this file states the rules.

Why epochs: the protected frontier is a ratchet over a fixed denominator. When the XSH oracle
moves far enough that tests change, the old denominator no longer means “the same tests”; a new
epoch accounts for the change explicitly instead of silently mutating 17,829 into something else.

## Current epochs

| id | XSH commit | state | denominator | protected, macOS arm64 | protected, Linux x86-64 |
| --- | --- | --- | --- | --- | --- |
| `xsh-6aa5a740` | `6aa5a740ab1fb218bad6ec161c96edbfda9d99c8` | active | 17,829 | 13,332 (74.78%) | — |
| `xsh-252324ac` | `252324ac82cfd54fd9cb2679bb10d8d9f5088dab` | candidate | 19,351 | 13,306, provisional | 16,559, matched in all five runs; no two agreed exactly |

`xsh-252324ac` is 3,326 commits ahead of the active epoch. Each host has its own reference
outcomes and protected set: [macOS](xsh-252324ac/README.md),
[Linux](xsh-252324ac/linux-x86_64/README.md). Never compare or merge the two. The epoch stays a
candidate until `xsh-retarget` adopts it.

## Rules

1. **One corpus, one epoch.** Each epoch owns its denominator, reference receipts and baseline
   under `apps/bxsh/compat/`. `apps/bxsh/compat/frontier/` (and `pins.json` target) are the
   active epoch's records. A new epoch gets its own records path (`apps/bxsh/compat/epochs/<id>/`
   or a new `frontier-<id>/`), never an in-place reshuffle of the active one.
2. **Compiler refreshes never change the epoch.** A Blood refresh (`.agents/skills/blood-rebase`)
   scores the candidate against the active epoch unchanged. Moving the XSH semantic pin is
   `xsh-retarget`'s operation and is reviewed separately.
3. **The old epoch stays reproducible.** When a successor epoch is adopted, the old epoch's
   protected ids, outcomes and baseline are retained unchanged as an independent regression
   suite. Nothing is deleted or rescored.
4. **Every test-id difference is attributed.** The epoch migration produces a differential
   inventory against the previous epoch: `added`, `removed`, `unchanged`, `changed-verdict`
   (reference outcome changed), `superseded` (the test is replaced by another), each with an
   explicit reason citing the XSH commit or change (test rewritten, API changed, runner change,
   flake waiver). Unattributed differences block adoption.
5. **Own records.** A new epoch starts with no protected set. It gets: a frozen revision, the
   full reference census (strict-v2 judge, native macOS arm64 reference binaries, host named),
   a chosen protected baseline, and two agreeing complete runs confirming that baseline before
   adoption. Rows inherited from the old epoch may only be pre-seeded where the differential
   says unchanged and the reference outcome is identical.
6. **Align with ZXSH where practical.** The new semantic pin should match the ZXSH
   (big-pile-of-zig) semantic target when the two can be reconciled; record every divergence.
7. **Never rewrite history.** Old receipts, `receipts/frontier/run-*`, `receipts/TRF-41/…` and
   landing-gate records stay as written.

## Establishing a new epoch (R3, sketch)

1. Freeze the candidate XSH commit (e.g. `252324ac8`) and record it in `epochs.json` as
   `candidate-unqualified` with `observed_on`.
2. Build the reference `xsh`/`xsht` at that commit (native macOS arm64) and enumerate every
   test id (`xsht test --list` / the frontier census path used for 17,829).
3. Record reference outcomes for every id with the strict-v2 judge; write the census receipt.
4. Produce the differential against `xsh-6aa5a740` (per id: added/removed/unchanged/changed)
   and attribute every change.
5. Choose the protected baseline (unchanged inherited ids with identical reference outcome +
   newly passing boundary rows) and confirm it with two agreeing complete runs (no candidate
   memory runaway: `--memory-mb` and the 0.2 s sampling in `scripts/target_runner.py`).
6. Update `epochs.json`, `apps/bxsh/compat/pins.json` (target/zxsh_semantic_target), the
   frontier records path and `receipts/`, and state the old epoch's regression-suite role.
7. Run `scripts/frontier.py verify` for the new records; keep the old epoch's verify green.
