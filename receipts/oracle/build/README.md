# Pinned reference binary rebuild notes

Scope: **macOS arm64 only**. These notes cover the pinned reference binaries
recorded in [`reference-build.json`](reference-build.json) and pinned again in
`apps/bxsh/compat/reference/receipts.json`, `scripts/reference-recheck.py`
`PINNED_REFERENCE`, and the T03b/T06/S1 READMEs.

Source: `git archive` of `laputa-systems/xsh@6aa5a740ab1fb218bad6ec161c96edbfda9d99c8`
extracted into the ignored `<WT>/.work/xsh-ref` (read only; no patches; no BPOZ
source was copied or consulted). The build is offline and locked with the pinned
toolchain `nightly-2026-11-09-aarch64-apple-darwin` in the `verification` profile:

```sh
git -C <xsh-checkout> archive 6aa5a740ab1fb218bad6ec161c96edbfda9d99c8 | tar -x -C .work/xsh-ref
cd .work/xsh-ref
PATH="$HOME/.rustup/toolchains/nightly-2026-11-09-aarch64-apple-darwin/bin:$PATH" \
RUSTC_WRAPPER="" cargo build --locked --offline --profile verification \
  --target aarch64-apple-darwin -p xsh -p xsht \
  --bin xsh --bin xsht --bin xsh-test-helper
```

## `RUSTC_WRAPPER=""` is required on this host

On this host `~/.cargo/config.toml` sets `rustc-wrapper = ".cargo/bin/kache"`.
Building `xsh-test-helper` under that ambient wrapper produced
`165b2ac378557ff40818177617ffdac839a9a443e8d8984d9cf2fbcdb993d5db` (517872 bytes),
not the pinned digest; this was observed in the independent T06 review
([`receipts/T06-review/evidence/reference-build.md`](../../T06-review/evidence/reference-build.md),
finding F4). With `RUSTC_WRAPPER=""` the helper rebuild produced the pinned digest
(the review recorded 3m10.752 s for the helper rebuild; this lane's fresh full
rebuild with `RUSTC_WRAPPER=""` finished in 3m 33s and produced all three pinned
digests below). Build output contains absolute paths, so the staged evidence in
[`pinned-rebuild.txt`](pinned-rebuild.txt) is sanitized to `<WT>`/`<HOME>`.

| Binary | Bytes | SHA-256 | Matches pin |
| --- | ---: | --- | --- |
| `xsh` | 48232880 | `8e73634a55cc904b7373f4cebe94939064c84646c6436ae6e8dfac010259352c` | yes |
| `xsht` | 57352688 | `8e283d2be24ab41e2c4bc2ed97039bfe984a869a0e83be0e69e8179a3eaecce7` | yes |
| `xsh-test-helper` | 517872 | `cfac5478257d511edf3b2989cf3940d8f1f5bed121700acda6716e73bbd39722` | yes |

The non-pinned ambient-wrapper helper was `165b2ac378557ff40818177617ffdac839a9a443e8d8984d9cf2fbcdb993d5db`,
same 517872-byte size, with the same pinned `/usr/bin/stat`-style digest check used
by every oracle receipt (`path_selection` records `xsh`/`xsht`, and
`reference-build.json` pins the helper). Toggling the wrapper inside a target
directory that already holds the other wrapper's artifacts can produce either
digest in a quick rebuild; a clean target directory with `RUSTC_WRAPPER=""`
reproduced all three pins, and the observed toggle runs are recorded in
[`pinned-rebuild.txt`](pinned-rebuild.txt).

## Oracle preflight warning

`scripts/oracle.py` compares the `xsh-test-helper` beside `--reference-dir` with
the pinned digest at `verify` and `self-test` start. A mismatch is recorded as a
non-fatal `reference-helper-digest-mismatch` warning in the JSON summary
(`warnings` array) and printed by `self-test`; `warnings: []` with the pinned
helper is covered by the F1 regression run (`receipts/T06/followup/F1-relative-scratch/`).
A mismatched helper control (the ambient-wrapper `165b2ac3…` helper beside
pinned `xsh`/`xsht`) emits the warning, still records `pass: true` / 7 of 7
`match`, and is staged as [`warning-control-verify.json`](warning-control-verify.json)
(SHA-256 `6747a42579027b6397093441eaa4bef9360adf884ec6c5abcc8e7e6f23bece7c`);
see [`pinned-rebuild.txt`](pinned-rebuild.txt).
`reference-build.json` itself is unchanged; the rebuild was verified in this lane
without modifying the frozen build receipt.
