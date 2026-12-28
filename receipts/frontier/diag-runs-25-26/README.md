# Confirming strict-v2 pair attempt on main `acaf5fad`/`e7d52998` — NOT ratcheted (runs 25, 26, tiebreak c)

Date: 2026-12-28 06:40–07:28Z (dedicated quiet window; runs 25 and 26 in parallel at
`--jobs 4 --timeout 30 --memory-mb 1024`, then tiebreak run c alone). Binaries on
`e7d52998` (unchanged from `acaf5fad`): `xsh e0807fbc423c7dec…` (4,661,920 B),
`xsht 07208c7253d4d929…` (5,290,497 B). Full scope: 1,235 files / 17,829 tests, all
three runs complete, `problems: []`, judge `strict-v2`. Baseline stays **8,636**
(the 8,637 ratchet minus the upstream-blocked demotion `test_gnu_touch_no_dereference_log`).

| run | elapsed s | matched | refused | differ | matched_sha256 | `error/runner-problem` |
|---|---:|---:|---:|---:|---|---:|
| 25 (a) | 1,194.9 | 10,822 | 243 | 6,764 | `f0831a99…` | 38 |
| 26 (b) | 1,190.6 | 10,824 | 243 | 6,762 | `a78ded05…` | 37 |
| c (tiebreak) | 1,128.2 | 10,822 | 243 | 6,764 | `55b16a10…` | 37 |

Each run matched **+2,186–2,188 over the 8,636 baseline** and 243/243 refused rows are
identical across the three runs. The runs do **not** agree exactly, so the ratchet
refuses them (`frontier.py ratchet` requires the same matched set): intersection across
all three = **10,821**, union = 10,826, no row matched in exactly two runs. Five rows
flip between runs, all slow `tail` follow tests:

- `core/tests/test-gnu-tail.xsh::test_gnu_tail_flush_initial_log` — runner-problem in a, c; match in b.
- `core/tests/test-uu-tail-1.xsh::test_uu_tail_follow_multiple` — runner-problem in a, c; match in b.
- `core/tests/test-uu-tail-1.xsh::test_uu_tail_descriptor_no_retry_skips_late_file` — runner-problem in a, b; match in c.
- `core/tests/test-uu-tail-1.xsh::test_uu_tail_args_when_settings_check_warnings_follow_retry` — runner-problem in b, c; match in a.
- `core/tests/test-uu-tail-1.xsh::test_uu_tail_follow_stdout_pipe_close` — `outcome/passed-to-failed` in a, c
  (`assertion failed: process.wait_timeout([child], 20s)`); match in b.

## Root cause (candidate defect, fixed in lane `exec-env-fix`)

`error/runner-problem` rows are the runner observing live processes in the candidate's
session after `xsht` exits (`left processes running after exit`). In run a they sit mostly
in tail tests (test-gnu-tail 13, test-uu-tail-1 14, test-uu-tail-2 4, test-uu-sleep 2,
plus 5 others). Probe (`one-test.py`): running
`core/tests/test-uu-tail-1.xsh::test_uu_tail_follow_multiple` alone reproduces
`problems=['left processes running after exit']`; the survivor is
`xsh …/core/tail.xsh -- -f foobar.txt foobar2.txt` (its own process group, reparented to
pid 1) still alive 3.6 s after `xsht` exits.

Cause: bxsh's `unix.exec_env` (called by `core/tests/support/uu-launch.xsh`) is emulated
with `spawn` + `waitpid` (a fork in a new process group) instead of a real `execve` as in
the Rust XSH reference (`src/modules/unix.rs:509`, `command.exec()`). `child.cancel(SIGKILL)`
kills the wrapper process, the exec'd applet survives as an orphan. The same emulation
explains the `test_uu_tail_follow_stdout_pipe_close` flake (the wrapper's child does not
exit when the FIFO reader closes, so `process.wait_timeout([child], 20s)` expires).

Fix lane `lane/exec-env-fix`: replace the emulation with a real `execve` (argv0, cwd,
redirections, SIGPIPE disposition, `unix-exec-env` errors) + candidate regression tests.
After that lands, re-run the confirming pair on the final main; the record above shows the
minimum fully-agreed set today was 10,821 (+2,185) and these five flake rows were what held
the ratchet back.

Artifacts per run: `run.json` and `frontier.tsv.gz` (rows as produced by the sweep).
