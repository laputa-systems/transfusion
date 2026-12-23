# Transfusion

A maintained, offline Blood ecosystem for Laputa, with an independent Blood implementation of XSH (`bxsh`, `bxsht`) as its first major consumer.

Transfusion follows [big-pile-of-zig](https://github.com/joshuarli/big-pile-of-zig)'s import, compatibility, ratchet and qualification strategy. Blood source, compiler seeds and external tools are pinned; imports and upstream refreshes are explicit, reviewed operations. Buildlib is the build and release substrate.

**Campaign scope (2026-12-22):** this campaign pass targets **macOS arm64 only** (`aarch64-apple-darwin`) on Apple silicon. The Linux x86-64 musl-first and Linux arm64 ordering in the roadmap is deferred; no Linux qualification is claimed. Every gate and receipt names its macOS arm64 host and native artifacts. See the [scope decision](docs/roadmap.md#macos-arm64-scope-decision-2026-12-22).

Start with the [campaign roadmap](docs/roadmap.md). This repository is at the planning stage: no vendored sources, build, compatibility or release qualification yet. Rust XSH remains the production default. Blood's pre-alpha ownership and cryptography limitations preclude production claims.
