# streams-par-map lane — stream stage callable resolution, error attribution and par-map write checker

Scope: **macOS arm64 only** (`aarch64-apple-darwin`), dev build on the campaign host.
Production XSH is unchanged; reference authority is pinned Rust XSH in
`<MAIN>/.work/xsh-ref` with probes from `<MAIN>/.work/ref/{xsh,xsht}`. No upstream,
lock, roadmap, TODO or frontier-script changes.

## Inputs / branch

| Input | Value |
| --- | --- |
| Base | `origin/main` `8c962ee6` (strict-v2 baseline 13,181) |
| Branch | `lane/streams-par-map` |
| Dev-store entry | identity `23bbda29cabbb774133e1eae8dc5eb7200ef6efbce6c4a430de88f5794247ca0` (HIT) |
| Candidate `xsh` | 5,027,088 B, SHA-256 `241df67a677b2f2122e37c5b6d4e830ff23f7a11061156e306fd76451dceb9f0` |
| Candidate `xsht` | 5,821,505 B, SHA-256 `378da9b560400d410193bd5204ac9feb53124f1e329c5c7ab6782b26163f04e2` |
| Host | macOS arm64 (Darwin), dev build |

## Sub-cause table (6-file targeted frontier, baseline 98 unmatched)

| Sub-cause | Baseline rows | Fixed here | Remaining |
| --- | --- | --- | --- |
| Stage callable defaults / rest / callable alias and import refs, and stage effect-bound rule | 7 (`stage-functions`: 5 direct named-callable rows + 2 alias/import rows) | 6 (`use_one_item`, `named_stage_call`, `supply_independent_aggregate_defaults`, `keep_alias_captures`, `keep_imported_alias_capture`, `keep_qualified_import_identity`) | 0 in these rows; `select_standard_overloads` and lazy/stream rows remain |
| Stage callable argument counting with spread/options (`sort-by(key, ...options)`) | 2 (`stage-functions` cover row, `checker-streams` sort-by named-arg) | 2 | 0 |
| Stage item error attribution / wrapping (`stream stage \`name\` item N failed: …`, `stream.item.error` trace leaf, division-by-zero rendering, nested wrap-once) | 11 (`stdlib/stage-engine-oracles`: 9 item-context/trace rows + 2 metadata rows) | 8 (all item-context/trace rows including nested flat-map/par-map and flat-map stream collection) | 3 (2 `metadata-unavailable` field errors, 1 frame materializer trap) |
| `check.par-map-captured-write` static rule (outer local/top-let/field/index/env assignment and nested proc in callback) | 1 (`checker-streams`; plus 3 `par-map-work-list`/`par-map-result` rows also need runtime write enforcement) | 1 (`checker-streams` row) | 3 runtime captured-write rows (`par-map-result` 2, `par-map-work-list` 1) + 1 traceback row |
| `par-map` worker stop/cancel/deadline and real concurrency (still sequential lowering) | ~18 (`par-map-stop` 8, `par-map-work-list` 10) | 0 | 18 |
| Live stream stage laziness (collect-before-stage changes pull/cleanup order) | ~54 (`stdlib/streams`) + ~9 (`stream-options`) | 0 | ~63 |
| `run.stream` / capture / accept stream semantics | ~60 (`run.xsh` 29, `run-accept-stream-capture` 15, `run-accept` 10, `run-accept-cross-feature` 7) | 0 | ~60 |
| Unrelated host/module rows (`unix_process`, `unix_daemon`, `process_frames`) | ~32 | 0 | ~32 |

Baseline totals for the six targeted frontier files: 168 reference rows, 98 unmatched;
after: 168 reference rows, 81 unmatched, **17 rows flipped to `match`**, protected
in-scope 70/70 matched, `protected.regressed == []`, `problems == []`.

### Before / after per file (targeted frontier, `--baseline baseline.json`)

| File | Baseline unmatched | After unmatched | Flips |
| --- | ---: | ---: | ---: |
| `tests/xsh/stage-functions.xsh` | 12 | 5 | +7 |
| `tests/xsh/stdlib/stage-engine-oracles.xsh` | 11 | 3 | +8 |
| `tests/xsh/checker-streams.xsh` | 8 | 6 | +2 |
| `tests/xsh/par-map-result.xsh` | 4 | 4 | 0 |
| `tests/xsh/stream-options.xsh` | 9 | 9 | 0 |
| `tests/xsh/stdlib/streams.xsh` | 54 | 54 | 0 |
| **Total** | **98** | **81** | **+17** |

Rows flipped to `match`: `test_stage_functions_use_one_item_calls_and_per_call_defaults`,
`test_named_stage_call_uses_one_item_function_binding`,
`test_stage_functions_supply_independent_aggregate_defaults`,
`test_stage_functions_keep_alias_captures_configuration_order_and_nested_item_context`,
`test_stage_functions_keep_imported_alias_capture_and_defaults`,
`test_stage_functions_keep_qualified_import_identity_and_defaults`,
`test_stage_functions_cover_keys_sinks_named_configuration_and_results`,
`test_checker_accepts_sort_by_desc_named_argument`,
`test_checker_rejects_par_map_writes_to_captured_bindings`,
`test_stage_engine_flat_map_collection_error_keeps_item_context`,
`test_stage_engine_map_and_flat_map_block_failures_keep_item_context`,
`test_stage_engine_nested_callback_error_wraps_once`,
`test_stage_engine_nested_flat_map_collection_error_wraps_once`,
`test_stage_engine_nested_map_in_par_map_error_keeps_inner_attribution`,
`test_stage_engine_nested_mapped_producer_flat_map_error_wraps_once`,
`test_stage_engine_nested_par_map_error_wraps_once`,
`test_stage_engine_projection_fallbacks_keep_results_and_map_errors`.

## Implementation

- `apps/bxsh/src/lower.blood`:
  - `pipe_call_fn` lowers named stage callables with per-call default arguments
    and an empty variadic rest list, validating arity before emitting `OP_CALL_FN`.
  - `lw_is_cb` and `pipe_cb` recognize callable values and immutable top-let/module
    aliases (resolving the direct function through the `TY_FN` payload) so
    `map(format)` and `map(helpers.format)` call the underlying function with its
    defaults and captured environment instead of requiring an exact arity.
  - `emit_stage_item` and `pipe_map_loop`/`pipe_flatmap_loop` emit `OP_TRACE_STAGE`
    item-index updates in the stage loop; `flat-map` now collects a `Stream`
    callback result before concatenating, so stream-returning flat-map callbacks
    work and failures surface at the right item.
- `apps/bxsh/src/checker.blood`:
  - Removed the blanket `stream stage callable must be pure` rejection for named
    functions; replaced it with the reference effect-bound rule: an explicitly
    bounded/pure caller must cover the named callable's declared effects
    (`check.effect-violation`), while script scope and effectful callers may pass
    effectful procs (`[fs]`, `[process, error]`, …).
  - Callable stage spread arguments (`...options`) are no longer counted as a
    second callable; `sort-by` rejects unknown named parameters (`check.named-arg`).
  - Added `check.par-map-captured-write`: assignments in a `par-map` callback to
    outer locals, top-level bindings, fields/indexes rooted at outer bindings,
    caller environment assignments (without an inner `env` scope), and nested proc
    declarations are rejected.
- `apps/bxsh/src/evaluator.blood`:
  - Machine stage error stack (`stage_err_names`/`stage_err_items`) pushed for
    `map`, `par-map`, `flat-map` (attributed as `map`) and updated per item by
    `trace_stage_op` (`ia == 2`).
  - `set_status` wraps the first `EVAL_TRAP` with
    `stream stage \`<stage>\` item <N> failed: <message>` once, preserving abort
    errors/raises, and emits the `stream.item.error` trace leaf with
    `stage=b"..." item_index=N`.
  - Error renderer recognizes wrapped stage errors (`err[runtime.error]` diagnostic
    and `err: division-by-zero:` / `integer-overflow:` / `index-out-of-range:`
    prefixes).
- `apps/bxsh/tests/streams_lower_tests.blood`: added
  `streams_lower_stage_callable_defaults_and_rest` (defaults, rest, alias),
  `streams_lower_stage_item_error_context` (map/nested map/flat-map wrapping),
  and `streams_lower_effectful_named_stage_callable_is_accepted`.
- `apps/bxsh/tests/tier_a_diagnostics_tests.blood`: updated the stale purity
  expectation to accept an `[fs]` named stage callable (reference accepts it).

## Gates (final binary)

- Build: shared store HIT `23bbda29…`, `bxsh.main` and `bxsht.main` both `ok: true`,
  `chain: dev-apps-build: ok`.
- `stage4 --json check`: `ok: true`, `diagnostics: []`
  (`receipts/streams-par-map/check.json`).
- `stage4 --json test bxsh` (uncached, fresh DB): picked 448, executed 448,
  passed 448, failed 0, skipped 0, `ok: true`, exit 0
  (`receipts/streams-par-map/bxsh-test.json`)
- Oracles on final binary (`scripts/oracle.py verify`, `--sanitize-receipts`):
  - s1: `pass: true`, verdicts `{"match": 7}`, problems `[]` (`verify-s1.json`)
  - x12a: `pass: true`, verdicts `{"match": 2}`, problems `[]` (`verify-x12a.json`)
  - argv: `pass: true`, verdicts `{"match": 12}`, problems `[]` (`verify-argv.json`)
- Targeted frontier (6 files, `--jobs 1 --timeout 300 --memory-mb 8192
  --baseline apps/bxsh/compat/frontier/baseline.json`): matched 87 / 168,
  unmatched 81, `protected: in_scope 70, matched 70, regressed []`,
  `problems: []` (`receipts/streams-par-map/frontier-targeted.json`).
- Additional targeted frontier on run/accept/par-map files (`run.xsh`,
  `run-accept.xsh`, `run-accept-stream-capture.xsh`, `run-accept-cross-feature.xsh`,
  `par-map-worker-propagation.xsh`, `--jobs 1 --timeout 60`): reference 109, matched
  46, unmatched 63 (unchanged from baseline 63), `protected: in_scope 46, matched 46,
  regressed []`, `problems: []` (`receipts/streams-par-map/frontier-run-files.json`).

### Commands

```sh
# Build
MAIN=/Users/josh/repos/laputa-systems/transfusion
env HOME="$PWD/.work/home" TMPDIR="$PWD/.work/tmp" XDG_CACHE_HOME="$MAIN/.work/cache" \
  TRANSFUSION_CACHE="$MAIN/.work/cache" TRANSFUSION_TMP="$PWD/.work/tmp" \
  TRANSFUSION_DEV_STORE="$MAIN/.work/cache/devbuild" BLOOD_COLOR=never \
  SDKROOT=/Applications/Xcode.app/Contents/Developer/Platforms/MacOSX.platform/Developer/SDKs/MacOSX.sdk \
  sh bootstrap/buildlib-tasks build.xsh run apps/build

# Check / bxsh tests (from $WT/.work/chain/apps-ws, fresh DBs)
ENTRY="$MAIN/.work/cache/devbuild/entries/23bbda29cabbb774133e1eae8dc5eb7200ef6efbce6c4a430de88f5794247ca0"
env BLOOD_STD_STORE="$WT/.work/chain/dev-std-store" BLOOD_OBJ_CACHE=0 \
  BLOOD_NO_VERDICT_CACHE=1 BLOOD_COLOR=never HOME="$WT/.work/chain/home" \
  TMPDIR="$WT/.work/chain/tmp" "$ENTRY/stage4" --db "$WT/.work/chain/db-streams-check2" --json check
env BLOOD_STD_STORE="$WT/.work/chain/dev-std-store" BLOOD_OBJ_CACHE=0 \
  BLOOD_NO_VERDICT_CACHE=1 BLOOD_COLOR=never HOME="$WT/.work/chain/home" \
  TMPDIR="$WT/.work/chain/tmp" "$ENTRY/stage4" --db "$WT/.work/chain/db-streams-test2" --json test bxsh

# Targeted frontier (exact command)
python3 "$MAIN/scripts/frontier.py" run --candidate "$WT/.work/chain/out/xsht" \
  --candidate-xsh "$WT/.work/chain/out/xsh" --source "$MAIN/.work/xsh-ref" \
  --baseline "$MAIN/apps/bxsh/compat/frontier/baseline.json" \
  --file tests/xsh/stage-functions.xsh \
  --file tests/xsh/stdlib/stage-engine-oracles.xsh \
  --file tests/xsh/checker-streams.xsh \
  --file tests/xsh/par-map-result.xsh \
  --file tests/xsh/stream-options.xsh \
  --file tests/xsh/stdlib/streams.xsh \
  --jobs 1 --timeout 300 --memory-mb 8192 --out-dir "$WT/.work/tmp/frontier-targeted2"
```

## Gaps (remaining sub-causes not fixed in this lane)

- `par-map` is still lowered as a sequential `map` loop (no worker processes,
  cancellation, deadline or queue work-list concurrency): all `par-map-stop` /
  `par-map-work-list` watchdog/timeout and `process.list` rows remain, including
  `test_par_map_under_a_deadline_leaves_no_child_running` and early break/failure
  stop tests. `par-map` jobs validation (`stream worker count must be positive`) is
  also absent.
- `par-map` runtime environment isolation (`par-map-captured-write` through called
  procs/erased callables/env handles, and `par-map` reduce fusion) is not enforced;
  only the static checker rule exists. `par-map-result` uncaught propagation also
  still lacks the reference proc traceback frame (`proc check_all at`).
- Stream stages over `Stream` sources are still collected eagerly before stage
  execution, so live pull/defer ordering rows in `stdlib/streams.xsh` and
  `stream-options.xsh` differ; `table.print` named option diagnostics and
  `stream-option-migration` parse diagnostics remain.
- `run.stream` / `run.accept` capture and late stream policy semantics (plus lenient
  `run` process frames) remain untouched (~60 rows).
- Stage field projection on metadata-unavailable entries still reports
  `missing-field` instead of `metadata-unavailable` with the field span (2
  `stage-engine-oracles` rows), and the `frame_stage_materializers` min/max trap
  remains.
- `unix_process`, `unix_daemon`, `process_frames` (~32 rows) are independent module
  gaps outside this lane.
