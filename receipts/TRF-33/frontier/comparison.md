# Current-apps candidate frontier comparison (ce669e9 replay)

This replay supersedes the edd3238 replay retained under `../frontier-edd3238/` (which showed
the main xsht PR #20 `--exact-id` regression) and the pre-TRF-27 replay under
`../frontier-stale-apps/`. Candidate stage4 built current main apps/libs from `ce669e9`
(`ce669e9d85e79ebfc2dc0033254d86598f4873a7`, `fix(bxsh): restore protected checker outcomes (#33)`):
170 files under `apps/bxsh`, `apps/bxsht`, `libs`; source digests in `../apps-refreshed/`.
Main advanced between edd3238 and ce669e9 through #26 x10cli, #27 exact-id fix, #28 formats,
#29 checker prelude, #30 xsht options, #31 baseline ratchet (protected 149), #32 frontier-parse
and #33 protected checker fix.

Candidate artifacts, pinned at 2026-12-25T18:19:20Z (`../apps-refreshed/binary-digests.txt`):

| Artifact | sha256 | bytes |
| --- | --- | --- |
| `out/xsh` | `de22ff6fd8a6a599fe37eead01b1e278868fa156e24b244627538791fd5d26e6` | 699936 |
| `out/xsht` | `b00f6fabcc1dd34838d8f51ed721bcc012e345c2cd33ed229bffe2f6851d131e` | 964785 |

Baseline used: main's `apps/bxsh/compat/frontier/baseline.json` at `ffead90` (protected 149,
sha256 `f0c60852cc82448c512d4ed0b7bcd7088daabdfc49509801a1a3881157ed0076`), copied verbatim to
`baseline-protected-149.json`; its recorded artifacts were main's qualified-compiler build
(`xsh` `f0f1ddbd...`, `xsht` `e9fa0f7f...`) and its `frontier.tsv_sha256` is `393e7795...`.
This candidate's artifacts and rows differ from that baseline because the app sources advanced
past `3f40962` to `ce669e9` and the compiler is the candidate stage4; the baseline was **not
modified or ratcheted**. All 149 protected outcomes are preserved.

## Runs

Two complete agreeing runs of `scripts/frontier.py run` on the exact refreshed artifacts,
`--timeout 10 --jobs 2 --memory-mb 512`, `--baseline receipts/TRF-33/frontier/baseline-protected-149.json`,
reference dir `apps/bxsh/compat/reference/native`:

| Run | elapsed | reference | matched | refused | differ | unmatched | problems | protected | regressed | `rows` sha256 | rows bytes | `frontier.tsv.gz` sha256 | run.json sha256 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| run-1 (`run-1/run.json`) | 640.082 s | 17829 | 342 | 14395 | 3092 | 17487 | `[]` | 149/149 | `[]` | `a8d6073af861d87e1411896377e5b6814cc8085eb28af0ecd1aefc4475403c5d` | 3927492 | `e1849eda01f14201862eaaaea06b82c479db9c24b88dffd9e9f1cf74b8ada7ef` | `94615df76c256d20b07c55afb475ec8e896f2a65f824a5db8002040e691ccfa9` |
| run-2 (`run-2/run.json`) | 627.070 s | 17829 | 342 | 14395 | 3092 | 17487 | `[]` | 149/149 | `[]` | `a8d6073af861d87e1411896377e5b6814cc8085eb28af0ecd1aefc4475403c5d` | 3927492 | `e1849eda01f14201862eaaaea06b82c479db9c24b88dffd9e9f1cf74b8ada7ef` | `b21c49249fd8ba9d25b7e9198280f1a95b3fc30bc33b41b811f073722126632f` |

- Both runs complete (`files: 1235`, `tests: 17829`, `full_scope: true`, `files_filter: []`, `limit_files: null`) and agree row-for-row: identical `rows` sha256 `a8d6073a...` (3927492 B) and identical `frontier.tsv.gz` sha256 `e1849eda...` (296508 B); `run.json` differs only in `elapsed_seconds` and `out`.
- Matched 342 = 319 passed + 23 failed (expected failure outcomes matching the frozen native reference). `matched_sha256` `5844ce549fc16f0083a7360785cc6cf97411eb9cfbe095a8c4d3843a6ad4247f`.
- Protected: 149/149 matched, `regressed: []`; the 149 protected ids are all among the 342 matched rows (0 missing).
- `frontier/selftest.json`: 12/12 checks ok (ratchet control, memory-cap kill, tamper controls).

## First-cause distribution

| Cause | Count |
| --- | --- |
| `match` | 342 |
| `error/trap-bounds_check` | 3 |
| `outcome/passed-to-failed` | 3008 |
| `outcome/skipped-to-failed` | 73 |
| `outcome/skipped-to-passed` | 8 |
| `refused/check.argument-name` | 1310 |
| `refused/check.display-conversion` | 968 |
| `refused/check.duplicate-name` | 106 |
| `refused/check.membership-type` | 351 |
| `refused/check.not-callable` | 4 |
| `refused/check.type-mismatch` | 2848 |
| `refused/check.unknown-method` | 218 |
| `refused/check.unknown-module-api` | 35 |
| `refused/check.unknown-type` | 5726 |
| `refused/check.unknown-variant` | 70 |
| `refused/check.unresolved-call` | 2038 |
| `refused/check.unresolved-name` | 689 |
| `refused/parse.unexpected-token` | 32 |

The 3 `error/trap-bounds_check` rows are `tests/xsh/stdlib/codec.xsh` tests failing inside the
app-side lowerer (`bxsh:bxsh.Lower.iflet_expr at bxsh/src/lower.blood:546: index 0 out of bounds
for len 0`), not a protected outcome and not a candidate compiler crash (xsht runs and reports a
diagnostic).

## Context vs previous replays and baseline summary

| Replay | artifacts | matched | refused | differ | protected |
| --- | --- | --- | --- | --- | --- |
| pre-TRF-27 stale apps (`../frontier-stale-apps/`) | xsh `5cec3645...`, xsht `8c67e4d4...` | 8 | 17816 | 5 | 8/8 |
| edd3238 apps (`../frontier-edd3238/`) | xsh `5cec3645...`, xsht `9a020d08...` | 8 | 17821 | 0 | 8/8 (baseline protected 8) |
| main baseline summary at `ffead90` | xsh `f0f1ddbd...`, xsht `e9fa0f7f...` | 149 | 16200 | 1480 | 149 protected |
| **ce669e9 apps (this replay)** | xsh `de22ff6f...`, xsht `b00f6fab...` | 342 | 14395 | 3092 | 149/149 |

No baseline or `passing.txt` was changed; no ratchet was run.

## Commands

```sh
python3 scripts/frontier.py run \
  --candidate <WT>/.work/candidate/chain/out/xsht \
  --candidate-xsh <WT>/.work/candidate/chain/out/xsh \
  --source <MAIN_CHECKOUT>/.work/xsh-ref \
  --reference-dir apps/bxsh/compat/reference/native \
  --baseline receipts/TRF-33/frontier/baseline-protected-149.json \
  --out-dir <WT>/.work/candidate/frontier-ce669e9/run-N \
  --timeout 10 --jobs 2 --memory-mb 512
```

Logs: `logs/run-1.stdout`, `logs/run-1.stderr`, `logs/run-2.stdout`, `logs/run-2.stderr`.
The historical receipt directory `receipts/frontier/` was not modified.
