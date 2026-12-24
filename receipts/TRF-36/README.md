# TRF-36: T03b harness self-test normalizer control checkout-name coupling

Scope: macOS arm64 only (`aarch64-apple-darwin`). No reference outcomes, frozen
receipts or pins changed.

## Problem and fix

`scripts/target_native.py` `cmd_self_test` built the `normalizer/host-paths-redacted`
sample from a hardcoded `.work/t03b/na…` path while `normalize_text` substitutes
`<lane-scratch>` for `<REPO_ROOT>/.work/<REPO_ROOT.name>`. The control therefore
passed only in a worktree named `t03b` and failed in any other checkout directory
name.

Fix (`scripts/target_native.py`, only the self-test normalizer control):

```python
lane_scratch = REPO / ".work" / REPO.name
sample = ("home %s/work tmp /var/folders/aa/bb/T/xcrun_db-123 repo %s "
          "truncated %s/na\u2026\n" % (Path.home(), REPO, lane_scratch))
...
    and "<lane-scratch>/na" in normalized
    and str(lane_scratch) not in normalized),
```

The sample is now built from this checkout's actual scratch root, so the control
is checkout-directory-name independent and still proves the path is replaced by the
`<lane-scratch>` placeholder.

Note: `scripts/target_native.py` is not an input of the verified dev-build identity
(`scripts/bootstrap-chain.sh` identity list: `provenance/blood-source.*`, `locks/`,
`bootstrap/buildlib-tasks*`, `build.xsh`, `scripts/bootstrap-chain.sh`,
`scripts/acquire-seed.sh`, `scripts/macho-content.py`, `scripts/bootstrap-macho.sh`).
This change does not invalidate the shared dev store.

## Validation in a worktree not named `t03b` (`.work/wt/t36`)

Base: main `6efd8c92c6815b6dc59de236d7019d0ff0c316b8` (worktree created at `e1b4c99`, rebased).

Reference binaries (pinned, built from `laputa-systems/xsh@6aa5a740`; copied into the
scratch only, never committed):

| Binary | SHA-256 |
| --- | --- |
| `xsh` | `8e73634a55cc904b7373f4cebe94939064c84646c6436ae6e8dfac010259352c` |
| `xsht` | `8e283d2be24ab41e2c4bc2ed97039bfe984a869a0e83be0e69e8179a3eaecce7` |
| `xsh-test-helper` | `165b2ac3…` (rebuilt; pinned `cfac5478…` mismatch warning is the known non-fatal T06 follow-up) |

Scratch source: pristine `git archive 6aa5a740` extraction at `<WT>/.work/xsh-ref`
(no build outputs). Frozen reference receipts: `apps/bxsh/compat/reference/native/`.

Command (from `<WT>`):

```sh
env HOME="$PWD/.work/home" TMPDIR="$PWD/.work/tmp" \
  python3 scripts/target_native.py self-test --root tests/xsh \
  --source .work/xsh-ref --reference-dir .work/ref \
  --report .work/t36-self-test.json
```

Result: `rc=0`, `pass: true`, 12/12 controls passed ([`self-test.json`](self-test.json)):

| Control | Expect | Result |
| --- | --- | --- |
| `candidate/unmutated-reference` | match | pass (`native/tests/xsh/assertion-report-message.xsh`: match) |
| `candidate/mutated-exit` | differ | pass (`run_finished status 0 differs from exit 1`) |
| `candidate/mutated-outcome` | differ | pass |
| `candidate/truncated-events` | differ | pass (`no run_finished row`) |
| `candidate/mutated-effect` | differ | pass (`changed 1 file(s) outside .work/ scratch`) |
| `normalizer/host-paths-redacted` | redacts host paths | pass (`<home>`, `<repo>`, `<host-tmp>`, `<lane-scratch>/na…`) |
| `receipt/host-path-leak` | verify fails | pass |
| `receipt/tampered-file-outcome` | verify fails | pass |
| `receipt/tampered-root-exit` | verify fails | pass |
| `receipt/dropped-file-receipt` | verify fails | pass |
| `receipt/promoted-host-blocked` | verify fails | pass |
| `receipt/promoted-timeout` | verify fails | pass |

Before the fix the normalizer control failed in this checkout (`11/12`); the
`normalizer/host-paths-redacted` control now passes for a checkout name other than
`t03b`. The candidate controls require the complete reference directory
(`xsh`, `xsht`, `xsh-test-helper`) in `--reference-dir`; with only `xsht` present the
unmutated reference differs on `test.expect` output (mutation controls still pass).

## Files changed

- `scripts/target_native.py` (self-test normalizer sample and its assertion)
- `receipts/TRF-36/README.md`, `receipts/TRF-36/self-test.json`

## Deferred / gaps

None for TRF-36. Full native `record`/`verify` runs are unchanged and were not rerun
for this P3 harness-only fix; the self-test covers the changed control and all 12
existing controls.
