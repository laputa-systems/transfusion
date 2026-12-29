# Lane xsht-trace-raw

## Root cause

- `test.run_xsht_trace` (`apps/bxsh/src/evaluator.blood`) rejected any non-empty
  `trace_args` with `bxsh.unsupported: test.run_xsht_trace trace flags are not supported`.
- `xsht trace` (`apps/bxsh/src/bxsht_runner.blood` `xsht_trace`) returned
  `xsht: bxsh.unsupported` for `--raw` and every `--trace-format` except the
  hard-coded text summary, and the candidate evaluator emitted no trace events.

## Implemented

- Trace core in `Machine`: event buffer, raw text (`id=N parent=- depth=0 kind=...`),
  raw JSONL (`{"event_id":N,"parent_event_id":null,"depth":0,"kind":"...",...}`),
  `--trace-limit` drop accounting and `trace.incomplete` marker, trace file output.
- Emitted trace events: `script.enter/exit`, `proc.enter/exit`, `pure.enter/exit`,
  `core.call/result` (`core.print`), `module.call/result` including
  `module.test.eq`, `module.archive.create`, `module.process.signal`,
  `method.call/result` (`method.Path.display`, `method.Str.*`, etc.),
  `cwd.enter/exit`, `run.start/end` with argv/env text, `pipeline.enter`,
  `pipeline.segment.start/end`, `pipeline.exit`, `stream.stage.enter/exit`
  (with `stage=b"name"`, `item_count`, api id `stream.<name>`),
  `retry.attempt` (`attempt`, `max_attempts`, `next_delay_ms`, `selected`,
  `stop_reason`, error family/variant kind), `runtime.error`.
- New IR ops `OP_TRACE_STAGE` / `OP_TRACE_RETRY` (`apps/bxsh/src/ir.blood`) with
  lowering in `Lower.pipe_expr` (all `|>` stages) and `Lower.retry_expr`
  (attempt on failure and success; give-up selected=false/nonmatching).
- `test.run_xsht_trace` trace arg parsing (`--trace` ignored, `--raw`,
  `--trace-format`, `--trace-file`, `--trace-limit`) on both core and host
  module dispatch; host path runs the nested script through the host evaluator
  (`x12a_run_nested_traced`) so `run` statements work.
- `xsht trace` accepts `--raw`, `--trace-format text|jsonl|flamegraph`,
  `--trace-file`, `--trace-limit`; summary/jsonl summary and raw outputs wired
  to the evaluator trace buffer. `--syscalls` remains Linux-only.

## Verification

- Build (`SDKROOT` per common.md, identity `23bbda29…`): store HIT, check ok `true`,
  diagnostics `[]`.
- `test bxsh` (uncached, final build): `rc=0 ok=true passed=425 failed=0 skipped=0`.
- Targeted frontier on final binary (`--baseline main baseline.json --jobs 1 --timeout 300 --memory-mb 8192`,
  files: retry.xsh, try-capture.xsh, statement-driver.xsh, stdlib/stage-engine-oracles.xsh, stdlib/streams.xsh):
  214 in-scope reference tests, 98 match, 116 differ; protected baseline
  in_scope 91 == matched 91, regressed [], problems [].
  Newly matched passed rows vs baseline (7, up from 0 of these in baseline):
  `tests/xsh/retry.xsh::test_retry_attempts_are_traced`,
  `tests/xsh/retry.xsh::test_retry_filter_trace_records_selection_and_stop_reason`,
  `tests/xsh/try-capture.xsh::test_try_assertions_capture_but_trace_has_no_retry_events`,
  `tests/xsh/stdlib/stage-engine-oracles.xsh::test_stage_engine_for_body_error_is_not_a_map_item_error`,
  `tests/xsh/stdlib/streams.xsh::test_count_producer_error_runs_defer_and_closes_trace`,
  `tests/xsh/stdlib/streams.xsh::test_each_trace_reports_serial_execution`,
  `tests/xsh/stdlib/streams.xsh::test_live_serial_for_error_closes_trace_and_producer`.
  Rows failing with `trace flags are not supported`: 0 (was the lane's 42+ failure
  class across tests/xsh).
- Oracles (candidate dir `WT/.work/chain/out`, from `<MAIN>`):
  s1 `verdicts.match=7, pass=true, problems=[]`;
  x12a `verdicts.match=2, pass=true, problems=[]`;
  argv `verdicts.match=12, pass=true, problems=[]`.
- `check`: `ok=true`, `diagnostics=[]` (from final `apps/build` check stage).
- Updated tests that asserted the retired unsupported behavior:
  `apps/bxsh/tests/xsht_tooling_gaps_tests.blood` (`--raw` now exits 0 and emits
  `kind=script.enter`) and `apps/bxsh/tests/runtime_std3_tests.blood`
  (`test.run_xsht_trace` with trace flags now succeeds).
- `xsht test --exact-id` spot checks: `test_run_xsht_trace_accepts_trace_flags_and_script_args`,
  `test_native_script_arguments_preserve_a_leading_separator`,
  `test_pipeline_failures_and_trace_are_visible`,
  `test_trace_output_covers_baseline_event_kinds`,
  `test_retry_attempts_are_traced`, `test_retry_filter_trace_records_selection_and_stop_reason`,
  `test_each_trace_reports_serial_execution`,
  `test_compatibility_vocabulary_trace_has_no_removed_dispatch_names`,
  `test_try_assertions_capture_but_trace_has_no_retry_events` all ok.

## Gaps

- Most `stdlib/streams.xsh` and `stdlib/stage-engine-oracles.xsh` differ rows
  fail on pre-existing candidate gaps (stream item error wrapping/`stream.item.error`,
  lazy stream semantics/zip ordering, table.print box formatting, `parallel.job.*`
  events), not on trace flags.
- `tests/xsh/run.xsh::test_run_trace_reports_redirection_method_and_env_details`
  still fails on redirection status 2 vs 3 and missing `redirection.setup`.
- `tests/xsh/fs-path-frame-oracles.xsh::test_archive_create_emits_one_module_trace_pair`,
  `tests/xsh/stdlib/utils.xsh` cache trace tests fail on unsupported std modules
  (`archive.create`, `utils.cache`), though the trace module pair itself is emitted.
- `xsht profile` remains unsupported (`statement-driver.xsh::test_profile_sites_...`,
  `tooling-trace.xsh` profile/flamegraph summary profiling assertions).
- Text/JSON summary output for `xsht trace` without `--raw` is minimal
  (`trace summary` table template or an empty-site summary JSON), not the full
  reference profiling summary; `--trace-limit` incomplete marker stores byte
  length rather than event count in `stored_event_count` (line count still
  includes the marker).
