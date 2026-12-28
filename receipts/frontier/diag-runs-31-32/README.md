# Confirming strict-v2 pair 31–32 (main 28b2d322) — not ratcheted: 11,793 vs 11,794 matched

Date: 2026-12-28 18:38:20–19:14:50Z. Main `28b2d322` (sdk-identity landed; binaries `xsh 45b12b6c…`
4,811,568 B / `xsht 3e2f0760…` 5,440,289 B, byte-identical to the gated `25795f1e` binaries).
Both runs complete full-scope, 1,235 files / 17,829 tests, `--jobs 4 --timeout 120 --memory-mb 4096`
run in parallel (`pair-31-32.sh`), problems `[]`, elapsed 2,172 s / 2,170 s.

| run | matched | matched_sha256 | passed | skipped | failed | refused | differ | timeouts_excluded |
|---|---:|---|---:|---:|---:|---:|---:|---:|
| 31 (a) | 11,793 | `a53a8651900931…` | 10,580 | 1,200 | 13 | 225 | 5,811 | 38 |
| 32 (b) | 11,794 | `fb27311a6ec932…` | 10,581 | 1,200 | 13 | 225 | 5,810 | 38 |

Protected baseline 10,893: both runs `in_scope 10893`, `matched 10892`, **regressed
`core/tests/test-gnu-od.xsh::test_gnu_od_big_w_log`** (`timeout/candidate`, 120 s watchdog
expired). Solo recheck of `core/tests/test-gnu-od.xsh` at `--jobs 1 --timeout 400 --memory-mb
8192` on the same binaries: 2/2 protected matched, `regressed: []` (the row is CPU-bound, ~200 s
under load; it passed at 120 s in the quiet runs 29–30). Load-attributable: the
`tier-a-diagnostics` lane's 10,893 gate was running concurrently during the pair (load ~10–14).

## Row-level differences between the two runs (3 rows; 1 affects the matched set)

| test id | run 31 (a) | run 32 (b) | solo recheck (frontier harness) |
|---|---|---|---|
| `core/tests/test-uu-stat.xsh::test_uu_stat_multi_files` | differ `outcome/passed-to-failed` (stdout mismatch) | **match** | passed in 0.40 s |
| `core/tests/test-cp.xsh::test_cp_preserves_timestamps_captured_before_source_reads` | differ `failure-class-only` | differ `outcome/failed-to-passed` | fails (assertion) — a genuine non-protected divergence |
| `tests/xsh/statement-driver.xsh::test_frames_only_empty_iterations_stop_at_a_deadline` | differ `error/memory-limit` | differ `error/unknown` | `error/memory-limit`: exceeded the 1024 MiB cap at **16,612,224 KiB RSS (~16.6 GiB)** — joins the performance-debt list |

So the pair differs by one non-protected flaky row (`test_uu_stat_multi_files`, load-related) and
both runs regressed the protected CPU-bound `test_gnu_od_big_w_log` watchdog. `frontier.py
ratchet` therefore refuses (counts/matched digest disagree, protected regressed non-empty);
the strict-v2 protected baseline stays **10,893**.

## Next attempt

The next confirming pair should run on the tree after the two Tier A lanes land
(`tier-a-status-kind` `d676266e` — run env assignments + Status kinds; `tier-a-diagnostics`
`ce768ff0`+ — specific checker diagnostics), expected matched ≈ 11,8xx; run it **exclusive**
(no concurrent lane gates) and with `--timeout 300 --memory-mb 4096` so the CPU-bound
`test_gnu_od_big_w_log` row (and any other slow rows) are not watch-dogged by load.
