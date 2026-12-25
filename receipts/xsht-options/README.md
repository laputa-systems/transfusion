# xsht test option contract: refuse or implement every parsed option

Scope: **macOS arm64 only** (`aarch64-apple-darwin`, Darwin arm64). This lane
makes `xsht test` refuse or implement every option its parser accepts, instead
of silently ignoring runner controls that the shared evaluator does not honor.
It does not change pins, `scripts/`, `locks/`, the frontier baseline, or the
merged `lane/xsht-test` / PR #27 behavior for optionless invocations.

## Problem fixed

`apps/bxsh/src/bxsht_runner.blood` parsed `-j/--jobs`, `--timeout`,
`--events-jsonl`, `--cov-json`, `--progress`, `--cov`, `--api`, `--nocapture`,
`--fail-fast` and `--keep-temp` by consuming their arguments and doing nothing;
missing values were accepted silently, `-j1` fell through as a FILTER and ran
zero tests with exit 0, and a requested option such as `--cov` or
`--events-jsonl` produced a normal passing run without its promised behavior.
An unknown short option was only rejected when it began with `--`.

Changes in `apps/bxsh/src/bxsht_runner.blood` (`xsht_test`, plus
`xs_positive_u64` and `xs_timeout_literal_ok`):

- `-j`/`--jobs` parses N once after all options, last occurrence wins (matching
  native). `-j 1` and `--jobs 1` are accepted and run the sequential evaluator
  as one worker (required by S1 `s1-test-declaration`). Missing N prints
  ``xsht: `xsht test --jobs` requires N``; zero/non-integer prints
  ``xsht: `--jobs` must be a positive integer``; any positive N other than 1 is
  refused with `xsht: bxsh.unsupported` and exit 2.
- `--timeout` validates presence and the native duration grammar (`<u64>ms|s|m|h`,
  `0`, or `none`) with the native invalid-value message; every valid value is
  refused with `xsht: bxsh.unsupported` because bxsh does not enforce test
  timeouts. Missing value prints
  ``xsht: `xsht test --timeout` requires DURATION``.
- `--events-jsonl PATH` and `--cov-json FILE` validate presence
  (`requires PATH` / `requires FILE`), check the native `--list`/`--list-json`
  conflicts for `--events-jsonl`, and otherwise refuse with
  `xsht: bxsh.unsupported` without creating the file.
- `--progress`, `--cov`, `--nocapture`, `--fail-fast` and `--keep-temp` refuse
  with `xsht: bxsh.unsupported`. `--api` without `--cov` prints the native
  ``xsht: `--api` requires `--cov` `` error; `--api --cov` refuses with
  `xsht: bxsh.unsupported`.
- Refusal happens after option syntax/conflict validation and before config
  loading, discovery, module diagnostics, or any test output. Any `-`-prefixed
  unrecognized argument (`-j1`, `--jobs=1`, `--timeout=30s`, `-`, `--`, `-z`,
  `--wat`) prints the native unknown-option message and exits 2.

## Inputs

| Input | Value |
| --- | --- |
| Base main SHA | `bcf031e1caf41554a90acff1f1d33c56e5f4f7f2` |
| Branch | `lane/xsht-options` (from `origin/main`) |
| Host | Darwin arm64 |
| Dev store entry | `<CACHE>/devbuild/entries/c580e06dc39b6550c04071477f3f0db493c24fd50b55a7bf7194e15fa868c770` |
| Store identity | `c580e06dc39b6550c04071477f3f0db493c24fd50b55a7bf7194e15fa868c770` |
| `stage4` | 41,742,035 B, SHA-256 `fc7812caebd233a66e066c2f31e897b6e431e97f6e432f02fb8704d0f7a75435` |
| `std_store_manifest_sha256` | `f644ab0b46cd11626f363c01de581f6512504cd9b3078c02d183e18acd6c28bb` |
| `std-store/sysroot.k2` | 9,049 B, SHA-256 `406c1d601230325576353580fb6dfc27002513f1512ac60c38565b01275b1d2a` |
| Reference `xsht` | `<COMMON>/.work/ref/xsht` (`8e283d2b…3eaecce7`, pinned XSH `6aa5a740`; probe comparison only) |
| Reference source tree | `<COMMON>/.work/xsh-ref` (pinned XSH `6aa5a740`; regression case only) |

## Build

Run from `<WT>` with both cache variables pointing at the common checkout's
`.work/cache` (linked worktrees need `TRANSFUSION_CACHE` so
`scripts/bootstrap-macho.sh` resolves the cached Buildlib runtime/modules):

```sh
export XDG_CACHE_HOME=<CACHE>
export TRANSFUSION_CACHE=<CACHE>
export HOME="$PWD/.work/home" TMPDIR="$PWD/.work/tmp" BLOOD_COLOR=never
sh bootstrap/buildlib-tasks build.xsh run apps/build
```

Result: `rc=0`, `dev-store HIT`
`c580e06dc39b6550c04071477f3f0db493c24fd50b55a7bf7194e15fa868c770`,
both builds `"ok":true`, total elapsed 46 s on the shared host. Outputs:

| Binary | Bytes | SHA-256 |
| --- | ---: | --- |
| `.work/chain/out/xsh` | 632,592 | `f0f1ddbd51dab30533e6bae7ccc5663348c038e11d678dc834ae03b3b6838092` |
| `.work/chain/out/xsht` | 897,393 | `e9fa0f7f3c73a5c036d950e8065c7e397d577e1aafe4b73ec082cd8e7129fe62` |

## Tests

Executable Blood tests added in `apps/bxsh/tests/xsht_options_tests.blood`
(5 tests using provided `MemFs`, `Stdio.Capture`, `Env.Test`):

- `xsht_test_jobs_one_is_accepted` — `-j 1`, `--jobs 1`, and native last-wins
  `-j 2 -j 1` run the selected test and print the normal `ok` report.
- `xsht_test_jobs_validation_and_refusal` — `-j 2`/`--jobs 2` refused with
  `bxsh.unsupported`; `-j 0`/`--jobs abc`/u64-overflow native positive-integer
  error; `-j` missing value error; `-j1`/`--jobs=1` unknown-option errors (not
  FILTERs).
- `xsht_test_timeout_option_refused_or_diagnosed` — `--timeout` for `30s`,
  `0`, `250ms`, `5m`, `2h`, and `none` refused; `--timeout wat`, `1m30s`, and a
  u64-overflow literal produce native duration errors; missing value error;
  `--timeout=30s` unknown option.
- `xsht_test_events_and_coverage_options_refused` — `--events-jsonl`,
  `--cov-json`, `--cov`, `--api --cov` refused and neither `ev.jsonl` nor
  `cov.json` created; `--api` requires-`--cov` error; list/list-json conflicts;
  missing PATH/FILE errors.
- `xsht_test_runner_flags_are_refused_before_selection` — `--progress`,
  `--nocapture`, `--fail-fast`, `--keep-temp` refused; `--cov` combined with a
  selected invalid module still prints only `bxsh.unsupported` (no `err[` and no
  stdout), proving refusal precedes selection and diagnostics.
- Unknown-option cases cover `-`, `--`, `-z`, and `--wat` as well as `-j1` and
  `--jobs=1`/`--timeout=30s`.

Command:

```sh
ENTRY=$(awk '$1 == "dev-store" && $2 == "HIT" { print $3 }' .work/chain/logs/dev-apps-build.log | tail -n 1)
STD_STORE="$PWD/.work/chain/dev-std-store"
DB="$PWD/.work/chain/db-libs-check"
(cd .work/chain/apps-ws && env BLOOD_NO_VERDICT_CACHE=1 BLOOD_STD_STORE="$STD_STORE" \
    BLOOD_OBJ_CACHE=0 "$ENTRY/stage4" --db "$DB" --json test bxsh)
```

Result: `rc=0`, `ok: true`, `picked: 45`, `executed: 45`, `passed: 45`,
`failed: 0`, `skipped: 0`, `refused: 0`, `omitted: 0`, `exit_code: 0`
(12 `ownership_*`, 6 `frontier_check_*`, 9 `x10cli_*`, 13 `xsht_*`
selection/config, 5 `xsht_test_*` option tests; fresh uncached run).

## S1 and regression verification

S1 oracle verification, run from `<WT>` with the candidate `.work/chain/out`
pair and the pinned reference binaries:

```sh
python3 scripts/oracle.py verify \
  --reference-dir <COMMON>/.work/ref \
  --candidate-dir .work/chain/out \
  --reference-record apps/bxsh/compat/reference/reference-set.json \
  --build-record receipts/oracle/build/reference-build.json \
  --receipt-dir .work/tmp/oracle-opt-verify \
  --path-receipts-dir .work/tmp/oracle-opt-verify/path \
  --scratch .work/tmp/oracle-opt-scratch \
  --out .work/tmp/oracle-opt-verify.json
```

Result: `rc=0`, `{"pass": true, "problems": [], "verdicts": {"match": 7}}`.
`s1-test-declaration` invokes `xsht test --exact-id ... -j 1` and matches the
pinned reference; direct comparison also shows candidate exit 0, `running 1
tests` / `... ok` / `test result: ok. 1 passed; 0 failed; 0 skipped`, reference
exit 0 with the same summary plus its millisecond suffix.

Exact-ID regression in a fresh tree of `<COMMON>/.work/xsh-ref` symlinks:

```sh
xsht test --exact-id \
  'tests/xsh/assertion-report-message.xsh::test_comparison_assertion_renders_optional_message_and_operands'
xsht test --exact-id \
  'tests/xsh/assertion-report-message.xsh::test_comparison_assertion_renders_optional_message_and_operands' -j 1
```

Both exit 0 with `running 1 tests`, the exact ID `... ok`, and `test result: ok.
1 passed; 0 failed; 0 skipped`.

## Negative controls

[`options-probe.log`](options-probe.log) records the candidate and pinned
reference `xsht` side by side on the same disposable fixture for every option
in scope:

- Implemented: `-j 1`, `--jobs 1`, and `-j 2 -j 1` (last wins) exit 0 on both.
- Explicitly refused by the candidate (exit 2, stdout empty, stderr
  `xsht: bxsh.unsupported`): `-j 2`, `--timeout 30s`, `--timeout 0`,
  `--timeout 250ms`, `--timeout 5m`, `--timeout 2h`, `--timeout none`,
  `--events-jsonl ev.jsonl`, `--cov-json cov.json`, `--progress`, `--cov`,
  `--api --cov`, `--nocapture`, `--fail-fast`, `--keep-temp`.
  Neither `ev.jsonl` nor `cov.json` is created by the candidate; the reference
  creates them.
- Shared input diagnostics matching the reference: missing
  `--jobs`/`--timeout`/`--events-jsonl`/`--cov-json` values, invalid
  `--jobs 0`, u64-overflow `--jobs`/`--timeout`, invalid `--timeout wat`,
  `--api` without `--cov`, `--events-jsonl` with `--list`, and unknown `-j1`,
  `-`, `--`, `-z`, `--wat`.

## Files changed

- `apps/bxsh/src/bxsht_runner.blood`
- `apps/bxsh/tests/xsht_options_tests.blood`
- `receipts/xsht-options/README.md`
- `receipts/xsht-options/options-probe.log`

## Deferred / gaps

- The refused options remain unimplemented in bxsh: test concurrency above one
  worker, wall-clock timeouts, lifecycle event JSONL, coverage output/API
  coverage, coverage JSON, progress reporting, output capture mode, fail-fast,
  and temporary-directory preservation. They now fail closed with exit 2
  instead of silently passing.
- Native default behavior without options (120 s timeout, CPU-count concurrency)
  remains different: bxsh has no wall-clock timeout and runs sequentially.
  `-j 1` matches the sequential runner.
- `--exact-ids-file` is still reported as an unknown `xsht test` option (not in
  this option list and previously unimplemented). The pre-existing candidate
  rule rejecting `--list`/`--list-json` with `--exact-id` is unchanged.
- No full frontier sweep or baseline ratchet was run in this lane; S1 verify and
  the bxsh package gate above were run.
