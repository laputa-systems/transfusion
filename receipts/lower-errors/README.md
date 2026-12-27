# Lowering gaps behind the top `lower.unsupported` rows (lower-errors)

Scope: **macOS arm64 (`aarch64-apple-darwin`) only**; Linux, musl and ELF are
deferred/unqualified. Production XSH and the frozen reference source
`<MAIN>/.work/xsh-ref` (pinned target `6aa5a740ab1fb218bad6ec161c96edbfda9d99c8`)
were not modified. No BPOZ source or harness was copied. `<WT>` is this lane
worktree, `<MAIN>` the main checkout, `<CACHE>` the shared cache.

## Inputs

| Input | Value |
| --- | --- |
| Base main (lane start) | `3883038d8e903b4b67c9e1bcddd61e762639229a` |
| Merged main | `origin/main` unchanged at `3883038d` (fetched `2026-12-27T15:28:30Z`) |
| Before binaries | `<MAIN>/.work/chain/out` built from the base tree: `xsh` 3,948,992 B SHA-256 `edf21217ab45cd57b34638cf80f86f91609f1790036f90d527aea69779b2b19f`; `xsht` 4,610,897 B SHA-256 `c998f7fc5a29eba28e03f5652d15e7b82a1fddeafdc60842f97becbe3ed5fd11` |
| Compiler identity | `5e9418e7aad93f581ccfa2e62e9f1ac3c62b936e1dc39af84679fa0d7eeedb1c` (`dev-store HIT`) |
| Shared dev-store entry | `<CACHE>/devbuild/entries/5e9418e7aad93f581ccfa2e62e9f1ac3c62b936e1dc39af84679fa0d7eeedb1c` |
| `stage4` SHA-256 | `c3ee21e946aedfb12469d5bb210bc942593ff98e915c6a04df65faba6e66e348` |
| `manifest.tsv` SHA-256 | `7236e6d11d820ddc56d0ebd86547eae91bc05d21c0ad98357b74f7904e019274` |
| Final candidate binaries (lane `07017eab`) | `xsh` 3,982,256 B SHA-256 `bf8903d74c031872ec0648ee10ee396cb583091dbab89a49539febaeab814bf3`; `xsht` 4,627,521 B SHA-256 `44b08967a68e7b55ab97e146b8b082247122812169bacc01f90ba8c12b731747` |
| Host | Darwin 27.3.0 arm64 (macOS 27.3, build 26C62) |
| Frontier baseline | `<MAIN>/apps/bxsh/compat/frontier/baseline.json` (strict-v2, **5,992** protected ids, SHA-256 `dbd405f7a6e79d4997cdaf770bdfde7a9058b774e4c5e1fe57fb91dfe672e09c`) |

Build recipe from `<WT>` (shared cache, offline):

```sh
export XDG_CACHE_HOME=<MAIN>/.work/cache
export HOME="$PWD/.work/home" TMPDIR="$PWD/.work/tmp" BLOOD_COLOR=never
sh bootstrap/buildlib-tasks build.xsh run apps/build
```

## Problem measurement

Run-21 frontier `<MAIN>/.work/frontier/main-d74-run-b/frontier.tsv` rows behind
`lower.unsupported` / applet stderr: `??` error-handler block on inferred
operand 230, `reduce-by` options 91, `write` one text argument 42, `break`
outside lowered loop 41, ctx/env scopes 21, spread record argument 16,
`NK_SPREAD` expression 12, `NK_GLOB` expression 11, unresolved call target 7,
keyed stage callable 1, compound assignment inferred 1.

The 41 `break` rows are stale against the base tree: the base candidate already
checks `tests/xsh/resource-ownership.xsh` and `tests/xsh/spec/guard_control.xsh`
cleanly and the targeted sweep below reports refused 0 for both before and
after (5 and 11 matched respectively). No break-specific lowering change was
needed in this lane.

## Reproducers and probes

- `?? { ... }` on inferred/Any operand: `core/sort.xsh` (`csv.decode(...) ?? { |_| return null }`, `regex.compile(...) ?? ...`, `min()/max()`).
  Probes: `pure f(x) { x ?? { |e| 0 } }` → `f(Ok(5)) == 5`, `f(Err("bad")) == 0`;
  `pure g(x) { x ?? { |e| e } }` → `g(Err("kept")) == "kept"`; typed
  `Result[Int, Str]` handler and Option value fallback unchanged.
- `reduce-by` options: `tests/xsh/stdlib/streams.xsh:1003` (`reduce-by(sum: true, jobs: 8)`);
  probe serial vs `jobs: 8` map equality for `[1, 2, 3, 4]` → total 10.
- `write` forms: `tests/xsh/stdlib/fs_write_mode.xsh`, `dev/tests/test-consolidation-harness.xsh`;
  probe `f.write("one", 0o600)`, `f.write(b"two", mode: 0o640)`,
  `f.write(data: "three")`, `f.write("lost", mode: 0o10000)` → `fs-chmod` error,
  contents preserved, mode bits 0o600→0o640→0o640.
- `ctx` scope: `tests/xsh/error-context-blocks.xsh:2`, `tests/xsh/spec/ordinary_scopes.xsh:27`;
  probe `retry [] { ctx "outer" { ctx "inner" { original? } } }` →
  `base (ctx: inner) (ctx: outer)`; tail `ctx "stored" { error.fail("stored") }`
  keeps `stored`; `ctx "compute" { 42 } == 42`; defer runs before return.
- `g"..."` glob literal: `tests/xsh/stdlib/path_glob.xsh:50`; probe
  `g"le-glob-dir/*.txt" == [p"le-glob-dir/a.txt", p"le-glob-dir/b.txt"]`.
- spread arguments: `...given` record spread on fixed-arity calls
  (`dev/tests/test-frontend-cases.xsh:60`), `@items` list splice on generic
  callable values (`tests/xsh/typed-callable-verifier.xsh:62`), and
  `batch(...options)` record spread on stage calls
  (`tests/xsh/stage-list-stream-parity.xsh:218`).
- callable value from module top-level `let`: `dev/tests/test-verification.xsh`
  (`targets.native_execution(...)`).
- uppercase field callback `.GenericObserved`: `tests/xsh/generic-nullary-variants.xsh:21`.
- inferred compound append: `tests/xsh/inferred-compound-list-append.xsh:3`.

## Implementation

- `apps/bxsh/src/lower.blood`: inferred/Any `??` handler dynamic dispatch
  (Option Some/None and Result Ok/Err with handler block parameter and `.`
  binding, shared handler slot and `OP_PHI_MANY`); `reduce-by` accepts and
  evaluates `jobs:`; `write` accepts positional mode and named `data:` /
  `mode:`; `NK_GLOB` lowers to `XM_PATH_GLOB` + `OP_QUESTION`; `ctx` scope
  lowers to `OP_TRY_PUSH`/`OP_TRY_RESULT` + `Result.context("ctx", label)` and
  rethrow through `OP_QUESTION` with defer execution and a second try around
  cleanup defers; try-depth tracking and loop try marks emit `OP_TRY_POP` on
  `break`/`continue` leaving ctx scopes; record-typed spread arguments in
  function/callable-value calls; `OP_CALL_VALUE_SPREAD` lowering for dynamic
  callable list splices; `batch` option map lowering for named args and
  `...record` spread (including record-typed expressions); `where` accepts a
  static Bool predicate (pipeline callback expression fallback); keyed stage
  uppercase `.Field` fallback via record-field key extraction; inferred
  compound assignment accepts `TY_INFER`.
- `apps/bxsh/src/checker.blood`: reject `?? {block}` on typed `Option` with
  `check.fallback-block-result`; check `ctx` label type as Str; mark module
  top-level `let` reads/calls with new `DOT_TOP_LET` (callable calls become
  `CK_CALL_FNVAL`).
- `apps/bxsh/src/ir.blood`: `OP_CALL_VALUE_SPREAD = 160` (existing numbering
  unchanged; 155 unused, 156–159 stream/run-pipeline), `op_known`, `op_name`,
  verifier operand rule.
- `apps/bxsh/src/evaluator.blood`: `OP_CALL_VALUE_SPREAD` in both evaluator
  loops; `OP_CALL_HOST_PATH_WRITE` no-mode write preserves existing bits
  (`host_fs_write_plain*`), rejects out-of-range mode with `fs-chmod` error
  result; `Path.metadata()`/`stat` record includes `mode`;
  `STAGE_BATCH` accepts a config map (`count`, `max_bytes`, `max_argv`) with
  count/byte/argv batching and a fixed 128 KiB argv budget.
- `apps/bxsh/tests/lower_errors_tests.blood` (new, 7 tests): known-answer tests
  for inferred `??` handlers, reduce-by `jobs`, write modes, glob literal, ctx
  scope, inferred compound append, and negative controls.
- `apps/bxsh/tests/fail_closed_tests.blood`,
  `apps/bxsh/tests/frontier_lower_b2_tests.blood`: replaced the now-supported
  `ctx` lowering control with a still-rejected plain-value `?? {block}` control.

## Negative controls

- `let o: Int? = null; o ?? { |e| 7 }` → `err[check.fallback-block-result]:
  error fallback block requires a Result value` (matches reference code).
- `let x = 5; x ?? { |e| 6 }` → `lower.unsupported` `?? operand is not Option
  or Result` (fail-closed control; reference actually accepts plain-value
  fallback identity — existing divergence retained, see gaps).
- `nums |> reduce-by(sum: true, bogus: 1) ...` → `lower.unsupported` `reduce-by
  options are not lowered`.
- `p"x".write(data: "a", data: "b")` → `lower.unsupported` `write accepts one
  text argument`.
- `f(@[1, 2])` on non-variadic `pure f(value: Int)` → checker accepts and
  lowering fails `spread argument requires a variadic parameter`.
- `let _x = missing_name` → `check.unresolved-name`; `ctx 7 { ... }` →
  `check.unresolved-name` (parser treats non-string `ctx` as a command; see gaps).
- All negative controls are in `lower_errors_tests.blood` and pass in the
  fresh-DB stage4 test run.

## Gates

- Build (`sh bootstrap/buildlib-tasks build.xsh run apps/build`, shared cache,
  isolated HOME/TMPDIR, `BLOOD_COLOR=never`): `dev-store HIT 5e9418e7…`,
  `bxsh.main` and `bxsht.main` rc=0, diagnostics `[]`.
- `stage4 --json check` (`BLOOD_STD_STORE=<WT>/.work/chain/dev-std-store`,
  `BLOOD_OBJ_CACHE=0`, DB `.work/chain/db-libs-check`): `ok: true`, 0
  diagnostics.
- `stage4 --json test bxsh` (fresh DB `.work/chain/db-test-lower-errors-2`,
  `BLOOD_OBJ_CACHE=0`): picked **355**, executed 355, cached 0, passed
  **355**, failed 0, skipped 0, refused 0, omitted 0, `ok: true`, exit_code 0.
- S1 oracle (`scripts/oracle.py verify --sanitize-receipts`): `pass: true`,
  verdicts `{"match": 7}`, problems `[]` (`verify-s1.json`).
- x12a oracle (`apps/bxsh/parity/x12a-selection.tsv`): `pass: true`, verdicts
  `{"match": 2}`, problems `[]` (`verify-x12a.json`).
- x10cli argv oracle (`apps/bxsh/parity/x10cli-argv-selection.tsv`): `pass:
  true`, verdicts `{"match": 12}`, problems `[]` (`verify-argv.json`; one
  sanitized rerun hit a host-load `candidate-setup-error` and the retry passed).
- Consolidated probes (above) rerun on final binaries, all rc=0 with expected
  output.

## Targeted strict-v2 sweep (before / after)

15 files covering the listed reproducers (301 reference tests), same source
tree/reference dir, `--timeout 30 --jobs 4 --memory-mb 1024` after, `--jobs 2`
before with the base binaries. Full counts in `targeted-before.json` /
`targeted-after.json`.

| Metric | Before | After |
| --- | --- | --- |
| Reference tests | 301 | 301 |
| matched | 21 | **96** |
| refused | 180 | **0** |
| differ | 100 | 205 |
| timeouts_excluded | 2 | 2 |
| problems | [] | [] |

Lowering (`lower.unsupported`) occurrences among these files: **180 → 0**
(unique files 14 → 0). Per-file matched/refused/differ before → after:
`test-uu-sort-1` 5/0/75 → 5/0/75; `streams` 0/91/0 → 33/0/58;
`consolidation-harness` 0/27/0 → 11/0/16; `frontend-cases` 0/14/0 →
10/0/4; `test-verification` 0/7/0 → 5/0/2; `error-context-blocks` 0/13/0 →
4/0/9; `ordinary_scopes` 0/5/0 → 0/0/5; `fs_write_mode` 0/5/0 → 4/0/1;
`path_glob` 0/5/0 → 1/0/4; `stage-list-stream-parity` 0/6/0 → 3/0/3;
`typed-callable-verifier` 0/5/0 → 2/0/3; `generic-nullary-variants` 0/1/0 →
1/0/0; `inferred-compound-list-append` 0/1/0 → 1/0/0; `resource-ownership`
5/0/25 → 5/0/25; `guard_control` 11/0/0 → 11/0/0.

Additional 6 sort-applet test files (339 tests, after only, `--jobs 4`):
matched 15, refused 0, differ 324, timeouts_excluded 1, problems `[]`
(`sort-after.json`); the 230 `??` applet-stderr rows no longer emit
`lower.unsupported`, and the remaining failures are runtime/behaviour diffs of
the sort applet outside lowering.

## Protected landing gate

<!--PROTECTED-BEGIN-->
Not run: the captain issued a wind-down order at `2026-12-27T15:36:38Z`
before the quiet-host measurement window ended, so the full 5,992-id protected
gate and any timeout recheck were stopped/deferred. The lane was pushed with
source commit `07017eab` plus the receipts commit; run the protected gate on
the merged tree before landing.

<!--PROTECTED-END-->

## Standards

`standards select --base 3883038d` selected `error-model`, `executable-contracts`,
`lifecycle-concurrency`, `typed-values`. Self-reviewed the committed diff (delegated
lane path) against each; no must-fix findings. `error-model`/`lifecycle-concurrency`
trigger only on the guest-language `retry []` fixture text in
`lower_errors_tests.blood`; the examples assert structured error kind/message
contracts (`fs-chmod`, ctx suffixes) where the text is the contract.

## Gaps / deferred

- Plain-value `??` fallback (`5 ?? 9` / `5 ?? { |e| 9 }`) is accepted by the
  reference as identity, while base bxsh lowering still rejects it
  (`?? operand is not Option or Result`); retained as fail-closed behavior and
  used as a negative control.
- `ctx` stream-suspension region retention and secondary cleanup diagnostic
  ordering are implemented through the same try/Result.context path but were
  not individually re-probed against the reference suite; all 15 targeted
  files check cleanly and the 4 matched `error-context-blocks` tests pin basic
  propagation/values. `ctx 7` parses as a command on bxsh and reports
  `check.unresolved-name` rather than the reference `check.type-mismatch`.
- `batch(max_argv: true)` uses a fixed 128 KiB argv budget instead of the
  reference `platform_arg_max()` clamp; item byte length matches reference for
  Str/Path/Int/Float, other values use a fixed 8-byte estimate.
- `max_bytes`/`max_argv` batch failures trap (`EVAL_TRAP`) rather than
  returning a typed runtime error through the pipeline stage.
- `??` on `Any` continues to lower dynamically rather than being rejected by
  the checker (reference rejects `Any ??` with `check.result-fallback` /
  `check.fallback-block-result`); needed because bxsh types some std-module
  calls such as `csv.decode` as `Any`.
- The 230 `??`, 42 `write`, 21 `ctx`, 16 spread-record, 12 `NK_SPREAD`, 11
  `NK_GLOB`, 7 call-target, 1 keyed and 1 compound-assignment rows are
  lowered; the remaining test failures in those files are non-lowering
  behaviour gaps recorded in the targeted sweep above.
- `break` rows from run-21 were already fixed on base main `3883038d` as shown
  by the before sweep (refused 0 for both referenced files); no change claimed.
