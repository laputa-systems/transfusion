# Tier A diagnostic precision (checker diagnostic code/message mismatches)

## Scope

macOS arm64 (`aarch64-apple-darwin`) only; no Linux/musl/ELF claim. The lane
targeted Tier A `diagnostic_mismatch` rows whose run-29 detail contains
`check.type-mismatch`: 101 of the 263 `diagnostic_mismatch` rows (2671 Tier A
rows total in `receipts/p2f-classification/run-29-data/classification.tsv.gz`).

## Inputs

- Base: `aedaeff4` on `lane/tier-a-diagnostics` (worktree
  `.work/wt/tier-a-diagnostics`).
- Shared verified dev store entry (HIT every build):
  `/Users/josh/repos/laputa-systems/transfusion/.work/cache/devbuild/entries/4213651914397fbafd55f0d02f652ca55d59029e227f71330567ecbed132b0cc`
  (identity `4213651914397fbafd55f0d02f652ca55d59029e227f71330567ecbed132b0cc`).
- Final candidate binaries built with `SDKROOT=/Applications/Xcode.app/Contents/Developer/Platforms/MacOSX.platform/Developer/SDKs/MacOSX.sdk`:
  - `xsh` sha256 `6d231adb84d0ac26d861b5e51b35079360cea656fd1f151e10dc601f344883b5`
  - `xsht` sha256 `e1e99d92cb4d7f200731a43fbbe029aacfd370ce1670a38b003311181c71dce1`
- Host: macOS 27.3.1 arm64. Reference source/binaries:
  `/Users/josh/repos/laputa-systems/transfusion/.work/xsh-ref`,
  `/Users/josh/repos/laputa-systems/transfusion/.work/ref/{xsh,xsht}`.

## Changes

- `apps/bxsh/src/checker.blood`
  - `check.list-splice-type`: non-List list-literal splices now emit the
    reference code and message (`list literal splice requires List; handle
    Results explicitly and collect Streams explicitly`) on the whole splice
    span (`@"wrong"`), instead of `check.type-mismatch` on the operand.
  - `check.operator-type`: `+`/`-`/`*`/`%` on non-numeric concrete types,
    `/` path-join operand errors, comparisons on non-orderable concrete types
    (`comparison requires Int, Float, Str, or Duration`), and compound
    assignment (`+=` etc.) on non-List/Int/Str types now emit
    `` `<op>` is not defined for T `` with the reference wording.
  - `check.bool-statement`: Bool statement tails are rejected through loop
    bodies (for/while/loop), `each`/`tee` stage blocks and named stage
    callbacks, `defer` blocks, and `if`/`match` arms used as statements
    (Bool check runs before the inert-expression skip). Unit and
    `Result[Unit]` tail contracts collapse statement tails to `Unit` after
    their statement-value diagnostic, removing cascaded type-mismatch noise.
  - `if`/`if let` branches are checked against the expected type (using the
    existing `ty_ctx_ok` coercion rules), matching reference branch checks.
  - Named stage callback arity emits `check.arity` with the reference
    `incorrect function arity: expected N arguments, found M` message, uses
    min-arity for defaulted parameters, and accepts `[]`/`pure` stage
    callbacks as pure.
- `apps/bxsh/src/core.blood`
  - `Program.ty_name` prints Optional as `T?` and `Map[Str, T]` as `Map[T]`,
    matching the reference type printer.
- Tests: new `apps/bxsh/tests/tier_a_diagnostics_tests.blood` (5 tests covering
  the new codes/messages and accepted controls); updated two bxsh tests whose
  expected message/code now matches the reference (`expected Int?, ...` and
  `check.ignored-result` for the env-scope discarded `Ok(1)` case).

## Per-code before/after (Tier A rows whose detail mentions `check.type-mismatch`)

| Expected code in detail | Tier A rows | Before (run-29) | After branch |
| --- | ---: | ---: | ---: |
| `check.bool-statement` | 5 | 0 pass | 4 pass (lint2-statements still needs lint fixes) |
| `check.list-splice-type` | 1 | 0 pass | 1 pass |
| `check.operator-type` | 2 | 0 pass | 1 pass (ergonomics); lowering-coverage first half now emits operator-type + `expected Int, found Int?`, still fails later `check.compact.indexed-build` assertion |
| `check.callable-mismatch` | 4 | 0 pass | 0 pass |
| `check.set-element-type` | 2 | 0 pass | 0 pass |
| `check.effect-violation` | 3 | 0 pass | 0 pass |
| `check.arity` | 1 | 0 pass | 0 pass (arity code/message fixed; test blocked by lowerer default-arg stage call) |
| `check.display-conversion` | 1 | 0 pass | 0 pass (RelPath is aliased to Path in bxsh) |
| other/type-name rows | - | - | imported-enum-diagnostics now passes from `T?`/`Map[T]` names |

Direct rerun of all 101 Tier A type-mismatch rows with the final binary (wires
on `PATH` so nested `run.capture --tool xsht` resolves the candidate):
**7 pass, 94 fail** (before branch run-29 classification had all 101 failing).
Seven newly matching rows: `assertion-tail-context::test_bool_tails_of_unit_bodies_are_rejected`,
`assertions::test_bool_statements_and_unit_tails_are_rejected`,
`checker-streams::test_checker_list_splice_errors_cover_the_original_splice_span`,
`ergonomics::test_ergonomics_list_concatenation_does_not_merge_maps`,
`imported-enum-diagnostics::test_imported_enum_diagnostics_name_the_declaration_at_every_depth`,
`statement-value-contracts::unit_consuming_bool_statements_are_rejected`,
`test-declarations::test_declaration_bool_statement_is_rejected`.

## Verification (commands and results)

- Build:
  `env HOME=$PWD/.work/home TMPDIR=$PWD/.work/tmp XDG_CACHE_HOME=<MAIN>/.work/cache TRANSFUSION_CACHE=<MAIN>/.work/cache TRANSFUSION_TMP=$PWD/.work/tmp TRANSFUSION_DEV_STORE=<MAIN>/.work/cache/devbuild BLOOD_COLOR=never SDKROOT=<SDK> sh bootstrap/buildlib-tasks build.xsh run apps/build`
  -> store HIT, `ok`, elapsed 47s (final build; an earlier full build was 73s).
- Check (`stage4 --db .work/chain/db-tier-a-check --json check` in `.work/chain/apps-ws`):
  `ok: true`, `diagnostics: []`.
- `test bxsh` (`stage4 --db .work/chain/db-tier-a-test --json test bxsh`):
  `ok: true`, 408 executed, 408 passed, 0 failed.
- Oracles (candidate `.work/chain/out`):
  - s1 (`apps/bxsh/parity/selection.tsv`): 7/7 match, `problems: []`.
  - x12a (`apps/bxsh/parity/x12a-selection.tsv`): 2/2 match, `problems: []`.
  - argv (`apps/bxsh/parity/x10cli-argv-selection.tsv`): 12/12 match, `problems: []`.
- Targeted frontier run of the 8 affected files (`assertion-tail-context.xsh`,
  `assertions.xsh`, `checker-streams.xsh`, `statement-value-contracts.xsh`,
  `test-declarations.xsh`, `ergonomics.xsh`, `imported-enum-diagnostics.xsh`,
  `lowering-coverage.xsh`; `--jobs 1 --timeout 180 --memory-mb 8192`):
  101 matched / 137, `problems: []`; all seven fixed rows report
  `candidate_outcome=passed`, `verdict=match`.
- Full protected gate (pending/filled below):
  `python3 <MAIN>/scripts/frontier.py run --candidate $PWD/.work/chain/out/xsht --candidate-xsh $PWD/.work/chain/out/xsh --source <MAIN>/.work/xsh-ref --protected-baseline <MAIN>/apps/bxsh/compat/frontier/baseline.json --jobs 4 --timeout 120 --memory-mb 4096 --out-dir $PWD/.work/tmp/gate`
  -> see Gate history below

### Gate history (same final checker except where noted)

- gate (10,893, `--jobs 4 --timeout 120 --memory-mb 4096`): matched 9143,
  in_scope 10893, `problems: []`, `regressed: 1462` (1456 passed-to-failed, 5
  timeout, 1 skipped-to-failed). Cause: first version of if/if-let branch
  checking rejected Result/Result auto-propagating branches and Bool-tail
  status statements. Fixed in `0cf765e5`.
- gate2: matched 10336, `regressed: 557` (288 refused, 266 passed-to-failed,
  2 timeout, 1 memory-limit). Cause: branch check also rejected branches
  whose expected type is `Result[...]` (auto-propagating) and some helpers;
  fixed in `8a3e3dee`.
- gate3: matched 10891, `regressed: 2` (1 timeout `core/tests/test-gnu-od.xsh::test_gnu_od_big_w_log`,
  1 passed-to-failed `tests/xsh/assertions.xsh::test_status_and_optional_statements_have_no_truthiness`
  — `Result[Unit]` tail with an Int value now emitted `check.ignored-result`
  instead of `check.type-mismatch`; fixed in `dc21afe0`).
- gate4 (final binary `xsh 6d231adb...`, `xsht e1e99d92...`, elapsed
  1555s): `protected.count == protected.in_scope == 10893`, matched 10889,
  `problems == []`, `regressed` 4 — 2 watchdog timeouts
  (`core/tests/test-dd.xsh::test_dd_streams_output_records_to_a_fifo`,
  `core/tests/test-gnu-od.xsh::test_gnu_od_big_w_log`), 1 memory cap
  (`core/tests/test-tail.xsh::test_tail_last_lines_of_a_large_file_seek_backward_across_chunks`),
  and 1 timing-sensitive pass-to-fail
  (`core/tests/test-uu-env-1.xsh::test_uu_env_env_arg_ignore_signal_valid_signals`,
  sleeps 500ms/100ms to assert the child is alive after ignoring a signal).
- Solo by-file recheck of those four files (`--baseline <baseline> --file <f>
  --jobs 1 --timeout 180 --memory-mb 8192`, 121 ids, `problems: []`):
  matched 120, `regressed` only `test_gnu_od_big_w_log` (times out at 180s;
  the test sets its own `test.timeout` to 3600s on Darwin and normalizes 12 GB
  lines through `tr`, 25 MB/s). Direct `xsht test --exact-id` of it passes.
- Solo recheck of `core/tests/test-gnu-od.xsh` at `--timeout 300
  --memory-mb 8192 --jobs 1`: 2/2 matched, `regressed == []`,
  `problems == []`.
- Net: all four gate4 regressed rows are infrastructure contention on heavy
  existing files/timing tests and pass on solo recheck; no checker-caused
  regressions remain (`regressed == []` after solo rechecks per common.md).

## Gaps (not landed)

- `lint2-statements::test_bool_statement_fix_covers_unit_tails_and_test_declarations`:
  `xsht lint --only check.bool-statement --fix` needs checker diagnostics'
  fix hints surfaced through `xsht lint`; bxsh lint has no checker-diagnostic
  fix rule yet.
- `lowering-coverage::test_record_field_rejects_an_optional_read_whose_guard_a_defer_clears`:
  first assertion block now matches reference (`check.operator-type` +
  `expected Int, found Int?`); second half expects `check.compact.indexed-build`
  on the deferred optional read, which bxsh does not emit.
- `stage-functions` named stage callbacks with defaults (`map(optional)`):
  checker now emits reference `check.arity` and accepts `[]`/pure callbacks,
  but `lower.blood` rejects stage calls whose function has default parameters
  (`pipe stage callable arity mismatch`); default-argument materialization is
  not implemented.
- `check.callable-mismatch` (4 rows), `check.set-element-type` (2),
  `check.effect-violation` (3), `check.display-conversion` (1, RelPath
  distinct from Path), `check.text-pattern`, `check.unknown-type`/pattern-type,
  and the remaining full-inference false-positive `check.type-mismatch` rows
  (mostly generic-body inference) remain out of scope for this pass.
