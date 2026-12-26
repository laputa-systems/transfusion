# Repomod check-stage flow typing (macOS arm64)

## Scope

- Host and target: macOS arm64 (`Darwin arm64`, macOS 27.3) only. Linux, musl
  and ELF are unrun and unqualified.
- Lane `lane/repomod-check-typing`, based on `origin/main` `a8074258`
  (`fix(bxsh): align mismatch and display typing with XSH`) and merged with
  `origin/main` `92ffa2c5` at `924b01c3`.
- Implements the check-stage flow/type slice: `try`/`spawn`/`wait` typing,
  `Result[Bool, Error]` condition contexts, `T -> Option[T]` coercion, Option
  narrowing, and proc-typed callback calls. No roadmap/TODO/pin edits; no PR.
- Production XSH is unchanged. The pinned Rust XSH reference under
  `<MAIN>/.work/ref` is used only for probes.

## Merge with `origin/main` `92ffa2c5` (`924b01c3`)

`origin/main` `92ffa2c5` (PR #57, frontier-lower-b) advanced after the lane
commit `232d1a4a`. It was merged into `lane/repomod-check-typing` at
`924b01c3f6f7485e515f84bd9316464850a326ba` (parents `232d1a4a`,
`92ffa2c5`). The merge was textually conflict-free; both sides were kept:

- `apps/bxsh/src/checker.blood`: main's #57 additions (`CK_CALL_TEST_RUN_XSH`,
  `shlex` module result, `system`/`shlex` runtime, `json.get` 3-arg `Any`,
  `method_args_plain` on Path/fs methods, record-field callable calls tagged
  `CK_CALL_FNVAL`) sit beside the lane's flow typing (`try`/`spawn`/`wait`,
  Option coercion/narrowing, `is`/`null` patterns, if-let patterns,
  proc-alias return recovery, `Map.set` coercion/inference, diverging-block
  early-return narrowing, `null`-branch joins, effect-bound local `TY_FN`).
- `apps/bxsh/src/lower.blood`: main's #57 lower-b changes plus the lane's
  `CK_CALL_FNVAL` operand-order hunk (no hunk overlap; both preserved).
- Main's #57 evaluator/ir changes, `frontier_lower_b_tests.blood` and
  `receipts/frontier-lower-b/` merged unchanged.

Merged-tree inputs and gates (all on `924b01c3`, dev-store HIT `5e9418e7…`):

| Input | Value |
| --- | --- |
| Merged commit | `924b01c3f6f7485e515f84bd9316464850a326ba` |
| Candidate `xsh` | 1,962,240 B, SHA-256 `9142787b6bffdb0d8bc445f15fc9039aadc27dbd363b36be27f45123f5d0b3dd` |
| Candidate `xsht` | 2,210,497 B, SHA-256 `bbd647ce1dba6968311b44cbd31a696866739a4f832257207703abb36bb92785` |

- stage4 `--json check`: `ok: true`, 0 diagnostics.
- stage4 `--json test bxsh` (fresh DB, `BLOOD_OBJ_CACHE=0`): `picked 127,
  executed 127, cached 0, passed 127, failed 0, skipped 0, refused 0, omitted
  0` (119 main incl. 13 new `frontier_lower_b_tests` + 8 lane).
- S1 oracle: `pass: true`, 7/7, `problems: []`.
- x12a parity selection: `pass: true`, 2/2.
- x10cli argv selection: `pass: true`, 12/12. Two earlier attempts hit the
  known transient reference-run `ProcessLookupError` setup flake
  (`invalid-reference`, `reference-setup-error`) while other lanes ran
  concurrent builds/sweeps; third run clean.
- Protected strict-340 sweep (100 files, 1,024 tests, strict judge,
  `--baseline apps/bxsh/compat/frontier/baseline.json --timeout 10
  --memory-mb 512 --jobs 4`): `problems: []`, `matched 375` (all passed),
  `differ 649`, `refused 0`; **protected 340/340 matched, `regressed []`**.
- Repomod `cli.xsh` check probe: 475 diagnostics, 121 removed vs base `a8074258`,
  0 added (same per-code split as the lane run: 302 display-conversion, 109
  type-mismatch, 31 cli-entry, 13 slice-type, 13 unknown-field, 3
  unknown-method, 2 require-target, 2 unresolved-call). First non-entry block
  `check.type-mismatch` at `cli.xsh:920:30` (`collector / "src" / "cli.mts"`).
- Flow typing probes on the merged binary match the lane run (`proc_cb` prints
  `2`, `try_ann`/`spawn_run`/`wait_list` types, `is_opt_run`
  `false true false true false`, `is_null` `true false false true`).

## Files changed

- `apps/bxsh/src/checker.blood` — flow/type rules below.
- `apps/bxsh/src/lower.blood` — one hunk in `CK_CALL_FNVAL`: evaluate callback
  call operands before emitting `OP_CALL_VALUE`, so proc-typed callbacks pass
  the IR verifier and execute (`proc_cb` probe prints `2`). Outside the listed
  checker/core ownership; flagged for the captain.
- `apps/bxsh/tests/repomod_check_typing_tests.blood` — 8 seeded checker tests
  with positive contracts and negative controls (including the regression case
  `map.empty().set("run", eleven)` found by the protected sweep).
- `apps/bxsh/tests/fail_closed_tests.blood` — fixture update: `spawn g()` and
  `wait g()` are now checker-rejected as the reference rejects them; the
  lowering-rejection controls use check-valid `spawn run echo hi` and
  `wait h: ProcessHandle` sources instead.
- `receipts/repomod-check-typing/README.md` — this receipt.

## Inputs and digests

| Input | Value |
| --- | --- |
| Base / branch | `origin/main` `a8074258`; `lane/repomod-check-typing` |
| Dev-store entry | identity `5e9418e7aad93f581ccfa2e62e9f1ac3c62b936e1dc39af84679fa0d7eeedb1c`, HIT (offline cache) |
| `stage4` compiler | 45,679,059 B, SHA-256 `c3ee21e946aedfb12469d5bb210bc942593ff98e915c6a04df65faba6e66e348` |
| Entry manifest | SHA-256 `7236e6d11d820ddc56d0ebd86547eae91bc05d21c0ad98357b74f7904e019274` |
| Sysroot `k2` copy | `sysroot.k2` 9,295 B, SHA-256 `76653b87d6afc0ea716b385377d17257d6b012ccf1c10673d25b5f5ae229786a` |
| Candidate `xsh` | 1,895,968 B, SHA-256 `3e6a42739d6fff231a92ac090b3c419a94ebe987ef90ffb9424a868b610cb6c7` |
| Candidate `xsht` | 2,144,209 B, SHA-256 `5dafa3828f7e35ff7326ab21592ffb6eb72c7b93628453259c2e5b9f6a9fafc5` |

All commands ran from `<WT>` with the shared offline cache:

```sh
export XDG_CACHE_HOME=<CACHE> TRANSFUSION_CACHE=<CACHE>
export HOME="$PWD/.work/home" TMPDIR="$PWD/.work/tmp" BLOOD_COLOR=never
sh bootstrap/buildlib-tasks build.xsh run apps/build
```

## General rules changed

1. **`try`/`spawn`/`wait` typing**
   - `NK_TRY` returns `Result[block_type, Error]` (matching reference
     `try { helper()? } : Result[List[Str], Error]` and
     `try { helper() } : Result[Result[List[Str], Error], Error]`). When the
     block diverges, the expected Result success type is used; without one the
     checker emits `check.try-success-type` (`Result[<unknown>, Error]`).
   - `spawn` takes a `Command` operand (the `run` form is accepted directly)
     and returns `Result[ProcessHandle, ProcessError]`; non-Command operands
     report `expected Command, found ...`.
   - `wait` returns `Result[Status, ProcessError]` for `ProcessHandle`,
     `Result[List[Status], ProcessError]` for `List[ProcessHandle]`, keeps
     `wait h? : Status`, and reports `check.wait-target` for other operands.
2. **Condition/boolean contexts:** verified `condition(..., allow_result)`
   accepts `Result[Bool, Error]` / `Status` through `if`, `while`, trailing
   `when`/`unless`, `and`, `or`, `!`; Bool value positions still reject
   (`expected Bool, found Result[Bool, Error]`). Uppercase `is` variant
   patterns no longer emit spurious `check.unknown-type` hints.
3. **`T -> Option[T]` coercion:** membership keys/elements (`List`/`Map`) and
   `Map.set` key/value use `ty_ctx_ok` so `Str in List[Str?]`,
   `known.set(value, ...)` and `m.set(key, row)` coerce while wrong inner types
   still reject. `Map.set` preserves `Map[Str, Any]` value types (so chained
   `intent.Object` `.set(...)` stays `Any`) and still infers from the first
   set on `Map[Any, Any]` (`map.empty().set("run", eleven)`).
   `var x = null; x = concrete` refines to `Option[concrete]` rather than
   dropping the Option wrapper.
4. **Option narrowing and `is` patterns:** `NK_IDENT` reads narrowed slot
   types after facts; any direct `return`/`exit`/`fail`/`break`/`continue` in a
   block marks it diverging so early-return narrowing applies (`if x == null {
   return ... }`); `null` patterns become `PK_NONE` and `! (x is null)` narrows
   the Option; `is "a"` / `is true` match an Option subject against its inner
   type (`x is null` works at runtime); `if let Ok/Err/Some` patterns match the
   full scrutinee and only bind-patterns unwrap Option/Result (subject not
   narrowed); null-branch joins (`Option[infer]` with `T`) resolve to `T`.
5. **Proc-typed callbacks:** the parser currently lowers `proc(...) -> T` type
   syntax to a span-carrying `Any` node; the checker recovers the declared
   return type from that span into `TY_FN(return)` for aliases and direct proc
   types, so `cb(1)` resolves with the declared `Result[Int, Error]` return.
   Effect bounds treat local `TY_FN` calls as not adding the old implicit `io`
   bit (so `Prepare` callbacks keep `[fs, process, env, error]` valid).

## Reference probes (pinned Rust XSH, `<MAIN>/.work/ref/xsh`)

Probes were staged in disposable scratch; summary of reference vs candidate:

| Probe | Reference | Candidate after |
| --- | --- | --- |
| `try { helper()? }` | `Result[List[Str], Error]`; `try { helper() }` nests Result | same types; `try_any` check passes (lowering still `lower.unsupported NK_TRY`) |
| `try { fail "x" }` unannotated | `check.try-success-type`, `Result[<unknown>, Error]` | same; annotated `Result[Int, Error]` accepted |
| `spawn run echo hi ?` | `Result[ProcessHandle, ProcessError]`; non-Command reports `expected Command` | same |
| `wait h` / `wait hs` / `wait h?` | `Result[Status, ProcessError]` / `Result[List[Status], ProcessError]` / `Status`; invalid reports `check.wait-target` | same |
| `if p.is_dir()`, `if ! p.is_dir()`, `if p.is_dir() and p.is_file()`, `if ! p.is_dir() or p.is_symlink()`, `while`, trailing `when` | exit 0 `ok` | match |
| `proc f(p: Path) -> Bool { p.is_file() }` | rejects `expected Bool, found Result[Bool, Error]` | match |
| `Ok("x")` in `Result[Str?, Error]`, `-> Str? { a }`, record field `{name: "n"}`, `Str in List[Str?]`, `Map[Str, Str?].set(k, v)` | accepts | match |
| `if x == null { return }` then `x.field`; `x is "a"` / `x is true` / `x is null` | accepts; runtime `false true false true false` for `is` cases and `true false false true` for `is null` | match |
| `if let Ok(v) = r` then `let y: Int = v` and `let z: Int = r` | `v` is Int; `r` stays Result (reject `z`) | match |
| `type CB = proc(x: Int) [error] -> Result[Int, Error]`; `cb(1)` | resolves proc type, output `2` | check passes; `proc_cb` prints `2` |
| `cb: Any { cb(1) }` | `check.unresolved-call` | match |

## Repomod check-stage probe (before/after)

Pinned Stuff (`3bc0b34c…`) and Buildlib (`57aabfcf…`) exports were staged
offline (`<WT>/.work/tmp/repomod/source/{stuff,buildlib}`; `cli.xsh` SHA-256
`34a725990c23b372c76b9eb5dc49ddc87c286b169f39e254138392ddedff0bb4`). Candidate
ran the `rule check --rule language-tags --repository laputa-systems/buildlib
--checkout <buildlib> --tag python` workload with `REPOMOD_CATALOG` set. The
five Repomod workload runs load the same `cli.xsh` graph, so this measures the
check stage before lowering. Result: **596 -> 475 diagnostics**, 121 removed,
0 added (same code+location multiset diff).

| Code | Before | After |
| --- | ---: | ---: |
| `check.display-conversion` | 323 | 302 |
| `check.type-mismatch` | 167 | 109 |
| `check.cli-entry` | 31 | 31 |
| `check.slice-type` | 18 | 13 |
| `check.unknown-field` | 25 | 13 |
| `check.unknown-type` | 23 | 0 |
| `check.unresolved-call` | 3 | 2 |
| `check.unknown-method` | 3 | 3 |
| `check.require-target` | 2 | 2 |
| `check.unknown-variant` | 1 | 0 |
| **Total** | **596** | **475** |

First diagnostics on `cli.xsh`:

- Before: first block `check.cli-entry` at `cli.xsh:3:1` (pre-existing on base
  `a8074258`); first non-entry block `check.display-conversion` at
  `cli.xsh:760:30` (`row.repository` is `Any`).
- After: first block still `check.cli-entry` at `cli.xsh:3:1`; first non-entry
  block `check.type-mismatch` at `cli.xsh:920:30` (`collector / "src" /
  "cli.mts"`, Path-slash/default-parameter family); first display conversion
  at `cli.xsh:937:33`; `cli.xsh` non-entry diagnostics 21 -> 8.

## Gates

All commands from `<WT>`, dev-store HIT identity `5e9418e7…`:

```sh
ENTRY=$(awk '$1 == "dev-store" && $2 == "HIT" { print $3 }' .work/chain/logs/dev-apps-build.log | tail -n 1)
STD_STORE="$PWD/.work/chain/dev-std-store"
(cd .work/chain/apps-ws && env BLOOD_STD_STORE="$STD_STORE" BLOOD_OBJ_CACHE=0 \
  "$ENTRY/stage4" --db "$PWD/../db-libs-check" --json check)
(cd .work/chain/apps-ws && env BLOOD_STD_STORE="$STD_STORE" BLOOD_OBJ_CACHE=0 \
  "$ENTRY/stage4" --db "$PWD/../db-test-bxsh" --json test bxsh)
```

- `apps/build`: dev-store HIT `5e9418e7…`, ok; candidate digests above.
- stage4 check: `ok: true`, 0 diagnostics.
- stage4 test bxsh (fresh DB, `BLOOD_OBJ_CACHE=0`): `picked 120, executed 120,
  cached 0, passed 120, failed 0, skipped 0, refused 0, omitted 0` (112 main +
  8 new `repomod_check_typing_tests.blood` tests).
- S1 oracle: `pass: true`, 7/7 cases, `problems: []`.
- x12a parity selection (`x12a-selection.tsv`): `pass: true`, 2/2 cases.
- x10cli argv selection (`x10cli-argv-selection.tsv`): `pass: true`, 12/12 cases.
- Protected strict-340 sweep (100 files derived from strict baseline ids, 1,024
  tests in scope, strict judge, `--baseline
  apps/bxsh/compat/frontier/baseline.json --timeout 10 --memory-mb 512`, run
  twice with jobs 4 and 3): `problems: []`, `matched 373` (all passed),
  `differ 651`, `refused 0`; **protected 339/340 matched, regressed only
  `core/tests/test-boot-clock.xsh::test_the_live_boot_clock_is_ahead_of_the_process_monotonic_origin`**
  (known live boot-clock timing flake, not introduced here; same single flake
  on both jobs=4 and jobs=3 reruns). The `tests/xsh/callable-map.xsh::
  test_empty_map_stores_typed_callable` regression found in the first sweep was
  fixed in `Map.set`; its standalone frontier row now reports `match`/`passed`.

## Gaps / deferred

- **Lowering:** `NK_TRY`/`NK_SPAWN`/`NK_WAIT` still return
  `lower.unsupported` (`lower.unsupported NK_TRY: try/spawn/wait forms are not
  lowered`), so try/spawn/wait probes that execute still stop at lowering; the
  check stage is fixed. Proc callback lowering was fixed for `OP_CALL_VALUE`.
- **Remaining Repomod diagnostics (475):** most are outside this five-family
  slice: 302 `display-conversion Any` + 13 `slice-type Any` + many
  `type-mismatch ... found Any` from pipeline stage erasure (`|> sort-by/map/
  ...` returns `List[Any]`), unannotated empty list/map locals, computed default
  parameters and Path `/` fallback to integer division, and host/std signature
  gaps.
- **Remaining Option-related diagnostics (14):** pipeline/empty-list `Any`
  sources (`audit_latest:251`, `workflow_redundancy:124`,
  `dependency_python:1240/1451`, `dependency_swift:617/672/674/675`, 8 blocks);
  `dependency_atlas:37/38` (3) where parser drops `when` on `return {record}
  when ...`, so later `value` is not narrowed; `dependency_render:179` `Map.get`
  divergence (reference returns `Result[V, Error]`; candidate intentionally
  types `Option[V]` to match evaluator `OP_MAP_GET` per the frontier-mismatch
  receipt); `status.xsh:134` duplicate-module identity (below).
- **Parser forms:** 2 `check.unresolved-call`: `rust_profiles.xsh:50`
  `return {record} when (...)`, `dependency_apks.xsh:257` `fail (expr)` (parser
  lane; also blocks return-record-when narrowing in `dependency_atlas`).
- **`FsRoot.children` listing signature:** 12 `check.unknown-field` on
  `List[FileInfo]` (`clean.xsh`, `dependency_assets.xsh`); reference
  `root.children(p".")` returns a builtin listing Record with
  `enumeration_succeeded: Bool`, `state: Str`, `children: List[Path]`.
- **Enum variant return context:** 1 `unknown field Code on Unit`
  (`dependency_loc_view.xsh:118`; second return after an earlier return loses
  expected family context).
- **Duplicate module identities (loader):** `use github` from `fleet/*` and
  `use fleet.github` from `repomod/*` load the same file twice under different
  module names, so cross-module types compare unequal (`Client`, `Pulls`,
  `Observed`, `Policy`, `List[Check]`; 8 same-spelled `expected T, found T`
  diagnostics at `status.xsh`, `dispatch.xsh`, `rule.xsh`). Loader dedupe by
  canonical path is a follow-up outside this checker slice.
- **Pre-existing base gaps:** 31 `check.cli-entry` at `cli.xsh:3:1` and span
  collapse to `use apply` already exist on base `a8074258`; `assert
  p.is_dir()` reports `check.type-mismatch` where reference uses
  `check.assert-condition`; `if` expressions with a non-None expected type do
  not reject mismatched branches (`if x != null { "yes" } else { x }` in a
  `-> Str` proc is still accepted).
- **Map.get runtime:** candidate `m.get(k)` returns Option/null (checker +
  runtime) rather than reference Result; kept unchanged to preserve evaluator
  `OP_MAP_GET` and existing frontier contracts.
