# Lane tier-a-status-kind

Base `aedaeff4`, branch `lane/tier-a-status-kind`. Fixes the Tier A
`status-kind: status was neither an exit nor a signal` defect (run-29
classification: 47 Tier A rows, `tests/xsh/statement-driver.xsh` 37 and
`tests/xsh/signal-hook-publication.xsh` 10) and aligns `Status` method
semantics with the reference.

## Root cause

`compare_routes` runs:

```xsh
run.capture --text XSH_INTERNAL_TEST_FORCE_FRAMES=1 XSH_PREPARED_CACHE=off $xsh $script
run.capture --text XSH_PREPARED_CACHE=off env -u XSH_INTERNAL_TEST_FORCE_FRAMES $xsh $script
```

The candidate parser had no per-command environment assignments, so
`XSH_INTERNAL_TEST_FORCE_FRAMES=1` became `argv[0]`. Spawning it failed with
ENOENT, producing a captured status with `code = -1` and `signal = -1`
(unset). `Status.shell_code()` then returned `status-kind: status was neither
an exit nor a signal`.

While comparing statuses with the reference
(`.work/xsh-ref/src/runtime/eval/lowered_ops.rs` and
`.work/xsh-ref/src/runtime/process.rs`), two additional mismatches were found:
`x12a_status_map` labeled a status with neither code nor signal as kind
`"signal"` instead of `"exec"`, and `exited_with` compared only the `code`
field, so a signaled status matched `-1` and did not match its signal number,
unlike the reference's `ProcessStatus` (`code = Some(signal)` for
`signaled`).

## Changes

- `apps/bxsh/src/parser.blood`: new `NK_RUN_ENV` node; run forms parse
  leading `IDENT = run_argument` assignments after run options and before
  the target (all run forms, pipeline segments, and `spawn run`).
- `apps/bxsh/src/checker.blood`: check env assignment values with the
  existing `check_env_arg` (`check.env-value` for non-scalar values and
  `check.env-name` for invalid names); reject splices.
- `apps/bxsh/src/lower.blood`: evaluate env assignment values into a flat
  name/value list appended as the tenth run-config argument.
- `apps/bxsh/src/ir.blood`: run pipeline IR segments now carry 11 args
  (`argv` + 10 config registers).
- `apps/bxsh/src/evaluator.blood`: `XaRunCfg`/`XaSegCfg` carry
  `env_entries`; capture/inherit/stream/pipeline/spawn-run paths overlay
  per-command env entries (last assignment wins) onto the child
  environment; `SM_EXITED_WITH` in both evaluator loops and `call_method_core`
  match the reference (`exit code` or `signal number`, false for `exec`);
  `run_capture_env`/`run_inherit_env` accept env entries.
- `apps/bxsh/src/x12a_std.blood`: `x12a_status_map` uses kind `"exec"` when
  both code and signal are absent.
- `apps/bxsh/tests/status_kind_tests.blood`: regression test for env
  assignments, exit/signal/pipeline statuses, `exited_with`, and
  `shell_code`.

## Verification

Build (common environment, `SDKROOT` Xcode 27.2, shared devbuild store):

```sh
env HOME="$PWD/.work/home" TMPDIR="$PWD/.work/tmp" \
  XDG_CACHE_HOME=/Users/josh/repos/laputa-systems/transfusion/.work/cache \
  TRANSFUSION_CACHE=/Users/josh/repos/laputa-systems/transfusion/.work/cache \
  TRANSFUSION_TMP="$PWD/.work/tmp" \
  TRANSFUSION_DEV_STORE=/Users/josh/repos/laputa-systems/transfusion/.work/cache/devbuild \
  BLOOD_COLOR=never \
  SDKROOT=/Applications/Xcode.app/Contents/Developer/Platforms/MacOSX.platform/Developer/SDKs/MacOSX.sdk \
  sh bootstrap/buildlib-tasks build.xsh run apps/build
```

- Store `HIT` identity
  `4213651914397fbafd55f0d02f652ca55d59029e227f71330567ecbed132b0cc`; `rc=0`.
- `stage4 --json check`: `ok: true`, `diagnostics: []` (0).
- `stage4 --json test bxsh`: picked 404, executed 404, passed 404, failed 0,
  skipped 0, `ok: true` (uncached `BLOOD_OBJ_CACHE=0 BLOOD_NO_VERDICT_CACHE=1`).
- Candidate binaries:
  `xsh` `a43484bc7869806ba0ccdedf5d576eb2dcb9869fac89b6b2f9d782dee6e94615`,
  `xsht` `a13a07e2316c6d813e7a8cc09c2be9af01bae3a83ba5d4e092eb49fd51894a4b`.
- Oracles (`scripts/oracle.py verify --sanitize-receipts`, `pass: true`,
  `problems: []`): s1 7/7, x12a 2/2, argv 12/12.

Targeted frontier re-run (two files, `--baseline baseline.json`,
`--jobs 1 --timeout 180 --memory-mb 8192`):

```sh
python3 scripts/frontier.py run \
  --candidate "$WT/.work/chain/out/xsht" --candidate-xsh "$WT/.work/chain/out/xsh" \
  --source "$MAIN/.work/xsh-ref" \
  --baseline "$MAIN/apps/bxsh/compat/frontier/baseline.json" \
  --file tests/xsh/statement-driver.xsh \
  --file tests/xsh/signal-hook-publication.xsh \
  --jobs 1 --timeout 180 --memory-mb 8192 --out-dir "$WT/.work/tmp/targeted-solo"
```

- Before (run-29 classification, these two files): 67 tests, `reference=67
  passed`; 52 failing rows = 47 `status-kind` (37 statement-driver + 10
  signal-hook), 4 `test.expect` wrapper rows, 1 `exited_with` assertion; 15
  passing.
- After: 67 tests, `matched 25`, `differ 42`, `refused 0`, `timeouts_excluded
  0`; **0 rows with `status-kind` detail**; protected baseline scoped to
  these files: `count 10893, in_scope 7, matched 7, regressed []`.
- Of the 47 status-kind rows, 18 now match the reference (genuine passes) and
  29 still differ on the next, separate divergence:
  - 11 stderr wording mismatches (division by zero 6, index-out-of-range 3,
    integer overflow 2)
  - 13 frames-route stdout mismatches (8 signal-hook hook lines, 5 frames
    output fragments)
  - 4 `test.expect` wrapper failures
  - 2 unsupported `resource.errdefer` module calls
  - 1 `field access on non-record`, 1 `xsht` unsupported assertion
  - 5 memory-limit and 5 signaled (`signal-15`) outcomes (same at 2 GB cap,
    except one 2 GB `error/unknown`; not status-kind).
- A matching run at `--jobs 1 --timeout 120 --memory-mb 2048` produced the
  same 25 matched / 42 differ and 0 status-kind rows, with protected 7/7 and
  `regressed []`.

Full protected landing gate (`--protected-baseline baseline.json --jobs 4
--timeout 120 --memory-mb 4096`):

- `protected: count 10893, in_scope 10893, matched 10890, out_of_scope 0,
  regressed [3]`, `problems []`; `timeouts_excluded 2`.
  - The three regressed rows were infrastructure-only: two
    `timeout/candidate` watchdogs (`core/tests/test-dd.xsh::test_dd_streams_output_records_to_a_fifo`,
    `core/tests/test-gnu-od.xsh::test_gnu_od_big_w_log`) and one
    `error/memory-limit` (`core/tests/test-tail.xsh::test_tail_last_lines_of_a_large_file_seek_backward_across_chunks`,
    4096 MB cap).
- Solo rechecks (`--baseline baseline.json --file <file> --jobs 1
  --timeout 180 --memory-mb 8192`):
  - `core/tests/test-dd.xsh`: protected in_scope 39, matched 39, regressed `[]`
  - `core/tests/test-gnu-od.xsh`: protected in_scope 2, matched 2, regressed `[]`
  - `core/tests/test-tail.xsh`: protected in_scope 32, matched 32, regressed `[]`
- After infrastructure rechecks: `protected.regressed == []`, `problems []`.

## Negative controls

- Old main binary (`/Users/josh/repos/laputa-systems/transfusion/.work/chain/out/xsh`)
  on `run.capture --text FOO=1 sh -c "exit 0"`: `shell-err status was neither
  an exit nor a signal`; new binary: `shell 0`. `run.capture --text
  XSH_SKT_A=one sh -c 'printf "$XSH_SKT_A"'` yields `one`.
- Old main binary on `sig.status.exited_with(15)` / `exited_with(-1)` for a
  `SIGTERM` status: `false true`; reference and new binary: `true false`.
- `apps/bxsh/tests/status_kind_tests.blood` passes on the new binary and
  covers exit/signal/pipeline statuses, env overrides, and `exited_with`.

## Standards

`standards select --base aedaeff4` selected `error-model`,
`executable-contracts`, and `typed-values`. Self-reviewed the committed diff
(no subagents per lane brief; delegated-worker self-review). No must-fix
findings. Consider: `checker_valid_env_name`/`check.env-name` is currently
unreachable because the candidate lexer's identifier charset only admits
valid env names; kept as the parity guard matching the reference diagnostic
if the lexer ever accepts hyphenated identifiers. Error-model report: status
exit semantics are extended (`exec` kind, `exited_with` signal matching) and
no caller branches on message text. Executable contracts: the new
`status_kind_tests.blood` test is the executable regression contract.
Typed values: no new closed-set string fields were introduced; the existing
status map representation is unchanged apart from its `exec` value.

## Gaps

- 29 of the original 47 status-kind rows still fail on other, pre-existing
  divergences (frames/stdout and stderr diagnostics, `test.expect`,
  `resource.errdefer`, and resource/infrastructure limits listed above);
  these are separate Tier A defects, not status-kind.
- The two Tier C `dev/tests/test-stdlib-port.xsh` rows that shared the
  `status-kind` detail in run-29 were not in this lane's targeted re-run.
- The full gate required solo rechecks for three resource-heavy rows as
  recorded above; the landing result is `regressed == []` only after those
  solo rechecks.
