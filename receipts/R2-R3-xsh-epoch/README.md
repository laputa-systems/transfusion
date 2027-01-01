# R2/R3 — XSH `252324ac8` census, differential and provisional epoch baseline (2027-01-01)

Scope: macOS arm64. Frozen candidate epoch: `laputa-systems/xsh@252324ac82cfd54fd9cb2679bb10d8d9f5088dab`
(master, 3,326 commits ahead of the active epoch `xsh-6aa5a740`).

- Reference binaries built from the epoch commit (`cargo build --locked --offline --profile
  verification --target aarch64-apple-darwin -p xsh -p xsht --bin xsh --bin xsht --bin
  xsh-test-helper`, pinned toolchain `nightly-2026-11-09`, `RUSTC_WRAPPER=""`): xsh 54,947,136 B
  `1456f869…`, xsht 63,172,896 B `f3d721cc…`, helper 498,368 B `a05c6991…`.
- Inventory (`scripts/target_inventory.py build`): 13,143 tree files, **19,351 native test
  bodies**; `apps/bxsh/compat/epochs/xsh-252324ac/inventory/`.
- Reference outcomes (`scripts/target_native.py record --jobs 8 --per-test-timeout 60`): all
  19,351 test bodies, 1,235 files; `apps/bxsh/compat/epochs/xsh-252324ac/native/`.
- Differential vs `xsh-6aa5a740` (17,829 ids): 17,770 unchanged, 1,548 added (1,389 passed /
  107 skipped / 52 failed), 26 removed, 33 changed-verdict — `differential.tsv`.
- Inherited protected set (13,332): 13,306 unchanged → provisional candidate baseline
  `candidate-baseline.json`; 18 removed, 8 changed-verdict.
- **Adoption pending**: two agreeing complete strict-v2 BXSH runs against the new epoch with the
  candidate baseline, then the reviewed `xsh-retarget` change of `pins.json` and ZXSH alignment.
  The active epoch remains `xsh-6aa5a740` (13,332) and the old records stay reproducible.

Full detail: [apps/bxsh/compat/epochs/xsh-252324ac/README.md](../../apps/bxsh/compat/epochs/xsh-252324ac/README.md).
