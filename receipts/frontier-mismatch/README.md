# Frontier mismatch lane — refused/check.type-mismatch + display-conversion

Ticket: TRF-23-strict frontier lane (frontier-mismatch). Scope: **macOS arm64 only**
(`aarch64-apple-darwin`). Linux, musl and ELF are unrun and unqualified. Production
XSH is unchanged; the only reference binaries used are the pinned native Rust XSH
builds under `<MAIN>/.work/ref`. No BPOZ source or harness file was copied.

## Inputs

| Input | Value |
| --- | --- |
| Branch / merge | `lane/frontier-mismatch`; base `origin/main` `41319c2`; merged `origin/main` `4406da8e` at `dd39f103`, `origin/main` `cbe2fa20` at `a926e24b`, comment cleanup commit `c4f769e8`, `origin/main` `93e50957` at `f0d1214a`, protected-outcome repair `97ce407d`, `origin/main` `1d51c132` (PRs #47-#52) at `38c12e13`, merged-tree repair `f9a17d5b`, then `origin/main` `f0ff3609` (PR #53 repomod-runtime + strict 340 baseline) at `035134a2` |
| Verified dev-store entry | identity `5e9418e7aad93f581ccfa2e62e9f1ac3c62b936e1dc39af84679fa0d7eeedb1c`, HIT (Blood v0.0.22 pin; prior lane build used identity `6b2ddd24…`) |
| `stage4` compiler | 45,679,059 B, SHA-256 `c3ee21e946aedfb12469d5bb210bc942593ff98e915c6a04df65faba6e66e348` |
| Sealed std-store manifest | SHA-256 `345972e6124c3c35dcfa9df5095890a7af920673349419a5362148a933efc83d`; `sysroot.k2` 9,295 B SHA-256 `76653b87d6afc0ea716b385377d17257d6b012ccf1c10673d25b5f5ae229786a` |
| Candidate `xsh` (`035134a2`, final) | 1,879,408 B, SHA-256 `5555a2c74f5270d77ffaeb47c0dfc4a30ad217ee4aa141eed75ea95364c36dbe` |
| Candidate `xsht` (`035134a2`) | 2,127,633 B, SHA-256 `c7a4e84cc63e1b0798919d2662494473068f1c7435acc8c080a8887e40e13dd9` |
| Host | macOS arm64 (Darwin), dev build |

All commands ran from `<WT>` with the shared offline cache:

```sh
export XDG_CACHE_HOME=<MAIN>/.work/cache
export TRANSFUSION_CACHE=<MAIN>/.work/cache
export HOME="$PWD/.work/home" TMPDIR="$PWD/.work/tmp" BLOOD_COLOR=never
sh scripts/bootstrap-chain.sh dev-apps-build
```

`dev-store HIT` was observed for identity `5e9418e7…`; the follow-up
`bootstrap-macho.sh` note (`cached runtime missing`) is the known environment note
and does not affect the verified binaries.

## Merge with `origin/main` `93e50957` (`f0d1214a`)

`origin/main` `93e50957` carries PR #41's Blood v0.0.22 promotion, PR #42
(frontier-types), PR #43 (frontier-names) and the protected ratchet from 486
to 610. The merge conflicted only in `apps/bxsh/src/checker.blood`: the
`Checker` field list and `checker_new()` (both sets of fields kept), record
pattern typing (main's per-field record types plus this lane's `PATFIELD`
typing and `TY_INFER` fallback), `assign_stmt` (this lane's `assign_lhs_target`
with main's unknown-field/`Any` diagnostics and compound-assignment rules),
`while` loop depth tracking (main's `loop_depth` plus this lane's narrowing
facts), `scope_expr` (main's `without_depth` plus this lane's result typing),
`NK_TRY`/`NK_SPAWN`/`NK_WAIT` precision (this lane's split cases), and
`record_lit_expr` (main's comprehension clauses/static labels/field-order
fixes plus this lane's computed-key map inference). `core.blood` auto-merged
with both lanes' additions.

An uncommitted working-tree diff left by the earlier lane worker was inspected
and dropped: its `record_phantom_param`/`record_ctor_expr` rule rejects every
constructor call to a generic record with an unused parameter even when the
expected type anchors it, which would regress the protected reference test
`tests/xsh/generic-constructors.xsh::test_generic_constructor_context_anchors_null_empty_and_unused_parameters`
(`let marker: Marker[Int] = Marker(name: "anchored")`). The remaining
speculative inference changes in that diff were not verified independently.

`origin/main` later advanced concurrently to `4478606c` (PRs #44-#48, including
frontier-check2 #47 and frontier-eval #48); that merge predates the final
`1d51c132` merge below.

## Merge with `origin/main` `1d51c132` (`38c12e13`) and merged-tree repair (`f9a17d5b`)

`origin/main` `1d51c132` carries PRs #47 (frontier-check2: nested narrowing,
membership/slice/iteration/pipeline), #48 (frontier-eval: evaluator/IR/stdlib
dispatch), #49 (repomod-cli), #50 (strict failure judge), #51
(frontier-methods: `std_method_lookup`, `std_module_has_runtime`,
`CK_CALL_MODULE`/`CK_CALL_METHOD_NATIVE`) and #52 (frontier-failclosed:
fail-closed lowering, test/assert semantics). Only `apps/bxsh/src/checker.blood`
conflicted (47 conflict blocks); `core.blood`, `lower.blood`, `evaluator.blood`,
`ir.blood`, `parser.blood`, `main.blood` and `x12a_std.blood` auto-merged.
`lower.blood` was not edited by this lane.

Resolution:

- kept main's checker work: `narrow_slot`/`narrow_ty`/`narrow_condition` and
  receiver narrowing in `dot_expr`, `iter_item_ty`, record-constructor
  unknown-field checks, CLI entry typing (`FN_CLI`), `std_method_lookup`,
  `std_module_has_runtime`, `std_method_arg_type`, `std_module_arg_type` and
  `CK_CALL_MODULE`/`CK_CALL_METHOD_NATIVE` tagging;
- integrated this lane's mismatch/display typing (facts and `active_fact`,
  `infer_one_fn`, effect bounds, expected-context phantom generic constructors,
  `record_lit_expr` computed-key/map inference and `for` index pattern order),
  keeping main's `record_ctor_expr` unknown-field branch with `ty_ctx_ok`;
- merged overlapping stdlib tables: main's `Int`/`Float` `format`/`format_number`
  returns `Str`, `Float.floor`/`ceil`/`round` returns `Result[Int, Error]`,
  `Path.exists`/`is_file`/etc. return `Bool`, `Map.get`/`Record.get` return
  `Option` to match the evaluator's `OP_MAP_GET` runtime value (main's
  `method_call`/`std_method_result` behavior), `env.get` uses main's
  `CK_CALL_MODULE` and `Result[Str, Error]`; this lane's extra
  bytes/unix/process/system/hash/module rows are kept;
- spread record arguments are typed per field against the parameter type, while
  non-record spreads are pre-typed before the variadic list check;
- `f9a17d5b` restores main's strict matched outcomes that the lane's stricter
  inference had rejected: block/lambda parameters use `ty_any` (fallback-block
  handlers), anonymous record literals avoid duplicate fields and stay
  compatible with inferred contexts, unannotated index arguments are not
  rejected when the element type is still open, and the unanchored-callable
  diagnostic uses `check.type-mismatch` (matching the reference test's expected
  code). The seeded negative control `pure bad(p: Path) -> Bool { p.exists() }`
  became `-> Str` because main #51 types `Path.exists()` as `Bool`; the
  rejection contract is preserved with the `Str` return.

`origin/main` advanced concurrently to `5d8e47a6` (strict re-anchor of the
protected baseline to 340, runs 15-16) after this merge; this lane stays based
on the requested `1d51c132` and reports raw strict first-cause counts rather than
the stale 610 protected baseline.

## Merge with `origin/main` `f0ff3609` (`035134a2`)

`origin/main` `f0ff3609` carries PR #53 (repomod-runtime: host/std runtime,
cli main dispatch, copied-storage requirement inference) and the strict 340
baseline re-anchor (`5d8e47a6`). Only `apps/bxsh/src/checker.blood` conflicted
(11 conflict blocks); `evaluator.blood`, `lower.blood`, `x12a_std.blood`,
`repomod_runtime_tests.blood`, the `frontier_methods_tests` change
(`process.which("sh")?.is_file() ?? false`), and the `ownership_tests`
message update auto-merged.

Resolution:

- kept main's repomod-runtime stdlib and host surfaces: `FsEntry` for
  `fs.children`, `regex.compile`, `codec`/`toml` module results and runtime
  flags, method-call `Set` `XM_SET_*` dispatch and Path `relative_to`/
  `strip_prefix`/`ext`/`ext_or`/`glob`; kept the copied-storage requirement
  helpers (`copied_storage_walk`, `storage_req_ok`, `check_arg_for_param`);
- merged overlap with lane's tables: `is_displayable_type` accepts both
  `TY_OPTION` (main) and `TY_INFER` (lane); `std_method_result` returns
  `Result[Bool, Error]` for `Path` predicates (`exists`/`is_dir`/`is_file`/
  `is_symlink`/`executable`) and `Bool` for `RelPath`/other receivers;
  `Status` `exit_code`/`signal_number`/`shell_code` return
  `Result[Int, Error]` while `exited`/`signaled`/`exited_with` stay `Bool`;
  `std_module_result` uses the lane table plus main's `fs.children` and
  `regex.compile`; `record_lit_expr` includes main's comprehension clause
  typing ahead of the lane computed-key map branch; `let` keeps the lane's
  `ty_ctx_ok` acceptance;
- `check_arg_for_param` returns the checked argument type and applies the
  copied-storage requirements to both `TY_ANY` and lane's `TY_INFER` unannotated
  parameters (accepting `TY_INFER` params as untyped candidates in
  `copied_storage_reqs`/`copied_storage_walk`/`storage_req_expr_type`); the
  lane's assignment guard that rejected a concrete value assigned to a
  `TY_INFER` local was relaxed so the protected
  `test_guarded_copied_storage_rejects_an_incompatible_replacement` and main's
  `repomod_runtime_copied_storage_requirement` both pass (mismatch is reported
  at the call site);
- kept lane's mismatch/display typing (`check_arg_type` refinement and
  `NK_INDEX` guard, `arg_tys`, source/display tables) and main's test changes.

## Protected-outcome repair (`97ce407d`)

After the merge, the full sweep found 47 protected regressions: the lane's
relaxed inference accepted invalid programs that reference tests expect the
checker to reject (and a few runtime lowerings regressed). `97ce407d` repairs
them without dropping the mismatch/display gains:

- generic return substitution for single unannotated parameters, direct-parameter
  refinement from typed call arguments, and default-literal parameter typing;
- primitive named-type resolution in `is` patterns and `Null` as `Option[infer]`;
- expected-context phantom generic constructor detection (text-compared type
  parameters; explicitly anchored constructions remain valid) and untyped-let
  phantom rejection;
- fact-preserving AST declared types, defer fact invalidation, and nested
  inferred-type/assignment guards;
- operator/membership/fixed `?`/effect-bound checks limited to concrete contexts
  (time-effect propagation, indirect callable io, mixed proc completion rejection,
  iterated-parameter iterable validation, computed-key map literals, formatter
  comprehension compatibility);
- bytes/RegexMatch/unix signature corrections and local-inference depth / empty
  collection checks.

## Gates

```sh
ENTRY=$(awk '$1 == "dev-store" && $2 == "HIT" { print $3 }' .work/chain/logs/dev-apps-build.log | tail -n 1)
STD_STORE="$PWD/.work/chain/dev-std-store"
DB="$PWD/.work/chain/db-libs-check"
(cd .work/chain/apps-ws && env BLOOD_STD_STORE="$STD_STORE" BLOOD_OBJ_CACHE=0 \
  "$ENTRY/stage4" --db "$DB" --json check)
(cd .work/chain/apps-ws && env BLOOD_STD_STORE="$STD_STORE" BLOOD_OBJ_CACHE=0 \
  "$ENTRY/stage4" --db "$DB" --json test bxsh)
python3 scripts/oracle.py verify --reference-dir <MAIN>/.work/ref \
  --candidate-dir .work/chain/out --reference-record apps/bxsh/compat/reference/reference-set.json \
  --build-record receipts/oracle/build/reference-build.json --receipt-dir .work/tmp/s1-verify \
  --path-receipts-dir .work/tmp/s1-verify/path --out .work/tmp/s1-verify.json --sanitize-receipts
```

Results on the merged build (HEAD `035134a2`, dev-store HIT identity `5e9418e7…`):

- stage4 check: `ok: true`, 0 diagnostics.
- stage4 test bxsh (uncached, fresh DB, `BLOOD_OBJ_CACHE=0`): `picked 112,
  executed 112, cached 0, passed 112, failed 0, skipped 0, refused 0, omitted 0`
  (99 tests from main including repomod-runtime and the 13 new seeded tests in
  `frontier_mismatch_tests.blood`).
- S1 oracle (`--sanitize-receipts`): `pass: true`, `problems: []`,
  `warnings: []`, all 7 cases `match`.
- x12a parity selection (`apps/bxsh/parity/x12a-selection.tsv`, reference record
  `receipts/TRF-23/reference-set.json`): `pass: true`, `problems: []`, 2/2
  `match`.
- x10cli argv selection (`apps/bxsh/parity/x10cli-argv-selection.tsv`, reference
  record `receipts/TRF-39/argv-reference-set.json`): `pass: true`,
  `problems: []`, 12/12 `match`.

Prior builds: `f9a17d5b` (main `1d51c132` base, identity `5e9418e7…`) recorded
stage4 test bxsh 104/104 (91 main + 13 lane), S1 7/7, x12a 2/2, argv 12/12 and
strict matched 383 (340/340 main matches kept); `97ce407d` (main `93e50957` base,
identity `6b2ddd24…`) recorded stage4 test bxsh 80/80, S1 7/7 and x12a 2/2.

Strict protected sweep on the merged `035134a2` tree (100 sorted unique files
derived from the strict 340 baseline ids, 1,024 tests in scope, strict judge,
`.work/frontier/m53-protected`, `--baseline apps/bxsh/compat/frontier/baseline.json`,
`--timeout 10 --memory-mb 512 --jobs 4`, elapsed 459.1 s, `problems: []`):
`matched 371` (all passed), `refused 0`, `differ 653`; **protected 340/340
matched, `regressed []`**. The known `test-boot-clock` live-clock timing flake
did not fire on this run (no retry needed).

## Seeded tests and negative controls

Added `apps/bxsh/tests/frontier_mismatch_tests.blood` (13 tests). Positive seeded
contracts cover: `()` Unit literal in `Ok(())` and proc returns; `assert/if/guard`
Option non-null narrowing plus guarded-return facts; `Result[Bool]` and `Status`
control positions; `guard let` unwrapping and narrowing the subject plus record
destructuring; immutable Bool alias facts and `and`/`or` fact propagation across
branches and `assert`; record destructuring in `for` loops and `for index, item`
order; computed-key map literals and `Map.get -> Result[T, E]`; `T`→`T?`, `Ok`/record
constructor coercion; string concatenation with parenthesized `if` expressions;
`Path`/`RelPath` method and field typing (`name`, `parent`, `display`, `readlink`,
`Path` string-literal coercion, Path-key map literals); `Status.shell_code()`,
`run.capture --bytes` record shape and argv scalar acceptance; generic untyped
parameter display, scope/with result typing, pure/proc return inference and
`TestScriptOutput` structural record match.

Explicit negative controls assert real mismatches stay rejected and carry the
expected diagnostic code (`check.type-mismatch` or `check.display-conversion`):

- `let x: Int = "s"`, `let bad: Int? = "s"`, `pure f(s: Str) -> Int { s }`
- `assert ok()` with `Result[Bool]` (assert is not a control position)
- `pure bad(p: Path) -> Str { p.exists() }` (main #51 types `Path.exists()` as `Bool`)
- `pure f(m: Map[Str, Int]) -> Int { m.get("a") }` (Result not Int)
- `let m: Map[Int, Str] = {["bad"]: "a"}` (wrong computed key)
- `run.capture --bytes` `stdout` used as `Str`
- `Bytes` as a `run` argv scalar
- `Status.shell_code()?` used as `Bool`
- `let v: Any = 1; f"{v}"` (dynamic Any display still refused)

## Frontier result

Previous merge (main `93e50957`, HEAD `97ce407d`, protected baseline 610) is kept
for history: full sweep `.work/frontier/mismatch-full` matched 940, refused 6,828,
differ 10,061, protected 610/610; type-mismatch 5,246→1,138 and
display-conversion 2,041→364. That baseline was the pre-strict-judge set and is
superseded by main's strict re-anchor.

Strict protected check on main `f0ff3609` + this lane (HEAD `035134a2`):
100-file scope from the strict baseline, 1,024 tests, `protected 340/340
matched, regressed []` (see Gates). No full 17,829-test sweep was rerun for
this merge; the last full strict sweep was on `f9a17d5b` below.

Strict result on main `1d51c132` + this lane (HEAD `f9a17d5b`): one full sweep
without `--baseline` into `.work/frontier/mismatch-full2`
(`--timeout 10 --memory-mb 512 --jobs 8`, 1,235 files / 17,829 tests, elapsed
1,094.5 s, `problems: []`). No protected-baseline check is reported because
main strictly re-anchored the baseline to 340 (commit `5d8e47a6`, runs 15-16)
while this lane was in flight.

| metric | main `1d51c132` strict runs 15-16 | merged `f9a17d5b` sweep | delta |
| --- | ---: | ---: | ---: |
| strict matched (all `passed` on both) | 340 | 383 | +43 |
| `refused/check.type-mismatch` | 7,833 | 2,141 (122 files) | -5,692 (-72.7%) |
| `refused/check.display-conversion` | 2,140 | 1,001 (59 files) | -1,139 (-53.2%) |
| `refused/lower.unsupported` | 5,498 | 9,778 (648 files) | +4,280 |
| `outcome/passed-to-failed` | 1,686 | 1,817 (297 files) | +131 |

Match identity against main's strict baseline: **340/340 kept, 0 lost, 43 new**
(383 total, every one genuinely `passed`; refused 15,624, differ 1,822).
Main's strict runs 15-16 used candidate `xsht`
`e20477615333fc1b9758a1741adb3a39c076bcdae6ff83d4143dfd36b37a0484`
(1,763,441 B); the captain's ~311 figure was an earlier in-flight estimate.

Full first-cause distribution (`f9a17d5b`):

| first cause | rows | main `1d51c132` rows | delta |
| --- | ---: | ---: | ---: |
| `refused/lower.unsupported` | 9,778 | 5,498 | +4,280 |
| `refused/check.type-mismatch` | 2,141 | 7,833 | -5,692 |
| `outcome/passed-to-failed` | 1,817 | 1,686 | +131 |
| `refused/check.unknown-method` | 1,453 | 0 | +1,453 |
| `refused/check.display-conversion` | 1,001 | 2,140 | -1,139 |
| `refused/check.unknown-field` | 390 | 9 | +381 |
| `match` | 383 | 340 | +43 |
| `refused/check.unresolved-name` | 269 | 77 | +192 |
| `refused/check.unresolved-call` | 185 | 145 | +40 |
| `refused/check.slice-type` | 183 | 27 | +156 |
| `refused/check.unknown-type` | 179 | 46 | +133 |
| `refused/check.require-target` | 17 | 0 | +17 |
| `refused/check.named-arg` | 14 | 14 | 0 |
| `refused/check.effect-violation` | 6 | 0 | +6 |
| `refused/check.unknown-variant` | 6 | 0 | +6 |
| `error/memory-limit` | 3 | 3 | 0 |
| `outcome/skipped-to-failed` | 2 | 2 | 0 |
| `refused/check.bare-print-ident` | 2 | 0 | +2 |

The mismatch/display reductions are real check-side gains, but many of those
rows move to `refused/lower.unsupported` (fail-closed lowering now reports
unsupported constructs instead of silently passing) or to other checker codes
rather than to `match`; strict matched rises +43 while `lower.unsupported`
rises +4,280. Higher `unknown-method`/`unknown-field`/`unknown-type` rows
surface because main #50/#51/#52 strictness no longer hides them behind an
earlier type-mismatch refusal.

## Files changed

- `apps/bxsh/src/checker.blood` — mismatch/display typing, facts, patterns,
  constructor/return inference (`97ce407d`), merge with main #47-#52 and
  strict-match repairs (`38c12e13`, `f9a17d5b`), merge with main #53
  repomod-runtime (`035134a2`).
- `apps/bxsh/src/core.blood` — `TY_INFER`, span helpers, diagnostic truncation,
  `fn_ret_missing`, `rec_phantom`, `fn_iter_mask` (auto-merged with main).
- `apps/bxsh/tests/frontier_mismatch_tests.blood` — 13 seeded tests/negatives.
- `receipts/frontier-mismatch/README.md` — this sanitized receipt.

## Gaps / deferred (honest)

- Merged `f0ff3609` (PR #53 repomod-runtime and strict 340 baseline): checked
  gates and the 100-file strict-340 protected sweep (`340/340`, no regressions);
  full 17,829-test sweep was not rerun for this merge.

- Old-main-only gaps now covered by merged main: frontier-check2 (#47)
  membership/slice/iteration/pipeline checks, frontier-eval (#48)
  evaluator/IR/stdlib dispatch, repomod-cli (#49), strict failure judge (#50),
  frontier-methods (#51) standard methods/variants/module APIs, and
  frontier-failclosed (#52) fail-closed lowering plus test/assert semantics.
- This lane still adds pragmatic protected-outcome checks rather than a full
  generic inference solver: effect bounds track the `time` module and indirect
  callable `io`, closure/stage parameters are not monomorphized, and several
  negative-inference cases are rejected by conservative parameter/completion
  rules. These gaps are recorded for later inference/evaluation lanes.
- Strict sweep on `f9a17d5b`: matched 383 (340/340 main strict matches kept, 0
  lost, 43 new); type-mismatch 2,141 and display-conversion 1,001 remain; many
  former mismatch rows are `refused/lower.unsupported` (9,778) rather than
  matches, and `outcome/passed-to-failed` rose to 1,817 from 1,686.
- `Union[...]`/union type narrowing is not modeled; files relying on union member
  subtraction (`union-types.xsh`, `linux_confined.xsh`, `verifier-corpus-witnesses.xsh`)
  still refuse in this bucket or move to another cause.
- Checker-side workarounds compensate for parser/lower limitations outside this
  lane's owned files: `()` parses as `NK_NULL` and is normalized via source span
  to `NK_PLACEHOLDER`/Unit; `for index, item` parser field order is normalized
  in the AST for lowering's idempotent consumption. The canonical fixes belong in
  `parser.blood`/`lower.blood`.
- Lowering in this lane does not add new assignment targets or record field
  extraction; main #52 now fails closed (`lower.unsupported`) on unsupported
  constructs instead of passing silently, leaving them as `refused/lower.unsupported`.
- Optional chaining `?.` is parsed as an unwrap followed by `.`, so `Option[Result]`
  layering is approximated; some path/optional tests may still mismatch.
- `Stream[...]` return types are approximated as `List[...]` where required;
  `$name=value` env command words with list values and the `fail`
  keyword-variable parser conflict (`test-numfmt`) remain unsupported.
