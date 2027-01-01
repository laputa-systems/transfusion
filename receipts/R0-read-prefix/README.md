# R0 — bounded `Path.read_prefix` and runaway-test containment

Defect (found during the voided wave-5 ratchet pair, 2026-12-30): `apps/bxsh/src/evaluator.blood`
implemented `Path.read_prefix(count)` as `std.sys.Fs.read_os(path)` (read the whole file) and then
sliced `[0..count]`. `p"/dev/zero".read_prefix(4)` therefore read forever; two pair invocations
grew to >180 GB RSS each and forced a host kill. Rust XSH is correct
(`read_host_path_prefix`: `File::open` + `file.take(count).read_to_end`).

Fix (owned code, `apps/bxsh/src/evaluator.blood`):
- New `xa_fs_read_bounded(path, limit) -> XaBoundedRead` — opens the path for reading, reads
  sequentially into a 64 KiB chunk buffer until `limit + 1` bytes or EOF (one-byte probe so a
  truncated read can be reported), closes the descriptor, truncates to `limit`, and returns the
  data, `ok`, `truncated`, and a mapped `std.sys.IoKind` / errno on failure.
- `Path.read_prefix` now uses it — never reads past `count + 1` bytes, so a device (`/dev/zero`)
  or a FIFO stops at the requested prefix.
- Same read-then-truncate pattern in the fs-root API was fixed too:
  `FsRoot.read_result(max_bytes)` and `FsRoot.read_regular(max_bytes)` now use the bounded reader
  (and report `truncated` from the probe).
- Audit of all 19 `std.sys.Fs.read_os` call sites in `evaluator.blood`: the remainder are
  whole-file-by-contract APIs (`Path.read_bytes`, `read_text`, `digest_file`, `checksum`,
  `verify_file`, network body, process stdin/pipe capture, source loading). No other
  read-whole-then-slice site exists. `bytes.read_at` already uses `pread` with a bounded length.
- Regression test `runtime_methods_read_prefix_is_bounded` in
  `apps/bxsh/tests/runtime_methods_tests.blood`: `/dev/zero` prefix of 4 bytes returns four NULs,
  zero count is empty, a 64 KiB file reads an 8-byte prefix, `count == 0`, a prefix past EOF
  equals `read_bytes()`, and `read_bytes()` length is the file length.

Containment (`scripts/target_runner.py`): candidate memory-cap sampling interval tightened from
2.0 s to 0.2 s so `--memory-mb` (`frontier.py run --memory-mb`) stops a runaway within a fraction
of a second instead of letting it grow for a polling interval. (`--memory-mb` itself existed and
works; verified with a synthetic memory-hog child: capped at the first sample.)

Verification status (2027-01-01, rebuilt on main `dfae77c7` + `2ad086ba`):
- v0.0.23 seed re-acquired and verified; full v0.0.25 chain rebuilt (`dev-apps-build: ok`,
  stage1..stage4, reproducible, sealed dev-store identity `23bbda29…`) — the same pinned
  stage3/stage4 digests (`1cce6b1b…`/`ab9059cb…`). Binaries: `out/xsh` 5,673,504 B
  sha256 `b753c576…`, `out/xsht` 6,533,841 B sha256 `a0c69806…`.
- Regression test `bxsh.runtime_methods_read_prefix_is_bounded` via stage4 `test bxsh -k`
  (fresh DB `.work/chain/db-test-rp2`): `picked 1, executed 1, passed 1, failed 0`, stop
  Complete. (First attempt failed because the snippet used `Str.push`; fixed to `+=`
  in `2ad086ba` and re-run clean.)
- Targeted frontier `tests/xsh/stdlib/path_read_prefix.xsh` on the rebuilt binaries:
  `protected matched 5 in_scope 5, regressed [], problems []`, `first_cause {'match': 6}`
  (`.work/verify/tgt-rp/run.json`; all six rows including
  `test_read_prefix_never_reads_past_count` pass).
- Gate 1 of the roadmap readiness checklist is now confirmed on a rebuilt tree.
