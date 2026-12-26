# Repomod check-stage pipeline, computed defaults, std signatures and empty-list locals (repomod-check-pipeline, macOS arm64)

## Scope

- Host and target: macOS arm64 (`Darwin/arm64`, macOS 27.3 build 26C62,
  kernel `27.3.0`, Apple clang 21.0.0) only. Linux, musl and ELF are unrun
  and unqualified.
- Lane `lane/repomod-check-pipeline` on base `origin/main`
  `745b22cfa426904d902d67eed2e7b61033511e53` (PR #56 merged), merged with
  `origin/main` `892df001772627832ae0c8f973bd30af4a4d5b60` (PR #58
  repomod-check-typing + frontier-ident). The merge conflict was one
  `assign_stmt` open-local refinement block in `checker.blood`; it was
  resolved keeping main's `Option[got]` wrapping and this lane's checker and
  lowered `loc_ty` update. No source or semantic pin changed; no `TODO.md`,
  `docs/roadmap.md`, `locks/`, `provenance/`, `upstream/`, `bootstrap/`,
  `scripts/`, `build.xsh` or existing receipt edit.

## Files changed

- `apps/bxsh/src/checker.blood`
- `apps/bxsh/src/core.blood`
- `apps/bxsh/src/parser.blood`
- `apps/bxsh/tests/repomod_check_pipeline_tests.blood`
- `receipts/repomod-check-pipeline/README.md`

The merge of `origin/main` also brings unchanged main-side changes to
`apps/bxsh/src/lower.blood`, `apps/bxsh/tests/fail_closed_tests.blood`,
`apps/bxsh/tests/frontier_ident_tests.blood`,
`apps/bxsh/tests/repomod_check_typing_tests.blood`,
`receipts/frontier-ident/README.md` and
`receipts/repomod-check-typing/README.md`.

## General rules implemented

- **Pipeline element types**: `map`/`par-map` carry the callable return type
  (block or named pure function); `where`, `sort`, `sort-by`, `unique-by`
  preserve the input element type; `flat-map` flattens a list-returning
  callable; `group-by` returns `List[Record]` with `key` and `items` fields;
  `each` is terminal (`Unit`); `take`/`drop`/`repeat`/`shuffle`/`tee` preserve
  the element type. Stage block parameters are typed from the input element
  rather than `Any`, so callback bodies get concrete record/string types.
  `collect` accepts `List`, typed `Set` and typed `Stream` inputs and returns
  `List[elem]`.
- **Typed collections (`Set[T]` / `Stream[T]` and `set.from`)**:
  `Set[T]` resolves to a builtin collection record carrying its element type
  in the type payload. `set.from(list)` infers `Set[element]`, `set.empty()`
  takes its element from the expected `Set[T]` context, `add`/`remove` check
  the element and return `Set[T]`, `to_list()` returns `List[T]`, and `for`
  iteration / membership / `collect` see the element type. Type names,
  equality and shallow equality are payload-aware for builtin collections.
- **Computed default parameters**: a new `resolve_defaults` pass runs after
  top-level binding prepass and before CLI validation. It type-checks every
  parameter default, infers unannotated computed defaults (`helper()`,
  method chains such as `p"x".parent()`, top-level consts) into the parameter
  type, and rejects annotated defaults whose value type disagrees with the
  annotation. Defaults still cannot reference earlier parameters (reference
  `check.unresolved-name`). CLI entry parameter validation is deferred until
  after default resolution, fixing computed CLI defaults such as
  `catalog = catalog_file()`.
- **Empty-list locals**: list literals with an open/inferred expected element
  type refine from their element expressions (and spreads); plain assignment
  and `+=` refine an open local list slot (both checker locals and lowered
  local types) from the assigned list type. `chunks += ["ab"]` now makes
  `chunks` `List[Str]`, so slicing/comparison and later uses preserve `Str`.
- **Standard/host signatures**:
  - `path.absolute(path: Path) -> Result[Path, Error]` module signature;
    `Str` literals coerce to `Path` in that argument context.
  - `process.script_path() -> Result[Path, Error]` was already aligned on the
    base build and is covered by a probe/test.
  - `regex.compile(...).matches/captures/find/replace` dispatch through
    `Result[Regex, Error]` to the `Regex` method result (unwrapped, matching
    the reference); `regex.compile` expects a `Str` pattern.
  - `Result[Path, Error]` method calls (`normalize`, `parent`, ...) forward
    to `Path` methods and return the Path method result.
  - `Bytes.sha256/sha512/sha1/md5` return `Digest`.
  - `FsRoot` path parameters (`children`, `read_text`, `write_atomic`,
    `write`, `stat`, `exists`, `mkdir`, ...) expect `RelPath`, so an inline
    `.require()?` receives its target from the argument context; `FsRoot`
    `follow_symlinks`/`max_entries`/`ordered` options are typed.
  - `FsRoot.children` returns `Result[FsRootChildrenResult, Error]` with
    recorded fields `children: List[Path]`, `enumeration_succeeded: Bool`,
    `errno: Int?`, `error_kind: Str?`, `state: Str`.
  - Builtin `YamlNode`/`YamlSourceNode` records and `yaml.compose`,
    `yaml.source`, `yaml.decode`, `yaml.encode`, `yaml.read`, `yaml.write`
    signatures are modeled for the check stage (pre-ensured before record
    field registration so lazily created record fields cannot interleave in
    the field arena).
- **Result if-let patterns and wildcard**: `if let Ok(..)` / `Err(..)` /
  `Some(..)` patterns match the scrutinee `Result`/`Option` type instead of
  its already-unwrapped payload, so bound variables get the payload type.
  The wildcard identifier `_` always types as `Any` instead of reading a
  local `_` binding (pipeline call holes such as `render(_, ...)`).
- **Enum tail after earlier returns**: statement-position `if` now parses as
  a complete statement (no trailing `.Variant` attached as a postfix on the
  `if`). A leading-dot `.Code` tail after earlier `return`s becomes a
  separate `NK_ENUM` expression statement and receives the declared return
  type as expected context, resolving the variant. `dependency_loc_view`
  `kind_of` and `cli.xsh`-style enum tails now type-check.

## Inputs and digests

- Dev-store entry identity
  `5e9418e7aad93f581ccfa2e62e9f1ac3c62b936e1dc39af84679fa0d7eeedb1c`
  (HIT, verified by `dev-apps-build`).
- `<ENTRY>/stage4` 45,679,059 B sha256
  `c3ee21e946aedfb12469d5bb210bc942593ff98e915c6a04df65faba6e66e348`;
  sealed std-store manifest sha256
  `345972e6124c3c35dcfa9df5095890a7af920673349419a5362148a933efc83d`;
  `sysroot.k2` 9,295 B sha256
  `76653b87d6afc0ea716b385377d17257d6b012ccf1c10673d25b5f5ae229786a`.
- Merged-tree candidate (merge with `892df001`): `xsh` 1,995,248 B sha256
  `ae82175c255763bd7fea6492f839bd810e6be0cdddfae40a95253a1b07a92ff8`;
  `xsht` 2,243,521 B sha256
  `6cd9ce79784a9011852c063d0e415bd93789a3a0dc8b507223cc1f879c7967b0`.
  (Pre-merge lane build: `xsh` 1,978,688 B sha256
  `fc69bbd0ee7e1bb473f7b196ea1c7dae86c82be3103483bc942ce4f3b2f065db`;
  `xsht` 2,226,945 B sha256
  `550b2725febd2bbf9629c3ef1faad3d79d9d2c762280828908728efbe9863103`.)
- Reference Rust XSH `xsh` 48,232,880 B sha256
  `8e73634a55cc904b7373f4cebe94939064c84646c6436ae6e8dfac010259352c`.
- Pinned Repomod inputs exported offline with `git archive` into
  `<WT>/.work/tmp/repomod/source`: Stuff
  `3bc0b34cddd332c4b0ceaaaa334e0fff2b743068` tar sha256
  `0edcfdf576c2a78d36c29b2c5449997f54ae106b65ba2ccb2a41d7b1b59d50a5`;
  Buildlib `57aabfcf3b933e810193cf271f84a95f17e5ae0f` tar sha256
  `3318e3f8bbfff0dc153d3b7c443db5d6f0b7eda9058569150d1a91214f6b622e`;
  `xsh/repomod/cli.xsh` 36,169 B sha256
  `34a725990c23b372c76b9eb5dc49ddc87c286b169f39e254138392ddedff0bb4`;
  `fleet/catalog.toml` sha256
  `2daf0d2344b2fd1185a981cd8968cf31390d8a87c7627a0c3283ff63f4ea00b6`;
  `fleet/policy/owned-substitutes.toml` sha256
  `8f4ef7f32c4c4a142a75198918eb957c8007434ce5ba02bce777dd8e7ffb252e`.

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
  "$ENTRY/stage4" --db "$PWD/.work/tmp/db-test-final" --json test bxsh)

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

- Merged-tree `dev-apps-build`: dev-store HIT identity `5e9418e7...`,
  `rc=0` (build log total 58 s), built `xsh` and `xsht`. (Pre-merge lane
  build was the same HIT with total 67 s; one earlier merge-build invocation
  hit a transient host_refused missing scratch `.ll` and was retried once.)
- stage4 `--json check` (fresh DB, merged tree): `ok: true`, 0 diagnostics.
- stage4 `--json test bxsh` (fresh DB, `BLOOD_OBJ_CACHE=0`, merged tree):
  `picked 147, executed 147, cached 0, passed 147, failed 0, skipped 0,
  refused 0, omitted 0, ok true, exit_code 0` (141 main 892df001 including
  10 `frontier_ident_tests` + 8 `repomod_check_typing_tests`, plus 6 new
  `repomod_check_pipeline_tests`). Pre-merge lane run was 129/129.
- S1 oracle (merged tree): `pass: true`, `problems: []`, `warnings: []`, 7/7
  `match`.
- x12a parity selection (merged tree): `pass: true`, `problems: []`,
  `warnings: []`, 2/2 `match` after one retry (first attempt hit a transient
  `invalid-reference` setup flake).
- x10cli argv selection (merged tree): `pass: true`, `problems: []`,
  `warnings: []`, 12/12 `match`.
- Strict protected-340 sweep (`scripts/frontier.py run --candidate
  .work/chain/out/xsht --candidate-xsh .work/chain/out/xsh --source
  <MAIN>/.work/xsh-ref --reference-dir apps/bxsh/compat/reference/native
  --timeout 10 --memory-mb 512 --jobs 4 --baseline
  apps/bxsh/compat/frontier/baseline.json` with the 100 `--file` flags
  derived from the baseline protected ids):
strict-v1, 100 files, 1,024 tests in scope,
  elapsed 322.40 s, `matched 380` (all passed), `differ 644`, `refused 0`,
  `problems []`; **protected 340/340 matched, regressed []**. The known
  live boot-clock timing flake did not fire on this merged run (pre-merge
  lane sweep had 339/340 with only that flake).
- Standards gate: `standards select --base 745b22cf` (and `--base
  892df001` on the merged tree) selected `executable-contracts`,
  `os-boundaries` and `typed-values`. Per the
  delegated-worker path these were checked directly against the diff:
  behavioral guarantees live in the executed stage4 `test bxsh` suite with
  positive and negative controls; no new OS/filesystem operation was added
  (the checker only types host APIs, and FsRoot member-name dispatch mirrors
  the reference std API without touching the host boundary); added string
  comparisons are source identifier dispatch in the type checker for builtin
  record/method/module names, not closed-set record fields, outcome messages
  or stderr decisions.

## Repomod probe before/after

Probe command (same module graph/config as `run_repomod.py`; run from the
staged Stuff root):

```sh
cd <STUFF> && REPOMOD_CATALOG="$PWD/fleet/catalog.toml" <candidate-xsht> \
  check xsh/repomod/cli.xsh
```

- Base main `745b22cf` (pre-merge): exit 2, **581** diagnostics; first
  `check.cli-entry` at `cli.xsh:3:1`; first non-cli-entry
  `check.display-conversion` at `cli.xsh:760:30` (`row.repository` `Any`).
- Pre-merge lane build: exit 2, **342** diagnostics; first and first
  non-cli-entry `check.display-conversion` at `cli.xsh:760:30`.
- Main `892df001` baseline measured with `<MAIN>/.work/chain/out/xsht`
  (same command): exit 2, **470** diagnostics (302 display, 106
  type-mismatch, 31 cli-entry, 13 unknown-field, 13 slice, 3 unknown-method,
  2 require-target); first block `check.cli-entry` at `cli.xsh:3:1`; first
  non-entry `check.type-mismatch` at `cli.xsh:920:30`; first display at
  `cli.xsh:937:33`. The sibling check-typing receipt reports 475 for its
  pre-parser-merge tree; the 5-diagnostic difference is the parser/ident
  merge on main.
- Merged tree (this lane + `892df001`): exit 2, **235** diagnostics; first
  block and first non-cli-entry block `check.display-conversion` at
  `cli.xsh:937:33` (`io.write_stderr(f"repomod: {problem.message}\n")`,
  `Any`).
- Per-code deltas, measured `892df001` -> merged: `check.display-conversion`
  302 -> 204 (-98); `check.type-mismatch` 106 -> 29 (-77);
  `check.cli-entry` 31 -> 0 (-31); `check.slice-type` 13 -> 2 (-11);
  `check.unknown-field` 13 -> 0 (-13); `check.unknown-method` 3 -> 0 (-3);
  `check.require-target` 2 -> 0 (-2); 470 -> 235 (-235 total). From this
  lane's own pre-merge 342 -> merged 235: display 223 -> 204 (-19),
  type-mismatch 85 -> 29 (-56), slice 7 -> 2 (-5), total -107 (the rest is
  main's flow-typing lane arriving with the merge). A cell-by-cell
  code+location comparison against both the `892df001` and 342 profiles
  shows no new or increased location.
- Gap probes (`receipts/D10/repomod-rerun/gap-probes.json` sources):
  `collect_set` check exit 0 (was exit 2 `check.type-mismatch` collect);
  `default_param` check exit 0 (was exit 2 `expected Int, found Str`);
  `script_path` check exit 0 (already aligned on base); `regex_compile_matches`
  check exit 0 (was exit 2 unknown method `matches`); `path_absolute` check
  passes with `Result[Path, Error]` typing, but candidate lowering still
  reports `lower.unsupported` "standard module call is not lowered" because
  the `path` module has no runtime dispatch in this check-stage slice.

## Negative controls

All controls are executed by `stage4 --json test bxsh` in
`repomod_check_pipeline_tests.blood`; every rejection requires the rendered
diagnostic to contain the expected code/detail, so none passes vacuously.

- `repomod_check_pipeline_element_types`: `sort-by`, `map`, `where`,
  `par-map`, `flat-map`, `sort`, `each` and `group-by` reject assigning a
  concrete element/result to the wrong type (`expected Int, found Str`,
  `expected Str, found Int`, `expected Int, found Unit`,
  `expected Str, found List[Record]`); positive checks display concrete
  element types.
- `repomod_check_pipeline_collect_set_and_iteration`: `set.from(...) |> collect()`
  rejects `Int` from `List[Str]`; `for x in Set[Str]` rejects `Int` from
  `Str`; `s.add(1)` rejects `expected Str, found Int`; annotated
  `Set[Str] = set.empty()` and `s.to_list()` check.
- `repomod_check_pipeline_computed_defaults`: computed `Path` default
  rejects `let bad: Int = base` (proves inferred `Path`); annotated default
  mismatches reject `expected Int, found Str` and `expected Str, found Int`;
  earlier-param default rejects `check.unresolved-name`; computed CLI
  default `catalog = catalog_file()` checks with no `check.cli-entry`.
- `repomod_check_pipeline_empty_list_locals`: `var chunks = []; chunks +=
  ["ab"]` rejects `let bad: Int = chunks[0]` (`expected Int, found Str`) while
  slicing/comparison and plain `xs = ["a", "bb"]` assignment check.
- `repomod_check_pipeline_std_signatures`: `path.absolute` rejects `Int`
  from `Result[Path, Error]`; `regex.compile(...).matches("a")` rejects
  `Int` from `Bool`; `find` rejects `Int`; `FsRoot.children` rejects
  `Result[Int, Error]` (`expected Int`); `root.write_atomic`/
  `root.read_text` with `.require()?` check while standalone `fp"x".require()?`
  rejects `check.require-target`; `yaml.compose` node `.text` rejects `Int`
  from `Str`; `if let Ok(items) = raw.require(List[Str])` rejects `Int` from
  `List[Str]`.
- `repomod_check_pipeline_enum_tail_expected`: `kind_of` with `.Code` after
  earlier `return`s checks and has zero `NK_DOT` nodes (parser separates the
  tail); `.Nope` tail rejects `check.unknown-variant`; second `.Code` return
  checks.

## Gaps and deferred work

- Remaining 235 merged `cli.xsh` diagnostics are outside this slice: 204
  `display-conversion Any` mostly from `Any`-typed `problem.message` in
  error handlers and untyped `Map`/`Any` fields (`cli.xsh:937/976`,
  `checkout.xsh:170`, `ownedpolicy.xsh:263`); 29 `type-mismatch` including
  `rule.xsh:740/733` (`Policy` vs structurally identical `Policy`),
  `action_graph.xsh:63` `yield @... ?? []`, `run.capture` stdin redirection
  root typing (`command_scan.xsh:202`, `python_network.xsh:282`,
  `generated_artifacts.xsh:99`, `git_tree.xsh:110`), `status.xsh`/
  `dispatch.xsh` same-name module identity mismatches, and `dependency_*`
  map/value mismatches; 2 `check.slice-type` at `checkout.xsh:167`
  (`problem.message` `Any` slicing).
- Not implemented in this slice: `check.stream-terminal-stage` (following
  `each` with `collect` reports collect's input error instead of the
  reference terminal-stage code); unanchored `set.empty()` reports a
  downstream type mismatch instead of `check.local-inference`; `first`/`min`/
  `max` pipeline results still differ from reference `Result[..]` shapes;
  suffix/operator `check.ambiguous-grouping` on ungrouped `if`/`match`
  expressions; `.Variant` without expected context is still accepted
  (`check.inferred-variant` not implemented); direct record patterns on
  `Option` remain over-permissive.
- `path.absolute` and the YAML module signatures are typed at the check
  stage only; neither module has runtime lowering/evaluator dispatch added
  here (`std_module_has_runtime` unchanged), and `Result[Regex]`/
  `Result[Path]` method forwarding was verified at check/lowering, not by
  runtime execution. These remain for the runtime/eval lane.
- The full strict 17,829 sweep was not run (only the 100-file/340-protected
  strict scope). Linux/musl/ELF qualification is deferred and unrun.
