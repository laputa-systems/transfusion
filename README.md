# Transfusion

A maintained, offline Blood ecosystem for Laputa, with an independent Blood implementation of XSH (`bxsh`, `bxsht`) as its first major consumer.

Transfusion follows [big-pile-of-zig](https://github.com/joshuarli/big-pile-of-zig)'s import, compatibility, ratchet and qualification strategy. Blood source, compiler seeds and external tools are pinned; imports and upstream refreshes are explicit, reviewed operations. Buildlib is the build and release substrate. Native Linux x86-64 musl is the first qualification target.

Start with the [campaign roadmap](docs/roadmap.md). This repository is at the planning stage: no vendored sources, build, compatibility or release qualification yet. Rust XSH remains the production default. Blood's pre-alpha ownership and cryptography limitations preclude production claims.
