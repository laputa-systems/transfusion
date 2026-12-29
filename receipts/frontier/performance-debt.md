# Performance debt — resource-heavy tests (measured solo peak RSS / wall time)

Owner steering 9fdbf31c (2026-12-28): "runtime efficiency — certain protected tests now need
memory limits up to 8 GiB to complete; record these as **performance debt** rather than treating
every resource-limit failure as incidental infrastructure noise. Keep a small recorded list
(test id → measured peak RSS) so it's tracked; no optimization campaign yet."
Owner steering 0a261106 (2026-12-28, after pair 33–34): "authorize ONE narrow memory-lifecycle
investigation … If there is a common defect, fix it with executable bounded-memory regression
tests. Do not begin a broad performance optimization campaign."

Method: solo runs (`--jobs 1`) against the main binaries, reading `/usr/bin/time -l` "maximum
resident set size" and wall time:

```sh
PATH=<out>:$PATH HOME=<work>/home TMPDIR=<work>/tmp /usr/bin/time -l .work/chain/out/xsht \
  test --exact-id <test-id>        # cwd .work/xsh-ref
```

## Resolved — mem-lifecycle (lane `mem-lifecycle` @ `9d8654b9`, merged into main `109e529a`)

Root causes (see `receipts/mem-lifecycle/README.md`): (1) `range` was materialized eagerly into a
list of store ints (`OP_RANGE`) where the reference returns a lazy `IntRangeStream`; (2) the
store's element free-list did not coalesce, and comprehension/`collect`/pipeline accumulation
used one-element `OP_MAKE_LIST` + `OP_LIST_CONCAT` (O(n²) copies, so `n+1` requests never reused
freed `n` regions → retention amplification); (3) `DEFAULT_MAX_LIVE` 65,536 was below the
protected seq fixture's 66,001 live list. Fixes: lazy range stream with catchable ENOMEM bounds
check, coalescing `Store.elem_free`, in-place `OP_LIST_APPEND_LOCAL` with capacity doubling,
`DEFAULT_MAX_LIVE = 1,048,576`; four bounded-memory regression tests in
`apps/bxsh/tests/mem_lifecycle_tests.blood`.

Solo peak RSS before (main `c89143cd`/`aedaeff4`) → after (main `109e529a`, binaries
`xsh 61eea092…` / `xsht 9a1e0e34…`):

| test | before | after |
|---|---:|---:|
| `tests/xsh/statement-driver.xsh::test_frames_only_empty_iterations_stop_at_a_deadline` | 16,612,224 KiB (~16.6 GiB), `error/memory-limit` 2.2 s | **6,209,536 B (5.92 MiB), 0.15 s, pass** |
| `core/tests/test-split.xsh::test_split_round_robin_allocation_failure_is_an_applet_error` | 22,979,051,520 B (21.4 GiB), exit 1 90 s | **10,158,080 B (9.69 MiB), 0.04 s, pass** (`split: memory exhausted`) |
| `core/tests/test-uu-seq-1.xsh::test_uu_seq_format_precision_above_formatter_limit` | 7,109,771,264 B (6.62 GiB), exit 1 52 s | **23,560,192 B (22.47 MiB), 5.47 s, pass** |
| `core/tests/test-tail.xsh::test_tail_last_lines_of_a_large_file_seek_backward_across_chunks` (protected) | 3,966,337,024 B (3.69 GiB), 8.3 s | **16,760,832 B (15.98 MiB), 7.99 s, pass** |
| `dev/tests/test-stdlib-port.xsh::test_the_unicode_workload_is_restored_when_its_bytes_change` (protected) | 3,581,919,232 B (3.34 GiB), 3.9 s | **19,857,408 B (18.94 MiB), 0.07 s, pass** |
| `dev/tests/test-stdlib-port.xsh::test_the_committed_fixtures_are_identified_by_digest` (protected) | 3,581,313,024 B (3.34 GiB), 2.3 s | **18,284,544 B (17.44 MiB), 0.05 s, pass** |
| `core/tests/test-uu-expr-2.xsh::test_uu_expr_deeply_nested_length` (protected) | 1,691,418,624 B (1.58 GiB), 2.3 s | **18,317,312 B (17.5 MiB), 1.37 s, pass** (measured 22:45Z) |
| `core/tests/test-uu-fold-2.xsh::test_uu_fold_zero_width_data_line_counts` (protected) | 1,622,081,536 B (1.51 GiB), 2.9 s | **9,699,328 B (9.25 MiB), 0.81 s, pass** (measured 22:45Z) |

Consequence: the 10,893-id protected gate no longer needs `--memory-mb 4096/8192` for these
rows; on main `109e529a` the gate at `--jobs 4 --timeout 120 --memory-mb 4096` matched
10,892/10,893 with **no** memory-limit regressions (only `test-gnu-od` big-w watchdog, solo
recheck 2/2 at t400/m8192). A confirming pair can now run at `--timeout 300 --memory-mb 4096`
(or 8192 for extra headroom).

## Remaining debt (still tracked — not fixed)

### B. Protected tests whose cost is wall time (CPU-bound), not memory

| protected test id | solo wall s | peak RSS | note |
|---|---:|---:|---|
| `core/tests/test-gnu-od.xsh::test_gnu_od_big_w_log` | 202.8 (before mem-lifecycle); ~290 s in 22:44Z recheck | 17,383,424 B (17 MiB) | CPU-bound `od -w` log formatting; times out at the 120 s landing-gate watchdog; passes at 300–400 s solo. Watch whether the lazy-range change made its iteration slower (~35%) |
| `core/tests/test-syslog-limit.xsh::test_a_busy_sender_survives_churn_by_others` | ~41 | small (< 32 MiB) | CPU-bound churn loop |
| `core/tests/test-syslog-limit.xsh::test_sender_table_stays_bounded_under_churn_and_evicts_the_least_recently_used` | ~62 (74+ under load) | small | CPU-bound churn loop; flips to timeout under load |
| `core/tests/test-dd.xsh::test_dd_streams_output_records_to_a_fifo` | 0.2 | small | not intrinsically slow; observed to time out when the host is saturated |

### C. Non-protected / passed-to-failed rows with remaining resource issues

| test id | status | note |
|---|---|---|
| `dev/tests/test-gates.xsh::test_frontend_scenario_and_owner_are_explicit` | non-protected; solo **353.9 s** (331.1 s user), 63.5 MB RSS, passes | CPU-bound frontend planning; hit a 300 s watchdog in pair 33 run a |
| `tests/xsh/collections.xsh::test_eager_pipeline_range_capacity_failure_is_catchable` | diagnosed-only | pipeline `.range(...)` stage (`STAGE_RANGE`) is still eager and lacks the bounds/ENOMEM/descending handling (~7.8 GiB in an exploratory run) |
| `core/tests/test-gnu-split.xsh::test_gnu_split_fail_log`, `tests/xsh/collections.xsh::test_repeat_statement_capacity_failure_is_catchable`, `tests/xsh/proof-provenance.xsh::test_record_projection_alias_dag_is_bounded_without_expansion` | re-classify after mem-lifecycle | were >240 s / memory-cap in the 18:00Z measurement; re-measure on the next classification pass |
| `tests/xsh/signal-hook-pipelines.xsh::test_a_deadline_expiring_inside_a_callback_pipeline_reports_tim` | harness-context only | direct `xsht test --exact-id` returns usage error rc 2; frontier harness runs it with context |
| `core/tests/test-cp.xsh::test_cp_attributes_only_retains_contents_and_special_type` | candidate timeout (~310 s per `core/tests/test-cp.xsh` file run; non-protected) | candidate `fs.xattr_list` shells to `/usr/bin/xattr -s <fifo>`, whose `open` blocks on the FIFO operand |

Diagnosed-only notes from the mem-lifecycle receipt: `stream_frames` slots are retired but never
compacted; `x12a_iter_at` on `VK_STR` copies the string and rescans offsets per index (remaining
~5 s wall on the seq body); non-accumulator `+`/spread `OP_LIST_CONCAT` remains O(n²).

## Consequence for gates

- Landing gate: `--jobs 4 --timeout 120 --memory-mb 4096`; infra rows rechecked solo
  `--jobs 1 --timeout 180 --memory-mb 8192` (`--timeout 400` for `test-gnu-od.xsh` big-w).
- The 2048 MiB-cap failure of pair 29–30 (`receipts/frontier/diag-runs-29-30-2048/`) and the
  4096 MiB-cap failures of pair 33–34 (`receipts/frontier/diag-runs-33-34/`) were memory debt
  now resolved above; keeping 4096/8192 is harmless but no longer required for correctness.
- Tracked list only; no broad optimization campaign.
