# Running the Transfusion campaign

A runbook for a new agent picking this repository up. Read
[docs/roadmap.md](roadmap.md) (pins, scope, readiness checklist, R0–R4 sequence) and
[README.md](../README.md) first. This file is the how-to: state, commands, inputs, gates. The
owner's brief for the Linux pass is [resume-prompt.md](resume-prompt.md).

## 1. State you are inheriting

- **The pause is over.** The owner resumed the campaign on 2027-01-01, on Linux x86-64. R0-R2
  are done (on macOS arm64). R3 (TRF-48) has its Linux baseline; adopting the epoch is
  open, and so is R4. Tickets are in `work/tickets/`.
- **Scope: Linux x86-64**, with macOS arm64 recorded. The two hosts keep separate reference
  outcomes and baselines; never compare counts across them.
- **Pinned Blood**: v0.0.30, `locks/blood.json` (source `c28f0905…`, seed v0.0.29 `f9d08c66…`);
  the Linux seed is in `locks/blood-linux-x86_64.json` (`9b79537d…`, 136,750,597 bytes).
- **Active XSH semantic epoch**: `xsh-6aa5a740` (`apps/bxsh/compat/epochs/epochs.json`),
  protected frontier 13,332 / 17,829 (74.78%), strict-v2 judge, records in
  `apps/bxsh/compat/frontier/`. **Candidate epoch** `xsh-252324ac`: 19,351 test bodies,
  13,306 provisionally protected, adoption pending two agreeing complete runs.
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

## 2. Create the working inputs

Everything in `.work/` is disposable and reproducible; recreate only what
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
  on macOS, or plain `sh scripts/bootstrap-chain.sh dev-apps-build` on Linux x86-64
  (see `docs/toolchain.md`, `docs/buildlib-adoption.md`). The completed build leaves binaries at
  `.work/chain/out/{xsh,xsht}`. Pass `HOME`/`TMPDIR` under `.work/` as the campaign did.
- **On Linux** the compiler is a glibc program and `xsh`/`xsht`/`bxsht` are static musl. The host
  needs a C compiler, `musl-dev`, `musl-tools`, `iproute2` and util-linux, 16 GB of memory plus
  swap, and root for the test confinement (`scripts/confine-linux.sh` drops to uid 1000). Build
  the reference with `CC_x86_64_unknown_linux_musl=musl-gcc` and
  `--target x86_64-unknown-linux-musl`; the system `cc` links glibc-only symbols into it.

## 3. Commands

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

The nine readiness gates are listed in `docs/roadmap.md` ("Resume-readiness"): 1-3, 5-7 and 9
are done; 4 (new XSH epoch, TRF-48) and 8 (owned-code deletion audit) remain.

The order (R0-R2 are done; open tickets are in `work/tickets/`):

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
- One baseline per host; no claim for a host from another host's run.
- No Blood production dependency for consumers; candidates are implementation/design/contract
  transfers. License flags: GPL and unconfirmed/review-needed are study-only; unaudited crypto
  never production.
- No hidden fallback interpreter; no implicit downloads or un-locked toolchains; never
  hand-edit generated docs (run the generators).
