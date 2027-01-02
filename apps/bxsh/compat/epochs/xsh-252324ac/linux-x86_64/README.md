# Linux x86-64 baseline of `xsh-252324ac`

Host: Linux x86-64 (4 cores, 15 GB). Recorded 2027-01-02. Linux and macOS counts are separate
baselines and are never compared or merged.

| Part | Value |
| --- | --- |
| Reference | `xsh` `17dd6e6a…`, `xsht` `f227b672…`, test helper `8debed18…`, built from `252324ac` with `nightly-2026-11-09` |
| Reference outcomes (`native/`) | 19,351: 18,864 passed, 154 failed, 333 skipped (one recording) |
| Candidate | `xsh` `9ac9c05e…`, `xsht` `60d5b35a…`, static musl, built from `6b512388` |
| Runs | five complete strict-v2 runs of the same binary, `--timeout 120 --memory-mb 4096`; the first two with 4 jobs on a busy machine, the last three with 3 jobs |
| Result | **no two runs agreed exactly**: 16,563, 16,562, 16,564, 16,563 and 16,567 matches |
| Protected | the **16,559** of 19,351 that matched in every run (16,191 passed; 323 skipped; 45 failed) |
| Unsteady | 9 that matched in some runs only, listed below; never counted as a gain or a loss |

`baseline.json` is the protected set; `frontier.tsv.gz`, `passing.txt` and `summary.json` come from
`scripts/frontier.py ratchet --in-every-run`. The census in `../inventory/` holds for both hosts, apart from
`source-tree.tsv`. The epoch stays a candidate: adopting it is `xsh-retarget`'s operation.

Check the records, or score a candidate against them:

```sh
python3 scripts/frontier.py verify --out-dir apps/bxsh/compat/epochs/xsh-252324ac/linux-x86_64 \
  --reference-dir apps/bxsh/compat/epochs/xsh-252324ac/linux-x86_64/native
```

## Unsteady tests

The usual rule is two runs with the same matches. Five runs gave no such pair, so this baseline
holds only what all five agree on. `baseline.json` lists the nine others under `unsteady`, and
`frontier.tsv.gz` gives them that verdict.

| Test | Matched | Cause |
| --- | --- | --- |
| `core/tests/test-kill.xsh::test_kill_encoded_statuses_select_the_delivery_signal` | 1 of 5 | BXSH: see below |
| `core/tests/test-uu-kill.xsh::test_uu_kill_encoded_signal_status` | 1 of 5 | the same |
| `core/tests/test-procps.xsh::test_killall_signal_shorthand_and_default_term` | 1 of 5 | the same |
| `core/tests/test-procps.xsh::test_pkill_sends_term_by_default_and_honours_signal_option` | 1 of 5 | the same |
| `tests/xsh/errdefer.xsh::test_errdefer_runs_on_cancellation` | 4 of 5 | BXSH could start a child before it watched for signals |
| `tests/xsh/signal-hooks.xsh::test_signal_recorded_while_its_hook_is_armed_takes_the_unhooked_path` | 4 of 5 | BXSH missed a signal that came before the hook was armed |
| `core/tests/test-gnu-head.xsh::test_gnu_head_head_pos_log` | 4 of 5 | timed out on a busy machine |
| `dev/tests/test-bench.xsh::test_preflight_reports_missing_product_for_each_consumer` | 4 of 5 | a `/proc` entry vanished while it was listed; the reference has the same race |
| `dev/tests/test-performance-worker-dag.xsh::test_the_row_policy_is_applied_whatever_the_caller_sets` | 4 of 5 | the same |

The first four need SIGHUP to end a child. A program started with SIGHUP ignored passes that on to
its children. The shell that started the first four runs ignored SIGHUP, and the fifth's did not.
XSH matches either way, so this is a difference in BXSH and not chance: run alone, each test
fails with SIGHUP ignored and matches with its default.

The other five ran 60 more times each on both programs, one at a time. XSH matched every time:

| Test | BXSH matched |
| --- | --- |
| `test_errdefer_runs_on_cancellation` | 35 of 60 |
| `test_signal_recorded_while_its_hook_is_armed_takes_the_unhooked_path` | 39 of 60 |
| `test_gnu_head_head_pos_log` | 56 of 60 |
| `test_preflight_reports_missing_product_for_each_consumer` | 60 of 60 |
| `test_the_row_policy_is_applied_whatever_the_caller_sets` | 60 of 60 |

So the first two are faults in BXSH, like the four kill tests. All six are fixed since this baseline:
the two ran 20 times each without a failure, and the four match with SIGHUP ignored or not.

## Matches lost on the way here

Thirteen tests matched in the first full Linux run of a BXSH binary (7,250 matches) and do not match now.

### Real loss, to fix first

| Test | Cause |
| --- | --- |
| `tests/xsh/scalar-routes-live-contexts.xsh::test_an_unhooked_interrupt_during_scalar_work_ends_the_owned_child` | INT ends BXSH at once and leaves the child it spawned running |

### Matched by accident

The old binary refused or ignored the input, and the test could not tell.

| Test | Why it matched |
| --- | --- |
| `tests/xsh/grep-tool.xsh::test_grep_and_refactor_list_element_assignment_selectors_and_rhs` | `xsht desugar` did nothing and exited 0; it now says it is unsupported |
| `tests/xsh/grep-tool.xsh::test_grep_and_refactor_selective_retry_preserve_filter_order_and_body` | the same |
| `tests/xsh/grep-tool.xsh::test_refactor_value_pipeline_holes_retains_optional_calls_and_result_boundaries` | the same |
| `tests/xsh/module-contract-types.xsh::test_static_contract_refuses_an_int_return_where_it_promises_uint` | any refusal passed, whatever its reason |
| `tests/xsh/module-contract-types.xsh::test_static_module_contract_compares_parameters_as_require_does` | the same |
| `tests/xsh/top-level-binding-publication-scaling.xsh::test_appends_with_a_callback_in_the_published_prefix` | needs `xsh runtime-stats`, which is unsupported |
| `tests/xsh/top-level-binding-publication-scaling.xsh::test_lease_in_prefix_across_append_forms_and_truncation` | the same |
| `tests/xsh/top-level-binding-publication-scaling.xsh::test_published_slices_share_large_backing` | the same |
| `tests/xsh/top-level-binding-publication-scaling.xsh::test_published_view_preserves_sibling_buffer` | the same |
| `tests/xsh/top-level-binding-publication-scaling.xsh::test_top_level_growth_with_an_armed_signal_hook` | the same |

### The machine, not BXSH

| Test | Cause |
| --- | --- |
| `tests/xsh/typed-callables.xsh::test_typed_callable_is_returned_passed_and_stored` | a stray root-owned file `/f` on this machine |
| `tests/xsh/stdlib/fs_prims.xsh::test_copy_file_from_a_stalled_fifo_ends_on_term_and_int` | timing; it matches when run alone |
