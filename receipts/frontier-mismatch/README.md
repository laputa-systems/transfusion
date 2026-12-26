# Frontier mismatch lane — refused/check.type-mismatch + display-conversion

Ticket: TRF-23-strict frontier lane (frontier-mismatch). Scope: **macOS arm64 only**
(`aarch64-apple-darwin`). Linux, musl and ELF are unrun and unqualified. Production
XSH is unchanged; the only reference binaries used are the pinned native Rust XSH
builds under `<MAIN>/.work/ref`. No BPOZ source or harness file was copied.

## Inputs

| Input | Value |
| --- | --- |
| Branch / merge | `lane/frontier-mismatch`; base `origin/main` `41319c2`; merged `origin/main` `4406da8e` at `dd39f103`, `origin/main` `cbe2fa20` at `a926e24b`, comment cleanup commit `c4f769e8`, then `origin/main` `93e50957` (PR #43 frontier-names + 610 protected ratchet) at `f0d1214a`; protected-outcome repair commit `97ce407d` |
| Verified dev-store entry | identity `6b2ddd248b46432b8963289ab38ba552fe9b0e332ca375b7b29b043523e1a7b5`, HIT (new toolchain pin) |
| `stage4` compiler | 45,679,059 B, SHA-256 `c3ee21e946aedfb12469d5bb210bc942593ff98e915c6a04df65faba6e66e348` |
| Sealed std-store manifest | SHA-256 `345972e6124c3c35dcfa9df5095890a7af920673349419a5362148a933efc83d`; `sysroot.k2` 9,295 B SHA-256 `76653b87d6afc0ea716b385377d17257d6b012ccf1c10673d25b5f5ae229786a` |
| Candidate `xsh` (`97ce407d`, final) | 1,332,544 B, SHA-256 `a39059c8171ab7cfce7b3526029a6c569cc3cc99c567279259904a8a97f9e363` |
| Candidate `xsht` (`97ce407d`) | 1,580,705 B, SHA-256 `752cb0338ed340f8333f290909c6431af34cd0df3c63beaaf0dbc7f89f30b87b` |
| Host | macOS arm64 (Darwin), dev build |

All commands ran from `<WT>` with the shared offline cache:

```sh
export XDG_CACHE_HOME=<MAIN>/.work/cache
export TRANSFUSION_CACHE=<MAIN>/.work/cache
export HOME="$PWD/.work/home" TMPDIR="$PWD/.work/tmp" BLOOD_COLOR=never
sh scripts/bootstrap-chain.sh dev-apps-build
```

`dev-store HIT` was observed for identity `6b2ddd24…`; the follow-up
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
frontier-check2 #47 and frontier-eval #48); this lane's requested base is
`93e50957` and that newer main is not merged here.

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

Results on the merged build (HEAD `97ce407d`, Blood v0.0.22 compiler pin,
dev-store HIT identity `6b2ddd24…`):

- stage4 check: `ok: true`, 0 diagnostics (package set `bxsh`, `bxsht`, `bytes`,
  `collections`, `formats`, `fsroot`, `hash`, `numeric`, `proc`, `time`, `unicode`).
- stage4 test bxsh (uncached, fresh DB, `BLOOD_OBJ_CACHE=0`): `picked 80,
  executed 80, cached 0, passed 80, failed 0, skipped 0, refused 0, omitted 0`
  (67 tests from main including PR #42 frontier-types and PR #43
  frontier-names, plus the 13 new seeded tests in
  `frontier_mismatch_tests.blood`).
- S1 oracle (`--sanitize-receipts`): `pass: true`, `problems: []`,
  `warnings: []`, all 7 cases `match` (final build `97ce407d`; earlier attempts
  during the lane hit a transient `ProcessLookupError` setup error in the
  oracle harness and passed on retry).
- x12a parity selection (`apps/bxsh/parity/x12a-selection.tsv`, reference record
  `receipts/TRF-23/reference-set.json`): `pass: true`, `problems: []`, 2/2
  `match`.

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
- `pure bad(p: Path) -> Bool { p.exists() }`
- `pure f(m: Map[Str, Int]) -> Int { m.get("a") }` (Result not Int)
- `let m: Map[Int, Str] = {["bad"]: "a"}` (wrong computed key)
- `run.capture --bytes` `stdout` used as `Str`
- `Bytes` as a `run` argv scalar
- `Status.shell_code()?` used as `Bool`
- `let v: Any = 1; f"{v}"` (dynamic Any display still refused)

## Frontier result

Before on the merged main base `93e50957` (`apps/bxsh/compat/frontier/frontier.tsv.gz`,
368 affected files, 7,287 rows in those files): `refused/check.type-mismatch`
5,246 (245 files), `refused/check.display-conversion` 2,041 (123 files).
(The earlier lane baseline on main `48edd20` was 1,681 / 1,046.)

After on `97ce407d`, full sweep (`.work/frontier/mismatch-full`,
`--baseline apps/bxsh/compat/frontier/baseline.json`, 17,829 rows, elapsed
3,144.8 s, `problems: []`): `matched 940` (791 passed + 148 failed + 1 timed
out), `refused 6,828`, `differ 10,061`; **protected 610/610 matched,
`regressed []`** (also 610/610 on the 199-file protected check, elapsed
218.9 s).

Target buckets after the full sweep:

| bucket | before rows / files | after rows / files | delta |
| --- | ---: | ---: | ---: |
| `refused/check.type-mismatch` | 5,246 / 245 | 1,138 / 59 | -4,108 (-78.3%) |
| `refused/check.display-conversion` | 2,041 / 123 | 364 / 21 | -1,677 (-82.2%) |
| combined (368 baseline-affected files) | 7,287 | 1,502 | -5,785 (-79.4%) |

Within the same 368 affected files after the sweep: `match` 166,
`outcome/passed-to-failed` 3,098, `refused/check.unknown-method` 1,175,
`refused/check.type-mismatch` 987, `outcome/skipped-to-failed` 312,
`refused/verify.invalid-ir` 304, `refused/check.unknown-field` 289,
`refused/check.display-conversion` 253; remaining rows moved to other causes
shown by the full run (e.g. `refused/check.unknown-module-api` 1,223,
`refused/check.unknown-variant` 608, `refused/check.for-source` 165,
`refused/check.slice-type` 62, `refused/check.effect-violation` 6).

## Files changed

- `apps/bxsh/src/checker.blood` — mismatch/display typing, facts, patterns,
  constructor/return inference, protected-outcome repair (`97ce407d`).
- `apps/bxsh/src/core.blood` — `TY_INFER`, span helpers, diagnostic truncation,
  `fn_ret_missing`, `rec_phantom`, `fn_iter_mask`.
- `apps/bxsh/tests/frontier_mismatch_tests.blood` — 13 seeded tests/negatives.
- `receipts/frontier-mismatch/README.md` — this sanitized receipt.

## Gaps / deferred (honest)

- This lane adds pragmatic protected-outcome checks rather than a full generic
  inference solver: effect bounds track the `time` module and indirect callable
  `io`, closure/stage parameters are not monomorphized, computed map-comprehension
  keys are skipped when the old lowerer lacks comprehension support, and several
  negative-inference cases are rejected by conservative parameter/completion rules.
  These gaps are recorded for later inference/evaluation lanes.
- Full 17,829-test sweep result is reported under Frontier result; protected
  id coverage is 610/610 across all 199 protected files.
- `Union[...]`/union type narrowing is not modeled; files relying on union member
  subtraction (`union-types.xsh`, `linux_confined.xsh`, `verifier-corpus-witnesses.xsh`)
  still refuse in this bucket or move to another cause.
- Checker-side workarounds compensate for parser/lower limitations that are outside
  this lane's owned files: `()` parses as `NK_NULL` and is normalized via source
  span to `NK_PLACEHOLDER`/Unit; `for index, item` parser field order is normalized
  in the AST for lowering's idempotent consumption. The canonical fixes belong in
  `parser.blood`/`lower.blood`.
- Lowering still lacks index/dot assignment targets and record field extraction in
  `bind_pattern`; the checker now types them, so these tests can execute/differ
  rather than refuse, and are left for the lowering/eval lane.
- Optional chaining `?.` is parsed as an unwrap followed by `.`, so `Option[Result]`
  layering is approximated; some path/optional tests may still mismatch.
- `Stream[...]` return types are approximated as `List[...]` where iteration is
  required; map comprehensions (`{k: v for ...}`), `$name=value` env command words
  with list values, and the `fail` keyword-variable parser conflict (`test-numfmt`)
  remain unsupported.
- Nested-loop `break`/`continue` validity issues surfaced as `verify.invalid-ir` in
  three files whose checker refusals were removed (`test-stat`, `context-scopes`,
  `generic-proc-statement-bodies`); the IR verifier rejects jump target 0 and the
  lowering fix is outside this lane.
