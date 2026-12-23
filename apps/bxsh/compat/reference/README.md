# Reference outcomes (macOS arm64, T03a and T03b)

`reference-set.json` is the recorded outcome set for the small pinned S1
selection. It is produced by the pinned Rust XSH reference build at target
`6aa5a740ab1fb218bad6ec161c96edbfda9d99c8` on native macOS arm64
(`aarch64-apple-darwin`) via `scripts/oracle.py record-reference`.

The T03b full frozen target baseline lives beside it: `sweep/`,
`check/`, `native/`, `receipts.json`, `closing-set.tsv` and
`witnesses.tsv`. See [`receipts/T03b/README.md`](../../../../receipts/T03b/README.md)
and [`docs/testing.md`](../../../../docs/testing.md) for its commands, counts,
dispositions and schemas. Its inventory is in
[`../inventory/`](../inventory/).

Files:

- `reference-set.json` - schema `transfusion.oracle.reference-set/v1`.
  Records pins, selection/links/build-record digests, and for each selected
  case: `kind`, `entry`, `args`, `expected_exit`, `timeout_ms`, `witness`,
  `receipt_path`, exact reference `observation`, `raw_sha256` and
  `stable_sha256`.
- One receipt per case is written under `receipts/oracle/cases/reference/`.
  `receipts/oracle/build/reference-build.json` records the reference build
  provenance and binary digests; `receipts/oracle/build/source-tree-check.json`
  proves the source tree came from the pinned commit.

Selection: `apps/bxsh/parity/selection.tsv` (7 columns); authored sources:
`apps/bxsh/parity/cases/`; root symlink map: `apps/bxsh/parity/links.tsv`
(empty in this pass). Receipt formats and verdict vocabulary are specified in
[`docs/testing.md`](../../../../docs/testing.md) and
[`docs/compatibility.md`](../../../../docs/compatibility.md).

Scope is **macOS arm64 only**. Linux targets are deferred, unrun and
unqualified. Reference binaries live in the ignored `.work/oracle/reference`
directory; receipts record their SHA-256 values (the reference build receipt
is authoritative). No BPOZ source or harness file is copied here; BPOZ
(`joshuarli/big-pile-of-zig@3e795e6a...`) remains an external read-only
donor.

Raw reference bytes are exact. For the `xsht-test` case (`s1-test-declaration`)
the test runner prints measured elapsed time, so `raw_sha256` changes between
recorded runs; drift is checked against `stable_sha256`, which covers the
comparison core with only the documented BPOZ `test_report` normalization of
that stdout. Every receipt still carries the exact raw stdout/stderr bytes.
All other cases have stable exact bytes with no normalization.

The seven witness IDs (`s1-arithmetic`, `s1-typed-function`,
`s1-module-import`, `s1-result-error`, `s1-diagnostic-reject`,
`s1-test-declaration`, `s1-host-service`) are handed to T05, which must rerun
them through parse/check/lower/independent verify/eval and compare exact
termination, stdout, stderr and filesystem effects against this set. A
candidate refusal is recorded as unsupported/refused, never as a match.

To refresh after an authorized pin or selection change:

```sh
python3 scripts/oracle.py record-reference \
  --reference-dir .work/oracle/reference/src/target/aarch64-apple-darwin/verification \
  --receipt-dir receipts/oracle \
  --build-record receipts/oracle/build/reference-build.json \
  --out apps/bxsh/compat/reference/reference-set.json
python3 scripts/oracle.py self-test \
  --reference-dir .work/oracle/reference/src/target/aarch64-apple-darwin/verification \
  --reference-record apps/bxsh/compat/reference/reference-set.json \
  --build-record receipts/oracle/build/reference-build.json \
  --out-dir receipts/oracle/self-test
```

Do not edit pins or recorded reference outcomes during feature work.
