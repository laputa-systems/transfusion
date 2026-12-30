# Lane signal-hooks — signal hook binding snapshots, shutdown and cleanup ordering

Base: `origin/main` `ec368fa5` (strict-v2 baseline 13,332 ids).
Branch: `lane/signal-hooks`, worktree `.work/wt/signal-hooks`.
Build: pinned dev store identity `23bbda29cabbb774133e1eae8dc5eb7200ef6efbce6c4a430de88f5794247ca0`
(`store HIT`, offline, SDKROOT = Xcode MacOSX SDK pin).

## Sub-cause table (24 baseline unmatched rows)

| Sub-cause | Baseline rows | Root cause found | Fix |
| --- | --- | --- | --- |
| S1 Hook binding snapshot / writes confined | publication 10 (all also blocked by S2) | Existing arming snapshot aliased the top-level handles, which is correct for persistent list/map/set values; hook writes mutated only the temporary root-let frame. The visible failures were the missing outer cleanup and publication of the hook result, not the snapshot copy. | Kept the arming snapshot and root-frame swap; restored the live roots before shutdown unwinding so `defer` reads live bindings while the hook sees its own values. Later hooks capture at their own arming (per-`OP_SIGNAL_HOOK` snapshot). |
| S2 Hook shutdown skipped outer defers/cleanup | publication 10, signal-hooks 14 | Hook completion set `m.exited` directly, breaking evaluation without unwinding through the lowered `try`/`defer` cleanup emitted for blocks, functions and the entry script. | Added a dedicated shutdown abort path using a reserved `SHUTDOWN_ERR_FAMILY` payload that flows through the existing IR `try`/cleanup unwinding, running all pending defers with live bindings, then converting back to the selected status via `xa_apply_shutdown_outcome`/`finish_error`. Added `OP_CLEANUP_PUSH`/`OP_CLEANUP_POP` cleanup-depth tracking in lowering/evaluator so a hook delivered during a defer suppresses non-forced abort and resumes cleanup, while forced escalation still aborts. |
| S3 OS signals not observed during blocking waits | signal-hooks 10+ | `run`/`process.run` used blocking `std.sys` waits (`run_status`, `run_bytes`, `close_exit`) and `time.sleep` was a tight pause loop; kqueue signal events were only polled at eval step checkpoints, so child-delivered signals were missed during waits/sleeps. | Added `xa_wait_pid_sig` polling wait with active foreground process-group tracking, rewrote `run_inherit_env`/`run_capture_env` and cfg run paths to spawn+poll, polled signals in `time.sleep` loops, and routed hook service through wait loops with primary forwarding to active non-hook-owned process groups. Hook completion kills active foreground groups on shutdown; spawned handles are cancelled by existing cleanup. |
| S4 Exit/failure/escalation semantics | signal-hooks 9 | Hook `exit`/normal return/failure did not map to the reference status/cleanup contract; repeated signal during a hook or cleanup did not escalate; failed hook did not run outer cleanup or report its error. | Hook exit status overrides script status; normal return uses `3` for INT/TERM and `128+signal` otherwise; hook failure becomes the `/`-propagated error payload with exit 3 and cleanup; a second signal sets escalation (one trace/stderr line, kills active groups, status from the primary signal, forced abort). Hook-local `defer`/`exit` cleanup runs inside the hook function's lowered cleanup. |
| S5 Pre-cancel, trace events and arming seam | signal-hooks 5 | `--pre-cancel` option was rejected by the parser; no `signal.received`/`hook.enter`/`hook.exit`/`forward`/`escalate` trace events; native arming-pause seam (`XSH_INTERNAL_TEST_SIGNAL_HOOK_ARMING`) absent so a signal recorded in the arming window could not take the unhooked path. | Parser/lowering carry `--pre-cancel=<duration>` (default 150 ms) into `OP_SIGNAL_HOOK`; evaluator forwards the primary to active children at hook start/deadline (retries while the hook waits so a shell trap installed before the shell's next wait catches it), emits the five trace event kinds, writes the escalation stderr line once, implements the gate pause/ready/release seam during hook arming, and makes a pending signal recorded before arming take the unhooked status path. Spawned children are reset from the watcher's `SIG_IGN` to `SIG_DFL` around spawn so `trap` works; inherited `SIG_IGN` is preserved (`ignored_mask`). |

## Before / after per touched file (targeted frontier)

Command (from the worktree):

```sh
env HOME="$PWD/.work/home" TMPDIR="$PWD/.work/tmp" BLOOD_COLOR=never \
  python3 /Users/josh/repos/laputa-systems/transfusion/scripts/frontier.py run \
  --candidate "$PWD/.work/chain/out/xsht" --candidate-xsh "$PWD/.work/chain/out/xsh" \
  --source /Users/josh/repos/laputa-systems/transfusion/.work/xsh-ref \
  --reference-dir /Users/josh/repos/laputa-systems/transfusion/apps/bxsh/compat/reference/native \
  --baseline /Users/josh/repos/laputa-systems/transfusion/apps/bxsh/compat/frontier/baseline.json \
  --file tests/xsh/signal-hooks.xsh \
  --file tests/xsh/signal-hook-publication.xsh \
  --file tests/xsh/signal-hook-pipelines.xsh \
  --jobs 1 --timeout 300 --memory-mb 8192 \
  --out-dir "$PWD/.work/tmp/tf2"
```

| File | Baseline matched | Baseline differ | Final matched | Final differ | Final verdicts |
| --- | --- | --- | --- | --- | --- |
| `tests/xsh/signal-hooks.xsh` | 3 / 17 | 14 | 17 / 17 | 0 | 17 match |
| `tests/xsh/signal-hook-publication.xsh` | 0 / 10 | 10 | 10 / 10 | 0 | 10 match |
| `tests/xsh/signal-hook-pipelines.xsh` | 6 / 6 | 0 | 6 / 6 | 0 | 6 match |
| **total** | **9 / 33** | **24** | **33 / 33** | **0** | **33 match** |

`tf2/run.json`: `counts.matched=33`, `counts.differ=0`, `counts.unmatched=0`,
`protected: {count: 13332, in_scope: 9, matched: 9, regressed: []}`, `problems: []`.

Extra regression probe on defer/exit/process files:
`tf-reg1/run.json` (`defer-blocks.xsh`, `errdefer.xsh`, `exit.xsh`,
`process-failure-ownership.xsh`, `unix-spawn-ownership.xsh`,
`stdin-cleanup-signal.xsh`): `protected: {in_scope: 45, matched: 45, regressed: []}`,
`problems: []` (18 previously-differ rows remain differ; no protected regression).

## Validation

- Build: identity `23bbda29…` `store HIT`, `apps/build` ok, 0 diagnostics.
- Apps check (from `.work/chain/apps-ws`, `--db ../db-signal-hooks-check`):
  `ok: true`, `diagnostics: []` (0 diagnostics), exit 0.
- `test bxsh` (from `.work/chain/apps-ws`, `--db ../db-signal-hooks-test2`,
  `--json test bxsh`): `ok: true`, `passed: 455`, `failed: 0`, `executed: 455`,
  exit 0. Includes new focused tests
  `runtime_signals_hook_pre_cancel_option_checks`,
  `runtime_signals_hook_snapshot_shutdown_outer_defer_and_status`, and
  `runtime_signals_hook_failure_runs_outer_defer_with_live_bindings`.
- Oracles (from `<MAIN>`, candidate dir = worktree `.work/chain/out`,
  `--sanitize-receipts`):
  - s1: `pass: true`, `verdicts: {match: 7}`, `problems: []`
  - x12a: `pass: true`, `verdicts: {match: 2}`, `problems: []`
  - argv: `pass: true`, `verdicts: {match: 12}`, `problems: []`

Commands used:

```sh
# check
cd .work/chain/apps-ws
env BLOOD_STD_STORE="$PWD/../dev-std-store" BLOOD_OBJ_CACHE=0 BLOOD_NO_VERDICT_CACHE=1 \
  BLOOD_COLOR=never HOME="$WT/.work/home" TMPDIR="$WT/.work/tmp" \
  "$ENTRY/stage4" --db "$PWD/../db-signal-hooks-check" --json check
# tests
env ... "$ENTRY/stage4" --db "$PWD/../db-signal-hooks-test2" --json test bxsh
# oracles
python3 scripts/oracle.py verify --reference-dir <MAIN>/.work/ref \
  --candidate-dir <WT>/.work/chain/out \
  --selection apps/bxsh/parity/selection.tsv \
  --reference-record apps/bxsh/compat/reference/reference-set.json \
  --build-record receipts/oracle/build/reference-build.json \
  --receipt-dir <WT>/.work/tmp/ov-s1-final \
  --path-receipts-dir <WT>/.work/tmp/ov-s1-final/path \
  --scratch <WT>/.work/tmp/ov-s1-final-scratch \
  --out <WT>/.work/tmp/ov-s1-final.json --sanitize-receipts
# x12a: --selection apps/bxsh/parity/x12a-selection.tsv --reference-record receipts/TRF-23/reference-set.json
# argv: --selection apps/bxsh/parity/x10cli-argv-selection.tsv --reference-record receipts/TRF-39/argv-reference-set.json
```

## Standards

`standards select --base ec368fa5` selected `error-model`,
`executable-contracts`, `typed-values`. Self-check (lane brief forbids
subagents): tests assert statuses/variants and marker outputs, not error prose;
parser option names are parsed at the syntax boundary (existing parser
convention) and tested with invalid duration/unknown option negative controls;
the new executable contracts are covered by `apps/bxsh/tests/runtime_signals_tests.blood`
plus the reference oracle tests. No must-fix findings; no new prose-only
contracts.

## Negative controls and gaps

- Negative controls: invalid `--pre-cancel=soon` and unknown `--bogus=1ms`
  are rejected with `parse.signal-hook`; failing hooks propagate their error to
  the outer cleanup and exit 3; inherited ignored `HUP` is preserved; repeated
  signal during a hook escalates once and is not re-entered; arming-window
  signal takes the unhooked status path without creating hook/all-after markers.
- Remaining gaps: `run.stream` external stream waits and the blocking
  `process.spawn`/`wait` `wait4_rusage` path (`xa_proc_wait_one` when timeout is
  zero) still do not service signals mid-wait; `ALRM`/`XCPU`/`XFSZ` hooks are
  accepted by the checker but remain runtime-unsupported; formatter token
  spacing for `--pre-cancel` (formatter-layout rows) was already baseline-failing
  outside this lane's files and is unchanged; the watcher still uses
  `SIG_IGN`+kqueue with a temporary per-spawn disposition reset rather than a
  real handler, so a signal arriving exactly inside the parent spawn window is
  still a race.
