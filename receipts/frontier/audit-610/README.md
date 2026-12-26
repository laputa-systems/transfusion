# Frontier audit of the 610 protected outcomes (macOS arm64)

Read-only audit of `apps/bxsh/compat/frontier/baseline.json` (ratchet at `main`
`93e50957` / `daf342f6`, runs 13–14; candidate `xsh`
`bec7121f…`, `xsht` `ad3abfa0…`). Receipts-only change: no `apps/`, `scripts/`,
or baseline edits. Full per-id evidence is in [`audit.json`](audit.json); the
proposed judge/ratchet change is in [`recommendation.md`](recommendation.md).

## Numbers

| metric | count |
|---|---:|
| protected | 610 |
| passed protected | 579 |
| failed protected (outcome+reason_kind match) | 31 |
| strict failure match (normalized detail equality) | **0** |
| failure-class-only (`M`) | **31** |
| passed confirmed vacuous | **114** |
| trustworthy strict (`579 - 114 + 0`) | **465** |
| primary suspects (`K`, static scan) | **132** |
| — of which confirmed vacuous | 114 |
| — of which verified-effective helper assertions (mutation FAILED) | 8 |
| — unresolved primary suspects | 10 |
| supplemental `test.expect` semantic-option-only suspects | 131 |
| supplemental embedded-literal fallback construct ids | 107 |
| union of primary + supplemental suspects | 293 |
| lower bound if unresolved + supplemental suspects all excluded | 326 |

Platform: macOS arm64 only; all scratch under `<WT>/.work/tmp`. Reference
binaries were the pinned `xsh` `8e73634a…`, `xsht` `8e283d2b…`,
`xsh-test-helper` `cfac5478…` from `<MAIN>/.work/ref`.

## 1. The 31 failed protected ids — all failure-class-only

Frozen reference records (`apps/bxsh/compat/reference/native/*.jsonl`), the
reference rerun under the frontier sandbox profile, and candidate details from
`<MAIN>/.work/frontier/main-daf-run-a/frontier.tsv` were compared per id.
Every reference record is `outcome=failed`, `reason_kind=test_failure`; 29 carry
`blocked_reason=sandbox-denied` and 2 (`tests/xsh/stdlib/unix.xsh`) are
process-list environment failures (recorded without the blocked_reason label
because the frozen classifier only sets `sandbox-denied` on the literal
`operation not permitted` text; T06 classified both `environment-induced /
process-list-denied` and they pass unconfined/git/qualified).

Reference capture reran each id against the pinned reference `xsht` in an
isolated per-case sandbox scratch (`xsht test --exact-id <id>`); all 31 exited 1
and reproduced the reference assertion/diagnostic (three frozen `reason` strings
are truncated at the 600-char receipt cap — md5sum, nl, tac — and the unix kill
one is also truncated; our rerun has the full text, noted per id in
`audit.json`). Candidate details for the same 31 are generic lowering traps:

| reference group | ids | reference failure detail (normalized) | candidate detail | classification |
|---|---:|---|---|---|
| non-UTF-8 probe/fixture EPERM | 25 | assertion `(failure.errno ?? 0) in [84, 92]` / `Operation not permitted (os error 1)` on a probe path | `write receiver is not a Path` | failure-class-only |
| `ln -f` hard/soft link EPERM | 2 | `ln: failed to create ...: Operation not permitted` | `comparison on incompatible values` | failure-class-only |
| `tar czf` EPERM | 1 | `tar: Operation not permitted` | `comparison on incompatible values` | failure-class-only |
| `awk` getline EPERM | 1 | `awk: ... Operation not permitted` | `comparison on incompatible values` | failure-class-only |
| `stdlib/unix.xsh` process-list expectation | 2 | `expected error kind process-missing, found process-list` | `assert operand is not a Bool`; `field access on non-record value` | failure-class-only |

`strict-failure-match = 0`, `failure-class-only M = 31`. All 31 should move to a
classification-only/host-blocked bucket, not remain strict protected outcomes.
The full 31-row evidence (frozen detail, rerun detail, candidate detail) is
`failed_classifications` in [`audit.json`](audit.json).

## 2. Passed protected scan (579) and suspects

Method: reference `xsht ast` spans + `xsht highlight` tokens for all 579 bodies
(175 files); comments and string literals were masked for direct-code scanning,
then the same-file helpers used by each test were resolved. Direct construct
patterns follow `apps/bxsh/src/lower.blood` fallbacks: `NK_FLOAT`/placeholder →
unit, `NK_CAST` identity, `NK_PIPE` drops stage, `NK_IS` → false,
`NK_TRY`/`NK_SPAWN`/`NK_WAIT` pass-through, `NK_DEFER` no-op, `NK_WHILE`/loop
body-only, and unknown → `unit_const` (`lower.blood:450-457`, `1615-1641`,
`1900`). `case` was excluded as a loop variable name, not a node kind in this
candidate.

Static counts: 121 bodies have no direct `assert`/`test.expect` call:
- 99 call a same-file helper whose body contains assertions;
- 16 have only `test.<api>` calls that are not `expect`/`run_script`/`run_xsh`/`temp_*`;
- 6 have no assertion anywhere reachable in the body or same-file helpers.

24 bodies call non-expect `test.<api>` helpers (8 of them also have direct
assertions); 5 bodies contain a direct fallback construct (`cast_as` in the two
core uu-df tests, `try` in retry, `try`/`spawn` in two run-accept tests).
Union = **132 primary suspects**.

### Confirmed vacuous passes (114)

1. **90 helper-delegating tests** — no direct assertion; all calls are bare
   statements to same-file helper procs with no explicit return type. Candidate
   checker types a unit-like `proc` without an explicit return type as
   `Result[Unit, Error]` (`checker.blood:4443-4445`). An assertion failure in
   such a helper lowers with `mode=1` to a returned `Err` instead of a trap
   (`lower.blood:531-555`), and the bare caller discards it. Witness: inserting
   `assert false` at the start of `expect_accepted` in `checker-results.xsh`
   still passes the test; the 20-file sample also shows this on
   `parser-forms` (`expect_parses`), `checker-results` (`expect_accepted`) and
   `checker-streams` (`expect_free_of`). Per-id confirmation controls (insert
   `assert false` in the helper used by each of the 98 vulnerable
   helper-delegating ids, with frontier-equivalent wires including candidate
   `xsht`/`xsh`) gave 90 baseline-ok + mutated-ok (vacuous) and 8 baseline-ok
   + mutated-FAILED (verified effective, all in `lint-annotations.xsh`; kept as
   resolved-effective, not vacuous). The 99th helper-delegating id is the mixed
   `lint-annotations` helper case listed under unresolved primary suspects.
   Full controls are `helper_vacuity_controls` in `audit.json`.
2. **16 `test.*`-API-only tests** — sole assertions are
   `test.error_kind` / `test.linux_fake` / `test.unix_fake`. The checker routes
   them through `std_call`, which sets `CK_CALL_STD` without setting a selector
   (`checker.blood:3311-3315`); `Lower.call_expr` returns `unit_const` when
   the selector is 0 and does not even evaluate the arguments
   (`lower.blood:1230-1233`). Mutation witnesses (`dns`, `regex_backtracking`,
   `stdlib/test.xsh`, `run-accept`) replace the expected kind with a bogus
   string and still pass.
3. **2 core `test-uu-df.xsh` tests** — the assertions sit inside
   `if mounted { ... }` where `mounted` reads `/proc/self/mountinfo`; the path is
   absent on macOS, so the block never executes. Both mutated assertions
   (`assert false`) still pass.
4. **6 structurally no-assertion tests** — `bytes_views.xsh` two tests,
   `io.xsh::test_io_flush_stderr_preserves_captured_output`,
   `net_trust.xsh::test_net_validate_root_bundle_accepts_each_valid_pem_certificate`,
   `user.xsh::test_account_write_errors_keep_operation_kind`,
   `test-declarations.xsh::discard_context_is_allowed`. Injected `assert false`
   body-executes controls fail for the three sampled files, confirming the body
   runs while the original test has no assertion.

### Unresolved primary suspects (10)

`call-depth.xsh::test_deep_recursion_inside_a_context_block_returns_promptly`,
`checker-boundaries.xsh::nested_phantom_applications_check_in_bounded_time`
(`test.timeout` lowered by the same `test.*` path); `fail.xsh` two tests
(`test.fail`); `full-inference-record-erasure.xsh::test_inferred_tty_update_passes_to_native_record_parameter`
(`test.unix_fake`); `lint-annotations.xsh::test_needless_annotation_retains_independent_inferred_require_boundary`
(helper mix: `fixed_by` explicit Result plus bare `assert_checks`/`assert_retained`);
`retry.xsh::test_retry_body_uses_the_expected_success_type` (direct `try`/retry
construct; mutation of its assert fails, so assertion is active but retry
semantics remain suspect); `stdlib/ini.xsh::test_ini_encode_rejects_unrepresentable_names_and_values`
(`test.error_kind` alongside a direct assert); `stdlib/test.xsh::test_test_helpers`
(`test.error_kind` + `test.fail` + direct assert);
`stdlib/unix_process.xsh::test_unix_credentials_validate_all_ids_before_transition`
(`test.error_kind` + direct assert).

### Supplemental weak assertions (not included in the 114)

- **131 `test.expect`-only ids** (129 not in primary) have expected
  `stdout`/`stderr`/`args`/`env`/`stdin` options, but `CK_CALL_TEST_EXPECT`
  lowering keeps only source and `status` (`lower.blood:1206-1228`) and the
  evaluator compares only status (`evaluator.blood:1953-1982`). Mutation
  witness: changing `typed-scalar-route-oracles::test_bool_and` expected stderr
  from `["division-by-zero"]` to a wrong diagnostic still passes its status
  checks. These are partial-vacuous suspects (status still checked), so they
  are listed separately in `audit.json`.
- **107 ids** contain fallback constructs inside embedded script string
  literals (mostly checker/parser tests calling candidate `xsht check` or
  `test.run_script`), informational for the frontier-failclosed lane.

## 3. Mutation controls (20 files, 21 protected test ids)

Frontier-equivalent sandbox copies with candidate snapshot `xsht`/`xsh` wired
on PATH (same as `scripts/frontier.py`); baseline unmutated copy was run first
for every id and passed (`ok`) in all 21 cases. Results are in
`passed_scan.mutation_controls` in `audit.json`:

| file (sample) | mutation | mutated result | interpretation |
|---|---|---|---|
| `core/tests/test-uu-df.xsh` ×2 ids | `assert ...` → `assert false` inside `if mounted` | ok ×2 | platform-guarded assertions never execute → vacuous |
| `showcase/tests/test-flamegraph.xsh` | `assert rejected` → `assert ! rejected` | FAILED | assertion active |
| `tests/xsh/spec/result_control.xsh` | `assert ! output.success` → `assert output.success` | FAILED | assertion active |
| `tests/xsh/stdlib/cpu.xsh` | `> 0` → `< 0` | FAILED | assertion active |
| `tests/xsh/stdlib/dns.xsh` | `test.error_kind` expected `"dns-name"` → wrong | ok | `test.error_kind` no-op → vacuous |
| `tests/xsh/stdlib/regex_backtracking.xsh` | `"regex-compile"` → wrong | ok | `test.error_kind` no-op → vacuous |
| `tests/xsh/stdlib/io.xsh` | inserted `assert false` (no original assertion) | FAILED | body executes; original structural vacuous |
| `tests/xsh/stdlib/bytes_views.xsh` | inserted `assert false` (no original assertion) | FAILED | body executes; original structural vacuous |
| `tests/xsh/stdlib/test.xsh` | `test.error_kind` expected `"validation"` → wrong | ok | `test.error_kind` no-op → vacuous |
| `tests/xsh/test-declarations.xsh` | empty body + inserted `assert false` | FAILED | body executes; original empty → structural vacuous |
| `tests/xsh/basic.xsh` | `assert ! output.success` → `assert output.success` | FAILED | assertion active |
| `tests/xsh/repeat.xsh` | `runs(0) == 0` → `== 1` | FAILED | assertion active |
| `tests/xsh/retry.xsh` | `counts?.len() == 0` → `== 1` | FAILED | assertion active (retry lowering still suspect) |
| `tests/xsh/run-accept.xsh` | `test.error_kind(..., "signal")` → wrong | ok | `test.error_kind` no-op → vacuous |
| `tests/xsh/parser-forms.xsh` | helper input changed to guaranteed parse error | ok | helper assertion error swallowed → vacuous |
| `tests/xsh/checker-results.xsh` | helper input changed to guaranteed type error | ok | helper assertion error swallowed → vacuous |
| `tests/xsh/checker-streams.xsh` | helper input changed to forbidden `check.type-mismatch` | ok | helper assertion error swallowed → vacuous |
| `tests/xsh/assert.xsh` | `assert ! result.success` → `assert result.success` | FAILED | assertion active |
| `tests/xsh/expression-route-oracles.xsh` | `test.expect` `status: 0` → `status: 1` | FAILED | status expectation active |
| `tests/xsh/typed-scalar-route-oracles.xsh` | `test.expect` stderr diagnostic → wrong | ok | semantic option dropped → partial vacuous |

Sample totals: 8 active-assertion FAILED, 3 body-executes controls FAILED,
10 mutation-passed vacuous ids. Per-id helper confirmation results are in
`helper_vacuity_controls`.

## Limits and next steps

This is a static + bounded mutation audit, not a proof of full diagnostic
equality; it covers macOS arm64 only and does not modify the baseline or
`scripts/frontier.py`. Recommended next actions for the captain are in
[`recommendation.md`](recommendation.md): move all 31 failed ids to
classification-only/host-blocked, adopt strict normalized failure-detail
matching, add the fail-closed assertion/mutation gate for passed protection,
and resolve the 10 unresolved primary + 131 semantic-only suspects (or fix
their lowering in the frontier-failclosed lane). Current strict-passed
estimate is 465; if the 10 unresolved primary and 129 new semantic-only
suspects are excluded, the lower bound is 326.
