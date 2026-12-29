# Full-inference triage — untyped-parameter call-site inference and record-field projection

Branch `lane/full-inference-triage` from `origin/main` `fe8e7314`.

## Diagnosis

Sampled 12–18 failing rows from `tests/xsh/full-inference-bodies.xsh` with the
candidate `xsht test --exact-id` and by running the extracted test scripts with
`xsh`, then ran all 68 failing scripts against the candidate to group the
sub-causes. The family is heterogeneous: failures split between checker
inference gaps, missing negative diagnostics, and lowering/runtime gaps.

### Sub-cause table (sample = 68 failing scripts in `full-inference-bodies.xsh`)

| # | Sub-cause | Sample tests | Family estimate (291 rows) | Mechanism |
|---|-----------|-------------:|---------------------------:|-----------|
| 1 | Untyped parameters stay `TY_INFER`; no call-site type refinement | ~14 | ~55 | `check_program` never fed concrete call argument types back into `fn_param_type`; bodies with optional narrowing, field access, arithmetic and invalid-instance rejects degraded to `Any`/runtime traps |
| 2 | Anonymous-record results and `subst_infer_type` substitution | ~10 | ~45 | `subst_infer_type` replaced every `TY_INFER` field with the whole argument type (`expected Record, found Str`; display `Record`/`Any`) |
| 3 | Collect/yield/stream typing in inferred bodies | 6 | ~25 | pure `collect`/`yield`, stream functions with untyped params returning `Unit`, `collect on non-List value` |
| 4 | Missing/divergent checker diagnostics for negative instances | ~10 | ~40 | checker accepts invalid inferred index/field/membership/operator/method uses and fails at runtime with generic traps instead of `check.index-type`/`check.*` |
| 5 | Polymorphic/overload scheme inference (multi-type call sites) | ~14 | ~55 | functions called with more than one concrete type need generic schemes; remaining display `Any`/`Bytes`/`Regex`, field access, `??`/callback domains, module overload dispatch |
| 6 | Lowering/runtime gaps outside inference | ~8 | ~25 | spread-record call lowering (`missing required argument`), `process.threads` unsupported, resource-scope cleanup, pending-result method guards, spawn output ordering |
| 7 | Harness expectations / output ordering differences | ~6 | ~15 | scripts whose direct run succeeds but test expectation differs (negative strings or diagnostic wording) |

Counts in column 3 are from the sampled 68 scripts' first error; family
estimates scale proportionally to the 291 unmatched non-protected rows.

## Fixes (this lane)

### 1. Call-site-driven refinement of unannotated parameters (`checker.blood`)

`check_program` now runs a scan pass over the normal check when the program has
unannotated parameters. `check_call_fn` records concrete argument types for
each `TY_INFER` parameter during that pass. A function's unannotated parameters
are refined only when every one of them has a single consistent concrete call
type (strict structural equality `param_ty_same` also compares anonymous-record
field names and types, unlike `ty_eq`, which treats any two anonymous
`Record`s as equal). Candidates that are `Any`/`Infer`/`Error`, contain lax
types, are `Fn`/`Callable` or `Result` (whose `??` semantics need schemes), or
come from functions that write fields or reassign record literals are rejected.
When any parameter is refined the scan state is rolled back (diagnostics,
AST flags, `fn_ret`, `fn_ret_missing`, parameter types, locals) and return
inference + checking run again with the refined parameter types. This mirrors
the reference's monomorphic body inference and fixes narrowing, optional
field reads, invalid-instance rejection and call-site argument checks.

### 2. Field projection for inferred record results (`checker.blood`)

In `subst_infer_type`'s `TY_RECORD` case, if a result field still contains an
inference type and the substitution is an anonymous record with a field of the
same name, the field type is projected from the argument record before
recursive substitution. Previously a field like `token` or `metadata` was
replaced by the whole argument record type, producing `expected Record, found
Int` type mismatches and `value of type Record/Any cannot be displayed`.
Polymorphic functions whose parameters cannot be pinned still resolve each
call's record field types through this projection.

### Regression tests

`apps/bxsh/tests/checker_inference_tests.blood`:
- `cit_call_site_argument_types_narrow_unannotated_parameters` — early-exit,
  `if`-return and `guard` narrowing over a refined record parameter.
- `cit_anonymous_record_results_project_field_types_from_each_argument` —
  field projection for polymorphic record arguments, record override spread,
  and a negative `let bad: Str = a.token` type-mismatch check.
- `cit_polymorphic_unannotated_parameters_are_not_pinned_to_one_call` —
  negative control for two anonymous-record call types and callback-typed
  parameters.
- `cit_functions_called_with_one_record_type_still_accept_a_field_read` —
  refinement fixes `row.name.upper()`, and a wrong field type is rejected with
  `check.unknown-method`.

## Verification

Commands (from worktree `WT`, `MAIN=/Users/josh/repos/laputa-systems/transfusion`):

```sh
env HOME="$PWD/.work/home" TMPDIR="$PWD/.work/tmp" XDG_CACHE_HOME=$MAIN/.work/cache \
  TRANSFUSION_CACHE=$MAIN/.work/cache TRANSFUSION_TMP="$PWD/.work/tmp" \
  TRANSFUSION_DEV_STORE=$MAIN/.work/cache/devbuild BLOOD_COLOR=never \
  SDKROOT=/Applications/Xcode.app/Contents/Developer/Platforms/MacOSX.platform/Developer/SDKs/MacOSX.sdk \
  sh bootstrap/buildlib-tasks build.xsh run apps/build   # store HIT identity 23bbda29…

(cd .work/chain/apps-ws && env BLOOD_STD_STORE="$PWD/../dev-std-store" BLOOD_OBJ_CACHE=0 \
  BLOOD_NO_VERDICT_CACHE=1 BLOOD_COLOR=never HOME="$PWD/../home" TMPDIR="$PWD/../tmp" \
  "$ENTRY/stage4" --db "$PWD/../db-fi-check" --json check)
(cd .work/chain/apps-ws && env … "$ENTRY/stage4" --db "$PWD/../db-fi-test" --json test bxsh)
```

- `apps check`: **0 diagnostics** (`ok: true`).
- `test bxsh`: **429 passed, 0 failed, 0 skipped** (`ok: true`; includes the four new checker inference tests).
- Oracles: s1 **7/7 match**, x12a **2/2 match**, argv **12/12 match**;
  all `pass: true`, `problems: []`.
- Targeted frontier with `--baseline apps/bxsh/compat/frontier/baseline.json
  --jobs 1 --timeout 300 --memory-mb 8192 --file
  tests/xsh/full-inference-bodies.xsh --file
  tests/xsh/full-inference-callables.xsh`: 187 tests, **112 matched / 75
  differ** (from 94 / 93), protected **94/94 matched**, `regressed: []`,
  `problems: []` (15.1 s).

### Before / after

| File | Rows | Before (match) | After (match) | Flipped | Regressed |
|------|-----:|---------------:|--------------:|--------:|----------:|
| `tests/xsh/full-inference-bodies.xsh` | 154 | 84 | 100 | +16 | 0 |
| `tests/xsh/full-inference-callables.xsh` | 33 | 10 | 12 | +2 | 0 |
| **Total** | **187** | **94** | **112** | **+18** | **0** |

Protected baseline: `protected.in_scope == 94`, `matched == 94`,
`protected.regressed == []`, `problems == []` (the full landing gate is run by
the captain).

Flipped in `full-inference-bodies.xsh`:
`body_rejects_non_indexable_instance`,
`body_resource_tempdir_and_cleanup`,
`body_try_retry_and_captured_error`,
`byte_length_argument_reaches_a_generic_callee`,
`collect_uses_the_stream_collector`,
`command_stdin_accepts_bytes_and_path`,
`guard_let_over_an_unresolved_subject_binds_the_present_value`,
`local_stays_narrowed_after_an_early_exit`,
`membership_with_a_string_key_retains_no_validation`,
`named_and_imported_constants_match_inline_descriptors`,
`null_tested_field_reads_keep_their_present_type`,
`pattern_condition_keeps_the_payload_and_fallback_one_type`,
`record_override_of_known_fields_keeps_the_row_or_closes_the_view`,
`single_receiver_method_rejects_another_receiver`,
`splice_of_an_unannotated_parameter_requires_a_list_at_the_call`,
`target_variant_equality_resolved_by_a_later_typed_call`.
Flipped in `full-inference-callables.xsh`:
`negation_instantiates_independent_numeric_domains`,
`ordering_rejects_operands_outside_its_domain`.

Negative controls: `lower_errors_qq_inferred_handler` and
`repomod_runtime_copied_storage_requirement` reject my initial refinement
rules (callbacks, `Result`/`??` domains, record reassignment), so those
candidate shapes are kept as `TY_INFER`; both pass with the final rules.

## Remaining sub-causes (ranked for follow-up lanes)

1. **Generic schemes for polymorphic unannotated parameters** (~55 family
   rows): functions called with multiple concrete record/collection types still
   keep `TY_INFER`. This leaves display of inferred `Any`/`Bytes`/`Regex`,
   `row_override` spread extension (`label` stays `Any`), `collect`/`stream`
   results, and multi-untyped-param functions (`body_index_slice`,
   `slice_receiver_domains`, `path_conversion`).
2. **Collect/yield/stream typing in inferred bodies** (~25 rows): pure
   `collect`/`yield`, stream functions returning `Unit` when params are
   untyped, `collect on non-List value`, upstream error capture.
3. **Missing negative diagnostics for inferred instances** (~40 rows):
   invalid inferred field writes/locals, membership, overloaded module/method
   uniqueness, generic capture rejections — checker still accepts some and
   they fail at runtime with generic traps.
4. **Row extension / record overrides from untyped spreads** and local
   mutability rules (~15 rows).
5. **Lowering/runtime gaps outside inference** (~25 rows): call spread
   lowering (`missing required argument` for `score(...options, @rest)`),
   `process.threads` unsupported, resource-scope cleanup, pending result
   method guards, spawn output ordering.
