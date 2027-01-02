# Toolchain and host contract

## Scope

This campaign pass qualifies **macOS arm64 (`aarch64-apple-darwin`) only** under the
"macOS arm64 scope decision (2026-12-22)" in [roadmap.md](roadmap.md). Linux x86-64 musl and Linux
arm64 are deferred and unqualified; no command, receipt or task in this repository claims a Linux
result. Nothing here may be read as Linux qualification.

## Host used for the receipts

| Property | Value |
| --- | --- |
| Product | macOS 27.3 (build 26C62) |
| Kernel | Darwin 27.3.0 (`root:xnu-13432.61.2~6/RELEASE_ARM64_T6050 arm64`) |
| CPU | Apple M5 Max (arm64), 48 GiB RAM |
| Xcode / SDK | `/Applications/Xcode.app/Contents/Developer`, MacOSX SDK 27.2 |
| C toolchain | Apple clang 21.0.0 (`clang-2100.4.1.1`), target `arm64-apple-darwin27.3.0` |
| Git | 2.54.0 (Apple Git-157) |
| shasum | 6.02 |

## Pinned Buildlib bootstrap (approved, never Buildlib HEAD)

Copied verbatim from Stuff `fleet/policy/buildlib-bootstrap/` at the pinned Stuff revision
`cbd0cfa3fd747afae1bcfc112287d5aa7a86f4e4` and checked by `scripts/bootstrap-check.sh`:

| File | SHA-256 |
| --- | --- |
| `bootstrap/buildlib-tasks` | `414f5b44ba6c546fa7b5490f00bda1b2198b6ea308f6e2005bf01531ba4fd3ad` |
| `bootstrap/buildlib-tasks.lock` | `8ac4c5801165e46c56bce9bf444c9766c7e57cafd14c6550edfbcd1b5cc0d345` |

The lock pins the approved Buildlib setup action `c15befa75a744f5b6f6e3b48de2b0691a8894096`
(v0.16.1) and the immutable Buildlib XSH pre-release:

| Product | Pin |
| --- | --- |
| Buildlib XSH archive | `release-ae5fd61a0425ddd345f3145f86882a5a5496db67` (252057 bytes, SHA-256 `8d13add50dd03f00334c9830f4a6b30641ebfb82aa6c59693b7cbad0878764d0`) |
| Bootstrap XSH runtime | `release-88bad0d59cdda37b04ee8ba4f6c0cccbb165cc59` (`aarch64-apple-darwin`, 23018960 bytes, SHA-256 `1fecd069bede57f300da0ce26d420f99d585a4b3609beaa82bafad41c0987cdb`) |

The launcher verifies runtime and archive size and SHA-256, extracts the archive with the pinned
runtime (no Python), verifies every module digest, and publishes under
`${XDG_CACHE_HOME:-$HOME/.cache}/buildlib-xsh`. There is no fallback interpreter and no vendored
module copy.

## Isolated stores

Every generated store stays under this worktree's ignored `.work/` directory:

| Path | Purpose |
| --- | --- |
| `.work/cache/buildlib-xsh/` | Buildlib XSH runtime and extracted modules (cold acquisition once; warm runs are offline) |
| `.work/cache/seed/` | Locked Blood macOS arm64 seed archive (verified by size and SHA-256, never committed) |
| `.work/blood-git/` | Fetched Blood Git object store used only to verify the pristine source tree |
| `.work/tmp/` | Disposable scratch (`TMPDIR`); lane scratch goes in `.work/tmp/<lane>/`, never `~/` or system temp — on any other host (e.g. an ssh target) scratch must live under that host's owning repo `.work/tmp/<lane>/` too |
| `.work/home/` | Isolated `HOME` for chain and relocation checks |
| `.work/chain/` | Per-worktree B1 compiler stage stores, std-stores, app workspace (`apps-ws` with staged `bxsh`, `bxsht` and `libs/*`, including the upstream `xz` package), app outputs (`out/xsh`, `out/xsht`) and per-step logs (`bootstrap/build`, `apps/build` fallback) |
| `<common-checkout>/.work/cache/devbuild/` | Shared verified dev-build store keyed by input identity: immutable stage4 compiler, sealed stage3 std-store and identity record (see below); gitignored |

Set `XDG_CACHE_HOME=$PWD/.work/cache` and `TMPDIR=$PWD/.work/tmp` for launcher runs; the task
`bootstrap/acquire` verifies or fetches the seed into `.work/cache/seed`. In a linked worktree
point both `XDG_CACHE_HOME` and `TRANSFUSION_CACHE` at the common checkout's `.work/cache`:
`scripts/bootstrap-chain.sh` defaults its cache (exported as `XDG_CACHE_HOME` to chain steps,
including `bootstrap-macho.sh`) to the per-worktree `.work/cache`, while the verified dev store
is resolved from the Git common directory and is shared by all worktrees without extra
variables. `.work/chain`, `.work/home`, `.work/tmp` and `.work/obj-cache` stay per-worktree.

### Verified dev-build store (TRF-38)

Ordinary app builds (`apps/build`) do not replay the compiler chain when a verified entry exists.
They compute a content-addressed identity digest from: the actual working-tree digest of
`upstream/blood` (every file SHA-256 in sorted path order plus executable bits), `locks/blood.json`,
`locks/toolchain.json` (present or an `absent` marker; this repository currently has no separate
toolchain lock file, and `bootstrap/buildlib-tasks.lock` is hashed too), `provenance/blood-source.*`,
`bootstrap/buildlib-tasks`, `bootstrap/buildlib-tasks.lock`, `build.xsh`,
`scripts/bootstrap-chain.sh`, `scripts/acquire-seed.sh`, `scripts/macho-content.py`,
`scripts/bootstrap-macho.sh`, the host CLI identity (`Darwin/arm64`, `/usr/bin/clang --version`),
the selected host SDK identity (`host_sdk`: SDK version/build, `SDKSettings.plist` SHA-256,
`usr/lib/*.tbd` manifest SHA-256 and canonical SDK path) and the pinned expected
stage3/stage4/std-store digests from `receipts/T06/README.md`.

Before every use the stored `stage4` (44267267 bytes, SHA-256 `ab9059cb…`), the sealed
`std-store` tree manifest (SHA-256 `f7e86653…`, `sysroot.k2` 9529 bytes, SHA-256 `42d41703…`),
the entry manifest and the read-only mode bits are re-verified against those pinned constants; a
manifest alone is never trusted. The shared store holds the v0.0.25 promotion entry
`4146322f…`, the v0.0.22 rollback entry `6b2ddd24…`, the v0.0.19 rollback entry `c580e06d…`, the
entry for the current wired `build.xsh` identity recorded in [receipts/TRF-41/README.md](../receipts/TRF-41/README.md)
and the SDK-qualified identity `23bbda29…` recorded in [receipts/sdk-identity/README.md](../receipts/sdk-identity/README.md). A missing entry, digest mismatch, writable/extra entry, changed
identity input or symlink falls back to the full chain in the per-worktree `.work/chain`, verifies
the newly built artifacts against the same pinned digests, and seals the verified stage4 and
std-store into the store with read-only permissions and an identity record.

The sealed entry is never handed to the compiler directly: Blood hardlinks std-store packs into
its per-worktree `k2-cache` and chmods the linked pack inodes writable, which would mutate a sealed
entry and make the next verification fail. `dev-apps-build` copies the verified entry's std-store
to the per-worktree `.work/chain/dev-std-store`, passes only that staged copy as
`BLOOD_STD_STORE`, and re-verifies the sealed entry after the build (failing loudly if it
changed). Lane check/test runs must also use `.work/chain/dev-std-store` (or their own copy),
never the sealed entry's `std-store` path.

| Variable | Meaning |
| --- | --- |
| `TRANSFUSION_DEV_STORE` | Absolute store path override; default is `<common-checkout>/.work/cache/devbuild`, resolved with `git rev-parse --git-common-dir` so linked worktrees of one clone share a verified compiler |
| `TRANSFUSION_DEV_IDENTITY_PROBE` | Test-only identity probe; when non-empty its SHA-256 is appended to the identity inputs so an identity change can be demonstrated without mutating pinned files (unset for normal builds) |
| `SDKROOT` | Selected host SDK recorded in the `host_sdk` identity line; when unset, the SDK `/usr/bin/clang` links with by default is recorded (see "Host SDK pin") |

`bootstrap/build` (`chain-reproduce` and the `chain-*` steps) is the explicit full-chain
qualification path. It replays every chain step in the per-worktree `.work/chain` (set
`TRANSFUSION_CHAIN=$PWD/.work/chain-clean TRANSFUSION_TMP=$PWD/.work/tmp-clean` for an empty
starting scratch), never computes the dev identity and never reads or writes the dev store; its
stage and std-store digests remain those recorded in `receipts/T06/README.md`.

## Pinned Blood inputs (never change during this work)

| Input | Identity |
| --- | --- |
| Blood source | `anomalyco/blood@427981f4d5a53da52eaa1f70b75170bd23c2de46` (v0.0.25), Git tree `d2645f8f6e8825259deb1effe81929de3c09bb8d` |
| Blood seed | tag `v0.0.23`, pinned in upstream `.github/release/seed.json` (upstream-declared bootstrap seed; it differs from the release tag v0.0.25) |
| macOS arm64 seed archive | `blood-0.0.23-macos-arm64.tar.gz`, 130238671 bytes, SHA-256 `f211878a859e2c230a952092a10b07979783afc18d68ab321f4ea927c3e34355` |
| Deferred Linux x86-64 seed | `blood-0.0.23-linux-x86_64.tar.gz`, SHA-256 `22bc7b4896607dfc0d69dab91db54416b94367b81646e77d12054f682866ec9a` — deferred, unacquired, unqualified |

The seed archives are release artifacts, never committed. Acquisition is explicit
(`bootstrap/acquire` or `scripts/acquire-seed.sh --fetch`); after acquisition there is no implicit
network fetch in the bootstrap, check, closure or compiler steps.

### Host SDK pin (`SDKROOT`)

The pinned stage3/stage4 digests were built with the macOS 27.2 SDK (Xcode 27.2). On
2026-12-27 the host CommandLineTools default moved to `MacOSX27.3.sdk`, and a fresh chain replay
linked with the default SDK differs from the pins only in the `LC_BUILD_VERSION` `sdk` field
(`0x03` vs `0x02` at offset `0x6b9`) and refuses to seal. Select the still-installed Xcode 27.2 SDK
for chain replays and for deterministic app binaries:

```sh
export SDKROOT=/Applications/Xcode.app/Contents/Developer/Platforms/MacOSX.platform/Developer/SDKs/MacOSX.sdk
```

The dev-build identity records the selected host SDK as a `host_sdk` line (schema 1), right after
`host_cc`:
`version=<SDK Version>;build=<ProductBuildVersion, or Version when absent>;plist=<SDKSettings.plist sha256>;tbd=<count>:<usr/lib *.tbd manifest sha256>;path=<realpath>`.
The selected SDK is `SDKROOT` when set (it must be a directory), otherwise the SDK `/usr/bin/clang`
itself links with (its `-###` `-isysroot`), canonicalized with `pwd -P`; `xcrun --show-sdk-path`
follows `xcode-select` and can name a different installed Xcode SDK than the one clang links
with. The identity computation fails closed if the SDK, `SDKSettings.plist`, or `usr/lib/*.tbd`
files cannot be read. `scripts/refresh.py` `compute_dev_identity` mirrors the line exactly, so SDK
27.2 and 27.3 produce different identities and store entries and never collide.

This should live in Buildlib's toolchain identity fleet-wide: Buildlib owns toolchain selection and
the cache key, so Transfusion records `host_sdk` locally as a recommendation until Buildlib
provides it (do not fork Buildlib). A warm `apps/build` keeps the binary digests recorded in
`receipts/frontier/landing-gate/` only with this `SDKROOT`. Removal condition: drop `SDKROOT`
once the default host SDK reproduces the pinned digests, or the T06 pins and expected constants
are re-qualified for SDK 27.3. Evidence: `receipts/xz-staging/README.md` ("SDK 27.2 vs 27.3
finding") and `receipts/sdk-identity/README.md`.

## Buildlib task path

The single local and CI task path is the approved launcher plus [build.xsh](../build.xsh):

```sh
export XDG_CACHE_HOME="$PWD/.work/cache" TMPDIR="$PWD/.work/tmp"
sh bootstrap/buildlib-tasks build.xsh tasks --json
sh bootstrap/buildlib-tasks build.xsh plan check --json
sh bootstrap/buildlib-tasks build.xsh run check
```

`Makefile` forwards to the same launcher. The catalog exposes the roadmap task names:
`bootstrap/acquire`, `bootstrap/build`, `apps/build`, `apps/dev-store`, `check`, `lint`,
`test-unit`, `graph`, `export-check`, `parity`, `progress`, `frontier`, `qualify`, `bench`,
`refresh-plan`, `refresh-verify`, `dist`. `bootstrap/acquire`, `bootstrap/build`, `apps/build`,
`apps/dev-store`, `check`, `refresh-plan` and `refresh-verify` have real implementations (`refresh-plan`
and `refresh-verify` run [scripts/refresh.py](../scripts/refresh.py) for the R10 refresh planner —
see [receipts/TRF-41/README.md](../receipts/TRF-41/README.md)); every other task runs
`scripts/bootstrap-unimplemented.sh` and exits 78, never a fake pass.

`bootstrap/build` builds the B1 compiler chain from the locked seed through the Stage-2 gate
(seed load -> stage1 -> gate -> stage2 -> stage3 -> stage4) with isolated stores under
`.work/chain`; `apps/build` builds `bxsh.main -> out/xsh` and `bxsht.main -> out/xsht` from the
verified shared dev store, falling back to the full chain and sealing verified artifacts on a miss
or changed identity. `apps/dev-store` verifies the store entry for the current inputs without
building and exits nonzero when it is missing or fails verification
([bootstrap-chain.sh](../scripts/bootstrap-chain.sh), [receipts/T06/README.md](../receipts/T06/README.md),
[receipts/T06/devbuild/README.md](../receipts/T06/devbuild/README.md)):

`apps/build` stages `apps/bxsh`, `apps/bxsht` and every Transfusion-owned library package under
`libs/<name>/` (a real directory containing a regular `package.blood`) into the per-worktree
`.work/chain/apps-ws`, and always stages the upstream XZ package verbatim from
`upstream/blood/pkg/xz` to `.work/chain/apps-ws/libs/xz` before copying
`libs/xz-ext/lzma1.blood` over `libs/xz/xz/lzma1.blood`. A missing upstream `package.blood` or
extension file fails the step. The upstream `toml` and `yaml` packages are staged the same way,
without their test files. The build log records the staged file digests and the staged
`libs/xz` tree digest. The workspace is `Workspace { members: ["libs/*", "bxsh", "bxsht"] }`.
Loose files and symlinks under `libs/` never enter the workspace, and a real directory without
`package.blood` fails the step except `libs/xz-ext`, which holds only the LZMA1 extension applied
over the staged `xz` package; no copy of the upstream `xz` sources is retained under `libs/`.
Library packages are app-side sources: they are not inputs to the verified dev-build identity and
never change the sealed compiler/std-store, but `scripts/bootstrap-chain.sh` is an identity input,
so a staging-step change alters the dev-build identity and seals a new store entry on the next
`apps/build`. `bootstrap/build` (`chain-reproduce` and the `chain-*` steps) does not stage `libs/`
and remains the pinned full-chain qualification path. To check or test staged libraries with the
verified compiler after `apps/build`:

```sh
export TRANSFUSION_CACHE=<common-checkout>/.work/cache   # linked worktrees only
ENTRY=$(awk '$1 == "dev-store" && $2 == "HIT" { print $3 }' .work/chain/logs/dev-apps-build.log | tail -n 1)
STD_STORE="$PWD/.work/chain/dev-std-store"   # writable per-worktree copy; never the sealed entry
DB="$PWD/.work/chain/db-libs-check"
(cd .work/chain/apps-ws && env BLOOD_STD_STORE="$STD_STORE" BLOOD_OBJ_CACHE=0 \
    "$ENTRY/stage4" --db "$DB" --json check)
(cd .work/chain/apps-ws && env BLOOD_STD_STORE="$STD_STORE" BLOOD_OBJ_CACHE=0 \
    "$ENTRY/stage4" --db "$DB" --json test <libname>)
```

```sh
export XDG_CACHE_HOME="$PWD/.work/cache" HOME="$PWD/.work/home" \
       TMPDIR="$PWD/.work/tmp" BLOOD_COLOR=never
sh bootstrap/buildlib-tasks build.xsh run bootstrap/build   # full chain qualification
sh bootstrap/buildlib-tasks build.xsh run apps/build        # verified dev store fast path
sh bootstrap/buildlib-tasks build.xsh run apps/dev-store    # verify store entry only
```

See [buildlib-adoption.md](buildlib-adoption.md) for the cold/warm evidence and the Stuff
enrollment change needed.
