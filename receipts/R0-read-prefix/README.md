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

Verification status:
- Before the owner pause, this exact bounded reader was built with the then-current toolchain
  and the targeted frontier on `tests/xsh/stdlib/path_read_prefix.xsh` matched 6/6 rows
  (including `test_read_prefix_never_reads_past_count`), `regressed: []`, `problems: []`.
- After the pause the build store (`.work/`) was removed and preparation instructions forbid
  rebuilding/bootstrapping; the committed tree therefore has **not** been recompiled with this
  patch. The regression test in its final form (temp-dir creation pattern copied from the
  existing test) has not been compiled either. First step of resume is to rebuild and run
  `runtime_methods_tests.blood` plus the read_prefix file, then tick gate 1 in the roadmap.
