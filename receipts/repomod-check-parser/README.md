# Repomod check-stage parser forms (repomod-check-parser, macOS arm64)

## Scope

- Host and target: macOS arm64 (`Darwin/arm64`, macOS 27.3 build 26C62,
  kernel `27.3.0`, Apple clang 21.0.0). Linux, musl and ELF are unrun and
  unqualified.
- Lane `lane/repomod-check-parser` on base `origin/main`
  `a80742589555499fc385b98dad6992ddac97851a`, merged with `origin/main`
  `92ffa2c5` (PR #57 frontier-lower-b) at merge commit `d0b452b6`. The merge
  auto-combined without textual conflicts, keeping both sides: this lane's
  `NK_UNIT` unit literal, `Ok()`/`Ok(())` unit tails, `fail (expr)` keyword and
  guarded `return`/`yield` `{record}` expressions, and lower-b's
  `test.expect`/`test.run_script` option lowering, `system`/`shlex`/`json` std
  modules, `CK_CALL_FNVAL`, Path method arg walking, and `ir`/`evaluator`
  changes. No source or semantic pin changed; no `TODO.md`, `docs/roadmap.md`,
  `locks/`, `provenance/`, `upstream/`, `bootstrap/`, `scripts/`, `build.xsh`
  or existing receipt edit.

## Files changed

- `apps/bxsh/src/parser.blood`
- `apps/bxsh/src/checker.blood`
- `apps/bxsh/src/lower.blood`
- `apps/bxsh/tests/repomod_check_parser_tests.blood`
- `receipts/repomod-check-parser/README.md`

## General rules implemented

- **Unit literal `()`**: the parser now emits a dedicated `NK_UNIT` node
  instead of reusing `NK_NULL`. The checker types `NK_UNIT` as `Unit`
  directly and the two `span_text_is(..., "()")` checker hacks that rewrote
  `()` to `NK_PLACEHOLDER`/`NK_NULL` are gone. Lowering emits
  `OP_CONST_UNIT`; `NK_UNIT` is also accepted as a default parameter type and
  in unit-like expression inference.
- **`Ok()` / `Ok(())` tails**: `expr_unit_like` treats `Ok()` (zero args) and
  `Ok(<unit-like expr>)` (including `()` and unit-like `if`/block
  expressions) as unit completions, so procs whose body ends in `Ok()` or
  `Ok(())` infer `Result[Unit, Error]`. `Ok(())` and `Ok()` themselves still
  type as `Result[Unit, Error]` with or without expected context.
- **`fail (expr)`**: a statement-position `fail` followed by a non-adjacent
  `(` is the fail statement with a parenthesized expression; an adjacent
  `fail(` remains a call expression (`fail` is only a statement keyword).
  The parser no longer treats `fail` as a keyword in expression position, so
  `return fail "x"`, `defer fail x` and `g(fail x)` are rejected the way the
  reference rejects them instead of being silently accepted as fail forms.
- **Guarded `{...}` expressions**: `return`, `yield` and `fail` may take a
  `{`-initial expression (record literal or block expression), so
  `return {record} when (cond)` and `yield {record}` parse like the
  reference. `maybe_guard` attaches to the parsed statement/expression as
  before.

## Inputs and digests

- Dev-store entry identity
  `5e9418e7aad93f581ccfa2e62e9f1ac3c62b936e1dc39af84679fa0d7eeedb1c`
  (HIT, verified by `dev-apps-build`).
- `stage4` 45,679,059 B sha256
  `c3ee21e946aedfb12469d5bb210bc942593ff98e915c6a04df65faba6e66e348`;
  sealed std-store manifest sha256
  `345972e6124c3c35dcfa9df5095890a7af920673349419a5362148a933efc83d`;
  `sysroot.k2` 9,295 B sha256
  `76653b87d6afc0ea716b385377d17257d6b012ccf1c10673d25b5f5ae229786a`.
- Pre-merge candidate (commit `3a5ddd46`): `xsh` 1,879,392 B sha256
  `49d8ad1a4c24b8e392a8fe1cf6be4844963b953830facbe42693ba9c60cae234`;
  `xsht` 2,127,633 B sha256
  `9e9ee0c0063c337c85d7e93cd0312bdc1bbef38255e48ef83f7bbd0aaabb2338`.
- Merged-tree candidate (merge commit `d0b452b6`): `xsh` 1,962,176 B sha256
  `82bccc7fc339830c0206f3c39ecd0c1944387f86c4bde61ce4eb177f975ca691`;
  `xsht` 2,210,433 B sha256
  `576a3ff65f6c39f9a3589c2d06d6cee14e68315eb14c050dcb66338a743c1048`.
- Reference Rust XSH `xsh` 48,232,880 B sha256
  `8e73634a55cc904b7373f4cebe94939064c84646c6436ae6e8dfac010259352c`.
- Pinned Repomod inputs exported offline with `git archive` into `<WT>/.work/tmp`:
  Stuff `3bc0b34cddd332c4b0ceaaaa334e0fff2b743068` tar sha256
  `0edcfdf576c2a78d36c29b2c5449997f54ae106b65ba2ccb2a41d7b1b59d50a5`;
  Buildlib `57aabfcf3b933e810193cf271f84a95f17e5ae0f` tar sha256
  `3318e3f8bbfff0dc153d3b7c443db5d6f0b7eda9058569150d1a91214f6b622e`;
  `xsh/repomod/cli.xsh` 36,169 B sha256
  `34a725990c23b372c76b9eb5dc49ddc87c286b169f39e254138392ddedff0bb4`.

## Commands and gates

Build and gates from `<WT>` (shared cache env, offline):

```sh
export XDG_CACHE_HOME=<CACHE> TRANSFUSION_CACHE=<CACHE> \
  HOME="$PWD/.work/home" TMPDIR="$PWD/.work/tmp" BLOOD_COLOR=never
sh bootstrap/buildlib-tasks build.xsh run apps/build

ENTRY=$(awk '$1 == "dev-store" && $2 == "HIT" { print $3 }' \
  .work/chain/logs/dev-apps-build.log | tail -n 1)
STD_STORE="$PWD/.work/chain/dev-std-store"
(cd .work/chain/apps-ws && env BLOOD_STD_STORE="$STD_STORE" BLOOD_OBJ_CACHE=0 \
  "$ENTRY/stage4" --db "$PWD/.work/tmp/db-check-final" --json check)
(cd .work/chain/apps-ws && env BLOOD_STD_STORE="$STD_STORE" BLOOD_OBJ_CACHE=0 \
  "$ENTRY/stage4" --db "$PWD/.work/tmp/db-test-final2" --json test bxsh)

python3 scripts/oracle.py verify --reference-dir <MAIN>/.work/ref \
  --candidate-dir .work/chain/out \
  --reference-record apps/bxsh/compat/reference/reference-set.json \
  --build-record receipts/oracle/build/reference-build.json \
  --receipt-dir .work/tmp/oracle-gates/s1 --path-receipts-dir .work/tmp/oracle-gates/s1/path \
  --out .work/tmp/oracle-gates/s1.json --sanitize-receipts
python3 scripts/oracle.py verify --selection apps/bxsh/parity/x12a-selection.tsv \
  --reference-dir <MAIN>/.work/ref --candidate-dir .work/chain/out \
  --reference-record receipts/TRF-23/reference-set.json \
  --build-record receipts/oracle/build/reference-build.json \
  --receipt-dir .work/tmp/oracle-gates/x12a --out .work/tmp/oracle-gates/x12a.json \
  --sanitize-receipts
python3 scripts/oracle.py verify --selection apps/bxsh/parity/x10cli-argv-selection.tsv \
  --reference-dir <MAIN>/.work/ref --candidate-dir .work/chain/out \
  --reference-record receipts/TRF-39/argv-reference-set.json \
  --build-record receipts/oracle/build/reference-build.json \
  --receipt-dir .work/tmp/oracle-gates/argv --out .work/tmp/oracle-gates/argv.json \
  --sanitize-receipts
```

Results:

- `dev-apps-build` (merged tree `d0b452b6`): dev-store HIT identity
  `5e9418e7...`, `rc=0`, total 23 s, built `xsh` and `xsht`.
  (Pre-merge `3a5ddd46` build: same HIT, 118 s.)
- stage4 `--json check` (fresh DB, merged tree): `ok: true`, 0 diagnostics.
- stage4 `--json test bxsh` (fresh DB, `BLOOD_OBJ_CACHE=0`, merged tree):
  `executed 123, passed 123, failed 0, skipped 0, refused 0, omitted 0, ok
  true, exit_code 0` (119 existing incl. lower-b + 4 new
  `repomod_check_parser_tests.blood` tests). Pre-merge `3a5ddd46` run was
  116/116.
- S1 oracle (merged tree): `pass: true`, `problems: []`, `warnings: []`, 7/7
  `match`.
- x12a parity selection (merged tree): `pass: true`, `problems: []`, 2/2
  `match`.
- x10cli argv selection (merged tree): `pass: true`, `problems: []`, 12/12
  `match`. Pre-merge `3a5ddd46` first attempt returned 11/12 with one
  `invalid-reference` (`reference-drift`, `reference-setup-error`) on
  `x10cli-argv-dashdash-ab`; retried once: 12/12 `match`.
- Strict protected-340 sweep (`scripts/frontier.py run --candidate
  .work/chain/out/xsht --candidate-xsh .work/chain/out/xsh --source
  <MAIN>/.work/xsh-ref --reference-dir apps/bxsh/compat/reference/native
  --timeout 10 --memory-mb 512 --jobs 4 --baseline
  apps/bxsh/compat/frontier/baseline.json` with 100 `--file` flags derived from
  the baseline protected ids):
  - merged tree `d0b452b6`: strict-v1, 100 files, 1,024 tests in scope,
    `matched 372`, `differ 652`, `refused 0`, `problems []`;
    **`protected 339/340 matched, regressed [`
    `core/tests/test-boot-clock.xsh::test_the_live_boot_clock_is_ahead_of_the_process_monotonic_origin`
    `]`** — the only regression is the known live boot-clock timing flake
    (`assertion failed: boot.ns > stamp.ns`, owned by the time-clocks lane),
    matching the captain's verified pre-merge result.
  - pre-merge `3a5ddd46`: 100 files, 1,024 tests, elapsed 733.13 s,
    `matched 372`, `differ 652`, `refused 0`, `problems []`; `protected
    340/340 matched, regressed []` (flake did not fire).

## Repomod probe before/after

- Recorded D10 rerun baseline (`f0ff3609`, candidate `12d8193f...`, 5 workloads
  in sandbox): exit 2, 1,333 check diagnostics, first
  `check.display-conversion` at `cli.xsh:760:30`.
- Measured on this lane's base `a8074258` (main `.work/chain/out/xsh`, same
  `rule check --rule language-tags --repository laputa-systems/buildlib
  --checkout <buildlib> --tag python` command in the same `sandbox-exec` cell
  and env as `run_repomod.py`): exit 2, **596 diagnostics**, first
  `check.cli-entry` at `cli.xsh:3:1`.
- After this lane on the merged tree `d0b452b6` (candidate `xsh` sha256
  `82bccc7f...`, vs main tip `92ffa2c5` build sha256 `a9a5c742...` measured in
  the same `sandbox-exec` cell/env): both exit 2, first `check.cli-entry` at
  `cli.xsh:3:1`; main tip **596** diagnostics -> merged **581** diagnostics
  (same delta as pre-merge; lower-b's checker changes did not alter the
  `cli.xsh` profile).
  Codes before -> after: `check.display-conversion` 323 -> 323,
  `check.type-mismatch` 167 -> 164, `check.cli-entry` 31 -> 31,
  `check.unknown-field` 25 -> 13, `check.unknown-type` 23 -> 25,
  `check.slice-type` 18 -> 18, `check.unresolved-call` 3 -> 1,
  `check.unknown-method` 3 -> 3, `check.require-target` 2 -> 2,
  `check.unknown-variant` 1 -> 1 (net -15).
- Gap probes (`unit_ok`, `fail_paren`, `return_record_when` sources from
  `receipts/D10/repomod-rerun/gap-probes.json`): reference `xsht check` exit 0
  no diagnostics; candidate `xsht check` now exit 0 no diagnostics on all
  three (before: `unit_ok` failed with `lower.unsupported NK_PLACEHOLDER` on
  `a8074258` and had three `check.type-mismatch` diagnostics on `f0ff3609`;
  `fail_paren` exited 2 with `check.unresolved-call` `fail`; `return_record_when`
  exited 2 with `check.unresolved-call` `when`).
- Reference alignment probes on the final candidate vs reference `xsht`:
  `let bad: Int = ()` both `check.type-mismatch`; `let bad: Result[Int, Error] =
  Ok(())`, `proc p() [error] { Ok(1) }; let bad: Result[Unit, Error] = p()` and
  `proc q() [error] { Ok() }; let bad: Result[Int, Error] = q()` all reject in
  both; `fail ()` both `check.type-mismatch` expected Str found Unit;
  `fail {a: 1}` both `check.type-mismatch` expected Str found Record;
  `return fail ("x")` and `fail("x")` both `check.unresolved-call` `fail`;
  `return fail "x"` and `let x = fail "bad"` reject in both (see gaps).

## Standards gate

`standards select --base a8074258` selected `executable-contracts` (new test
file) and `typed-values` (`checker.blood` content trigger). Read and checked
directly per the delegated-worker path: behavioral guarantees live in
`apps/bxsh/tests/repomod_check_parser_tests.blood` with positive and negative
controls executed by the stage4 `test bxsh` gate; the only touched string
comparison is the existing AST callee-name `Ok` dispatch in `expr_unit_like`,
not a closed-set record field, outcome message or stderr decision. No new
prose-only rule was added; the receipt records commands and measured results.

## Negative controls

- `repomod_check_parser_unit_literal`: `let bad: Int = ()` rejected with
  `check.type-mismatch` expected Int found Unit; `print f"{()}"` rejected with
  `check.display-conversion`; positive literal check/lower passes.
- `repomod_check_parser_ok_unit_tails`: `Result[Int, Error] = Ok(())`,
  `Result[Unit, Error] = p()` where `p() { Ok(1) }`, and
  `Result[Int, Error] = q()` where `q() { Ok() }` all reject with
  `check.type-mismatch`, proving non-unit and unit tails are not conflated;
  positive `Ok()`/`Ok(())` tails check and lower.
- `repomod_check_parser_fail_parenthesized`: adjacent `fail(value)` parses as a
  call (no `NK_FAIL` node) and rejects `check.unresolved-call`; `fail ()`
  rejects expected Str found Unit; `fail {a: 1}` rejects expected Str found
  Record; expression-position `let x = fail "bad"` has no `NK_FAIL` node and
  rejects `check.unresolved-name`; `yield {a: x}` parses.
- `repomod_check_parser_return_record_when`: guarded record return AST has
  `NK_WHEN` -> `NK_RETURN` -> `NK_RECORD`; `return {a: "x"} when x` rejects
  `check.type-mismatch`; `let r = {a: 1} when x` is not accepted end to end
  (rejected at lowering with `lower.unsupported`).
- Every rejection assertion requires a nonempty rendered diagnostic containing
  the expected code/detail; none passes vacuously.

## Gaps and deferred work

- Remaining 581 Repomod `cli.xsh` diagnostics are outside this slice (largest
  families: display conversion 323, type mismatch 164, cli-entry 31,
  unknown-type 25, slice-type 18, unknown-field 13, unknown-method 3,
  require-target 2, unknown-variant 1, unresolved-call 1).
- The diagnostic profile on `a8074258` differs from the recorded `f0ff3609`
  D10 rerun (596 vs 1,333; `check.cli-entry`/`check.unknown-type` present on
  `a8074258`); that difference predates this lane and was measured with the
  main build of `a8074258`.
- `let x = fail "bad"` / `return fail "x"`: reference rejects at
  `parse.expected-terminator`; candidate rejects at `check.unresolved-name`
  because statement terminator strictness is not enforced in this slice.
- Rejecting `let bad: Result[Int, Error] = Ok(())` reports
  `expected Int, found Unit` at the argument span in the candidate while the
  reference reports `expected Result[Int, Error], found Result[Unit, Error]` at
  the `Ok(())` span; rejection aligns, diagnostic shape differs.
- `() == null` is accepted by the candidate but rejected by the reference
  (`expected Unit, found Null`); null-comparison typing is outside this slice.
- Reference `check.redundant-parens` diagnostics for `fail ("literal")` are not
  implemented in the candidate.
- Lowering of `try`/`spawn`/`wait` and the other Repomod families remains
  unsupported; lowering is never reached for the five workloads while check
  still fails.
- The full strict 17,829 sweep was not run (only the 100-file/340-protected
  strict scope). Linux/musl/ELF qualification is deferred and unrun.
