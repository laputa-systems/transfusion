# strict-v2 failure judge: timeouts never match, candidate reasons independently recorded

Principal review 24ee305f (2026-12-26, P0) closed two compatibility measurement
loopholes in `scripts/frontier.py`:

1. **Timeouts never match or protect.** A candidate `timed_out` outcome and a
   reference `timed_out` outcome are infrastructure events: both are `differ`
   (`timeout/candidate` / `timeout/reference`), excluded from `protected`, and
   counted in `counts.timeouts_excluded`. Under strict-v1 a candidate timeout
   could match a reference timeout (or a timed-out reference test could match).
2. **Candidate reason categories come from independently recorded candidate
   data.** The run TSV gains a ninth column `candidate_reason_kind` (the
   candidate's own observed `reason_kind` from `parse_candidate`). `judge_row`
   now reads the candidate reason from the row instead of substituting the
   reference `reason_kind`; a match row without recorded candidate reason fails
   closed (`missing-candidate-reason`). `judge_row` still accepts legacy
   8-column rows for `passed` candidate outcomes only (a passed observation has
   no reason by construction); any other legacy row fails closed.
3. **Protected rows carry independent evidence.** Baseline `protected` entries
   now record `candidate_outcome` and `candidate_reason_kind` alongside the
   reference outcome/reason; `verify` re-judges every `match` row from its own
   columns; `ratchet` refuses match rows lacking recorded candidate reason.

`JUDGE_VERSION = "strict-v2"`. Self-test (`selftest.json`): 30 controls, 0
failed, including new controls:

- `judge/candidate-timeout-never-matches`
- `judge/reference-timeout-never-matches`
- `run/timeouts-never-matched` (candidate timeout → `timeout/candidate`;
  reference timeout → `timeout/reference`; `timeouts_excluded` 2)
- `ratchet/timeouts-never-protected`
- `judge/row-missing-candidate-reason-fails-closed`
- `judge/row-uses-recorded-candidate-reason`
- `ratchet/refuses-reconstructed-reason-rows`

## Re-validation of the 882 strict-v1 baseline (`revalidation.json`)

The strict-v1 baseline (`baseline-strict-v1-882.json`, sha256
`0e800ff04e785aeb82596d90e9290c77d8d8d7da32d78a3e490bff8c146a8d74`, and its
`frontier-strict-v1-882.tsv.gz`) was re-judged with strict-v2:

- 882 / 882 protected ids still match; **0 drops**. All 882 protected outcomes
  are `passed` and all 882 TSV `match` rows are `passed`/`passed`, so no
  protected row relied on a timed-out outcome or a reconstructed reason.
- `frontier.py verify` on the existing baseline still passes (legacy
  passed-only allowance).
- The old baseline and rows are preserved in this directory as evidence; the
  next ratchet re-anchors the baseline under strict-v2 with the new 9-column
  rows and per-row candidate evidence.
