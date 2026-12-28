# runtime-module-load — `module.load` and loaded-module semantics (macOS arm64)

Lane `lane/runtime-module-load`, worktree `<WT>`, base `main` `9a39512892cc1450d0459034d7dc1ed6c71d2b81`.
Host: Darwin 27.3.0 arm64. Scope: **macOS arm64 only**; Linux/musl/ELF unrun and unqualified.
No pin/lock/script edits, no `TODO.md`/`docs/roadmap.md` edits, no PR.

**Status: WIP (wound down on host restart).** Implementation and targeted differential
sweep are complete; the required 8,637-id protected landing gate and the uncached
`stage4 test bxsh` run were **not completed** (see Gates / Gaps).

## Inputs

- Verified dev-store entry: identity `5e9418e7aad93f581ccfa2e62e9f1ac3c62b936e1dc39af84679fa0d7eeedb1c`, HIT.
- `stage4` compiler: 45,679,059 B, SHA-256 `c3ee21e946aedfb12469d5bb210bc942593ff98e915c6a04df65faba6e66e348`.
- Sealed `std-store/sysroot.k2`: 9,295 B, SHA-256 `76653b87d6afc0ea716b385377d17257d6b012ccf1c10673d25b5f5ae229786a`.
- Final candidate `out/xsh`: 4,263,712 B, SHA-256 `6b26654b34a7d7488b8b40588ccf668a32e6cdd0132bfe493c4576482b54e069`.
- Final candidate `out/xsht`: 4,892,353 B, SHA-256 `01425fb2cf623a6d6d6b8195729ea263185de668111c8eeb78440e72c0a57089`.
- Pinned Rust XSH oracle source `<MAIN>/.work/xsh-ref`; reference binaries `<MAIN>/.work/ref` (copied to `<WT>/.work/ref` for `oracle.py verify`).
- No `bootstrap-macho.sh` note: builds exit 0 with both `ok: true`; the final `bootstrap-macho`
  note is skipped in this worktree because the cached Buildlib runtime is absent from
  `<WT>/.work/cache` (shared cache lives under `<MAIN>/.work/cache`).

## Implemented surface (files changed)

- `apps/bxsh/src/{core,parser,checker,loader,ir,lower,evaluator,x12a_std}.blood`,
  `apps/bxsh/src/bxsht_runner.blood`:
  - Literal `module.load(p"…" | "…")` paths are preloaded as modules at compile time
    (`loader.blood` `preload_literal_module_loads`), resolved via `Program.dyn_load_*`
    maps, checked as `CK_CALL_MODULE_LOAD`, lowered to `OP_LOAD_MODULE`, and evaluated as
    a map value of the module's exports. Non-literal / runtime paths remain explicitly
    `bxsh.unsupported: unsupported module call module.load` (fail-closed).
  - Loaded-module `.require(Contract)` runtime contract checking in `x12a_std.blood`
    (`x12a_require_module_contract`): missing, mismatched (value/callable signature and
    effects/defaults), and `exact module` unexpected-export diagnostics with facet bits;
    `RelPath` parameters are typed as `Path` (`checker.blood`).
  - `FsRoot.read_result` / `readlink_result` now map `IoError` kinds to
    `state`/`error_kind`/`errno`, enforce `max_bytes` 0..16,777,216, and no longer leak
    path handles; `xa_root_confined` resolves ancestor paths so symlinked/missing
    entries inside a root are accepted and escaping ones rejected.
  - `Bytes.chunks(size)` runtime method; `error.fail` / `error.failure` resolve even when
    `error` is bound; `json_integers_exact`-style `is` narrowing and `??`/option payloads
    treat a bare value as `Some` at runtime (option transparency in comparisons, branches,
    field reads, and `is Type` patterns; pattern binds the unwrapped payload).
  - Non-ASCII-safe JSON string encoding, debug quoting, and `bxsht_runner` JSON/UTF-8
    pushes (push multibyte slices instead of `std.text.push_byte` on bytes ≥ 128).
  - Wire-enum `.require`/JSON/display support and `FsRoot.children` absent/
    permission-denied/truncated listing shape; handler/test `XaFsSys` needs were removed
    again because no equivalent capability could be wired without changing `package.blood`
    (see Gaps), leaving `FsRoot.filesystem_stats` unimplemented.

## Targeted differential sweep (6 files, `--timeout 30 --jobs 8 --memory-mb 1024`)

Command (from `<WT>`):

```sh
python3 <MAIN>/scripts/frontier.py run \
  --candidate "$PWD/.work/chain/out/xsht" --candidate-xsh "$PWD/.work/chain/out/xsh" \
  --source <MAIN>/.work/xsh-ref --reference-dir "$PWD/apps/bxsh/compat/reference/native" \
  --timeout 30 --jobs 8 --memory-mb 1024 --out-dir "$PWD/.work/frontier/targeted" \
  --file tests/xsh/system-report.xsh --file tests/xsh/stdlib/module.xsh \
  --file tests/xsh/record-symbol-boundaries.xsh --file tests/xsh/dynamic-module-imports.xsh \
  --file tests/xsh/system-report-collect.xsh --file tests/xsh/callable-aliases.xsh
```

Before (baseline `frontier.tsv.gz`, same 6 files, 269 tests): 18 match / 251 differ
(`system-report` 3, `system-report-collect` 0, `module` 7, `dynamic-module-imports` 1,
`record-symbol-boundaries` 0, `callable-aliases` 7).

After (final sweep, 269 tests): **162 match / 107 differ**, `refused 0`, `timeouts_excluded 0`,
`problems []`. Of the 186 `passed-to-failed` rows in the lane brief: **133 matched, 53 still failing**.
`tests/xsh/system-report.xsh` 125/125 and `tests/xsh/system-report-collect.xsh` 7/7 of the
row subset match.

Remaining 53 rows: 32 are dynamic/runtime `module.load` forms (non-literal path argument or
runtime-only load) still reported as `bxsh.unsupported: unsupported module call module.load`
(`module.xsh` 22, `dynamic-module-imports.xsh` 7, `record-symbol-boundaries.xsh` 10,
`callable-aliases.xsh` 1, plus other files); the rest are remaining checker/runtime
diagnostics outside this lane's bounded work.

## Negative controls

Run against `<WT>/.work/chain/out/xsh` with a fixture `lib.xsh` exporting
`pure hello(x: Int) -> Int` and `let value: Str`:

- `neg_missing` (`type Api = module { export pure hello(x: Int) -> Int }`): passes, prints `2`, rc 0.
- `neg_exact` (`type Api = exact module { export pure hello(x: Int) -> Int }`):
  rc 3, `schema check failed at $: module does not satisfy its contract: unexpected export \`value\` …`.
- `neg_cmissing` (`export pure absent() -> Int`): rc 3,
  `missing export \`absent\`: expected \`export pure absent() -> Int\``.
- `neg_cvalue` (`export let value: Int`): rc 3,
  `mismatched export \`value\`: expected \`export let value: Int\`, found \`export let value: Str\``.
- `neg_dyn` (path held in a variable): rc 4, `bxsh.unsupported: unsupported module call module.load`.
- `neg_missingfile` (literal missing file): rc 4, explicit unsupported (fail-closed, not a silent pass).

## Gates

- Build: `sh bootstrap/buildlib-tasks build.xsh run apps/build` with shared
  `XDG_CACHE_HOME=<MAIN>/.work/cache`, isolated `HOME`/`TMPDIR`, `BLOOD_COLOR=never`:
  `dev-store HIT 5e9418e7…`, both `check` builds `ok: true`, rc 0 (49 s + 50 s); final
  binaries hashes above. `bootstrap-macho` note skipped in this worktree (cached Buildlib
  runtime only under `<MAIN>/.work/cache`).
- `stage4 --json check` (fresh DB, staged workspace from final build): `ok: true`,
  0 diagnostics.
- `stage4 --json test bxsh` uncached fresh DB: **not completed** — stopped by wind-down.
- S1 oracle (`apps/bxsh/parity/selection.tsv`): `pass: true`, `{"match": 7}`, problems `[]`.
- x12a oracle (`x12a-selection.tsv` with `receipts/TRF-23/reference-set.json`):
  `pass: true`, `{"match": 2}`, problems `[]`.
- x10cli argv oracle (`x10cli-argv-selection.tsv` with `receipts/TRF-39/argv-reference-set.json`):
  `pass: true`, `{"match": 12}`, problems `[]` (first attempt had one transient
  `ProcessLookupError` setup-error; retry matched 12/12).
- **Protected landing gate (8,637-id baseline): not completed.** Ran
  `frontier.py run --protected-baseline <MAIN>/apps/bxsh/compat/frontier/baseline.json
  --timeout 30 --jobs 8 --memory-mb 1024 --out-dir "$PWD/.work/frontier/protected-gate"`;
  it was stopped while still running (~16 min) when the wind-down arrived, before
  `run.json` was written. It must be run to completion before landing.
- Note: `scripts/bootstrap-macho.sh` note failure is a missing per-worktree cached runtime,
  not a binary defect; `sh scripts/bootstrap-macho.sh .work/chain/out/xsh .work/chain/out/xsht`
  succeeds and reports `codesign_valid`, arm64, macOS.

## Gaps / deferred

- Dynamic (non-literal) `module.load(path)` calls and module caching/reload semantics
  (prepared-cache reuse, changed-module reprepare, cross-program callback frames).
- `FsRoot.filesystem_stats` and `fs.filesystem_stats` (existing `fs.statvfs`-style tests
  remain `bxsh.unsupported`).
- Full 8,637 protected landing gate and `stage4 test bxsh` uncached run were not completed
  before wind-down; the only validated gates are those listed above.
- `Xsht check` / xsht command behavior for dynamic module contracts was not separately audited.
