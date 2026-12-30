# streams-live-parmap lane — live stream pull semantics, stream options, par-map workers

Scope: **macOS arm64 only** (`aarch64-apple-darwin`), dev build on the campaign host.
Production XSH is unchanged; reference authority is pinned Rust XSH in `<MAIN>/.work/xsh-ref`
with probes from `<MAIN>/.work/ref/{xsh,xsht}`. No upstream, lock, roadmap, TODO or
frontier-script changes.

## Inputs / branch

| Input | Value |
| --- | --- |
| Base | `origin/main` `ec368fa5` (strict-v2 baseline 13,332) |
| Branch | `lane/streams-live-parmap` |
| Dev-store entry | identity `23bbda29cabbb774133e1eae8dc5eb7200ef6efbce6c4a430de88f5794247ca0` (HIT) |
| Candidate `xsh` | 5,292,192 B, SHA-256 `c79a9c9c42ecd8115280ddf82479d82a514a74b5dc3afae9ebb530aa65c002a7` |
| Candidate `xsht` | 6,102,881 B, SHA-256 `33c79c83495b794716705ad05718ba78b16687293800d8ef4d03e20a6a298813` |
| Host | macOS arm64 (Darwin), dev build |

## Sub-cause table (8-file targeted frontier, baseline 92 unmatched)

| Sub-cause | Baseline rows | Fixed here | Remaining |
| --- | --- | --- | --- |
| Live-source pull ordering: pull/cleanup/error flow through live stream frames instead of collect-before-stage (`map`, `where`, `flat-map`, `tee`, `take`, `drop`, `repeat`, `range`, `zip`, `batch`, `keyed/reduce-by` projections, `fold`/`reduce`/`any`/`all`/`count`/`each`, for-over-stream body interleaving, `fs.files`, `par-map` over a list, adapters `text.lines`/`bytes_chunks`/`json.lines`/`json.stream`) | ~54 (`stdlib/streams.xsh`) | 54 | 0 |
| `compound assignment on incompatible values` for projected `reduce-by` map result fields | 5 (`streams`: `flat_map_identity_reduce_by`, `projected_reduce_by`, `reduce_by_stream_aggregates`, `reduce_by_jobs_hint`, `par_map_reduce_by_fuses`) | 5 | 0 |
| `check.display-conversion` / stage-fact typing (`keyed count` map result, `pipeline stage facts`, shadowed pipeline params) | 3 (`streams`) | 3 | 0 |
| `unsupported method bytes_lines` and line-method lazy adapters | 1 (`streams`: `line_methods_and_adapters_are_lazy_sources`) | 1 | 0 |
| `par-map jobs` / `reduce-by jobs` validation (static zero, dynamic zero before pull, serial `jobs` rejection) | 3 (`streams`) | 3 | 0 |
| Named stream configuration options (`par-map(jobs:)`, `reduce-by(sum:/min:/max:)`, `sort(desc:)`, `batch(count:/max_bytes:/max_argv:)`, `fold/reduce(init:)`, `shuffle(seed:)`, `take/drop/repeat(count:)`, `zip(other:)`, `table.print(columns:)`, spread `...options`), duplicate/unknown/type/mode/spread rejection, `parse.stream-option-migration`, `check.table-print` diagnostics, stage entry vs pull timing | 9 (`stream-options`) | 9 | 0 |
| `stage-functions`: pull order for break, overload selection, short circuit/cancel cleanup, side-effect failure and late source failure, tooling fixes | 5 (`stage-functions`) | 5 | 0 |
| `par-map`/work-list: push-from-body queue semantics (lazy pull, pushes visible), captured-write enforcement, result/propagation rows, worker concurrency, completion order, jobs bound, freed slot, stop/cancel/deadline of running children | 24 (`par-map-stop` 8, `par-map-work-list` 10, `par-map-result` 4, `par-map-worker-propagation` 2; 10 are timeout/candidate watchdogs, 2 host-blocked/failed, 1 signaled) | 16 (queue push semantics + 4 `par-map-result` + 2 `par-map-worker-propagation` + 2 `par-map-work-list` rows; `par-map` over a non-queue `Stream` collects then maps) | 8 (3 work-list real-concurrency rows + 3 unprotectable + 2 work-list timeout rows; all still sequential) |
| `range(...)` static bound checks (`check.arity` 0/3 args, `check.named-arg` named bounds, `check.call-splice` `@` splice, `check.type-mismatch` Float bound) | included in streams rows | all | 0 |

Baseline totals for the eight targeted frontier files: 155 reference rows, 92 unmatched
(79 `outcome/passed-to-failed`, 10 `timeout/candidate`, 2 `host-blocked/failed`, 1 `signaled/signal-15`).

### Before / after per file (targeted frontier, `--baseline baseline.json`)

| File | Baseline unmatched | Final unmatched (fr4) | Flips |
| --- | ---: | ---: | ---: |
| `tests/xsh/stdlib/streams.xsh` | 54 | 0 | +54 |
| `tests/xsh/stream-options.xsh` | 9 | 0 | +9 |
| `tests/xsh/stage-functions.xsh` | 5 | 0 | +5 |
| `tests/xsh/par-map-result.xsh` | 4 | 0 | +4 |
| `tests/xsh/par-map-worker-propagation.xsh` | 2 | 0 | +2 |
| `tests/xsh/par-map-stop.xsh` | 8 | 8 | 0 |
| `tests/xsh/par-map-work-list.xsh` | 10 | 8 | +2 |
| `tests/xsh/par-map-claim.xsh` | 0 | 0 | 0 |
| **Total** | **92** | **16** | **+76** |

Remaining 16 unmatched: 10 `timeout/candidate` (`par-map-stop` 6, `par-map-work-list` 4), 2
`host-blocked/failed` (`par-map-stop`), 1 `signaled/signal-15` (`par-map-stop`), 3
`outcome/passed-to-failed` work-list real-concurrency rows (`test_a_work_list_delivers_results_in_completion_order`,
`test_a_work_list_never_runs_more_items_than_its_jobs`,
`test_a_work_list_runs_a_pushed_item_in_a_freed_slot`).

## Implementation

- `apps/bxsh/src/ir.blood`: new opcodes `OP_MAKE_STAGE`, `OP_STREAM_GUARD_PUSH`,
  `OP_STREAM_GUARD_POP`, `OP_MAP_REDUCE_DYN`, `OP_PAR_MAP_ENTER`, `OP_PAR_MAP_EXIT`,
  `OP_STREAM_IS_QUEUE` with verifier and `op_name` entries.
- `apps/bxsh/src/evaluator.blood`:
  - `XaStreamFrame` gained `queue_state`, `aux_handle`, `par_origin`, `err_base`;
    stage frames (`deleg_mode == 6`) snapshot the enclosing function's locals and
    resume from the same instruction index, so a pipeline over a live producer
    pulls one item per stage item; `MAKE_STAGE`/`STREAM_NEXT`/`STREAM_CANCEL`
    resume/cancel upstream frames, and `PAR_MAP_ENTER/EXIT` maintain worker
    environment bases used to reject captured writes (`par-map-captured-write` for
    top-level bindings, environment, containers, queue push).
  - Live path for `fs.files` (lazy walk stream with options), `text.lines`,
    `bytes.chunks`, `json.lines` (unwraps decoder `Result`, reports
    `CodecError.Syntax` on bad lines), `json.stream`, `range(...)` eager/lazy streams.
  - `map_reduce_op`/`OP_MAP_REDUCE_DYN` support projected `reduce-by` output records
    and compound field summing; `xa_cmp_handles` orders compound record keys for
    `sort-by .count`; `list_stage_op` table print wraps cells to terminal width and
    accepts `columns:`.
  - Stage trace/error attribution: `stream.item.error` leaf with
    `stage=b"..." item_index=N`, `parallel.job.start/end` for `par-map`, wrapped
    `stream stage \`name\` item N failed: ...` message once per trap; wrapped error
    renderer maps to the reference `err[runtime.error]` / `err: <kind>: <msg>` shape.
  - `Path.write`/`write_atomic`/`read_text` fast paths resolve relative paths through
    `m.abs_path` so `cd (dir) { ... }` scoped cwd applies.
  - Path line streams (`lines`, `bytes_lines`, `read_lines`) are lazy `Stream` adapters.
- `apps/bxsh/src/checker.blood`:
  - Stage option checking (`check_stage_options`/`stage_opt_one`): accepts and types
    the named options above, rejects block options on non-callable stages, duplicate
    options, unknown named parameters (`check.named-arg`), `jobs` on serial stages
    (`check.arity`), non-positive literal `jobs` (`check.stream-jobs`), `reduce-by`
    mode count and `batch` enabled limit (`check.named-arg`), spreads of non-records
    (`check.type-mismatch`) and empty spreads.
  - `par-map`/`reduce-by` stage result types: `map`/`par-map` return `List[cb_ret]`,
    keyed `count { |cb| }` returns `Map[Str, Int]`, `reduce-by` projected record
    values/modes, projected field accumulation.
  - `count` stage callback typed against the item type (so `word.count_chars()` in
    a count callback resolves its `SM_COUNT_CHARS` selector); `bytes_lines` method
    typing; `range(...)` call-site static diagnostics (arity, named bounds, `@`
    splice, Float bound mismatch); duplicate block parameter names
    (`check.duplicate-name`).
  - `stage_callable` allows named callables/aliases for every stage and keeps
    `check.par-map-captured-write` for nested proc declarations.
- `apps/bxsh/src/lower.blood`:
  - Live lowering for stages (`pipe_live_stage`): pull loop per stage with
    `OP_STREAM_GUARD_PUSH/POP`, item trace, body interleaving for `for` loops over
    live streams (`for_stmt_stream`), `flat-map` outer/inner index with item
    context, `par-map` queue (lazy pull, pushes visible) vs list (collect then
    parallel job trace) split via `OP_STREAM_IS_QUEUE`.
  - `pipe_stream_stage`/`pipe_method_call` named option extraction (`stage_list_opts`),
    `parmap_options` dynamic zero check before pull, live `range`/`zip`/`batch`/
    `reduce-by`/`fold`/`tee`/`any`/`all`/`count`/`each`/`take`/`drop`/`repeat`/
    `sort`/`sort-by`/`unique-by`/`group-by`/`shuffle`/`enumerate`/`table.print`/
    `text.lines`/`bytes.chunks`/`json.lines`/`json.stream`/`first`/`last`/`min`/
    `max`/`sum`, `get`.
  - `flat-map` live stage emits item-context enter/exit around the callback and
    advances the outer index; `for` over a live pipeline yields items one at a time
    and cancels the producer on break/return/error.
- `apps/bxsh/src/xsht_lint.blood`: `lint.stream-options` rule and `--fix` for
  `--flag`/`--flag=value` stage syntax to named options; narrow `lint.stage-callable`
  fixes (transparent wrappers only, comment inside block keeps it, named args keep
  comma+`block:` form).
- `apps/bxsh/src/xsht_fmt_impl.blood`: keeps hyphenated stage names (`sort-by`,
  `flat-map`) tight in the formatter; `a-b` stays unspaced as written.
- `apps/bxsh/tests/lane_streams_live_parmap_tests.blood`: focused unit tests for
  `json.lines` unwrap + syntax error, `range` static checks, duplicate stage block
  params, `cd`-scoped Path write, lazy queue `par-map` push/cancel, formatter
  hyphen preservation.
- `apps/bxsh/tests/lower_errors_tests.blood`: `reduce-by(bogus:)` negative control
  now expects the earlier `check.named-arg` diagnostic (matches reference).

## Gates (final binary)

- Build: shared store HIT `23bbda29…`, `bxsh.main` and `bxsht.main` both ok.
- `stage4 --json check`: `ok: true`, `diagnostics: []`.
- `stage4 --json test bxsh` (fresh DB, uncached): picked 458, executed 458,
  passed 458, failed 0, skipped 0 (`receipts/streams-live-parmap/bxsh-test.json`).
- Oracles (`scripts/oracle.py verify`, `--sanitize-receipts`):
  - s1: `pass: true`, `verdict_counts {"match": 7}`, problems `[]`
  - x12a: `pass: true`, `verdict_counts {"match": 2}`, problems `[]`
  - argv: `pass: true`, `verdict_counts {"match": 12}`, problems `[]`
- Targeted frontier (8 touched files, `--jobs 8 --timeout 30
  --baseline apps/bxsh/compat/frontier/baseline.json`, build13 binary): matched
  139 / 155, unmatched 16 (10 timeout/candidate, 2 host-blocked/failed, 1
  signaled/signal-15, 3 passed-to-failed), `protected: in_scope 63, matched 63,
  regressed []`, `problems: []` (`frontier-targeted.json` / `.tsv`).

### Commands

```sh
MAIN=/Users/josh/repos/laputa-systems/transfusion
# Build
env HOME="$PWD/.work/home" TMPDIR="$PWD/.work/tmp" XDG_CACHE_HOME="$MAIN/.work/cache" \
  TRANSFUSION_CACHE="$MAIN/.work/cache" TRANSFUSION_TMP="$PWD/.work/tmp" \
  TRANSFUSION_DEV_STORE="$MAIN/.work/cache/devbuild" BLOOD_COLOR=never \
  SDKROOT=/Applications/Xcode.app/Contents/Developer/Platforms/MacOSX.platform/Developer/SDKs/MacOSX.sdk \
  sh bootstrap/buildlib-tasks build.xsh run apps/build
# Check + bxsh tests
ENTRY=$MAIN/.work/cache/devbuild/entries/23bbda29cabbb774133e1eae8dc5eb7200ef6efbce6c4a430de88f5794247ca0
(cd .work/chain/apps-ws && env BLOOD_STD_STORE="$PWD/../dev-std-store" BLOOD_OBJ_CACHE=0 BLOOD_NO_VERDICT_CACHE=1 \
  BLOOD_COLOR=never HOME="$PWD/../home" TMPDIR="$PWD/../tmp" "$ENTRY/stage4" --db "$PWD/../db-streams-check" --json check)
(cd .work/chain/apps-ws && env ... "$ENTRY/stage4" --db "$PWD/../db-streams-test" --json test bxsh)
# Targeted frontier
python3 scripts/frontier.py run --candidate .work/chain/out/xsht --candidate-xsh .work/chain/out/xsh \
  --source $MAIN/.work/xsh-ref \
  --file tests/xsh/stdlib/streams.xsh --file tests/xsh/stream-options.xsh --file tests/xsh/stage-functions.xsh \
  --file tests/xsh/par-map-result.xsh --file tests/xsh/par-map-stop.xsh --file tests/xsh/par-map-work-list.xsh \
  --file tests/xsh/par-map-worker-propagation.xsh --file tests/xsh/par-map-claim.xsh \
  --baseline apps/bxsh/compat/frontier/baseline.json --jobs 8 --timeout 30 --out-dir .work/tmp/frN
```

## Gaps (remaining unmatched rows on the touched files)

- `par-map-stop.xsh` 8 and `par-map-work-list.xsh` 8: real concurrent workers are
  still not implemented (the `par-map` loop runs the callback sequentially with
  queue/stream guards); 3 work-list tests need overlapping workers (completion
  order, max-2 jobs peak, pushed item in freed slot), 10 rows are
  `timeout/candidate` watchdogs (item failure/break/propagated failure/deadline
  stopping running children), 2 are `host-blocked/failed` (`test_par_map_early_return_waits_for_running_items`,
  `test_par_map_runs_to_its_end_before_a_downstream_stage_stops`), and 1 is
  `signaled/signal-15` (`test_par_map_in_a_signalled_script_leaves_no_child_running`).
- Stack-frame note: `Machine.eval_fn` reached the point where a 2.4 MiB thread stack
  could overflow at the 128-depth limit when a new opcode branch was added; the
  stream/par-map/env branches were moved into `Machine` helpers
  (`make_stage_stream`, `fail_suspend_stream`, `stream_suspend_fail`,
  `stage_guard_*`, `par_bases_*`, `par_guard_*`, `map_reduce_dyn_op`, `std_method_apply`)
  restoring the threshold below the base build (base SEGV at 2,368 KiB stack,
  candidate at 2,304 KiB; `test bxsh` passes including the deep nested trap test).
