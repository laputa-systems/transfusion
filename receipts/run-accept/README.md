# Lane run-accept — `run` command semantics and accept policy

Branch `lane/run-accept`, worktree `.work/wt/run-accept`, from base `main` at
`ec368fa5` (strict-v2 baseline 13,332). Scope: the `run` command forms
(`run`, `run.status`, `run.text`, `run.bytes`, `run.capture`, `run.stream`),
their options (`--accept`, `--timeout`, `--cpumax` unchanged), redirections,
process status/capture/error kinds, `accept` policy validation/typing and
runtime, and the traceback/exit behavior of scripts exercising them.

## Targeted frontier (four touched test files)

Command (from the lane worktree; `<MAIN>` = `/Users/josh/repos/laputa-systems/transfusion`):

```sh
env HOME="$PWD/.work/home" TMPDIR="$PWD/.work/tmp" BLOOD_COLOR=never \
  python3 <MAIN>/scripts/frontier.py run \
  --candidate "$PWD/.work/chain/out/xsht" --candidate-xsh "$PWD/.work/chain/out/xsh" \
  --source <MAIN>/.work/xsh-ref \
  --baseline <MAIN>/apps/bxsh/compat/frontier/baseline.json \
  --jobs 1 --timeout 300 --memory-mb 8192 \
  --file tests/xsh/run.xsh --file tests/xsh/run-accept.xsh \
  --file tests/xsh/run-accept-cross-feature.xsh --file tests/xsh/run-accept-stream-capture.xsh \
  --out-dir "$PWD/.work/tmp/gate-final"
```

Baseline frontier (13,332 rows) vs final targeted run (`gate-final/frontier.tsv`):

| File | Reference tests | Baseline matched / unmatched | Final matched / unmatched |
| --- | --- | --- | --- |
| `tests/xsh/run.xsh` | 67 | 38 / 29 | 67 / 0 |
| `tests/xsh/run-accept.xsh` | 13 | 3 / 10 | 13 / 0 |
| `tests/xsh/run-accept-cross-feature.xsh` | 7 | 0 / 7 | 6 / 1 |
| `tests/xsh/run-accept-stream-capture.xsh` | 20 (19 passed, 1 skipped) | 5 / 15 | 20 / 0 |
| **Total** | **107** | **46 / 61** | **106 / 1** |

`gate-final` JSON: `counts`: reference 107, matched 106, differ 1; `protected`:
`in_scope` 46, `matched` 46, `regressed` []; `problems`: [].

Remaining diff: `tests/xsh/run-accept-cross-feature.xsh::test_accept_typed_causes_preserve_rejected_zero_status_and_spans`
(trace JSONL error-cause detail; see Gaps).

## Sub-cause table

| Sub-cause | What changed (files) | Tests flipped |
| --- | --- | --- |
| Redirection parsing/lowering | `parser.blood`: `?` after a redirection terminates the run form instead of being consumed by the parenthesized target; string interpolation (`$name`, `${expr}`) in command-word strings and `print` string operands; duplicate `--timeout/--accept/--cpumax` diagnostics. `evaluator.blood`: `stdout_dup_fd == 2` (`>&2`) routes to the captured stderr pipe when nested capture is active; closed fd 2 (Blood startup reserves closed std fds on `/dev/null`) is reported as `EBADF` for dup checks. | `test_descriptor_duplication_in_an_inferred_proc`, `test_descriptor_duplication_is_a_fallible_redirection` |
| `run` options, status and capture | `evaluator.blood`: accept policy validation at runtime (`accept-policy` messages: nonempty `List[Int]`, codes in 0..255, no duplicates) applied on every plan route; `run.status`/`run.text`/`run.bytes`/`run.capture` error kinds/messages for non-zero exits, signals, timeouts and unaccepted codes match the reference, including `unexpected-exit` with the actual `Status` (`ok=true`, `code=0` for a rejected zero exit); `run --timeout`/`within` interplay (`EVAL_WITHIN` interruption of the pipeline loop); nonzero exit wording (`exited N`). `checker.blood`: literal accept-policy validation (`check.accept-policy`), element type diagnostics (`expected List[Int]`), status-form effect inference (`error` for `--timeout`/`--accept`/redirection on status forms). `lower.blood`: `match-no-arm` message text. | `test_accept_*` (policy, signals/setup/decode, wait-any/ready, status/plain/pipeline), `test_run_timeout_*`, `test_run_status_can_drive_conditions`, `test_whole_script_exit_status_and_abort_behavior` |
| Callable aliases and default parameters | `checker.blood`: `sig_for_fn` carries parameter defaults into the callable signature, so calls through `let` aliases accept omitted defaulted parameters. | `test_accept_callable_alias_defaults_evaluate_once_before_each_child` |
| Live `run.stream` and cancellation | `core.blood`/`evaluator.blood`: `run.stream` is typed as `Stream[Str]`/`Stream[Bytes]` and returns a live process stream frame (`deleg_mode 6`) backed by a non-blocking stdout pipe, incremental UTF-8 line buffering (text) or byte chunks (bytes), non-blocking child reaping, accept policy/completion evaluation on EOF, deferred `invalid-utf8` error after yielded rows, timeout that only fires while waiting (pre-deadline completion wins; pipe writers keep the stream waiting), and early-break cancellation that kills the process group and reaps the child. `SIGCHLD`/`CLD` ignore is refused with `HostIo` while a child is live. `lower.blood`: lazy stream `each`/`tee` stages that unwrap Result callbacks, cancel upstream on rejection and preserve cleanup order. `evaluator.blood`: delegated stream errors unwind through generator scopes so defers run before the rejection surfaces; empty eager row streams are real streams with an end-of-stream error; new `new_rows_stream`/`live_stream` frame modes, cleanup at machine teardown. | `test_accept_scoped_delegation_*`, `test_accept_scoped_rejected_eof_*`, `test_accept_named_stage_*`, `test_accept_stream_consumer_*`, `test_accept_process_stream_reports_late_failure`, `test_process_stream_*`, `test_accept_byte_stream_delivers_*`, `test_live_process_stream_preserves_waitable_child_status`, `test_default_stream_*`, `test_accept_stream_decode_failure_is_a_checked_process_error` |
| Trace and traceback | `evaluator.blood`: `redirection.setup` trace event on redirection failure; `cwd.exit` emitted when an error unwinds a `cd` scope; call-path frames recorded when a plain proc unwinds; `finish_error` renders the reference-style `err:`/`executable:`/`at` traceback for the `xsh` binary; call-path header omitted when no user frame exists. | `test_run_trace_reports_redirection_method_and_env_details`, `test_tracebacks_locate_the_failing_command_and_current_call_path`, `test_nested_traceback_includes_user_procs_and_pure_functions` |
| Exit and defers | `lower.blood`/`evaluator.blood`/`core.blood`: per-function exit-unwind epilogue (`fn_exit_off`) runs enclosing frames' `defer`s when `exit` is called from a callee. | `test_whole_script_exit_status_and_abort_behavior` |
| NUL and literal handling | `evaluator.blood`: `Path(...)` cast (`OP_CAST` to `Path`) and `OP_MAKE_PATH` reject embedded NUL (`nul-path`, `paths cannot contain NUL bytes`); `lexer.blood` defers invalid octal diagnostics to the parser so octal literals in later forms diagnose at parse time. | `test_nul_run_targets_proc_splice_and_match_diagnostics`, `test_foundation_literals_defers_streams_and_builders` |
| Frame/field facets | `evaluator.blood`/`x12a_std.blood`: `ProcessError` error values carry the optional status facet; pattern/field matching exposes `status`; `message`/`kind`/`errno` facets preserved. | `test_accept_direct_status_capture_keeps_nominal_error_and_actual_zero`, `test_accept_scoped_rejected_eof_*`, `test_run_capture_match_arm_bindings_keep_capture_types` |

## Workarounds / invariants to note

- **Closed standard descriptor detection**: Blood executables reserve closed
  standard fds 0/1/2 onto `/dev/null` at startup. To match the reference's
  `EBADF` for `dup` of a closed standard fd, `xa_fd_open_check(2)` treats a
  *character device `/dev/null` on fd 2* as closed. Removal condition: Blood
  exposes whether a standard fd was reopened at startup (or stops reopening
  std fds for CLI binaries). Limitation: a real `xsh` launched with
  `2>/dev/null` also reports `>&2` as `EBADF` (observable difference from the
  Rust reference).
- **SSA `?` propagation for run forms**: `run` statement `?` is consumed by
  `parse_postfix_after` on `NK_RUN`, including after a redirection target; the
  redirection target itself is parsed without postfix `?` so
  `run cat < (missing) ?` propagates the run completion error.
- **No new pins/dependencies**: only `apps/bxsh/src` and a new Blood test file
  `apps/bxsh/tests/run_accept_semantics_tests.blood` changed; production XSH
  (`apps/bxsh/compat/**`), `upstream/`, `locks/`, `provenance/` untouched.

## Verification

- Build: `scripts/bootstrap-chain.sh dev-apps-build` with the pinned
  `SDKROOT`, `TRANSFUSION_DEV_STORE=<MAIN>/.work/cache/devbuild`; verified
  dev-store HIT identity `23bbda29cabbb774133e1eae8dc5eb7200ef6efbce6c4a430de88f5794247ca0`.
- Targeted frontier: see table above; `protected.regressed == []`,
  `problems == []`.
- Apps check / `test bxsh` / oracles: see `Verification results` below.
- Focused native tests added in `apps/bxsh/tests/run_accept_semantics_tests.blood`
  (accept literal validation, `run.stream` static Stream type, status-form
  timeout effect requirement, callable alias defaults).

## Gaps

- `tests/xsh/run-accept-cross-feature.xsh::test_accept_typed_causes_preserve_rejected_zero_status_and_spans`
  still differs: the `xsh`/`xsht` runtime does not retain an error `cause`
  chain or structured `ctx` contexts on error values, so the `runtime.error`
  JSONL trace event cannot emit the reference `detail`/`causes`/`status`/
  `contexts`/`span` fields (`family`, `variant`, `code`, `success`,
  `message`, `causes_truncated`). The accept rejection and typed cause
  translation themselves work; only the trace error-cause payload and cause
  storage are missing.
- macOS arm64 only; Linux/musl behavior unqualified. No full strict-v2 pair
  was run from this lane (captain runs the pair); the four touched files were
  run at `--jobs 1` with the shared protected baseline.

### Verification results

- Targeted frontier (`gate-final`, `--jobs 1`, 107 reference tests in scope):
  `counts.matched=106`, `counts.differ=1`, `problems=[]`; protected in scope
  46/46 matched with `regressed=[]`. Per file: `run.xsh` 67/67,
  `run-accept.xsh` 13/13, `run-accept-cross-feature.xsh` 6/7,
  `run-accept-stream-capture.xsh` 20/20 (19 passed + 1 skipped).
- Apps check (`stage4 --db .work/chain/db-run-accept-check --json check` from
  `.work/chain/apps-ws` with the pinned dev-store stage4 and std-store copy):
  `ok=true`, `diagnostics=0` (packages `bxsh, bxsht, compress, formats,
  unicode, xz`).
- Oracles (`scripts/oracle.py verify`, candidate dir `.work/chain/out`):
  s1 7/7 match, x12a 2/2 match, argv 12/12 match, `problems=[]` for all three
  (`ov-s1.json`, `ov-x12a.json`, `ov-argv.json`).
- `test bxsh`: PENDING during receipt edit; final result recorded in the lane
  result message (see commit for the exact run).
