# Lane applet-awk-fix — restore the 13 strictness regressions of lane/applet-awk

Scope: **macOS arm64 (`aarch64-apple-darwin`) only**. No source, semantic or
toolchain pin changed; no `docs/roadmap.md`, `TODO.md`, `scripts/frontier.py` or
`scripts/bootstrap-chain.sh` edit.

## Inputs

- Worktree `<WT>` (`.work/wt/applet-awk-fix`), branch `lane/applet-awk-fix`.
- Base `c0e34a11` (`docs(applet-awk): add lane receipt with probes and gaps`,
  = `lane/applet-awk` on top of main `5915af5c`).
- `origin/main` `c6ee2a63` merged in `87643451`; fix commit `85414960`;
  receipt commit on top.
- Verified dev-store entry reused offline (`store HIT`):
  `<MAIN>/.work/cache/devbuild/entries/4146322fddf656edc823cf824b7d0e214b8c72ed44dd3f84c5a7330d8b342aeb`
  (identity `4146322fddf656edc823cf824b7d0e214b8c72ed44dd3f84c5a7330d8b342aeb`).

## Merge resolution (87643451)

- `apps/bxsh/src/checker.blood`
  - `resolve_type_ref`: type-parameter branch keeps main's `type_param_bound`
    (instantiated record/alias type args substitute the bound type) and falls
    back to `ty_any()`, plus main's `Union` special case.
  - `expr` identifier active-fact narrowing (locals and top-level lets) keeps
    main's `16u8 | 32u8` flags (`OP_OPTION_PAYLOAD_SOFT`, safe payload).
- `apps/bxsh/src/lower.blood`
  - `assign_target_stmt` keeps main's `coerce_reg` form (same coercion as the
    lane's one-liner).
- `apps/bxsh/src/ir.blood`
  - `OP_COERCE` renumbered `161 -> 162`: main added `OP_OPTION_PAYLOAD_SOFT = 161`.

## Root causes of the 13 passed-to-failed regressions

On the merged tree alone (before the fix commit) 8 of the 13 already matched
again; the merge brought main's soft payload opcode, union/display checks and
generic type-argument binding, which removed the runtime/display causes. The
remaining 5 were fixed by narrowing the awk lane's relaxations:

| test id | root cause | fix |
| --- | --- | --- |
| `bench/codemode/harness_xsh/tests/test-trials.xsh::extraction_prefers_the_arm_tag_then_any_fence_then_the_reply` | `x12a_std` leftmost-longest matching was applied to every pattern, turning `rx"(?sm)...(.*?)...^ {0,3}\`\`\`"` lazy groups greedy; the first fence swallowed both blocks | `RProg.posix` records POSIX ERE patterns (bytes path used by awk); longest-match exploration and `best_end` only run for `posix`, non-POSIX (`rx` literals) keep first-match/lazy semantics |
| `tests/xsh/full-inference-lines-chain.xsh::test_checked_slice_rejects_another_receiver` | `type_mismatch` returned early for every `TY_INFER` found type, hiding slice on an untyped parameter; slice result type also minted a fresh `TY_INFER` | `type_mismatch` tolerates `TY_INFER` only when it is not an untyped-parameter type (`Checker.infer_from_param`); slice/index/dot/question/method results propagate the same infer type id so provenance survives |
| `tests/xsh/full-inference-membership.xsh::test_full_inference_membership_loop_item_rejects_a_mismatched_ground_container` | same tolerance hid `item in known` with `item` from an untyped parameter; `iter_item_ty` minted a fresh `TY_INFER` | same; `iter_item_ty` returns the source infer type |
| `tests/xsh/full-inference-projected-fallback.xsh::test_guarded_fallback_keeps_invariant_record_fields` | same tolerance hid `consume(settings.items)` where `settings` is untyped (`settings.items` returned a fresh `TY_INFER`) | same; `dot_body` on a `TY_INFER` receiver returns the receiver type |
| `tests/xsh/schema-validation-boundaries.xsh::test_schema_validation_keeps_the_declaring_private_schema` | the lane resolved unbound generic type params to `TY_INFER` instead of `TY_ANY`, so instantiated `Box[Int]` fields stayed infer during schema validation | merged `type_param_bound` + fallback `ty_any()` restores concrete instantiated fields |
| `core/tests/test-head.xsh::test_head_leaves_unread_standard_input_for_the_next_reader` | lane evaluator capture routing; fixed by the merge (`main` stdin/capture updates) | merged tree matches without lane-specific code |
| `core/tests/test-uu-id.xsh::test_uu_id_id_single_user_non_existing` | `payload extraction on empty Option`; fixed by the merge (soft option payload/narrowing) | merged tree matches |
| `tests/xsh/guarded-control-proofs.xsh::guarded_loop_exits_preserve_only_the_reaching_iteration_proof` | `payload extraction on empty Option`; fixed by the merge | merged tree matches |
| `tests/xsh/lowering-coverage.xsh::test_record_field_branch_reads_a_null_guarded_optional` | fixed by the merge | merged tree matches |
| `tests/xsh/proof-provenance.xsh::test_record_projection_continue_keeps_success_proof` | `payload extraction on empty Option`; fixed by the merge | merged tree matches |
| `tests/xsh/resource-ownership.xsh::resource_root_return_block_break_and_borrow_survive` | `schema: schema check failed: expected record`; fixed by the merge | merged tree matches |
| `tests/xsh/retry.xsh::test_delay_free_retry_reads_a_guarded_binding_before_mutating_it` | fixed by the merge | merged tree matches |
| `tests/xsh/stdlib/rel_path.xsh::test_rel_path_literals_are_judged_where_written` | `payload extraction on empty Option`; fixed by the merge | merged tree matches |

`Checker.infer_from_param` keeps the lane's gradual inference for empty
collection literals (`var aliases = []` in `core/lib/awk.xsh`) while untyped
function parameters stay strictly checked.

## Verification (final tree, `<WT>/.work/chain/out/{xsh,xsht}`)

- `stage4 --json check` (`db-awkfix-check2`): `ok: true`, 0 diagnostics, rc 0.
- `stage4 --json test bxsh` (`db-awkfix-test2`, `BLOOD_NO_VERDICT_CACHE=1`):
  `ok: true`, picked/executed/passed **385**, failed 0, skipped 0, refused 0, rc 0.
- Oracles (`scripts/oracle.py verify`, `<WT>/.work/tmp/ov2/*.json`):
  s1 `pass: true` `{"match": 7}`, x12a `pass: true` `{"match": 2}`, argv
  `pass: true` `{"match": 12}`; `problems: []` for all three.
- Targeted 13-file probe over the protected baseline (13 files, `--jobs 8
  --timeout 120 --memory-mb 4096`, `.work/tmp/probe3/frontier.tsv`):
  `protected.in_scope == 99`, `matched == 99`, `regressed == []`,
  `problems == []`; all 13 listed ids `match` (`passed`).
- `core/tests/test-awk.xsh` sweep (`--file core/tests/test-awk.xsh --timeout 30
  --jobs 8 --memory-mb 1024`, `.work/tmp/awk-after2/frontier.tsv`):
  318 tests: matched **306**, differ 12 (6 `failed` + 6 `timeouts_excluded`), refused 0, `problems: []`; the 12 are the same FIFO runtime gaps recorded in `receipts/applet-awk/README.md` (`unix.poll_fd` readiness and regular-file-only `spawn` stdin).
- Landing gate over the protected baseline (8,636 ids, `--jobs 8 --timeout 30
  --memory-mb 1024`, `.work/tmp/gate/frontier.tsv`): `protected.in_scope ==
  protected.count == 8636`, `matched == 8624`, `problems == []`,
  `regressed` = 12 ids, all infrastructure at those limits (7
  `timeout/candidate` watchdog expired + 5 `error/memory-limit`):
  `core/tests/test-syslog-limit.xsh::{test_a_busy_sender_survives_churn_by_others,test_sender_table_stays_bounded_under_churn_and_evicts_the_least_recently_used}`,
  `core/tests/test-uu-expr-2.xsh::test_uu_expr_deeply_nested_length`,
  `core/tests/test-uu-fold-2.xsh::{test_uu_fold_zero_width_data_line_counts,test_uu_fold_zero_width_spaces_from_file}`,
  `dev/tests/test-stdlib-port.xsh::{test_the_committed_fixtures_are_identified_by_digest,test_the_unicode_workload_is_restored_when_its_bytes_change}`,
  `tests/xsh/process-stream-ownership.xsh::test_break_reaps_process_stream_before_continuing`,
  `tests/xsh/stream-producers.xsh::test_process_stream_is_stopped_before_its_scope_defers`,
  `tests/xsh/within.xsh::{test_within_closes_its_deadline_however_the_body_leaves,test_within_reaches_parallel_stages_and_stream_pulls,test_within_timeout_is_not_captured_by_try}`.
- Infra recheck 1: full gate at `--jobs 8 --timeout 180 --memory-mb 2048`
  (`.work/tmp/gate2/frontier.tsv`): `in_scope == count == 8636`,
  `matched == 8635`, `problems == []`, one remaining `error/memory-limit`:
  `dev/tests/test-stdlib-port.xsh::test_the_unicode_workload_is_restored_when_its_bytes_change`.
- Infra recheck 2 (`--file dev/tests/test-stdlib-port.xsh --jobs 1 --timeout
  300 --memory-mb 4096`, `.work/tmp/recheck/frontier.tsv`): `in_scope == 10`, `matched == 10`,
  `regressed == []`, `problems == []`;
  `test_the_unicode_workload_is_restored_when_its_bytes_change` now `match`
  (`passed`). The 11 other infra rows from gate 1 already passed at 180s/2048MB
  in gate 2. Net after infra recheck: `protected.regressed == []`.

## Commands

```sh
MAIN=/Users/josh/repos/laputa-systems/transfusion
WT=$PWD
# build (store HIT identity 4146322f...)
env HOME="$WT/.work/home" TMPDIR="$WT/.work/tmp" XDG_CACHE_HOME=$MAIN/.work/cache \
  TRANSFUSION_CACHE=$MAIN/.work/cache TRANSFUSION_TMP="$WT/.work/tmp" \
  TRANSFUSION_DEV_STORE=$MAIN/.work/cache/devbuild BLOOD_COLOR=never \
  sh bootstrap/buildlib-tasks build.xsh run apps/build

# targeted 13-file probe
python3 $MAIN/scripts/frontier.py run --candidate "$WT/.work/chain/out/xsht" \
  --candidate-xsh "$WT/.work/chain/out/xsh" --source $MAIN/.work/xsh-ref \
  --reference-dir apps/bxsh/compat/reference/native \
  --baseline $MAIN/apps/bxsh/compat/frontier/baseline.json \
  --file bench/codemode/harness_xsh/tests/test-trials.xsh --file core/tests/test-head.xsh \
  --file core/tests/test-uu-id.xsh --file tests/xsh/full-inference-lines-chain.xsh \
  --file tests/xsh/full-inference-membership.xsh --file tests/xsh/full-inference-projected-fallback.xsh \
  --file tests/xsh/guarded-control-proofs.xsh --file tests/xsh/lowering-coverage.xsh \
  --file tests/xsh/proof-provenance.xsh --file tests/xsh/resource-ownership.xsh \
  --file tests/xsh/retry.xsh --file tests/xsh/schema-validation-boundaries.xsh \
  --file tests/xsh/stdlib/rel_path.xsh --jobs 8 --timeout 120 --memory-mb 4096 \
  --out-dir "$WT/.work/tmp/probe3"

# test-awk sweep
python3 $MAIN/scripts/frontier.py run --candidate "$WT/.work/chain/out/xsht" \
  --candidate-xsh "$WT/.work/chain/out/xsh" --source $MAIN/.work/xsh-ref \
  --reference-dir apps/bxsh/compat/reference/native --file core/tests/test-awk.xsh \
  --timeout 30 --jobs 8 --memory-mb 1024 --out-dir "$WT/.work/tmp/awk-after2"

# landing gate
env HOME="$WT/.work/home" TMPDIR="$WT/.work/tmp" BLOOD_COLOR=never \
  python3 $MAIN/scripts/frontier.py run --candidate "$WT/.work/chain/out/xsht" \
  --candidate-xsh "$WT/.work/chain/out/xsh" --source $MAIN/.work/xsh-ref \
  --protected-baseline $MAIN/apps/bxsh/compat/frontier/baseline.json \
  --jobs 8 --timeout 30 --memory-mb 1024 --out-dir "$WT/.work/tmp/gate"
```

## Gaps

- The 12 remaining `core/tests/test-awk.xsh` cases (6 FIFO `unix.poll_fd`
  timeouts, 6 `spawn ... < fifo` regular-file-only failures) are the same
  runtime gaps recorded in `receipts/applet-awk/README.md`, outside this lane.
- The 12 infra rows at the 30s/1024MB gate limits are host-load/memory
  sensitivity (concurrency tests and multi-process stdlib-port tests), not
  candidate outcome changes; they pass at 180s/2048MB, and the last one at
  300s/4096MB jobs 1.
- No oracle, check or bxsh-test gaps. No pins, roadmap, TODO or frontier
  scripts touched.
