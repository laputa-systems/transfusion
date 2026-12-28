# Passed-to-failed classification (frontier run-19, main 54b984ef)

Scope: macOS arm64 only. Inputs: complete strict-v2 sweep
`.work/frontier/main-54b-run-a/frontier.tsv` (receipts/frontier/run-19,
matched 5,355) joined with the fleet-audit Tier map
(`apps/bxsh/compat/fleet-audit/results-rust/test-tier-map.tsv.gz`).
Reproduce:

```sh
python3 receipts/p2f-classification/classify.py \
  --frontier receipts/frontier/run-19/run.json's frontier.tsv \
  --tier-map apps/bxsh/compat/fleet-audit/results-rust/test-tier-map.tsv.gz \
  --out-dir receipts/p2f-classification/run-19-data
```

The run-19 sweep's rows were in `.work/frontier/main-54b-run-a/frontier.tsv`
at classification time; outputs `classification.tsv.gz` (10,383 rows) and
`summary.json` are committed here. Ticketed follow-up: regenerate on the next
ratchet after ed6d264e (runs 21–22).

`classify.py` buckets every `outcome/passed-to-failed` row (10,383 total;
Tier A 2,641) into five evidence-based categories by ordered rules over the
recorded candidate failure detail (first match wins): `missing_api` (candidate
reports `bxsh.unsupported: unsupported module call / method / xsht CLI`),
`diagnostic_mismatch` (nested `xsht check`/lint `err[...]` code/message),
`nested_invocation_failure` (`test.expect` wrapper, spawn/redirection/sandbox
errors, nested xsh helper exit), `value_representation` (runtime dynamic
kind/shape errors), `evaluator_semantic_defect` (wrong behavioral outcome:
exit status, stdout/stderr text, assertion).

## Entire frontier: 10,383 passed-to-failed

| category | rows | share |
|---|---:|---:|
| `evaluator_semantic_defect` | 3,708 | 35.7% |
| `missing_api` | 2,436 | 23.5% |
| `diagnostic_mismatch` | 2,269 | 21.9% |
| `nested_invocation_failure` | 1,294 | 12.5% |
| `value_representation` | 676 | 6.5% |

Sub-families and top primitives (all scope):

- `evaluator_semantic_defect`: CLI/process exit-status mismatch 1,972;
  generic assertion mismatch 629; CLI stdout/stderr text mismatch 611; GNU
  case-table mismatch 282; other 145; stdout/stderr fragment 56;
  `test.error_kind failed` 13. Top files: test-awk 272, test-uu-numfmt-2 81,
  test-sort 72, api-tool 61, test-uu-numfmt-1 57, test-uu-head 52, test-ls 42,
  test-bb-grep 38.
- `missing_api`: xsht CLI/option 377; `module.load` 151; `test.linux_fake`
  117; method `split` 116; `fs.umask` 100; xsht lint 94; `hash.digest_stdin`
  89; method `close` 78; `translate` 68; `compression.transform` 61;
  `system.format_long_double` 54; `bytes.read_at` 50; `unix.fd_info` 47;
  `applet.current_exe` 47; `unix.tty_table` 46; method `touch` 45.
- `diagnostic_mismatch`: nested `lower.unsupported` 490; `check.unknown-field`
  376; `check.display-conversion` 323; `check.type-mismatch` 253;
  `check.unresolved-name` 175; `check.named-arg` 153;
  `check.record-constructor` 146; `check.slice-type` 132;
  `check.unknown-method` 84.
- `nested_invocation_failure`: `test.expect` wrapper 772; spawn failed 332;
  spawn raw byte argv stdin redirection 57; redirection stdin path not
  regular 57; sandbox fs read failure 37; nested xsh helper nonzero exit 31;
  sandbox fs chmod 8. Top files: test-sed 47, test-awk 39, test-cp 24.
- `value_representation`: missing field 104; find on incompatible value 94;
  status is unknown 73; value budget exceeded 57; integer arithmetic on
  non-integer 56; on non-Str value 49; standard method failed 35; fail
  message is not a Str 30; floats not supported 27; repeat on non-Str 27;
  field access on non-record 22; option branch on non-Optional 17;
  index-out-of-range 14.

## Tier A first (fleet-critical surface): 2,641 passed-to-failed

| category | rows | share of Tier A p2f |
|---|---:|---:|
| `evaluator_semantic_defect` | 953 | 36.1% |
| `nested_invocation_failure` | 754 | 28.5% |
| `missing_api` | 528 | 20.0% |
| `diagnostic_mismatch` | 305 | 11.5% |
| `value_representation` | 101 | 3.8% |

Tier A top primitives by category:

- `nested_invocation_failure` (754): **`test.expect` wrapper 718** (217 files;
  top: full-inference-bodies 32, effects 19, full-inference-callables 17,
  module-contract-types 17, module-generalized-exports 16, errdefer 15,
  stdlib/unix_process 14, signal-hooks 12, full-inference-procedures 11,
  module-contract-parameters 11); sandbox fs read 24; spawn failed 11;
  fs chmod 1.
- `evaluator_semantic_defect` (953): **CLI/process exit-status mismatch
  377**; generic assertion 307; CLI stdout/stderr text mismatch 215; other
  36; `test.error_kind failed` 10; GNU case table 8. Top files:
  formatter-layout 38, full-inference-bodies 29, dynamic-boundaries 25,
  parser-diagnostics 19, typed-map-keys 15, bounded-types 14, checker-modules
  14, xsh-cli 13, checker-streams 12, signature-cli 12.
- `missing_api` (528): **xsht CLI/option 98, xsht lint 94, xsht grep 42**,
  `module.load` 19, `test.run_xsht_trace` 18, `xsht check --compare-with` 15,
  `fs.lock` 14, xsht check option 14, `test.mock` 12, `sqlite.memory` 11,
  `test.unix_fake` 10, `test.linux_fake` 9, xsht test option 9, xsht trace 9,
  method `to_queue` 8, `close_matches` 7. Top files: grep-tool 42,
  lint-dead-code 24, stdlib/sqlite 18, check-compare 15, stdlib/process_prims
  14, tooling-check 14, with-resource 14, stdlib/unix 11,
  top-level-binding-publication-scaling 11, lint-list-updates 10.
- `diagnostic_mismatch` (305): `check.type-mismatch` 81, nested
  `lower.unsupported` 44, `check.display-conversion` 23,
  `parse.unexpected-token` 17, `check.unresolved-name` 17,
  `check.unknown-method` 10, `load.file-not-found` 9, `check.unknown-type` 7,
  `check.unknown-module-api` 7, `check.ignored-result` 6,
  `check.effect-violation` 6, `check.unknown-field` 5,
  `check.unresolved-call` 5, `check.not-callable` 5. Top files:
  full-inference-bodies 12, formatter-layout 9, parser-diagnostics 8,
  stage-functions 8, tooling-check 8.
- `value_representation` (101): **status is unknown 47** (statement-driver
  37, signal-hook-publication 10), field access on non-record 9, find on
  incompatible 8, list length on non-List 7, trim on non-Str 4, standard
  method failed 3, fail message is not a Str 3, floats not supported 3,
  value budget exceeded 3, integer arithmetic 2, missing field 2, option
  branch on non-Optional 2.

## Prioritized shared primitives (unlocked genuine passes)

Ordered by expected genuine Tier A passes unlocked per unit of work,
cross-checked against lanes already in flight (2026-12-27 00:37Z):

1. **`test.expect` nested-script wrapper (718 Tier A)**: the inner causes are
   hidden by the wrapper; earlier lane fixed 63/757; `tier-a-expect-2` lane
   is diagnosing the remainder by running nested scripts against the reference.
2. **xsht CLI/option surface (234 Tier A in `missing_api`: xsht CLI/option 98,
   lint 94, grep 42; plus many `evaluator` CLI exit/text mismatches whose
   nested `xsht` invocation returns `bxsh.unsupported` or a different status)**:
   a dedicated xsht-tooling follow-up lane (lint rules/options, grep, check
   --compare-with, test options, trace formats) unlocks the largest Tier A
   cluster after `test.expect`.
3. **Nested `xsht check` diagnostics (`diagnostic_mismatch` 305 Tier A; 2,269
   all)**: checker parity — type-mismatch (81 A), display-conversion (23 A),
   unresolved-name (17 A), unknown-method (10 A); overall unknown-field 376,
   record-constructor 146, named-arg 153, slice-type 132. `checker-callables`
   lane in flight covers typed-callable / type-mismatch / unknown-type.
4. **CLI/process exit-status and stdout/stderr text mismatches (Tier A
   377 + 215; all 1,972 + 611)**: nested CLI behavior parity (exit codes,
   summary lines, wording) — same xsht-tooling lane as #2, plus evaluator
   exit/status semantics.
5. **Module runtimes (`missing_api` Tier A: module.load 19,
   test.run_xsht_trace 18, fs.lock 14, test.mock 12, sqlite.memory 11,
   test.unix_fake 10, test.linux_fake 9; overall module.load 151,
   test.linux_fake 117, method split 116, fs.umask 100, hash.digest_stdin 89,
   method close 78, translate 68, compression.transform 61,
   system.format_long_double 54, bytes.read_at 50, unix.fd_info 47,
   applet.current_exe 47, unix.tty_table 46, method touch 45)**:
   `runtime-std-2` lane in flight for test.*/module.load/sqlite/fs.lock/
   format_long_double; a follow-up runtime lane for methods split/close/
   translate/touch/to_queue.
6. **Byte pipelines and pattern fields (`refused/lower.unsupported` Tier A:
   NK_BIN 186, NK_PATFIELD 31, NK_YIELD 44, NK_RUN 43 before streams-lower)**:
   `run-pipes` lane in flight; streams-lower landed in ed6d264e and will
   shrink NK_YIELD/NK_RUN rows in runs 21–22.
7. **`value_representation` (Tier A 101; all 676)**: `status is unknown` 47
   Tier A (statement-driver 37) — evaluator value-model fix; `missing field`
   104, `find on incompatible value` 94, `integer arithmetic on non-integer`
   56 all-scope — dynamic value-kind strictness.

All counts derive from the recorded run-19 candidate details; a row whose
detail mentions several problems is counted once in the first matching
category, so sub-family counts sum to category totals.

## Re-run on the 8,637 ratchet (runs 23–24, main ca525e8e)

Inputs: complete strict-v2 sweep run-23 rows
(`.work/frontier/main-ca52-run-a/frontier.tsv`, identical match set to
receipts/frontier/run-23) joined with the same fleet-audit Tier map. Outputs:
[`run-23-data/classification.tsv.gz`](run-23-data/classification.tsv.gz) and
[`run-23-data/summary.json`](run-23-data/summary.json). Reproduce:

```sh
python3 receipts/p2f-classification/classify.py \
  --frontier .work/frontier/main-ca52-run-a/frontier.tsv \
  --tier-map apps/bxsh/compat/fleet-audit/results-rust/test-tier-map.tsv.gz \
  --out-dir receipts/p2f-classification/run-23-data
```

Entire frontier: **8,313 passed-to-failed** (was 10,383 at 5,355 protected):

| category | rows | share |
|---|---:|---:|
| `evaluator_semantic_defect` | 3,844 | 46.2% |
| `missing_api` | 1,461 | 17.6% |
| `diagnostic_mismatch` | 1,378 | 16.6% |
| `nested_invocation_failure` | 1,005 | 12.1% |
| `value_representation` | 625 | 7.5% |

Tier A: **2,717 passed-to-failed** — `evaluator_semantic_defect` 1,093,
`nested_invocation_failure` 722 (`test.expect` wrapper 705), `missing_api` 565,
`diagnostic_mismatch` 267, `value_representation` 70.

Top shared primitives (entire frontier): `evaluator_semantic_defect` —
CLI/process exit-status mismatch 1,968, generic assertion 691, stdout/stderr
text 566, GNU case table 296, other 245; `missing_api` — `fs.copy_file` 243,
`module.load` 186, xsht CLI/option 172, method `compare` 79, xsht lint 72,
`compression.transform` 62, `fs.set_owner` 47, xsht grep 42, `fs.mknod` 39,
`fs.mounts` 31, `unix.tty_attrs` 30, `fs.fsync` 27, `net.listen` 24;
`diagnostic_mismatch` — `check.display-conversion` 375, `check.type-mismatch`
348, `check.named-arg` 155, `check.slice-type` 134, `parse.expected-terminator`
92, `check.unknown-method` 81; `nested_invocation_failure` — `test.expect`
wrapper 767, redirection/raw argv stdin 84/58, spawn failed 40;
`value_representation` — standard method failed 108, integer arithmetic on
non-integer 81, value budget exceeded 78.

## Re-run on the 10,893 ratchet (runs 29–30, main a90d4a13)

Inputs: complete strict-v2 sweep run-29 rows
(`.work/frontier/main-24b9b-run-a/frontier.tsv`, identical match set to
receipts/frontier/run-29) joined with the same fleet-audit Tier map. Outputs:
[`run-29-data/classification.tsv.gz`](run-29-data/classification.tsv.gz) and
[`run-29-data/summary.json`](run-29-data/summary.json). Reproduce:

```sh
python3 receipts/p2f-classification/classify.py \
  --frontier .work/frontier/main-24b9b-run-a/frontier.tsv \
  --tier-map apps/bxsh/compat/fleet-audit/results-rust/test-tier-map.tsv.gz \
  --out-dir receipts/p2f-classification/run-29-data
```

Entire frontier: **6,207 passed-to-failed** (was 8,313 at 8,637 protected;
10,383 at 5,355):

| category | rows | share |
|---|---:|---:|
| `evaluator_semantic_defect` | 2,407 | 38.8% |
| `missing_api` | 1,548 | 24.9% |
| `nested_invocation_failure` | 981 | 15.8% |
| `diagnostic_mismatch` | 891 | 14.4% |
| `value_representation` | 380 | 6.1% |

Tier A: **2,671 passed-to-failed** — `evaluator_semantic_defect` 1,087,
`nested_invocation_failure` 698 (`test.expect` wrapper 681), `missing_api` 565,
`diagnostic_mismatch` 263, `value_representation` 58. (The Tier map is anchored
to the frozen XSH corpus; rows whose tests are not in it are not Tier A.)

Top shared primitives (entire frontier): `evaluator_semantic_defect` —
CLI/process exit-status mismatch 1,023, generic assertion 610, stdout/stderr
text 389, other 291; `missing_api` — `fs.copy_file` 248, `module.load` 186,
xsht CLI/option 182, method `compare` 79, method `chunks` 77, xsht lint 72,
`fs.set_owner` 56, xsht grep 42; `diagnostic_mismatch` — `check.type-mismatch`
351, `check.named-arg` 155, `parse.expected-terminator` 92,
`check.unknown-method` 81, `check.display-conversion` 20, `parse.unexpected-token`
15; `nested_invocation_failure` — `test.expect` wrapper 743, redirection stdin
not-regular 85, raw byte argv stdin redirection 58, spawn failed 38;
`value_representation` — value budget exceeded 85, missing field 55, on
non-Str value 47, fail message not a Str 41, floating point not supported 33.

Tier A top primitives: `evaluator_semantic_defect` — exit-status 373, generic
assertion 358, stdout/stderr text 210; `missing_api` — xsht CLI/option 151,
xsht lint 72, `module.load` 54, xsht grep 42, `net.listen` 21, `fs.copy_file`
18, `xsht check --compare-with` 15; `nested_invocation_failure` — `test.expect`
wrapper 681; `diagnostic_mismatch` — `check.type-mismatch` 83,
`check.display-conversion` 16, `check.unresolved-name` 14; `value_representation`
— field access on non-record 12, list length on non-List 11, value budget 7.
