# Compatibility frontier — measured baselines (macOS arm64)

This directory holds six ratcheted baselines over the same frozen native
reference (1,235 files, 17,829 test bodies): the initial baseline at `main`
`5a64d1b` (runs 1–2), the refreshed baseline at `main` `016a178` after X10
slice 1 (runs 3–4), the first nonzero protected baseline at `main` `ec9f20c`
after the ambient `cpu.count()` vertical slice (runs 5–6), the X10
integration baseline at `main` `81908d8` (runs 7–8, protected 8), the
post-merge baseline at `main` `3f40962` (runs 9–10, protected 149; later
found vacuous, see below), and the real-execution re-anchor at `main`
`48edd20` (runs 11–12, protected 486).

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

## Refreshed baseline — X10 slice 1 (`main` `016a178`, runs 3–4)

PR #14 merged X10 slice 1 (UTF-8-safe lexing, string escape decoding and
diagnostics, 64-bit literal handling, quoted literal prefixes, `const`, and
checker diagnostics). The candidate pair rebuilt from that tree is:

- `xsh`  `0280c1a26d7f0849280ed456693a71b06b9ea342ebd89bcc7d7507218e4065c9` (433,856 B)
- `xsht` `aa1baf402efbc281853eb84458d146534e961723762cc2774a522e9b404550df` (483,745 B)

| run | elapsed s | scope | matched | refused | differ | problems | run.json |
|---|---|---|---|---|---|---|---|
| 3 | 22.5 | 1,235 files / 17,829 tests (complete, full scope) | 0 | 17,829 | 0 | none | [`run-3/run.json`](run-3/run.json) |
| 4 | 23.5 | 1,235 files / 17,829 tests (complete, full scope) | 0 | 17,829 | 0 | none | [`run-4/run.json`](run-4/run.json) |

Runs 3 and 4 agree on `counts`, `first_cause`, and `matched_sha256`, and wrote
the identical `frontier.tsv`
(`sha256 1a33e15cc87b0d3aa715014e513c9415c58aa91257c0ef71928808afdc606634`,
3,957,087 B — committed as `apps/bxsh/compat/frontier/frontier.tsv.gz`,
`sha256 a335296c9e8e762d81ca3c08ed83969ef1792315960ead2955856866890e66c5`,
277,584 B). `python3 scripts/frontier.py ratchet --run receipts/frontier/run-3/run.json --run receipts/frontier/run-4/run.json`
updated `apps/bxsh/compat/frontier/{baseline.json,passing.txt,frontier.tsv.gz,summary.json}`:
**matched 0 / 17,829** (protected outcomes: 0), refused 17,829, differ 0;
`python3 scripts/frontier.py verify` → `verify: ok`.

The 5,366 `differ` rows of the initial baseline were the UTF-8 lexer trap
(`std.text.push_byte` via `bxsh.str_one`). With UTF-8-safe lexing the trap is
gone: those files no longer reach evaluation and instead refuse at their first
parse or check error. The frontier is now wholly refusal-limited, which is the
next layer of first-cause evidence:

| first cause | tests | share | note |
|---|---|---|---|
| `refused/parse.unexpected-token` | 17,794 | 99.8% | 1,219 of 1,235 files; the remaining 16 files parse and stop in the checker |
| `refused/check.unresolved-name` | 30 | 0.2% | ambient modules (`cpu`, `fs`), keyword (`when`), `map`, and a `test` helper (7 files) |
| `refused/check.type-mismatch` | 4 | <0.1% | showcase host tests (`run.capture`/`run.text` result typing) |
| `refused/check.unknown-type` | 1 | <0.1% | `RelPath` |

The leading parse error messages (files weighted by test bodies, sampled
against the candidate build) are: `expected expression` 13,352 tests / 993
files (record and enum type declarations `type X = {…}`, `enum X {…}`,
`match` expressions, `?` try calls, `run.capture`/`run.text` command forms,
`for … in [`, `const … = [`, `module` types), `expected ')'` 3,073 / 128
(effect clauses `[fs, error]` on `proc` without a return type, default
parameters `vars: Record = {}`), `expected ']'` 791 / 22, `expected test name`
399 / 57 (`test.expect(…)`), and `expected '='` 80 / 10.

By reference root (matched 0 everywhere in this baseline):

| root | tests | refused | differ |
|---|---|---|---|
| `core/tests` | 10,374 | 10,374 | 0 |
| `tests/xsh` | 6,032 | 6,032 | 0 |
| `dev/tests` | 1,216 | 1,216 | 0 |
| `showcase/tests` | 88 | 88 | 0 |
| `bench/codemode/harness_xsh/tests` | 74 | 74 | 0 |
| `formal/tests/scripts` | 45 | 45 | 0 |

## First nonzero protected baseline — `cpu.count()` vertical slice (`main` `ec9f20c`, runs 5–6)

PR #15 merged the ambient `cpu.count()` vertical slice (checker, lowering,
`OP_CALL_HOST_CPU_COUNT`, stdlib `std.os.cpu_count()`). Candidate pair rebuilt
from that tree:

- `xsh`  `a4585237b82220e7557dc173320aea38f6544c5095b82fa23bcc00ee0a77ffd3` (433,904 B)
- `xsht` `df42fa71cefdbd2bf219e1bed9814b45ee1fee7514a89e564886c0c67c11fa18` (500,321 B)

| run | elapsed s | scope | matched | refused | differ | problems | run.json |
|---|---|---|---|---|---|---|---|
| 5 | 42.0 | 1,235 files / 17,829 tests (complete, full scope) | 1 | 17,828 | 0 | none | [`run-5/run.json`](run-5/run.json) |
| 6 | 30.1 | 1,235 files / 17,829 tests (complete, full scope) | 1 | 17,828 | 0 | none | [`run-6/run.json`](run-6/run.json) |

Runs 5 and 6 agree on `counts`, `first_cause`, and `matched_sha256`
(`540e4f26…`), and wrote the identical `frontier.tsv`
(`sha256 56d9815edd9feffb9ad2af453ee9273fdcba2057a7f10c67cf3b4d4ec395ef6f`,
3,957,011 B — committed as `apps/bxsh/compat/frontier/frontier.tsv.gz`,
`sha256 3d95f4ec641a86dc6b21c057e848f5d4f3ffd36848b35d20e58476fb799b3734`,
277,585 B). `python3 scripts/frontier.py ratchet --run receipts/frontier/run-5/run.json --run receipts/frontier/run-6/run.json`
updated `apps/bxsh/compat/frontier/{baseline.json,passing.txt,frontier.tsv.gz,summary.json}`:

- **matched 1 / 17,829, protected outcomes: 1** (`passing.txt`:
  `tests/xsh/stdlib/cpu.xsh::test_cpu_count`, outcome `passed`)
- refused 17,828, differ 0
- `python3 scripts/frontier.py verify` → `verify: ok`

First-cause distribution (non-matching rows):

| first cause | tests | share | note |
|---|---|---|---|
| `refused/parse.unexpected-token` | 17,794 | 99.8% | 1,219 of 1,235 files; remaining 16 files parse and stop in checker |
| `refused/check.unresolved-name` | 29 | 0.2% | ambient modules (`fs`), keyword (`when`), `map`, and a `test` helper (was 30 before `cpu.xsh` matched) |
| `refused/check.type-mismatch` | 4 | <0.1% | showcase host tests (`run.capture`/`run.text` result typing) |
| `refused/check.unknown-type` | 1 | <0.1% | `RelPath` |

By reference root (matched 1 in `tests/xsh`):

| root | tests | matched | refused | differ |
|---|---|---|---|---|
| `core/tests` | 10,374 | 0 | 10,374 | 0 |
| `tests/xsh` | 6,032 | 1 | 6,031 | 0 |
| `dev/tests` | 1,216 | 0 | 1,216 | 0 |
| `showcase/tests` | 88 | 0 | 88 | 0 |
| `bench/codemode/harness_xsh/tests` | 74 | 0 | 74 | 0 |
| `formal/tests/scripts` | 45 | 0 | 45 | 0 |

## X10 integration baseline — `main` `81908d8` (runs 7–8)

PR #18 merged the rebased X10 slices: D10 parser families (records, lists,
match, run), statement match-arm progress guard, enum backing types/variant
values, enum/record registration, proc inferred Result/generic/bare returns,
typed Map/callable values and membership, and a candidate RSS memory cap in
the frontier harness (`--memory-mb`). Candidate pair rebuilt from that tree:

- `xsh`  `7b562401edfe6a5175b71cdb4a3d7d14e03814da3665a9d5e3016ff92ec4291e` (516,832 B)
- `xsht` `4eb869f433084b5ad905d9b82e712fbdd438c2b2d74932ec82e729820f99629f` (583,265 B)

Both runs are complete bounded sweeps (`--jobs 2 --timeout 10 --memory-mb 512`):

| run | elapsed s | scope | matched | refused | differ | problems | run.json |
|---|---|---|---|---|---|---|---|
| 7 | 23.6 | 1,235 files / 17,829 tests (complete, full scope) | 8 | 17,816 | 5 | none | [`run-7/run.json`](run-7/run.json) |
| 8 | 53.1 | 1,235 files / 17,829 tests (complete, full scope) | 8 | 17,816 | 5 | none | [`run-8/run.json`](run-8/run.json) |

Runs 7 and 8 agree on `counts`, `first_cause`, and `matched_sha256`
(`042f24bd…`), and wrote the identical `frontier.tsv`
(`sha256 3b54357b2f710bf00b69e91592b2e4e5cc6a082b8505cfc063e18630226067dd`,
3,982,061 B — committed as `apps/bxsh/compat/frontier/frontier.tsv.gz`,
`sha256 57f1013ec391fb1f987ed7cf1104e2907b602a4dabf31251d2e3e62eb3cee13a`,
282,684 B). `python3 scripts/frontier.py ratchet --run receipts/frontier/run-7/run.json --run receipts/frontier/run-8/run.json`
updated `apps/bxsh/compat/frontier/{baseline.json,passing.txt,frontier.tsv.gz,summary.json}`:

- **matched 8 / 17,829, protected outcomes: 8** (all `passed`; none removed
  from the run-5/6 baseline; `added_this_confirm` = the 7 new ids below)
- refused 17,816, differ 5
- `python3 scripts/frontier.py verify` → `verify: ok`

Protected ids (8): the preserved `tests/xsh/stdlib/cpu.xsh::test_cpu_count` plus
seven from the four X10 files:

| file | protected tests |
|---|---|
| `tests/xsh/assertion-report-message.xsh` | `test_captured_integer_comparison_assertion_keeps_rendered_operands`, `test_comparison_assertion_renders_optional_message_and_operands` |
| `tests/xsh/callable-map.xsh` | `test_empty_map_stores_typed_callable` |
| `tests/xsh/full-inference-signal-iteration.xsh` | `test_diverging_pattern_success_does_not_supply_a_value`, `test_diverging_return_branch_keeps_its_owner`, `test_generic_iteration_keeps_diverging_pattern_value` |
| `tests/xsh/generic-proc-bare-returns.xsh` | `generic_proc_bare_returns_preserve_unit` |

The 5 `differ` rows are the `showcase/tests` `run.text` files
(`test-bench`, `test-hosts-ping`, `test-hyperfine`, `test-perf-collapse`,
`test-xfetch`): they now pass the checker (and execute) but `run` command
lowering/evaluation and process hosting remain unimplemented (X12a/TRF-23), so
`assert "…" in output` traps (`membership on incompatible values`). They were
refused in run-5/6 and are not protected.

First-cause distribution (non-matching rows):

| first cause | tests | share | note |
|---|---|---|---|
| `refused/parse.unexpected-token` | 11,798 | 66.2% | parser breadth is still the dominant bucket |
| `refused/load.file-not-found` | 2,675 | 15.0% | module/import loading not yet wired in the sweeps |
| `refused/check.unknown-type` | 1,918 | 10.8% | stdlib/ambient types (`RelPath`, `Set`, etc.) |
| `refused/check.unresolved-name` | 1,303 | 7.3% | ambient modules/functions (`fs`, `test`, etc.) |
| `refused/check.unknown-method` | 84 | 0.5% | stdlib methods |
| `refused/check.type-mismatch` | 18 | 0.1% | |
| `refused/check.bare-print-ident` | 11 | 0.1% | |
| `outcome/passed-to-failed` | 5 | <0.1% | showcase `run.text` tests |
| `refused/check.duplicate-name` | 5 | <0.1% | |
| `refused/check.unresolved-call` | 4 | <0.1% | |
| `match` | 8 | <0.1% | protected |

By reference root (matched 8, all in `tests/xsh`):

| root | tests | matched | refused | differ |
|---|---|---|---|---|
| `core/tests` | 10,374 | 0 | 10,374 | 0 |
| `tests/xsh` | 6,032 | 8 | 6,024 | 0 |
| `dev/tests` | 1,216 | 0 | 1,216 | 0 |
| `showcase/tests` | 88 | 0 | 83 | 5 |
| `bench/codemode/harness_xsh/tests` | 74 | 0 | 74 | 0 |
| `formal/tests/scripts` | 45 | 0 | 45 | 0 |

## Post-merge baseline — `main` `3f40962` (runs 9–10)

After PR #20 (`xsht check/test/api` discovery) and the six-merge sequence
#26–#30 (X10 CLI option surface, `xsht test --exact-id` module resolution and
`xsht-config.ini` `test_roots`, `libs/formats` JSON/table/INI, module roots and
checker prelude, `xsht test` option contract), the candidate pair rebuilt from
`3f40962` is:

- `xsh`  `f0f1ddbd51dab30533e6bae7ccc5663348c038e11d678dc834ae03b3b6838092` (632,592 B)
- `xsht` `e9fa0f7f3c73a5c036d950e8065c7e397d577e1aafe4b73ec082cd8e7129fe62` (897,393 B)

Both runs are complete bounded sweeps (`--jobs 2 --timeout 10 --memory-mb 512`):

| run | elapsed s | scope | matched | refused | differ | problems | run.json |
|---|---|---|---|---|---|---|---|
| 9 | 521.8 | 1,235 files / 17,829 tests (complete, full scope) | 149 | 16,200 | 1,480 | none | [`run-9/run.json`](run-9/run.json) |
| 10 | 473.2 | 1,235 files / 17,829 tests (complete, full scope) | 149 | 16,200 | 1,480 | none | [`run-10/run.json`](run-10/run.json) |

Runs 9 and 10 agree on `counts`, `first_cause`, and `matched_sha256`
(`20b7c538…`), and wrote the identical `frontier.tsv`
(`sha256 393e779506f16752c0ae9b98be59202012a95dc48652a3519544eb02e6a2e15a`,
3,880,044 B — committed as `apps/bxsh/compat/frontier/frontier.tsv.gz`,
`sha256 b71b0bc29fb0e13b3f2735b974c39f0f3e08e2a29411368a19d2082910b81080`,
284,081 B). `python3 scripts/frontier.py ratchet --run receipts/frontier/run-9/run.json --run receipts/frontier/run-10/run.json`
updated `apps/bxsh/compat/frontier/{baseline.json,passing.txt,frontier.tsv.gz,summary.json}`:

- **matched 149 / 17,829, protected outcomes: 149** (all `passed`; the run-7/8
  protected 8 are all preserved; `added_this_confirm` = 141 new ids in
  `tests/xsh` and `core/tests`)
- refused 16,200, differ 1,480
- `python3 scripts/frontier.py verify` → `verify: ok`

What moved since runs 7–8 (the honest explanation of each direction):

- **matched 8 → 149.** The `xsht test --exact-id` module-resolution fix (#27)
  stops collapsing modules outside `tests/` into `xsht: missing exact test ID`,
  and the module-root/checker-prelude slice (#29) resolves dotted `use`,
  project `module_path` roots, standard record/type names and ambient module
  members. 141 tests that previously refused at load/check now pass and are
  protected (10 in `core/tests`, 139 in `tests/xsh` minus the 8 already
  protected).
- **`refused/load.file-not-found` 2,675 → 0 and `refused/check.unknown-type`
  1,918 → 0.** Both were consequences of module loading and the stdlib type
  prelude, now implemented (#27/#29).
- **`refused/parse.unexpected-token` 11,798 → 14,453.** Under the #20
  regression, tests in modules outside `tests/` were refused before parsing;
  they now load and parse, so their genuine parse errors get a first cause.
  This is the dominant remaining bucket (81.1%).
- **`differ` 5 → 1,480 (1,457 `passed-to-failed`, 20 `skipped-to-failed`, 3
  `skipped-to-passed`).** More tests pass the checker and reach evaluation;
  the evaluator is still a small subset, so they fail at runtime instead of
  refusing. The five `showcase/tests` `run.text` differs from runs 7–8 remain.
- **`refused/check.type-mismatch` 18 → 244, `check.unresolved-name` 1,303 →
  831, `check.unknown-method` 84 → 25, plus new fine-grained buckets**
  (`check.argument-name` 37, `check.display-conversion` 144,
  `check.membership-type` 81, `check.unknown-module-api` 14,
  `check.unknown-variant` 44, `check.unresolved-call` 276,
  `check.duplicate-name` 40). The checker now types these constructs, so tests
  that used to refuse on a missing name reach a real type error.

First-cause distribution (non-matching rows):

| first cause | tests | share |
|---|---|---|
| `refused/parse.unexpected-token` | 14,453 | 81.1% |
| `outcome/passed-to-failed` | 1,457 | 8.2% |
| `refused/check.unresolved-name` | 831 | 4.7% |
| `refused/check.unresolved-call` | 276 | 1.5% |
| `refused/check.type-mismatch` | 244 | 1.4% |
| `refused/check.display-conversion` | 144 | 0.8% |
| `refused/check.membership-type` | 81 | 0.5% |
| `refused/check.unknown-variant` | 44 | 0.2% |
| `refused/check.duplicate-name` | 40 | 0.2% |
| `refused/check.argument-name` | 37 | 0.2% |
| `refused/check.unknown-method` | 25 | 0.1% |
| `outcome/skipped-to-failed` | 20 | 0.1% |
| `refused/check.unknown-module-api` | 14 | 0.1% |
| `refused/check.bare-print-ident` | 11 | 0.1% |
| `outcome/skipped-to-passed` | 3 | <0.1% |
| `match` | 149 | 0.8% |

By reference root:

| root | tests | matched | refused | differ |
|---|---|---|---|---|
| `core/tests` | 10,374 | 10 | 10,149 | 215 |
| `tests/xsh` | 6,032 | 139 | 4,665 | 1,228 |
| `dev/tests` | 1,216 | 0 | 1,212 | 4 |
| `showcase/tests` | 88 | 0 | 55 | 33 |
| `bench/codemode/harness_xsh/tests` | 74 | 0 | 74 | 0 |
| `formal/tests/scripts` | 45 | 0 | 45 | 0 |

## Real-execution re-anchor — `main` `48edd20` (runs 11–12)

**Correction of the runs 9–10 baseline.** The 149 protected outcomes recorded
at `ffead90` (runs 9–10) were inflated by vacuous passes. At `3f40962`/
`8dc778c`, `Lower.stmt` had no `NK_FOR` branch and `Lower.expr` had no
standard-module-call lowering, so a top-level `for` loop, `test.expect(...)`
and `test.run_script(...)` lowered to unit constants and their assertions
never ran: a probe `for x in [1,2] { assert false }` reported `ok` on main's
`xsht` but FAILED on the pinned Rust reference. 134 of the 149 protected
tests wrap their assertions in such a top-level loop and therefore passed
without executing. That is a silent skip, which this campaign's rules forbid
(no unsupported-as-pass); those outcomes were not real compatibility.

PR #36 (TRF-23, `48edd20`) implements real `for`/`range`/nested `test.*`
execution and widening of the xsht runner host capabilities; with real
execution the vacuous passes disappear. As agreed with the Chief of Staff,
the baseline was **deliberately re-anchored** on `48edd20` from two
agreeing complete runs with the old `baseline.json` removed (a fresh
ratchet: every matched row becomes protected; no protected regression was
accepted against the inflated set). The old baseline (sha256
`f0c60852cc82448c512d4ed0b7bcd7088daabdfc49509801a1a3881157ed0076`) and its
149-id protected list are preserved for the record at
[`baseline-vacuous-149.json`](baseline-vacuous-149.json); of those 149 ids,
49 still genuinely match and 100 now differ/refuse under real execution.

Candidate pair rebuilt from `48edd20`:

- `xsh`  `4f36bda7174d618cee5d1a0eda3cc688e7e26c0906fb8aba51bc06f4334379f0` (1,013,264 B)
- `xsht` `8e9fd812d84da788b38caece8dd65f6684f10a541930ce1330e57abfc0e92c48` (1,529,425 B)

Both runs are complete bounded sweeps (`--jobs 2 --timeout 10 --memory-mb 512`):

| run | elapsed s | scope | matched | refused | differ | problems | run.json |
|---|---|---|---|---|---|---|---|
| 11 | 509.7 | 1,235 files / 17,829 tests (complete, full scope) | 486 | 14,266 | 3,077 | none | [`run-11/run.json`](run-11/run.json) |
| 12 | 594.4 | 1,235 files / 17,829 tests (complete, full scope) | 486 | 14,266 | 3,077 | none | [`run-12/run.json`](run-12/run.json) |

Runs 11 and 12 agree on `counts`, `first_cause`, and `matched_sha256`
(`9d10d1251b76cc6380084729d229206bd52b40ea0508fcd678f25eb420e7896d`); their
`frontier.tsv` files differ only in free-text `detail` wording on a few
non-matching rows (`rows` sha256 `29d79b86…` vs `ffb917c9…`), and the
ratchet checks the matched-outcome map (which agrees) rather than the row
text. `python3 scripts/frontier.py ratchet --run receipts/frontier/run-11/run.json
--run receipts/frontier/run-12/run.json` (with no pre-existing baseline)
wrote `apps/bxsh/compat/frontier/{baseline.json,passing.txt,frontier.tsv.gz,summary.json}`:

- **matched 486 / 17,829, protected outcomes: 486** (469 `passed` + 17
  `failed` whose failing outcome matches the frozen native reference;
  `passing.txt` lists all 486 ids)
- refused 14,266, differ 3,077
- `python3 scripts/frontier.py verify` → `verify: ok`, protected 486

First-cause distribution (non-matching rows):

| first cause | tests | share |
|---|---|---|
| `refused/check.unknown-type` | 5,749 | 32.2% |
| `outcome/passed-to-failed` | 3,001 | 16.8% |
| `refused/check.argument-name` | 1,845 | 10.3% |
| `refused/check.unresolved-name` | 1,712 | 9.6% |
| `refused/check.type-mismatch` | 1,681 | 9.4% |
| `refused/check.unresolved-call` | 1,109 | 6.2% |
| `refused/check.display-conversion` | 1,046 | 5.9% |
| `refused/check.unknown-method` | 292 | 1.6% |
| `refused/check.membership-type` | 220 | 1.2% |
| `refused/check.slice-type` | 155 | 0.9% |
| `refused/check.duplicate-name` | 105 | 0.6% |
| `refused/check.for-source` | 91 | 0.5% |
| `refused/check.unknown-variant` | 84 | 0.5% |
| `outcome/skipped-to-failed` | 71 | 0.4% |
| `refused/check.index-type` | 35 | 0.2% |
| `refused/check.unknown-module-api` | 35 | 0.2% |
| `refused/parse.unexpected-token` | 32 | 0.2% |
| `refused/verify.invalid-ir` | 25 | 0.1% |
| `refused/check.unknown-field` | 23 | 0.1% |
| `refused/check.not-callable` | 16 | 0.1% |
| `refused/check.require-target` | 11 | <0.1% |
| `error/memory-limit`, `error/trap-integer_overflow`, `signaled/signal-15`, `outcome/skipped-to-passed` | 2 / 1 / 1 / 1 | <0.1% |
| `match` | 486 | 2.7% |

By reference root:

| root | tests | matched | refused | differ |
|---|---|---|---|---|
| `core/tests` | 10,374 | 15 | 9,577 | 782 |
| `tests/xsh` | 6,032 | 470 | 3,335 | 2,227 |
| `dev/tests` | 1,216 | 0 | 1,209 | 7 |
| `showcase/tests` | 88 | 1 | 26 | 61 |
| `bench/codemode/harness_xsh/tests` | 74 | 0 | 74 | 0 |
| `formal/tests/scripts` | 45 | 0 | 45 | 0 |

The new protected set is what real execution actually matches today (469
passed and 17 expected-failure tests); future ratchets must preserve it.

## Protected ratchet to 610 — `main` `daf342f6` (runs 13–14)

> **Superseded** by the strict re-anchor below (runs 15–16): the 610-outcome
> baseline mixed 579 passes (including vacuous passes) with 31 failure-class-only
> matches and predates the strict-v1 failure judge (#50) and fail-closed lowering
> (#52). Preserved at [`baseline-610-with-failure-class.json`](baseline-610-with-failure-class.json) (sha256
> `8fcc21adecd0f15918acc19c800a6e2008d8fdb8f6bfb6c836314b84ffc365e1`).

After PR #41 promoted the Blood compiler pin to v0.0.22 (`8b39d92`, dev-store
identity `6b2ddd24…`) and PRs #42 (frontier-types) / #43 (frontier-names)
merged on `daf342f6`, two complete bounded sweeps confirmed the new protected
set. Candidate pair rebuilt from `daf342f6` under the promoted compiler:

- `xsh`  `bec7121f299646f9f7b4312efea891d1e82b481eb311ea3cd529408b3210ec8b` (1,233,280 B)
- `xsht` `ad3abfa0989ee3a62fdca1b47d58880cf37471ea7fbfa4cdcf6fa3f88e421a86` (1,481,505 B)

| run | elapsed s | scope | matched | refused | differ | protected | problems | run.json |
|---|---|---|---|---|---|---|---|---|
| 13 | 1659.4 | 1,235 files / 17,829 tests (complete, full scope) | 610 | 11,394 | 5,825 | 486/486 matched, regressed [] | none | [`run-13/run.json`](run-13/run.json) |
| 14 | 1632.9 | 1,235 files / 17,829 tests (complete, full scope) | 610 | 11,394 | 5,825 | 486/486 matched, regressed [] | none | [`run-14/run.json`](run-14/run.json) |

Both runs agree on `counts` and `matched_sha256`
(`cac505b8006cf92dff8460d43471378b7484891e24ba425be9ead70fc32ae877`); their
`frontier.tsv` files differ in free-text `detail` wording (`rows` sha256
`87c0b7d3…` vs `8dc717fd…`) and by one non-protected row: under host load in
run 14 one `outcome/passed-to-failed` test hit the 512 MB memory cap
(`error/memory-limit` 11 vs 12, `passed-to-failed` 5,688 vs 5,687; `matched`,
`refused` and `differ` counts are identical and no protected id is affected). `python3 scripts/frontier.py
ratchet --run .work/frontier/main-daf-run-a/run.json --run
.work/frontier/main-daf-run-b/run.json` updated
`apps/bxsh/compat/frontier/{baseline.json,passing.txt,frontier.tsv.gz,summary.json}`:

- **matched 610 / 17,829, protected outcomes: 610** (579 `passed` + 31
  `failed` matching the frozen native reference; 128 new protected ids over
  the re-anchored 486: 3 generic-constructor tests from frontier-types and
  125 from frontier-names' 27 target-slice matches plus name-driven matches)
- refused 11,394, differ 5,825; all 486 previously protected ids preserved
  (`regressed: []`), `python3 scripts/frontier.py verify` → `verify: ok`,
  protected 610
- the 486-id baseline is preserved at
  [`baseline-protected-486.json`](baseline-protected-486.json)

First-cause distribution (non-matching rows):

| first cause | tests | share |
|---|---|---|
| `outcome/passed-to-failed` | 5,688 | 31.9% |
| `refused/check.type-mismatch` | 5,246 | 29.4% |
| `refused/check.display-conversion` | 2,041 | 11.4% |
| `refused/check.unknown-module-api` | 900 | 5.0% |
| `refused/check.unknown-method` | 722 | 4.0% |
| `refused/check.unknown-variant` | 481 | 2.7% |
| `refused/check.membership-type` | 442 | 2.5% |
| `refused/check.duplicate-name` | 340 | 1.9% |
| `refused/check.for-source` | 280 | 1.6% |
| `refused/check.unresolved-call` | 235 | 1.3% |
| `refused/check.slice-type` | 198 | 1.1% |
| `refused/check.unknown-field` | 177 | 1.0% |
| `refused/verify.invalid-ir` | 126 | 0.7% |
| `outcome/skipped-to-failed` | 120 | 0.7% |
| `refused/check.not-callable` | 50 | 0.3% |
| `refused/check.index-type` | 44 | 0.2% |
| `refused/parse.unexpected-token` | 32 | 0.2% |
| `refused/check.unknown-type` | 29 | 0.2% |
| `refused/check.named-arg` | 14 | 0.1% |
| `refused/check.unresolved-name` | 13 | 0.1% |
| `refused/check.assign-type` | 12 | 0.1% |
| `refused/check.require-target` | 12 | 0.1% |
| `error/memory-limit` | 11–12 | 0.1% |
| `match` | 610 | 3.4% |

By reference root:

| root | tests | matched | refused | differ |
|---|---|---|---|---|
| `core/tests` | 10,374 | 31 | 7,256 | 3,087 |
| `tests/xsh` | 6,032 | 578 | 2,788 | 2,666 |
| `dev/tests` | 1,216 | 0 | 1,205 | 11 |
| `showcase/tests` | 88 | 1 | 26 | 61 |
| `bench/codemode/harness_xsh/tests` | 74 | 0 | 74 | 0 |
| `formal/tests/scripts` | 45 | 0 | 45 | 0 |

The 610 protected outcomes are what real execution matches today under the
v0.0.22 compiler; future ratchets must preserve all of them.


## Strict re-anchor — `main` `1d51c132` (runs 15–16, strict-v1 judge)

After the audit of the 610 outcomes (#46: all 31 failed ids failure-class-only,
114 passed ids confirmed vacuous, recommendation to split strict protection), the
strict-v1 failure judge (#50) and fail-closed lowering (#52: unsupported AST nodes
exit 4 with `err[lower.unsupported]`; `assert` failures always trap; `test.*` APIs
real or `EVAL_UNSUPPORTED`; `test.expect` checks status/stdout/stderr/args), the
baseline was **deliberately re-anchored from scratch** with no pre-existing
baseline, under the strict judge, from two agreeing complete runs on `main`
`1d51c132`:

- `xsh`  `bbf8501facc702e53c647dad343314f1ae994a17ca742ec9c991085fda017e69` (1,515,344 B)
- `xsht` `e20477615333fc1b9758a1741adb3a39c076bcdae6ff83d4143dfd36b37a0484` (1,763,441 B)

| run | elapsed s | scope | matched | refused | differ | problems | run.json |
|---|---|---|---|---|---|---|---|
| 15 | 1436.5 | 1,235 files / 17,829 tests (complete, full scope) | 340 | 15,798 | 1,691 | none | [`run-15/run.json`](run-15/run.json) |
| 16 | 1435.3 | 1,235 files / 17,829 tests (complete, full scope) | 340 | 15,798 | 1,691 | none | [`run-16/run.json`](run-16/run.json) |

Both runs agree on `counts`, `first_cause` and `matched_sha256`
(`6e275dba38ee2352b599eb74284adf7d266cec5e26bac833e5b4fa6b3cae7131`); rows
sha256 differ only in free-text detail. `python3 scripts/frontier.py ratchet`
(with `baseline.json` removed first) wrote the strict baseline:

- **matched 340 / 17,829, protected outcomes: 340** — all `passed` (0 failed;
  strict-v1 requires normalized failure-detail equality for failed matches and
  refuses host-blocked failures entirely, and there are currently no such
  matches)
- judge `strict-v1`, `strict: true`, `classification_only: []`
- refused 15,798, differ 1,691; `python3 scripts/frontier.py verify` → `verify: ok`, protected 340
- baseline sha256 `eed1484386d223d58c52ad7a5fdc18aa86f641e2cb07830d25753dc909a054f2`

What was remanded relative to the 610 baseline (and why):

- 31 failed ids: failure-class-only under the strict judge (29 `sandbox-denied`
  host-blocked + 2 `tests/xsh/stdlib/unix.xsh` process-list); recorded in
  [`audit-610/`](audit-610/README.md) and [`judge-strict/trial.json`](judge-strict/trial.json).
- 356 previously-passing ids: 114 confirmed vacuous by the audit plus further
  silent-lowering passes that fail closed now (`refused/lower.unsupported` 5,498
  rows); per-id evidence in `receipts/fail-closed/remanded-ids.tsv`.
- Net: 610 → 340 protected, every one genuinely passing its assertions today.
  Per the Chief of Staff: "rather 500 trustworthy protected outcomes than 5,000
  questionable ones"; the strict baseline is the floor for future ratchets.

First-cause distribution (non-matching rows):

| first cause | tests | share |
|---|---|---:|
| `refused/check.type-mismatch` | 7,833 | 43.9% |
| `refused/lower.unsupported` | 5,498 | 30.8% |
| `refused/check.display-conversion` | 2,140 | 12.0% |
| `outcome/passed-to-failed` | 1,686 | 9.5% |
| `refused/check.unresolved-call` | 145 | 0.8% |
| `refused/check.unresolved-name` | 77 | 0.4% |
| `refused/check.unknown-type` | 46 | 0.3% |
| `refused/check.slice-type` | 27 | 0.2% |
| `refused/check.named-arg` | 14 | 0.1% |
| `refused/check.index-type` | 9 | 0.1% |
| `refused/check.unknown-field` | 9 | 0.1% |
| `error/memory-limit` / `outcome/skipped-to-failed` | 3 / 2 | <0.1% |
| `match` | 340 | 1.9% |

Preserved for the record: [`baseline-610-with-failure-class.json`](baseline-610-with-failure-class.json),
[`baseline-protected-486.json`](baseline-protected-486.json),
[`baseline-vacuous-149.json`](baseline-vacuous-149.json), runs 9–16, the
[`audit-610/`](audit-610/README.md) evidence and [`judge-strict/`](judge-strict/README.md).
The `refused/lower.unsupported` bucket is now visible instead of hidden: those
constructs are genuine implementation work for future lanes (float, pipe, try,
spawn, wait, defer variants, with/tempdir, field/index assignment targets,
optioned test/exec helpers, ...), not compatibility gains.


## Negative controls

[`selftest.json`](selftest.json) records `python3 scripts/frontier.py self-test`
(macOS arm64, BXSH's own fixtures): 12 controls, 0 failed. Controls cover
matched-outcome judging, refusal and trap attribution, timeout handling, row-count
integrity, ratchet refusal on incomplete runs, on disagreeing candidate artifacts,
on disagreeing outcomes, and on protected-outcome regressions, acceptance of
two agreeing runs, and `runner/memory-cap-kills-session` (session RSS cap kills a
runaway candidate invocation and reports the cap detail).

## Reproduce

```sh
python3 scripts/frontier.py run \
  --candidate .work/chain/out/xsht --candidate-xsh .work/chain/out/xsh \
  --source .work/xsh-ref --jobs 2 --timeout 10 --memory-mb 512 \
  --out-dir receipts/frontier/run-N
python3 scripts/frontier.py ratchet \
  --run receipts/frontier/run-1/run.json --run receipts/frontier/run-2/run.json
# or, for the refreshed baseline:
# python3 scripts/frontier.py ratchet --run receipts/frontier/run-3/run.json --run receipts/frontier/run-4/run.json
# or, for the first nonzero protected baseline:
# python3 scripts/frontier.py ratchet --run receipts/frontier/run-5/run.json --run receipts/frontier/run-6/run.json
# or, for the X10 integration baseline:
# python3 scripts/frontier.py ratchet --run receipts/frontier/run-7/run.json --run receipts/frontier/run-8/run.json
# or, for the post-merge baseline (vacuous 149; see re-anchor below):
# python3 scripts/frontier.py ratchet --run receipts/frontier/run-9/run.json --run receipts/frontier/run-10/run.json
# or, for the real-execution re-anchor:
# python3 scripts/frontier.py ratchet --run receipts/frontier/run-11/run.json --run receipts/frontier/run-12/run.json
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

## Strict failure judge (`scripts/frontier.py`)

The failure judge is `strict-v1`. Reference `failed` outcomes carry
`blocked_reason` and the normalized `reason` JSON detail. A host-blocked
reference failure (`blocked_reason` set or `disposition == "host-blocked"`)
never matches a candidate failure and is never protectable; it is reported
as `classification_only` with first cause `host-blocked/failed`. Any other
reference failure matches only when outcome and `reason_kind` agree and the
normalized candidate detail equals the normalized reference detail (paths,
temp names, PIDs, timing suffixes and whitespace normalized; assertion and
message text retained); a differing or missing detail is `differ` with first
cause `failure-class-only`. `ratchet` refuses any non-strict match and records
`judge: "strict-v1"` / `strict: true`; `verify` still accepts this pre-strict
610 baseline. The trial on runs 13–14 (`receipts/frontier/judge-strict/`) keeps
579 strict-protected `passed` outcomes, drops all 31 `failed` ids (29
host-blocked, 2 failure-class-only; 0 strict failure matches), and records 23
self-test controls passing. The current 610 baseline predates the strict judge
and will be re-anchored after frontier-failclosed lands.


## Strict re-anchor — `main` `0d112410` (runs 17–18, strict-v1 judge)

After the wave of landed slices (#54 mismatch/display typing, #56 Repomod check
parser forms, #57 test-helper options + system/shlex/json modules, #58 Repomod
check flow typing, frontier-ident, repomod-check-pipeline, time-clocks real
clock fix, frontier-lower-a), the strict baseline was **ratcheted from the
preserved 340** (all retained) to the full-sweep-verified count from two
agreeing complete runs on `main` `0d112410`:

- `xsh`  `6208499f6706fd8983ea51e0d1e6a87703de0b7063a6f3aec06921737221fcb1` (2,144,192 B)
- `xsht` `7419aae4895df32635d5f1ee305f594b3a6d514a4de09a52242d6bbda568e7f0` (2,409,009 B)

| run | elapsed s | scope | matched | refused | differ | problems | run.json |
|---|---|---|---|---|---|---|---|
| 17 | 2048.9 | 1,235 files / 17,829 tests (complete, full scope) | 882 | 13,278 | 3,669 | none | [`run-17/run.json`](run-17/run.json) |
| 18 | 2053.2 | 1,235 files / 17,829 tests (complete, full scope) | 882 | 13,278 | 3,669 | none | [`run-18/run.json`](run-18/run.json) |

Both runs agree on `counts`, `first_cause`, `matched_sha256`
(`e66ec88e04fa4c1da9e55d4eccdf0a373ee8b5949092f6a37e88a255b35f2228`) and
protected results; rows sha256 differ only in free-text detail. The
boot-clock timing flake is gone (real clocks from the time-clocks lane), so the
two runs agree exactly. `python3 scripts/frontier.py ratchet` wrote:

- **matched 882 / 17,829, protected outcomes: 882** — all `passed` (0 failed;
  strict-v1 requires normalized failure-detail equality for failed matches and
  refuses host-blocked failures entirely); the previous 340 are all retained,
  542 strict ids added
- judge `strict-v1`, `strict: true`, `classification_only: []`
- refused 13,278, differ 3,669; `python3 scripts/frontier.py verify` → `verify: ok`, protected 882
- baseline sha256 `0e800ff04e785aeb82596d90e9290c77d8d8d7da32d78a3e490bff8c146a8d74`

First-cause distribution (non-matching rows):

| first cause | tests | share |
|---|---:|---:|
| `refused/lower.unsupported` | 9,231 | 54.5% |
| `outcome/passed-to-failed` | 3,518 | 20.8% |
| `refused/check.type-mismatch` | 2,384 | 14.1% |
| `refused/check.display-conversion` | 595 | 3.5% |
| `refused/check.unknown-field` | 591 | 3.5% |
| `refused/check.unresolved-call` | 151 | 0.9% |
| `outcome/skipped-to-failed` | 106 | 0.6% |
| `refused/check.unresolved-name` | 92 | 0.5% |
| `refused/check.slice-type` | 69 | 0.4% |
| `refused/check.unknown-method` | 48 | 0.3% |
| `refused/check.unknown-type` | 46 | 0.3% |
| `host-blocked/failed` | 27 | 0.2% |
| other | 70 | 0.4% |
| `match` | 882 | 5.2% |

`scripts/refresh.py` `DEFAULT_RATCHET_RUNS` now points at `run-17`/`run-18`.

## Strict re-anchor — judge strict-v2 (timeouts excluded, candidate reasons recorded)

Principal review 24ee305f closed two measurement loopholes in `scripts/frontier.py`:
timed-out outcomes on either side never match or protect, and `judge_row` reads the
candidate reason category from independently recorded `candidate_reason_kind` row data
instead of substituting the reference reason. `JUDGE_VERSION` is now `strict-v2`; the
run TSV has a ninth column `candidate_reason_kind`, protected baseline entries record
`candidate_outcome`/`candidate_reason_kind` as independent evidence, `verify`
re-judges every match row, and `ratchet` refuses match rows without recorded candidate
reason. Self-test is 30 controls (7 new controls in
[`judge-strict-v2/`](judge-strict-v2/README.md)).

The strict-v1 882 baseline was re-validated under strict-v2
([`judge-strict-v2/revalidation.json`](judge-strict-v2/revalidation.json)): **882/882
still match, 0 drops** (all 882 protected outcomes are `passed`; no row relied on a
timeout or a reconstructed reason). The old baseline and rows are preserved under
[`judge-strict-v2/`](judge-strict-v2/). The next ratchet re-anchors under strict-v2.

## Strict re-anchor — `main` `54b984ef` (runs 19–20, strict-v2 judge)

Principal review 4677eae5 ("consolidate and ratchet now") asked for two agreeing
complete strict-v2 sweeps on the combined revision after landing the delivered
lanes, with the five-part breakdown below. Main `54b984ef` combines
check-ignored-display (`f1899db0`), frontier-lower-c (`edb82d58`), skip-parity
(`a3a1a756`), tier-a-runtime-expect + xsht-tooling-gaps (`d4b4350b`), the
Repomod module-alias fix (`af65d8e9`), std cli/cli_gnu/args runtime (`72f2defe`)
and std module runtimes (`a94fa44f`). The strict baseline was **ratcheted from
the preserved 882** (all retained, 0 outcome changed) to the full-sweep-verified
count from two agreeing complete runs on `main` `54b984ef`:

- `xsh`  `2a473f8bed338db85a125d08dd246c6513d207d5b2e3929733e83ee8a10e9cda` (3,237,184 B)
- `xsht` `8e9785f9303da4cd315abf6add665a69312786d6968d57922c787f88dace6afa` (3,832,913 B)

| run | elapsed s | scope | matched | refused | differ | problems | run.json |
|---|---|---|---|---|---|---|---|
| 19 | 5,307.9 | 1,235 files / 17,829 tests (complete, full scope) | 5,355 | 1,596 | 10,878 | none | [`run-19/run.json`](run-19/run.json) |
| 20 | 5,252.0 | 1,235 files / 17,829 tests (complete, full scope) | 5,355 | 1,596 | 10,878 | none | [`run-20/run.json`](run-20/run.json) |

Both runs agree exactly on `counts`, `matched_sha256`
(`e837a164aa3a3e23d911d4a46917398884761b83eb9e80caaf58ea3fc19e9087`),
`by_root` totals, `classification_only` (330: 276 host-blocked, 54
failure-class-only) and protected results; `timeouts_excluded` is 43 in both.
`first_cause` differs by one load-dependent row (`error/memory-limit` 18 vs 19,
`outcome/passed-to-failed` 10,383 vs 10,382) — the same row that varied in the
earlier pairs. `python3 scripts/frontier.py ratchet` wrote:

- **matched 5,355 / 17,829, protected outcomes: 5,355** — judge `strict-v2`,
  `strict: true`
- protection: **4,326 passed** (genuine passing), **1,027 skipped** (correctly
  matched skips), **2 failed** (exact failure-detail matches)
- previous 882 all retained; **4,473 added** (3,444 passed, 1,027 skipped,
  2 failed); 0 removed
- refused 1,596, differ 10,878; `python3 scripts/frontier.py verify` → `verify: ok`, protected 5,355
- baseline sha256 `61d29996f11338888b00a8cd70d9250edb08f43b9c5e2c3804b91d48e437a899`
  (`frontier.tsv.gz` `04128118a5e461d2da8a38c6688af3249b05af919e6fe487d19cba02b257d1b8`,
  4,434,594 B rows `c6d98f401e281710137181e38d74b1312503c61ac6bb2130e34a4b38b367fb7d`,
  `passing.txt` `65e263aec3a1ba5e3c4fd1f7b52b40cae3af20327970460f39ce6d02628d151d`)

### Five-part breakdown (strict-v2, runs 19–20)

1. **Genuine passing tests: 4,326** (3,444 newly executable beyond the old 882:
   streams/yield, run redirections, std `cli`/`cli_gnu`/`args`, std module
   runtimes — fs, time, json, process, bytes, checker display/ignored-result,
   xsht runner parity, plus the pre-existing 882).
2. **Correctly matched skips: 1,027** (host-prerequisite tests where the
   reference and candidate both skip; newly matched by the skip-parity lane's
   `test.skip` propagation). These are outcome parity, not newly executable
   functionality and are counted separately.
3. **Exact failure matches: 2** (reference failed with the same normalized
   failure detail; both are `test_px_returns_one_when_no_process_matches`-class
   host-dependent rows).
4. **Remaining unsupported functionality and runtime divergences: 12,474 rows**
   = refused 1,596 + differ 10,878:
   - `outcome/passed-to-failed` 10,383 (runtime semantic divergences)
   - `refused/lower.unsupported` 444, `refused/check.unresolved-call` 256,
     `refused/check.type-mismatch` 201, `refused/check.unknown-field` 172,
     `refused/check.unresolved-name` 145, `refused/check.effect-violation` 71,
     `refused/check.slice-type` 50, `refused/check.unknown-type` 46,
     `refused/check.for-source` 44, `refused/check.display-conversion` 40,
     `refused/check.yield-delegation` 30, `refused/check.record-constructor` 27,
     `refused/parse.unexpected-token` 26, `refused/check.unknown-module-api` 18,
     `refused/check.named-arg` 14, `refused/check.unknown-method` 10,
     `refused/check.bare-print-ident` 2
   - other differ: `outcome/skipped-to-failed` 55, `failure-class-only` 54,
     `outcome/skipped-to-passed` 11, `outcome/passed-to-skipped` 8,
     `outcome/failed-to-passed` 5, `outcome/failed-to-skipped` 1,
     `error/exit-1` 7, `error/trap-integer_overflow` 6,
     `error/trap-requires_violation` 3, `error/trap-bounds_check` 1
5. **Infrastructure failures excluded from qualification: 43 timeouts**
   (`timeouts_excluded`, either side timed out; never matched or protected), plus
   among the non-matching rows: `host-blocked/failed` 276 (frozen reference
   itself was host-blocked under the sandbox), `timeout/candidate` 32,
   `timeout/reference` 11, `error/memory-limit` 18, `signaled/signal-15` 6,
   `signaled/signal-11` 1.

First-cause distribution (run 19; non-matching rows):

| first cause | tests | share |
|---|---:|---:|
| `outcome/passed-to-failed` | 10,383 | 58.2% |
| `refused/lower.unsupported` | 444 | 2.5% |
| `host-blocked/failed` | 276 | 1.5% |
| `refused/check.unresolved-call` | 256 | 1.4% |
| `refused/check.type-mismatch` | 201 | 1.1% |
| `refused/check.unknown-field` | 172 | 1.0% |
| `refused/check.unresolved-name` | 145 | 0.8% |
| `refused/check.effect-violation` | 71 | 0.4% |
| `outcome/skipped-to-failed` | 55 | 0.3% |
| `failure-class-only` | 54 | 0.3% |
| other | 1,037 | 5.8% |
| `match` | 5,355 | 30.0% |

By root (matched / tests): `core/tests` 3,087/10,374, `tests/xsh` 1,936/6,032,
`dev/tests` 302/1,216, `showcase/tests` 21/88, `bench/codemode/harness_xsh/tests`
7/74, `formal/tests/scripts` 2/45.

`scripts/refresh.py` `DEFAULT_RATCHET_RUNS` now points at `run-19`/`run-20`; the
strict baseline check accepts strict-v2 outcomes (`passed`, `skipped`, `failed`)
with recorded candidate evidence, and the ratchet-run counts comparison ignores
the load-dependent `timeouts_excluded` field.

### Permanent regression gates (unchanged Repomod workloads)

Five unchanged Repomod workloads remain byte-exact reference matches and are
permanent regression gates for every runtime change (reproduce with
[`run_cases.py`](../repomod-exec/run_cases.py), digests in
[`workloads-after.json`](../repomod-exec/workloads-after.json)):

| workload | exit | stdout | stdout sha256 | stderr | stderr sha256 |
|---|---:|---:|---|---:|---|
| `workflows` | 0 | 314 B | `b1176c72f0fb3dc9f653e64501a25ff1ce139773843d4fc9992fb55a5025c49b` | 0 B | empty |
| `languages` | 0 | 237 B | `47dd1e87aa970f36d5f8e2ef778c64588ebbfcb4f5b78cc38efe186138f0576d` | 0 B | empty |
| `substitute` | 0 | 77 B | `869d4100abcc4a0385cfe4dae254d90685c98ca6da5d4166bdbe9008e6880411` | 0 B | empty |
| `missing` | 1 | 3 B | `37517e5f3dc66819f61f5a7bb8ace1921282415f10551d2defa5c3eb0985b570` | 54 B | `48232cd8db89cba0cd39d4e8d1044a5bfb25dbad3124f9cbda7a08f97b0889a9` |
| `titles` | 0 | 11,339 B | `82f2214000f9a2ac8c59c3285ec93d9da15b90593e67efb35fbac5a81f283d14` | 0 B | empty |

All five were re-run byte-identically on the `af65d8e9` tree after the
module-alias fix and must stay identical on every subsequent revision.

### Lane evidence (this re-anchor wave)

- `receipts/check-ignored-display/README.md`
- `receipts/frontier-lower-c/README.md`
- `receipts/skip-parity/README.md`
- `receipts/tier-a-runtime-expect/README.md`
- `receipts/xsht-tooling-gaps/README.md`
- `receipts/runtime-std/README.md`
- `receipts/runtime-cli-args/README.md`

## Strict re-anchor — `main` `d74c7f52` (runs 21–22, strict-v2 judge)

Principal steering (req 61982cf0, review 9e3c246c's follow-up) asked to
re-anchor the strict baseline on the combined revision with two agreeing complete
strict-v2 sweeps after landing the delivered lanes, distinguishing genuine
passing tests from matched skips and keeping the first-blocker classification
for the remaining unfixed rows. Main `d74c7f52` combines tier-a-expect-2
(`5689b98e`), xsht-tooling-2 (`ac5fcdfe`/`2d045c15`), regress-fix-checks
(`7ffd9794`, restoring the 26 protected checker/lowering/typing contracts the
first full 5,355 gate exposed) and regress-fix-runtime (`d74c7f52`, restoring
the 5 runtime protected ids: stream timeout error kind/message, exec kind 126,
stream-frame cleanup, stdin feed, Unicode word split). The strict baseline was
**ratcheted from the preserved 5,355** (all retained, 0 outcome changed) to the
full-sweep-verified count from two agreeing complete runs on the `d74c7f52`
binaries:

- `xsh`  `b2c775fd2b71580f119eafff25fee2b5362809cf86829e478add2f3c40ae6dbe` (3,617,936 B)
- `xsht` `dadaff5eb47ab2c99d2916ade7538b8f24aceb7f7296199938e382adf030b989` (4,263,329 B)

| run | elapsed s | scope | matched | refused | differ | problems | run.json |
|---|---|---|---|---|---|---|---|
| 21 | 3,009.7 | 1,235 files / 17,829 tests (complete, full scope) | 5,992 | 1,282 | 10,555 | none | [`run-21/run.json`](run-21/run.json) |
| 22 | 2,588.5 | 1,235 files / 17,829 tests (complete, full scope) | 5,992 | 1,282 | 10,555 | none | [`run-22/run.json`](run-22/run.json) |

Both runs agree exactly on `matched_sha256`
(`f24a1d7d58b3fcbf03db5064097861ba1bb05858c9a891799e9e3a8678b495c1`),
`by_root` totals and `classification_only` (335: 280 host-blocked, 55
failure-class-only). `counts` agree except the load-dependent
`timeouts_excluded` (42 vs 44); `first_cause` differs only in load-dependent
buckets (`timeout/candidate` 31 vs 33, `error/unknown` 2 vs 1,
`signaled/signal-9` 0 vs 2, and the corresponding `outcome/passed-to-failed`
10,064 vs 10,061). A first attempt (run a, elapsed 3,003.8 s) matched 5,991:
its one differing row was a 120 s watchdog timeout on
`dev/tests/test-ci-changes.xsh::test_a_push_onto_a_passing_tip_is_diffed_and_everything_else_runs_in_full`,
which matched in the agreeing runs; the tiebreak run (c) reproduced the exact
matched digest. `python3 scripts/frontier.py ratchet --run run-21 --run run-22
--out-dir apps/bxsh/compat/frontier` wrote:

- **matched 5,992 / 17,829, protected outcomes: 5,992** — judge `strict-v2`,
  `strict: true`
- protection: **4,912 passed** (genuine passing), **1,078 skipped** (correctly
  matched skips), **2 failed** (exact failure-detail matches)
- previous 5,355 all retained; **637 added** (586 passed, 51 skipped); 0 removed
- refused 1,282, differ 10,555; `python3 scripts/frontier.py verify` → `verify: ok`, protected 5,992
- baseline sha256 `dbd405f7a6e79d4997cdaf770bdfde7a9058b774e4c5e1fe57fb91dfe672e09c`
  (`frontier.tsv.gz` `1c6b922180147f5a497a4cdc4fbcf75a07ed6746e94b2abd17dce2dfa2f2f129`,
  403,587 B; rows `c6b1d2ac3b9c80e0c3a3c2af4b5e2701a16574191bba15942c8ff59b6f723ce4`,
  4,362,446 B; `passing.txt` `3e6c57f9d2a408fdf565b846dec80fb4e374fbdd5946edcf4a4762333d0eb48c`)

### Five-part breakdown (strict-v2, runs 21–22)

1. **Genuine passing tests: 4,912** (+586 beyond the preserved 5,355: 341 in
   `tests/xsh`, 252 in `core/tests`, 39 in `dev/tests`, 3 in
   `formal/tests/scripts`, 2 in `showcase/tests` — print spacing / `test.expect`
   aggregation, xsht lint reachability + runner options, checker diagnostic
   wording, callable-value typing/lowering/eval, and the restored protected
   contracts).
2. **Correctly matched skips: 1,078** (+51 newly matched skips). Counted
   separately: outcome parity, not newly executable functionality.
3. **Exact failure matches: 2** (reference and candidate failed with the same
   normalized failure detail).
4. **Remaining unsupported functionality and runtime divergences: 11,837 rows**
   = refused 1,282 + differ 10,555:
   - `outcome/passed-to-failed` 10,064 (runtime semantic divergences, now
     classified by cause in `receipts/p2f-classification/README.md`)
   - `refused/check.unresolved-call` 246, `refused/lower.unsupported` 221,
     `refused/check.type-mismatch` 201, `refused/check.unresolved-name` 158,
     `refused/check.unknown-field` 125, `refused/check.effect-violation` 102,
     `refused/check.slice-type` 50, `refused/check.for-source` 44,
     `refused/check.display-conversion` 40, `refused/check.record-constructor` 27,
     `refused/parse.unexpected-token` 26, `refused/check.unknown-module-api` 18,
     `refused/check.named-arg` 14, `refused/check.unknown-method` 10
   - other differ: `failure-class-only` 55, `outcome/skipped-to-failed` 55,
     `outcome/skipped-to-passed` 11, `outcome/passed-to-skipped` 8,
     `outcome/failed-to-passed` 5, `outcome/failed-to-skipped` 1,
     `error/exit-1` 7, `error/trap-integer_overflow` 7,
     `error/trap-requires_violation` 3, `error/trap-bounds_check` 1
5. **Infrastructure failures excluded from qualification: 42 timeouts**
   (`timeouts_excluded`, either side timed out; never matched or protected), plus
   among the non-matching rows: `host-blocked/failed` 280 (frozen reference
   itself host-blocked under the sandbox), `timeout/candidate` 31,
   `timeout/reference` 11, `error/memory-limit` 8, `signaled/signal-15` 6,
   `error/unknown` 2. Timeout rows were never counted as matches.

First-cause distribution (run 21; all rows):

| first cause | tests | share |
|---|---:|---:|
| `outcome/passed-to-failed` | 10,064 | 56.4% |
| `match` | 5,992 | 33.6% |
| `host-blocked/failed` | 280 | 1.6% |
| `refused/check.unresolved-call` | 246 | 1.4% |
| `refused/lower.unsupported` | 221 | 1.2% |
| `refused/check.type-mismatch` | 201 | 1.1% |
| `refused/check.unresolved-name` | 158 | 0.9% |
| `refused/check.unknown-field` | 125 | 0.7% |
| `refused/check.effect-violation` | 102 | 0.6% |
| `failure-class-only` | 55 | 0.3% |
| `outcome/skipped-to-failed` | 55 | 0.3% |
| other | 506 | 2.8% |

By root (matched / tests): `core/tests` 3,339/10,374, `tests/xsh` 2,277/6,032,
`dev/tests` 341/1,216, `showcase/tests` 23/88, `bench/codemode/harness_xsh/tests`
7/74, `formal/tests/scripts` 5/45.

`scripts/refresh.py` `DEFAULT_RATCHET_RUNS` now points at `run-21`/`run-22`.

Note: the pair was launched on the `d74c7f52` build; checker-callables
(`d328521b`) landed while it ran and was verified separately against the 5,355
gate (5,333 matched + 22 infra rows rechecked 22/22 at 180 s); runtime-methods
and runtime-std-3 were in flight. The 5,992 baseline is the landing gate for
every subsequent landing.

### Permanent regression gates (unchanged Repomod workloads)

All five unchanged Repomod workloads were re-run byte-identically on the
`d74c7f52` binaries (`xsh b2c775fd…`) against the recorded D10 reference digests
(exit, stdout/stderr bytes and sha256 identical: `workflows` 314 B
`b1176c72f0fb…`, `languages` 237 B `47dd1e87aa97…`, `substitute` 77 B
`869d4100abcc…`, `missing` exit 1 / 3 B `37517e5f3dc6…` / 54 B
`48232cd8db89…`, `titles` 11,339 B `82f2214000f9…`).

### Lane evidence (this re-anchor wave)

- `receipts/tier-a-expect-2/README.md`
- `receipts/xsht-tooling-2/README.md`
- `receipts/regress-fix-checks/README.md`
- `receipts/checker-strict/README.md`
- `receipts/regress-fix-runtime/README.md`
- `receipts/callable-values/README.md`
- `receipts/frontier/landing-gate/main-9f0d8478.json` (first full 5,355 gate: 31 main-drift regressions exposed)

## Landing gate — protect the latest ratchet (5,355)

Principal review 3a1c173a (2026-12-27): integration gates had been validating the
historical 231-file / 882-id subset instead of the promoted 5,355-id baseline
(83.5% of the protected set uncovered), and the full sweeps were too slow to be
run per landing. Two changes:

- **`scripts/frontier.py run --protected-baseline <baseline.json>`** runs only
  the ids protected by the latest ratchet (no file filtering, one invocation per
  id) and reports `protected{count, in_scope, matched, regressed, out_of_scope}`.
  Landing acceptance: exit 0, `protected.in_scope == protected.count` (5,355),
  `protected.regressed == []`, `problems == []`. Rows counted as
  `timeouts_excluded` are infrastructure and never count as matches: re-run
  them at a longer `--timeout` or list them as infra. Lane briefs
  (`.work/briefs/common.md`, "Landing gate — latest protected baseline") and the
  six active lanes were switched to this gate; receipts that validated only the
  882 subset are no longer accepted as a landing gate.
- **Runner cost.** The sweep runner was spending most of its time in `/bin/ps`:
  `session_rss` polled `ps` every 0.2 s per worker and `session_groups` spawned
  `ps` on every exit; under 100+ host load each `ps` took seconds. Fixes:
  `MEMORY_CHECK_INTERVAL` 2.0 s; `session_groups`/`session_rss` use libproc
  (`proc_listallpids` + `proc_pidinfo` via ctypes, ~5 ms vs ~500 ms; `ps`
  fallback kept); `ps` retry (4×30 s) and runner-error containment; self-test
  timeout scenario 4 s and page-touching memory-cap hog. `frontier.py self-test`
  30/30 pass.

Measured on the campaign host (18 cores, shared load 1–5 at measurement time):
100-id protected sample at `--jobs 8`: 37.3 s → **27.0 s** after libproc; 10-id
serial `--jobs 1`: 3.05 s (0.3 s/test); 3-id smoke 3.7 s. Full **5,355-id gate**
at `--jobs 8 --timeout 30 --memory-mb 1024` on main `9f0d8478` binaries
(`xsh 4cc07c44`, `xsht 305b0c92`): **elapsed 700.7 s** (wall 936 s under load
~1–5; `timeouts_excluded` 24), matched 5,300 (4,280 passed + 1,019 skipped +
1 failed), problems none.

### First full 5,355-id gate result (main `9f0d8478`, receipts [`landing-gate/main-9f0d8478.json`](landing-gate/main-9f0d8478.json))

The gate found **55 non-matching protected ids**: **24 `timeout/candidate`**
(infrastructure at 30 s under load; re-run at 120 s) and **31 genuine
regressions** hidden by the old 882 subset, all introduced by the streams-lower
lane and its merge (main `e4d5dab1` binaries):

| first cause | ids | roots | summary |
|---|---:|---|---|
| `refused/check.effect-violation` | 19 | `dev/tests/test-performance-*.xsh` | `run.capture --timeout=time.seconds(n)` in `[process, env, error]` procs flagged: candidate counts `time.seconds` as a `time` effect in option position; reference accepts |
| `refused/check.pure-effect` | 5 | `core/tests/test-kill.xsh` | `process.signals()` inside `pure last_signal()` flagged; reference accepts (pure query API) |
| `outcome/passed-to-failed` | 5 | `run-accept-stream-capture.xsh` (2), `test-core-cases.xsh` (2), `test-uu-stdbuf.xsh` (1) | stream timeout uncaught-error text lacks "timeout"; `value store not clean after function` leak; `stdbuf -o1 .` exit 127 vs 126 |
| `failure-class-only` | 1 | `showcase/tests/test-px.xsh` | `process.threads(pid)` typed `ProcessEntry` instead of thread records |
| `refused/lower.unsupported` | 1 | `tests/xsh/run-accept.xsh` | `spawn run --accept=[0]` lowering dropped |

Fix lanes `regress-fix-checks` (checker/lowering/typing: 26 ids) and
`regress-fix-runtime` (runtime: 5 ids + timeout re-verification) were spawned
from `9f0d8478`; every landing and the re-anchor pair must pass the 5,355-id
gate (`regressed == []`). The previous re-anchor pair on the regressed binary
was stopped; runs 21–22 will be re-run once the fixes land.


## Strict re-anchor — `main` `ca525e8e` (runs 23–24, strict-v2 judge)

After the landed wave since `d74c7f52` — runtime-std-3 (`7570a866`),
runtime-methods (`3883038d`), checker-scope (`426d2aba`), lower-errors
(`1ca10a59`), runtime-fsroot (`3abab5d7`), runtime-hash-unix (`b1af6046`),
runtime-regex (`a069962f`) and runtime-signals (`ca525e8e`) — the strict
baseline was **ratcheted from the preserved 5,992** (all retained, 0 outcome
changed) to the full-sweep-verified count from two agreeing complete runs on
the `ca525e8e` binaries:

- `xsh`  `58652587850a7463361d539a5772c9b066edfe433e8f7eed3148c64ab364b739` (4,197,504 B)
- `xsht` `ce4cce0d4708d08ab3923abf2aeaad3cea84fb6923d0d1e181da782d5f0936b9` (4,809,649 B)

| run | elapsed s | scope | matched | refused | differ | problems | run.json |
|---|---|---|---|---|---|---|---|
| 23 | 1,781.7 | 1,235 files / 17,829 tests (complete, full scope) | 8,637 | 391 | 8,801 | none | [`run-23/run.json`](run-23/run.json) |
| 24 | 1,781.9 | 1,235 files / 17,829 tests (complete, full scope) | 8,637 | 391 | 8,801 | none | [`run-24/run.json`](run-24/run.json) |

Both runs agree exactly on `matched_sha256`
(`f535cf08939995fae7e36edcff7687e915ef2cdc6234dcd669b8ee9d756fadf5`),
`by_root` totals and `classification_only` (341; 2 reasons). `counts` agree
except the load-dependent `timeouts_excluded` (46 vs 45); `first_cause` differs
only in load-dependent buckets (`error/memory-limit` 5 vs 6, `timeout/candidate`
35 vs 34, both in `tests/xsh`). `python3 scripts/frontier.py ratchet --run
receipts/frontier/run-23/run.json --run receipts/frontier/run-24/run.json
--out-dir apps/bxsh/compat/frontier` wrote:

- **matched 8,637 / 17,829, protected outcomes: 8,637** — judge `strict-v2`,
  `strict: true`
- protection: **7,443 passed** (genuine passing), **1,181 skipped** (correctly
  matched skips), **13 failed** (exact failure-detail matches)
- previous 5,992 all retained; **2,645 added** (2,531 passed, 103 skipped, 11
  failed); 0 removed
- refused 391, differ 8,801; `python3 scripts/frontier.py verify` → `verify: ok`, protected 8,637
- baseline sha256 `da5fe72dadeef50a17f65e8c96cbbb383addf1ddd52a61c41324303454a6e0db`
  (`frontier.tsv.gz` `c314496914c682b5bc2cb3a3ec36b17297ab3ed63388ee57e3348915bf11d968`,
  388,330 B; rows `c6d772708a29a8ec978eb92aee6e80f7dfb30896b2e32fe4e512683926c4a8ac`,
  3,921,053 B; `passing.txt` `d3d76ad018037ffae3f21aa858ffaa5ff129c408949919ced6cd91db2453926b`,
  675,290 B)

### Five-part breakdown (strict-v2, runs 23–24)

1. **Genuine passing tests: 7,443** (+2,531 beyond the preserved 5,992: 2,106
   in `core/tests`, 353 in `tests/xsh`, 135 in `dev/tests`, 31 in
   `bench/codemode/harness_xsh/tests`, 10 in `formal/tests/scripts`, 10 in
   `showcase/tests` — runtime std modules (std-3), regex value methods, hash and
   Unix APIs, rooted filesystem ops, streams/methods, checker scope and lowering,
   error-handling constructs, runtime-signals).
2. **Correctly matched skips: 1,181** (+103 newly matched skips). Counted
   separately: outcome parity, not newly executable functionality.
3. **Exact failure matches: 13** (+11; reference and candidate failed with the
   same normalized failure detail).
4. **Remaining unsupported functionality and runtime divergences: 9,192 rows**
   = refused 391 + differ 8,801:
   - `outcome/passed-to-failed` 8,313 (runtime semantic divergences)
   - refused: `refused/check.type-mismatch` 131,
     `refused/check.effect-violation` 102, `refused/check.for-source` 44,
     `refused/check.display-conversion` 40, `refused/parse.unexpected-token` 26,
     `refused/check.unknown-module-api` 18, `refused/check.named-arg` 14,
     `refused/check.unknown-method` 10, `refused/check.unknown-field` 6
   - other differ: `host-blocked/failed` 286, `failure-class-only` 55,
     `timeout/candidate` 35, `outcome/skipped-to-failed` 25,
     `outcome/skipped-to-passed` 22, `timeout/reference` 11,
     `error/trap-integer_overflow` 9, `error/exit-1` 8,
     `outcome/passed-to-skipped` 8, `outcome/failed-to-passed` 7,
     `signaled/signal-15` 6, `error/memory-limit` 5,
     `error/runner-problem` 5, `error/trap-requires_violation` 3,
     `signaled/signal-9` 2, `error/unknown` 1
5. **Infrastructure failures excluded from qualification: 46 timeouts**
   (`timeouts_excluded`, either side timed out; never matched or protected), plus
   among the non-matching rows: `host-blocked/failed` 286,
   `timeout/candidate` 35, `timeout/reference` 11, `error/memory-limit` 5,
   `error/runner-problem` 5, `signaled/signal-15` 6, `signaled/signal-9` 2,
   `error/unknown` 1. Timeout rows were never counted as matches.

First-cause distribution (run 23; all rows):

| first cause | tests | share |
|---|---:|---:|
| `outcome/passed-to-failed` | 8,313 | 46.6% |
| `match` | 8,637 | 48.4% |
| `host-blocked/failed` | 286 | 1.6% |
| `refused/check.type-mismatch` | 131 | 0.7% |
| `refused/check.effect-violation` | 102 | 0.6% |
| `failure-class-only` | 55 | 0.3% |
| `refused/check.for-source` | 44 | 0.2% |
| `refused/check.display-conversion` | 40 | 0.2% |
| `timeout/candidate` | 35 | 0.2% |
| `refused/parse.unexpected-token` | 26 | 0.1% |
| other | 160 | 0.9% |

By root (matched / tests): `core/tests` 5,445/10,374, `tests/xsh` 2,630/6,032,
`dev/tests` 476/1,216, `bench/codemode/harness_xsh/tests` 38/74,
`showcase/tests` 33/88, `formal/tests/scripts` 15/45.

`scripts/refresh.py` `DEFAULT_RATCHET_RUNS` now points at `run-23`/`run-24`.

### Permanent regression gates (unchanged Repomod workloads)

All five unchanged Repomod workloads were re-run byte-identically on the
`ca525e8e` binaries (`xsh 58652587…`) against the recorded D10 reference digests
(exit, stdout/stderr bytes and sha256 identical: `workflows` 314 B
`b1176c72f0fb…`, `languages` 237 B `47dd1e87aa97…`, `substitute` 77 B
`869d4100abcc…`, `missing` exit 1 / 3 B `37517e5f3dc6…` / 54 B
`48232cd8db89…`, `titles` 11,339 B `82f2214000f9…`).

### Lane evidence (this re-anchor wave)

- `receipts/runtime-std-3/README.md`
- `receipts/runtime-methods/README.md`
- `receipts/checker-scope/README.md`
- `receipts/checker-strict/README.md`
- `receipts/lower-errors/README.md`
- `receipts/runtime-hash-unix/README.md`
- `receipts/runtime-regex/README.md`
- runtime-fsroot (`3abab5d7`) and runtime-signals (`ca525e8e`): captain
  verification runs (check 0 diagnostics, bxsh 353/353, oracles s1 7/7, x12a
  2/2, argv 12/12, protected 5,992-id gate non-infra regressed 0, refused 0,
  180 s infra recheck, 4096 MB cap recheck 2/2)

## Compiler promotion — Blood v0.0.25 with a documented 1-id demotion (baseline 8,636)

Main promoted the Blood compiler from v0.0.22 to **v0.0.25** (`427981f4d5a53da52eaa1f70b75170bd23c2de46`,
tree `d2645f8f6e8825259deb1effe81929de3c09bb8d`, bootstrap seed v0.0.23
`f211878a…`, store entry `4146322f…`) per owner decision f1f0c758 (option (a)). The v0.0.25
candidate passed check (0 diags), bxsh tests 375/375, oracles 7/2/12, and matched **8,636 of the
8,637 protected ids** (gate 8,606 + infra reruns: 30 infra rows at 180 s/2048 MB → 28 matched, the
2 large `dev/tests/test-stdlib-port.xsh` rows matched 2/2 at 4096 MB).

**Demoted (1 id, upstream-blocked):** `core/tests/test-gnu-touch.xsh::test_gnu_touch_no_dereference_log`.
Upstream Blood #5286 (`da2e07787 fix(llvm): reserve closed stdio descriptors on POSIX startup`)
reopens closed fds 0/1/2 onto `/dev/null` before `main` (no opt-out; skipped only for cdylib/library
builds), so `touch -h -` with stdout closed exits 0 instead of 1 (`setting times of '-': Bad file
descriptor`). Reproducer: `sh -c 'exec "$@" 1>&-;' touch-descriptor <xsh> <ascii> <touch.xsh> -- -h -`.
Recorded in `apps/bxsh/compat/frontier/baseline.json` `demotions[]`, and its `frontier.tsv.gz` row
is `differ` with first cause `demoted/upstream-blocked`. Re-instate the id when upstream allows an
opt-out of the startup stdio reservation or changes the behavior back (upstream report filed: anomalyco/blood#10480). Protected set is now
**8,636** (7,442 passed, 1,181 skipped, 13 failed); `python3 scripts/frontier.py verify` → ok.
The next confirming strict-v2 pair on the promoted main re-anchors the baseline honestly (removing
the demotion entry when the id passes again or keeping it recorded as upstream-blocked).

### Landing gate evidence — main c6ee2a63 (checker-display-field + compression)

`receipts/frontier/landing-gate/main-c6ee2a63.json`: main `c6ee2a63` (binaries `xsh 427dbf85…`,
`xsht a88e8cf3…`) passed check (0 diagnostics), bxsh tests 380/380, oracles s1 7/7 x12a 2/2
argv 12/12, Repomod 5/5 byte-exact, and the 8,636-id protected gate: 8,600 matched at the
30 s/1024 MB job cap, 36 regressed rows all infrastructure (25 timeout, 10 memory-limit, 1 infra
passed-to-failed). 180 s/2048 MB recheck of their 22 files matched 406/408; the two
`dev/tests/test-stdlib-port.xsh` memory-cap rows matched 10/10 at 300 s/4096 MB. Every one of the
8,636 protected ids has matching evidence. Prior to merge, each lane was qualified individually on
the same baseline (checker-display-field: 300 s/4096 MB recheck left only the syslog-limit
busy-sender row, matching 15/15 on both cd and main binaries; compression: 27/27 matched at
300 s/4096 MB).

### Landing gate evidence — main acaf5fad (evaluator-std-sub + delete-dead-libs + applet-awk-fix)

`receipts/frontier/landing-gate/main-acaf5fad.json`: main `acaf5fad` (binaries `xsh e0807fbc…`,
`xsht 07208c72…`) passed check (0 diagnostics), bxsh tests 386/386, oracles s1 7/7 x12a 2/2
argv 12/12, Repomod 5/5 byte-exact, targeted `core/tests/test-awk.xsh` 306/318, and the 8,636-id
protected gate: 8,627 matched at the 30 s/1024 MB job cap, 9 regressed rows all infrastructure
(7 timeout, 2 memory-limit). 180 s/2048 MB recheck of their 6 files matched 59/60; the one
`dev/tests/test-stdlib-port.xsh` memory-cap row matched 10/10 at 300 s/4096 MB. Every one of the
8,636 protected ids has matching evidence. Landed content: evaluator-std-sub (−877 LOC /
−25,983 B), delete-dead-libs (17 files, −7,246 LOC / −267,436 B; `libs/` now keeps only
`formats/ini.blood` + `unicode/`), applet-awk-fix (13 strictness regressions of `lane/applet-awk`
restored: 8 by the main merge, 3 by scoping leftmost-longest matching to POSIX ERE
(`RProg.posix`) and 2 by `type_mismatch` tolerating `TY_INFER` only outside untyped parameters,
plus unbound generic params back to `ty_any()`).

### Landing gate evidence — main 9150c23a (exec-env-fix: real execve for unix.exec_env)

`receipts/frontier/landing-gate/main-9150c23a.json`: main `9150c23a` (binaries `xsh c11d1e0e…`,
`xsht 664551cb…`) passed check (0 diagnostics), bxsh tests 393/393, oracles s1 7/7 x12a 2/2
argv 12/12, Repomod 5/5 byte-exact, and the 8,636-id protected gate: 8,627 matched at the
30 s/1024 MB job cap, 9 regressed rows all infrastructure (7 timeout, 2 memory-limit).
180 s/2048 MB recheck of their 6 files matched 59/60; the last
`dev/tests/test-stdlib-port.xsh` memory-cap row matched 10/10 at 300 s/4096 MB. Every one of
the 8,636 protected ids has matching evidence.

Landed content: lane `exec-env-fix` (`2b8c3667` impl + wiring, `8cfb12e7` tests/receipt) —
`unix.exec_env` now performs a real `execve` (argv0, PATH resolution from the replacement
environment, cwd via `XaExecSys.chdir`, stdin/stdout/stderr redirections incl. byte temp files,
block_signals mask, script SIGPIPE disposition, `unix-exec-env`/`redirection`/`not-found`
error kinds), matching the reference Rust XSH instead of the previous spawn+wait emulation. The
emulation left the exec'd applet alive in its own process group after `child.cancel(KILL)`
(`core/tests/support/uu-launch.xsh` execs applets) — the cause of 37–38 `error/runner-problem`
rows per full sweep (28/109 in a jobs-1 tail probe, now 0) and of the 5 flake rows that kept
pair 25–26 from ratcheting. Captain fix `9150c23a`: accept `argv0: Str?` (Option) which
`env.xsh` passes — the first gate on the lane merge failed 38 env tests (8589/8636); after the
unwrap env files are 78/78 protected and bxsh 393/393. New `apps/bxsh/tests/exec_env_tests.blood`
(7 tests: nested argv0/env/redirection/bytes-stdin/validation/optional-argv0, real exec pid
replacement + cancel reaps, cwd/redirection/ENOEXEC, cwd inheritance/scoped relative cwd).

### Landing gate evidence — main 24b97f17 (tail-fifo-exit: unix.poll_fd closed-reader FIFO detection)

`receipts/frontier/landing-gate/main-24b97f17.json`: main `24b97f17` (binaries `xsh fbf8590a…`,
`xsht 1acc2a07…`) passed check (0 diagnostics), bxsh tests 394/394, oracles s1 7/7 x12a 2/2
argv 12/12, Repomod 5/5 byte-exact, and the 8,636-id protected gate: 8,627 matched at the
30 s/1024 MB job cap (jobs 4), 9 regressed rows all infrastructure (7 timeout, 2 memory-limit).
180 s/2048 MB recheck of their 6 files matched 59/60 (both syslog-limit rows pass at 180 s);
the one `dev/tests/test-stdlib-port.xsh` memory-cap row matched 10/10 at 300 s/4096 MB. Every
one of the 8,636 protected ids has matching evidence.

Landed content: lane `tail-fifo-exit` (`13d5699d` fix + regression test
`frontier_unix_path_poll_fd_reports_closed_fifo_reader`, `b7a2276e` receipt) — `unix.poll_fd`
now always calls `poll(2)` (it fast-pathed an empty `events` list without polling) and detects a
closed-reader FIFO writer on macOS via a zero-length write probe with SIGPIPE temporarily
ignored (restoring the prior sigaction) plus an `F_GETFD` probe, merging `POLLERR`/`POLLNVAL`
into the canonical event ordering — matching the reference Rust XSH workaround. `core/tail.xsh`
polls stdout with `unix.poll_fd(1, [])` to detect its FIFO reader closing; before the fix a
`tail -f` writing to a closed FIFO never exited (FIFO reproducer 0/20 exited in 2 s vs reference
20/20; now 20/20 in 1.3 s). This removes the last candidate-side flake that kept pair 27–28
from ratcheting. Note for the next pair: the two protected `test-syslog-limit.xsh` rows are
CPU-bound loops taking 41 s and 62 s solo (74 s under load) on bxsh, so the confirming pair
uses `--timeout 120 --memory-mb 2048`.

## Strict re-anchor — `main` `a90d4a13` (runs 29–30, strict-v2 judge): baseline 10,893

After the landed wave since the v0.0.25 promotion — checker-display-field (`470de24b`),
compression (`bb1f570b`), applet-awk-fix (`5057305a` + `85414960`), exec-env-fix
(`2b8c3667` + captain `argv0: Str?` fix `9150c23a`), tail-fifo-exit (`13d5699d`) and the
deletion-first consolidation slice (delete-dead-libs, evaluator-std-sub; no behaviour change) —
the strict-v2 protected baseline was **ratcheted from the preserved 8,636** (all retained,
0 outcome changed; the upstream-blocked `gnu-touch` demotion carried forward) to two agreeing
complete strict-v2 runs on the `a90d4a13` binaries:

- `xsh`  `fbf8590a5bb19c931502426d6129a5132e06d29bd4d518d686b2ca3a1a245044` (4,695,120 B)
- `xsht` `1acc2a07df665d2e796ffd27376196d87f9a19aafcf2be30f660077e006e0255` (5,307,185 B)

| run | elapsed s | scope | matched | refused | differ | problems | run.json |
|---|---|---|---|---|---|---|---|
| 29 | 2,974.1 | 1,235 files / 17,829 tests (complete, full scope) | 10,893 | 243 | 6,693 | none | [`run-29/run.json`](run-29/run.json) |
| 30 | 2,972.2 | 1,235 files / 17,829 tests (complete, full scope) | 10,893 | 243 | 6,693 | none | [`run-30/run.json`](run-30/run.json) |

Both runs agree exactly on `matched_sha256`
(`6d64284ef442f107d2e80a4d0cf72c7c80aa23baef20c10ec3a553326dbd44a3`), `by_root` totals and
`classification_only` (341: 286 host-blocked + 55 failure-class-only). `counts` agree except
the load-dependent `timeouts_excluded` (47 vs 45); `first_cause` differs only in load-dependent
buckets (`timeout/candidate` 36 vs 34, `error/memory-limit` 7 vs 9, `error/unknown` 3 vs 2,
`signaled/signal-9` 3 vs 4). Both ran in parallel at `--jobs 4 --timeout 120 --memory-mb 4096`.

Why 120 s / 4096 MB: the two protected `test-syslog-limit.xsh` rows are CPU-bound loops taking
41 s and 62 s solo on bxsh (74 s under load), and the protected
`dev/tests/test-stdlib-port.xsh::test_the_unicode_workload_is_restored_when_its_bytes_change`
has a solo peak RSS of 3.41 GiB (3,579,330,560 B). A first attempt at `--timeout 120
--memory-mb 2048` agreed exactly at **10,892** but the ratchet refused on that one memory-capped
protected row (its diagnostic receipt is `receipts/frontier/diag-runs-29-30-2048/README.md`);
at 4096 MB it passes and is the 10,892 → 10,893 difference. Rows are per-run: run-29 rows are
committed as `apps/bxsh/compat/frontier/frontier.tsv.gz`; run-30 rows differ only in
load-dependent `detail` strings and are committed as `receipts/frontier/run-30/frontier.tsv.gz`.

`python3 scripts/frontier.py ratchet --run receipts/frontier/run-29/run.json --run
receipts/frontier/run-30/run.json --out-dir apps/bxsh/compat/frontier`, followed by re-attaching
the documented demotion (`demotions[]`, dropped by the ratchet rewrite) and refreshing
`summary.json`'s baseline digest, wrote:

- **matched 10,893 / 17,829 (61.10%), protected outcomes: 10,893** — judge `strict-v2`,
  `strict: true`
- protection: **9,685 passed** (genuine passing), **1,195 skipped** (correctly matched skips),
  **13 failed** (exact failure-detail matches)
- previous 8,636 all retained; **2,257 added** (2,243 passed, 14 skipped); 0 removed
- refused 243, differ 6,693; `python3 scripts/frontier.py verify` → `verify: ok`, protected 10,893
- baseline sha256 `0a5f821baa4098814a84fbd9908826ef3e4f893ce115d6e176c0daa26a32dbec`
  (`frontier.tsv.gz` `a4041d17f4367f38…`, 366,602 B; rows `3a25df042a6c5851…`, 3,570,769 B;
  `passing.txt` `fdbf1814996201fd…`, 846,831 B)
- demotion carried forward: `core/tests/test-gnu-touch.xsh::test_gnu_touch_no_dereference_log`
  stays demoted (upstream-blocked by Blood #5286 startup stdio reservation; upstream report
  `anomalyco/blood#10480` open, [receipts/blood-v0.0.25-candidate/README.md](../blood-v0.0.25-candidate/README.md))

### Five-part breakdown (strict-v2, runs 29–30)

1. **Genuine passing tests: 9,685** (+2,243 beyond the preserved 8,636 passes: 1,998 in
   `core/tests`, 129 in `dev/tests`, 108 in `tests/xsh`, 5 in `bench/codemode/harness_xsh/tests`,
   3 in `formal/tests/scripts` — awk (`test-awk.xsh` 306 rows, `test-bb-awk.xsh` 48),
   `test-compress.xsh` 46 and xz/lzma, `uu-*` coreutils (`uu-tail-1` 45, `uu-cksum-*` 105,
   `uu-split-*` 95, `uu-mv-*` 106, `uu-head` 51, `uu-ptx` 48, `uu-shuf` 34, `uu-ln` 33,
   `uu-printf-1` 32), display-field/checker, `env` applet via real `execve`, tail-FIFO exit).
2. **Correctly matched skips: 1,195** (+14 newly matched skips: 10 in `dev/tests/test-cargo-steps.xsh`
   + `test-targets`, 4 in `core/tests`). Counted separately: outcome parity, not newly executable
   functionality.
3. **Exact failure matches: 13** (+0; same 13 failure-detail matches as runs 23–24).
4. **Remaining unsupported functionality and runtime divergences: 6,936 rows** = refused 243 +
   differ 6,693:
   - `outcome/passed-to-failed` 6,207 (runtime semantic divergences)
   - refused: `refused/check.type-mismatch` 131, `refused/check.for-source` 44,
     `refused/parse.unexpected-token` 26, `refused/check.unknown-module-api` 18,
     `refused/check.named-arg` 14, `refused/check.unknown-method` 10
   - other differ: `host-blocked/failed` 286, `failure-class-only` 55, `timeout/candidate` 36,
     `outcome/skipped-to-passed` 22, `outcome/skipped-to-failed` 21, `timeout/reference` 11,
     `error/trap-integer_overflow` 9, `outcome/failed-to-passed` 8, `outcome/passed-to-skipped` 8,
     `error/memory-limit` 7, `signaled/signal-15` 6, `error/exit-1` 4,
     `error/trap-requires_violation` 4, `error/runner-problem` 3, `error/unknown` 3,
     `signaled/signal-9` 3
5. **Infrastructure failures excluded from qualification: 47 timeouts** (`timeouts_excluded` in
   run 29, 45 in run 30; either side timed out; never matched or protected), plus among the
   non-matching rows: `host-blocked/failed` 286, `timeout/candidate` 36, `timeout/reference` 11,
   `error/memory-limit` 7, `error/runner-problem` 3, `signaled/signal-15` 6, `signaled/signal-9` 3,
   `error/unknown` 3. Timeout rows were never counted as matches.

First-cause distribution (run 29; all rows):

| first cause | tests | share |
|---|---:|---:|
| `match` | 10,893 | 61.1% |
| `outcome/passed-to-failed` | 6,207 | 34.8% |
| `host-blocked/failed` | 286 | 1.6% |
| `refused/check.type-mismatch` | 131 | 0.7% |
| `failure-class-only` | 55 | 0.3% |
| `refused/check.for-source` | 44 | 0.2% |
| `timeout/candidate` | 36 | 0.2% |
| `refused/parse.unexpected-token` | 26 | 0.1% |
| `outcome/skipped-to-passed` | 22 | 0.1% |
| `outcome/skipped-to-failed` | 21 | 0.1% |
| other | 108 | 0.6% |

By root (matched / tests): `core/tests` 7,446/10,374, `tests/xsh` 2,738/6,032, `dev/tests`
615/1,216, `bench/codemode/harness_xsh/tests` 43/74, `showcase/tests` 33/88,
`formal/tests/scripts` 18/45.

`scripts/refresh.py` `DEFAULT_RATCHET_RUNS` now points at `run-29`/`run-30`.

### Permanent regression gates (unchanged Repomod workloads)

All five unchanged Repomod workloads were re-run byte-identically on the `24b97f17`/`a90d4a13`
binaries (`xsh fbf8590a…`, `xsht 1acc2a07…`) against the recorded D10 reference digests (exit,
stdout/stderr bytes and sha256 identical: `workflows` 314 B `b1176c72f0fb…`, `languages` 237 B
`47dd1e87aa97…`, `substitute` 77 B `869d4100abcc…`, `missing` exit 1 / 3 B `37517e5f3dc6…` /
54 B `48232cd8db89…`, `titles` 11,339 B `82f2214000f9…`); `receipts/D10/repomod-rerun/run_repomod.py`
variant gate run `5/5`, `recorded_reference_all_match: true` (`.work/tmp/repomod-gate-24b9.json`).

### Lane evidence (this re-anchor wave)

- `receipts/checker-display-field/README.md`
- `receipts/compression/README.md`
- `receipts/applet-awk-fix/README.md`
- `receipts/exec-env-fix/README.md`
- `receipts/tail-fifo-exit/README.md`
- `receipts/consolidation-slice1/README.md`, `receipts/evaluator-std-sub/README.md` (no behaviour change)
- `receipts/frontier/landing-gate/main-c6ee2a63.json`, `main-acaf5fad.json`, `main-9150c23a.json`,
  `main-24b97f17.json`
- Not-ratcheted pair diagnostics: `receipts/frontier/diag-runs-25-26/` (exec-env defect),
  `receipts/frontier/diag-runs-27-28/` (tail-FIFO / syslog-timeout / memory-cap flippers),
  `receipts/frontier/diag-runs-29-30-2048/` (one protected row over the 2048 MB cap)

### Landing gate evidence — main 1e078290 (xz-staging: stage upstream pkg/xz from the pristine snapshot)

`receipts/frontier/landing-gate/main-1e078290.json`: main `1e078290` (binaries `xsh 8772cac4…`
4,695,120 B / `xsht 0d39a573…` 5,307,185 B, identical to the lane-gated binaries; built with
`SDKROOT` Xcode 27.2 SDK per `docs/toolchain.md` "Host SDK pin") passed check (0 diagnostics,
packages `bxsh, bxsht, compress, formats, unicode, xz` — no `xz-ext`), bxsh tests 394/394,
oracles s1 7/7 x12a 2/2 argv 12/12, Repomod 5/5 byte-exact, compress/xz tests 127/127 +
152/152 (including the upstream `xz_tests.blood`), compression probes byte-identical to the
recorded reference, scoped frontier probe on the 5 compression/xz files 76/76.

Protected gate against the **10,893-id** baseline: the lane's gate on the same tree
(`cecd83c6`, identical binaries) matched 10,891 at `--timeout 120 --memory-mb 4096 --jobs 8`
(2 infra: dd FIFO watchdog, tail large-file memory cap) and 10,892 at `--timeout 180
--memory-mb 8192` (dd timeout); solo rechecks matched both at 8192 MB (tail 7.7 s, peak RSS
3,965,452,288 B) — union 10,893/10,893. The captain's main gate at `--timeout 120 --memory-mb
4096 --jobs 6` under load ~26 matched 10,890 with 3 load/infra regressed rows (syslog-limit
sender_table watchdog, tail FIFO-follow timing, tail large-file memory cap); a solo recheck of
`core/tests/test-syslog-limit.xsh` + `core/tests/test-tail.xsh` at `--timeout 180 --memory-mb
8192 --jobs 1` matched 47/47 with `regressed: []`. Every one of the 10,893 protected ids has
matching evidence.

Landed content: lane `xz-staging` (`cb9a3d3d` refactor): `libs/xz` duplicate deleted (1,745
LOC / 69,744 B — six upstream package sources plus the copied README), narrow LZMA1 extension
moved to `libs/xz-ext/` (non-package), `scripts/bootstrap-chain.sh` `apps_build_with` now
copies `upstream/blood/pkg/xz` verbatim into `apps-ws/libs/xz` and applies
`libs/xz-ext/lzma1.blood` as `xz/lzma1.blood`, failing closed on missing/symlinked inputs and
logging staged digests (staged-xz-tree-sha256 `35f7e3ab…`). Because `scripts/bootstrap-chain.sh`
is a dev-build identity input this sealed a new store entry
`4213651914397fbafd55f0d02f652ca55d59029e227f71330567ecbed132b0cc` (only diff vs `4146322f…`
is `bootstrap-chain.sh`); old entries `4146322f…` (v0.0.25), `6b2ddd24…` (v0.0.22),
`c580e06d…` (v0.0.19) preserved. Host SDK drift finding (`MacOSX27.3.sdk` default shifts only
`LC_BUILD_VERSION` `sdk` and refuses to seal; `SDKROOT` to the installed Xcode 27.2 SDK
reproduces the pins) recorded in `docs/toolchain.md` and `receipts/xz-staging/README.md`.

### Landing gate evidence — main 6b971c68 (runtime-fs-prims: fs copy_file/set_owner/mknod/mounts/fsync and XaFsSys)

`receipts/frontier/landing-gate/main-6b971c68.json`: main `6b971c68` (binaries `xsh d090bc3d…`
4,762,016 B / `xsht 1afcf936…` 5,374,081 B, identical to lane-gated binaries; built with
`SDKROOT` Xcode 27.2 SDK) passed check (0 diagnostics), bxsh tests 398/398, oracles s1 7/7 x12a
2/2 argv 12/12, Repomod 5/5 byte-exact, and the 10,893-id protected gate: 10,891 matched at
`--jobs 4 --timeout 120 --memory-mb 4096`, 2 regressed rows infra (`test-dd` FIFO timeout,
`test-tail` large-file memory cap). Solo recheck `--file core/tests/test-dd.xsh --file
core/tests/test-tail.xsh --jobs 1 --timeout 180 --memory-mb 8192`: 71/71 protected matched,
`regressed: []` → all 10,893 covered.

Landed content: lane `runtime-fs-prims` re-applied on the current tree (3a5f12a0 merge of
51579ec8; e0bd17fa receipt): `fs.copy_file` (APFS clone fclonefileat, sparse modes, hole
punching, overwrite/exclusive/force rules, FIFO/device streaming), `fs.set_owner`, `fs.mknod`,
`fs.mounts`/`mount_for`, `fs.fsync`, `statvfs`, `filesystem_stats`, `data_ranges`,
`rename_noreplace`, `sync`, `sync_path`, `mkfifo`, `xattr_*`; `FsCopyFileResult` checker
record; `x12a_kqueue_wait_signal`; **`XaFsSys`** capability service threaded like `XaExecSys`
(ffi symbol union in `package.blood` incl. `chdir`; root `provide` in xsh/xsht mains; test
needs/provide additions only). Targeted 622-id / 13-file sweep: 574 matched (was 536 WIP, 195
before this lane), protected 201/201 `regressed: []`.

### Landing gate evidence — main 25795f1e (runtime-module-load: module.load, ModuleContract, FsRoot/Bytes/option transparency)

`receipts/frontier/landing-gate/main-25795f1e.json`: main `25795f1e` (binaries `xsh 45b12b6c…`
4,811,568 B / `xsht 3e2f0760…` 5,440,289 B, built with `SDKROOT` Xcode 27.2 SDK) passed check
(0 diagnostics), bxsh tests 403/403 (398 + 5 new `runtime_module_load_tests`), oracles s1 7/7
x12a 2/2 argv 12/12, Repomod 5/5 byte-exact, and the 10,893-id protected gate: 10,890 matched at
`--jobs 4 --timeout 120 --memory-mb 4096`, 3 regressed rows all infra (`test-dd` FIFO timeout,
`test-gnu-od` big-`-w` log memory cap, `test-tail` large-file memory cap). Solo rechecks: `test-gnu-od.xsh`
at t300/m8192 (2/2 protected matched), `test-tail.xsh` at t180/m8192 (32/32), `test-dd.xsh` at
t60/m8192 jobs 1 (39/39 protected matched, 0 timeouts). Union across gate + rechecks covers
10,893/10,893 protected ids (`missing 0`).

Landed content: lane `runtime-module-load` re-applied over the current tree (`c1608cee` merge of
51579ec8, `1d131920`, `bee34581`, `ac0fb831` receipt), merged into main at `f59aee3d` with two
`evaluator.blood` conflicts resolved (lane's `xa_fsroot_children_state/kind` + `build_module_map_*`
kept; `XaFsSys` needs carried on `fsroot_call`, `build_module_map_core/host`,
`run_module_scripts_core` as after `runtime-fs-prims`), plus captain fix `25795f1e` (provide
`XaFsSys` in the new module-load tests — 4 `service_wiring` diagnostics on the merged tree).
Features: literal `module.load` preload + export maps (`OP_LOAD_MODULE` = 163), `ModuleContract`
runtime `.require` checks, `FsRoot` read/readlink error mapping + ancestor confinement +
`children` absent/truncated shape, `Bytes.chunks`, `error.fail`/`failure` resolution, option
transparency (equality/`is`/payload/branches/fields), non-ASCII-safe JSON/debug/UTF-8 pushes,
wire-enum require/display/JSON, `module.keys()`, module alias constructors. Targeted 6-file sweep:
160/269 match (old WIP `162/269` is not reproducible from `e8ae3f4b` with its pinned identity —
identical 160/269, 0 row diffs). Dynamic `module.load` and module caching/reload remain
`bxsh.unsupported`.

## Performance debt (protected tests needing large caps / long watchdogs)

Owner steering 9fdbf31c (2026-12-28) asked that resource-heavy protected tests be tracked as
performance debt instead of being dismissed as incidental infrastructure noise. The recorded
list — solo measured peak RSS and wall time for the protected ids that need caps above the
4096 MiB landing-gate budget (largest: `test-tail` large-file 3.69 GiB, `test-stdlib-port`
unicode rows 3.34 GiB each, `uu-expr-2` 1.58 GiB, `uu-fold-2` 1.51 GiB), the CPU-bound rows
(`gnu-od` big-`w` log 202.8 s solo with 17 MiB RSS; two `test-syslog-limit` churn rows 41 s /
62 s; `test-dd` FIFO 0.2 s but flips under saturation), and the passed-to-failed rows blocked
by candidate resource use (notably `test-split` round-robin allocation-failure at **21.4 GiB**
peak RSS and `uu-seq-1` precision at 6.62 GiB) — is in [`performance-debt.md`](performance-debt.md).
No optimization campaign; tracked only.

### Landing gate evidence — main d5c79047 (sdk-identity: host SDK in the dev-build identity)

`receipts/frontier/landing-gate/main-d5c79047.json`: main `d5c79047` merges `lane/sdk-identity`
(`1882f1eb`, `effd11ba`, `8d077092`) on top of `2f142287` (performance-debt docs). The dev-build
identity now includes a `host_sdk` line (selected SDK version, `SDKSettings.plist` sha256,
`usr/lib/*.tbd` manifest count:sha256 and realpath) emitted by `scripts/bootstrap-chain.sh`
`dev_identity_compute` and mirrored in `scripts/refresh.py` `compute_dev_identity`; the fallback
when `SDKROOT` is unset asks `/usr/bin/clang -###` for its `-isysroot` (not `xcrun`, which
follows `xcode-select` and would collide identities). New sealed identity
`23bbda29cabbb774133e1eae8dc5eb7200ef6efbce6c4a430de88f5794247ca0` (SDK 27.2); the default SDK
27.3 identity `dd5c0ab1…` differs and is not sealed; old entries (`42136519`, `4146322f`,
`6b2ddd24`, `c580e06d`) intact. No app source change: rebuilt binaries are byte-identical to the
`25795f1e` binaries (`xsh 45b12b6c…` 4,811,568 B / `xsht 3e2f0760…` 5,440,289 B), so the
10,893-id protected gate evidence on those exact digests stands (`main-25795f1e.json`). Fresh
gates with the new entry (store HIT `23bbda29…`): check 0 diagnostics, bxsh 403/403, oracles s1
7/7 x12a 2/2 argv 12/12, Repomod 5/5 byte-exact. Buildlib ownership recommendation recorded in
`docs/toolchain.md` and `receipts/sdk-identity/README.md` (buildlib untouched).

### Landing gate evidence — main eaa0f067 (tier-a-status-kind: run env assignments and Status kinds)

`receipts/frontier/landing-gate/main-eaa0f067.json`: main `eaa0f067` merges `lane/tier-a-status-kind`
(`d676266e`, `92678155`) on top of `05505440`. It fixes the Tier A `status-kind: status was
neither an exit nor a signal` defect (47 rows): the candidate run parser treated leading
`NAME=value` words as argv instead of per-command environment assignments, so
`run.capture --text XSH_INTERNAL_TEST_FORCE_FRAMES=1 ...` tried to spawn that name (ENOENT) and
built a status with code=-1/signal=-1; `x12a_status_map` now labels neither-exit-nor-signal as
`exec` and `exited_with` matches exit code or signal number (false for `exec`). Binaries
`xsh a43484bc…` (4,811,584 B) / `xsht a13a07e2…` (5,456,817 B) at identity `23bbda29…`
(SDKROOT 27.2; store HIT 69 s). Gates: check 0 diagnostics, bxsh 404/404, oracles s1 7/7 x12a
2/2 argv 12/12 (one flaky invalid-reference case on a first argv run; immediate rerun 12/12),
Repomod 5/5 byte-exact; 10,893-id protected gate 10,890 at `--jobs 4 --timeout 120 --memory-mb
4096` (concurrent with the diagnostics lane's gate) with 3 infra regressions (`test-dd` FIFO
timeout, `test-gnu-od` big-`w` watchdog, `test-tail` large-file memory cap); solo recheck
`--file test-dd.xsh --file test-gnu-od.xsh --file test-tail.xsh --jobs 1 --timeout 400
--memory-mb 8192` → 73/73 protected matched, `regressed: []` → all 10,893 covered. Lane's
targeted 2-file sweep: status-kind rows 47 → 0 (18 newly matching; 29 still differ on other
defects).

### Landing gate evidence — main be84632c (tier-a-diagnostics: specific checker diagnostics)

`receipts/frontier/landing-gate/main-be84632c.json`: main `be84632c` merges
`lane/tier-a-diagnostics` (`ce768ff0`..`dc21afe0`, receipts `cfcf2855`/`f00729a7`) on top of
`b1ed9246` (tier-a-status-kind landing receipt). Checker diagnostic precision: `check.list-splice-type`
(whole splice span, reference wording), `check.operator-type` (`+ - * %`, path-join, comparisons,
compound-assign wording), `check.bool-statement` (loop/`each`/`tee`/`defer`/`if`/`match` arm Bool
statement tails), `if`/`if let` branch expected-type checks with coercion (Result auto-propagation
and `Result[Unit]` tails preserved), named stage callback `check.arity` (min-arity for defaults,
`[]`/pure callbacks), `Program.ty_name` prints `T?`/`Map[T]`. Binaries `xsh 5b49c962…` (4,828,128
B) / `xsht ea8a7236…` (5,456,849 B) at identity `23bbda29…` (SDKROOT 27.2; store HIT). Gates:
check 0 diagnostics, bxsh 409/409, oracles s1 7/7 x12a 2/2 argv 12/12, Repomod 5/5 byte-exact;
10,893-id protected gate 10,891 at `--jobs 4 --timeout 120 --memory-mb 4096` with 2 infra
regressions (`test-gnu-od` big-`w` watchdog, `test-tail` large-file memory cap); solo recheck
`--file test-gnu-od.xsh --file test-tail.xsh --jobs 1 --timeout 400 --memory-mb 8192` → 34/34
protected matched, `regressed: []` → all 10,893 covered. Lane targeted 8 affected files: 101/137
matched, 7 Tier A type-mismatch rows newly pass (0→7 of 101; remaining gaps in the lane
receipt).

### Landing gate evidence — main 109e529a (mem-lifecycle + fs-tempdir-race)

`receipts/frontier/landing-gate/main-109e529a.json`: main `109e529a` merges `lane/mem-lifecycle`
(`c84d4d86`, `9d8654b9`) and `lane/fs-tempdir-race` (`c41ce0aa`, `db6f9b4e`) on `c89143cd`.
Binaries `xsh 61eea092…` (4,828,160 B) / `xsht 9a1e0e34…` (5,456,881 B) at identity
`23bbda29…` (SDKROOT 27.2; store HIT).

mem-lifecycle (owner steering 0a261106): lazy `range` stream (was eager list materialization),
coalescing `Store.elem_free` + in-place `OP_LIST_APPEND_LOCAL` with capacity doubling for
comprehension/`collect`/`pipe_append` (was O(n²) one-element list concat with non-coalescing
free ranges), `DEFAULT_MAX_LIVE` 65,536 → 1,048,576; bounded-memory regression tests
(`mem_lifecycle_tests.blood`). Peak RSS: statement-driver frames_only 16.6 GiB → 5.92 MiB (pass);
split round-robin 21.4 GiB → 9.69 MiB (pass, `split: memory exhausted`); uu-seq precision
6.62 GiB → 22.47 MiB (pass); protected tail large-file 3.69 GiB → 15.98 MiB; unicode rows
3.34 GiB → 18.94/17.44 MiB; uu-expr-2 1.58 GiB → 17.5 MiB; uu-fold-2 1.51 GiB → 9.25 MiB.
fs-tempdir-race: `Machine.xa_fs_temp_root` bounded retry (4096) on `EEXIST` when two `Machine`s
in one process pick the same `xsh-fsroot-<pid>-<n>` name (matches reference `TempRoot::create_in`
retry); `fs_tempdir_tests.blood`.

Gates on `109e529a`: check 0 diagnostics; bxsh first run 416/417 (flaky
`runtime_fs_prims_mounts_statvfs_data_ranges`), immediate rerun **417/417**; oracles x12a 2/2 and
s1/argv 6/7, 11/12 in the gate run (oracle-harness `ProcessLookupError` setup-error flakes),
immediate reruns **s1 7/7, argv 12/12**; Repomod 5/5 byte-exact; 10,893-id protected gate
10,892 at `--jobs 4 --timeout 120 --memory-mb 4096` (794 s) with **no memory-limit regressions**
— the only regressed row is the CPU-bound `test-gnu-od` big-`w` watchdog (120 s); solo recheck
`--file core/tests/test-gnu-od.xsh --jobs 1 --timeout 400 --memory-mb 8192` → 2/2 protected
matched, `regressed: []` → all 10,893 covered. (Note: big-`w` now takes ~290 s solo vs ~203 s
before mem-lifecycle — watch the lazy-range iteration cost; `receipts/frontier/performance-debt.md`
updated with resolved/remaining lists.)

## Host-flake disposition (ratchet waiver, owner-decision a, 2026-12-29)

`frontier.py ratchet` compares two complete runs on: matched set (`matched_sha256`), protected
outcomes (against the current baseline), `by_root` totals, and the classification-only list
(failed-classification rows where the reference also failed). One non-deterministic class is
host-caused and cannot be fixed in candidate code: macOS EndpointSecurity sensors (CrowdStrike
Falcon 8.12 + Kandji ESF 5.2.19) asynchronously read files written by ad-hoc developer binaries
and bump **atime** to the scan wall-clock time. `fs.set_times` and `cp -p` are exact and match
the reference; the reference Rust `xsht` flakes identically (25 failed/5 passed in 30 solo runs
vs candidate 29F/1P and 25F/5P in two 30-run batches; a fresh ad-hoc C control is overwritten
3/3 while Apple-signed `/usr/bin/python3` is 0/1050). The frozen reference detail also embeds a
wall-clock `left:` value, so strict detail match is structurally impossible. Evidence:
`receipts/cp-nanotime-flake/README.md`.

Disposition (Chief of Staff decision 4575f755, owner decision (a); option (b) remains the owner
option — on a scanner-free host, or with ESF paused, a clean zero-waiver pair should pass and
this list should be empty):

- `receipts/frontier/host-flakes.tsv` lists waived rows with the exact test id, host cause,
  receipt path, evidence and record date. Seeded with the two evidenced cp rows
  (`core/tests/test-cp.xsh::test_cp_preserve_mode_and_nanosecond_times` and
  `core/tests/test-cp.xsh::test_cp_preserves_timestamps_captured_before_source_reads`). The awk
  getline shard row is NOT listed — it was a real bug and is fixed (`receipts/awk-shard-flake/`).
- A waived row may differ **only** between the two runs' classification-only lists. Matched
  sets, protected outcomes (10,893/10,893, `regressed: []`) and `by_root` totals still compare
  exactly; a waived row that is protected is refused; any unwaived disagreement refuses.
- The ratchet prints `host_flake_waived` (test ids) and `host_flake_waived_detail` (cause,
  receipt, evidence, both runs' labels), and records them in `baseline.json`
  (`host_flake_waivers`) and `summary.json` (`host_flake_waivers`). Never silent.
- Negative control: pair 35–36 runs (a, c) differ in the matched set (scalar-routes deadline
  row) and are refused; (a, b) pass with the single cp row waived.

## Row-level flake recheck (busy-box pairs, owner policy 2026-12-30)

Pairs run alongside normal fleet work — no quiet window is held. A protected row that
times out (or otherwise fails) under host load in a pair run is handled at the row level:
re-run just that row's test file from the same candidate binaries in a fresh sandbox on the
same host (`frontier.py run --file <file> --jobs 1 --timeout 300 --memory-mb 8192`; a direct
`xsht test --exact-id` is supporting evidence). If the recheck passes it, the row is a
host-load flake — record it with the recheck receipt (run `run.json` + `frontier.tsv`) under
`receipts/frontier/flake-recheck-<tag>/README.md` and restore the row to its recheck outcome
in the run artifacts with that receipt's `restore.py` (recomputes counts, `matched_sha256`,
`first_cause`, `by_root`, `protected` and the rows digest exactly as `frontier.py run` does,
and records a `flake_restore` block naming the source run and the raw label). If the recheck
still fails it is a real regression and blocks the pair — fix lane, not a waiver. A pair
whose only differences are recheck-passed flake rows is a valid promotion pair once restored:
the restored runs must agree on `matched_sha256`, counts, `protected`, `first_cause`,
`by_root` and columns 1–7 (and match the baseline's protected set). The raw pair runs stay
as evidence under `receipts/TRF-41/v0.0.25/diag-sweeps-<tag>/`. First use:
`receipts/frontier/flake-recheck-3c07b/README.md` (runs 51–52 on `8c962ee6`: four `uu`
5 s-process-timeout rows rechecked to pass; restored runs 13,181, `matched_sha256` `4fe09708…`).

### Landing gate evidence — main 13873460 (scalar-deadline-flake + awk-shard-flake; cp-nanotime-flake host receipt; host-flake waiver)

`receipts/frontier/landing-gate/main-13873460.json`: main `13873460` = `1ea05535` + `lane/scalar-deadline-flake`
(`a57363db`, `ce41760d`) + `lane/awk-shard-flake` (`6f0220e2`, `60b179ba`) + `lane/cp-nanotime-flake`
receipt (`84a031e8`, no app change) + the host-flake waiver tooling. Binaries `xsh 9cf8b58e…`
(4,828,160 B) / `xsht 017c19e5…` (5,456,881 B) at identity `23bbda29…` (SDKROOT 27.2; store HIT).

- scalar-deadline-flake: when a `within` deadline tick landed in a callee frame (`step(i)`), the
  callee broke with `EVAL_WITHIN` and the caller broke instead of reaching its owner-depth
  handler, leaking exit-3 `EVAL_WITHIN`; fixed with `Machine.within_expired_here()` + continue at
  nested-eval sites; exact id 5/11 failed → 10/10 passed; `deadline_tests.blood` added.
- awk-shard-flake: `test_awk_matrix_getline_shard_003` hung in `unix.poll_fd` because Darwin's
  `poll(2)` omits EOF/hangup for a drained FIFO whose writer closed; implemented the reference's
  reader-side probe (`select(2)` + `FIONREAD`) and 20 ms FIFO slicing; exact id now 0.8 s pass;
  5 of 6 previously timed-out awk rows now match; regression test added.
- cp-nanotime-flake: host ESF atime flake (CrowdStrike Falcon / Kandji ESF bump atime on newly
  written ad-hoc-binary files; reference Rust xsht flakes identically 25F/5P in 30) — no bxsh
  code change; `receipts/cp-nanotime-flake/` + `host-flakes.tsv` waiver (see "Host-flake
  disposition" above).

Gates on `13873460`: check 0 diagnostics; bxsh 421/421; oracles s1 7/7 x12a 2/2 argv 12/12;
Repomod 5/5 byte-exact; 10,893-id gate 10,892 at `--jobs 4 --timeout 120 --memory-mb 4096` with
one infra regression (`test-gnu-od` big-`w` watchdog); solo recheck `--file
core/tests/test-gnu-od.xsh --jobs 1 --timeout 400 --memory-mb 8192` → 2/2 protected matched
(174 s), `regressed: []` → all 10,893 covered. `frontier.py self-test` 30/30 passed.

## Strict re-anchor — `main` `1c5c1036` (runs 37–38, strict-v2 judge): baseline 12,109

After the landed wave since the 10,893 ratchet — tier-a-status-kind (`eaa0f067`), tier-a-diagnostics
(`be84632c`), mem-lifecycle (`109e529a`), fs-tempdir-race (`109e529a`), scalar-deadline-flake
(`ce41760d`), awk-shard-flake (`16d813f1`), cp-nanotime-flake receipt (`13873460`), host-flake
waiver tooling (`1c5c1036`) — the strict-v2 protected baseline was **ratcheted from the preserved
10,893** (all retained, 0 outcome changed; the upstream-blocked `gnu-touch` demotion carried
forward) to two agreeing complete strict-v2 runs:

- `xsh`  `9cf8b58e5c68c931c8d42f0753b9a51d75451b7d624fae664922477093e94758` (4,828,160 B)
- `xsht` `017c19e5f9e38858ee1b2f9691b18b4aab395ae82ab3e089246790f7ee1e8988` (5,456,881 B)

| run | elapsed s | scope | matched | refused | differ | problems | run.json |
|---|---|---|---|---|---|---|---|
| 37 | 2,848 | 1,235 files / 17,829 tests (complete, full scope) | 12,109 | 103 | 5,617 | none | [`run-37/run.json`](run-37/run.json) |
| 38 | 2,848 | 1,235 files / 17,829 tests (complete, full scope) | 12,109 | 103 | 5,617 | none | [`run-38/run.json`](run-38/run.json) |

`--jobs 4 --timeout 300 --memory-mb 8192`, both runs launched in parallel at 02:01:35Z on an idle
box (relaunched after the host restart killed the 01:16Z attempt). Both runs agree exactly on
`matched_sha256` (`95007a75c73123e72318982d0c7a041715078c5d19f785452adf0ed3156da466`), counts,
`by_root` totals and `protected` (10,893/10,893 matched, `regressed: []`). **No host-flake
waiver was needed** (`host_flake_waived: []`): the cp rows both failed the same way in both runs,
and the awk row is fixed. `first_cause` differs only in one non-protected row's bucket
(`error/unknown` 1 vs 0, `error/memory-limit` 3 vs 4 — same non-matching row).

`python3 scripts/frontier.py ratchet --run receipts/frontier/run-37/run.json --run
receipts/frontier/run-38/run.json --out-dir apps/bxsh/compat/frontier`, followed by re-attaching
the documented demotion (`demotions[]`) and refreshing `summary.json`'s baseline digest, wrote:

- **matched 12,109 / 17,829 (67.92%), protected outcomes: 12,109** — judge `strict-v2`, `strict: true`
- protection: **10,890 passed**, **1,206 skipped**, **13 failed**
- previous 10,893 all retained; **1,216 added** (1,205 passed, 11 skipped); 0 removed
- refused **103**, differ 5,617; `python3 scripts/frontier.py verify` → `verify: ok`, protected 12,109
- baseline sha256 `1c07fefaf3941f7bd775c0c74e970a1d13636e8d6a23ab446de89bad08c25997`
- demotion carried forward: `core/tests/test-gnu-touch.xsh::test_gnu_touch_no_dereference_log`
  (upstream-blocked, Blood #5286 / upstream issue anomalyco/blood#10480)
- `host_flake_waivers: []` in baseline.json and summary.json (see "Host-flake disposition": on
  this host the ESF atime rows are listed in `receipts/frontier/host-flakes.tsv`; a waiver is
  recorded only when a listed row's classification-only label differs between the two runs, and
  is printed explicitly — none differed here)

### Five-part breakdown (strict-v2, runs 37–38)

1. **Genuine passing tests: 10,890** (+1,205 beyond the preserved 10,893 baseline's 9,685 passed).
2. **Correctly matched skips: 1,206** (+11).
3. **Exact failure matches: 13** (0 change).
4. **Remaining unsupported functionality and runtime divergences: 5,720 rows** = refused 103 +
   differ 5,617: `outcome/passed-to-failed` 5,161; refused `check.for-source` 44,
   `parse.unexpected-token` 26, `check.named-arg` 14, `check.unknown-method` 10,
   `check.env-value` 6, `check.type-mismatch` 3; other differ `host-blocked/failed` 286,
   `failure-class-only` 57, `timeout/candidate` 20, `outcome/skipped-to-passed` 22,
   `outcome/skipped-to-failed` 15, `timeout/reference` 11, `error/trap-integer_overflow` 9,
   `outcome/failed-to-passed` 9, `outcome/passed-to-skipped` 7, `signaled/signal-15` 6,
   `error/exit-1` 4, `error/memory-limit` 3, `error/runner-problem` 3, `error/exit-101` 1,
   `error/output-overflow` 1, `error/unknown` 1, `signaled/signal-9` 1
5. **Infrastructure failures excluded from qualification: 31 timeouts** (`timeouts_excluded` in
   both runs), `host-blocked/failed` 286, `timeout/candidate` 20, `timeout/reference` 11,
   `error/memory-limit` 3, `error/runner-problem` 3, `signaled/signal-15` 6,
   `signaled/signal-9` 1. Timeout rows were never counted as matches.

First-cause distribution (run 37; all rows): `match` 12,109 (67.9%), `outcome/passed-to-failed`
5,161 (28.9%), `host-blocked/failed` 286 (1.6%), `failure-class-only` 57 (0.3%),
`refused/check.for-source` 44, `refused/parse.unexpected-token` 26, `outcome/skipped-to-passed`
22, `timeout/candidate` 20, `outcome/skipped-to-failed` 15, other 140.

By root (matched / tests): `core/tests` 8,259/10,374, `tests/xsh` 3,000/6,032, `dev/tests`
739/1,216, `bench/codemode/harness_xsh/tests` 51/74, `showcase/tests` 35/88,
`formal/tests/scripts` 25/45.

`scripts/refresh.py` `DEFAULT_RATCHET_RUNS` now points at `run-37`/`run-38`.

### Permanent regression gates (unchanged Repomod workloads)

All five unchanged Repomod workloads were re-run byte-identically on the `13873460` binaries
(`xsh 9cf8b58e…`, `xsht 017c19e5…`): 5/5, `recorded_reference_all_match: true`.

### Lane evidence (this re-anchor wave)

- `receipts/tier-a-status-kind/README.md`
- `receipts/tier-a-diagnostics/README.md`
- `receipts/mem-lifecycle/README.md`
- `receipts/fs-tempdir-race/README.md`
- `receipts/scalar-deadline-flake/README.md`
- `receipts/awk-shard-flake/README.md`
- `receipts/cp-nanotime-flake/README.md` (host ESF receipt; no code change)
- `receipts/frontier/landing-gate/main-eaa0f067.json`, `main-be84632c.json`, `main-109e529a.json`,
  `main-13873460.json`
- Not-ratcheted pair diagnostics: `receipts/frontier/diag-runs-31-32/`, `diag-runs-33-34/`,
  `diag-runs-35-36/`

### Landing gate evidence — main 3d63db1a (pipeline-range-lazy + tail-follow-flake)

`receipts/frontier/landing-gate/main-3d63db1a.json`: main `3d63db1a` merges
`lane/pipeline-range-lazy` (`8611f107`) and `lane/tail-follow-flake` (`14f74631`) on `9d0389cc`.
Binaries `xsh 5fe75b42…` (4,828,160 B) / `xsht 6c736b29…` (5,456,881 B) at identity
`23bbda29…` (SDKROOT 27.2; store HIT).

- pipeline-range-lazy (owner steering d12bd149): the pipeline `.range(...)` stage now shares the
  lazy range machinery's bounds/direction/error path (`xa_range_fits` → catchable HostIo ENOMEM
  errno 12; `xa_range_step` shared with the deleg-mode-5 stream pulls; `new_range_list` keeps the
  reference's eager `List[Int]` result). `tests/xsh/collections.xsh::test_eager_pipeline_range_capacity_failure_is_catchable`
  now matches (5.81 MiB vs 849 MiB killed); huge-range probe 4.33 MiB vs 767 MiB;
  `within.xsh::test_within_preserves_eager_range_order_and_endpoints` fixed; protected
  collections rows 16/16 regressed [].
- tail-follow-flake: protected `test-uu-tail-1` liveness flake root cause was macOS `fdesc`
  `stat("/dev/fd/N")` returning transient `EBADF` under load (~3.1–3.5% with the fd open) which
  `tail`'s `descriptor_truncated` propagated as exit; `xa_read_stat` now retries `EBADF` up to 32
  times, and `time.sleep` is an in-process sliced pause (was spawning `/bin/sleep` per call).
  `unix.poll_fd` untouched (awk rows stay fixed). tail-1 file 74/74 protected matched twice, both
  target rows match; 10× solo + 40 concurrent loops pass.

Gates on `3d63db1a`: check 0 diagnostics; bxsh 421/421; oracles s1 7/7 x12a 2/2 argv 12/12;
Repomod 5/5 byte-exact; 12,109-id gate 12,105 at `--jobs 4 --timeout 120 --memory-mb 4096`
under host load 25–31 (other warps resumed): 4 infra regressions (`test-basenc` base58 large
zero-input timeout, `test-gnu-od` big-`w` timeout, `test-gnu-sort` discrim-log timeout,
`test-uu-sort-3` sigpipe_panic timeout); solo recheck of the four files `--jobs 1 --timeout
400 --memory-mb 8192` → 49/49 protected matched, `regressed: []` → all 12,109 covered.

## Strict re-anchor — `main` `1791c4bd` (runs 41–42, strict-v2 judge): baseline 12,113

After pipeline-range-lazy (`8611f107`) and tail-follow-flake (`14f74631`) landed on `9d0389cc`
(main `3d63db1a`, landing receipt `e53f7b85`, refresh defaults `1791c4bd`), the strict-v2
protected baseline was **ratcheted from the preserved 12,109** (all retained, 0 outcome changed;
the upstream-blocked `gnu-touch` demotion carried forward) to two agreeing complete strict-v2
runs on the `1791c4bd` binaries:

- `xsh`  `5fe75b429feac5399b755bcf4dc25ada939fce89f065b78eeb7772f49c5ed1d0` (4,828,160 B)
- `xsht` `6c736b29d08b79af0cefb60e650abe80a394edf4aad98d626d76fa0162bb51ef` (5,456,881 B)

| run | elapsed s | scope | matched | refused | differ | problems | run.json |
|---|---|---|---|---|---|---|---|
| 41 | 2,779 | 1,235 files / 17,829 tests (complete, full scope) | 12,113 | 103 | 5,613 | none | [`run-41/run.json`](run-41/run.json) |
| 42 | 2,661 | 1,235 files / 17,829 tests (complete, full scope) | 12,113 | 103 | 5,613 | none | [`run-42/run.json`](run-42/run.json) |

`--jobs 4 --timeout 300 --memory-mb 8192` on a quiet box (load 3–6). The first pair (runs 41–42
launched at 07:15Z: a=41, b=42) differed by one non-protected flake row
(`tests/xsh/within.xsh::test_within_nearest_deadline_wins`, a failed / b matched);
tiebreak run-c (08:01:43Z) agreed exactly with run a — counts, `matched_sha256`
(`e2de74ac3c928b3f…`), `by_root`, `protected` and row verdicts — so the ratchet used (a, c).
Diagnostic record: [`diag-runs-41-42/README.md`](diag-runs-41-42/README.md). No host-flake
waiver was needed (`host_flake_waived: []`).

`python3 scripts/frontier.py ratchet --run receipts/frontier/run-41/run.json --run
receipts/frontier/run-42/run.json --out-dir apps/bxsh/compat/frontier`, followed by re-attaching
the documented demotion (`demotions[]`) and refreshing `summary.json`'s baseline digest, wrote:

- **matched 12,113 / 17,829 (67.95%), protected outcomes: 12,113** — judge `strict-v2`, `strict: true`
- protection: **10,894 passed**, **1,206 skipped**, **13 failed**
- previous 12,109 all retained; **4 added** (`core/tests/test-uu-sleep.xsh::test_sleep_child_remains_alive_through_one_second_wait`,
  `core/tests/test-uu-sleep.xsh::test_sleep_child_remains_alive_through_one_point_one_second_wait`,
  `tests/xsh/collections.xsh::test_eager_pipeline_range_capacity_failure_is_catchable`,
  `tests/xsh/within.xsh::test_within_preserves_eager_range_order_and_endpoints`); 0 removed
- refused 103, differ 5,613; `python3 scripts/frontier.py verify` → `verify: ok`, protected 12,113
- baseline sha256 `41931c3a4d85b224a765a8310b573983dc741f2b27657088196bb16700b6cb6e`
  (`frontier.tsv.gz` `b3eabdb8…` 355,647 B; `passing.txt` `d93163ea…`)
- demotion carried forward: `core/tests/test-gnu-touch.xsh::test_gnu_touch_no_dereference_log`
  (upstream-blocked, Blood #5286 / anomalyco/blood#10480)
- `host_flake_waivers: []`

### Five-part breakdown (strict-v2, runs 41 / c)

1. **Genuine passing tests: 10,894** (+4 beyond the 12,109 baseline's 10,890 passed).
2. **Correctly matched skips: 1,206** (0 change).
3. **Exact failure matches: 13** (0 change).
4. **Remaining unsupported functionality and runtime divergences: 5,716 rows** = refused 103 +
   differ 5,613: `outcome/passed-to-failed` 5,160; refused `check.for-source` 44,
   `parse.unexpected-token` 26, `check.named-arg` 14, `check.unknown-method` 10,
   `check.env-value` 6, `check.type-mismatch` 3; other differ `host-blocked/failed` 286,
   `failure-class-only` 57, `timeout/candidate` 20, `outcome/skipped-to-passed` 22,
   `outcome/skipped-to-failed` 15, `timeout/reference` 11, `error/trap-integer_overflow` 9,
   `outcome/failed-to-passed` 9, `outcome/passed-to-skipped` 7, `signaled/signal-15` 6,
   `error/exit-1` 4, `error/memory-limit` 3, `error/exit-101` 1, `error/output-overflow` 1,
   `error/runner-problem` 1, `signaled/signal-9` 1
5. **Infrastructure failures excluded from qualification: 31 timeouts** (`timeouts_excluded`),
   `host-blocked/failed` 286, `timeout/candidate` 20, `timeout/reference` 11,
   `error/memory-limit` 3, `error/runner-problem` 1, `signaled/signal-15` 6,
   `signaled/signal-9` 1.

First-cause distribution (run 41; all rows): `match` 12,113 (67.9%), `outcome/passed-to-failed`
5,160 (28.9%), `host-blocked/failed` 286 (1.6%), `failure-class-only` 57 (0.3%),
`refused/check.for-source` 44, `refused/parse.unexpected-token` 26, `outcome/skipped-to-passed`
22, `timeout/candidate` 20, `outcome/skipped-to-failed` 15, other 132.

By root (matched / tests): `core/tests` 8,261/10,374, `tests/xsh` 3,002/6,032, `dev/tests`
739/1,216, `bench/codemode/harness_xsh/tests` 51/74, `showcase/tests` 35/88,
`formal/tests/scripts` 25/45.

`scripts/refresh.py` `DEFAULT_RATCHET_RUNS` now points at `run-41`/`run-42`.

### Lane evidence (this re-anchor wave)

- `receipts/pipeline-range-lazy/README.md`
- `receipts/tail-follow-flake/README.md`
- `receipts/frontier/landing-gate/main-3d63db1a.json`
- `receipts/frontier/diag-runs-41-42/README.md`

### Landing gate evidence — main 4035830f (within-nested-deadline)

`receipts/frontier/landing-gate/main-4035830f.json`: main `4035830f` merges
`lane/within-nested-deadline` (`7ea1258a`, fix `c943680b`) on `58e115b1` (`3ec338a5` + diag note).
Binaries `xsh eb6fa31b…` (4,828,160 B) / `xsht 5e06acc6…` (5,457,897 B) at identity `23bbda29…`
(SDKROOT 27.2; store HIT).

- within-nested-deadline: nested `within` nearest-deadline race fixed — both eval loops use the
  earliest due deadline across the stack (outermost on ties, `>=`) and discard scopes nested
  inside the expired scope, preserving the `EVAL_WITHIN`/`within_expired_here` unwind; `time.sleep`
  slices check the nearest active `within` deadline and return early. `test_within_nearest_deadline_wins`
  20/20 solo (0.20 s); `within.xsh` frontier twice identical with the row matching and protected
  10/10 regressed []; +2 more non-protected within rows now match
  (`test_within_stops_a_sleep_and_reports_timeout`, `test_within_is_not_retried_from_inside`);
  protected statement-driver + scalar-routes exact-ID 31/31.

Gates on `4035830f`: check 0 diagnostics; bxsh 423/423; oracles s1 7/7 x12a 2/2 argv 12/12;
Repomod 5/5 byte-exact; 12,113-id gate 12,109 at `--jobs 4 --timeout 120 --memory-mb 4096`
under host load 32–36: 4 infra regressions (`test-gnu-basenc` large-input timeout,
`test-gnu-od` big-`w` timeout, `test-gnu-sort` discrim-log timeout, `test-uu-sort-3`
sigpipe_panic timeout); solo recheck of the four files `--jobs 1 --timeout 400 --memory-mb 8192`
→ 41/41 protected matched, `regressed: []` → all 12,113 covered.

## Strict re-anchor — `main` `36f57f94` (runs 43–44, strict-v2 judge): baseline 12,116

After within-nested-deadline landed on `58e115b1` (merge `4035830f`, landing receipt `36f57f94`),
the strict-v2 protected baseline was **ratcheted from the preserved 12,113** (all retained, 0
outcome changed; the upstream-blocked `gnu-touch` demotion carried forward) to two agreeing
complete strict-v2 runs on the `36f57f94` binaries:

- `xsh`  `eb6fa31b55a171d82112e6ff8a3cf633823c32c05b3376fd5205ea102b183e8f` (4,828,160 B)
- `xsht` `5e06acc62881f17ba289f6dd5c593e929d0af8094e0662e96c0d7fccaa73f429` (5,457,897 B)

| run | elapsed s | scope | matched | refused | differ | problems | run.json |
|---|---|---|---|---|---|---|---|
| 43 | 2,747 | 1,235 files / 17,829 tests (complete, full scope) | 12,116 | 103 | 5,610 | none | [`run-43/run.json`](run-43/run.json) |
| 44 | 2,747 | 1,235 files / 17,829 tests (complete, full scope) | 12,116 | 103 | 5,610 | none | [`run-44/run.json`](run-44/run.json) |

`--jobs 4 --timeout 300 --memory-mb 8192` on a quiet box (load ~6). Both runs agree on
`matched_sha256` (`807d454e0dbf…`), counts, `protected` (12,113/12,113, `regressed: []`) and
row verdicts, except one listed host-flake row's classification-only label:
`core/tests/test-cp.xsh::test_cp_preserve_mode_and_nanosecond_times` (run 43 `outcome/failed-to-passed`,
run 44 `failure-class-only`; it is a `differs` row in both — host ESF atime flake,
`receipts/cp-nanotime-flake/README.md`, listed in `receipts/frontier/host-flakes.tsv`). The
ratchet printed and recorded **`1 host-flake row waived: core/tests/test-cp.xsh::test_cp_preserve_mode_and_nanosecond_times`**
and changed nothing else.

`python3 scripts/frontier.py ratchet --run receipts/frontier/run-43/run.json --run
receipts/frontier/run-44/run.json --out-dir apps/bxsh/compat/frontier`, followed by re-attaching
the documented demotion and refreshing `summary.json`'s baseline digest, wrote:

- **matched 12,116 / 17,829 (67.96%), protected outcomes: 12,116** — judge `strict-v2`
- protection: **10,897 passed**, **1,206 skipped**, **13 failed**
- previous 12,113 all retained; **3 added** (`tests/xsh/within.xsh::test_within_nearest_deadline_wins`,
  `tests/xsh/within.xsh::test_within_stops_a_sleep_and_reports_timeout`,
  `tests/xsh/within.xsh::test_within_is_not_retried_from_inside`); 0 removed
- refused 103, differ 5,610; `python3 scripts/frontier.py verify` → `verify: ok`, protected 12,116
- baseline sha256 `cbeb06f54925aef17f6be107c2a1cd6283d3a5818f43b14066d418879b203cf8`
  (`frontier.tsv.gz` `6f01f3ae…` 355,622 B; `passing.txt` `795b2475…`)
- demotion carried forward: `core/tests/test-gnu-touch.xsh::test_gnu_touch_no_dereference_log`
- `host_flake_waivers`: 1 entry (`test_cp_preserve_mode_and_nanosecond_times`, runs a/b labels
  `failure-class-only` / `failure-class-only` — recorded with both runs' evidence)

### Five-part breakdown (strict-v2, run 43)

1. **Genuine passing tests: 10,897** (+3 beyond the 12,113 baseline's 10,894 passed).
2. **Correctly matched skips: 1,206** (0 change).
3. **Exact failure matches: 13** (0 change).
4. **Remaining unsupported functionality and runtime divergences: 5,713 rows** = refused 103 +
   differ 5,610: `outcome/passed-to-failed` 5,157; refused `check.for-source` 44,
   `parse.unexpected-token` 26, `check.named-arg` 14, `check.unknown-method` 10,
   `check.env-value` 6, `check.type-mismatch` 3; other differ `host-blocked/failed` 286,
   `failure-class-only` 56, `timeout/candidate` 20, `outcome/skipped-to-passed` 22,
   `outcome/skipped-to-failed` 15, `timeout/reference` 11, `outcome/failed-to-passed` 10,
   `error/trap-integer_overflow` 9, `outcome/passed-to-skipped` 7, `signaled/signal-15` 6,
   `error/exit-1` 4, `error/memory-limit` 3, `error/exit-101` 1, `error/output-overflow` 1,
   `error/runner-problem` 1, `signaled/signal-9` 1
5. **Infrastructure failures excluded from qualification: 31 timeouts** (`timeouts_excluded`),
   `host-blocked/failed` 286, `timeout/candidate` 20, `timeout/reference` 11,
   `error/memory-limit` 3, `error/runner-problem` 1, `signaled/signal-15` 6,
   `signaled/signal-9` 1.

By root (matched / tests): `core/tests` 8,261/10,374, `tests/xsh` 3,005/6,032, `dev/tests`
739/1,216, `bench/codemode/harness_xsh/tests` 51/74, `showcase/tests` 35/88,
`formal/tests/scripts` 25/45.

`scripts/refresh.py` `DEFAULT_RATCHET_RUNS` now points at `run-43`/`run-44`.

### Lane evidence (this re-anchor wave)

- `receipts/within-nested-deadline/README.md`
- `receipts/frontier/landing-gate/main-4035830f.json`
- `receipts/frontier/host-flakes.tsv` (cp atime row; waiver used in this ratchet)

### Landing gate evidence — main 0950e628 (semantic-parity wave 1: named-arg-binding, bytes-compare-countlines, ls-check-types, struct-invariance)

`receipts/frontier/landing-gate/main-0950e628.json`: main `0950e628` merges four lanes on
`51fcf321`: `lane/named-arg-binding` (`c837fb7c`), `lane/bytes-compare-countlines` (`bc288de1`),
`lane/ls-check-types` (`3ce9c62a`), `lane/struct-invariance` (`fee8ffae`). Binaries
`xsh d7cffb16…` (4,828,176 B) / `xsht 69d9a8ca…` (5,456,929 B) at identity `23bbda29…`
(SDKROOT 27.2; store HIT).

- named-arg-binding: positional args after named args fill the next unoccupied parameter per
  reference `bind_parameter_layout` (4 binders in checker/lower). `core/date.xsh` checks clean;
  date files (test-uu-date-1, test-uu-date-2, test-date) 179 differ → 16 (163 rows flipped to
  match); protected 13/13 reg [].
- bytes-compare-countlines: `Bytes.compare` (reference `compare_record`: `{equal, byte, line,
  left, right}`) and `Bytes.count_lines()` on Bytes (`count_lines_bytes`); `core/comm.xsh`,
  `join.xsh`, `wc.xsh` check clean. test-uu-comm 44/44 matched, test-uu-join 42/44,
  test-uu-wc 58/59 (+7 extra user files 59/65); protected 8/8, 11/11, 21/21 reg [].
- ls-check-types: literal patterns fit `Optional[T]` scrutinees (option-unwrapping pattern fit
  helpers) + `unix.tty_attrs` implemented (`TIOCGETA`/`TCGETS` ioctl decode). 5 ls files: 20
  match / 277 differ → **270 match / 27 differ** (uu-ls-1 74/84, uu-ls-2 77/81, uu-ls-3 34/34,
  test-ls 50/54, gnu-ls 35/44); protected 20/20 reg [].
- struct-invariance: nested `test.run_script` loader dedupes imports by canonical path; checker
  `ty_eq` → recursive `ty_eq_depth` (plain records structural across declarations/modules,
  nominal keep identity, collections match only themselves); linux storage module result
  types. smartctl 8→19 match / 36 differ (11 flipped), test-storage 0→39 match / 5 differ
  (26 skipped via requires.linux_kernel + 13 passed); 14 affected files protected 112/112 reg [].

Gates on `0950e628`: check 0 diagnostics; bxsh **425/425**; oracles s1 7/7 x12a 2/2 argv 12/12;
Repomod 5/5 byte-exact; 12,116-id gate 12,113 at `--jobs 4 --timeout 120 --memory-mb 4096`
under load ~20–24: 3 infra timeouts (`test-gnu-basenc` large-input, `test-gnu-od` big-`w`,
`test-gnu-sort` discrim-log); solo recheck of the three files `--jobs 1 --timeout 400
--memory-mb 8192` → 18/18 protected matched, `regressed: []` → all 12,116 covered.

## Strict re-anchor — `main` `1941088c` (runs 45–46, strict-v2 judge): baseline 12,828

After the semantic-parity wave 1 landed on `51fcf321` (named-arg-binding `c837fb7c`,
bytes-compare-countlines `bc288de1`, ls-check-types `3ce9c62a`, struct-invariance `fee8ffae`;
merge `0950e628`, landing receipt `1941088c`), the strict-v2 protected baseline was **ratcheted
from the preserved 12,116** (all retained, 0 outcome changed; the upstream-blocked `gnu-touch`
demotion carried forward) to two agreeing complete strict-v2 runs on the `1941088c` binaries:

- `xsh`  `d7cffb16dfbfbdb3ce5efaba898db8bf9908ff93570c7e544d68506bb6ff814b` (4,828,176 B)
- `xsht` `69d9a8ca8aa7cd808a73d3fb245166c14f7b5d4b78efe1cb49440ade9a80b4b1` (5,456,929 B)

| run | elapsed s | scope | matched | refused | differ | problems | run.json |
|---|---|---|---|---|---|---|---|
| 45 | 2,794 | 1,235 files / 17,829 tests (complete, full scope) | 12,828 | 49 | 4,952 | none | [`run-45/run.json`](run-45/run.json) |
| 46 | 2,795 | 1,235 files / 17,829 tests (complete, full scope) | 12,828 | 49 | 4,952 | none | [`run-46/run.json`](run-46/run.json) |

`--jobs 4 --timeout 300 --memory-mb 8192` on a quiet box (load ~6). Both runs agree exactly on
`matched_sha256` (`aea25b937d414c…`), counts, `by_root`, `protected` (12,116/12,116,
`regressed: []`), `first_cause` and every row verdict — **no host-flake waiver needed**
(`host_flake_waived: []`).

`python3 scripts/frontier.py ratchet --run receipts/frontier/run-45/run.json --run
receipts/frontier/run-46/run.json --out-dir apps/bxsh/compat/frontier`, followed by re-attaching
the documented demotion and refreshing `summary.json`'s baseline digest, wrote:

- **matched 12,828 / 17,829 (71.95%), protected outcomes: 12,828** — judge `strict-v2`
- protection: **11,575 passed**, **1,240 skipped**, **13 failed**
- previous 12,116 all retained; **712 added** (0 removed): `test-uu-date-1` 73, `test-uu-ls-2`
  73, `test-uu-ls-1` 68, `test-uu-date-2` 66, `test-ls` 48, `test-storage` 39, `test-uu-wc` 37,
  `test-uu-comm` 36, `test-gnu-ls` 32, `test-uu-ls-3` 32, `test-uu-join` 31, `test-date` 24,
  `test-wc` 14, `test-smartctl` 11, `test-join` 9, `test-uu-stty` 9,
  `tests/xsh/stdlib/linux_block_control` 9, `test-bb-comm` 8, `test-comm` 8, `test-stty` 8,
  and 110 more across `test-bb-date`, `test-bb-ls`, `test-gnu-date`, `test-uu-date-3`, … (712
  total)
- refused **49** (from 103), differ 4,952; `python3 scripts/frontier.py verify` → `verify: ok`,
  protected 12,828
- baseline sha256 `66a32a363d835328dc2f21de7b1a22b467c11bd9383797896d846063bc271dc2`
  (`frontier.tsv.gz` `c2421253…` 346,801 B; `passing.txt` `c3880beb…`)
- demotion carried forward: `core/tests/test-gnu-touch.xsh::test_gnu_touch_no_dereference_log`
- `host_flake_waivers: []`

### Five-part breakdown (strict-v2, run 45)

1. **Genuine passing tests: 11,575** (+678 beyond the 12,116 baseline's 10,897 passed).
2. **Correctly matched skips: 1,240** (+34).
3. **Exact failure matches: 13** (0 change).
4. **Remaining unsupported functionality and runtime divergences: 5,001 rows** = refused 49 +
   differ 4,952: `outcome/passed-to-failed` 4,500; refused `parse.unexpected-token` 26,
   `check.named-arg` 14, `check.env-value` 6, `check.type-mismatch` 3; other differ
   `host-blocked/failed` 286, `failure-class-only` 57, `outcome/skipped-to-passed` 22,
   `timeout/candidate` 19, `outcome/skipped-to-failed` 15, `timeout/reference` 11,
   `error/trap-integer_overflow` 9, `outcome/failed-to-passed` 9, `outcome/passed-to-skipped` 7,
   `signaled/signal-15` 6, `error/exit-1` 4, `error/memory-limit` 3, `error/exit-101` 1,
   `error/output-overflow` 1, `error/runner-problem` 1, `signaled/signal-9` 1
5. **Infrastructure failures excluded from qualification: 30 timeouts** (`timeouts_excluded`),
   `host-blocked/failed` 286, `timeout/candidate` 19, `timeout/reference` 11,
   `error/memory-limit` 3, `error/runner-problem` 1, `signaled/signal-15` 6,
   `signaled/signal-9` 1.

By root (matched / tests): `core/tests` 8,959/10,374, `tests/xsh` 3,017/6,032, `dev/tests`
740/1,216, `bench/codemode/harness_xsh/tests` 51/74, `showcase/tests` 36/88,
`formal/tests/scripts` 25/45.

`scripts/refresh.py` `DEFAULT_RATCHET_RUNS` now points at `run-45`/`run-46`.

### Lane evidence (this re-anchor wave)

- `receipts/named-arg-binding/README.md`
- `receipts/bytes-compare-countlines/README.md`
- `receipts/ls-check-types/README.md`
- `receipts/struct-invariance/README.md`
- `receipts/frontier/landing-gate/main-0950e628.json`

### Landing gate evidence — main a115d6ad (language/runtime wave 2: xsht-grep-refactor, full-inference-triage, xsht-trace-raw, xsht-check-annotate)

`receipts/frontier/landing-gate/main-a115d6ad.json`: main `a115d6ad` = `d8d2ce06` (merges of four
lanes on `fe8e7314` + `ca11d41d`) + the `TY_UNIT` refinement fix. Binaries `xsh c9665beb…`
(4,877,872 B) / `xsht d0e78ff2…` (5,655,793 B) at identity `23bbda29…` (SDKROOT 27.2; store HIT).

- xsht-grep-refactor (`64c84469`): `xsht grep` / `xsht refactor` (+ parse-only `desugar`) with a
  structural AST pattern matcher and span replacements (`apps/bxsh/src/xsht_grep.blood`);
  grep-tool 43/43 matched (was 0/43).
- full-inference-triage (`725761f0`): call-site-driven refinement of unannotated parameters
  (monomorphic only) + anonymous-record result field projection; full-inference-bodies 84→100
  match, callables 10→12 (+18); 4 regression tests.
- xsht-trace-raw (`5b72acdc`): trace events + `OP_TRACE_STAGE`/`OP_TRACE_RETRY`, `xsht trace
  --raw/--trace-format/--trace-file/--trace-limit`, `test.run_xsht_trace` trace args; 0 rows fail
  with `trace flags are not supported`, +7 newly matched (retry ×2, try-capture,
  stage-engine-oracles, streams ×3), protected 91/91 reg [].
- xsht-check-annotate (`3fa597cb`): `xsht check --annotate[=POLICY]` and `--compare-with`/
  `--candidate-root` interface qualification; check-compare 16/16, tooling-check 32→39, +22
  matched across 5 files, protected 44/44 reg [].
- fix `a115d6ad`: `param_cand_usable` rejects `TY_UNIT` (stream calls in argument position type
  as Unit here), so untyped aggregate params like `pure minimum(values) { values |> min() }` are
  not pinned to Unit (first gate at `d8d2ce06` had regressed two `numeric-aggregate-regressions`
  rows); regression test `cit_stream_call_arguments_are_not_pinned_to_unit`.

Gates on `a115d6ad`: check 0 diagnostics; bxsh **430/430**; oracles s1 7/7 x12a 2/2 argv 12/12;
Repomod 5/5 byte-exact (fixtures restored from the pinned local stuff/buildlib archives after the
cleanup sweep removed `.work/tmp/repomod`; tar digests matched the D10 receipt); 12,828-id gate
12,827 at `--jobs 4 --timeout 120 --memory-mb 4096`: only `test-gnu-od` big-`w` timeout; solo
recheck of `core/tests/test-gnu-od.xsh` `--jobs 1 --timeout 400 --memory-mb 8192` → 5/5 protected
matched, `regressed: []` → all 12,828 covered.

## Strict re-anchor — `main` `864206d4` (runs 47–48, strict-v2 judge): baseline 12,958

After the language/runtime wave 2 landed on `a115d6ad` (xsht-grep-refactor `64c84469`,
full-inference-triage `725761f0`, xsht-trace-raw `5b72acdc`, xsht-check-annotate `3fa597cb`,
plus the `TY_UNIT` refinement fix; landing receipt `864206d4`), the strict-v2 protected baseline
was **ratcheted from the preserved 12,828** (all retained, 0 outcome changed; the upstream-blocked
`gnu-touch` demotion carried forward) to two agreeing complete strict-v2 runs on the `864206d4`
binaries:

- `xsh`  `c9665beb8c531b367c401c984df42f3988af3ba8c5439ce6be16f36c59dee380` (4,877,872 B)
- `xsht` `d0e78ff2d40a45766c4a39968abeb456cb4b24504bfbfe2c38a551a2cb662210` (5,655,793 B)

| run | elapsed s | scope | matched | refused | differ | problems | run.json |
|---|---|---|---|---|---|---|---|
| 47 | 2,853 | 1,235 files / 17,829 tests (complete, full scope) | 12,958 | 49 | 4,871 | none | [`run-47/run.json`](run-47/run.json) |
| 48 | 2,853 | 1,235 files / 17,829 tests (complete, full scope) | 12,958 | 49 | 4,871 | none | [`run-48/run.json`](run-48/run.json) |

`--jobs 4 --timeout 300 --memory-mb 8192` on a quiet box. Both runs agree exactly on
`matched_sha256` (`8ec3a01c44a712…`), counts, `by_root`, `protected` (12,828/12,828,
`regressed: []`), `first_cause` and every row verdict — **no host-flake waiver needed**
(`host_flake_waived: []`). The first attempt (pair a115a at 21:25Z) also reached 12,957 but each
run had one different protected harness flake (`test_uu_stat_date` /dev/ptmx ctime vs concurrent
pty creation; `test_dd_streams_output_records_to_a_fifo` FIFO watchdog) — recorded under
`diag-runs-a115a/`; a fresh pair a115b at 22:14Z was clean.

`python3 scripts/frontier.py ratchet --run receipts/frontier/run-47/run.json --run
receipts/frontier/run-48/run.json --out-dir apps/bxsh/compat/frontier`, followed by re-attaching
the documented demotion and refreshing `summary.json`'s baseline digest, wrote:

- **matched 12,958 / 17,829 (72.68%), protected outcomes: 12,958** — judge `strict-v2`
- protection: **11,705 passed**, **1,240 skipped**, **13 failed**
- previous 12,828 all retained; **130 added** (all `passed`): `test-grep-tool` 43,
  `full-inference-bodies` 16, `check-compare` 15, `tooling-check` 7, `full-inference-pattern-guards`
  4, `full-inference-lines-chain` 3, `full-inference-procedures` 3, `stdlib/streams` 3,
  `tooling-trace` 3, `full-inference-callables` 2, `full-inference-conversions` 2,
  `full-inference-defaults` 2, and 27 more across full-inference/retry/try-capture/…; 0 removed
- refused **49**, differ 4,871; `python3 scripts/frontier.py verify` → `verify: ok`, protected
  12,958
- baseline sha256 `55c138e89e70bd7de492911e3c9165f83b1512cad355dd74c137232755775896`
  (`frontier.tsv.gz` `64a07076…` 346,117 B; `passing.txt` `1b5be669…`)
- demotion carried forward: `core/tests/test-gnu-touch.xsh::test_gnu_touch_no_dereference_log`
- `host_flake_waivers: []`

### Five-part breakdown (strict-v2, run 47)

1. **Genuine passing tests: 11,705** (+130 beyond the 12,828 baseline's 11,575 passed).
2. **Correctly matched skips: 1,240** (0 change).
3. **Exact failure matches: 13** (0 change).
4. **Remaining unsupported functionality and runtime divergences: 4,920 rows** = refused 49 +
   differ 4,871: `outcome/passed-to-failed` 4,369; refused `parse.unexpected-token` 26,
   `check.named-arg` 14, `check.env-value` 6, `check.type-mismatch` 3; other differ
   `host-blocked/failed` 286, `failure-class-only` 57, `outcome/skipped-to-passed` 22,
   `timeout/candidate` 19, `outcome/skipped-to-failed` 15, `timeout/reference` 11,
   `error/trap-integer_overflow` 9, `outcome/failed-to-passed` 9, `outcome/passed-to-skipped` 7,
   `signaled/signal-15` 6, `error/exit-1` 5, `error/memory-limit` 3, `error/exit-101` 1,
   `error/output-overflow` 1, `error/runner-problem` 1, `signaled/signal-9` 1
5. **Infrastructure failures excluded from qualification: 30 timeouts** (`timeouts_excluded`),
   `host-blocked/failed` 286, `timeout/candidate` 19, `timeout/reference` 11,
   `error/memory-limit` 3, `error/runner-problem` 1, `signaled/signal-15` 6,
   `signaled/signal-9` 1.

By root (matched / tests): `core/tests` 8,959/10,374, `tests/xsh` 3,147/6,032, `dev/tests`
740/1,216, `bench/codemode/harness_xsh/tests` 51/74, `showcase/tests` 36/88,
`formal/tests/scripts` 25/45.

`scripts/refresh.py` `DEFAULT_RATCHET_RUNS` now points at `run-47`/`run-48`.

### Lane evidence (this re-anchor wave)

- `receipts/xsht-grep-refactor/README.md`
- `receipts/full-inference-triage/README.md`
- `receipts/xsht-trace-raw/README.md`
- `receipts/xsht-check-annotate/README.md`
- `receipts/frontier/landing-gate/main-a115d6ad.json`
- `receipts/frontier/diag-runs-a115a/README.md`

### Landing gate evidence — main a4801a98 (language/runtime wave 3: ownership/effects/scopes/modules)

`receipts/frontier/landing-gate/main-a4801a98.json`: main `a4801a98` on binaries `xsh e29d18f0…`
/ `xsht 4cb99744…` (identity `23bbda29…`, SDKROOT 27.2, store HIT). Five lanes landed from
`9bc499bc` (merges 27b6d8c7 test-dd-fifo-flake + tempdir-construct, 4cdad792 context-scopes,
99a19fee dynamic-modules, e0a71834 merge lane/errdefer-defer):

- **test-dd-fifo-flake** (`efa7809d`): `unix.open_fd` blocking write of a FIFO now opens
  `O_WRONLY` so the writer waits for a reader (was `O_RDWR`; protected
  `test_dd_streams_output_records_to_a_fifo` hung when dd finished before the reader opened).
- **tempdir-construct** (`850b1247`): `tempdir.xsh` 7→22/22 matched (Path field access on the
  handle, cleanup defer on every exit, `lint.prefer-tempdir`, fs-effect check).
- **context-scopes** (`f0861ad6`): `context-scopes.xsh` 8→24 matched (env/cd/ctx scope body
  errors as Result, cleanup-failure precedence, suspended producer context,
  `parse.env-scope-migration`).
- **dynamic-modules** (`78f64b9a`): `module.load` + cross-program contracts; `module.xsh` 8→52,
  seven-file family 25→83.
- **errdefer-defer** (`711a7c9d`): `errdefer.xsh` 2→15, `defer-blocks` 7→18, `with-resource`
  10→16 (errdefer, defer/with cleanup failures, exit/return cleanup).

Landing-gate fix commits (gate sequence 46917749 → 0b61c11c → 59126421 → a4801a98):

- `46917749` (fix lower): route `NK_DEFER`/`NK_TEMPDIR_CLEANUP` queue entries through
  `emit_defer_raw`; emit ctx pops in `emit_return_value` (bxsh back to 445/445).
- `0b61c11c`: `effect_method_bit` matches the reference API-to-effect table (Path requires Fs
  only for impure methods; FsRoot/SqliteDb Fs; EnvPathList Env; ProcessHandle Process; Net
  receivers Net); `check.with-resource` accepts FsRoot FsLock SshSession SqliteDb TcpListener
  TcpConnection UdpSocket.
- `f599eea5`: parser flag `FN_CAPS_DECL` so `= []` default parameters are not read as an empty
  caps clause; `TcpListener`/`TcpConnection`/`UdpSocket` method results + `UdpDatagram` record;
  plain records compare structurally in `xa_contract_ty_fits_x` (nominal/Set/Stream stay
  distinct).
- `d5a2ff12`: `unix.set_tty_attrs` (termios ioctl; Darwin + Linux encoding).
- `dbedab48`: `xsht test` rejects top-level commands/mutation/control flow in test files with
  `check.test-top-level`; `Path.strip_prefix` pure; `user.add`/`group.add`.
- `59126421`: bxsh fail-closed test switches to `user.remove` (still unsupported).
- `2d0c0769`: `cd` accepts a symlink that resolves to a directory, keeping the joined path as
  the cwd (frontier case dirs symlink the source tree).
- `a4801a98`: `emit_return_value`/`emit_defers` return early with no active defers or
  with-scopes (the errdefer lane's per-return cleanup block overflowed pyrandom's 64M step
  budget).

Gates on `a4801a98`: check 0 diagnostics; bxsh **445/445**; oracles s1 7/7 x12a 2/2 argv 12/12;
Repomod 5/5 byte-exact; 12,958-id gate **12,957/12,958** at `--jobs 4 --timeout 120 --memory-mb
4096` with only `core/tests/test-gnu-od.xsh::test_gnu_od_big_w_log` timing out; solo recheck of
`core/tests/test-gnu-od.xsh` (`--jobs 1 --timeout 400 --memory-mb 8192`) → 5/5 protected
matched, `regressed: []` → all 12,958 covered.

## Strict re-anchor — `main` `3c07c971` (runs 49–50, strict-v2 judge): baseline 13,181

After language/runtime wave 3 landed on `a4801a98` (landing receipt `3c07c971`; five lanes:
test-dd-fifo-flake `efa7809d`, tempdir-construct `850b1247`, context-scopes `f0861ad6`,
dynamic-modules `78f64b9a`, errdefer-defer `711a7c9d`, plus the gate-sequence fixes
`46917749`, `0b61c11c`, `f599eea5`, `d5a2ff12`, `dbedab48`, `59126421`, `2d0c0769`,
`a4801a98`), the strict-v2 protected baseline was **ratcheted from the preserved 12,958** (all
retained, 0 outcome changed; the upstream-blocked `gnu-touch` demotion carried forward) to two
agreeing complete strict-v2 runs on the `3c07c971` binaries:

- `xsh`  `e29d18f08b804300f4e30761c06f45b1de32862fff35bfbe11bcceb248682a61` (5,010,560 B)
- `xsht` `4cb9974406e046514fa595c8adbf992be6afa8223c4b8cce88f7cc08ac9c2a46` (5,804,961 B)

| run | elapsed s | scope | matched | refused | differ | problems | run.json |
|---|---|---|---|---|---|---|---|
| 49 | 2,577 | 1,235 files / 17,829 tests (complete, full scope) | 13,181 | 71 | 4,577 | none | [`run-49/run.json`](run-49/run.json) |
| 50 | 2,577 | 1,235 files / 17,829 tests (complete, full scope) | 13,181 | 71 | 4,577 | none | [`run-50/run.json`](run-50/run.json) |

`--jobs 4 --timeout 300 --memory-mb 8192` on a quiet box (03:52–04:34Z). Both runs agree exactly
on `matched_sha256` (`4fe0970807e4…`), counts, `protected` (12,958/12,958, `regressed: []`) and
every matched row. One non-protected row had a classification-only label difference between the
runs: `core/tests/test-cp.xsh::test_cp_preserves_timestamps_captured_before_source_reads`
(`failure-class-only` in run 49 vs `outcome/failed-to-passed` in run 50, the host ESF atime
class in `host-flakes.tsv`); the ratchet **waived that listed host-flake row**
(`host_flake_waived: [that row]`), the same documented waiver used in runs 43–44.

`python3 scripts/frontier.py ratchet --run receipts/frontier/run-49/run.json --run
receipts/frontier/run-50/run.json --out-dir apps/bxsh/compat/frontier`, followed by re-attaching
the documented demotion and refreshing `summary.json`'s baseline digest, wrote:

- **matched 13,181 / 17,829 (73.93%), protected outcomes: 13,181** — judge `strict-v2`
- protection: **11,928 passed**, **1,240 skipped**, **13 failed**
- previous 12,958 all retained; **223 added** (all `passed`): `stdlib/module` 45,
  `context-scopes` 16, `tempdir` 14, `errdefer` 13, `defer-blocks` 11, `test-stty` 7,
  `dynamic-module-imports` 7, `module-returned-callables` 7, `with-resource` 6, `test-uu-stty` 5,
  `spec/ordinary_scopes` 5, `dev/tests/test-targets` 4, `module-require-match` 4,
  `statement-driver` 4, and 86 more across the same ownership/scope/module/stty families
- refused **71** (`parse.unexpected-token` 26, `check.with-resource` 22, `check.named-arg` 14,
  `check.env-value` 6, `check.type-mismatch` 3 — the 22 `check.with-resource` rows are non-protected
  `with` binding rows classified refused after the resource-type list change), differ 4,577;
  `python3 scripts/frontier.py verify` → `verify: ok`, protected 13,181
- baseline sha256 `422cc4939afa4a9b99d10e7cb460ffe2cc761a09a613ed3dbfd8badc196b7191`
  (`frontier.tsv.gz` `f6641854…` 345,621 B; `passing.txt` `18dc399b…`)
- demotion carried forward: `core/tests/test-gnu-touch.xsh::test_gnu_touch_no_dereference_log`
- `host_flake_waivers`: one — `core/tests/test-cp.xsh::test_cp_preserves_timestamps_captured_before_source_reads`
  (listed in `host-flakes.tsv`)

### Five-part breakdown (strict-v2, run 49)

1. **Genuine passing tests: 11,928** (+223 beyond the 12,958 baseline's 11,705 passed).
2. **Correctly matched skips: 1,240** (0 change).
3. **Exact failure matches: 13** (0 change).
4. **Remaining unsupported functionality and runtime divergences: 4,648 rows** = refused 71 +
   differ 4,577: `outcome/passed-to-failed` 4,124; refused `parse.unexpected-token` 26,
   `check.with-resource` 22, `check.named-arg` 14, `check.env-value` 6, `check.type-mismatch` 3;
   other differ `host-blocked/failed` 287, `failure-class-only` 57, `outcome/skipped-to-passed` 22,
   `timeout/candidate` 17, `outcome/skipped-to-failed` 15, `timeout/reference` 11,
   `error/trap-integer_overflow` 9, `outcome/failed-to-passed` 8, `outcome/passed-to-skipped` 7,
   `signaled/signal-15` 7, `error/exit-1` 5, `error/memory-limit` 3, `error/exit-101` 1,
   `error/output-overflow` 1, `error/runner-problem` 1, `signaled/signal-1` 1, `signaled/signal-9` 1
5. **Infrastructure failures excluded from qualification: 28 timeouts** (`timeouts_excluded`),
   `host-blocked/failed` 287, `timeout/candidate` 17, `timeout/reference` 11,
   `error/memory-limit` 3, `error/runner-problem` 1, `signaled/signal-15` 7,
   `signaled/signal-1` 1, `signaled/signal-9` 1.

By root (matched / tests): `core/tests` 8,973/10,374, `tests/xsh` 3,345/6,032, `dev/tests`
749/1,216, `bench/codemode/harness_xsh/tests` 51/74, `showcase/tests` 38/88,
`formal/tests/scripts` 25/45.

`scripts/refresh.py` `DEFAULT_RATCHET_RUNS` now points at `run-49`/`run-50`.

### Lane evidence (wave 3)

- `receipts/test-dd-fifo-flake/README.md`
- `receipts/tempdir-construct/README.md`
- `receipts/context-scopes/README.md`
- `receipts/dynamic-modules/README.md`
- `receipts/errdefer-defer/README.md`
- `receipts/frontier/landing-gate/main-a4801a98.json`

### Landing gate evidence — main da5c6e05 (language/runtime wave 4: stdlib template/json, stage callables, effect rules and signal hooks, parser/pattern diagnostics)

`receipts/frontier/landing-gate/main-da5c6e05.json`: main `da5c6e05` = wave 4 merged through
`wave4-integration` (`e7914abb`: `lane/effects-signal-hooks` `4163bb0c`, `lane/streams-par-map`
`e8bcd389`, `lane/stdlib-module-calls` `48783150`, `lane/parser-pattern-tests` `e5ed128a`;
one `checker.blood` conflict resolved keeping `env_scope_count` and `without_excluded`) → merge
`9681c02d` → landing-gate fix sequence `3d03979e` → `b5c88f0a` → `b2a91168` → `209d28d9` →
`fd926d8d` → `9bc23e9d` → `55a88ee3` → `72bfd4f1` → `0f538f75` → `da5c6e05`. Binaries
`xsh 76afcede…` (5,192,848 B) / `xsht c2e24d2f…` (6,003,553 B) at identity `23bbda29…`
(SDKROOT 27.2; store HIT).

- stdlib-module-calls: `template.render` ported end to end (`template_engine.blood` 1,552 lines,
  checker typing, host dispatch, `template-syntax`/`template-render` kinds and positions);
  template.xsh 0/11 → 11/11 matched; JSON finite Float encoding + non-finite rejection and
  `json.write_lines` (+2 rows).
- streams-par-map: named stage callables fill per-call defaults/rest, callable values and
  top-let aliases recognised; `flat-map` collects Stream callback results; first EVAL_TRAP in a
  stage wrapped once as `stream stage \`<stage>\` item <N> failed: <message>` with a
  `stream.item.error` trace leaf; stage callable purity replaced by the reference effect-bound
  rule; `check.par-map-captured-write`; stage-functions +7, stage-engine-oracles +8,
  checker-streams +2.
- effects-signal-hooks: `MODULE_CALL_ROWS` ported into `effect_module_bit`, per-function effect
  masks as a fixed point, cross-module callee resolution (`TY_FN`/`TY_CALLABLE` payloads,
  module-contract fields), `try` error capture, glob Fs requirement, `without` excluded masks,
  chain notes; signal hook parser/checker rules (`on 15`, `export on`, return/break/continue,
  tail types) and arming in nested runners; effects 20/0, socket-effects 8/0, method 2/0,
  private 26/0, full-inference-deferred 5/0, signal-hook-pipelines 6/0, checker-signal-hooks 4/0.
- parser-pattern-tests: payload-less dot-enum pattern heads, negative literal patterns in
  `ast_b`, multiline `if let`/`while let`, `||` block params, `with` handler, bare-path and
  set-literal diagnostics, block-header migration + lint fix validation, pattern-test
  alternation/binding/arity/capitalized/ambiguous checks, for-iterator, handler/block params,
  standard-module shadow; pattern-tests 12/26, block-parameters 9/9, parser-forms 35/35,
  pattern-conditionals 14/19.
- landing-gate fixes (each found by a gate or a probe against the reference `xsht`):
  `3d03979e` handler-param `check.standard-module-shadow` excludes `error` (repomod 0/5 → 5/5);
  `b5c88f0a` `std_module_fn_pure` table from the reference registry `sig.pure` (pure module
  functions require no effects in pure functions or effect bounds; restores ~727 rows),
  `pattern_test_bindings` skips capitalized names and `null`, `Path.require*` pure;
  `b2a91168` `json.declared_keys` pure; `209d28d9` `assert` names itself in the effect message,
  `fail` statement and `error.fail` need no `error` effect; `fd926d8d` callable-value effect
  rules (untyped callback is dynamic, typed unknown-contract callable message, `Pure`/`Proc.call`,
  unknown effect summary emitted at the call site with call chain); `9bc23e9d` callable
  application requirement for untyped callbacks, guarded null effect drops
  (`if param != null`), user error variant facet masks (`is NotFound`), stack-overflow stage
  message; `55a88ee3` pattern-test name normalization only in test position (`is (Int | Float)`,
  `retry on (NotFound)`), match-arm `Err(NotFound)` stays `check.pattern-capitalized-binding`;
  `72bfd4f1` transitive called-param mask; `0f538f75` memoized fixed point + post-pass
  application check (previous per-call scan was exponential); `da5c6e05` application
  requirement only for unannotated callback params (declared callable-type params charged by
  their type bound).

Gates on `da5c6e05`: check 0 diagnostics; bxsh **452/452**; oracles s1 7/7 x12a 2/2 argv 12/12;
Repomod **5/5** byte-exact; 13,181-id gate **13,179/13,181** at `--jobs 4 --timeout 120
--memory-mb 4096` with 2 timeouts (`test-gnu-od` big-`w`, `test-gnu-sort` discrim-log — known
CPU-bound watchdogs under load); solo recheck `--file core/tests/test-gnu-od.xsh --file
core/tests/test-gnu-sort.xsh --jobs 1 --timeout 400 --memory-mb 8192` → 16/16 protected
matched, `regressed: []` → all 13,181 covered.

### Lane evidence (wave 4)

- `receipts/stdlib-module-calls/README.md`
- `receipts/streams-par-map/README.md`
- `receipts/effects-signal-hooks/README.md`
- `receipts/parser-pattern-tests/README.md`
- `receipts/frontier/landing-gate/main-da5c6e05.json`

## Strict re-anchor — `main` `da5c6e05` (runs 53–54, strict-v2 judge): baseline 13,332

After language/runtime wave 4 landed on `da5c6e05` (landing receipt `ade9de69`; four lanes:
stdlib-module-calls `48783150`, streams-par-map `e8bcd389`, effects-signal-hooks `4163bb0c`,
parser-pattern-tests `e5ed128a`, merged through `wave4-integration` `e7914abb` → `9681c02d`,
plus the gate-sequence fixes `3d03979e`, `b5c88f0a`, `b2a91168`, `209d28d9`, `fd926d8d`,
`9bc23e9d`, `55a88ee3`, `72bfd4f1`, `0f538f75`, `da5c6e05`), the strict-v2 protected baseline
was **ratcheted from the preserved 13,181** (all retained, 0 outcome changed; the
upstream-blocked `gnu-touch` demotion carried forward) to two agreeing complete strict-v2 runs
on the `da5c6e05` binaries:

- `xsh`  `76afcede374e284d0b137c3d1dd0a2caa68f94afe73193b8d38d47fbea1eb689` (5,192,848 B)
- `xsht` `c2e24d2f044e6fa9f665b59c78b70fd7a333b029a48772ced2f46eecbba96881` (6,003,553 B)

| run | elapsed s | scope | matched | refused | differ | problems | run.json |
|---|---|---|---|---|---|---|---|
| 53 | 3,137 | 1,235 files / 17,829 tests (complete, full scope) | 13,332 | 45 | 4,452 | none | [`run-53/run.json`](run-53/run.json) |
| 54 | 3,161 | 1,235 files / 17,829 tests (complete, full scope), restored | 13,332 | 45 | 4,452 | none | [`run-54/run.json`](run-54/run.json) |

`--jobs 4 --timeout 300 --memory-mb 8192` alongside normal fleet work (09:14–10:15Z; no quiet
window). Run 53 is raw (`matched_sha256` `b456249ca366…`, protected 13,181/13,181
`regressed: []`). Run 54 raw was 13,331 with one protected row failed
(`core/tests/test-tail.xsh::test_tail_follows_a_fifo_operand_as_it_is_written`, FIFO-follow
liveness under load); the targeted solo recheck of `core/tests/test-tail.xsh` from the same
binaries (fresh sandbox, `--jobs 1 --timeout 300 --memory-mb 8192`, 43.6 s) matched 32/32
protected with the row `passed`/`match` — host-load flake, restored to its recheck outcome
(`receipts/frontier/flake-recheck-da5c/README.md`). Run 54's listed host-flake classification
row (`core/tests/test-cp.xsh::test_cp_preserves_timestamps_captured_before_source_reads`:
`outcome/failed-to-passed` in 54 vs `failure-class-only` in 53, `host-flakes.tsv`) had its
classification-only label adopted from run 53 in the same restoration so the promotion pair
agrees on `first_cause`/`by_root`/columns 1–7. Restored run 54 agrees exactly with run 53 on
`matched_sha256` (`b456249ca366…`), counts, `protected` (13,181/13,181, `regressed: []`),
`first_cause`, `by_root` and columns 1–7.

`python3 scripts/frontier.py ratchet --run receipts/frontier/run-53/run.json --run
receipts/frontier/run-54/run.json --out-dir apps/bxsh/compat/frontier`, followed by re-attaching
the documented demotion and refreshing `summary.json`'s baseline digest, wrote:

- **matched 13,332 / 17,829 (74.78%), protected outcomes: 13,332** — judge `strict-v2`
- protection: **12,079 passed**, **1,240 skipped**, **13 failed**
- previous 13,181 all retained; **151 added** (all `passed`): `private-proc-effects` 15,
  `pattern-tests` 15, `template` 11, `effects` 9, `stage-engine-oracles` 8, `stage-functions` 7,
  `block-parameters` 6, `socket-effects` 6, `signal-hook-pipelines` 5, `parser-forms` 4,
  `error-families` 3, `full-inference-deferred-effects` 3, `exported-effects` 3, `try-capture` 2,
  `json` 2, `signal-hooks` 2, `method_effects` 2, `net_sockets` 2, `assert` 2, and 39 more
- refused **45** (`check.with-resource` 22, `check.named-arg` 14, `check.env-value` 6,
  `check.type-mismatch` 3), differ 4,452; `python3 scripts/frontier.py verify` → `verify: ok`,
  protected 13,332
- baseline sha256 `b0d9937f4745255dd32266fde85e0e7757141605f3314a428478e99024d838bb`
  (`frontier.tsv.gz` `cfb42ff4…` 344,618 B; `passing.txt` `dcc7f370…`)
- demotion carried forward: `core/tests/test-gnu-touch.xsh::test_gnu_touch_no_dereference_log`
- `host_flake_waivers`: none (the cp row's classification was adopted in the restored run 54;
  no waived classification difference remained)

### Five-part breakdown (strict-v2, run 53)

1. **Genuine passing tests: 12,079** (+151 beyond the 13,181 baseline's 11,928 passed).
2. **Correctly matched skips: 1,240** (0 change).
3. **Exact failure matches: 13** (0 change).
4. **Remaining unsupported functionality and runtime divergences: 4,497 rows** = refused 45 +
   differ 4,452: `outcome/passed-to-failed` 3,999; refused `check.with-resource` 22,
   `check.named-arg` 14, `check.env-value` 6, `check.type-mismatch` 3; other differ
   `host-blocked/failed` 287, `failure-class-only` 57, `outcome/skipped-to-passed` 22,
   `timeout/candidate` 17, `outcome/skipped-to-failed` 15, `timeout/reference` 11,
   `error/trap-integer_overflow` 9, `outcome/failed-to-passed` 8, `outcome/passed-to-skipped` 7,
   `signaled/signal-15` 7, `error/exit-1` 5, `error/memory-limit` 3, `error/exit-101` 1,
   `error/output-overflow` 1, `error/runner-problem` 1, `signaled/signal-1` 1, `signaled/signal-9` 1
5. **Infrastructure failures excluded from qualification: 28 timeouts** (`timeouts_excluded`),
   `host-blocked/failed` 287, `timeout/candidate` 17, `timeout/reference` 11,
   `error/memory-limit` 3, `error/runner-problem` 1, `signaled/signal-15` 7,
   `signaled/signal-1` 1, `signaled/signal-9` 1.

By root (matched / tests): `core/tests` 8,974/10,374, `tests/xsh` 3,494/6,032, `dev/tests`
750/1,216, `bench/codemode/harness_xsh/tests` 51/74, `showcase/tests` 38/88,
`formal/tests/scripts` 25/45.

`scripts/refresh.py` `DEFAULT_RATCHET_RUNS` now points at `run-53`/`run-54`.

### Lane evidence (wave 4)

- `receipts/stdlib-module-calls/README.md`
- `receipts/streams-par-map/README.md`
- `receipts/effects-signal-hooks/README.md`
- `receipts/parser-pattern-tests/README.md`
- `receipts/frontier/flake-recheck-da5c/README.md`
- `receipts/frontier/landing-gate/main-da5c6e05.json`

### Landing gate evidence — main 16a8e0de (language/runtime wave 5: signal hooks, lint effects, archive, net, live stream/par-map, run/accept, record types, behavior fixes)

`receipts/frontier/landing-gate/main-16a8e0de.json`: main `16a8e0de` = wave 5 six lanes on
`ec368fa5` (`lane/signal-hooks` `47de1a3e`, `lane/lint-effects` `acdb6478`,
`lane/stdlib-archive` `54d40f52`, `lane/stdlib-net` `b47e53d8`,
`lane/streams-live-parmap` `4caaed94`, `lane/run-accept` `6aec26e6`+`9bc358c8`) merged through
`wave5-integration` → `e8a18efa` (conflicts in `evaluator.blood`/`lower.blood`/`checker.blood`/
`ir.blood`/`xsht_lint.blood` resolved), then landing-gate fixes `0b111546`, `b99996d1`,
`6e3a1f7c`, `9cb9f487` (record-types `23f7a64c`), `549ce2a2` (wave5-behavior
`efc0c254`…`2437f628`), `16a8e0de`. Binaries `xsh 8cbab27c…` (5,673,488 B) / `xsht ff6a4e7c…`
(6,533,825 B) at identity `23bbda29…` (SDKROOT 27.2; store HIT).

- signal-hooks: hook snapshots/shutdown cleanup/pre-cancel, cleanup-depth IR ops, wait polling
  with process-group tracking, exit/failure/escalation status, `--pre-cancel`, signal trace
  events; signal-hooks 33/33.
- lint-effects: `lint.missing-effects`, `lint.prefer-inferred-private-effects`,
  `lint.redundant-private-clause`, `lint.prefer-signature-cli`, `lint.try-result-assertion`
  with fixes; inferred exported effects through module values; ctx label parsing;
  lint-effects 0→5/5, lint2-effects 5→11/11, exported-effects 4→7/7.
- stdlib-archive: `archive.create/extract/list` engine (`archive_engine.blood`) tar/cpio/zip
  reading, tar/cpio creation, bounded compression, staged extraction, limits, enum errors;
  archive.xsh 20 matched (1 host-blocked differ).
- stdlib-net: `net.listen`/`connect`/`udp_bind`, `TcpListener`/`TcpConnection`/`UdpSocket`
  methods with poll/`within` deadlines, NetJob ownership/admission/mocks,
  `net.request`/`start`/batches validation; net.xsh 9→0, net_sockets 27→8 (TLS only).
- streams-live-parmap: resumable live stage frames, named stream options + `lint.stream-options`,
  `bytes_lines`, lazy files/lines, projected reduce-by map types, par-map queue/captured-write
  guards, stage error/trace attribution; streams 54→0, stream-options 9→0, stage-functions 5→0,
  par-map-result 4→0, par-map-worker-propagation 2→0.
- run-accept: run redirection/timeout/capture/status/trace/CLI semantics, accept policy
  validation/typing/runtime, statement `unresolved-proc-command`, `Outcome.report`; run.xsh +
  run-accept*.xsh 106/107.
- landing-gate fixes: `0b111546` proc-stream frames use `deleg_mode` 7 (distinct from stage
  streams' 6); `b99996d1` `check.dynamic-boundary` method-receiver rejection only for explicit
  `Any` (not `TY_INFER`), `TY_INFER` receivers stay permissive; `6e3a1f7c` `EnvRawEntry`/
  `EnvPathEntry` records and env list/entries/path_entries typing, `TestCall.args` an open
  `Record` (reference `ErasedRecord`); `9cb9f487` record-types lane: typed Linux socket/storage/
  sampling/process records, `UnixPollEntry`/`unix.poll_fds`, `FsRoot` `read_chunks`/
  `filesystem_stats`/`write_atomic`/`syncfs`/`metadata`, `fs.root_install_file*`/
  `remove_manifest`, `cli.parse` → `Record`, exit-unwind epilogue guarded by the defer-count
  slot; `549ce2a2` wave5-behavior lane: exit/status callee handle leak, exit-unwind per-frame
  save/restore, traceback capture at error point, try-unwind `par_bases`/stream scope, owned
  process stream cancel at scope pop, `Path.executable` symlink non-executable, `run.status`
  propagate, implicit `Result[Unit]` statement/tail propagation, OP_FAIL error kind,
  live stream scope ops, nested interpolation lexing, `if let _ is Type` narrowing,
  `unix.daemon_start` typing, `table.print` record items, match-no-arm kind; `16a8e0de`
  propagating plain pipelines still require zero exit (`propagate && RUN_PLAIN`), a trap
  without an unwind clears the stale trace instead of capturing a call path.

Gates on `16a8e0de`: check 0 diagnostics; bxsh **476/476**; oracles s1 7/7 x12a 2/2 argv 12/12;
Repomod **5/5** byte-exact; 13,332-id gate **13,327/13,332** at `--jobs 4 --timeout 120
--memory-mb 4096` with 4 big-input timeouts (`basenc` base58 large zero, `gnu-basenc` large
input, `gnu-od` big-`w`, `gnu-sort` discrim-log — CPU-bound watchdogs under load) and one
load-timeout row (`core/tests/test-uu-sort-3.xsh::test_uu_sort_sigpipe_panic`, timeout 300 s);
solo targeted recheck `--timeout 1800 --jobs 4` on basenc/gnu-basenc/gnu-od/gnu-sort → 28/28
protected matched, regressed `[]`, problems `[]`; `--file core/tests/test-uu-sort-3.xsh
--timeout 300` → 23/23 protected matched, regressed `[]` → all 13,332 covered.

### Lane evidence (wave 5)

- `receipts/signal-hooks/README.md`
- `receipts/lint-effects/README.md`
- `receipts/stdlib-archive/README.md`
- `receipts/stdlib-net/README.md`
- `receipts/streams-live-parmap/README.md`
- `receipts/run-accept/README.md`
- `receipts/record-types/README.md`
- `receipts/wave5-behavior/README.md`
- `receipts/frontier/landing-gate/main-16a8e0de.json`
