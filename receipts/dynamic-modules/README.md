# dynamic-modules — dynamic `module.load`, cross-program contracts, module diagnostics

Scope: **macOS arm64 only** (Darwin arm64). Branch `lane/dynamic-modules` from `origin/main`
`9bc499bcb48c61165b8cfe5236262b8864ba3535`. No edits to `upstream/`, `locks/`,
`scripts/frontier.py`, `scripts/bootstrap-chain.sh`, `docs/roadmap.md`, or `TODO.md`.
Base strict-v2 baseline: `apps/bxsh/compat/frontier/baseline.json` (12,958 ids).

## Root cause

The candidate only implemented compile-time-literal `module.load(p"..." | "...")` paths:
`loader.blood` `preload_literal_module_loads` loaded those modules into the caller Program and the
checker emitted `CK_CALL_MODULE_LOAD` → `OP_LOAD_MODULE`; every non-literal path (or a literal path
whose preload failed) fell through to `call_module_core`, whose default branch set
`EVAL_UNSUPPORTED: "unsupported module call module.load"`. That caused 15 direct `bxsh.unsupported`
rows in `tests/xsh/stdlib/module.xsh` plus dozens of `test.expect` child failures in the module
contract/generalized/parameter files where scripts load modules through `Path(args[0])`,
`module.load(module_file)`, or `fp"{root}/..."`.

Even for preloaded literal modules, the loading module's code/types lived in the caller Program, so
`module.load` could not compile/reload a changed file at runtime, `module.load` diagnostics were
caller diagnostics instead of `module-load` causes, and `.require(Contract)` only compared
same-program signatures (`xa_fn_contract_mismatch`) with no callable-field `req_value` support.

## Implemented semantics

- **Checker** (`checker.blood`): `module.load(expr)` accepts any Path/Str expression. Literal paths
  that were preloaded keep the static `CK_CALL_MODULE_LOAD` shortcut (aux = module id); otherwise
  the node is typed `Result[Any, Error]` and lowered dynamically (aux = NONE).
- **IR/lowering** (`ir.blood`, `lower.blood`): new `OP_LOAD_MODULE_DYN = 167` taking the path
  register, verified by `verify_program`, emitted for non-preloaded paths.
- **Dynamic compilation/evaluation** (`evaluator.blood`):
  - `Machine.dyn_load_module` resolves the path (absolute, else current cwd), reads the source,
    compiles an isolated `Program` with `xa_nested_load_use_items` (importer directory,
    `XSH_MODULE_PATH` overlay / config roots, `parse.module-cycle` edge diagnostics,
    `parse.module-load` wrapper for an imported file with parse errors, full path display names),
    runs parse/check/top-level/undocumented-export/lower/verify, registers the Program in
    `Store.dyn_progs` with a program tag, initializes imported module scripts in reverse order and
    the entry module script, and builds the export map with program-tagged closures. Initialization
    failures and cycles propagate a Result Err whose message keeps the runtime cause.
  - `Machine.dyn_load_module_inner` also handles self-load and nested import cycles
    (`module-cycle`) and rejects forbidden top-level module forms (`check.module-top-level`,
    `check.signal-hook-module`) and undocumented exports (`undocumented exports`).
  - `loader.blood` literal preload now probes the module first and skips preloading when the
    module has parse errors, forbidden top-level forms, undocumented exports, or a literal
    self-load; those cases go through the runtime dynamic path so errors are `module.load` Result
    errors rather than caller compile errors.
- **Cross-program callbacks** (`value.blood`, `evaluator.blood`): closures carry their owning
  program tag (`Store.new_closure_tagged`, `Store.closure_prog`, closure `f3`); `Machine` tracks
  `main_prog`, `cur_prog`, `main_roots`, `dyn_roots` and swaps top-level let roots on program entry
  (`enter_prog`/`leave_prog`); `OP_CALL_VALUE`, `OP_CALL_VALUE_SPREAD`, `OP_LOAD_MODULE` inside a
  dynamic program, and `x12a_call1` dispatch to the owning Program (`prog_select`, call helpers).
  `OP_LOAD_MODULE` builds exported closures tagged with the current program.
- **Cross-program contract checking** (`x12a_std.blood`): `xa_contract_ty_fits_x`,
  `xa_param_fits_x` (top-level `Any` parameter rules: ground parameters admit `Any`, callable/module
  parameters do not, nested `Any` is strict), `xa_fn_contract_mismatch_x`, callable `req_value`,
  and callable/unexpected-export rendering from the closure's owning Program. Same-program
  `x12a_require_module_contract` keeps its existing path for static modules.
- **Diagnostics**: `Program.render_diag_causes` (compact `file:line:col: code: message (label)`),
  `render_diag_causes_check` (imported-module causes before entry-module causes), parser `p_diag`
  labels attach the message, map field-missing traps report ``missing-field `key` ``, and runtime
  error reports keep the originating program/span so loaded-module error locations print the
  module path, line/column and source line.
- **Regression test** (`apps/bxsh/tests/runtime_module_load_tests.blood`): literal fixtures now
  document exports; `runtime_module_load_dynamic_path_loads_exports` covers dynamic path load +
  `.require(Contract)` + call through a program-tagged closure.

## Before/after — targeted frontier

Baseline `apps/bxsh/compat/frontier/baseline.json` (strict-v2). Command (from the worktree):

```sh
env HOME="$PWD/.work/home" TMPDIR="$PWD/.work/tmp" BLOOD_COLOR=never \
  python3 <MAIN>/scripts/frontier.py run \
  --candidate "$PWD/.work/chain/out/xsht" --candidate-xsh "$PWD/.work/chain/out/xsh" \
  --source <MAIN>/.work/xsh-ref \
  --baseline <MAIN>/apps/bxsh/compat/frontier/baseline.json \
  --file tests/xsh/stdlib/module.xsh \
  --file tests/xsh/module-contract-types.xsh \
  --file tests/xsh/module-generalized-exports.xsh \
  --file tests/xsh/module-contract-parameters.xsh \
  --file tests/xsh/checker-modules.xsh \
  --file tests/xsh/module-returned-callables.xsh \
  --file tests/xsh/project-module-path.xsh \
  --jobs 1 --timeout 300 --memory-mb 8192 --out-dir "$PWD/.work/tmp/f6"
```

| File | Baseline match/differ | After match/differ |
| --- | ---: | ---: |
| `tests/xsh/stdlib/module.xsh` (84) | 8 / 76 | 52 / 32 |
| `tests/xsh/module-contract-types.xsh` (17) | 0 / 17 | 0 / 17 |
| `tests/xsh/module-generalized-exports.xsh` (16) | 0 / 16 | 4 / 12 |
| `tests/xsh/module-contract-parameters.xsh` (11) | 0 / 11 | 3 / 8 |
| `tests/xsh/checker-modules.xsh` (29) | 12 / 17 | 12 / 17 |
| `tests/xsh/module-returned-callables.xsh` (11) | 3 / 8 | 10 / 1 |
| `tests/xsh/project-module-path.xsh` (10) | 2 / 8 | 2 / 8 |
| **Total (178)** | **25 / 153** | **83 / 95** |

`protected`: `count 12958`, `in_scope 25`, `matched 25`, `regressed []`; `problems []`.
(Note: `--file` runs only the 25 baseline-matching protected rows in these files; no baseline
protected row regressed in the run.)

## Verification

- Build: `env ... sh bootstrap/buildlib-tasks build.xsh run apps/build` — store HIT identity
  `23bbda29cabbb774133e1eae8dc5eb7200ef6efbce6c4a430de88f5794247ca0`, both `check` stages
  `"ok": true`, zero diagnostics; final binaries `.work/chain/out/xsh` and `.work/chain/out/xsht`.
- Candidate `check`: `stage4 --db <chain>/db-dynamic-check2 --json check` over the apps workspace
  → `ok: true`, `diagnostics: []`, rc 0 (packages `bxsh`, `bxsht`, `compress`, `formats`,
  `unicode`, `xz`).
- Candidate `test bxsh`: `stage4 --db <chain>/db-dynamic-test2 --json test bxsh` → `ok: true`,
  `passed: 430`, `failed: 0`, `skipped: 0`, `executed: 430`, `refused: 0`, `exit_code: 0`, rc 0
  (absolute `HOME`/`TMPDIR` under `.work/chain/{home,tmp}`; relative `..` paths are rejected by
  Blood's HOME check).
- Oracles (candidate dir `$WT/.work/chain/out`, all rerun on the final binaries): s1 `7/7` match,
  x12a `2/2` match, argv `12/12` match, `problems: []` for all three.

## Rows still differing and why

- `module-contract-types.xsh` (17): `UInt`-vs-`Int` signedness/returns and stream contract
  exports (candidate maps `UInt` to `Int` and does not model stream item contracts), plus static
  contract checks (`let m: Contract = module` and `exact module` static rejection) which are not
  implemented in the checker.
- `module-generalized-exports.xsh` (12) and generalized rows in `module.xsh` (~14): reference
  specializes generalized/untyped callbacks and retained phantom schemas per contract/owner;
  candidate compares unspecialized signatures and does not track phantom type arguments or
  cross-program schema identities.
- `module-contract-parameters.xsh` (8): rows mix static `let m: C = module` contracts with dynamic
  checks; static module-namespace contract checking and retained-schema admission are missing.
- `checker-modules.xsh` (17): module doc-comment diagnostics (`check.missing-module-doc`,
  `check.missing-public-doc`, orphaned/duplicate docs), module shadowing/alias diagnostics, and
  `frontend-stats` command are not implemented in candidate `xsht check`.
- `project-module-path.xsh` (8): configured module-root/`check.unknown-module` diagnostics and
  `xsht` command behavior outside `module.load`.
- Remaining `module.xsh` rows: static namespace/contract checks and `exact` static checks;
  imported error facets (`helper.Temporary` user facets); default-argument evaluation order
  (contract defaults lowered at call site instead of implementation defaults in the module frame);
  `p.get` map-like namespace calls; deep recursion (`call depth exceeded` at max depth 128 vs the
  reference's 10000-deep shared frame machine); prepared-module cache/reuse trace and one extra
  initializer execution; `template.render`/`utils.cache` unsupported std calls; `proc` runtime cwd,
  package hook spread args, redundant-use-alias lint, and spawned-child test module roots.
- `module-returned-callables.xsh` (1): recursive enum callable result verifier row.

## Standards

`standards select --base 9bc499bc...` selected `executable-contracts` (tests) and `typed-values`
(existing string-diagnostic conventions in `evaluator.blood`). No delegated reviewer was available
in this lane; direct review found no must-fix violations in the changed scope: behavioral
guarantees are covered by the added/updated tests and frontier runs, and new decision strings use
typed diagnostic/status fields rather than parsing text.
