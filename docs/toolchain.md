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
| `.work/tmp/` | Disposable scratch (`TMPDIR`) |
| `.work/home/` | Isolated `HOME` for chain and relocation checks |
| `.work/chain/` | B1 compiler stage stores, std-stores, app outputs and per-step logs (`bootstrap/build`, `apps/build`) |

Set `XDG_CACHE_HOME=$PWD/.work/cache` and `TMPDIR=$PWD/.work/tmp` for launcher runs; the task
`bootstrap/acquire` verifies or fetches the seed into `.work/cache/seed`.

## Pinned Blood inputs (never change during this work)

| Input | Identity |
| --- | --- |
| Blood source | `anomalyco/blood@06a10fe07f89afd88bc2e7619cfab16b74f80ce7`, Git tree `daf01859ab6254bdf7c78f3d1af015a462da1a2e` |
| Blood seed | tag `v0.0.19`, pinned in upstream `.github/release/seed.json` |
| macOS arm64 seed archive | `blood-0.0.19-macos-arm64.tar.gz`, 121604720 bytes, SHA-256 `7cbb55dae59d7224e2d1fb1c6a204a4d360105c258f7a8a0e463637ced922128` |
| Deferred Linux x86-64 seed | `blood-0.0.19-linux-x86_64.tar.gz`, 125343511 bytes, SHA-256 `1ed9c1a22f26a5de04901a0cd2ac4e5dc86fc74dc1151231d30cc01f88a1b9c8` — deferred, unacquired, unqualified |

The seed archives are release artifacts, never committed. Acquisition is explicit
(`bootstrap/acquire` or `scripts/acquire-seed.sh --fetch`); after acquisition there is no implicit
network fetch in the bootstrap, check, closure or compiler steps.

## Buildlib task path

The single local and CI task path is the approved launcher plus [build.xsh](../build.xsh):

```sh
export XDG_CACHE_HOME="$PWD/.work/cache" TMPDIR="$PWD/.work/tmp"
sh bootstrap/buildlib-tasks build.xsh tasks --json
sh bootstrap/buildlib-tasks build.xsh plan check --json
sh bootstrap/buildlib-tasks build.xsh run check
```

`Makefile` forwards to the same launcher. The catalog exposes the roadmap task names:
`bootstrap/acquire`, `bootstrap/build`, `apps/build`, `check`, `lint`, `test-unit`, `graph`,
`export-check`, `parity`, `progress`, `frontier`, `qualify`, `bench`, `refresh-plan`,
`refresh-verify`, `dist`. `bootstrap/acquire`, `bootstrap/build`, `apps/build` and `check` have
real implementations; every other task runs `scripts/bootstrap-unimplemented.sh` and exits 78,
never a fake pass.

`bootstrap/build` builds the B1 compiler chain from the locked seed through the Stage-2 gate
(seed load -> stage1 -> gate -> stage2 -> stage3 -> stage4) with isolated stores under
`.work/chain`; `apps/build` additionally builds `bxsh.main -> out/xsh` and
`bxsht.main -> out/xsht` with the stage4 compiler and sealed stage3 std-store
([bootstrap-chain.sh](../scripts/bootstrap-chain.sh), [receipts/T06/README.md](../receipts/T06/README.md)):

```sh
export XDG_CACHE_HOME="$PWD/.work/cache" HOME="$PWD/.work/home" \
       TMPDIR="$PWD/.work/tmp" BLOOD_COLOR=never
sh bootstrap/buildlib-tasks build.xsh run bootstrap/build
sh bootstrap/buildlib-tasks build.xsh run apps/build
```

See [buildlib-adoption.md](buildlib-adoption.md) for the cold/warm evidence and the Stuff
enrollment change needed.
