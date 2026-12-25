# TRF-33 Phase 2b: refresh on latest main 083608b (PR #38 app change)

After the bddb9ea replay (`../apps-refreshed3/`), main advanced through #38
(`d8acad9 feat(cli): forward guest argv through x10cli to eval_program_args`) which changed
`apps/bxsh/src/main.blood`, `apps/bxsh/tests/x10cli_tests.blood` and added
`apps/bxsh/parity/x10cli-argv-selection.tsv`, plus `41319c2`/`083608b` docs. The baseline was
unchanged (protected 486). Candidate apps/libs were refreshed again and re-verified so the
promotion is not based on stale apps.

- `main-head.txt` = `083608bc7b33a3f7ea0d0aa65960576e72dc32aa`; `merged-worktree-head.txt` =
  `85c65ff` (merge into `lane/blood-promote`).
- Snapshot: `apps/bxsh`, `apps/bxsht`, `libs` exported from `083608b` (`diff -rq` = 0), 178
  files, `current-apps-source-sha256.tsv` (previous bddb9ea in
  `previous-bddb9ea-apps-source-sha256.tsv`). Changed vs bddb9ea: `apps/bxsh/src/main.blood`
  4628 B sha256 `560e1cf7...`, `apps/bxsh/tests/x10cli_tests.blood` 19073 B sha256 `6a654654...`,
  new `apps/bxsh/parity/x10cli-argv-selection.tsv`.
- Rebuild with candidate stage4 + `std-store-stage3` (`BLOOD_OBJ_CACHE=0`), rc=0: xsh 4 s
  (peak 545 MB), xsht 5 s (peak 1139 MB), no diagnostics (`apps-build.log`).
- Binaries (`binary-digests.txt`, 2026-12-25T20:20Z-ish):
  - `out/xsh` sha256 `1116cc31e9ba3209d3fc0153025b9349dc8f22baf143f39888c6d4c06050bea2`, 1167088 B
  - `out/xsht` sha256 `d4dd072716b1da6eba1cb3a9ff9ed1d246307029a9de5d8da21342463c8ac855`, 1431809 B
- Oracle (`../oracle-final2/`): S1 7/7, X10 14/14, CPU 4/4 (`pass: true`, `problems: []`,
  recorded 20:20:21–20:20:23Z).
- Frontier (`../frontier-final2/README.md`): two complete runs, matched 486 (469 passed + 17
  failed), refused 14266, differ 3077, problems `[]`, protected 486/486 matched, `regressed: []`,
  `matched_sha256` `9d10d125...` equal to baseline; columns 1-7 identical to baseline rows.

Note: main later advanced to `6d53445` (docs/corpus PR #39 only; `apps/`, `libs/`, `scripts/`,
`locks/`, `provenance/`, `bootstrap/`, `build.xsh` byte-identical to `083608b`), so this replay
remains valid for the promotion branch based on `083608b` (merged forward is docs-only).
