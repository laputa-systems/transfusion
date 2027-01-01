# R1 — Blood v0.0.25 → v0.0.30 refresh (promoted 2027-01-01)

Scope: macOS arm64 (`aarch64-apple-darwin`) only. Branch `candidate/blood-v0.0.30`, promoted by
fast-forward merge into `main` (`d9cdec41`, after merging current main).

## Inputs

| Input | Value |
| --- | --- |
| Candidate source | `anomalyco/blood@c28f09053cb2fdabfd3bd6ee6aa8222ad3614309`, tree `dbecf8ad1cf27da25deb273b0ad3eba7e1e518ec` — v0.0.30 (8,299 files, 261,703,324 B) |
| Upstream-declared bootstrap seed | v0.0.29 (`blood-0.0.29-macos-arm64.tar.gz`, 131,539,117 B, sha256 `f9d08c66232ecf20ac9b57653e9556fd1f21e956e72cae2ba7cf829e303e7e86`; linux-x86_64 seed also verified: 136,750,597 B `9b79537d…`) |
| Previous pin (preserved in receipts) | v0.0.25 `427981f4…`, seed v0.0.23 |
| Migrations | `releases/migrations/to-0.0.{26,27,28,29,30}.blood` — auto rules: 0.0.26 147 rename / 442 note, 0.0.27 159 note, 0.0.28 8 note, 0.0.29 104 rename / 267 note, 0.0.30 0 (per the to-0.0.30 sheet: no public std/pkg API diff; behavioural rules only: AArch64 Clang 18+/Apple 17+, lent-local rebinding, grammar tag limits, `OLDEST_CHECKOUT_PIN` 0.0.30) |

## Chain (macOS arm64)

`scripts/bootstrap-chain.sh dev-apps-build` on the candidate branch. First run: full chain
seed-extract → stage1…stage4 → reproduce → verify → seal → build apps (369 s chain + build,
then refused only at the expected-digest check because the sealed constants were v0.0.25's).
Candidate chain digests recorded in `scripts/bootstrap-chain.sh` (`995e33ad`):

| Artifact | Bytes | SHA-256 |
| --- | ---: | --- |
| stage3 | 42,413,235 | `fe5982bc5272d3e2f65a496e9677c5817a702a9be93d039547d4f4ddd4ad0265` |
| stage4 | 42,413,235 | `6365c1ba238c97523b6dfafd014602439161fc0edbdba9f43ab0add4996a54a1` |
| std-store manifest | — | `a411e01ee9dc83774e4fd73c9a9e92e5410f5c863356a91debf1a7295baec420` |
| std-store `sysroot.k2` | 9,728 | `3fcb23c1e6f0f788d10136eb2629980a207c3173fb34988e297663a0148e24fe` |

`reproduce` PASS: stage3 and stage4 content-identical. Sealed dev-store identity after the
migration commit: `5a6da232cc90e9c6f7b9e2a4c5e9ac0206cf3b34fad2a635ba62a2f408986fee`.
Built binaries: `out/xsh` 5,074,128 B sha256 `0668780d92ac00505d555f586c866f4acf20057b6e36fd5a2f61b696be387d3d`;
`out/xsht` 5,818,113 B sha256 `f89ed6861b6382b9adba66f66c729b29e33a0c379a5983afae55cacac4090d42`.

## Owned-code migration (`c15799a9`)

- `libs/formats/package.blood`: add `deps: [Dep { name: "unicode", caps: [] }]` — v0.0.26 rejects
  direct references to packages not in `deps` (`unicode.decode_scalar` in `ini.blood`).
- `libs/xz-ext/lzma1.blood`: `compress_lzma1` rewritten over the v0.0.30 configurable encoder
  (`lzma_enc_new_cfg`/`range_enc_new`/`cfg_mf_new`/`cfg_encode_step`/`range_enc_flush`); the old
  `lzma_enc_new`/`encode_lzma_chunk`/`ENC_HASH_*` internals were removed upstream. Decoder path
  unchanged. (Upstream now also has `encode_lzma_alone`; not used here to keep the known-size
  header variant.)
- `apps/bxsh/src/main.blood` + `apps/bxsh/package.blood` + new `apps/xsh/`: v0.0.26+ makes a
  depended-on member's `main` a non-root, and `main` no longer declares `needs`; `bxsh` becomes
  a pure library (no `entry`, no `main`) and the `xsh` binary entry lives in the new root
  package `apps/xsh` (`entry: "xsh.main"`, `deps: [Dep { name: "bxsh", caps: [...], allow_ffi: true }]`,
  `ffi: Ffi {}`), whose `main` provides `bxsh.XaExecSys, bxsh.XaFsSys, bxsh.XaNetSys` plus the
  `std.sys.System*` layers, `std.os.Libc`, `std.sys.Clock.Live`. `apps/bxsht` main migrated to a
  needs-free `main` the same way.
- `scripts/bootstrap-chain.sh`: stage `apps/xsh`, workspace members `["libs/*", "bxsh", "bxsht", "xsh"]`,
  build `xsh.main -o out/xsh`; candidate chain digest constants; seed constants.

## Gate — candidate binaries against the active epoch `xsh-6aa5a740` baseline (13,332)

`python3 scripts/frontier.py run --protected-baseline apps/bxsh/compat/frontier/baseline.json
--timeout 120 --memory-mb 4096 --jobs 4` (candidate `out/xsht` + `out/xsh`, source
`.work/xsh-ref`, reference receipts `apps/bxsh/compat/reference/native`):

- **matched 13,327 / 13,332**; `regressed 5` (4 `timeout/candidate`, 1 `outcome/passed-to-failed`),
  `problems 0`, `refused 0`, counts: 12,074 passed, 1,240 skipped, 13 failed (exact failure matches).
- The 5 rows are the known load-dependent timeouts: `test-gnu-head…elide_tail`, `test-gnu-od…big_w`,
  `test-gnu-sort…discrim`, `test-gnu-test…test_log` (timeout/candidate) and
  `test-uu-sort-3.xsh::test_uu_sort_sigpipe_panic` (passed-to-failed timeout).
- Solo recheck (`--file` those 5 files, `--timeout 900 --jobs 2`): **49/49 in-scope matched,
  `regressed []`, `problems 0`** → all 5 were host-load timeouts; run JSONs in the supervisor
  `.work/verify/{gate-v030,recheck-v030}/run.json` (not committed — receipts are this file).

## Status

Promoted. `locks/blood.json` now v0.0.30 / seed v0.0.29; `upstream/blood` is the pristine
v0.0.30 tree with `provenance/blood-source.json` `matched_pinned_tree: true`, `bootstrap-closure`
regenerated (6 packages, manifest match). Baseline unchanged at 13,332 (no new ratchet this
refresh). Gate 3 of the roadmap readiness checklist is ticked.
