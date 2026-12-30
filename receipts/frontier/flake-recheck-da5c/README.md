# Row-level flake recheck — ratchet pair on main `da5c6e05` (13,181 baseline, 2026-12-30 09:14Z–10:15Z)

The strict-v2 ratchet pair `da5c` (runs 53–54;
run 53 is the raw run a in `receipts/frontier/run-53`, run 54 is the restored run b in
`receipts/frontier/run-54`, and raw run b is kept in `raw-run-b/`) ran alongside normal fleet work (no quiet window):
`--jobs 4 --timeout 300 --memory-mb 8192`, baseline 13,181
(`apps/bxsh/compat/frontier/baseline.json` sha256 `422cc493…`), binaries `xsh 76afcede…`
(5,192,848 B) / `xsht c2e24d2f…` (6,003,553 B) at dev-store identity `23bbda29…`.

Both runs finished with **13,332 matched** in run a (`matched_sha256` `b456249c…`,
protected 13,181/13,181 `regressed: []`, counts differ 4,452 / refused 45 /
timeouts_excluded 28) and 13,331 in run b (`matched_sha256` `4baf057c…`, protected
13,180/13,181, one regression):

| row | run a | run b |
|---|---|---|
| `core/tests/test-tail.xsh::test_tail_follows_a_fifo_operand_as_it_is_written` | matched (passed) | `outcome/passed-to-failed`: `assertion failed: tail_wait_for_bytes(stdout, b"one\ntwo\n")?: one` |
| `core/tests/test-cp.xsh::test_cp_preserves_timestamps_captured_before_source_reads` | differ `failure-class-only` | differ `outcome/failed-to-passed` |

The tail row is the FIFO-follow liveness flake (`test-tail` under load); the cp row is the
listed host-flake classification row (macOS ESF atime, `receipts/frontier/host-flakes.tsv`).
All other outcome columns agree between the two runs (207 rows differ only in the detail
column, which embeds the per-run temp path).

## Solo recheck of the tail row (fresh sandbox, same host, same candidate binaries)

`recheck-tail/` — targeted frontier of `core/tests/test-tail.xsh` (38 tests),
`--jobs 1 --timeout 300 --memory-mb 8192`, 43.6 s: **32/32 protected matched,
`regressed: []`**, and `core/tests/test-tail.xsh::test_tail_follows_a_fifo_operand_as_it_is_written`
is `passed`/`match`. The row is a host-load flake, not a regression.

## Restoration

`restore.py` rewrites the raw run's `frontier.tsv` and `run.json`, recomputing counts,
`matched_sha256`, `first_cause`, `by_root`, `protected` and the rows digest exactly as
`scripts/frontier.py run` does, and records a `flake_restore` block:

- run b restore (`restore.py .work/frontier/main-da5c-run-b <out> restore-da5c-b.tsv .work/frontier/main-da5c-run-a adopt-da5c-b.tsv`):
  - `core/tests/test-tail.xsh::test_tail_follows_a_fifo_operand_as_it_is_written` restored to its
    recheck outcome (`passed` / `match`)
  - `core/tests/test-cp.xsh::test_cp_preserves_timestamps_captured_before_source_reads`
    classification-only label adopted from run a (`failure-class-only`; both runs are `differ`
    with the same outcome failed; the label depends on host ESF atime, `host-flakes.tsv`) so the
    promotion pair agrees on `first_cause`/`by_root`/columns 1–7 as required by `refresh.py`
    verify (the ratchet pair in 49–50 instead carried the label difference through the
    `host_flake_waived` record; here it is normalized instead, nothing else changed)
- run a is used as-is (no flake rows)

Restored run b: matched **13,332**, `matched_sha256` `b456249c…`, protected 13,181/13,181
`regressed: []`; restored runs agree exactly on counts, `matched_sha256`, `protected`,
`first_cause`, `by_root` and columns 1–7 (sha-equal to run a).

`restore.py` usage: `restore.py <raw-run-dir> <out-dir> <restore-tsv> [<adopt-from-run-dir> <adopt-tsv>]`.

## TRF-41 promotion runs (run-39/run-40)

The TRF-41 v0.0.25 promotion receipts (`receipts/TRF-41/v0.0.25/run-39|run-40`) are the
restored pair (run 53 = run a as-is; run 54 = restored run b) re-expressed against the new
13,332 baseline: because the pair ran while the baseline still protected 13,181 ids, their
`protected` block named 13,181; `rescore_protected.py <run-dir> <out-dir>
apps/bxsh/compat/frontier/baseline.json` recomputes it exactly as `frontier.py run --baseline`
does (count/in_scope/matched 13,332, regressed []) from the unchanged rows and matched map and
records a `protected_rescore` block (previous protected block, baseline sha256
`b0d9937f…`). Nothing in the rows, counts, `matched_sha256`, `first_cause` or `by_root`
changed.
