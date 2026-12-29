# Pair a115a (main 864206d4, 21:25–22:13Z, t300/m8192 jobs 4 ×2) — both 12,957 but one protected flake each; superseded by pair a115b (12,958)

| run | matched | protected | regressed |
|---|---:|---|---|
| a | 12,957 | 12,827/12,828 | `core/tests/test-uu-stat.xsh::test_uu_stat_date` (outcome/passed-to-failed: `stat -c %z /dev/ptmx` stdout `2026-12-29 21:44:23.898761000 +0000` vs `fs.stat(/dev/ptmx).ctime_ns` captured earlier — /dev/ptmx ctime changes whenever a concurrent job creates a pty, jobs-4 interference; passes 3/3 solo) |
| b | 12,957 | 12,827/12,828 | `core/tests/test-dd.xsh::test_dd_streams_output_records_to_a_fifo` (timeout/candidate watchdog expired — known FIFO harness flake) |

Not usable for the ratchet (protected block must be identical and regressed []). A fresh pair
a115b at 22:14Z landed both 12,958 clean → ratcheted (runs 47–48). Both flakes are jobs-4
harness concurrency races, not host-ESF (not eligible for host-flakes.tsv); if they recur on a
quiet box a small fix lane for the harness/tests is the response.
