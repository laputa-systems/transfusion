# within-nested-deadline — nested `within` nearest deadline and sleep interruption

Lane `lane/within-nested-deadline`, from `origin/main` `3ec338a5`.
Toolchain store HIT identity
`23bbda29cabbb774133e1eae8dc5eb7200ef6efbce6c4a430de88f5794247ca0` (SDKROOT pin per `docs/toolchain.md`).

## Root cause

`tests/xsh/within.xsh::test_within_nearest_deadline_wins` flaked because:

1. The `time.sleep` module call (`apps/bxsh/src/evaluator.blood`, `call_module_host`)
   slept its full duration in 10 ms slices without looking at any open `within`
   deadline. `time.sleep(30s)` inside an inner `within 50ms` nested in an outer
   `within 30s` therefore ran for 30 s, by which time both deadlines had passed.
2. The evaluator loop-top deadline check looked only at the **innermost**
   (top-of-stack) deadline, not the nearest deadline across all open scopes. After
   the full 30 s sleep, the inner scope consumed its 50 ms deadline and reported
   `Timeout`; then the outer scope's 30 s deadline was re-checked and, depending
   on whether the wall-clock millisecond had advanced past the outer deadline
   (`>`), the outer scope sometimes also timed out, failing
   `assert outer == Ok(true)` (the flake; recorded baseline detail:
   `AssertionError.Failed: assertion failed: outer == Ok(true)`).
3. The second half of the test requires the nearest deadline (minimum across the
   stack, outermost on ties) to win: `within 50ms { within 30s { time.sleep(30s) } }`
   must end the outer scope and discard the inner scope without the inner
   reporting a timeout.

The same missing sleep interruption made the non-protected baseline row
`tests/xsh/within.xsh::test_within_stops_a_sleep_and_reports_timeout` fail its
`time.now() - started < 10000` assertion after a 30 s sleep (and likewise
`test_within_is_not_retried_from_inside`).

## Changes

`apps/bxsh/src/evaluator.blood`:

- Added `XA_WITHIN_NONE_MS` sentinel, `Machine.within_nearest_deadline` (nearest
  open deadline for sleep clamping), `Machine.within_nearest_due` (earliest
  passed deadline, lowest index/outermost on ties, matching the reference
  `choose_due_within_deadline` semantics), and `Machine.within_take_due_target`
  (discard scopes nested inside the expired scope, mark its deadline consumed,
  and return its timeout handler so the existing `WITHIN_POP` in that handler
  removes the scope itself).
- Both evaluator loop tops (`eval_fn`, `eval_fn_host`) now check the nearest
  due deadline across the stack instead of only the top-of-stack entry, with
  `>=` comparison (the reference uses `now >= at`). `within_expired_here` still
  only lets the frame at the recorded owner depth resume, preserving the
  `a57363db` `EVAL_WITHIN` unwind behaviour for callee frames and the protected
  scalar-helper deadline row.
- `call_module_host`'s `time.sleep` loop now checks the nearest open `within`
  deadline each slice, clamps its pause chunk to the remaining time before that
  deadline, and returns `Ok(unit)` early once the deadline is reached so the
  enclosing loop-top check performs the jump/unwind. No deadline checking was
  added to unrelated host waits.

`apps/bxsh/tests/deadline_tests.blood`:

- `deadline_within_nested_inner_deadline_wins_reliably`: 10 iterations of
  `within 2s { let inner = within 20ms { time.sleep(10s); 1 }; ... }`, asserting
  the inner reports `Timeout` with `"did not finish within 20ms"`, the outer is
  `Ok(true)`, and wall time is `< 1000ms`.
- `deadline_within_nested_outer_deadline_wins_reliably`: 10 iterations of
  `within 20ms { let inner = within 2s { time.sleep(10s); 1 }; inner_reported = true; ... }`,
  asserting the outer reports `Timeout` with `"did not finish within 20ms"`,
  `inner_reported == false`, and wall time is `< 1000ms`.
- Both assert the evaluator value store stays clean and below its live/capacity
  bounds.

## Numbers

Build/check:

- `apps/build`: store HIT `23bbda29…`, `xsh` and `xsht` built, rc=0.
- `stage4 --json check`: `ok: true`, `diagnostics: []` (bxsh, bxsht, compress,
  formats, unicode, xz).

Tests:

- `stage4 --json test bxsh`: `picked=423 executed=423 passed=423 failed=0 skipped=0 refused=0`.
- `-k deadline_within`: `picked=5 executed=5 passed=5 failed=0`.
- Oracles: s1 `7/7 match`, x12a `2/2 match`, argv `12/12 match`, all with
  `problems: []`.
- `tests/xsh/within.xsh::test_within_nearest_deadline_wins` solo 20× via
  candidate `xsht test --exact-id`: **20/20 passed**, min 0.194 s, max 0.208 s,
  mean 0.200 s. Before: recorded pair 41–42/43–44 failures were 2/5 runs
  (`outcome/passed-to-failed`, `outer == Ok(true)`); the old code slept the full
  30 s per `time.sleep(30s)` occurrence.
- `tests/xsh/within.xsh::test_within_stops_a_sleep_and_reports_timeout` solo:
  passed in 0.06 s (was failing on the 30 s sleep).
- Protected `statement-driver.xsh` (29 rows) + `scalar-routes-live-contexts.xsh`
  (2 rows, including `test_deadline_expires_during_a_scalar_helper_loop`) run
  via `xsht test --exact-ids-file`: `31 passed; 0 failed; 0 skipped`.
  `within.xsh::test_within_preserves_eager_range_order_and_endpoints` also
  passed directly.

Targeted frontier on `tests/xsh/within.xsh` (`--baseline baseline.json --jobs 4
--timeout 300 --memory-mb 8192`, run twice):

| run | scope tests | match | differ | problems | protected in scope | protected matched | protected regressed |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 22 | 13 | 9 | [] | 10/12113 | 10 | [] |
| 2 | 22 | 13 | 9 | [] | 10/12113 | 10 | [] |

`frontier.tsv` rows for `tests/xsh/within.xsh` were byte-identical between runs.
`test_within_nearest_deadline_wins` is `match` / `passed` in both runs, and the
non-protected rows `test_within_stops_a_sleep_and_reports_timeout` and
`test_within_is_not_retried_from_inside` also turned from baseline `differ` to
`match` (3 additional matching rows in this file versus the committed baseline).

## Reproduction

Build (from the lane worktree; `<MAIN>` = main checkout):

```sh
env HOME="$PWD/.work/home" TMPDIR="$PWD/.work/tmp" XDG_CACHE_HOME=<MAIN>/.work/cache \
    TRANSFUSION_CACHE=<MAIN>/.work/cache TRANSFUSION_TMP="$PWD/.work/tmp" \
    TRANSFUSION_DEV_STORE=<MAIN>/.work/cache/devbuild BLOOD_COLOR=never \
    SDKROOT=/Applications/Xcode.app/Contents/Developer/Platforms/MacOSX.platform/Developer/SDKs/MacOSX.sdk \
    sh bootstrap/buildlib-tasks build.xsh run apps/build
```

Check/tests (in `.work/chain/apps-ws` with the pinned `stage4` entry):

```sh
ENTRY=<MAIN>/.work/cache/devbuild/entries/23bbda29cabbb774133e1eae8dc5eb7200ef6efbce6c4a430de88f5794247ca0
env BLOOD_STD_STORE="$PWD/../dev-std-store" BLOOD_OBJ_CACHE=0 BLOOD_NO_VERDICT_CACHE=1 \
    BLOOD_COLOR=never HOME="$PWD/../home" TMPDIR="$PWD/../tmp" \
    "$ENTRY/stage4" --db "$PWD/../db-within-check" --json check
env ... "$ENTRY/stage4" --db "$PWD/../db-within-test" --json test bxsh
env ... "$ENTRY/stage4" --db "$PWD/../db-within-test" test bxsh -k deadline_within
```

Targeted frontier (twice; also verified the protected statement-driver and
scalar-routes rows):

```sh
env HOME="$PWD/.work/home" TMPDIR="$PWD/.work/tmp" BLOOD_COLOR=never \
  python3 <MAIN>/scripts/frontier.py run \
  --candidate "$PWD/.work/chain/out/xsht" --candidate-xsh "$PWD/.work/chain/out/xsh" \
  --source <MAIN>/.work/xsh-ref \
  --baseline <MAIN>/apps/bxsh/compat/frontier/baseline.json \
  --file tests/xsh/within.xsh --jobs 4 --timeout 300 --memory-mb 8192 \
  --out-dir "$PWD/.work/tmp/frontier-within-1"
```

## Negative controls and gaps

- Protected `within` rows (eager range order/endpoints, text line breaks,
  computation deadlines, returns/timeout capture) and `scalar-routes-live-contexts`
  deadline rows stayed matched through both frontier runs and the 31-row exact
  protected run.
- Did not run the full 12,113-id landing gate or a full ratchet (captain owns
  the pair/sweeps; brief marks this optional). The targeted `within.xsh` run is
  a file-scoped receipt, not a complete frontier.
- Direct execution of the whole `statement-driver.xsh` file hangs on the
  unrelated non-protected signal test `test_empty_iterations_stop_at_a_signal`;
  protected rows were therefore verified by exact ID through the same candidate
  binary (31/31 passed).
- Other `within.xsh` rows remain `differ` for pre-existing, unrelated gaps
  (process/stream/expect features); this change does not claim them.
- Before-failure rate is taken from the recorded frontier pairs in the lane
  brief/baseline (2/5 runs); the old binary was not re-run 20× because each old
  run sleeps 30 s per `time.sleep(30s)`.
