# TRF-33 Phase 2: candidate frontier on re-anchored baseline (486 protected)

Candidate binaries (built from main `bddb9ea` apps/libs with candidate stage4):
`xsh` `7d3027a088c46864fac120c18e2d950049139ec1eb50119b60570785bff12ccf` (931792 B),
`xsht` `078ba10df66467ca4636fb3f9a2438ee536394edc984ecf7155b7153551d5fdb` (1431809 B).

Baseline: main's `apps/bxsh/compat/frontier/baseline.json` at `bddb9ea`
(sha256 `cd3f245b375dff69c5e4d4b2718576d29a4cd82015fd2ea5bf87d3ea6b24dfd0`, protected 486 =
469 passed + 17 failed) copied verbatim to `baseline-used.json`; **not modified or ratcheted**.

## Commands

```sh
python3 scripts/frontier.py run \
  --candidate <WT>/.work/candidate/chain/out/xsht \
  --candidate-xsh <WT>/.work/candidate/chain/out/xsh \
  --source <MAIN>/.work/xsh-ref \
  --reference-dir apps/bxsh/compat/reference/native \
  --baseline apps/bxsh/compat/frontier/baseline.json \
  --out-dir <WT>/.work/candidate/frontier/final-run-N \
  --timeout 10 --jobs 2 --memory-mb 512
```

## Results

| Run | elapsed | reference | matched | matched by outcome | refused | differ | unmatched | problems | protected | regressed | `matched_sha256` | `rows` sha256 / bytes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| run-1 (`run-1/run.json`, sha256 `8e151a9a...`) | 363.537 s | 17829 | 486 | passed 469, failed 17 | 14266 | 3077 | 17343 | `[]` | 486/486 | `[]` | `9d10d1251b76cc6380084729d229206bd52b40ea0508fcd678f25eb420e7896d` | `49d969b3e41080cd9e12297648fc3802553575420bc87fa559b479b5db2c9860` / 3980356 |
| run-2 (`run-2/run.json`, sha256 `525c5e34...`) | 394.672 s | 17829 | 486 | passed 469, failed 17 | 14266 | 3077 | 17343 | `[]` | 486/486 | `[]` | `9d10d1251b76cc6380084729d229206bd52b40ea0508fcd678f25eb420e7896d` | `f2d00fd721d75e7f120020623a4ed4c4f6e8503f7ecaeb779af151c1e588c491` / 3980361 |

- Both runs are complete (`files: 1235`, `tests: 17829`, `full_scope: true`, `files_filter: []`, `limit_files: null`).
- Agreement: counts, per-test `reference_outcome`/`candidate_outcome`/`verdict`/`first_cause`
  columns are identical between run-1 and run-2 (diff over those columns = 0 lines), and
  `matched_sha256` is identical (`9d10d125...`), equal to the baseline's `matched_sha256`.
  The whole-file `rows` sha/bytes differ only because the `detail` column for a handful of
  `differ` rows embeds the per-run scratch directory and test PID
  (`frontier-run-<id>/work/tmp/x12a-test-<pid>/...`); this also explains why `rows` sha
  differs from the baseline `29d79b86...`. The first 7 TSV columns for all 17829 rows are
  byte-identical to the baseline `frontier.tsv` columns 1-7 (diff = 0 lines).
- Protected: 486/486 matched, `regressed: []`; all 469 passed and 17 failed-match protected
  outcomes preserved.
- First-cause distribution equals the baseline `summary.json` `first_cause` exactly:
  `match` 486, `error/memory-limit` 2, `error/trap-integer_overflow` 1,
  `outcome/passed-to-failed` 3001, `outcome/skipped-to-failed` 71,
  `outcome/skipped-to-passed` 1, `refused/check.argument-name` 1845,
  `refused/check.display-conversion` 1046, `refused/check.duplicate-name` 105,
  `refused/check.for-source` 91, `refused/check.index-type` 35,
  `refused/check.membership-type` 220, `refused/check.not-callable` 16,
  `refused/check.require-target` 11, `refused/check.slice-type` 155,
  `refused/check.type-mismatch` 1681, `refused/check.unknown-field` 23,
  `refused/check.unknown-method` 292, `refused/check.unknown-module-api` 35,
  `refused/check.unknown-type` 5749, `refused/check.unknown-variant` 84,
  `refused/check.unresolved-call` 1109, `refused/check.unresolved-name` 1712,
  `refused/parse.unexpected-token` 32, `refused/verify.invalid-ir` 25,
  `signaled/signal-15` 1.
- Gate decision: **GREEN** — two agreeing complete runs preserve all 486 protected
  outcomes with `problems: []`; S1 7/7, X10 14/14, CPU 4/4 also green. Proceed to Phase 3
  promotion. No baseline or ratchet change (`apps/bxsh/compat/frontier/` untouched).

Logs: `logs/final-run-{1,2}.stdout`, `logs/final-run-{1,2}.stderr`.
