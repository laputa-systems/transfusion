# Compatibility frontier — first measured baseline (macOS arm64)

Ticket: TRF-42 (P1). Harness: [`scripts/frontier.py`](../../scripts/frontier.py)
(merged in `ce1984b`). Frozen reference: `apps/bxsh/compat/reference/native`
(1,235 files, 17,829 native test bodies). Candidate artifacts:

- `xsh`  `9eac94fbcdc142d810e1fa30167bacb184410570d85be2e22a1453992bfe31de` (384,192 B)
- `xsht` `8fbf4a7560568bb7d3101de6af82ba07d2d143b9c44425eb87c6070a7f5f96e1` (450,577 B)

(canonical T06 chain output; same pair as TRF-41).

## Method

`scripts/frontier.py run` builds a disposable copy of the frozen target source
tree (pinned XSH `6aa5a740`), wires only the candidate `xsh`/`xsht` and the
fixture tools on `PATH`, and runs the candidate under the shared macOS sandbox
(`target_runner.py` profile). Each reference test id is invoked as
`xsht test --exact-id <id>`, with a 10 s watchdog. Files whose probe invocation is
refused at load/parse/check time are attributed to every test body in that file
(file-level refusal); remaining tests run individually across a 12-way pool.
Every test gets one row in `frontier.tsv` (committed gzip-compressed as
`frontier.tsv.gz` to stay under the repository's large-file limit), judged against the frozen reference
outcome (`passed`, `skipped`, `failed`, `timed_out`), with a first-cause bucket
on every non-matching row.

The baseline is ratcheted only from **two complete runs of the same candidate
artifacts whose matched-outcome set agrees**; a ratchet that would lose or
change a protected id is refused.

## Runs

| run | elapsed s | scope | matched | refused | differ | problems | run.json |
|---|---|---|---|---|---|---|---|
| 1 | 248.1 | 1,235 files / 17,829 tests (complete, full scope) | 0 | 12,463 | 5,366 | none | [`run-1/run.json`](run-1/run.json) |
| 2 | 289.4 | 1,235 files / 17,829 tests (complete, full scope) | 0 | 12,463 | 5,366 | none | [`run-2/run.json`](run-2/run.json) |

Run 1 and run 2 agree on `counts`, `first_cause`, and the matched-outcome set
digest (`matched_sha256`), and both wrote the identical `frontier.tsv`
(`sha256 5e81a5b22375ae431f3c1bda8e4904549ec70501cee481908f89ebe67b5c456c`,
3,881,781 B — committed once as `apps/bxsh/compat/frontier/frontier.tsv.gz`,
`sha256 0f34266894451af1fd2d546fabdcc19f36bf8374a9496a0e942cb7df2722f380`,
279,781 B).

## Baseline (protected outcomes)

`python3 scripts/frontier.py ratchet --run receipts/frontier/run-1/run.json --run receipts/frontier/run-2/run.json`
wrote `apps/bxsh/compat/frontier/{baseline.json,passing.txt,frontier.tsv.gz,summary.json}`:

- **matched 0 / 17,829** (protected outcomes: 0; `passing.txt` empty)
- refused 12,463, differ 5,366
- `python3 scripts/frontier.py verify` → `verify: ok`, protected 0

A matched count of zero is the honest starting point: the candidate currently
matches no native test body, so there is nothing to protect yet. Every future
improvement ratchets up from this baseline, and regressions of protected ids are
refused.

## First-cause attribution

| first cause | tests | share | note |
|---|---|---|---|
| `refused/parse.unexpected-token` | 12,386 | 69.5% | XSH source constructs the candidate parser does not accept; 11,107 are reference `passed`, 965 `skipped`, 303 `failed`, 11 `timed_out` |
| `error/trap-requires_violation` | 5,299 | 29.7% | candidate runtime trap `std.text.push_byte` (`requires b < 128`) reached from `bxsh.str_one` in `apps/bxsh/src/lexer.blood` on non-ASCII UTF-8 source bytes; 4,913 are reference `passed` |
| `error/trap-integer_overflow` | 67 | 0.4% | `bxsh.lex_number` overflow (durations / large literals); all 67 reference `passed` |
| `refused/lex.invalid-number` | 67 | 0.4% | one file (`tests/xsh/run.xsh`) |
| `refused/check.unknown-ident` | 5 | <0.1% | e.g. `map` |
| `refused/check.type-mismatch` | 4 | <0.1% | showcase host tests |
| `refused/check.unknown-type` | 1 | <0.1% | `RelPath` |

By reference root (matched 0 everywhere):

| root | tests | refused | differ |
|---|---|---|---|
| `core/tests` | 10,374 | 6,409 | 3,965 |
| `tests/xsh` | 6,032 | 4,782 | 1,250 |
| `dev/tests` | 1,216 | 1,096 | 120 |
| `showcase/tests` | 88 | 83 | 5 |
| `bench/codemode/harness_xsh/tests` | 74 | 48 | 26 |
| `formal/tests/scripts` | 45 | 45 | 0 |

The dominant causes are two: the candidate parser's XSH surface (70%) and the
non-ASCII `str_one` trap (30%). Both are single-cause, repo-local fixes in
`apps/bxsh/src/`, not per-test patches.

## Negative controls

[`selftest.json`](selftest.json) records `python3 scripts/frontier.py self-test`
(macOS arm64, BXSH's own fixtures): 11 controls, 0 failed. Controls cover
matched-outcome judging, refusal and trap attribution, timeout handling, row-count
integrity, ratchet refusal on incomplete runs, on disagreeing candidate artifacts,
on disagreeing outcomes, and on protected-outcome regressions, plus acceptance of
two agreeing runs.

## Reproduce

```sh
python3 scripts/frontier.py run \
  --candidate .work/chain/out/xsht --candidate-xsh .work/chain/out/xsh \
  --source .work/xsh-ref --jobs 12 --timeout 10 --out-dir receipts/frontier/run-N
python3 scripts/frontier.py ratchet \
  --run receipts/frontier/run-1/run.json --run receipts/frontier/run-2/run.json
python3 scripts/frontier.py verify
```

The committed run receipts carry `run.json` only; the per-test rows of both
runs are identical and committed as
`apps/bxsh/compat/frontier/frontier.tsv.gz`. To re-run the ratchet from the
committed receipts, `gunzip -c apps/bxsh/compat/frontier/frontier.tsv.gz >
receipts/frontier/run-1/frontier.tsv` (and the same for `run-2`) first: the
ratchet checks the rows digest recorded in each `run.json`.

`.work/xsh-ref` is the pinned XSH source tree (`6aa5a740`) extracted from the
reference checkout; the frozen native reference receipts are in the repository.

## Scope note

macOS arm64 only; this is a compatibility frontier, not qualification. The
candidate pair is the canonical development build, not a Linux artifact.
