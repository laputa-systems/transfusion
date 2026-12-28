# Confirming strict-v2 pair attempt on main `a49f8efa` — NOT ratcheted (runs 27, 28, tiebreak c, run d)

Date: 2026-12-28 09:40–10:36Z. Binaries on `a49f8efa` (docs-only on `9150c23a`):
`xsh c11d1e0ea837885d5…` (4,695,104 B), `xsht 664551cb7a62149e0…` (5,307,169 B) — the
`exec-env-fix` (`unix.exec_env` real `execve`) + `argv0: Str?` fix. Full scope: 1,235 files /
17,829 tests; all four runs complete, `problems: []`, judge `strict-v2`. Baseline stays
**8,636** (the 8,637 ratchet minus the upstream-blocked demotion `test_gnu_touch_no_dereference_log`).

| run | elapsed s | matched | passed | skipped | failed | refused | `error/runner-problem` | matched_sha256 |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| 27 (a, parallel) | 1,152 | 10,880 | 9,672 | 1,195 | 13 | 243 | 3 | `aead4073…` |
| 28 (b, parallel) | 1,155 | 10,880 | 9,672 | 1,195 | 13 | 243 | 3 | `c332007c…` |
| c (solo, jobs 4) | 995 | 10,881 | 9,673 | 1,195 | 13 | 243 | 3 | `d2a73c75…` |
| d (solo, jobs 4) | 1,049 | 10,879 | 9,671 | 1,195 | 13 | 243 | 3 | `fd672eb2…` |

All four runs: **+2,243 to +2,245 over the 8,636 baseline**, refused 243 identical, and the
`exec-env-fix` gain is stable: `error/runner-problem` **38 → 3** in every run. The 3 remaining
runner-problem rows are identical in every run (not flaky): two `test-uu-sleep` tests and
`tests/xsh/resource-ownership.xsh::resource_factory_returned_stream_keeps_its_captured_proc`.
Intersection of all four: **10,879**; union 10,882. The ratchet refuses every pair because
exactly three rows flip between runs:

| row | a | b | c | d | cause |
|---|---|---|---|---|---|
| `core/tests/test-uu-tail-1.xsh::test_uu_tail_follow_stdout_pipe_close` | **match** | fail | fail | fail | `wait_timeout([child], 20s)` expired — candidate `tail -f` into a FIFO whose reader closed does not always exit (pre-existing stdio/SIGPIPE/poll issue; lane `tail-fifo-exit`) |
| `core/tests/test-syslog-limit.xsh::test_a_busy_sender_survives_churn_by_others` | timeout (30 s) | **match** | **match** | timeout (30 s) | 30 s runner watchdog under load; passes at 180 s (observed in every earlier recheck) |
| `core/tests/test-uu-fold-2.xsh::test_uu_fold_zero_width_data_line_counts` | memory cap (1024 MB) | memory cap | **match** | memory cap | 1024 MB cap under load; passes at 2048 MB (observed in earlier rechecks) |

Minimum fully-agreed set: **10,879 (+2,243 = +25.97% over 8,636; 61.02% of 17,829)**.

Next: (a) lane `tail-fifo-exit` fixes the tail-FIFO-exit race in the candidate; (b) the next
confirming pair runs at `--timeout 60 --memory-mb 2048` (solo) so the syslog-limit watchdog and
the uu-fold-2 memory cap stop flipping (a scoped probe of `core/tests/test-syslog-limit.xsh` at
60 s decides whether 60 s suffices or 90 s is needed).

Artifacts per run: `run.json` and `frontier.tsv.gz`.
