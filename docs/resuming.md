# Resuming the Transfusion campaign

A runbook for a new agent picking this repository up. Read
[docs/roadmap.md](roadmap.md) (pins, scope, readiness checklist, R0–R4 sequence) and
[README.md](../README.md) first. This file is the "how to resume": state, commands, candidate
inputs, gates.

## 1. State you are inheriting

- **Owner pause → preparation complete.** The owner paused BXSH implementation pending Blood
  language stabilization (2026-12-30). A preparation pass (2027-01-01) repaired the one open
  defect, refreshed docs/skills, built the corpus census, the fleet donor map and the epoch
  records, and filed tickets TRF-45.. in `TODO.md`. No qualification ran in that pass.
- **Scope: macOS arm64 only** (`aarch64-apple-darwin`). Linux/musl is deferred; never claim it.
- **Pinned Blood**: v0.0.25, `locks/blood.json` (source `427981f4…`, upstream bootstrap seed
  v0.0.23 `f211878a…`). **Candidate**: v0.0.30 (`locks/blood-candidate.json`, source
  `c28f0905…`, seed v0.0.29 `f9d08c66…`, 131,539,117 bytes) — recorded, not acquired/promoted.
- **Active XSH semantic epoch**: `xsh-6aa5a740` (`apps/bxsh/compat/epochs/epochs.json`),
  protected frontier 13,332 / 17,829 (74.78%), strict-v2 judge, records in
  `apps/bxsh/compat/frontier/`. **Candidate epoch** `xsh-252324ac` (3,326 commits ahead) is
  registered as `candidate-unqualified` with no denominator.
- **Code state**: wave-5 `bxsh`/`bxsht` work landed through `16a8e0de` (main `b2225935`), then
  the preparation commits (R0 bounded `read_prefix` at `b296889e`, epochs, corpus, skills,
  docs, tickets). `docs/roadmap.md` Status has the full record.
- **Corpus / donor map**: `corpus/blood/{sources,discovery,capabilities,fleet-mapping}.json`,
  vendored slices in `corpus/blood/vendor/`, generated reports `docs/blood-corpus.md` and
  `docs/fleet-donor-map.md`. Regenerate the docs with `scripts/corpus/census.py` and
  `scripts/corpus/fleet_map.py`; never hand-edit them.
- **Skills**: `.agents/skills/blood-rebase/` (compiler refresh + promotion),
  `.agents/skills/blood-corpus/` (discovery/licensing/donor matching),
  `.agents/skills/xsh-retarget/` (semantic epoch + frontier re-anchoring). Load the one that
  matches the ticket before working.

## 2. Recreate the removed working inputs

The pause cleanup deleted the whole `.work/` directory (build stores, std store, reference
inputs, frontier runs). Everything in `.work/` is disposable and reproducible; recreate only what
the ticket needs, inside `.work/` (git-ignored via `.git/info/exclude`).

- **Reference XSH source** at the epoch pin `.work/xsh-ref`:
  `git -C ~/repos/laputa-systems/xsh archive 6aa5a740ab1fb218bad6ec161c96edbfda9d99c8 | tar -x -C .work/xsh-ref`
  (or `gh api repos/laputa-systems/xsh/tarball/6aa5a740…`).
- **Reference binaries** `.work/ref/{xsh,xsht,xsh-test-helper}`: rebuild per
  `docs/testing.md` ("Running the oracle", `RUSTC_WRAPPER=""`) or recover from the oracle build
  receipts; check the pinned digests in `docs/testing.md` (xsh `8e73634a…`, xsht `8e283d2b…`,
  helper `cfac5478…`).
- **Blood seed + toolchain**: re-acquire the locked seed from `locks/blood.json` with
  `scripts/acquire-seed.sh` (explicit, offline after that) and build the chain with
  `SDKROOT=/Applications/Xcode.app/Contents/Developer/Platforms/MacOSX.platform/Developer/SDKs/MacOSX.sdk sh scripts/bootstrap-chain.sh dev-apps-build`
  (see `docs/toolchain.md`, `docs/buildlib-adoption.md`). The completed build leaves binaries at
  `.work/chain/out/{xsh,xsht}`. Pass `HOME`/`TMPDIR` under `.work/` as the campaign did.
- **Candidate Blood v0.0.30** (R1 only): clone `anomalyco/blood` and check out
  `c28f09053cb2fdabfd3bd6ee6aa8222ad3614309`; the seed is `blood-0.0.29-macos-arm64.tar.gz`
  (size/sha256 in `locks/blood-candidate.json`). Never do this by changing `locks/blood.json`.

## 3. Commands (macOS arm64)

```sh
# Check the candidate tree
.work/chain/out/xsht check <file>

# Owned bxsh tests (incl. the new read_prefix regression test)
.work/chain/out/xsht test --exact-id bxsh/tests/runtime_methods_tests.blood::runtime_methods_read_prefix_is_bounded

# Reference-compat oracle slice xsh-ref (S1, X12a, argv)
python3 scripts/oracle.py verify ...

# Protected frontier gate (ALWAYS pass --memory-mb: a runaway test once took 180 GB)
python3 scripts/frontier.py run \
  --candidate .work/chain/out/xsht --candidate-xsh .work/chain/out/xsh \
  --source .work/xsh-ref --reference-dir .work/ref \
  --protected-baseline apps/bxsh/compat/frontier/baseline.json \
  --timeout 120 --memory-mb 4096 --jobs 4 --out-dir .work/verify/gate

# Verify committed frontier records / ratchet two agreeing runs / refresh plan+verify
python3 scripts/frontier.py verify
python3 scripts/frontier.py ratchet --run <a>/run.json --run <b>/run.json
python3 scripts/refresh.py plan --help   # full flag list; candidate commit/tree, seed, archive
python3 scripts/refresh.py verify ...
```

Reproduce the read_prefix frontier rows alone:
`python3 scripts/frontier.py run ... --file tests/xsh/stdlib/path_read_prefix.xsh` (expect 6/6
matched, `regressed: []`).

## 4. Gates and order

The nine readiness gates are listed in `docs/roadmap.md` ("Resume-readiness"): 1, 2, 5, 6, 7, 9
are done; 3 (v0.0.30 qualification), 4 (new XSH epoch), 8 (owned-code deletion audit) remain.

Resume in this order (tickets TRF-45.. in `TODO.md`):

1. **R0 restore** (TRF-45): reseed + rebuild current main; run the new read_prefix regression
   test and the read_prefix frontier rows; re-run the check / bxsh suite. Ticks nothing new by
   itself but confirms gate 1 on a rebuilt tree.
2. **R1 Blood refresh** (TRF-46, `blood-rebase`): v0.0.25 → v0.0.30 as one coalesced candidate;
   intermediate migrations in order; new ownership checks + AArch64 Clang requirements; score
   against epoch `xsh-6aa5a740` unchanged (13,332 protected; two agreeing complete sweeps;
   timeouts are not matches; isolated stores; rollback retained). Ticks gate 3.
3. **R2 XSH inventory** (TRF-47, `xsh-retarget`): census `252324ac8`, differential against the
   active epoch, attribute every changed/superseded test; align with ZXSH where practical.
4. **R3 new epoch** (TRF-48): own denominator, reference outcomes, protected baseline, two
   confirming runs. Ticks gate 4. The old epoch stays as an independently reproducible
   regression suite.
5. **R4 resume implementation** (TRF-49): consumer-weighted parity (fleet donor map), donor
   adoption, duplicate deletion. Independent lanes: corpus refresh (TRF-50), fleet mapping
   (TRF-51), Python→XSH (TRF-52), subsumption + owned-code deletion audit (TRF-53; ticks gate 8).

## 5. Things that must not change

- `locks/blood.json` pin and the active epoch (`xsh-6aa5a740`) unless a reviewed promotion or
  epoch adoption (with its receipts) says so; a compiler refresh never edits the epoch.
- macOS arm64 scope; no Linux qualification claims.
- No Blood production dependency for consumers; candidates are implementation/design/contract
  transfers. License flags: GPL and unconfirmed/review-needed are study-only; unaudited crypto
  never production.
- No hidden fallback interpreter; no implicit downloads or un-locked toolchains; never
  hand-edit generated docs (run the generators).
