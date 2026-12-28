# xz-ext

Transfusion-owned extension applied over the Blood XZ package staged from
`upstream/blood/pkg/xz` during app workspace construction.

`lzma1.blood` adds the raw LZMA1 (`.lzma` "alone") container to the staged `xz` package: it
reuses that package's range coder and LZMA probability model for the 13-byte header and payload
used by XSH `compression`. It is not a package: `libs/xz-ext` has no `package.blood` and is never
staged as a workspace member on its own. `scripts/bootstrap-chain.sh` (`apps_build_with`) copies
`upstream/blood/pkg/xz` verbatim to `.work/chain/apps-ws/libs/xz` and copies `lzma1.blood` over
`libs/xz/xz/lzma1.blood`.

MIT licensed (`LICENSE`); provenance in `PROVENANCE.md`.
