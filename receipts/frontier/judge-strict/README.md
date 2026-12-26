# Strict failure judge (`strict-v1`) — trial on the 610 baseline

Scope: macOS arm64 only; compatibility frontier measurement, not qualification.
This lane changes `scripts/frontier.py` only and writes this receipt directory;
the committed 610 baseline and all `apps/` receipts are untouched.

## What changed in `scripts/frontier.py`

- Reference loading captures failure evidence for `failed` outcomes:
  `blocked_reason`, `disposition` and the normalized `reason` JSON `detail`
  (missing or unparseable/truncated `reason` falls back to `""`). `host_blocked`
  is true when `blocked_reason` is set or `disposition == "host-blocked"`.
- `judge()` implements `strict-v1`:
  - a reference `failed` that is host-blocked never matches a candidate
    failure (`differ`, first cause `host-blocked/failed`), even when the
    normalized details are equal;
  - any other reference `failed` matches only when outcome and `reason_kind`
    agree and the candidate normalized detail equals the normalized reference
    detail, with a non-empty reference detail (missing/unparseable detail fails
    closed as `failure-class-only`);
  - a differing detail is `differ` with first cause `failure-class-only`;
  - `passed`, `skipped`, `timed_out`, `cancelled` and `not_executed` matches are
    unchanged.
- Detail normalization (`normalize_failure_detail`): host paths
  (`tr.normalize_host_paths_text`), scratch/worktree placeholders (`<run>`,
  `<repo>`, `<lane-scratch>`, `<main-repo>`, `<source>`, `<work>`, `<home>`,
  `<host-tmp>`, `<case-root>`, `<wires>`), `/tmp` and `/var/folders` paths,
  `xsh-test-<pid>-<nanos>-<counter>-<test>` temp directories, `pid: <n>`,
  `in <n> s/ms/...` timing suffixes and whitespace runs collapse to stable
  placeholders. Assertion lines, messages and error text are retained.
- `ratchet` re-judges every row claiming `match` and refuses non-strict matches
  (host-blocked or `failure-class-only`), keeps only strict matches in
  `protected`/`protection`, and records failed classification-only rows in
  `classification_only` with `judge: "strict-v1"` and `strict: true`. Failed
  strict-protected entries carry `reference_detail_normalized` and
  `reference_blocked_reason`.
- `verify` is unchanged and still accepts the pre-strict committed baseline;
  `run.json`, `baseline.json` and `summary.json` add `judge: "strict-v1"`
  (baseline/summary also `strict: true`, baseline `classification_only`).
- `scripts/refresh.py` was not edited.

## Inputs

- Base `origin/main`: `4478606c53f91ed23bca4ce4c560f84e03931abe`.
- Frozen reference receipts `apps/bxsh/compat/reference/native`:
  `inputs_sha256 fb98ce28adfef6e341ef3f735b076d747dfe8f737a56ae06129faff9cbf1a2e0`
  (1,235 files, 17,829 tests).
- Baseline `apps/bxsh/compat/frontier/baseline.json` (unchanged):
  sha256 `8fcc21adecd0f15918acc19c800a6e2008d8fdb8f6bfb6c836314b84ffc365e1`,
  protected 610 (579 `passed` + 31 `failed`).
- Candidate pair in both runs: `xsh`
  `bec7121f299646f9f7b4312efea891d1e82b481eb311ea3cd529408b3210ec8b`,
  `xsht` `ad3abfa0989ee3a62fdca1b47d58880cf37471ea7fbfa4cdcf6fa3f88e421a86`.
- Trial runs from `<MAIN>/.work/frontier`:
  - `main-daf-run-a`: `run.json` sha256 `4a5f736c9df7…`, `frontier.tsv` sha256
    `87c0b7d336d8a44554bd61a14887d1639a72370561a249e9fa75aca61b89cdf1`
    (3,937,912 B; identical to the committed
    `apps/bxsh/compat/frontier/frontier.tsv.gz` payload);
  - `main-daf-run-b`: `run.json` sha256 `a4066e22a2ae…`, `frontier.tsv` sha256
    `8dc717fd33d4bb89e287015c784dd69990cbb12a686c50761951ebfe4a6db5dd`
    (3,937,830 B; scratch rows are not committed).

## Commands and results

```sh
python3 -m py_compile scripts/frontier.py
python3 scripts/frontier.py self-test --out receipts/frontier/judge-strict/selftest.json
python3 scripts/frontier.py verify \
  --reference-dir apps/bxsh/compat/reference/native \
  --out-dir apps/bxsh/compat/frontier
python3 receipts/frontier/judge-strict/trial.py \
  --run <MAIN>/.work/frontier/main-daf-run-a \
  --run <MAIN>/.work/frontier/main-daf-run-b \
  --out receipts/frontier/judge-strict/trial.json
```

- `py_compile`: clean.
- `verify`: `verify: ok`, protected 610 (unchanged committed baseline).
- `self-test`: **23 controls, 0 failed**, `passed: true`
  ([`selftest.json`](selftest.json), sha256 `76f4be99…`). The 12 existing
  controls pass unchanged; 11 strict-judge controls were added:
  `judge/host-blocked-never-matches`,
  `judge/host-blocked-disposition-never-matches`,
  `judge/matching-normalized-detail-matches`,
  `judge/differing-detail-failure-class-only`,
  `judge/missing-reference-detail-fails-closed`,
  `normalize/paths-pids-whitespace`, `normalize/retains-message-difference`,
  `run/strict-failure-judge`, `ratchet/strict-protects-only-matching-detail`,
  `verify/strict-baseline-consistent`, `ratchet/refuses-non-strict-matches`.
  The self-test wrapper is now a POSIX `sh` fixture so its failure detail is
  the fixture text, not host `xcrun` cache noise.

## Trial numbers (strict-v1)

[`trial.json`](trial.json) (sha256 `33aa7cda…`) evaluated both daf runs against
the frozen reference records and the committed 610 baseline:

| metric | count |
|---|---:|
| strict matched total | **579** |
| strict-protected intersection of the 610 | **579** |
| — `passed` | 579 |
| — `failed` | **0** |
| non-strict baseline ids | **31** |
| — `host-blocked/failed` (`blocked_reason=sandbox-denied`) | 29 |
| — `failure-class-only` (genuine failed, detail mismatch) | 2 |
| strict matched ids not in baseline | 0 |
| strict counts: refused / differ | 11,394 / 5,856 |

Both runs agree on strict matched total, strict matched digest, strict-protected
ids/outcomes and counts. Strict first-cause distribution (run-a; full dict in
`trial.json`): `match` 579, `host-blocked/failed` 29, `failure-class-only` 2;
all other buckets are unchanged from run-a's recorded distribution. Run-b's
unmatched rows differ by one inherited row (`error/memory-limit` 11 vs 12,
`outcome/passed-to-failed` 5688 vs 5687).

The 2 non-strict genuine-failure ids are both in `tests/xsh/stdlib/unix.xsh`
(`test_unix_fake_covers_module_surface` and
`test_unix_kill_all_does_not_match_a_wrapper_shell_by_its_script_argument`):
their frozen reference records have no `blocked_reason`, and the candidate
details (`assert operand is not a Bool`, `field access on non-record value`)
differ from the reference detail. The other 29 are the `blocked_reason`
`sandbox-denied` failures whose candidate details are unrelated lowering traps;
they are host-blocked and never strict-matchable. Full per-id evidence is in
`trial.json` under `strict.non_strict`.

## Gaps and follow-ups

- Strict failure match count on the current data is **0**: candidate failure
  detail capture takes the first stderr line (for example
  `assertion failed: …`) while reference `reason.detail` includes the
  `AssertionError.Failed: ` prefix and `left:`/`right:` lines; strict equality
  is fail-closed so only exact normalized detail matches can protect in future
  runs. Extending candidate detail capture is a separate change.
- Nine frozen reference `failed` entries have truncated/unparseable `reason`
  JSON (one is in the 610 baseline: `tests/xsh/stdlib/unix.xsh::
  test_unix_kill_all_does_not_match_a_wrapper_shell_by_its_script_argument`).
  They normalize to empty detail and are never strict-matchable.
- The two `unix.xsh` process-list environment failures carry no `blocked_reason`
  in the frozen receipts (T06 classified them environment-induced /
  process-list-denied separately); they are reported as `failure-class-only`
  here. Changing the frozen receipts is outside this lane.
- The committed 610 baseline predates the strict judge and is not regenerated
  here; `verify` still passes. A strict `run --baseline` against it would report
  the 31 failed ids as regressed until the next strict re-anchor (planned after
  frontier-failclosed lands).
- `python3 scripts/refresh.py verify --plan receipts/TRF-41/plan-v0.0.22.json`
  now fails only `inputs/working-tree` (recorded scripts digest vs edited
  `scripts/frontier.py`; 16/17 checks pass). Its schema readers accept the new
  baseline fields (`judge`, `strict`, `classification_only` and failed-only
  `protected` fields) unchanged; refreshing the TRF-41 plan is a separate
  follow-up, `scripts/refresh.py` was not edited.
- `main-daf-run-b` rows are not committed; the trial records their digest. The
  run-a rows are the committed `frontier.tsv.gz` payload.
- Linux/musl qualification is deferred; not claimed.
