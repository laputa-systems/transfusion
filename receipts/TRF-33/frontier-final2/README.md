# TRF-33 Phase 2b: candidate frontier on latest main 083608b (protected 486 baseline)

Candidate binaries built from main `083608b` apps/libs with candidate stage4 (`../apps-refreshed4/`):
`xsh` `1116cc31e9ba3209d3fc0153025b9349dc8f22baf143f39888c6d4c06050bea2` (1167088 B),
`xsht` `d4dd072716b1da6eba1cb3a9ff9ed1d246307029a9de5d8da21342463c8ac855` (1431809 B) —
the same binaries produced by `dev-apps-build` HIT on the promotion tree.

Baseline: main's `apps/bxsh/compat/frontier/baseline.json` (sha256
`cd3f245b375dff69c5e4d4b2718576d29a4cd82015fd2ea5bf87d3ea6b24dfd0`, protected 486 = 469 passed +
17 failed), copied to `baseline-used.json`; not modified or ratcheted.

Command (same flags as Phase 2):

```sh
python3 scripts/frontier.py run --candidate <WT>/.work/candidate/chain/out/xsht \
  --candidate-xsh <WT>/.work/candidate/chain/out/xsh \
  --source <MAIN>/.work/xsh-ref --reference-dir apps/bxsh/compat/reference/native \
  --baseline apps/bxsh/compat/frontier/baseline.json \
  --out-dir <WT>/.work/candidate/frontier-083608b/run-N --timeout 10 --jobs 2 --memory-mb 512
```

| Run | elapsed | reference | matched (passed/failed) | refused | differ | unmatched | problems | protected | regressed | `matched_sha256` | `rows` sha256 / bytes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| run-1 (`run-1/run.json`, sha256 `4aaeb2f1...`) | 184.980 s | 17829 | 486 (469/17) | 14266 | 3077 | 17343 | `[]` | 486/486 | `[]` | `9d10d1251b76cc6380084729d229206bd52b40ea0508fcd678f25eb420e7896d` | `812385250b237148c7a65a8709ee2de4676c54f3180dd552db70f49fe6e4a7ee` / 3980367 |
| run-2 (`run-2/run.json`, sha256 `8f237c63...`) | 191.345 s | 17829 | 486 (469/17) | 14266 | 3077 | 17343 | `[]` | 486/486 | `[]` | `9d10d1251b76cc6380084729d229206bd52b40ea0508fcd678f25eb420e7896d` | `994984c68318e36aefcc7b13ac8330f25804e1c1f0b6358dd5ce538bc6dc2597` / 3980368 |

- Both complete (`files: 1235`, `tests: 17829`, `full_scope: true`). Counts, verdicts/outcomes and
  `first_cause` are identical between the two runs; columns 1-7 of every row are identical between
  the runs and identical to the baseline `frontier.tsv` columns 1-7 (diff = 0 lines). `rows` sha
  differs only through the per-run scratch path/test PID embedded in the `detail` column of some
  differ rows. `matched_sha256` equals the baseline `matched_sha256`.
- Protected: 486/486 matched (all 469 passed + 17 failed outcomes preserved), `regressed: []`.
- First-cause distribution equals baseline `summary.json`; identical to the bddb9ea replay
  (`../frontier-final/README.md`).
- Decision: **GREEN** on the latest-main apps as well; proceed to promotion.
