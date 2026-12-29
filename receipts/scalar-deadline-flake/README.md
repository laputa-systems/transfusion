# Scalar deadline flake: `within` expiry leaked out of callee frames

## Scope

macOS arm64 (`aarch64-apple-darwin`) only; no Linux/musl claim. One lane fixing
the non-protected flake
`tests/xsh/scalar-routes-live-contexts.xsh::test_deadline_expires_during_a_scalar_helper_loop`
(pair 35–36 on main `6971e39d`: runs a and b `differ outcome/passed-to-failed`;
tiebreak run c matched). Base: `1ea05535` on `lane/scalar-deadline-flake`,
worktree `.work/wt/scalar-deadline-flake`.

Build used shared verified dev store entry
`/Users/josh/repos/laputa-systems/transfusion/.work/cache/devbuild/entries/23bbda29cabbb774133e1eae8dc5eb7200ef6efbce6c4a430de88f5794247ca0`
(identity `23bbda29cabbb774133e1eae8dc5eb7200ef6efbce6c4a430de88f5794247ca0`,
store HIT) with
`SDKROOT=/Applications/Xcode.app/Contents/Developer/Platforms/MacOSX.platform/Developer/SDKs/MacOSX.sdk`.

Final binaries (worktree `.work/chain/out`, identical sha256 before/after the
final `apps/build` resync):

- `xsh` `47f164b27f4ff6d226b1bd6d7a118660c1513d75d6f0e33ae40d1fd3bb02b309`
  (4,828,144 B)
- `xsht` `a2d3e8f48890909f383cf21de694ad24b44a361a4229a87b350918cdf8eb546d`
  (5,456,881 B)

## Root cause

`apps/bxsh/src/evaluator.blood` checks `within` deadlines at the top of both
evaluation loops (`Machine.eval_fn` and `Machine.eval_fn_host`, one for script
execution and one for host/test execution). On expiry:

- if the current frame is the `within` owner (`within_depths[top] == m.depth`),
  the loop jumps directly to the timeout handler (emits `OP_WITHIN_POP` +
  `OP_WITHIN_TIMEOUT`, giving `Err(Timeout("did not finish within 50ms"))`);
- otherwise (callee frame) it sets `m.code = EVAL_WITHIN` and breaks.

The bug was in callee unwinding. In the test body the deadline expires inside
the `step(i)` helper frame at depth `D+1` while the `within` is owned by the
test frame at depth `D`. The callee returned with `m.code = EVAL_WITHIN`, and
the caller's `OP_CALL_FN` site did:

```
if m.code != 0u8 || m.exited { break }
```

so the owner frame exited its loop instead of reaching its own loop-top
`EVAL_WITHIN` handler. Its epilogue then truncated the `within` stacks down to
the frame-entry depth, and the evaluator returned status `EVAL_WITHIN` (4) with
an empty message. `xsh` maps that to exit 3 with an empty stderr line; the
`xsht` test runner reports it as a failed test. Whether the deadline tick
landed in the callee (`step`) or in the owner loop was a timing coincidence
(about 45% failure solo on the exact id), which is why pair runs a/b failed and
run c matched. The failure was **not** the loop finishing under 50 ms: failing
runs still took ~60–80 ms total, and the probe showed `EVAL_WITHIN` leaking as
exit 3 rather than `Ok(value)`.

The reference `xsht` passed the exact id 5/5 solo (130–220 ms wall).

## Changes

- `apps/bxsh/src/evaluator.blood`
  - Added `Machine.within_expired_here()`: true when `m.code == EVAL_WITHIN`
    and the top `within` depth equals the current frame depth. Both loops' top
    checks now use it.
  - At every nested-evaluation site in both loops that can observe
    `EVAL_WITHIN` from a callee (call, call-value, spread call, module call,
    method call, stream next/cancel/yield), the owner frame now `continue`s to
    the loop-top handler instead of breaking out: `if m.within_expired_here()
    { continue }`. Intermediate frames still break and unwind with their
    `within` stack entries intact, so the timeout unwinds deterministically to
    the owning frame's timeout handler regardless of where the ms tick lands.
    `OP_CALL_FN`/`OP_CALL_VALUE`/`OP_CALL_VALUE_SPREAD` also keep `m.exited` as
    a break before the `within` check.
- `apps/bxsh/tests/deadline_tests.blood` (new, 3 tests)
  - `deadline_within_interrupts_scalar_loop_reliably`: runs the regression
    body (`within 10ms { var total = 0; for i in range(20000000) { total +=
    step(i) }; total }`, `assert timed_out(result)`) 12 times through
    `eval_fn_entry_test` with the real wall clock; asserts `EVAL_OK`, clean
    store, `peak_live < 2048`, `elem_capacity < 2048` each time (bounded
    memory while interrupted).
  - `deadline_within_interrupts_nested_helper_frames_reliably`: same, but the
    `within` body calls a `spin` helper that loops over `step(i)`, exercising
    two callee frames unwinding to the owner; 8 runs.
  - `deadline_within_returns_result_when_body_finishes`: positive control;
    `within 500ms { 40 + 2 }` returns `Ok(42)`.

## Before/after

| measurement | before (base `1ea05535` binaries) | after (this branch) |
|---|---:|---:|
| exact id solo runs | 5 failed / 11 (45%) | **10/10 passed (0 failed)**, 63–64 ms/run (first 134 ms) |
| xsh probe script (`within 50ms` loop, prints `Err.message`) | 8 `EVAL_WITHIN` leak exits (exit 3, empty stderr) / 33 (24%) | 12/12 printed `the block did not finish within 50ms`, exit 0 |
| reference `xsht` exact id solo | 5/5 passed (130–220 ms) | n/a |
| pair 35–36 recorded frontier runs | 2/3 failed (a, b differ; c match) | targeted file run: row `passed`/`passed` `match` twice |
| new bounded-memory regression tests | would fail (~45% per loop; 20 loops) | 3/3 tests pass in `test bxsh` |

## Verification (commands and exact results)

Build (store HIT `23bbda29…`, `ok`):

```sh
env HOME="$PWD/.work/home" TMPDIR="$PWD/.work/tmp" \
  XDG_CACHE_HOME=<MAIN>/.work/cache TRANSFUSION_CACHE=<MAIN>/.work/cache \
  TRANSFUSION_TMP="$PWD/.work/tmp" TRANSFUSION_DEV_STORE=<MAIN>/.work/cache/devbuild \
  BLOOD_COLOR=never \
  SDKROOT=/Applications/Xcode.app/Contents/Developer/Platforms/MacOSX.platform/Developer/SDKs/MacOSX.sdk \
  sh bootstrap/buildlib-tasks build.xsh run apps/build
```

- `stage4 --db .work/chain/db-deadline-check --json check`:
  `ok: true`, `diagnostics: []` (`.work/tmp/check.json`).
- `stage4 --db .work/chain/db-deadline-test --json test bxsh`:
  `ok: true`, `exit_code: 0`, `executed: 420`, `passed: 420`, `failed: 0`,
  `skipped: 0`, `refused: 0`; includes
  `deadline_within_interrupts_scalar_loop_reliably`,
  `deadline_within_interrupts_nested_helper_frames_reliably`,
  `deadline_within_returns_result_when_body_finishes`
  (`.work/tmp/test-bxsh.json`).
- Oracles (`scripts/oracle.py verify` from `<MAIN>`, `--candidate-dir
  <WT>/.work/chain/out`, `--reference-dir <MAIN>/.work/ref`, `--build-record
  receipts/oracle/build/reference-build.json`, `--sanitize-receipts`):
  - s1 (`apps/bxsh/parity/selection.tsv`): `pass: true`, `match: 7`,
    `problems: []` (`.work/tmp/ov-s1.json`).
  - x12a (`apps/bxsh/parity/x12a-selection.tsv`,
    `receipts/TRF-23/reference-set.json`): `pass: true`, `match: 2`,
    `problems: []` (`.work/tmp/ov-x12a.json`).
  - argv (`apps/bxsh/parity/x10cli-argv-selection.tsv`,
    `receipts/TRF-39/argv-reference-set.json`): first attempt
    `x10cli-argv-dashdash-a-dash-b` reported `invalid-reference`
    (`reference-drift`/`reference-setup-error`), rerun `pass: true`,
    `match: 12`, `problems: []` (`.work/tmp/ov-argv2.json`; first attempt
    `.work/tmp/ov-argv.json`).
- Exact id solo 10× (`cd .work/tmp/case && .work/chain/out/xsht test
  --exact-id tests/xsh/scalar-routes-live-contexts.xsh::test_deadline_expires_during_a_scalar_helper_loop`):
  10/10 `test result: ok. 1 passed; 0 failed; 0 skipped`, 63–64 ms/run
  (measured via `date +%s%N`; cold run 134 ms).
- Targeted frontier of `tests/xsh/scalar-routes-live-contexts.xsh` twice
  (identical candidate binaries), from `<WT>`:

  ```sh
  env HOME="$PWD/.work/home" TMPDIR="$PWD/.work/tmp" BLOOD_COLOR=never \
    python3 <MAIN>/scripts/frontier.py run \
      --candidate "$PWD/.work/chain/out/xsht" \
      --candidate-xsh "$PWD/.work/chain/out/xsh" \
      --source <MAIN>/.work/xsh-ref \
      --baseline <MAIN>/apps/bxsh/compat/frontier/baseline.json \
      --file tests/xsh/scalar-routes-live-contexts.xsh \
      --jobs 1 --timeout 300 --memory-mb 8192 \
      --out-dir "$PWD/.work/tmp/targeted-final-<1|2>"
  ```

  Both runs: `tests: 4`, `matched: 2`, `differ: 2`, `problems: []`,
  `protected.regressed: []`, target row
  `passed` / `passed` / verdict `match` twice. The two remaining differs are
  unchanged pre-existing non-protected diffs from pair run-a:
  `test_owned_children_cancelled_or_exiting_during_computation_are_observed`
  (`bxsh.unsupported: unsupported module call process.wait_any`) and
  `test_signal_hook_runs_during_a_scalar_helper_loop` (`test.expect` assertion).
- Related `within` files checked once
  (`tests/xsh/signal-hook-pipelines.xsh`,
  `tests/xsh/in-place-value-operations.xsh`):
  `test_a_deadline_expiring_inside_a_callback_pipeline_reports_timeout` and
  `test_deadline_interrupts_a_loop_over_value_operations` both `match`;
  `test_scanned_values_under_deadline_pipeline_and_signal_hook` still fails
  with the same `test.expect` assertion as pair run-a (unchanged, not a
  regression).

## Gaps

- macOS arm64 only; no Linux/musl qualification.
- No full landing gate (10,893 protected ids) was run by this lane; that stays
  with the captain's pair. The targeted file contains 0 protected ids, so
  `protected.in_scope = 0` and `protected.regressed = []` is trivially true for
  these runs; it verifies the flaky non-protected row, not protected coverage.
- The deadline check still polls `xa_now_ms` per instruction; this change makes
  the *unwind* deterministic rather than changing check cadence. The failing
  outcome was a leaked `EVAL_WITHIN` status, not a loop completing under 50 ms.
