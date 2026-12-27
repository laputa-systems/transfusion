# callable-values lane — callable-typed values, module contracts, atomically/lowering

Scope: **macOS arm64 only** (`aarch64-apple-darwin`), dev build on the campaign host.
Production XSH is unchanged; reference authority is pinned Rust XSH at
`6aa5a740ab1fb218bad6ec161c96edbfda9d99c8` in `<MAIN>/.work/xsh-ref` with probes from
`<MAIN>/.work/ref/{xsh,xsht}`. No BPOZ source or harness was copied; no roadmap, TODO
or pin edits.

## Inputs / branch

| Input | Value |
| --- | --- |
| Base | `origin/main` `ed6d264e` |
| Merged main | `origin/main` `d74c7f52` (includes `regress-fix-checks` `c8187cc1`, checker-strict `93832d68`, `lane/regress-fix-runtime` `d74c7f52`, expect/tooling lanes); `lane/regress-fix-runtime` merged directly in `b34920c0` and `514ed1dc`, `origin/main` itself is an ancestor of `514ed1dc` |
| Branch | `lane/tier-a-callables` |
| Dev-store entry | identity `5e9418e7aad93f581ccfa2e62e9f1ac3c62b936e1dc39af84679fa0d7eeedb1c` (HIT) |
| stage4 sha256 | `c3ee21e946aedfb12469d5bb210bc942593ff98e915c6a04df65faba6e66e348` |
| std-store manifest sha256 | `345972e6124c3c35dcfa9df5095890a7af920673349419a5362148a933efc83d` |
| Candidate `xsh` | 3,684,384 B, SHA-256 `174138fe7e984239053f3cc4b291b82dd1b0dff2ea99d816bdff7a08eca2435b` |
| Candidate `xsht` | 4,329,617 B, SHA-256 `a633bf2ef01cad39475730c6ed169507fab201edc346127556758d16d8d0cd61` |
| Host | macOS arm64 (Darwin), dev build |

## Implementation

- `apps/bxsh/src/parser.blood`:
  - Callable types `pure(...) -> T` / `proc(...) [effects] -> T` parse into a
    `TYK_CALLABLE` node (`NK_TYPE` flag 0 pure, flag 1 proc; `NK_PARAM` children with
    rest/default flags; `NK_CAP` effect children; return type child).
  - Module contracts `type X = module { ... }` parse as `TYK_MODULE` with exported
    `let`/`var` fields and `pure`/`proc`/`stream` members (optional flag honored)
    instead of being skipped as an opaque brace block.
  - `atomically replace` destination ends at `as NAME {`, parsed as the scope
    temporary-name binding (missing `as NAME` is a parse error).
  - `loop { ... }` parses as `NK_WHILE` flag 1; `break` accepts an optional value
    expression (stopping at newline/closing brace/comma/semicolon/`when`/`unless`).
- `apps/bxsh/src/core.blood`:
  - `TY_CALLABLE` (19) backed by per-program signature tables `sig_pure`, `sig_ret`,
    `sig_effects`, `sig_param_{start,len,name,type,default}`; `ty_name` renders the
    signature; helpers `ty_callable`, `add_callable_sig`, `add_callable_param`.
- `apps/bxsh/src/checker.blood`:
  - Callable types resolve to `TY_CALLABLE`; parameter defaults are checked in the
    declaring module; duplicate/unnamed/rest-parameter shapes are rejected with
    `check.callable-type`; callable compatibility (`fn_fits_callable`,
    `sig_fits_sig`, `callable_ret_fits`) checks purity/effects, parameter names,
    arity/defaults, and return/error-family widening.
  - Calls through callable-typed local bindings, record fields, pattern bindings and
    module contract members (`check_callable_value_args`, `check_call_sig_args`,
    `check_call_bind_args`) bind positional, named, spread and default arguments
    against the callee signature (unknown names, duplicate binding, missing/extra
    arguments and type mismatches are rejected).
  - Module contracts become record types whose callable members keep signatures;
    a module value's field call/projection and passing a module to a contract-typed
    parameter are checked.
  - `guard let` facts narrow only optional subjects (not Result error payloads);
    `if let`/optional wildcard narrowing kept; `loop` expressions type from their
    `break` values and diverging loops (`while true`, `loop`) don't require a tail.
  - `atomically replace` scope: destination must be `Path`, binds `NAME: Path` inside
    the body (immutable), requires `fs`, and the body tail must be `Unit`; `cd`/`env`/
    `within` scope tails yield the inner value.
  - Record field projection through a constant string key keeps the field type for
    callable-map method calls; `Result.context` keeps the Result payload type.
  - `type as` conversion accepts the reference destination forms including
    `atomically replace ... as NAME {` boundaries and reports `check.unknown-type`
    only for genuinely unknown types.
  - Effect scan ignores callable-typed callee values (their signature carries the
    declared effects).
- `apps/bxsh/src/lower.blood`:
  - Calls to callable values (`CK_CALL_FNVAL`/module-callable values) lower by the
    checker signature: positional/named/spread-by-record-literal/default arguments,
    coercing to declared parameter types before `OP_CALL_VALUE`.
  - Method spread arguments (`...record_value`) on record-typed receivers lower to
    field-name/value pairs instead of failing lowering.
  - `loop`/`while` expressions lower `break value` through a `break_vals` list and
    `OP_PHI_MANY` result; `break` without a value yields Unit.
  - `atomically replace dest as NAME { body }` lowers to `fs.temp_sibling(dest)`,
    body (with its defers flushed before the rename), `Path.rename(tmp, dest)`,
    and removal of the temporary on failure/early exit; the bound name is a local
    `Path`.
- Follow-up fixes from the first protected landing-gate run (commit `8213c010`):
  - `checker.blood`: `.call(...)` method dispatch accepts `TY_CALLABLE` receivers
    (`constant-key-projections.xsh` calls callables through `.call`).
  - `checker.blood`: module-contract and record-type field registration resolves all
    member types first and appends the resolved fields afterwards. Incremental
    `add_record_field` calls interleaved with `ensure_builtin_record` (e.g. a member
    typed `MimeInfo`/`NetworkCollection` creating a builtin record mid-members) broke
    the contiguous `rec_field_start`/`rec_field_len` invariant and dropped later
    contract fields (`system-report.xsh`).
  - `checker.blood` (commit `5e8c7200`): nested callable signatures are now built
    after all parameter types are resolved (an inner callable parameter type used to
    interleave with the outer signature's `sig_param_*` appends and corrupt outer
    parameter names/counts, e.g. `owned_case.execute` vs `Runner`), and `==`/`!=`
    accept a callable-typed value compared with a function value.
  - `checker.blood` (commit `c41cc4a3`): reference effect coverage
    (`effect_covers`: `io` covers `fs`, `net`, `process`, `env`) applied in
    callable signature compatibility, `fn_fits_callable`, declared effect bounds
    and the `atomically` `fs` requirement (`core_trace.xsh`'s `[fs, net, process,
    env, time, error, io]` operation fits `Operation` allowing `[fs, process,
    time, env, io, error]`; a net-only requirement against `[fs, time, error]`
    stays rejected).
  - Test fixtures renamed off the reserved word `use` (`invoke`) after main's
    checker-strict parser began rejecting `use` as a declaration name
    (commit `c4fd9f0e`); matches the reference parser rejection.
  - `lower.blood`: `??` on a flow-narrowed optional (flag 16, already unwrapped by
    `OP_OPTION_PAYLOAD` in lower) returns the payload instead of failing
    `?? operand is not Option or Result` (`core/lib/checksums.xsh` and ~260 protected
    core/tests rows).
- `apps/bxsh/src/evaluator.blood`:
  - `fs.temp_sibling(path)` host/module helper: validates a final component, picks a
    non-existent `.name.<random>.tmp` sibling in the same directory (name truncated
    to 243 bytes), returns `Result[Path]`.
  - `Path.rename(to, overwrite = false)` runtime method with EEXIST/report mapping.
  - `Result.context(kind)` returns the Result unchanged (payload and error preserved).
  - `OP_MAKE_RESULT_ERR` accepts callable/map payloads for the host error family in
    addition to error-family variants.
- Tests:
  - New `apps/bxsh/tests/callable_values_tests.blood` (5 tests):
    pattern/record/map callable calls, named/spread/default capture and
    `Result.context`, callable compatibility/covariance/effects/purity, module
    contract callables with defaults, loop expressions/optional narrowing/scopes/
    `atomically` lowering, and negative controls (unknown/extra/duplicate names,
    wrong argument types, pure-into-proc, effect superset, renamed parameter,
    narrower error family, invalid callable declarations, module contract mismatch,
    atomically missing `as NAME`).
  - Updated stale fixtures:
    - `fail_closed_tests.blood` and `frontier_lower_b2_tests.blood`: the fail-closed
      lowering control used `atomically replace p"a" { ... }` as an unsupported scope;
      `atomically` now lowers, so the control uses `ctx "x" { ... }` (still
      `lower.unsupported`).
    - `frontier_lower_b_tests.blood`: callable record-field case now declares
      `proc answer() -> Int { 42 }` because the reference rejects binding a `pure`
      function to a `proc() -> Int` field (see probes).

## Reference probes

Run from `<MAIN>` with `.work/ref/xsht check` on `<WT>/.work/tmp/probes/*.xsh`:

| Probe | Reference `xsht check` | Candidate `xsht check` |
| --- | --- | --- |
| `guard_failure_callable.xsh`: `guard let left = first else { \|failure\| return failure(4) }` on `Result[Int, Scale]` | accepts (exit 0) | accepts (exit 0; previously `check.unresolved-call`) |
| `pure_into_proc_record.xsh`: `pure answer` assigned to `{load: proc() -> Int}` | rejects: `` `answer` does not fit `proc() -> Int`: expected a proc, found a pure function`` | rejects: `err[check.type-mismatch]: type mismatch` (same verdict, wording gap below) |
| `module_contract_default.xsh`: `export pure label(value: Str = "x") -> Str`, `label()` | reference parses (probe used reserved proc name `use`; module default probed through `typed-callables.xsh`/`module.xsh`) | accepts (exit 0) |
| `double_guard_narrow.xsh`: `guard let a = ctx.retries …; guard let b = ctx.retries …` | rejects: ``check.guard-binding: `guard let` binding must produce a Result or an optional value`` | accepts — pre-existing missing `check.guard-binding` check (gap below) |

The reference `tests/xsh/typed-callables.xsh` and `tests/xsh/stdlib/module.xsh`
probe sources check clean with `.work/ref/xsht check`; the candidate `xsht check`
now also exits 0 on both (previously 7 and 1 diagnostics respectively), and on
`optional-binding.xsh`, `net_sockets.xsh`, `archive.xsh`, `atomically.xsh`,
`as-conversion.xsh`, `fs_long_names.xsh`.

## Tests

- `callable_values_tests.blood`: all 5 tests pass; negative controls reject with
  `check.unresolved-call`, `check.arity`, `check.named-arg`, `check.type-mismatch`,
  `check.callable-type`, `check.type-mismatch` (module contract) and
  `parse.unexpected-token` (atomically head) as asserted.

## Gates

- Build: `sh bootstrap/buildlib-tasks build.xsh run apps/build` on the merged tree
  (`514ed1dc`: `origin/main` `d74c7f52` + callable lane, merged tree at `514ed1dc`):
  `dev-apps-build: ok` (store HIT `5e9418e7…`, 377 s; final binary hashes above).
- `stage4 --json check` (fresh DB `.work/chain/db-check-final9`, staged apps-ws,
  `BLOOD_STD_STORE=<WT>/.work/chain/dev-std-store`, `BLOOD_OBJ_CACHE=0`):
  `ok: true`, `diagnostics: []`, `head 7a62d196c82f490ca5e67bef1545bd68549caa0a4be42c3841cf709666ee569b`.
- `stage4 --json test bxsh` (fresh DB `.work/chain/db-test-final9b`, uncached):
  `picked 339, executed 339, cached 0, passed 339, failed 0, skipped 0, refused 0,
  ok true` (main tree tests + 5 lane tests including `callable_values_*`).
  The first fresh-DB attempt on the same tree timed out one runtime-lane test
  (`regress_runtime_process_run_feeds_large_stdin_whole`, 30 s watchdog under
  host load); the fresh-DB retry passed 339/339.
- Oracle S1 (`scripts/oracle.py verify --sanitize-receipts`): `pass: true`,
  verdicts `{"match": 7}`, problems `[]`, warnings `[]` (`verify-s1.json`);
  attempts 1–2 hit transient shared-host `invalid-reference` flakes, attempt 3 clean.
- x12a parity (`--selection apps/bxsh/parity/x12a-selection.tsv --reference-set
  receipts/TRF-23/reference-set.json`): `pass: true`, verdicts `{"match": 2}`,
  problems `[]`, warnings `[]` (`verify-x12a.json`).
- x10cli argv parity (`--selection apps/bxsh/parity/x10cli-argv-selection.tsv
  --reference-set receipts/TRF-39/argv-reference-set.json`): `pass: true`, verdicts
  `{"match": 12}`, problems `[]`, warnings `[]` (`verify-argv.json`).
- Protected-only landing gate (`<MAIN>/scripts/frontier.py run --candidate
  <WT>/.work/chain/out/xsht --candidate-xsh <WT>/.work/chain/out/xsh --source
  <MAIN>/.work/xsh-ref --reference-dir <WT>/apps/bxsh/compat/reference/native
  --protected-baseline <MAIN>/apps/bxsh/compat/frontier/baseline.json
  --timeout 30 --jobs 8 --memory-mb 1024 --out-dir <WT>/.work/frontier/protected-gate`,
  on the final `514ed1dc` tree (`174138fe…`/`a633bf2e…`): `problems: []`, elapsed
  `925.211` s; counts: reference 5355, matched 5327 (4298 `passed` + 2 `failed`
  matched + 1027 `skipped`), differ 28, refused 0, `timeouts_excluded` 27;
  protected: `count 5355, in_scope 5355, matched 5327, out_of_scope 0, regressed
  28` — the 28 regressed rows are all infra under host load: 27 `timeout/candidate`
  (watchdog expired) and 1 `error/unknown` (killed without detail):
  `core/tests/test-gnu-expand.xsh::test_gnu_expand_expand_log`,
  `core/tests/test-gnu-ls.xsh::test_gnu_ls_stat_vs_dirent_log`,
  `core/tests/test-gnu-nl.xsh::test_gnu_nl_nl_log`,
  `core/tests/test-gnu-od.xsh::test_gnu_od_od_endian_log`,
  `core/tests/test-gnu-readlink.xsh::test_gnu_readlink_readlink_root_log`,
  `core/tests/test-gnu-rm.xsh::test_gnu_rm_hash_log`,
  `core/tests/test-gnu-unexpand.xsh::test_gnu_unexpand_unexpand_log`,
  `core/tests/test-syslog-limit.xsh::test_counters_sum_to_the_offered_load_in_a_fixed_seed_flood`,
  `core/tests/test-uu-test-1.xsh::test_uu_test_parenthesized_literal`,
  `core/tests/test-uu-test-2.xsh::test_uu_test_some_literals`,
  `core/tests/test-uu-touch.xsh::test_uu_touch_touch_set_date_relative_smoke`,
  `dev/tests/test-ci-changes.xsh::test_a_code_change_behind_a_prose_commit_is_still_published`,
  `dev/tests/test-ci-changes.xsh::test_a_failed_lookup_runs_everything_and_says_why`,
  `dev/tests/test-ci-changes.xsh::test_a_file_moved_out_of_a_covered_path_is_published` (error/unknown),
  `dev/tests/test-ci-changes.xsh::test_a_move_out_of_a_covered_path_counts`,
  `dev/tests/test-ci-changes.xsh::test_a_pull_request_counts_only_its_own_change_when_the_base_moved_on`,
  `dev/tests/test-ci-changes.xsh::test_a_push_onto_a_passing_tip_is_diffed_and_everything_else_runs_in_full`,
  `dev/tests/test-ci-changes.xsh::test_a_release_that_is_not_an_ancestor_is_published`,
  `dev/tests/test-ci-changes.xsh::test_a_source_push_runs_everything_with_or_without_a_passing_tip`,
  `dev/tests/test-ci-changes.xsh::test_prose_since_the_last_release_is_not_published_again`,
  `dev/tests/test-ci-changes.xsh::test_the_newest_publication_is_the_one_compared_with`,
  `dev/tests/test-ci-reuse.xsh::test_tree_names_the_checked_out_tree`,
  `tests/xsh/stream-producers.xsh::test_process_stream_is_stopped_before_its_scope_defers`,
  `tests/xsh/test-selection-cli.xsh::test_exact_ids_file_accepts_selection_larger_than_argument_limit`,
  `tests/xsh/tooling-test.xsh::test_runner_lists_and_filters_native_tests`,
  `tests/xsh/within.xsh::test_within_closes_its_deadline_however_the_body_leaves`,
  `tests/xsh/within.xsh::test_within_reaches_parallel_stages_and_stream_pulls`,
  `tests/xsh/within.xsh::test_within_timeout_is_not_captured_by_try`.
- Infra recheck of those 28 ids (`--protected-baseline <WT>/.work/tmp/recheck28-baseline.json
  --timeout 180 --jobs 2 --memory-mb 2048`, `.work/frontier/protected-recheck28`):
  `problems: []`, elapsed `765.416` s, counts reference 28, matched 27 (all
  `passed`), differ 1 (`timeout/candidate`), `timeouts_excluded` 1; protected
  `count 28, in_scope 28, matched 27, regressed [tests/xsh/test-selection-cli.xsh::test_exact_ids_file_accepts_selection_larger_than_argument_limit]`.
  That one id was rechecked alone at `--timeout 600 --jobs 1 --memory-mb 2048`
  (`.work/frontier/protected-recheck1`): `problems: []`, elapsed `109.073` s,
  matched 1/1 (`passed`), regressed `[]`. Combined: all 5355 protected ids
  matched (5327 in the 30 s/1 GiB gate + 27 at 180 s/2 GiB + 1 at 600 s/2 GiB).
- Earlier gates on intermediate binaries: `c4fd9f0e`-era (`592.053` s) matched
  5339/5355 with 16 infra rows (14 timeouts + 2 memory-limit) all rechecked clean
  at 16/16 (`203.036` s); the pre-`io`-fix `856663ce…` gate's one non-infra
  failure was
  `dev/tests/test-performance-core-bench.xsh::test_the_trace_entry_reports_an_unsupported_host_as_incomplete`,
  fixed by `c41cc4a3`.

## Targeted strict-v2 sweep (8 affected files)

Scope: the eight affected reference files (`tests/xsh/typed-callables.xsh`,
`stdlib/module.xsh`, `optional-binding.xsh`, `stdlib/net_sockets.xsh`,
`stdlib/archive.xsh`, `atomically.xsh`, `as-conversion.xsh`,
`stdlib/fs_long_names.xsh`; 253 rows). Before = main baseline
`apps/bxsh/compat/frontier/frontier.tsv.gz` (main runs 19–20);
after = `<WT>/.work/frontier/cv-targeted-final7` (`frontier.tsv` sha256
`caaff86b9aea10aa1019250e30821749a643aa0f9841a7bd07e133371bebdb1b`) from
`scripts/frontier.py run --candidate <WT>/.work/chain/out/xsht --candidate-xsh
<WT>/.work/chain/out/xsh --source <MAIN>/.work/xsh-ref --reference-dir
apps/bxsh/compat/reference/native --jobs 4 --timeout 10 --memory-mb 512 --file
<each of the 8 files> --out-dir <WT>/.work/frontier/cv-targeted-final7`
(`problems: []`, 116.92 s, final binaries on merged tree `514ed1dc`; earlier
runs on intermediate binaries produced 75/178/0 matches/differ with digest
`fb36b949…`, or 76/177/0 with digest `caaff86b…` after the regression fixes).

Before: **253 tests — all refused**: 140 `refused/check.unresolved-call`
(`module.xsh` 84, `typed-callables.xsh` 56), 67 `refused/check.type-mismatch`
(`net_sockets.xsh` 31, `archive.xsh` 21, `optional-binding.xsh` 15), 46
`refused/check.unknown-type` (`atomically.xsh` 25, `as-conversion.xsh` 17,
`fs_long_names.xsh` 4).

After: **253 tests — matched 76 (74 `passed` + 2 `skipped`), differ 177, refused 0**;
0 regressed (no match existed before), 76 new matches; 175 reference-passed rows
remain `outcome/passed-to-failed`, plus 1 `signaled/signal-9` and 1
`host-blocked/failed` (both counted in differ).

| file | before rows | before cause | after match | after differ |
| --- | ---: | --- | ---: | ---: |
| `tests/xsh/typed-callables.xsh` | 56 | unresolved-call | 38 | 18 |
| `tests/xsh/stdlib/module.xsh` | 84 | unresolved-call | 6 | 78 |
| `tests/xsh/optional-binding.xsh` | 15 | type-mismatch | 5 | 10 |
| `tests/xsh/stdlib/archive.xsh` | 21 | type-mismatch | 1 | 20 |
| `tests/xsh/stdlib/net_sockets.xsh` | 31 | type-mismatch | 2 | 29 |
| `tests/xsh/atomically.xsh` | 25 | unknown-type | 18 | 7 |
| `tests/xsh/as-conversion.xsh` | 17 | unknown-type | 4 | 13 |
| `tests/xsh/stdlib/fs_long_names.xsh` | 4 | unknown-type | 2 | 2 |

Remaining check/lower diagnostics in the 16 non-runtime gaps:
- expected diagnostic wording/code mismatches: `check.callable-mismatch` vs our
  `check.type-mismatch` (parameter/return/name/pure-vs-proc rejections),
  missing distinct `check.callable-type` count, `check.display-conversion` vs
  `check.conversion`, `check.block-params` vs reference guard binding wording.
- unsupported/partial lowering: qualified module types (`helper.Temporary`) in
  static module contracts, module API `p.get`, module function values as bare
  `NK_IDENT`, `map` stage callable lowering (`NK_PIPE`), module exported callable
  call through type (`NK_CALL`), generic ground-annotation callbacks.
- `tests/xsh/atomically.xsh` 1 row ends in signal 9 (host/process resource) and
  `tests/xsh/stdlib/archive.xsh` 1 host-blocked row.

## Files changed

- `apps/bxsh/src/{core,parser,checker,lower,evaluator}.blood`
- `apps/bxsh/tests/callable_values_tests.blood` (new)
- `apps/bxsh/tests/{fail_closed,frontier_lower_b,frontier_lower_b2}_tests.blood`
- `receipts/callable-values/{README.md,verify-s1.json,verify-x12a.json,verify-argv.json}`
