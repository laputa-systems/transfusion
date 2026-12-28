# runtime-module-load — `module.load` and loaded-module semantics (macOS arm64)

Lane `lane/runtime-module-load`, worktree `.work/wt/bringup-module-load`. Original WIP commit
`e8ae3f4b` (base `main` `9a395128`, v0.0.22 era) was merged onto current `main`
`51579ec8111e2db50f11afceba17aea7f4272881` (Blood v0.0.25 toolchain, 10,893-id protected
baseline). Host: Darwin 27.3.0 arm64. Scope: **macOS arm64 only**; Linux/musl/ELF unrun and
unqualified. No pin/lock/script edits, no `TODO.md`/`docs/roadmap.md` edits, no PR.

**Status: merge complete and verified on macOS arm64 (check, bxsh tests, oracles, targeted probes, 10,893-id protected gate with solo rechecks).**

## Inputs (merged build)

- Verified dev-store entry: identity
  `4213651914397fbafd55f0d02f652ca55d59029e227f71330567ecbed132b0cc`, HIT (shared
  `<MAIN>/.work/cache/devbuild`).
- `stage4` compiler: 10,160,618 B, SHA-256
  `ab9059cb3614d3b8d735ef48814c7b4c8a365dece59193b570322916046bb798`.
- Sealed `std-store/sysroot.k2`: 9,529 B, SHA-256
  `42d417035706183e1026d1d7ef8bc84f5b9d7bd1fd1eb79620c55730c739e7f9`.
- Final candidate `out/xsh`: 4,761,184 B, SHA-256
  `a74ae081222d7488ae9f0aa87ac5191b0122f4eda4c86e69092b40a3b17dd20b`.
- Final candidate `out/xsht`: 5,389,905 B, SHA-256
  `41f23d151027b93dc3890c45c187565b922ac906e4368d866fa197e6662c627d`.
- Pinned Rust XSH oracle source `<MAIN>/.work/xsh-ref`; reference binaries `<MAIN>/.work/ref`.
- Build command (from worktree, shared cache, `SDKROOT` = installed Xcode 27.2 SDK):
  `env HOME="$PWD/.work/home" TMPDIR="$PWD/.work/tmp" XDG_CACHE_HOME=<MAIN>/.work/cache
  TRANSFUSION_CACHE=<MAIN>/.work/cache TRANSFUSION_TMP="$PWD/.work/tmp"
  TRANSFUSION_DEV_STORE=<MAIN>/.work/cache/devbuild BLOOD_COLOR=never
  SDKROOT=/Applications/Xcode.app/Contents/Developer/Platforms/MacOSX.platform/Developer/SDKs/MacOSX.sdk
  sh bootstrap/buildlib-tasks build.xsh run apps/build` — store HIT, both `check` builds
  `ok: true`, total elapsed 41–71 s.

## Merge notes (origin/main `51579ec8` into `e8ae3f4b`)

Four conflicted files were resolved by keeping main's current v0.0.25 code and re-applying the
lane's changes on top:

- `apps/bxsh/src/core.blood`: kept main's `rec_decl`/`rec_inst_*`/`union_members` additions and
  concatenated the lane's `rec_field_optional`, `rec_is_module_contract`, `rec_exact_module`,
  `mod_canon`, `ex_module`/`ex_name`/`ex_kind`/`ex_id`, `dyn_load_lit`/`dyn_load_mod` fields and
  accessors.
- `apps/bxsh/src/ir.blood`: kept main's `OP_OPTION_PAYLOAD_SOFT = 161` and `OP_COERCE = 162`;
  renumbered `OP_LOAD_MODULE` from 161 to **163**; merged `op_known` (kept `OP_COERCE` and
  `OP_LOAD_MODULE`). `OP_LOAD_MODULE` verification/op_name unchanged.
- `apps/bxsh/src/evaluator.blood`:
  - kept main's `xa_utf8_lossy`/`xa_ascii_upper` consolidation into `std.text.from_utf8_lossy` /
    `std.text.ascii_upper_str` (the lane's hand-written `xa_ascii_upper` was dropped).
  - kept main's `OP_MAKE_VARIANT` temps release and `OP_COERCE` dispatch; re-applied the lane's
    `new_variant_ctx` wire-enum text on both `eval_fn` and `eval_fn_host`.
  - kept main's `eval_value_type_match` helper (incl. `TY_UNION`) as the body of `OP_IS_TYPE`;
    re-applied the lane's option-transparency unwrap/`none_opt` handling around it on both
    engines.
  - kept main's `exec_env` real `execve`, `XaExecSys` capability threading, tail-fifo `poll_fd`,
    and `XaFsSys` extern/helpers. `build_module_map_host` gained `XaExecSys` in its `needs`
    (it calls `eval_fn_host`).
  - other lane hunks (non-ASCII JSON/debug pushes, `VK_VARIANT` wire text display/JSON,
    `xa_root_confined` ancestor resolution, `FsRoot.read_result`/`readlink_result` error mapping,
    `FsRoot.children` absent/truncated shape, `Bytes.chunks`, option-transparent equality/
    field-payload/branches/`is Type`, `OP_LOAD_MODULE`, module map builders,
    `preload_literal_module_loads` in nested runners) merged cleanly.
- `apps/bxsh/src/checker.blood`: kept main's narrow-fact typing (`p.set_ty(node, f)` inside the
  Option unwrap with flags `16 | 32`) — the WIP's unconditional `set_ty` was dropped after
  confirming identical targeted outcomes; re-applied `CK_CALL_MODULE_LOAD`, literal
  `module.load` checking, `module` contract record marking/exact flag/optional members,
  `module.keys()`, `error.fail`/`error.failure` resolution, `FsRoot` `RelPath`→`Path` arg typing,
  module alias constructor resolution, and `collect_module_exports`.
- Auto-merged files (`parser.blood` exact-module flag + optional-function flag 64, `loader.blood`
  canonical module preloading, `lower.blood` `OP_LOAD_MODULE`/option payload patterns/record path
  coercion, `x12a_std.blood` module-contract runtime checks + wire-enum/effect/facet helpers,
  `bxsht_runner.blood` non-ASCII pushes) kept all lane hunks; no main hunk was dropped.

## Implemented surface

- Literal `module.load(p"…" | "…")` paths are preloaded as modules at compile time
  (`loader.blood` `preload_literal_module_loads`), resolved via `Program.dyn_load_*` maps,
  checked as `CK_CALL_MODULE_LOAD`, lowered to `OP_LOAD_MODULE`, and evaluated as a map value of
  the module's exports. Non-literal/runtime paths remain fail-closed
  `bxsh.unsupported: unsupported module call module.load`.
- Loaded-module `.require(Contract)` runtime contract checking (`x12a_require_module_contract`)
  with missing/mismatched/exact-unexpected export diagnostics and facet bits; module contract
  fields/functions are optional-aware; `module.keys()` typed.
- `FsRoot.read_result`/`readlink_result` `IoError` state/error_kind/errno mapping and
  `max_bytes` 0..16,777,216 bounds; ancestor-confined `xa_root_confined`; `FsRoot.children`
  absent/truncated shape.
- `Bytes.chunks(size)` runtime method; `error.fail`/`error.failure` resolution when `error` is
  bound; option transparency in runtime equality/`is Type`/payload extraction/option branches and
  field payloads; non-ASCII-safe JSON/debug/UTF-8 pushes; wire-enum display/JSON/`.require`
  support.

## Targeted differential sweep (6 files)

Command (from `<WT>`):

```sh
env HOME="$PWD/.work/home" TMPDIR="$PWD/.work/tmp" BLOOD_COLOR=never python3 <MAIN>/scripts/frontier.py run \
  --candidate "$PWD/.work/chain/out/xsht" --candidate-xsh "$PWD/.work/chain/out/xsh" \
  --source <MAIN>/.work/xsh-ref --reference-dir "$PWD/apps/bxsh/compat/reference/native" \
  --timeout 60 --jobs 4 --memory-mb 1024 --out-dir "$PWD/.work/tmp/frontier-targeted-exp2" \
  --file tests/xsh/system-report.xsh --file tests/xsh/stdlib/module.xsh \
  --file tests/xsh/record-symbol-boundaries.xsh --file tests/xsh/dynamic-module-imports.xsh \
  --file tests/xsh/system-report-collect.xsh --file tests/xsh/callable-aliases.xsh
```

Result (269 tests): **160 match / 109 differ**, `refused 0`, `timeouts_excluded 0`,
`problems []` (matched: 158 passed + 2 skipped). Per file: `system-report` 136/140,
`system-report-collect` 7/7, `stdlib/module` 8/84, `record-symbol-boundaries` 0/12,
`dynamic-module-imports` 1/11, `callable-aliases` 8/15. The 18 rows main already matched
(protected baseline membership in these files) remain matched.

Old-WIP reproduction: the pre-merge commit `e8ae3f4b` was extracted and built with its pinned
dev-store identity `5e9418e7aad93f581ccfa2e62e9f1ac3c62b936e1dc39af84679fa0d7eeedb1c` and the
same sweep ran against the current xsh-ref/reference: **160 match / 109 differ**, with **0
verdict or candidate-outcome differences across all 269 rows** versus the merged tree. The
original receipt's `162/269` figure is not reproducible from its own commit; the merged tree
preserves the old WIP outcome set exactly.

## Regression tests (new)

`apps/bxsh/tests/runtime_module_load_tests.blood` (5 tests, picked by `stage4 test bxsh`):
literal `module.load` + contract + exports execution; missing/mismatched/exact contract
diagnostics; dynamic path stays `bxsh.unsupported`; `Bytes.chunks`, non-ASCII JSON round-trip,
`FsRoot.read_result`/`readlink_result`/`children` absent/complete shapes and escape refusal;
option transparency equality/`is`/`??`/field payload.

## Negative controls

Run against final `.work/chain/out/xsh` with fixture `lib.xsh` exporting
`pure double(x: Int) -> Int` and `let value: Str`:

- `main.xsh` (literal `module.load("lib.xsh")?.require(Api)?`, valid contract): prints `ok`, rc 0.
- `neg1` (missing `pure absent() -> Int`): prints
  `schema check failed at $: module does not satisfy its contract: missing export \`absent\`: expected \`export pure absent() -> Int\``, rc 0.
- `neg2` (mismatched `let value: Int`): prints
  `... mismatched export \`value\`: expected \`export let value: Int\`, found \`export let value: Str\` (the value type differs)`, rc 0.
- `neg3` (`exact module` with unexpected export `value`): prints
  `... unexpected export \`value\`: \`export let value: Str\` is not in the exact contract`, rc 0.
- `dyn` (path held in a variable): rc 4,
  `bxsh.unsupported: unsupported module call module.load`.
- `misc.xsh` (`Bytes.chunks`, JSON non-ASCII round-trip, `FsRoot` result shapes): prints `ok`,
  rc 0. `opt2.xsh` (option transparent field/`is`/`==`): prints `ok`, rc 0.

## Gates

- Build: store HIT `42136519…`, both `check` builds `ok: true` (see Inputs).
- `stage4 --json check` (fresh DB, staged workspace from final build): `ok: true`, 0
  diagnostics.
- `stage4 --json test bxsh` uncached fresh DB: **399 picked, 399 passed, 0 failed** (main's 394
  + 5 new tests), `ok: true`.
- S1 oracle (`apps/bxsh/parity/selection.tsv`): `pass: true`, `{"match": 7}`, problems `[]`.
- x12a oracle (`x12a-selection.tsv` + `receipts/TRF-23/reference-set.json`): `pass: true`,
  `{"match": 2}`, problems `[]`.
- x10cli argv oracle (`x10cli-argv-selection.tsv` + `receipts/TRF-39/argv-reference-set.json`):
  `pass: true`, `{"match": 12}`, problems `[]`.
- Protected landing gate (10,893 ids), exact command:
  ```sh
  env HOME="$PWD/.work/home" TMPDIR="$PWD/.work/tmp" BLOOD_COLOR=never python3 <MAIN>/scripts/frontier.py run \
    --candidate "$PWD/.work/chain/out/xsht" --candidate-xsh "$PWD/.work/chain/out/xsh" \
    --source <MAIN>/.work/xsh-ref --protected-baseline <MAIN>/apps/bxsh/compat/frontier/baseline.json \
    --jobs 4 --timeout 120 --memory-mb 4096 --out-dir "$PWD/.work/tmp/gate"
  ```
  Result: `protected.in_scope == protected.count == 10893`, matched 10,890, `problems []`,
  elapsed 773 s. Three infra rows in `regressed`: `test-dd` FIFO timeout,
  `test-gnu-od` big `-w` log memory limit, `test-tail` large-file timeout; `timeouts_excluded 2`,
  `error/memory-limit 1`.
- Solo rechecks (`--reference-dir $PWD/apps/bxsh/compat/reference/native --baseline
  <MAIN>/apps/bxsh/compat/frontier/baseline.json --file <file> --jobs 1 --timeout 180
  --memory-mb 8192`):
  - `core/tests/test-dd.xsh`: 40 matched, protected 39/39 matched, `regressed []`, `problems []`.
  - `core/tests/test-gnu-od.xsh`: 5 matched, protected 2/2 matched, `regressed []`, `problems []`.
  - `core/tests/test-tail.xsh`: 32 matched, protected 32/32 matched, `regressed []`, `problems []`.
- Union after infra rechecks: **10,893/10,893 protected ids matched**, `regressed []`.

## Gaps / deferred

- Dynamic (non-literal) `module.load(path)` calls and module caching/reload semantics remain
  `bxsh.unsupported` (32 of the 109 targeted differs are dynamic `module.load` rows; 26
  `stdlib/module` contract tests for callable schemas/defaults/effects/reloads, 2 system-report
  CLI/effect-check rows, Filesystem stats rows, etc. remain).
- `FsRoot.filesystem_stats` and `fs.filesystem_stats`: main has the `XaFsSys` extern and
  `statvfs`/`statfs` helpers, but the capability is not wired through `call_method_core`/
  `eval_fn_host`/`eval_program_args`, and the checker has no `FsRootFilesystemStats` record
  shape; left unimplemented rather than threading a new capability in the merge.
- `test_system_report_checker_rejects_live_collection_in_pure_code` (expected pure-effect
  rejection message) and `test_system_report_command_usage_retains_invalid_section_cause`
  (CLI usage error formatting) remain failing in targeted probes.
- Linux/musl/ELF unexercised; macOS arm64 only.
