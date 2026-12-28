# Provenance

The `xz` package compiled into `bxsh` is staged directly from the pristine pinned Blood snapshot
`upstream/blood/pkg/xz` (`anomalyco/blood@427981f4d5a53da52eaa1f70b75170bd23c2de46`, v0.0.25;
MIT, see the snapshot's `upstream/blood/LICENSE`) by `scripts/bootstrap-chain.sh` `apps_build_with`
into the per-worktree `.work/chain/apps-ws/libs/xz`. No copy of the upstream package is retained
under `libs/`.

Only `lzma1.blood` in this directory is Transfusion-owned code. It adds the raw LZMA1 (`.lzma`)
container to the staged `xz` package using the same range decoder, probability model and bounded
encoder used by the XZ/LZMA2 codec; `scripts/bootstrap-chain.sh` copies it to
`apps-ws/libs/xz/xz/lzma1.blood` after the upstream package is staged. It is MIT licensed
(`LICENSE`).
