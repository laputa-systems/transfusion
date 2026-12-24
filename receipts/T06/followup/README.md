# T06 review follow-up receipts (F1–F6)

Scope: **macOS arm64 only** (`aarch64-apple-darwin`, Darwin 27.3.0), base `main`
`2662245`, branch `lane/t06-followup`. Pins, target, frozen compatibility receipts
(`apps/bxsh/compat/reference/`, `apps/bxsh/compat/inventory/`) and `upstream/blood`
are unchanged. Production XSH is unchanged; no BPOZ source was copied; no Linux
qualification is claimed.

## F1 — relative `--scratch` normalized at entry

Fixed in `scripts/oracle.py`: `observe()` resolves `scratch_root` (and the
`mkdtemp` run directory) to an absolute path; `cmd_verify`, `cmd_record_reference`,
`cmd_verify_source` and `cmd_self_test` resolve `args.scratch` before use, so
`TMPDIR` and the run directory are always absolute and scratch can never land
inside the observed staged program tree.

Regression test: [`scripts/oracle-relative-scratch-check.sh`](../../../scripts/oracle-relative-scratch-check.sh)
runs `oracle.py verify` and `oracle.py self-test` with relative `--scratch` paths
against the pinned reference and the canonical stage4 candidate, asserts
`pass: true` / `{"match": 7}` / `all_expected: true`, asserts
`runtime.run_dir == "<run>"` and an unpolluted `fs` snapshot
(`tests`, `tests/s1_test_decl.xsh`), and scans the staged receipts for host paths.
The run (with `--sanitize-receipts`, relative scratch
`.work/followup/f1-run/rel-scratch` and `.work/followup/f1-run/selftest/scratch`)
is staged in [`F1-relative-scratch/`](F1-relative-scratch/): `summary.txt`,
`run.log`, `verify.json`, verification case/path receipts, and
`selftest/out/self-test-summary.json` + `positive-self-match.json`; rc 0, 7/7
match, `all_expected: true`, 0 host paths. Evidence digests: `verify.json`
`719255a931574f3c426c8c84e567dd879f24fcec8bf51ca661532669f79198e0`,
`self-test-summary.json` `d608b68aecaa86544852d7e5dfb916112e377703c453283a69eb155276df9932`,
`positive-self-match.json` `3dd95669f208b8e6d69f7b3bd0511ec284b52d33ddcb65458a3dd4fe92a67369`.

## F2 — canonical stage4 differential replay committed

Copied from the independent T06 review evidence into
[`receipts/T06/oracle-verify-stage4/`](../oracle-verify-stage4/): summary
`oracle-verify-stage4.json` (`pass: true`, `verdict_counts: {"match": 7}`),
14 paired `cases/reference` and `cases/candidate` receipts, `path/` selection
receipts, case table, log and `s1-stage4-vs-committed-candidate.txt`. The
candidate binaries are the canonical stage4 outputs: `xsh` 384192 B
`9eac94fbcdc142d810e1fa30167bacb184410570d85be2e22a1453992bfe31de`, `xsht` 450577 B
`8fbf4a7560568bb7d3101de6af82ba07d2d143b9c44425eb87c6070a7f5f96e1`.
[`digest-check.txt`](../oracle-verify-stage4/digest-check.txt) records review
source vs staged copy SHA-256 equality for all 20 files (all `true`) plus the
candidate binary digests; the staged receipts contain no absolute host paths
(review evidence is `<WT>`/`<sentinel>` sanitized). Referenced from
[`receipts/S1/README.md`](../../S1/README.md) and
[`receipts/T06/README.md`](../README.md).

## F3 — `s1-test-declaration` timing note corrected

[`receipts/S1/README.md`](../../S1/README.md) now states that raw stdout contains
a per-run elapsed token (`3ms` in committed `receipts/oracle/cases/reference`,
117 bytes, SHA-256 `9eebbf7f…`; `1ms` in fresh replay, 117 bytes, SHA-256
`cb9c5fba…`), that normalized stdout SHA-256 `db2e4066…` is the comparison key,
that drift is gated on `stable_sha256` `499632c3…`, and that `raw_sha256` in
`apps/bxsh/compat/reference/reference-set.json` is informational for `xsht-test`
cases. The same note is in [`docs/testing.md`](../../../../docs/testing.md); the
frozen `reference-set.json` was not edited.

## F4 — pinned reference rebuild needs `RUSTC_WRAPPER=""`

Documented in [`receipts/oracle/build/README.md`](../../oracle/build/README.md)
with the extracted pinned source command, offline/locked `verification` profile
command, `RUSTC_WRAPPER=""`, expected digests (xsh `8e73634a…`, xsht `8e283d2b…`,
helper `cfac5478…`, all 517872/48232880/57352688 B) and the ambient kache hazard
(`xsh-test-helper` `165b2ac3…`). Reproduction notes were added to the S1 and T06
READMEs. `scripts/oracle.py` now records a non-fatal
`reference-helper-digest-mismatch` warning in `verify`/`self-test` summaries when
the helper beside `--reference-dir` is not pinned; rebuild runs, wall times and
the mismatched-helper `verify` control (`pass: true`, 7/7 `match`, warning
recorded) are in [`receipts/oracle/build/pinned-rebuild.txt`](../../oracle/build/pinned-rebuild.txt)
and [`warning-control-verify.json`](../../oracle/build/warning-control-verify.json).
Toggling the wrapper inside a shared target tree was observed to flip the helper
digest in either direction (details in `pinned-rebuild.txt`), so the documented
recipe requires a clean target directory with `RUSTC_WRAPPER=""`.

## F5 — classification documentation and failed-rerun negative control

`scripts/reference-recheck.py` changes:

- `PATH_DEPTH_FIXTURES` and `HOST_FILESYSTEM_FIXTURES` comments record why each
  test ID is listed and cite the probe receipts
  (`receipts/T06/classification/probes/chgrp-short-probe.json`,
  `receipts/T06-review/evidence/atime-cp-probe.txt`).
- atime notes in `disposition.tsv` and `cmd_report` now state the observed
  alternating improved-variant results (`unconfined` passed
  `test_cp_preserves_timestamps_captured_before_source_reads`, `qualified` passed
  `test_cp_preserve_mode_and_nanosecond_times`, `git` failed both) instead of
  claiming reproduction under every variant.
- failed-rerun host-limit classification requires an explicit
  `FAILED_RERUN_HOST_LIMIT_ALLOWLIST` entry (currently empty; each entry needs
  probe evidence) plus a residual classification in
  `{process-list-denied, toolchain-xcrun-cache-denied}`; free text such as
  `operation not permitted` stays `genuine-failure`. `self-test` exercises 23
  positive/negative controls including `operation not permitted` failed reruns;
  receipt [`receipts/T06/classification/negative-controls.json`](../classification/negative-controls.json)
  (`all_ok: true`, 23 controls, `failed_controls: []`, SHA-256
  `46bb0474e159ae08b81d3906349242d4163c83a3ac4f16fd6b299eb455f3b342`) and log.
- The 60 s -> 120 s per-test timeout delta (T03b 60 s; T06 default
  `--per-test-timeout 120`; all 11 `timeout-budget` rows; review 60 s rerun
  11/11 passed in 59.8 s) is documented in [`receipts/T06/README.md`](../README.md)
  with links to `receipts/T06-review/evidence/classification-timeout-rerun.{log,json}`.

Reproducibility evidence: [`receipts/T06/classification/reproducibility.txt`](../classification/reproducibility.txt).
`select` reproduces `selection.json` byte-identically (`0b275308…`);
`report` reproduces `summary.json` byte-identically (`666dc099…`) and changes
`disposition.tsv` only in the two atime-note rows (`82fa00c2…` at `HEAD` ->
`12401f3f…`), as the finding requires.

## F6 — receipt host-path decision

Historical receipts staged before T06 (`receipts/T00`, `T01`, `T02a`, `T02b`,
`T03b`, `receipts/oracle`) are frozen provenance and were **not** rewritten:
69 files in `HEAD` contain absolute home-directory paths (list and count in
[`receipts/T06-review/evidence/committed-path-scan.txt`](../../T06-review/evidence/committed-path-scan.txt)).
T06/S1 staged receipts already contain none. `receipts/T06/README.md` wording was
corrected to say exactly which receipts were sanitized and which historical ones
were left untouched.

New receipts staged by this follow-up are sanitized: `oracle.py` gained
`--sanitize-receipts` (`runtime.run_dir` -> `<run>`, worktree/home/scratch paths ->
`<WT>`/`<HOME>`/`<scratch>`, documented in `docs/testing.md`), used for the F1
regression receipts; F2 is the review's sanitized copy; F4/F5 evidence files are
written with relative or `<tmp>`/`<HOME>` placeholders. Scan result: 0 matches in
new receipts, 69 unchanged historical files (`host-path-scan.txt`). Pre-existing
example/default host paths in `docs/testing.md` and `scripts/oracle.py` are not
receipts and were not edited.
