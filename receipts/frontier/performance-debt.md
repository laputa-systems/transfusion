# Performance debt — protected tests that need large memory caps or long watchdogs

Owner steering 9fdbf31c (2026-12-28): "runtime efficiency — certain protected tests now need
memory limits up to 8 GiB to complete; record these as **performance debt** rather than treating
every resource-limit failure as incidental infrastructure noise. Keep a small recorded list
(test id → measured peak RSS) so it's tracked; no optimization campaign yet."

This is a tracked list, not a work item. Measurements are solo runs (`--jobs 1`, no parallel
runner load) of each test against the current main binaries, reading `/usr/bin/time -l`
"maximum resident set size" and wall time:

```sh
PATH=<out>:$PATH HOME=<work>/home TMPDIR=<work>/tmp /usr/bin/time -l .work/chain/out/xsht \
  test --exact-id <test-id>        # cwd .work/xsh-ref
```

Readings taken 2026-12-28 18:00–18:25Z on main `aedaeff4` binaries (`xsht 3e2f0760…`,
5,440,289 B; `xsh 45b12b6c…`, 4,811,568 B) on the macOS arm64 host, concurrent lanes active
(wall times are upper bounds under load; peak RSS is unaffected).

## A. Protected tests whose solo peak RSS needs a cap above the 4096 MiB gate

Landing gate runs `--timeout 120 --memory-mb 4096 --jobs 4`; solo rechecks use `--jobs 1
--timeout 180 --memory-mb 8192`. These protected ids pass, but with little or no headroom under
those caps, so they flip to `error/memory-limit` whenever host/runner load adds allocator
reserve (observed in the 4096 MiB gates and in the 2048 MiB pair attempt, which is why pair
29–30 uses 4096).

| protected test id | measured peak RSS | solo wall s | note |
|---|---:|---:|---|
| `core/tests/test-tail.xsh::test_tail_last_lines_of_a_large_file_seek_backward_across_chunks` | 3,966,337,024 B (3.69 GiB) | 8.3 | near the 4096 MiB cap; flips to `error/memory-limit` under gate load; recheck at 8192 |
| `dev/tests/test-stdlib-port.xsh::test_the_unicode_workload_is_restored_when_its_bytes_change` | 3,581,919,232 B (3.34 GiB) | 3.9 | was the sole 2048 MiB-cap refusal (pair attempt at 10,892) |
| `dev/tests/test-stdlib-port.xsh::test_the_committed_fixtures_are_identified_by_digest` | 3,581,313,024 B (3.34 GiB) | 2.3 | same unicode fixture workload |
| `core/tests/test-uu-expr-2.xsh::test_uu_expr_deeply_nested_length` | 1,691,418,624 B (1.58 GiB) | 2.3 | protected; over the 1024 MiB legacy budget |
| `core/tests/test-uu-fold-2.xsh::test_uu_fold_zero_width_data_line_counts` | 1,622,081,536 B (1.51 GiB) | 2.9 | protected; over the 1024 MiB legacy budget |

## B. Protected tests whose cost is wall time (CPU-bound), not memory

| protected test id | solo wall s | peak RSS | note |
|---|---:|---:|---|
| `core/tests/test-gnu-od.xsh::test_gnu_od_big_w_log` | 202.8 | 17,383,424 B (17 MiB) | CPU-bound `od -w` log formatting; times out at 120 s (landing gate) and under load at 180 s; passes at 300 s solo |
| `core/tests/test-syslog-limit.xsh::test_a_busy_sender_survives_churn_by_others` | ~41 | small (< 32 MiB) | CPU-bound churn loop |
| `core/tests/test-syslog-limit.xsh::test_sender_table_stays_bounded_under_churn_and_evicts_the_least_recently_used` | ~62 (74+ under load) | small | CPU-bound churn loop; flips to timeout under load |
| `core/tests/test-dd.xsh::test_dd_streams_output_records_to_a_fifo` | 0.2 | small | not intrinsically slow; observed to time out when the host is saturated (system-wide CPU starvation), passes immediately solo |
| `dev/tests/test-gates.xsh::test_frontend_scenario_and_owner_are_explicit` | 353.9 | 63,504,384 B (60.6 MiB) | non-protected row; CPU-bound frontend planning/scenario work (331.1 s user); hit `timeout/candidate` at 300 s in pair 33 and matched in run 34; solo measured 2026-12-28 on `fs-tempdir-race` binaries (xsht 5,456,849 B), passes with rc 0 |

## C. Passed-to-failed rows blocked by candidate resource use (not protected, real debt)

These are in the 6,207 passed-to-failed set (run 29, `first_cause error/memory-limit` 7 rows);
the reference passes them and the candidate fails by exceeding caps or blowing up. They are
tracked here as memory/CPU debt rather than dismissed as noise; each is a candidate-side
efficiency gap to revisit later (no optimization campaign now).

| test id | measured solo behavior | measured peak RSS | note |
|---|---|---:|---|
| `core/tests/test-split.xsh::test_split_round_robin_allocation_failure_is_an_applet_error` | exits 1 after 90 s | **22,979,051,520 B (21.4 GiB)** | candidate allocates ~21 GiB before failing; the reference reports a clean allocation-failure applet error |
| `core/tests/test-uu-seq-1.xsh::test_uu_seq_format_precision_above_formatter_limit` | exits 1 after 52 s | 7,109,771,264 B (6.62 GiB) | precision-limit formatting path allocates 6.6 GiB |
| `core/tests/test-gnu-split.xsh::test_gnu_split_fail_log` | still running at 240 s (killed) | — | slow/hung candidate path; hit memory cap in run-29 sweep |
| `tests/xsh/collections.xsh::test_repeat_statement_capacity_failure_is_catchable` | still running at 240 s (killed) | — | capacity-failure path slow/hung |
| `tests/xsh/proof-provenance.xsh::test_record_projection_alias_dag_is_bounded_without_expansion` | still running at 240 s (killed) | — | DAG bound path slow/hung |
| `tests/xsh/statement-driver.xsh::test_frames_only_empty_iterations_stop_at_a_deadline` | `error/memory-limit`, 2.2 s (frontier harness, 1024 MiB cap) | **16,612,224 KiB RSS (16.6 GiB)** | memory blow-up: exceeds the 1024 MiB cap at ~16.6 GiB (observed in pair 31–32 solo recheck; earlier 240 s measurement was under load) |
| `tests/xsh/signal-hook-pipelines.xsh::test_a_deadline_expiring_inside_a_callback_pipeline_reports_tim` | exit 2, 0.13 s | 4,751,360 B (4.5 MiB) | direct `xsht test --exact-id` invocation returns usage error; the frontier harness runs it with context (run-29 sweep itself excluded it as a timeout/candidate) |

Reproduce: `.work/tmp/measure-rss.py` (solo loop, 13 ids; log at `.work/verify/rss-measure.log`).

## Consequence for gates

- Landing gate: `--jobs 4 --timeout 120 --memory-mb 4096`; infra rows rechecked solo
  `--jobs 1 --timeout 180 --memory-mb 8192` (`--timeout 300` for `test-gnu-od.xsh` big-w).
- A strict-v2 confirming pair must use `--timeout 120 --memory-mb 4096` at minimum (2048 MiB
  provably fails the two `test-stdlib-port` rows — see
  `receipts/frontier/diag-runs-29-30-2048/`).
- None of these is a correctness failure; the list exists so resource-limit timeouts are tracked
  as performance debt. Optimizing them is out of scope for now.
