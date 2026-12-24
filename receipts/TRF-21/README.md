# X10 vertical semantic families (TRF-21)

Ticket: TRF-21 (P2), Campaign X10. Lane: `lane/x10` (worktree `.work/wt/x10`).
Pinned reference: Rust XSH (`6aa5a740`) built into `.work/ref`:

- reference `xsh`  `8e73634a55cc904b7373f4cebe94939064c84646c6436ae6e8dfac010259352c`
- reference `xsht` `8e283d2be24ab41e2c4bc2ed97039bfe984a869a0e83be0e69e8179a3eaecce7`

Candidate artifacts in this receipt (rebuilt after rebasing `lane/x10` onto
`main` at `2e5de3e` and adding the enum/parser fixes):

- candidate `xsh`  `7b562401edfe6a5175b71cdb4a3d7d14e03814da3665a9d5e3016ff92ec4291e` (516,832 B)
- candidate `xsht` `4eb869f433084b5ad905d9b82e712fbdd438c2b2d74932ec82e729820f99629f` (583,265 B)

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

In addition, `checker.blood` types `run.text`/`run.bytes`/`run.status`/
`run.plain` in the `run` form (`Str`/`Bytes`/`Int`/`Unit`), so the five
`showcase/tests` files using `run.text` (bench, hosts-ping, hyperfine,
perf-collapse, xfetch) now pass the checker instead of refusing at
`check.in-operand` / `check.type-mismatch`. This is **checker typing only**:
`run` command lowering/evaluation and process hosting remain unimplemented
(X12a/TRF-23). At evaluation the `run.text` value is still not a `Str`, so the
follow-on `assert "…" in output` traps with `membership on incompatible values`;
those five tests are reported as `differ` below, not as matched.

## Native frontier position

Protected baseline on `main` at `2e5de3e` (`apps/bxsh/compat/frontier`,
complete two-run ratchet, runs 5–6): **1 / 17,829 matched**
(`tests/xsh/stdlib/cpu.xsh::test_cpu_count`), refused 17,828, differ 0.

With the candidate artifacts above (bounded sweeps, `--jobs 2 --timeout 10
--memory-mb 512`; the memory cap was added to `scripts/frontier.py` and
`scripts/target_runner.py` in this branch after unbounded candidate runs grew
to several GiB RSS):

- File-scoped frontier run on the four native files touched by this slice
  (`tests/xsh/callable-map.xsh`, `tests/xsh/generic-proc-bare-returns.xsh`,
  `tests/xsh/assertion-report-message.xsh`,
  `tests/xsh/full-inference-signal-iteration.xsh`):
  **matched 7 / 7 tests, refused 0, differ 0**
  (`.work/frontier-x10-files-c/run.json`, copied as
  [`frontier-x10-files.run.json`](frontier-x10-files.run.json)).
- Complete full-scope sweep over all 1,235 files / 17,829 tests: **matched 8,
  refused 17,816, differ 5, 0 problems** — two complete bounded runs
  (`.work/frontier-full-rebased-c/run.json` 23.6 s and
  `.work/frontier-full-rebased-d/run.json` 53.1 s) agree on the full rows
  digest and matched-outcome digest (`042f24bd…`); the second run checks
  `apps/bxsh/compat/frontier/baseline.json` and reports protected `count 1`,
  `matched 1`, `regressed []` (`cpu.xsh::test_cpu_count` preserved). Copied as
  [`frontier-full.run.json`](frontier-full.run.json).
  Matched ids: the 7 file-scoped tests above plus
  `tests/xsh/stdlib/cpu.xsh::test_cpu_count`.
  The 5 `differ` rows are the `showcase/tests` `run.text` files described
  above (`outcome/passed-to-failed`, `membership on incompatible values`);
  they were refused in the baseline and are now executed, not matched.
- First-cause distribution of the full sweep (non-matching rows):
  `refused/parse.unexpected-token` 11,798, `refused/load.file-not-found`
  2,675, `refused/check.unknown-type` 1,918, `refused/check.unresolved-name`
  1,303, `refused/check.unknown-method` 84, `refused/check.type-mismatch` 18,
  `refused/check.bare-print-ident` 11, `refused/check.duplicate-name` 5,
  `refused/check.unresolved-call` 4, `outcome/passed-to-failed` 5, `match` 8.
- `python3 scripts/frontier.py self-test`: 12 controls pass, 0 failed, including
  `runner/memory-cap-kills-session`.
- `python3 scripts/oracle.py verify` on the S1 selection still passes 7/7.

This full-scope pair is evidence for the X10 rebase; the two-run ratchet
baseline itself is updated separately by the coordinator.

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
- The rebased lane carries the D10 parser families (records, lists, match,
  run), statement match-arm progress guard, enum backing-type/variant-value
  parsing, and proc Result/generic/bare-return inference. Remaining parser
  surface is still the largest single refusal bucket
  (`refused/parse.unexpected-token` 11,798 tests); next vertical slices should
  start from the nearest-to-passing native files rather than adding
  parser-only constructs.

## Reproduce

Run from the repository's integration worktree; `REPO` is the repository root
(its frozen reference source tree lives at `$REPO/.work/xsh-ref`).

```sh
REPO="$(pwd)"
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
  --source "$REPO/.work/xsh-ref" \
  --jobs 1 --timeout 10 --memory-mb 512 \
  --file tests/xsh/callable-map.xsh \
  --file tests/xsh/generic-proc-bare-returns.xsh \
  --file tests/xsh/assertion-report-message.xsh \
  --file tests/xsh/full-inference-signal-iteration.xsh \
  --out-dir .work/frontier-x10-files

# Complete bounded frontier sweep (two runs required for a ratchet):
python3 scripts/frontier.py run \
  --candidate .work/chain/out/xsht --candidate-xsh .work/chain/out/xsh \
  --source "$REPO/.work/xsh-ref" \
  --reference-dir apps/bxsh/compat/reference/native \
  --baseline apps/bxsh/compat/frontier/baseline.json \
  --jobs 2 --timeout 10 --memory-mb 512 --out-dir .work/frontier-run
```
