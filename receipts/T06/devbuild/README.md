# TRF-38 — Verified dev-build fast path (compiler and std-store reuse)

Scope: **macOS arm64 only** (`aarch64-apple-darwin`, Darwin 27.3.0, Apple clang 21.0.0).
Linux x86-64 musl and Linux arm64 are not built, run or qualified by anything in this lane.
Pinned `upstream/blood`, `locks/`, `provenance/`, `apps/bxsh` parity/compat receipts and
production XSH are unchanged; no Buildlib HEAD code and no implicit network fetch is used.

`<WT>` is the per-worktree lane directory (`lane/devbuild`) and `<COMMON>` is the common
checkout root of this clone (holds `.git` and the shared `.work/cache`). Raw logs stay in
the ignored `.work/`; only path-sanitized copies are committed here.

## What changed

| File | Change |
| --- | --- |
| `scripts/bootstrap-chain.sh` | `dev-apps-build` and `dev-store-check` steps: content-addressed identity, strict entry verification (pinned digests, not a trusted manifest), full-chain fallback, verified sealing, shared store resolution, `TRANSFUSION_DEV_STORE` / `TRANSFUSION_DEV_IDENTITY_PROBE` overrides. `apps-build`, `reproduce` and every `chain-*` step are unchanged and never call dev-store code. |
| `build.xsh` | `apps/build` now targets `dev-apps-build`; `bootstrap/build` stays `chain-reproduce` (full chain); new `apps/dev-store` task → `dev-store-verify`. Existing step/task names kept; new names follow the catalog conventions. |
| `docs/toolchain.md`, `docs/buildlib-adoption.md` | Document the verified dev store, identity inputs, environment overrides, and the task split. |

### Store layout

Default store: `<COMMON>/.work/cache/devbuild` — resolved with
`git -C <worktree> rev-parse --git-common-dir` so every linked worktree of this clone
shares one verified compiler. `TRANSFUSION_DEV_STORE` (absolute path) overrides; relative
paths are refused. All worktrees of this clone resolved to the same store
([`store/store-resolution.txt`](store/store-resolution.txt)).

```text
<store>/
  entries/<identity-sha256>/
    stage4                 (read-only, executable; 41742035 bytes)
    std-store/             (sealed stage3 std-store tree, read-only)
      sysroot.k2
      k2-std/...
    manifest.tsv           (identity + pinned expected digests, read-only)
  identities/<identity-sha256>.tsv   identity input record, read-only
  locks/populate.lock/               host-local mkdir lock held only while sealing
```

### Identity digest

`dev_identity_compute` writes the breakdown to `<WT>/.work/chain/logs/dev-identity.tsv`
and hashes it. Inputs:

- actual working-tree digest of `upstream/blood`: SHA-256 of every file in sorted path
  order plus the executable-bit file list (`f0a7dc17…`);
- `locks/blood.json`, `locks/toolchain.json` (recorded `absent`: this repository has no
  separate toolchain lock file at `2662245`; `bootstrap/buildlib-tasks.lock` is hashed instead);
- `provenance/blood-source.sha256`, `provenance/blood-source.manifest.tsv`,
  `provenance/blood-source.executable.txt`;
- chain/build inputs: `bootstrap/buildlib-tasks`, `bootstrap/buildlib-tasks.lock`,
  `build.xsh`, `scripts/bootstrap-chain.sh`, `scripts/acquire-seed.sh`,
  `scripts/macho-content.py`, `scripts/bootstrap-macho.sh`;
- host CLI identity (`Darwin/arm64`, `/usr/bin/clang --version` first line);
- pinned expected digests from `receipts/T06/README.md` for stage3, stage4 and the
  std-store (`stage3_sha256`, `stage4_sha256`, `std_store_manifest_sha256`,
  `std_store_sysroot_k2_sha256`, and byte counts);
- test-only `TRANSFUSION_DEV_IDENTITY_PROBE` SHA-256 when set (unset for normal builds).

Identity A (normal inputs): `1d508375bcae9fa76746468bf00f164bcf8b0300422763f602f67a38f938d6e1`.

### Verification before every use

`dev_verify_entry` re-checks the stored entry on every warm `apps/build` and every
`apps/dev-store` run, against the pinned constants (never trusting `manifest.tsv` alone):

- top-level entries are exactly `manifest.tsv`, `stage4`, `std-store` (no extra files, no symlinks);
- `stage4` is executable, 41742035 bytes, SHA-256 `fc7812caebd233a66e066c2f31e897b6e431e97f6e432f02fb8704d0f7a75435`;
- `std-store/sysroot.k2` is 9049 bytes, SHA-256 `406c1d601230325576353580fb6dfc27002513f1512ac60c38565b01275b1d2a`;
- the full `std-store` tree manifest (sorted dirs + file bytes/SHA-256) is
  `f644ab0b46cd11626f363c01de581f6512504cd9b3078c02d183e18acd6c28bb`;
- `manifest.tsv` equals the expected manifest for the current identity and pinned digests;
- no file or directory in the entry has any write mode bit.

A miss, rejection or changed identity runs the full chain in the per-worktree
`.work/chain`, checks the chain outputs against the same pinned digests, and only then
seals a read-only entry (staged, verified, published with `mv`, verified again).

## A. Cold population — full chain runs once, artifacts sealed

Store empty before the run; `apps/build` reported `MISS-OR-INVALID`, replayed the full
chain, verified the artifacts and sealed identity A.

```sh
export XDG_CACHE_HOME="$PWD/.work/cache" HOME="$PWD/.work/home" \
       TMPDIR="$PWD/.work/tmp" BLOOD_COLOR=never
sh bootstrap/buildlib-tasks build.xsh run apps/build
```

| Phase | Wall time |
| --- | ---: |
| full chain (`seed-extract` … `reproduce`, 13 steps) | 936 s |
| verify pinned digests + seal entry A | 6 s |
| app builds (`bxsh.main` 3 s, `bxsht.main` 4 s) | 7 s |
| **total (`apps/build`, cold)** | **965 s** |

Sealed entry: stage4 41742035 bytes `fc7812ca…`, std-store manifest `f644ab0b…`,
`sysroot.k2` 9049 bytes `406c1d60…`; sealed entry is 204 MB on disk vs 14 GB for the
per-worktree `.work/chain` scratch.

Receipts: [`cold-buildlib.log`](cold-buildlib.log) (Buildlib run, `rc=0 elapsed=965s`),
[`logs/cold-apps-build.log`](logs/cold-apps-build.log),
[`logs/cold-chain/`](logs/cold-chain/) (13 chain step logs),
[`logs/identity-cold.tsv`](logs/identity-cold.tsv),
[`store/entry-A-manifest.tsv`](store/entry-A-manifest.tsv),
[`store/identity-A-record.tsv`](store/identity-A-record.tsv),
[`store/store-snapshot-A.txt`](store/store-snapshot-A.txt).

## B. Warm rebuild — seconds, identical app digests

Same command, store populated and identity unchanged:

```sh
sh bootstrap/buildlib-tasks build.xsh run apps/build
```

Output: `verified store HIT <COMMON>/.work/cache/devbuild/entries/1d508375…`; the entry
was fully re-verified (stage4, std-store manifest, sysroot.k2, manifest, mode bits) before
use; the S1 apps were built from the sealed entry's stage4 and std-store into the
per-worktree `.work/chain/out`.

| Metric | Cold | Warm |
| --- | ---: | ---: |
| total wall time | 965 s | **15 s** |
| `out/xsh` | 384192 B `9eac94fb…` | 384192 B `9eac94fb…` |
| `out/xsht` | 450577 B `8fbf4a75…` | 450577 B `8fbf4a75…` |

Exact digests: `out/xsh` = `9eac94fbcdc142d810e1fa30167bacb184410570d85be2e22a1453992bfe31de`
(384192 B); `out/xsht` = `8fbf4a7560568bb7d3101de6af82ba07d2d143b9c44425eb87c6070a7f5f96e1`
(450577 B) — identical to `receipts/T06/README.md`.

Receipts: [`warm-buildlib.log`](warm-buildlib.log) (`rc=0 elapsed=15s`),
[`logs/warm-apps-build.log`](logs/warm-apps-build.log),
[`logs/identity-warm.tsv`](logs/identity-warm.tsv).

The standalone verifier `apps/dev-store` took 8 s on the warm store (identity hashing of
the 209 MB `upstream/blood` tree plus the full entry verification). A copy of entry A in
an override store (`TRANSFUSION_DEV_STORE=<WT>/.work/override-store`, absolute path)
verified OK in 8 s as well, covering the environment override and store relocatability
([`override-store-timing.txt`](override-store-timing.txt),
[`override-store-check.log`](override-store-check.log),
[`logs/override-store-check.log`](logs/override-store-check.log)).

## C. Identity invalidation — changed input forces a rebuild

The chain's input digest changed without touching any pinned file, using the test-only
env probe:

```sh
TRANSFUSION_DEV_IDENTITY_PROBE=trf38-identity-probe-v1 \
  sh bootstrap/buildlib-tasks build.xsh run apps/dev-store   # REJECTED (missing entry), nonzero
TRANSFUSION_DEV_IDENTITY_PROBE=trf38-identity-probe-v1 \
  sh bootstrap/buildlib-tasks build.xsh run apps/build       # full chain + seal entry B
TRANSFUSION_DEV_IDENTITY_PROBE=trf38-identity-probe-v1 \
  sh bootstrap/buildlib-tasks build.xsh run apps/dev-store   # OK
```

- Identity B: `00a3ad724c51111d3e9569fd958d7e5b1eba4e147d1c1f0ef4e5aa40961eeac0`;
  the only difference from identity A's record is the probe line
  (`probe … 3e402fef9b932ee314c153a0497664f7177adf007b181895657f30092b9131a6`).
- Entry B was missing: `apps/dev-store` exited nonzero with
  `dev-store-check: REJECTED identity=00a3ad72…`, and the log recorded
  `dev-store: REJECT … entry directory is missing or a symlink`.
- `apps/build` replayed the full chain (662 s), sealed entry B (4 s) — **681 s total** —
  and produced the identical `xsh`/`xsht` digests. With the probe unset the identity
  returns to A and entry A still verifies.

Receipts: [`logs/identity-probe.tsv`](logs/identity-probe.tsv),
[`invalidation-store-check.log`](invalidation-store-check.log) (REJECTED before rebuild),
[`invalidation-buildlib.log`](invalidation-buildlib.log) (`rc=0 elapsed=681s`),
[`logs/invalidation-apps-build.log`](logs/invalidation-apps-build.log),
[`logs/invalidation-chain/`](logs/invalidation-chain/),
[`invalidation-store-check-after.log`](invalidation-store-check-after.log) (OK),
[`store/identity-B-record.tsv`](store/identity-B-record.tsv),
[`store/entry-B-manifest.tsv`](store/entry-B-manifest.tsv).

## D. Tamper and missing store artifacts rejected, then rebuilt

1. **Tampered `stage4`** — one byte was appended to the stored read-only `stage4`
   (41742035 → 41742036 bytes, SHA-256 `fc7812ca…` → `3380685385…`):

   ```sh
   sh bootstrap/buildlib-tasks build.xsh run apps/dev-store   # REJECTED, nonzero
   sh bootstrap/buildlib-tasks build.xsh run apps/build       # REJECT + full-chain rebuild
   sh bootstrap/buildlib-tasks build.xsh run apps/dev-store   # OK
   ```

   `apps/dev-store` rejected it (`dev-store-check: REJECTED identity=1d508375…`); the
   log line is `dev-store: REJECT … stage4 bytes 41742036 != expected 41742035`. The next
   `apps/build` refused the entry (`MISS-OR-INVALID`), ran the full chain (683 s), staged
   and verified a fresh entry (6 s), replaced the invalid published entry, and produced
   the identical app digests — **704 s total**. `stage4` was restored to 41742035 bytes
   `fc7812ca…` and `sysroot.k2` to 9049 bytes `406c1d60…`; `apps/dev-store` then passed.

2. **Missing entry** — identity B above had no entry directory and was rejected
   (`entry directory is missing or a symlink`) before the chain rebuilt and sealed it.

3. **Missing or wrong artifact in an override store** — on the override copy of entry A:
   deleting `std-store/sysroot.k2` made `apps/dev-store` exit 1 with
   `std-store/sysroot.k2 is missing or a symlink`; replacing it with 13 dummy bytes made
   it exit 1 with `std-store/sysroot.k2 bytes 13 != expected 9049` (no rebuild attempted,
   verification refused both). Receipts: [`missing-store-check.log`](missing-store-check.log),
   [`logs/missing-store-check.log`](logs/missing-store-check.log),
   [`override-tamper-check.log`](override-tamper-check.log),
   [`logs/override-tamper-check.log`](logs/override-tamper-check.log).

Receipts: [`tamper-store-check.log`](tamper-store-check.log) (REJECTED),
[`tamper-rebuild-buildlib.log`](tamper-rebuild-buildlib.log),
[`logs/tamper-rebuild-apps-build.log`](logs/tamper-rebuild-apps-build.log),
[`logs/tamper-chain/`](logs/tamper-chain/),
[`tamper-evidence.txt`](tamper-evidence.txt) (before/after bytes and digests, rebuild
restoration),
[`tamper-post-rebuild-store-check.log`](tamper-post-rebuild-store-check.log) (OK),
[`logs/tamper-store-check.log`](logs/tamper-store-check.log) and
[`logs/tamper-post-rebuild-store-check.log`](logs/tamper-post-rebuild-store-check.log)
(showing the `REJECT` and `verify-ok` lines).

## E. Full-chain qualification (`bootstrap/build`) still green and unchanged

`bootstrap/build` remains the explicit full-chain path: it runs `layout-check` and every
`chain-*` step through `chain-reproduce` in a clean scratch
(`TRANSFUSION_CHAIN=$PWD/.work/chain-qual`, `TRANSFUSION_TMP=$PWD/.work/tmp-qual`). It
never computes the dev identity and never touches the dev store: the run was launched
with `TRANSFUSION_DEV_STORE=$PWD/.work/never-dev-store`, and that path was never created.

Result: **rc=0, 855 s** (Buildlib task runner) in clean scratch
`<WT>/.work/chain-qual`; `<WT>/.work/never-dev-store` was never created and a
stat snapshot of the shared store before and after the run was byte-identical (empty
diff, 100 entries), so the qualification path never read or wrote the dev store.

The chain rebuilt and qualified every generation, reproducing the pinned digests of
`receipts/T06/README.md`:

| Artifact | Size | SHA-256 |
| --- | ---: | --- |
| `stage1` | — | `17fd7b6dccc6b632b84f5ba735c62d11ed593867009902d8e6e5f55b068be70c` |
| `k2/blood-stage2` | — | `0577e82d6737d4382636121393806bc11878c438d16af9dc3946bc217f235df0` |
| `stage3` | 41742035 B | `dc15d7b97f9bcb880e17801fffe954809796992ae91091d446ae8307f6413ce4` |
| `stage4` | 41742035 B | `fc7812caebd233a66e066c2f31e897b6e431e97f6e432f02fb8704d0f7a75435` |
| `std-store-stage3/sysroot.k2` | 9049 B | `406c1d601230325576353580fb6dfc27002513f1512ac60c38565b01275b1d2a` |
| `std-store-stage3` tree manifest | — | `f644ab0b46cd11626f363c01de581f6512504cd9b3078c02d183e18acd6c28bb` |

`reproduce` reported `require-identical: PASS identical content bytes (41742035 bytes)`
for `stage3` vs `stage4`, with normalized content
`68f21fa7fa6969e2681a30f6670e32dd82e6a40ed88bef761abdf27063678a79` and content digest
`894f69e5af29b0954a551412ad005b0e5fc8ed4e3a57b0581a1d5df018331f9f` for both.

Step wall times (clean scratch): seed-extract 1 s, closure-ws 1 s, load 34 s,
stage1-build 40 s, stage1-check 178 s, stage1-std-store 32 s, stage2-gate 334 s,
stage2-check 55 s, stage2-check-fresh 56 s, stage3-build 46 s, stage3-std-store 21 s,
stage4-build 42 s, reproduce 1 s.

After the qualification, the shared store still verified: `apps/dev-store` returned
`OK identity=1d508375…` in 13 s (`rc=0`), and the identity record was unchanged
(`logs/identity-warm.tsv`).

Receipts: [`qualification-buildlib.log`](qualification-buildlib.log) (`rc=0 elapsed=855s`),
[`logs/qual-chain/`](logs/qual-chain/) (13 chain step logs),
[`qual-evidence.txt`](qual-evidence.txt) (digests, store snapshot identity, step times),
[`qual-timing.txt`](qual-timing.txt),
[`post-qual-store-check.log`](post-qual-store-check.log) (OK),
[`logs/post-qual-store-check.log`](logs/post-qual-store-check.log).

## F. Reproduce / commands

From a linked worktree of this clone (macOS arm64), with isolated stores:

```sh
export XDG_CACHE_HOME="$PWD/.work/cache" HOME="$PWD/.work/home" \
       TMPDIR="$PWD/.work/tmp" BLOOD_COLOR=never
# one-time per worktree: obtain the pinned seed archive or verify the cached one
sh bootstrap/buildlib-tasks build.xsh run bootstrap/acquire
# everyday build: verified shared store fast path (cold miss runs + seals the chain)
sh bootstrap/buildlib-tasks build.xsh run apps/build
# verify the store entry without building (nonzero when missing/tampered)
sh bootstrap/buildlib-tasks build.xsh run apps/dev-store
# explicit full-chain qualification, clean scratch (never reads the dev store)
TRANSFUSION_CHAIN="$PWD/.work/chain-clean" TRANSFUSION_TMP="$PWD/.work/tmp-clean" \
  sh bootstrap/buildlib-tasks build.xsh run bootstrap/build
# updated catalog and plan
sh bootstrap/buildlib-tasks build.xsh tasks --json
sh bootstrap/buildlib-tasks build.xsh plan check --json
```

Receipts for the catalog: [`tasks.json`](tasks.json) and
[`plan-check.json`](plan-check.json).

## Honest gaps and limits

- **macOS arm64 only.** No Linux x86-64 musl or Linux arm64 build, run or qualification;
  the script refuses other hosts (`uname -s`/`uname -m` check). No cross-build claim.
- **No `locks/toolchain.json` exists** in this repository at base `2662245`. The identity
  records `locks/toolchain.json absent` and hashes `bootstrap/buildlib-tasks.lock`,
  `bootstrap/buildlib-tasks`, the host `Darwin/arm64` and the host `/usr/bin/clang
  --version` line instead. If a toolchain lock is added later it is automatically hashed.
- **Identity hashes the working tree snapshot of `upstream/blood`**, not Git commit
  metadata: 6994 files hashed by sorted path plus the executable-bit file list; file
  mtimes, ownership and `.git` metadata are not hashed.
- **App sources are not identity inputs.** Editing `apps/bxsh` or `apps/bxsht` still
  rebuilds the apps from the verified store on every `apps/build` (~7 s of compiler work);
  only compiler/std-store qualification inputs key the store.
- **No partial chain reuse.** A miss, changed identity or rejected entry always replays
  the full seed → stage4 chain (~11–16 min on this host); there is no resumable or
  stage-selectable fallback.
- **The pinned expected digests are compile-time constants** in
  `scripts/bootstrap-chain.sh` (from `receipts/T06/README.md`). A legitimately changed
  compiler/std-store digest requires updating those constants and re-running the
  full-chain qualification; an unverified store entry is never adopted silently.
- **Populate lock is host-local and best-effort**: a `mkdir` lock directory with PID
  liveness and 1 s polling serializes lanes sealing the same new identity on one host
  filesystem; stale locks whose PID is dead are reclaimed. Existing verified entries are
  read-only and verified before use without taking the lock.
- **Shared store is per clone**, not system-wide: it lives under the common checkout's
  `.work/cache/devbuild`. Parallel worktrees of this clone share it; separate clones do
  not (use `TRANSFUSION_DEV_STORE` to share elsewhere).
- **`TRANSFUSION_DEV_IDENTITY_PROBE` is a test-only hook** for demonstrating identity
  invalidation without mutating pinned inputs; normal builds leave it unset so the
  canonical identity A is used.
- Timings are wall-clock seconds as recorded by the task runner and chain script on this
  host and vary with host load; digests are the reproducible claim.
- `bootstrap/build` builds and qualifies the compiler chain only (through `reproduce`);
  `out/xsh` and `out/xsht` are produced by `apps/build` (or `apps/build` fallback) as before.
