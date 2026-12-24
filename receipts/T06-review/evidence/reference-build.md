# Reference binaries rebuilt during the T06 review

Host: macOS arm64 (Darwin 27.3.0), locked toolchain `nightly-2026-11-09-aarch64-apple-darwin`
(`<HOME>/.rustup/toolchains/nightly-2026-11-09-aarch64-apple-darwin/bin/rustc`).

Source: `git archive 6aa5a740ab1fb218bad6ec161c96edbfda9d99c8` from the sibling
`laputa-systems/xsh` checkout, extracted into `<WT>/.work/xsh-ref` (read only; no
patches; no BPOZ source was copied or consulted).

## Commands and results

Raw build (no compiler wrapper), run from `<WT>/.work/xsh-ref`:

```sh
RUSTC_WRAPPER="" cargo build --locked --offline --profile verification \
  --target aarch64-apple-darwin -p xsh -p xsht --bin xsh --bin xsht
```

Outputs copied into `<WT>/.work/review/refbin/`:

| Binary | Bytes | SHA-256 | Matches pin |
| --- | ---: | --- | --- |
| `xsh` | 48232880 | `8e73634a55cc904b7373f4cebe94939064c84646c6436ae6e8dfac010259352c` | T06 README, S1 README, `reference-recheck.py` `PINNED_REFERENCE` |
| `xsht` | 57352688 | `8e283d2be24ab41e2c4bc2ed97039bfe984a869a0e83be0e69e8179a3eaecce7` | same |
| `xsh-test-helper` | 517872 | `cfac5478257d511edf3b2989cf3940d8f1f5bed121700acda6716e73bbd39722` | `receipts/oracle/build/reference-build.json`, T03b/T06 |

Build of the helper with the ambient Cargo configuration, then without it:

- Ambient `~/.cargo/config.toml` has `rustc-wrapper = ".cargo/bin/kache"`.
  Building `-p xsh --bin xsh-test-helper` under that wrapper produced
  `xsh-test-helper` = `165b2ac378557ff40818177617ffdac839a9a443e8d8984d9cf2fbcdb993d5db`
  (517872 bytes) — **not** the pinned digest. This is a host environment hazard, not
  a repository defect; recorded as finding F4 in the review README.
- Rebuilding the same binary with `RUSTC_WRAPPER=""` took 3m10.752 s and produced
  `cfac5478257d511edf3b2989cf3940d8f1f5bed121700acda6716e73bbd39722` (517872 bytes),
  matching `receipts/oracle/build/reference-build.json` and the T03b/T06 pin.

The review oracle replay in `oracle-verify-stage4/` was run with
`<WT>/.work/review/refbin` as `--reference-dir`; every reference receipt's
`path_selection` records the pinned `xsh` (`8e73634a...`) and `xsht` (`8e283d2b...`)
digests, and `receipts/oracle/build/reference-build.json` pins the helper digest
(`cfac5478...`). The relative-scratch negative run is saved separately as
`oracle-verify-relative-scratch-only.json`.
