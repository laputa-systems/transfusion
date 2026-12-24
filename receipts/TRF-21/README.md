# X10 vertical semantic families (TRF-21)

Ticket: TRF-21 (P2), Campaign X10. Lane: `lane/x10` (worktree `.work/wt/x10`).
Pinned reference: Rust XSH (`6aa5a740`) built into `.work/ref`:

- reference `xsh`  `8e73634a55cc904b7373f4cebe94939064c84646c6436ae6e8dfac010259352c`
- reference `xsht` `8e283d2be24ab41e2c4bc2ed97039bfe984a869a0e83be0e69e8179a3eaecce7`

Candidate artifacts in this receipt:

- candidate `xsh`  `86a8b2c11fe3b9f76f386afedc83ffc436bfc85a0d6594224f709698d01c3a29` (516,784 B)
- candidate `xsht` `780488957aa54ff7a4066109bcad88ae6c83e4947787765b254c6eb267ae8104` (583,153 B)

The candidate pair is the canonical development chain build
(`sh bootstrap/buildlib-tasks build.xsh run apps/build`), never the reference binaries.

## Semantic families in this selection

14 paired cases in [`apps/bxsh/parity/x10-selection.tsv`](../../apps/bxsh/parity/x10-selection.tsv),
all recorded against the pinned reference and re-verified against the candidate
artifacts above (`python3 scripts/oracle.py verify ...` → `pass: true`,
`{"match": 14}`, no problems or warnings; see [`verify.json`](verify.json)).

| family | cases | scope |
|---|---|---|
| escapes / literals | `x10-escape-ok`, `x10-escape-reject`, `x10-escape-reject-fstring`, `x10-literals-const-ok` | multibyte UTF-8 lexing, escapes, f-strings, const/prefixed literals, display diagnostics |
| checker diagnostics | `x10-const-duplicate-reject`, `x10-unresolved-name-reject`, `x10-bare-print-ident-reject`, `x10-unknown-method-reject`, `x10-literal-display-reject` | duplicate module const, unresolved name, bare print identifier, unknown method, runtime display conversion |
| proc / Result slice | `x10-return-when-ok` | bare `return`, `return when`, generic proc params, inferred `Result[Unit]` envelope, equality with `Ok()` |
| map + callable values | `x10-map-callable-ok`, `x10-map-callable-type-reject` | `map.empty()`, typed `Map.set/get`, function references as first-class callable values, `Option` `?` unwrap, calling a value; negative: callable returns Int compared with Str reports `check.type-mismatch` |
| membership | `x10-membership-ok`, `x10-membership-type-reject` | `in` / `not in` over `Str` and `Map` with absent-key/overlap negative assertions; negative: `1 in 2` reports `check.membership-type` |

Negative controls inside the selection are the reject cases above; each must
exit 2 with the reference's exact diagnostic (message, span, label) and no
stdout effects. `x10-map-callable-type-reject` and `x10-membership-type-reject`
also exercise the new checker paths in the opposite direction: valid probes
exit 0, invalid probes fail closed rather than silently accepting.

In addition, `checker.blood` now types `run.text`/`run.bytes`/`run.status`/
`run.plain` in the `run` form (`Str`/`Bytes`/`Int`/`Unit`) so the four
`showcase/tests/test-bench.xsh`-style `run.text` files check clean instead of
failing `check.in-operand` / `check.type-mismatch`. This is **checker typing
only**: `run` command lowering/evaluation and process hosting remain
unimplemented (X12a/TRF-23), so those showcase tests are not claimed as
runnable.

## Native frontier position

Protected baseline (`apps/bxsh/compat/frontier`, complete two-run ratchet):
**0 / 17,829 matched**, refused 12,463, differ 5,366. Dominant first causes:
`refused/parse.unexpected-token` 12,386 and the non-ASCII `str_one` trap 5,299.

With the candidate artifacts above:

- File-scoped frontier run on the four native files touched by this slice
  (`tests/xsh/callable-map.xsh`, `tests/xsh/generic-proc-bare-returns.xsh`,
  `tests/xsh/assertion-report-message.xsh`,
  `tests/xsh/full-inference-signal-iteration.xsh`):
  **matched 7 / 7 tests, refused 0, differ 0**
  (`.work/frontier-x10-files/run.json`, copied as
  [`frontier-x10-files.run.json`](frontier-x10-files.run.json)).
  This is the first nonzero candidate match on native tests (including
  `callable-map.xsh::test_empty_map_stores_typed_callable` and
  `generic-proc-bare-returns.xsh::generic_proc_bare_returns_preserve_unit`),
  but it is a limited-scope run, not a ratchet baseline.
- A root-scoped `tests/xsh` sweep (6,032 reference tests) was started but stopped
  under the Chief of Staff memory bound: four concurrent candidate `xsht`
  invocations each grew to ~3 GB RSS. No root-scoped result is claimed; a
  bounded rerun should use one job and a short timeout, or fix candidate
  runaway evaluation first. The file-scoped run above is the only matched
  frontier evidence for this slice.

`python3 scripts/oracle.py verify` on the S1 selection still passes 7/7.

An exploratory first-test-per-file classification of all 1,235 frozen files
(fast 1.5 s probe, not a ratchet run and not comparable to the 10 s baseline
timeout) also reports the same four files as passing and shows the remaining
frontier dominated by parser (`refused/parse.unexpected-token` 568 files) and
missing-name/stdlib (`refused/check.unresolved-name` 229,
`refused/check.unknown-type` 174, `refused/load.file-not-found` 172) causes.

## Remaining gaps (parked, not implemented in the evaluator)

- Stdlib surface owned by X12a/TRF-23: `rx`/`Regex.matches`, `json.*`, `fs.*`
  and `Path`/Result/Option methods, plus `Str.split` and the rest of the string
  method set. D10 unchanged `ci_filter.xsh` still checks with 53 errors
  (`check.unknown-method` 24, `check.type-mismatch` 12,
  `check.unresolved-name` 11, `check.unresolved-call` 6), all in those missing
  stdlib members; no evaluator-side library was added.
- `fs_root_readlink_result.xsh` likewise needs `fs.tempdir/mkdir/symlink/write`
  and `readlink_result` record/Result/Option semantics; not implemented here.
- `run` command execution and process hosting (X12a); showcase tests using
  `run.text` only have checker typing so far.
- Remaining parser surface is unchanged; next vertical slices should start
  from parse-clean native files rather than adding parser-only constructs.

## Reproduce

```sh
python3 scripts/oracle.py record-reference \
  --selection apps/bxsh/parity/x10-selection.tsv --reference-dir .work/ref \
  --receipt-dir receipts/TRF-21/reference --scratch .work/verify/scratch-r \
  --build-record receipts/oracle/build/reference-build.json \
  --out receipts/TRF-21/reference-set.json --sanitize-receipts
python3 scripts/oracle.py verify \
  --selection apps/bxsh/parity/x10-selection.tsv \
  --reference-dir .work/ref --candidate-dir .work/chain/out \
  --reference-record receipts/TRF-21/reference-set.json \
  --build-record receipts/oracle/build/reference-build.json \
  --receipt-dir receipts/TRF-21/verify --out receipts/TRF-21/verify.json \
  --sanitize-receipts
python3 scripts/frontier.py run \
  --candidate .work/chain/out/xsht --candidate-xsh .work/chain/out/xsh \
  --source /Users/josh/repos/laputa-systems/transfusion/.work/xsh-ref \
  --root tests/xsh --jobs 4 --timeout 10 \
  --file tests/xsh/callable-map.xsh \
  --file tests/xsh/generic-proc-bare-returns.xsh \
  --file tests/xsh/assertion-report-message.xsh \
  --file tests/xsh/full-inference-signal-iteration.xsh \
  --out-dir .work/frontier-x10-files
```
