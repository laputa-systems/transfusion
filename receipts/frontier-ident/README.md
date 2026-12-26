# Frontier ident lane — `NK_IDENT: identifier was not resolved by the checker`

Scope: macOS arm64 (`Darwin 27.3.0 arm64`, macOS 27.3 build 26C62) only. This
receipt covers the frontier checker/lowerer identifier-binding cluster; it is
not platform qualification and makes no Linux/musl/ELF claim. Production XSH,
pins, locks, provenance, upstream snapshots, scripts, library code and the
frozen reference tree were not modified.

`<WT>` is the lane worktree, `<MAIN>` the main checkout and `<CACHE>` the shared
cache. The lane branched from `origin/main` `5d8e47a6` and merged `origin/main`
`92ffa2c5` (merge `fe69c4f1`; one conflict in `checker.blood` resolved
preserving both lanes), then merged `origin/main` `99880370` (#58
repomod-check-typing, incl. #56 repomod-check-parser) in merge commit
`ccb851d0`. That merge was textually clean (`ort` auto-merge of
`checker.blood`, `lower.blood`, `parser.blood`); verified both sides survived:
the lane's `method_args_plain` Path arg resolution, `nk_is_stmt_kind` arm
bodies, `DOT_CONST_FN`/`IDENT_CONST_FN` module constants, `FIELD_KEY_PATH`
checks and `record_has_computed_key` skip are intact alongside main's
try/spawn/wait flow typing, Option narrowing/coercion, proc-typed callbacks,
`CK_CALL_FNVAL` operand order, and the #56 `NK_UNIT`/`fail (expr)`/guarded
return parsing.

## Inputs

| Input | Value |
| --- | --- |
| Base main | `5d8e47a6` |
| Merged main | `99880370` (#58 repomod-check-typing incl. #56 repomod-check-parser; also carries #54/#53/#57 from `92ffa2c5`); merge commit `ccb851d0` |
| Compiler identity | `5e9418e7aad93f581ccfa2e62e9f1ac3c62b936e1dc39af84679fa0d7eeedb1c` (`dev-store HIT`) |
| Shared dev store entry | `<CACHE>/devbuild/entries/5e9418e7aad93f581ccfa2e62e9f1ac3c62b936e1dc39af84679fa0d7eeedb1c` |
| `stage4` SHA-256 | `c3ee21e946aedfb12469d5bb210bc942593ff98e915c6a04df65faba6e66e348` (45,679,059 B) |
| Store manifest SHA-256 | `7236e6d11d820ddc56d0ebd86547eae91bc05d21c0ad98357b74f7904e019274` |
| Sealed std-store manifest SHA-256 | `345972e6124c3c35dcfa9df5095890a7af920673349419a5362148a933efc83d` |
| Built `xsh` | 1,978,784 B, SHA-256 `5a1e29162d83c9b8366f897699f511ba3004ef396e8ea172cc3a52c637d865f5` |
| Built `xsht` | 2,226,977 B, SHA-256 `74a249feae911bc7469264b066fa4e6002fc6822dc3010ec129a3704a8624deb` |
| Frontier baseline | `apps/bxsh/compat/frontier/baseline.json` (strict-v1, protected 340) |
| Commits | `3cb609e3` lane feature commit; `fe69c4f1` merge of `92ffa2c5`; `ccb851d0` merge of `99880370` |

## Cluster before (committed `apps/bxsh/compat/frontier/frontier.tsv.gz`)

`refused/lower.unsupported` 5,498 rows included 1,693 rows whose detail was
`NK_IDENT` (1,690 with `identifier was not resolved by the checker` plus 3
related `NK_IDENT` detail rows below). Clustered by file and identifier/span:

| Rows | Files | First cause |
| ---: | ---: | --- |
| 1,532 | 112 | `Path.symlink(to:)` named argument in `core/tests/support/uu.xsh:64` (`fp"{s.root}/{name}".symlink(to: fp"{target}")`) |
| 100 | 21 | `Path.symlink(to:)` named argument at direct call sites (`target`/`root`/`ctx`/`plain`/`external`/`file`/`bin1`) |
| 32 | 3 | `assert` statement body in a `match` arm (`Err(problem) => assert problem.message ...`, `null => assert origins ...`) |
| 14 | 1 | Module constant member access (`parse.DEFAULT_FACILITY` via `use core.lib.syslog_parse as parse`) |
| 5 | 2 | `Path.write_atomic` argument (`module_file.write_atomic(unspelled_module)`, `candidate.write_atomic(source)`) |
| 4 | 1 | `within` expression (`in-place-value-operations.xsh:69`) |
| 4 | 1 | `Path.remove(missing_ok: strict)` argument |
| 1 | 1 | Record update dotted label path (inner script `{...config, build.jobs: 8, ...}`) |
| 1 | 1 | `env.PATH` standard module used as a value (`tests/xsh/stdlib/method_effects.xsh`) |

1,690 rows are the identifier-resolution cluster; the other 3 use a different
`NK_IDENT` detail (`standard module used as a value` and the seedless `within`
word).

## Changes (commit `3cb609e3`)

- `apps/bxsh/src/checker.blood`
  - `Checker.method_call`: the `Path` native-method branches that previously
    ignored their arguments (`exists`/`executable`/`is_dir`/`is_file`/
    `is_symlink`, `remove`/`write_atomic`/`chmod`/`symlink`, `metadata`/
    `stat`/`du`) now walk every argument expression with
    `Checker.method_args_plain`, resolving locals/params and rejecting
    genuinely undefined names. Argument types/names stay as before (no new
    constraints; see Gaps).
  - Match arm statement bodies: arm bodies now use the shared
    `nk_is_stmt_kind` predicate (`core.blood`), so statement arms such as
    `=> assert ...` / `=> fail ...` dispatch to `Checker.stmt` instead of
    falling into `Checker.expr` and leaving their children unchecked.
  - Module constant member access: `Checker.dot_expr` records the resolved
    const function in `ast_aux`/`ast_aux2 = DOT_CONST_FN`; plain const
    identifiers use `IDENT_CONST_FN`.
  - Record update dotted label paths: path-keyed `NK_FIELDINIT` entries
    (`FIELD_KEY_PATH`, set by the parser only when the literal has a spread)
    are validated against the known record chain (`record_path_shape_ok`,
    `record_path_update_ok`); unknown roots, non-identifier path bases such as
    `build[0].jobs`, and dynamic `Any` bases produce
    `check.record-update-field` ("every update target must select an existing
    field through known records"); a dotted path field after a non-leading
    spread produces `check.record-update-base` ("nested record updates require
    one leading record spread"). A dotted path field in a literal expected to
    be `Map` is rejected with `check.record-update-field` rather than silently
    skipping the key expression.
- `apps/bxsh/src/lower.blood`
  - `NK_DOT` lowering calls the recorded module constant function
    (`OP_CALL_FN`) instead of lowering the module name as a receiver.
  - Record literal lowering handles static dotted update paths with nested
    `OP_FIELD_GET`/`OP_MAP_SET` (`record_path_segments`/`record_path_set`);
    `record_path_segments` rejects any component that is not `NK_IDENT`/
    `NK_DOT` and lowering fails closed with `record update path has an
    unsupported component`.
- `apps/bxsh/src/parser.blood` (AST binding-shape fix)
  - `parse_record_literal` tracks dotted label keys written in the dotted
    `TK_IDENT` branch (`FIELD_KEY_DOTTED` transient state, normalized to
    `FIELD_KEY_PATH` when the literal contains any spread and to `0` otherwise,
    also on the comprehension exit). Map literals with dotted expression keys
    and map comprehensions (`{row.name: row.version for ...}`) remain ordinary
    expression keys.
- `apps/bxsh/src/core.blood`
  - `nk_is_stmt_kind` moved here as one shared predicate for checker arm
    checking and lowerer arm lowering; removed the duplicate predicates in
    `checker.blood` and `lower.blood`.
- `apps/bxsh/tests/frontier_ident_tests.blood` (new, 10 tests)
  - Map literal/comprehension dotted keys stay expression keys (check + eval
    capture ordering of `key`/`value`); Path native method argument
    resolution/lowering and MemFs runtime binding; match-arm statement bodies
    (`assert` pass/trap and `fail`); variant/record pattern destructuring in
    an arm `assert`; record update check + `eval_program` with nested values,
    persistence of the original base; module constant member check/lower/eval;
    undefined-name negative controls (Path `symlink(to:)`,
    `remove(missing_ok:)`, match-arm `assert`, plain ident); record update
    negative controls (unknown root, indexed path base, dynamic `Any` base,
    leaf type mismatch, late spread ordering, unannotated and annotated Map
    spreads) asserted via `diag_code` (with name disambiguation only for
    unresolved names).

## Gates (final commit `3cb609e3` / binaries `b3fff3e0`, `d4609be2`)

All commands ran from `<WT>` with
`XDG_CACHE_HOME=TRANSFUSION_CACHE=<CACHE>`, `HOME=<WT>/.work/home`,
`TMPDIR=<WT>/.work/tmp`, `BLOOD_COLOR=never`.

| Gate | Command | Result |
| --- | --- | --- |
| Build | `sh bootstrap-chain.sh dev-apps-build` (shared cache) | `dev-store HIT 5e9418e7…`, `bxsh.main`/`bxsht.main` `ok:true`, wrapper ok |
| Workspace check | `stage4 --db .work/chain/db-ident-check --json check` in `.work/chain/apps-ws` with `BLOOD_STD_STORE=.work/chain/dev-std-store`, `BLOOD_OBJ_CACHE=0` | `ok: true`, `diagnostics: []` (0 diagnostics) |
| bxsh tests (uncached) | `stage4 --db .work/chain/db-ident-test --json test bxsh` with `BLOOD_NO_VERDICT_CACHE=1` | picked 141, executed 141, cached 0, passed 141, failed 0, skipped 0, refused 0, exit 0 (fresh DB `db-ident-test3`; 131 main tests + 10 frontier_ident) |
| S1 oracle | `python3 scripts/oracle.py verify --reference-dir <MAIN>/.work/ref --candidate-dir .work/chain/out --reference-record apps/bxsh/compat/reference/reference-set.json --build-record receipts/oracle/build/reference-build.json …` | `pass: true`, `problems: []`, verdicts `{"match": 7}` |
| x12a oracle | same with `--selection apps/bxsh/parity/x12a-selection.tsv`, `--reference-record receipts/TRF-23/reference-set.json` | `pass: true`, `problems: []`, verdicts `{"match": 2}` |
| x10cli argv oracle | same with `--selection apps/bxsh/parity/x10cli-argv-selection.tsv`, `--reference-record receipts/TRF-39/argv-reference-set.json` | `pass: true`, `problems: []`, verdicts `{"match": 12}` |
| Protected scoped sweep | `python3 scripts/frontier.py run --candidate .work/chain/out/xsht --candidate-xsh .work/chain/out/xsh --source <MAIN>/.work/xsh-ref --file <each of the 100 protected files> --baseline apps/bxsh/compat/frontier/baseline.json --out-dir .work/frontier/ident-protected --jobs 4 --timeout 10 --memory-mb 512` | on `99880370`/`ccb851d0`: 1024 tests, matched 379, refused 0, differ 645; protected count 340, matched **340**, regressed `[]`, problems `[]` (first attempt hit only the known boot-clock millisecond flake; clean retry elapsed 333.7 s) |
| Full strict sweep (no `--baseline`) | `python3 scripts/frontier.py run --candidate .work/chain/out/xsht --candidate-xsh .work/chain/out/xsh --source <MAIN>/.work/xsh-ref --out-dir .work/frontier/ident-full --jobs 8 --timeout 10 --memory-mb 512` | not re-run on `99880370`; previous merged tree (`fe69c4f1`, `92ffa2c5`): elapsed 1466.3 s, 1,235 files / 17,829 tests, matched **664** (all passed), refused 14,370, differ 2,795, problems `[]`, all 340 protected ids `match` |

On the `99880370` merge the first protected attempt hit only the known
pre-existing timing flake,
`core/tests/test-boot-clock.xsh::test_the_live_boot_clock_is_ahead_of_the_process_monotonic_origin`
(`assert boot.ns > stamp.ns`; candidate `time.monotonic`/`boottime` in
`evaluator.blood` reads millisecond file mtimes, so the two probes can land in
the same millisecond; reproduced in direct runs). Retrying the protected sweep
(clean retry 340/340, regressed `[]`). Oracles on `99880370` passed on the
first attempt (S1 7/7, x12a 2/2, argv 12/12).

## Before / after

| Metric | Before (main `5d8e47a6` baseline) | After (final full sweep) |
| --- | ---: | ---: |
| strict matched (full sweep, `fe69c4f1`) | 340 | 664 |
| `NK_IDENT: identifier was not resolved by the checker` | 1,690 | 34 on merged tree (4 on pre-merge lane `3cb609e3`) |
| all `NK_IDENT` detail rows | 1,693 | 40 on merged tree (5 pre-merge) |
| `refused/lower.unsupported` | 5,498 | 8,530 (merged tree; other lanes changed lowering/checker reachability) |
| protected matched | 340 | 340 |

`NK_IDENT` on the merged tree is 40 rows (34 `identifier was not resolved`,
6 `standard module used as a value`/related): the pre-merge lane cluster is
down to the unresolved `within` expressions (`in-place-value-operations.xsh`
4, `signal-hook-pipelines.xsh` 6) and `env.PATH`; the remaining ~30 rows are
`when`-guard expression statements newly exposed by the merged lanes' progress
(`signature-cli.xsh`, `getcap.xsh`, `mkfifo.xsh`, `mknod.xsh`, `setcap.xsh`,
`full-inference-callable-relays.xsh`). Those were not in the base cluster and
are parser gaps (the expression-statement branch of parse_item does not call
`maybe_guard`), recorded below.

`refused/lower.unsupported` falls only slightly in first-cause rows because
1,688 of the 1,693 NK_IDENT rows move to the next unimplemented construct in
the same bucket rather than to a match: 1,532 `core/tests/support/uu.xsh` rows
and the direct `symlink` files now stop at `NK_CALL: standard module call is
not lowered` (`uu.xsh:99` `json.encode`, etc.), while match-arm/module-const
rows move to other constructs or outcomes.

## Negative controls

`apps/bxsh/tests/frontier_ident_tests.blood` executed inside the 101-test
suite and covers:

- `missing_target` in `fp"x".symlink(to: fp"{missing_target}")` still yields
  `check.unresolved-name` naming `missing_target`; same for `missing_flag` in
  `remove(missing_ok: missing_flag)`, `missing_arm` in a match-arm `assert`,
  and plain `missing_ident`.
- Record update paths: `{...config, missing_root.jobs: 8}`, `{...config,
  build[0].jobs: 8}`, `{...dynamic, build.jobs: 8}`, `{...m, row.name: 1}` and
  `{...m, missing.name: 1}` typed as `Map[Any]` yield
  `check.record-update-field`; `{name, ...config, build.jobs: 8}` yields
  `check.record-update-base`; `{...config, build.jobs: "many"}` yields
  `check.type-mismatch`.
- Runtime controls: match-arm assert bodies trap for a false assertion and pass
  for a true one; `fail` arms lower and run; path `symlink(to:)`/
  `remove(missing_ok:)` run on MemFs and return `EVAL_OK`; record updates read
  back updated nested fields and keep the base record unchanged; module
  constant access executes its resolved const function; map literal keys
  evaluate in source order (key before value).

## Standards gate

`standards select --base 5d8e47a6` selected `executable-contracts`,
`os-boundaries` and `typed-values`. `standards gate` reviewed each revision
and its must-fix findings were folded:

- `e0f81a7a`: record path lowering fallback, record-update test not executing
  and unchecked path bases -> added path validation, `check.record-update-field`
  diagnostics, runtime record-update test, negative controls.
- `1aefcd42`: `ast_aux2` literal selector for const functions ->
  `DOT_CONST_FN`; duplicated statement-kind predicates -> shared
  `nk_is_stmt_kind`; diagnostics assertions use `diag_code`.
- `f0f04775` / `63423d5f`: dotted-key path inference from leading-spread
  position -> parser tracks any spread, non-leading spread updates emit
  `check.record-update-base`, Map-expected dotted path fields rejected; named
  `IDENT_CONST_FN`, `FIELD_KEY_DOTTED` and normalization for comprehensions;
  added tests for spread ordering, Map spread and `fail` arm bodies.
- `3cb609e3` (final): no must-fix. Considers left as follow-ups (not applied
  to avoid further churn): local Vec instead of transient `FIELD_KEY_DOTTED`
  AST state; simplifying `record_path_update_ok` to reuse
  `static_label_type`; a typed enum for `ast_aux2` resolution modes;
  typed diagnostic-code IDs; method argument name/type validation in
  `method_args_plain`; and a no-spread dotted key in record position
  (`let x: IdentConfig = {build.jobs: 8}`) which the checker accepts while
  lowering fails closed at `NK_IDENT` (pre-existing behavior; add
  `check.record-update-base` later).

## Files changed

- `apps/bxsh/src/checker.blood`
- `apps/bxsh/src/core.blood`
- `apps/bxsh/src/lower.blood`
- `apps/bxsh/src/parser.blood`
- `apps/bxsh/tests/frontier_ident_tests.blood`
- `receipts/frontier-ident/README.md`

## Gaps / deferred

- `within` expression (4 rows `tests/xsh/in-place-value-operations.xsh` + 6
  rows `tests/xsh/signal-hook-pipelines.xsh` on the merged tree): the parser
  does not build a `within` construct; bare `within` parses as an identifier
  and the checker leaves it unresolved, so lowering still fails closed with
  `NK_IDENT`. Implementing it needs a new parser AST node and evaluator
  deadline support (`evaluator.blood` is outside this lane).
- `when` guard on expression statements (newly exposed on the merged tree:
  `signature-cli.xsh`, `getcap.xsh`, `mkfifo.xsh`, `mknod.xsh`, `setcap.xsh`,
  `full-inference-callable-relays.xsh`): `parse_item`'s expression-statement
  branch does not call `maybe_guard`, so the trailing `when` parses as a
  separate `NK_IDENT` statement that the checker tolerates as a keyword and
  lowering fails closed. Pre-existing and newly reachable after the merged
  lanes advanced those files; left as a parser follow-up.
- `env.PATH` standard module value access (1 row,
  `tests/xsh/stdlib/method_effects.xsh`): fails closed with
  `standard module used as a value is not lowered`; a stdlib/runtime surface
  gap, not an identifier binding gap.
- `uu.xsh`/direct symlink tests now fail closed at
  `NK_CALL: standard module call is not lowered` (`json.encode`, etc.), a
  separate lowering lane's cluster; not suppressed here.
- Top-level `let` reads inside callables remain pre-existing lowering behavior
  (checker marker 6 collides with host args); changing it strictly regressed
  two protected `tests/xsh/spec/durations.xsh` ids, so it was left untouched.
- `Path` method named-argument names and argument types are not checked by
  `method_args_plain` (only resolved); evaluator fallbacks still apply.
- No-spread dotted key in a record literal is checker-accepted and fails closed
  at lowering with `NK_IDENT`; reference rejects at check.
- `time.monotonic`/`boottime` in `evaluator.blood` use millisecond file mtimes,
  making the protected `test-boot-clock` id flaky (pre-existing; outside
  this lane's files).
- macOS arm64 only; no Linux/musl/ELF qualification was run or claimed.
