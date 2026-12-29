# Lane pipeline-range-lazy — pipeline `.range(...)` stage capacity/descending parity

## Scope

macOS arm64 only. Branch `lane/pipeline-range-lazy` from `origin/main`
`9d0389ccbeb680d998a36225d6a78fd7fcc78fe3`. Worktree
`/Users/josh/repos/laputa-systems/transfusion/.work/wt/pipeline-range-lazy`.
Owner steering `d12bd149` / captain request `e56e5e0e-c82e-4aa6-a7a1-6b5b64d9e73e`.
Build: shared verified dev store entry `23bbda29cabbb774133e1eae8dc5eb7200ef6efbce6c4a430de88f5794247ca0`
(`store HIT`, `SDKROOT=/Applications/Xcode.app/Contents/Developer/Platforms/MacOSX.platform/Developer/SDKs/MacOSX.sdk`).

## Root cause and reference semantics

`Machine.list_stage_op` (`apps/bxsh/src/evaluator.blood`, `code == STAGE_RANGE`) built a list with an
unconditional ascending loop `while x < hi`:

1. It had **no capacity bound**: `[] |> range(0, 9223372036854775807)` allocated `Store.new_int`
   handles without end (measured >768 MiB in 0.19–0.51 s here; the lane brief observed ~7.8 GiB in
   an exploratory run) instead of reporting the reference's catchable capacity error.
2. It ignored the descending range form (`start > end` produced an empty list).
3. It was a **second**, divergent range implementation next to the mem-lifecycle lane's lazy
   builtin `OP_RANGE` (`Machine.new_range_stream`, `deleg_mode == 5`, `xa_range_fits`, catchable
   `HostIo` ENOMEM errno 12).

Reference semantics (`.work/xsh-ref`):

- Pipeline `range` stage: `FullStageTag::Range` in
  `src/runtime/eval/lowered_run/indexed_run/serial_pipeline.rs:2513` evaluates
  `indexed_range_values(start, end, span, LoweredValue::Int)` and returns
  `LoweredValue::List(values)` — the pipeline stage is **eager** and its result is a reusable
  `List[Int]` (static type is `List[Int]` too: probing the reference binary prints
  `value of type List[Int]` for `let s = [0] |> range(1, 4)` and for a `Stream[Int]` source).
- `indexed_range_values` (`lowered_run/indexed_run.rs:123`) computes
  `count = usize::try_from(start.abs_diff(end))`, reserves with `Vec::try_reserve_exact(count)`,
  returns `indexed_allocation_error("range", span)` (`RuntimeError::host("range", ENOMEM)`,
  `propagated = true`, catchable `HostIo` errno 12) on overflow/reserve failure, and fills
  `start..end` when `start <= end` or `(end+1..=start).rev()` when `start > end`.
- Builtin `range(...)` (`ExprView::Range`, `lowered_run/indexed_run.rs:1334`) is the lazy
  `StreamValue::from_int_range_live` one (`runtime/value.rs:1532`, `IntRangeStream`), bounded by
  `indexed_range_bounds`' `count * size_of::<Value>() <= isize::MAX` check.
- Reference probes (`/Users/josh/repos/laputa-systems/transfusion/.work/ref/xsh`):
  `[] |> range(0, 9223372036854775807)` inside `try` → `Err(is HostIo)`, `errno == 12`;
  `[0] |> range(4,1)` has len 3 and first item 4; `[0] |> range(1,1)` len 0;
  `let nums = [0] |> range(0, 20000)` is reusable across two pipelines;
  one-argument `range(5)` and three-argument `range(2,5,1)` are rejected by the checker,
  named arguments `range(end: 5, start: 2)` are accepted and ordered by name.

Therefore matching the reference means the pipeline stage stays an eager `List[Int]` (the
reference test name itself is `test_eager_pipeline_range_capacity_failure_is_catchable`), but it
must share the lazy-range machinery's capacity check, catchable ENOMEM error path, descending
semantics and direction arithmetic instead of owning a second implementation. Note that
rewriting it to return a lazy single-pass `VK_STREAM` would break the reference type
(`List[Int]`) and the protected reusable-list rows such as
`tests/xsh/stdlib/streams.xsh::test_count_and_group_by_preserve_large_group_counts_and_order`
(`let nums = [0] |> range(0, 20000)` consumed twice) and `within` list equality.

## Changes (`apps/bxsh/src/evaluator.blood`)

- Added `xa_range_step(item, descending)` and used it in both lazy stream pull loops
  (`stream_pull_core` / `stream_pull_host`, `deleg_mode == 5`) and in the new eager list
  producer, so direction handling has one implementation.
- Added `Machine.new_range_list(start, end)` sharing `xa_range_distance` and `xa_range_step`
  with the lazy stream producer (ascending and descending, empty when `start == end`).
- Added `Machine.xa_range_action(p, fi, argc, a0, a1, materialize) -> XaRunConv`: validates
  `Int` bounds, applies the shared `xa_range_fits` capacity check
  (`xa_range_distance <= 576460752303423487`, the reference's 16-byte list-element
  `isize::MAX` bound), routes capacity failure through `host_io_error_action`
  (`Cannot allocate memory (os error 12)`, errno 12, catchable by `try` and propagating
  through `Result` functions exactly like `OP_RANGE`), then produces either
  `new_range_stream` (builtin) or `new_range_list` (pipeline stage).
- Both eval loops (`eval_fn` and `eval_fn_host`) now call `xa_range_action(..., false)` for
  `OP_RANGE` and dispatch `OP_LIST_STAGE` with `ia == STAGE_RANGE` through
  `xa_range_action(p, fi, 2, v1, v2, true)` (the lowered operand order is
  `[src, start, end]`).
- Removed the old eager `code == STAGE_RANGE` block from `Machine.list_stage_op` (no second
  implementation remains).
- `ir.blood` / `lower.blood` / `checker.blood` unchanged: the checker's pipeline `.range`
  result type `List[Int]` already matches the reference binary's observed type, `OP_LIST_STAGE`
  operand verification already accepts 1–3 prior registers, and lowering emits
  `[src, start, end]`.

## Verification

### Check

```sh
WT=/Users/josh/repos/laputa-systems/transfusion/.work/wt/pipeline-range-lazy
ENTRY=/Users/josh/repos/laputa-systems/transfusion/.work/cache/devbuild/entries/23bbda29cabbb774133e1eae8dc5eb7200ef6efbce6c4a430de88f5794247ca0
cd "$WT/.work/chain/apps-ws" && env BLOOD_STD_STORE="$WT/.work/chain/dev-std-store" \
  BLOOD_OBJ_CACHE=0 BLOOD_NO_VERDICT_CACHE=1 BLOOD_COLOR=never \
  HOME="$WT/.work/tmp/check-home" TMPDIR="$WT/.work/tmp/check-tmp" \
  "$ENTRY/stage4" --db "$WT/.work/chain/db-rangelazy-check2" --json check
```

`{"ok": true, "diagnostics": [], "packages": ["bxsh","bxsht","compress","formats","unicode","xz"], ...}`
(single-line JSON saved at `$WT/.work/tmp/check-after.json`).

(Note: a first run with the brief's `HOME="$PWD/../home"` literal failed Blood's HOME
validation because of the `..` segment — `blood: ignoring HOME ... using /tmp/blood-cache-502` —
so the recorded check run uses absolute normalized HOME/TMPDIR under `.work/tmp`.)

### test bxsh

```sh
cd "$WT/.work/chain/apps-ws" && env BLOOD_STD_STORE="$WT/.work/chain/dev-std-store" \
  BLOOD_OBJ_CACHE=0 BLOOD_NO_VERDICT_CACHE=1 BLOOD_COLOR=never \
  HOME="$WT/.work/tmp/test-home" TMPDIR="$WT/.work/tmp/test-tmp" \
  "$ENTRY/stage4" --db "$WT/.work/chain/db-rangelazy-test" --json test bxsh
```

`{"ok": true, "exit_code": 0, "passed": 421, "failed": 0, "skipped": 0, "executed": 421, "refused": 0, "refusals": []}`
(saved at `$WT/.work/tmp/test-after.json`; the single `ran: 8` choice is
`bxsh.x10cli_dispatch_guest_argv_reaches_spread_main` with `stop: Complete`).

### Oracles

Run from `/Users/josh/repos/laputa-systems/transfusion` with
`--reference-dir /Users/josh/repos/laputa-systems/transfusion/.work/ref`, candidate dir
`$WT/.work/chain/out`, `--build-record receipts/oracle/build/reference-build.json`,
`--sanitize-receipts`:

| oracle | selection / reference record | result |
|---|---|---|
| s1 | `apps/bxsh/parity/selection.tsv` / `apps/bxsh/compat/reference/reference-set.json` | `verdicts {"match":7}`, `problems: []` (`$WT/.work/tmp/ov-s1.json`) |
| x12a | `apps/bxsh/parity/x12a-selection.tsv` / `receipts/TRF-23/reference-set.json` | `verdicts {"match":2}`, `problems: []` (`$WT/.work/tmp/ov-x12a.json`) |
| argv | `apps/bxsh/parity/x10cli-argv-selection.tsv` / `receipts/TRF-39/argv-reference-set.json` | `verdicts {"match":12}`, `problems: []` (`$WT/.work/tmp/ov-argv.json`) |

### Target rows — solo before/after

`xsht test --exact-id <id>` from `/Users/josh/repos/laputa-systems/transfusion/.work/xsh-ref`,
`PATH=<bin dir>:$PATH HOME=$WT/.work/home TMPDIR=$WT/.work/tmp XSH_PREPARED_CACHE=off /usr/bin/time -l`:

| test id | before (`$WT/.work/tmp/before-out/xsht`, base `9d0389cc`) | after (`$WT/.work/chain/out/xsht`) |
|---|---|---|
| `tests/xsh/collections.xsh::test_eager_pipeline_range_capacity_failure_is_catchable` | killed at 768 MiB RSS cap after 0.51 s (848.92 MiB peak, still growing; `stdout: running 1 tests`) | **ok**, 6,094,848 B (5.81 MiB), 0.01 s |
| `tests/xsh/within.xsh::test_within_preserves_eager_range_order_and_endpoints` | **FAILED**: `assertion failed: ranges == Ok([[1, 2, 3], [4, 3, 2], []])`, 6,029,312 B | **ok**, 5,865,472 B |
| `tests/xsh/stdlib/streams.xsh::test_count_and_group_by_preserve_large_group_counts_and_order` (protected) | ok, 16,416,768 B | ok, 16,990,208 B |
| `tests/xsh/collections.xsh::test_range_yields_each_item_once_in_either_direction` (protected) | ok, 6,193,152 B | ok, 6,144,000 B |

Reference comparison for the target test (`/Users/josh/repos/laputa-systems/transfusion/.work/ref/xsht`):
`ok 2ms`, peak 11.28 MiB.

### Target frontier — `tests/xsh/collections.xsh`

```sh
MAIN=/Users/josh/repos/laputa-systems/transfusion
WT=$MAIN/.work/wt/pipeline-range-lazy
cd "$WT" && env HOME="$WT/.work/home" TMPDIR="$WT/.work/tmp" BLOOD_COLOR=never \
  python3 "$MAIN/scripts/frontier.py" run \
    --candidate "$WT/.work/chain/out/xsht" --candidate-xsh "$WT/.work/chain/out/xsh" \
    --source "$MAIN/.work/xsh-ref" \
    --reference-dir "$MAIN/apps/bxsh/compat/reference/native" \
    --file tests/xsh/collections.xsh \
    --baseline "$MAIN/apps/bxsh/compat/frontier/baseline.json" \
    --jobs 1 --timeout 300 --memory-mb 8192 \
    --out-dir "$WT/.work/tmp/frontier-collections"
```

Result (rc 0, elapsed 160.58 s, `problems: []`;
receipt `$WT/.work/tmp/frontier-collections/run.json`, rows `frontier.tsv`):

- scope: 1 file, 28 reference tests (17 match: 17 passed; 11 differ: 10
  pre-existing `outcome/passed-to-failed` non-protected rows — list-literal splicing reject and
  multi-clause comprehension rows — plus 1 `error/memory-limit` on the out-of-scope eager
  pipeline `repeat` row; `refused: 0`, `timeouts_excluded: 0`).
- `protected`: `count: 12109`, `in_scope: 16`, `matched: 16`, `out_of_scope: 12093`,
  **`regressed: []`**.
- range rows:
  - `tests/xsh/collections.xsh::test_eager_pipeline_range_capacity_failure_is_catchable`:
    candidate **passed**, verdict **match** (was non-protected; solo before was killed at a
    768 MiB cap after 0.51 s).
  - `tests/xsh/collections.xsh::test_eager_range_capacity_failure_is_catchable`: passed, match.
  - `tests/xsh/collections.xsh::test_range_yields_each_item_once_in_either_direction`: passed, match.
  - `tests/xsh/collections.xsh::test_repeat_statement_capacity_failure_is_catchable`: passed, match.
  - `tests/xsh/collections.xsh::test_eager_pipeline_repeat_capacity_failure_is_catchable`:
    `error/memory-limit` (differ; out of scope, see gaps).
- candidate binaries: xsh sha256 `c1002a909c0e82a0d2266843f6c6e871726bb9b02dbbd28821b89926fdff1e52`,
  xsht sha256 `0e8e5f12340a551b6890ff584568f99e28c228ba8d2fa82163f45498266bce65`.

### Huge pipeline range RSS probe

Probe script `$WT/.work/tmp/huge_pipe_range_probe.xsh`:

```xsh
let failed = try { [] |> range(0, 9223372036854775807) }
let caught = failed is Err(is HostIo)
print f"caught_host_io={caught}"
if let Err(error) = failed {
  let code = error.errno ?? -1
  print f"errno={code}"
} else {
  test.fail("unaddressable pipeline range succeeded")
}
```

| binary | outcome | peak RSS |
|---|---|---|
| before `xsh` (`before-out`, killed at 512 MiB monitor cap, 0.19 s) | runaway growth, no output yet | 767.78 MiB before SIGKILL (still growing; brief observed ~7.8 GiB) |
| after `xsh` (`out/xsh`, `/usr/bin/time -l`) | `caught_host_io=true`, `errno=12`, rc 0, 0.01 s | **4,538,368 B (4.33 MiB)** |
| reference `xsh` (`.work/ref/xsh`, `/usr/bin/time -l`) | `caught_host_io=true`, `errno=12`, rc 0, 0.18 s | 22,478,848 B (21.44 MiB) |

Multi-behavior probe `$WT/.work/tmp/after_probe.xsh` on the after `xsh` (4,751,360 B max RSS):
`reuse 5 5`, `desc 3 4 2`, `negdesc 4 2 -1`, `empty 0`, `cap true`, `errno 12`,
`lazy 3 0 1 2` (`range(4000000000) |> take(3)`). The same probe on the before `xsh` printed
`desc 0` / `index-out-of-range` and then ran away on the capacity line (859.67 MiB killed in
0.35 s).

## Gaps / not changed

- `STAGE_REPEAT` (`apps/bxsh/src/evaluator.blood` `code == STAGE_REPEAT`) is still an unbounded
  eager loop with no capacity check; `test_eager_pipeline_repeat_capacity_failure_is_catchable`
  is non-protected and out of this lane's scope.
- Pipeline `.range(start:, end:)` named-argument ordering and spread configuration are still not
  handled by `lower.blood` (`code == 64u32` takes two positional children in source order);
  non-protected `stream-options.xsh` / `generic-pipeline-shapes.xsh` rows remain as before.
- Because the stage is eager by reference semantics, a range that fits `xa_range_fits`
  (e.g. `[0] |> range(0, 4000000000)`) still attempts materialization, as in the reference;
  only the reference's capacity failure is bounded (`[] |> range(0, i64::MAX)`).
- A dynamic non-Int bound to the pipeline range stage now traps with the shared message
  `range expects Int bounds` (was `range stage expects Int bounds`); no test asserted the old
  text.
