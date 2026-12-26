# Repomod check-stage: remaining display/type families (repomod-check-display, macOS arm64)

## Scope

- Host and target: macOS arm64 (`Darwin/arm64`) only. Linux, musl and ELF
  are unrun and unqualified.
- Lane `lane/repomod-check-display` started from `origin/main`
  `42213ad9027ec2b91e3bfaf7e9bf2b0da750fe43` and merged current
  `origin/main` `0d112410` (includes frontier-lower-a). No source or
  semantic pin changed; no `TODO.md`, `docs/roadmap.md`, `locks/`,
  `provenance/`, `upstream/`, `bootstrap/`, `scripts/`, `build.xsh` or
  existing `receipts/T0*`, `receipts/oracle`, `receipts/S1` file changed.

## Files changed

- `apps/bxsh/src/checker.blood` — general type-inference and std signature
  rules below (plus `canonical_module` alias resolution).
- `apps/bxsh/src/parser.blood` — surgical fixes tied to these families
  (announced per brief):
  - `yield @expr` delegation parses the operand as `NK_SPREAD` instead of
    attaching `@` as a unary expression.
  - Shorthand record braces `{ident}` are recognized only in expression
    value position (`brace_is_record_mode(p, true)`), while `match` arm
    bodies still require a spelled-out field (`brace_is_record_mode(p,
    false)`).
  - `print ${expr}` parses the brace content as an expression, so
    `print ${name}` remains the print shorthand rather than a record
    literal after shorthand-record support.
  - `run` form stdin redirection marks the argument after a `<` word
    (`ast_b = 1`) so the checker can type it as `Path`.
- `apps/bxsh/src/loader.blood` — a second `use` resolving to an
  already-loaded file path adds a module-alias entry pointing at the same
  root instead of parsing the file twice under another module name.
- `apps/bxsh/tests/repomod_check_display_tests.blood` — 10 new seeded
  checker tests with positive contracts and negative controls.
- `apps/bxsh/tests/repomod_runtime_tests.blood` — fixture update only:
  `print f"{a.note}"` where `a.note: Str?` is rejected by the reference
  checker (`check.display-conversion`); the fixture now prints
  `a.note ?? "<none>"`, preserving the same runtime assertion without
  relying on the previously over-permissive Option display rule.
- `receipts/repomod-check-display/README.md` — this receipt.

## General rules implemented

1. **Error-handler block bindings** (`problem.message` and `.message`):
   - `guard let ... else { |problem| ... }` over a `Result` binds the
     else-block parameter to the Result error type (`Error`), so
     `problem.message` is `Str`. Over an `Option` the else block takes no
     parameter: a parameter emits `check.block-params` with the reference
     message.
   - `?? { |problem| ... }` over a `Result` binds its block parameter to
     the error type; a parameterless fallback block binds the implicit `.`
     receiver to the error type (`.message` is `Str`).
   - The implicit `.` placeholder resolves `.message` to `Str` on `Error`
     and on error families.
2. **Displayability matches the reference**: print/f-string display
   accepts `Int`, `Str`, `Bool`, `Path` and open inference only; `Any`,
   records, maps, lists and options are rejected with
   `check.display-conversion` (no relaxation of `Any`).
3. **`net` module signatures**: `net.request` returns
   `Result[NetResponse, Error]` with `status: Int`, `body: Bytes`,
   `headers: List[NetHeader]`, etc.; `net.request_many` returns
   `Result[List[Result[NetResponse, Error]], Error]`; `net.download`
   returns `Result[NetDownloadResponse, Error]`.
4. **`archive` module signatures**: `archive.extract`/`create`/`compress`/
   `decompress` return `Result[Unit, Error]`,
   `archive.decompress_bytes` returns `Result[Bytes, Error]`, and
   `archive.list` returns `Result[Stream[ArchiveEntry], Error]` with the
   reference `ArchiveEntry` fields.
5. **`FsRoot.read_regular` / `read_result` / `readlink_result`**:
   `read_regular` returns `Result[FsRootRegularRead, Error]` with
   `data: Bytes` and the reference metadata fields, so
   `snapshot.data.utf8()` types as `Result[Str, Error]`.
6. **`Map.get` returns `Result[V, Error]`** (matching the reference)
   instead of `Option[V]`, in both the method-call path and
   `std_method_result`. This types `if let Ok(found) = map.get(k)` and
   `lock != null` narrowing without `Any`.
7. **Module file identity**: two module names resolving to the same file
   path share one canonical module (`canonical_module` in the checker,
   alias entries in the loader), so `use github` and `use fleet.github`
   (or `use ownedpolicy` and `use repomod.ownedpolicy`) denote the same
   nominal records, values and check/dependency types. Non-identical
   record shapes from another module are still rejected.
8. **Branch join and local inference**: `join_branch_types` merges
   `List[T]` and `Map[K, V]` element/key/value types instead of dropping
   to open inference (`[]` vs `List[Str]`, `Option[Infer]` vs `T`);
   `try_refine_param` also refines a local open slot from an untyped
   binding, not only parameters.
9. **Ordering comparison with open inference**: `while index <
   names.len() and names[index] < name` adopts the concrete operand type
   (`Str`) when one side is open inference, instead of defaulting to
   `Int`.
10. **`yield @list` delegation**: checks the delegated expression as a
    `List`/`Stream` (flattening its element into `collect`); a non-list
    operand reports `check.yield-delegation` ("yield delegation requires
    a List or Stream; handle Results explicitly") and a mismatched element
    reports `check.type-mismatch`.
11. **Run stdin redirection**: `<` argument accepts `Bytes`, `Path` or
    `Str` and rejects other types as `expected Path`.
12. **Shorthand record literals** `{name}` are valid in expression
    position with an expected record type and type-check the shorthand
    variable against the expected field type; `match` arm bodies stay
    blocks.

## Reference behavior probes (pinned Rust XSH `<MAIN>/.work/ref/xsht`)

| Probe | Reference | Candidate |
| --- | --- | --- |
| `guard let v = load() else { \|problem\| let m: Str = problem.message; fail m }` | check ok | check ok; `let bad: Int = problem.message` rejects `expected Int, found Str` |
| `load() ?? { \|problem\| ... }`, `load() ?? { fail f"{.message}" }` | check ok | check ok; negative controls reject `Int = problem.message` / `Int = .message` |
| `guard let v = x else { \|problem\| ... }` with `x: Str?` | `check.block-params` (optional guard has no error to bind) | same code/message; still rejected |
| `let a: Int? = m.get("x")` with `Map[Str, Int]` | rejects `expected Int?, found Result[Int, Error]` | rejects `expected Option[Int], found Result[Int, Error]` (both reject) |
| `let a: Result[Int, Error] = m.get("x")` | check ok | check ok |
| `print $s` / `print f"{s}"` with `s: Str?` | `check.display-conversion` | `check.display-conversion` |
| `print $a` / `f"{a}"` with `a: Any` | rejected (`check.dynamic-boundary` in reference; `check.display-conversion` here) | rejected by `check.display-conversion` |
| `net.request` / `net.request_many` / `archive.extract` / `directory.read_regular` probe file (`rq_net.xsh`) | check ok | check ok; negatives reject `Str = response.status`, `Str = archive.extract(...)`, `Str = snapshot.data` |
| `use fleet.policy` + `use policy` same-file module fixture | check ok (structural records) | check ok; structurally incompatible `{name: Int}` module record rejects `check.type-mismatch` |
| `collect { yield @m.get(k) ?? [] }` | check ok | check ok |
| `collect { yield @"bad" }` | `check.yield-delegation` | `check.yield-delegation` |
| `run.capture --bytes echo hi < $b` (`Bytes`, `Path`), `< $n`/`< $l` | accepted; `expected Path, found Int` / `List[Str]` | match |
| `Ok({private})` shorthand in `Result[Visibility, Error]`; `private = 1` variant | accepted; rejects field type mismatch | accepted; rejects `expected Set[Str], found Int` |
| `print ${count}` shorthand | accepted | accepted (regression fixed; see Gates) |

## Repomod `cli.xsh` check probe (before/after)

Staged offline from the pinned exports (`<WT>/.work/tmp/repomod/source`):
Stuff `3bc0b34c…` tar sha256
`0edcfdf576c2a78d36c29b2c5449997f54ae106b65ba2ccb2a41d7b1b59d50a5`;
Buildlib `57aabfcf…` tar sha256
`3318e3f8bbfff0dc153d3b7c443db5d6f0b7eda9058569150d1a91214f6b622e`;
`xsh/repomod/cli.xsh` sha256
`34a725990c23b372c76b9eb5dc49ddc87c286b169f39e254138392ddedff0bb4`.

```sh
cd <WT>/.work/tmp/repomod/source/stuff && \
  REPOMOD_CATALOG="$PWD/fleet/catalog.toml" \
  <WT>/.work/chain/out/xsht check xsh/repomod/cli.xsh
```

- Before (base `42213ad9`): exit 2, **235** `err[check.*]` diagnostics:
  204 `check.display-conversion`, 29 `check.type-mismatch`, 2
  `check.slice-type`. First blocks: `check.display-conversion` at
  `cli.xsh:937:33` (`io.write_stderr(f"repomod: {problem.message}\n")`),
  then `rule.xsh:740:72` (`expected Policy, found Policy`),
  `action_graph.xsh:63:15` (`expected Str, found List[Any]`),
  `checkout.xsh:167:31` (`cannot slice Any`).
- After (this lane on `0d112410`): **0** `err[check.*]` diagnostics. The
  command still exits 2 with one lowering diagnostic:
  `err[lower.unsupported]: unsupported construct NK_CALL: standard module
  call is not lowered` at `cli.xsh:766:6` (`path.absolute(...)`); the
  check stage is clean. No other diagnostic codes remain.

Per-family resolution (baseline diagnostic occurrences -> 0):

| Family | Count | Rule |
| --- | ---: | --- |
| `problem.message` display (`Any`) | 110 | error-handler/guard-let/coalesce bindings typed `Error` |
| `.message` implicit-coalesce display | 84 | coalesce block implicit `.` bound to error type |
| `error.message` guard-let display | 4 | named handler parameter typed `Error` |
| `response.status`/`reply.status`/`node_reply.status`/`pnpm_reply.status` display | 5 | `net.request`/`net.request_many` `NetResponse` typing |
| `message` from `.message` local display | 1 | implicit placeholder `.message` on `Error` |
| `Policy` module identity (`rule.xsh`) | 2 | same-file module alias canonicalization |
| same-name module type identity (`status`/`dispatch` Client, Pulls, Observed, Check) | 6 | same-file module alias canonicalization |
| `{private}` record shorthand (`status`) | 2 | shorthand record expression mode |
| `problem.message` failure/guard (`ownedpolicy`, `checkout`) | 2 | error-handler bindings |
| `yield @... ?? []` (`action_graph`) | 1 | yield delegation + `Map.get` Result + branch join |
| stdin `<` `Bytes` (`generated_artifacts`, `python_network`, `command_scan`, `git_tree`) | 4 | run stdin accepts `Str`/`Path`/`Bytes` as `Path` |
| `Map.get`/`Option` narrowing/shape (`dependency_python`, `dependency_roles`, `dependency_insights`, `dependency_render`, `dependency_triage`) | 6 | `Map.get` -> `Result[V, Error]`, branch join, optional narrowing |
| ordering inference (`dependency_loc_view`, `dependency_world_view`) | 2 | comparison open-inference adopts concrete operand type |
| `managers`/`ecosystems` list branch join (`substitutes`) | 2 | `List[T]` branch join |
| `problem.message` slice (`checkout:167`, two occurrences) | 2 | error-handler binding makes message `Str` |

## Commands and gates

Build and gates from `<WT>` with the shared offline cache:

```sh
export XDG_CACHE_HOME=<CACHE> TRANSFUSION_CACHE=<CACHE> \
  HOME="$PWD/.work/home" TMPDIR="$PWD/.work/tmp" BLOOD_COLOR=never
sh bootstrap/buildlib-tasks build.xsh run apps/build

ENTRY=$(awk '$1 == "dev-store" && $2 == "HIT" { print $3 }' \
  .work/chain/logs/dev-apps-build.log | tail -n 1)
STD_STORE="$PWD/.work/chain/dev-std-store"
(cd .work/chain/apps-ws && env BLOOD_STD_STORE="$STD_STORE" BLOOD_OBJ_CACHE=0 \
  "$ENTRY/stage4" --db "$PWD/.work/tmp/db-check-final2" --json check)
(cd .work/chain/apps-ws && env BLOOD_STD_STORE="$STD_STORE" BLOOD_OBJ_CACHE=0 \
  "$ENTRY/stage4" --db "$PWD/.work/tmp/db-test-final2" --json test bxsh)

python3 scripts/oracle.py verify --reference-dir <MAIN>/.work/ref \
  --candidate-dir .work/chain/out \
  --reference-record apps/bxsh/compat/reference/reference-set.json \
  --build-record receipts/oracle/build/reference-build.json \
  --receipt-dir .work/tmp/oracle-gates/final/s1 --path-receipts-dir .work/tmp/oracle-gates/final/s1/path \
  --out .work/tmp/oracle-gates/final/s1.json --sanitize-receipts
python3 scripts/oracle.py verify --selection apps/bxsh/parity/x12a-selection.tsv \
  --reference-dir <MAIN>/.work/ref --candidate-dir .work/chain/out \
  --reference-record receipts/TRF-23/reference-set.json \
  --build-record receipts/oracle/build/reference-build.json \
  --receipt-dir .work/tmp/oracle-gates/final/x12a --out .work/tmp/oracle-gates/final/x12a.json \
  --sanitize-receipts
python3 scripts/oracle.py verify --selection apps/bxsh/parity/x10cli-argv-selection.tsv \
  --reference-dir <MAIN>/.work/ref --candidate-dir .work/chain/out \
  --reference-record receipts/TRF-39/argv-reference-set.json \
  --build-record receipts/oracle/build/reference-build.json \
  --receipt-dir .work/tmp/oracle-gates/final/argv --out .work/tmp/oracle-gates/final/argv.json \
  --sanitize-receipts

python3 scripts/frontier.py run --candidate .work/chain/out/xsht \
  --candidate-xsh .work/chain/out/xsh --source <MAIN>/.work/xsh-ref \
  --reference-dir apps/bxsh/compat/reference/native \
  --timeout 10 --memory-mb 512 --jobs 4 \
  --baseline apps/bxsh/compat/frontier/baseline.json \
  --out-dir .work/frontier/display-protected2 \
  --file <each of the 100 protected files from baseline.json>
```

Results:

- `dev-apps-build`: dev-store HIT identity `5e9418e7…`, `rc=0`, built
  `xsh` 2,160,736 B sha256
  `f9e01360b7a86f45d042adca74abac665a13a35c40a4dc27ecd74ae3965a7bf0`
  and `xsht` 2,408,977 B sha256
  `7d0b6a12cc03b5b6f9ab3449ed14fa9954d3569164ba0345b55a0db2412987d6`.
- stage4 `--json check` (fresh DB): `ok: true`, 0 diagnostics.
- stage4 `--json test bxsh` (fresh DB, `BLOOD_OBJ_CACHE=0`): `picked 172,
  executed 172, cached 0, passed 172, failed 0, skipped 0, refused 0,
  omitted 0` (162 base on merged main incl. frontier-lower-a + 10 new
  `repomod_check_display_tests`).
- S1 oracle: `pass: true`, 7/7, `problems: []`.
- x12a parity selection: `pass: true`, 2/2, `problems: []`.
- x10cli argv selection: `pass: true`, 12/12, `problems: []`.
- Protected strict-340 sweep (strict-v1, 100 files, 1,024 tests in scope):
  elapsed 51.29 s, `matched 411` (all passed), `differ 613`, `refused 0`,
  `problems []`; **protected 340/340 matched, `regressed []`**. (An
  earlier sweep iteration, before the `print ${...}` parser fix, had four
  protected regressions: `dynamic-boundaries` x2, `expression-
  continuations` leading-operator, `statement-route-oracles` compound-
  assignment. All four were `${name}` print shorthands parsed as
  shorthand record literals; fixed and re-swept clean.)
- Standards: `standards select --base 0d112410` selected
  `executable-contracts` and `typed-values`. Checked against the diff:
  behavioral guarantees are in the executed stage4 `test bxsh` suite with
  positive and negative controls; new string comparisons are type-checker
  member/module identifier dispatch mirroring the reference std API
  (`message`, `status`, `read_regular`, etc.), not new closed-set record
  fields or outcome messages.

## Negative-control evidence

Executed by `stage4 --json test bxsh`; each `rcd_rejects` call requires the
rendered diagnostics to contain the expected code and detail, so none can
pass vacuously:

- `repomod_check_display_error_handler_bindings`: rejects `Int =
  problem.message` in guard-let, coalesce named param and implicit
  `.message` (`expected Int, found Str`); accepts the corresponding `Str`
  bindings.
- `repomod_check_display_negative_any_stays_rejected`: rejects
  `print $a` / `f"{a}"` for `Any`, `print $r` / `f"{r}"` for a record,
  `print $m` for `Map[Str, Str]`, and `print $x` for `Str?`
  (`check.display-conversion`); accepts scalar/Path f-strings.
- `repomod_check_display_option_guard_params`: rejects an optional
  `guard let` else parameter with `check.block-params`, accepts no-param
  else block.
- `repomod_check_display_map_get_result`: rejects `Int? = m.get("x")`
  (`expected Option[Int], found Result[Int, Error]`) and `Int = lock`
  after `if let Ok(found)` narrowing (`expected Int, found Lock`).
- `repomod_check_display_record_shorthand`: rejects shorthand whose
  variable has the wrong field type.
- `repomod_check_display_net_and_archive`: rejects `Str = response.status`,
  `Str = archive.extract(...)`, `Str = snapshot.data`.
- `repomod_check_display_comparison_infer_and_branch_join`: rejects
  `names[0] < n` for `List[Str]` vs `Int` (`expected Str, found Int`).
- `repomod_check_display_yield_delegate`: rejects `yield @"bad"`
  (`check.yield-delegation`) and `yield @["bad"]` in `List[Int]`
  (`expected Int, found Str`).
- `repomod_check_display_stdin_redirection`: rejects `< $n` and `< $l`
  (`expected Path, found Int` / `List[Str]`); accepts `Bytes` and `Path`.
- `repomod_check_display_module_identity`: same-file `use policy` vs `use
  fleet.policy` checks; a different module's incompatible
  `{name: Int}` record passed to the alias module's `Policy` parameter
  rejects `check.type-mismatch`.

## Inputs and digests

| Input | Value |
| --- | --- |
| Base / merged main | `42213ad9`; merged `0d112410` |
| Dev-store entry | identity `5e9418e7aad93f581ccfa2e62e9f1ac3c62b936e1dc39af84679fa0d7eeedb1c`, HIT (offline cache) |
| `stage4` | 45,679,059 B sha256 `c3ee21e946aedfb12469d5bb210bc942593ff98e915c6a04df65faba6e66e348` |
| Entry manifest | sha256 `7236e6d11d820ddc56d0ebd86547eae91bc05d21c0ad98357b74f7904e019274` |
| `std-store/sysroot.k2` | 9,295 B sha256 `76653b87d6afc0ea716b385377d17257d6b012ccf1c10673d25b5f5ae229786a` |
| Reference Rust `xsh` | 48,232,880 B sha256 `8e73634a55cc904b7373f4cebe94939064c84646c6436ae6e8dfac010259352c` |
| Candidate `xsh` | 2,160,736 B sha256 `f9e01360b7a86f45d042adca74abac665a13a35c40a4dc27ecd74ae3965a7bf0` |
| Candidate `xsht` | 2,408,977 B sha256 `7d0b6a12cc03b5b6f9ab3449ed14fa9954d3569164ba0345b55a0db2412987d6` |
| Stuff tar / `cli.xsh` | sha256 `0edcfdf5…` / `34a72599…` (as above) |
| Buildlib tar | sha256 `3318e3f8…` (as above) |

## Gaps and deferred work

- Check stage is clean for the `cli.xsh` graph, but the unchanged Repomod
  workloads still exit 2 at lowering: `err[lower.unsupported]` `NK_CALL:
  standard module call is not lowered` at `cli.xsh:766:6`
  (`path.absolute`). Runtime/lowering for standard module calls is outside
  this check-stage slice and needs the runtime/eval lane.
- Structural record compatibility: the reference accepts records by
  structure across modules (e.g. `{name: Str}` from two modules, and
  width-compatible `{name: Str, kind: Str}` for `{name: Str}`) and rejects
  only incompatible field types. This lane fixes same-file module identity
  and leaves module-record equality nominal (same-name shapes from
  different files report `expected Policy, found Policy`); structural
  record matching is deferred.
- Reference/candidate diagnostic wording/classification gaps (both still
  reject): reference prints `Int?` for `Option[Int]` (candidate prints
  `Option[Int]`); `print $a` with `Any` is reference
  `check.dynamic-boundary` vs candidate `check.display-conversion`; an
  optional `guard let` else parameter in the reference additionally
  reports a second `check.type-mismatch` for `fail problem.message` while
  the candidate reports `expected Str, found Any` after the matching
  `check.block-params`.
- `?? { ... }` fallback blocks that omit both a parameter and `.` are not
  yet diagnosed with the reference `check.fallback-block-params`; the
  implicit `.` binding is implemented, use-tracking is not.
- `archive.list`/`Stream`/`ArchiveEntry` and `NetResponse` signatures are
  check-stage typing only; runtime lowering/evaluation for those modules
  is not added here.
- The full strict 17,829 sweep was not run; only the 100-file /
  1,024-test protected-340 scope. Linux, musl and ELF are deferred and
  unrun.

## Captain merged-tree verification (main `d8b2e8e1`)

The lane branch `f7d84528` (base `0d112410`) merged cleanly with `origin/main`
`ee4b1446` (spawn-postfix + strict ratchet 882); the merge commit `d8b2e8e1`
was fast-forwarded to main and rebuilt:

- Build `dev-apps-build` HIT `5e9418e7`: `xsh` `1045516f6cbacd69c1670a1465f396f0bc311bf4a53799cfcfa65f485316d540`
  (2,160,784 B), `xsht` `0d46b9333ccb658d6352f33da7a77c0d6770f07ed3e6383174013845fdc81795` (2,408,977 B).
- stage4 `--json check`: `ok: true`, 0 diagnostics.
- stage4 `--json test bxsh` (fresh DB, uncached): picked 177, executed 177,
  passed 177, failed 0, skipped 0, refused 0 (167 base + 10 lane tests).
- S1 7/7, x12a 2/2, x10cli argv 12/12.
- Scoped protected strict-882 sweep (231 baseline files, 2,561 tests):
  matched 886, refused 0, differ 1,675; protected count 882, matched 882,
  regressed `[]`, problems `[]`.
- `cli.xsh` check probe on the merged binary (staged Stuff/Buildlib pin):
  exit 2 with **0** `err[check.*]` diagnostics and one lowering refusal
  `err[lower.unsupported]: NK_CALL: standard module call is not lowered` at
  `xsh/repomod/cli.xsh:766:6` (`path.absolute`).
