# Resume prompt — Transfusion continuation on Linux x86-64

A self-contained handoff for the agent that picks up Transfusion on a **Linux x86-64** host.
Assume no access to any local disk state from the previous host: everything below is either
fetchable from GitHub by URL + digest, or reproducible from a clean clone.

You are working in **github.com/laputa-systems/transfusion** at `main` = `72de754f` (this document is the commit right after it — run `git log -1` to see the current head).
Read [docs/roadmap.md](roadmap.md) (Resume-readiness, R0–R4) and [docs/resuming.md](resuming.md)
first; this prompt restates what a Linux x86-64 agent needs to know.

---

## 1. What Transfusion is, and where it stopped

Transfusion is a maintained, offline **Blood** ecosystem for Laputa: a pinned Blood
compiler/stdlib/seed distribution with refresh + qualification gates, the Blood ecosystem
corpus (discovery index → curated donor corpus → qualification corpus), a bidirectional
Blood↔fleet donor map, and an independent Blood implementation of XSH (`bxsh`, `bxsht`) —
the alternative implementation substrate for the XSH stack. Rust XSH remains production; Blood
is pre-alpha.

A 2026-12-30 pause (owner) was followed by a 2027-01-01 preparation pass and — on the macOS
arm64 host — the authorised **R0–R3** work: R0 bounded-read repair, R1 Blood v0.0.25 → v0.0.30
refresh against the historical protected frontier, R2 XSH `252324ac8` census/differential, R3
the new semantic epoch. **You own R4: the open-ended BXSH implementation hillclimb** against
the new epoch, plus the independent lanes (corpus refresh, fleet donor map, Python→XSH,
subsumption/deletion audit). Do not restart R0–R3 unless you find a specific defect in them.

## 2. Repositories, pins and digests

| Input | Value |
| --- | --- |
| Transfusion | `https://github.com/laputa-systems/transfusion` @ `main` `72de754f` |
| XSH (oracle) | `https://github.com/laputa-systems/xsh`; active epoch was `6aa5a740ab1fb218bad6ec161c96edbfda9d99c8`; new epoch `252324ac82cfd54fd9cb2679bb10d8d9f5088dab` (master 2027-01-01) |
| Blood candidate (promoted after R1) | `anomalyco/blood` v0.0.30 `c28f09053cb2fdabfd3bd6ee6aa8222ad3614309`, tree `dbecf8ad1cf27da25deb273b0ad3eba7e1e518ec` (8,299 files, 261,703,324 B) — see `locks/blood.json` |
| Blood seed (upstream-declared bootstrap seed for v0.0.30 = **v0.0.29**) | linux-x86_64: `blood-0.0.29-linux-x86_64.tar.gz`, 136,750,597 B, sha256 `9b79537d6096747979ea1d63d92a14aacd4a041ab8e1b4c6e8e74329ab421083`; URL `https://github.com/anomalyco/blood/releases/download/v0.0.29/blood-0.0.29-linux-x86_64.tar.gz` (verified by acquisition on the previous host). macOS arm64: 131,539,117 B `f9d08c66…`; linux-arm64: 132,593,203 B `7d89c373…`; windows: `d171ec13…` |
| Blood v0.0.30 release assets (separate from the bootstrap seed) | `blood-0.0.30-linux-x86_64.tar.gz` 136,224,757 B sha256 `634709a5df3dcea0b6922ad6d48c426cfe92987f1457c4a13e678ab4915cf1ab` (linux-arm64 `db755c91…`, macos-arm64 `302e8fa1…`) |
| ZXSH (big-pile-of-zig) donor/reference harness | `joshuarli/big-pile-of-zig` @ `3e795e6a627c17e33281a61492c70d92f6bedb00` |
| Fleet policy (stuff) | `laputa-systems/stuff` @ `cbd0cfa3fd747afae1bcfc112287d5aa7a86f4e4`; fleet tiers in `stuff/fleet/catalog.toml` |
| Buildlib bootstrap (in-repo) | `bootstrap/buildlib-tasks.lock`: XSH runtime `release-88bad0d59cdda37b04ee8ba4f6c0cccbb165cc59` — for `x86_64-unknown-linux-musl`: `xsh-release-88bad0d5…-x86_64-linux-musl`, 32,240,512 B sha256 `20b5d5536a6cb688aaba0efe5d5adfe7e552b29a70aa2622bc300efd42e238f8`; Buildlib archive `release-ae5fd61a0425ddd345f3145f86882a5a5496db67` (`buildlib-xsh.zip`, 252,057 B, `8d13add5…`) |
| Rust toolchain for the reference XSH build | `nightly-2026-11-09` (from XSH `rust-toolchain.toml`; components `rust-src`, `llvm-tools`; Apple host had `1.102.0-nightly (5b7b37aef 2026-11-08)`, LLVM 23.1.5) |
| XSH release assets | GitHub releases are tagged `release-<commit>`; Linux assets are `xsh-release-<sha>-x86_64-linux-musl` / `xsht-…-x86_64-linux-musl` (+ `.sha256`, and a per-release `SHA256SUMS`). No release exists for the epoch commits themselves — build reference binaries from the pinned commit. |

`locks/blood.json` is the qualified pin; `locks/blood-candidate.json` records the candidate and
the verified linux-x86_64 seed. `apps/bxsh/compat/epochs/epochs.json` is the semantic-epoch
index.

## 3. What is host-independent (already committed, no local state needed)

Read these from a clean clone:

- **Pins/locks**: `locks/blood.json`, `locks/blood-candidate.json`, `apps/bxsh/compat/pins.json`,
  `apps/bxsh/compat/epochs/epochs.json` (+ per-epoch JSON records).
- **Corpus** (three layers, machine-readable): `corpus/blood/sources.json`,
  `corpus/blood/discovery.json` (1,362 blood-watch repos + awesome-blood + search discoveries),
  `corpus/blood/capabilities.json`, `corpus/blood/fleet-mapping.json` (47 consumers, 48 donors,
  96 candidate mappings), `corpus/blood/vendor/<owner>/<repo>/` (manifest-verified slices),
  `corpus/blood/*.manifest.json`. Generated reports: `docs/blood-corpus-census.md`,
  `docs/fleet-donor-map.md` (do not hand-edit — regenerate with `scripts/corpus/census.py` and
  `scripts/corpus/fleet_map.py`).
- **Skills**: `.agents/skills/{blood-rebase,blood-corpus,xsh-retarget}/SKILL.md`.
- **Tickets**: `work/tickets/` TRF-48..54 (R3, R4 and the lanes); `docs/roadmap.md` readiness checklist.
- **Receipts**: `receipts/` — R0, R1/R2/R3 epoch records and landing evidence, frontier
  baseline/receipts (macOS arm64 historical reference), TRF-41 refresh receipts.
- **Historical baseline (macOS arm64, do NOT compare against Linux numbers)**:
  epoch `xsh-6aa5a740` protected 13,332 / 17,829 (74.78%): 12,079 passed, 1,240 matched skips,
  13 exact failure matches (`apps/bxsh/compat/frontier/`, receipts in `receipts/frontier/`,
  landing gate `receipts/frontier/landing-gate/`).
- **R1 result (macOS arm64)**: Blood v0.0.30 candidate binaries scored against that baseline:
  13,327/13,332 matched; 5 load timeouts (`gnu-head`/`gnu-od`/`gnu-sort`/`gnu-test` big inputs +
  `uu-sort-3` sigpipe) rechecked solo 49/49 matched — receipt `receipts/R1-blood-v0.0.30/README.md`.
- **New epoch `xsh-252324ac` (R2/R3, macOS arm64)**: denominator **19,351** native test bodies
  (old 17,829); reference outcomes recorded; differential 17,770 unchanged / 1,548 added /
  26 removed / 33 changed-verdict; inherited protected 13,306 of 13,332 (18 removed, 8
  changed-verdict) → **provisional** candidate baseline. Records under
  `apps/bxsh/compat/epochs/xsh-252324ac/` (`README.md`, `inventory/`, `native/`,
  `differential.tsv`, `candidate-baseline.json`). **Adoption is pending**: two agreeing complete
  strict-v2 BXSH runs against the new epoch with `--baseline candidate-baseline.json
  --memory-mb 4096`, then update `pins.json` target/ZSH alignment in a reviewed
  `xsh-retarget` change. The active epoch is still `xsh-6aa5a740`.

## 4. Host differences: what is macOS-only and must be re-established on Linux x86-64

Every gate/receipt in the repo today names its macOS arm64 host. Numbers are per-host: a Linux
x86-64 run establishes **its own** host baseline; the macOS numbers stay as the historical
reference only.

macOS-only pieces you must port (all in `scripts/`):

| Piece | What it does | Linux equivalent |
| --- | --- | --- |
| `scripts/bootstrap-chain.sh` host guard + `--target aarch64-apple-darwin` in the stage1 build | refuses non-Darwin/arm64 hosts | allow `Linux/x86_64`; Blood target `x86_64-unknown-linux-musl` (see Blood's release target naming) |
| `scripts/bootstrap-macho.sh`, `scripts/macho-content.py`, `scripts/bootstrap-macho.xsh` | Mach-O inspection of the chain binaries | ELF inspection (Buildlib's `elf_file.xsh` module is in the lock's module list) |
| `scripts/oracle.py` / `scripts/frontier.py` / `scripts/target_runner.py` confinement | `sandbox-exec` seatbelt profiles (`/usr/bin/sandbox-exec`), `ctypes` `libproc.dylib`, `/bin/ps` fallbacks | Linux confinement (bubblewrap/`unshare`/seccomp) or an explicitly documented unconfined runner; `os.getsid`-based session tracking works on Linux |
| `scripts/acquire-seed.sh` seed target check (`aarch64-apple-darwin`) and `locks/blood.json` `target` | macOS arm64 lock | add a Linux lock/target section (do not overwrite the macOS one) |
| `docs/testing.md` pinned reference binary digests | macOS binaries | rebuild reference xsh/xsht/xsh-test-helper for Linux at the epoch commit and record their digests |

What Linux x86-64 **can** do immediately: everything that is pure data/docs (corpus, fleet
map, skills, tickets, epochs JSON, receipts); `scripts/corpus/corpus.py`/`census.py`/
`fleet_map.py` (Python stdlib only); and bootstrapping Blood from the verified linux-x86_64
seed (`blood-0.0.29-linux-x86_64.tar.gz`) once the host guard/target of `bootstrap-chain.sh`
is ported. The initial qualification platform stays **Linux x86-64** for your pass; macOS arm64
stays recorded; do not reopen Linux arm64/musl or Alpine guest qualification without an owner
decision.

## 5. Bootstrap from scratch on Linux x86-64

```sh
# 1. Clone at the pinned main
git clone https://github.com/laputa-systems/transfusion
cd transfusion && git checkout 72de754f
git config --get core.excludesfile >/dev/null || true    # add .work/ to .git/info/exclude if missing

# 2. Acquire the linux-x86_64 seed explicitly and verify by digest (never committed)
mkdir -p .work/cache/seed
curl --fail --location --proto '=https' --proto-redir '=https' \
  -o .work/cache/seed/blood-0.0.29-linux-x86_64.tar.gz \
  https://github.com/anomalyco/blood/releases/download/v0.0.29/blood-0.0.29-linux-x86_64.tar.gz
sha256sum .work/cache/seed/blood-0.0.29-linux-x86_64.tar.gz
# expect 9b79537d6096747979ea1d63d92a14aacd4a041ab8e1b4c6e8e74329ab421083 (136,750,597 B)

# 3. Buildlib tasks (downloads the pinned x86_64-linux-musl runtime from the lock on first use)
sh bootstrap/buildlib-tasks build.xsh --help      # plan check --json, run <task>

# 4. Build the Blood chain for the pinned candidate (after porting the host guard/target in
#    scripts/bootstrap-chain.sh for Linux; keep every other step identical):
sh scripts/bootstrap-chain.sh dev-apps-build
# -> .work/chain/out/xsh, .work/chain/out/xsht; sealed dev-store entry under .work/cache/devbuild

# 5. Build the reference XSH binaries at the new epoch commit (native Linux x86-64)
git clone https://github.com/laputa-systems/xsh && cd xsh
git archive 252324ac82cfd54fd9cb2679bb10d8d9f5088dab | tar -x -C <WT>/.work/xsh-ref-252324ac
cd <WT>/.work/xsh-ref-252324ac
rustup toolchain install nightly-2026-11-09 --component rust-src,llvm-tools  # once
RUSTC_WRAPPER= cargo build --locked --offline --profile verification \
  -p xsh -p xsht --bin xsh --bin xsht --bin xsh-test-helper           # drop --offline if crates cache cold
# crates come from the XSH .cargo/config.toml mirror (crates.17166969.xyz)

# 6. Gates (after porting the runner confinement — see §4)
python3 scripts/frontier.py run --candidate <WT>/.work/chain/out/xsht \
  --candidate-xsh <WT>/.work/chain/out/xsh --source <WT>/.work/xsh-ref-252324ac \
  --reference-dir <new-epoch reference receipts> \
  --protected-baseline <epoch baseline.json> --timeout 120 --memory-mb 4096 --jobs 4 \
  --out-dir <WT>/.work/verify/gate
python3 scripts/frontier.py verify
```

Always pass `--memory-mb` on sweeps: a candidate runaway once grew to 180 GB (fixed by R0;
sampling is 0.2 s).

## 6. Standing rules (do not break)

- No promotion or baseline change without evidence: two agreeing complete strict-v2 runs,
  no loss of protected outcome, attributed differentials, rollback retained. Never silently
  advance a pin. Immutable pins: `locks/blood.json`, the epoch records.
- Do not weaken the frontier: the active epoch's protected set is a ratchet; the old epoch
  (`xsh-6aa5a740`) stays independently reproducible as its own regression suite.
- One epoch = one frozen XSH corpus; compiler refreshes never change the epoch; epoch moves
  are `xsh-retarget`'s separate reviewed operation.
- macOS arm64 and Linux x86-64 numbers are separate host baselines — never compare across hosts.
- No Blood production dependency for consumers; donor candidates are implementation/design/
  contract transfers, not drop-ins. License flags: GPL and unconfirmed/review-needed study-only;
  unaudited crypto never production.
- No hidden fallback interpreter; no implicit downloads or un-locked toolchains; no live
  provider/credential calls; bounded resources; never hand-edit generated docs (run the
  generators); `.work/` is disposable scratch.
- Scope is Linux x86-64 for your pass (macOS arm64 recorded); Linux arm64/musl guest
  qualification needs an owner decision.

## 7. Ordered next work (R4) and acceptance

From `work/tickets/` TRF-48..54 and `docs/roadmap.md`: R0–R3 are done; **R4** is yours.

1. **Readiness check on Linux x86-64** (TRF-45-style): port guard/target + confinement,
   rebuild, verify the bounded `read_prefix` test, record the Linux host identity.
2. **Establish the Linux host baseline for the new epoch** (TRF-48-style re-run on Linux):
   re-run the epoch's reference outcomes and the protected gate on Linux; record them as the
   Linux host baseline (do not overwrite the macOS receipts).
3. **R4 hillclimb** (TRF-49): consumer-weighted parity — pick the highest-value consumer
   surfaces from `corpus/blood/fleet-mapping.json` (xnet↔blood-p2p, xgit↔blood-git,
   xweb↔blood-web, xsqlite↔pkg/bsqlite/duckblood, xmcp↔blood-mcp, xtty/tm↔ui.terminal …);
   adopt donor implementations via `blood-corpus` + `blood-rebase`; delete duplicates with the
   subsumption audit (TRF-53). Acceptance per lane: receipts, no protected regression, owned-code
   deletion recorded with before/after counts.
4. **Independent lanes**: TRF-50 corpus census refresh, TRF-51 fleet donor map refresh,
   TRF-52 Python→XSH elimination (inventory + parity harness + delete Python once equivalent),
   TRF-53 subsumption + owned-code deletion audit.
