# Checker scope: scoped interpolations, callable locals and slices (checker-scope)

Scope: **macOS arm64 (`aarch64-apple-darwin`) only**; Linux, musl and ELF are
unqualified and deferred. Production XSH and the frozen reference source
`<MAIN>/.work/xsh-ref` (pinned target `6aa5a740ab1fb218bad6ec161c96edbfda9d99c8`)
were not modified. No BPOZ source or harness was copied. `<WT>` is this lane
worktree, `<MAIN>` the main checkout, `<CACHE>` the shared cache.

## Inputs

| Input | Value |
| --- | --- |
| Base main (lane start) | `3883038d8e903b4b67c9e1bcddd61e762639229a` |
| Compiler identity | `5e9418e7aad93f581ccfa2e62e9f1ac3c62b936e1dc39af84679fa0d7eeedb1c` (`dev-store HIT`) |
| Shared dev-store entry | `<CACHE>/devbuild/entries/5e9418e7aad93f581ccfa2e62e9f1ac3c62b936e1dc39af84679fa0d7eeedb1c` |
| `stage4` SHA-256 | `c3ee21e946aedfb12469d5bb210bc942593ff98e915c6a04df65faba6e66e348` |
| `manifest.tsv` SHA-256 | `7236e6d11d820ddc56d0ebd86547eae91bc05d21c0ad98357b74f7904e019274` |
| Candidate binaries | `xsh` 3,965,536 B SHA-256 `a5845e40ce23e195e10d5e1cfe1fc5229f48ccfd249082ca81cfd678faf48178`; `xsht` 4,610,929 B SHA-256 `03d176ba1886f74597eeca34a1d6495d8ea32b461b94898957a5d1f43c81fced` |
| Host | Darwin 27.3.0 arm64 (macOS 27.3, build 26C62) |
| Frontier baseline | `<MAIN>/apps/bxsh/compat/frontier/baseline.json` (strict-v2, **5,992** protected ids, SHA-256 `dbd405f7a6e79d4997cdaf770bdfde7a9058b774e4c5e1fe57fb91dfe672e09c`) |

Build recipe from `<WT>` (shared cache, offline, no implicit downloads):

```sh
export XDG_CACHE_HOME=<MAIN>/.work/cache
export HOME="$PWD/.work/home" TMPDIR="$PWD/.work/tmp" BLOOD_COLOR=never
sh bootstrap/buildlib-tasks build.xsh run apps/build
```

`<WT>/.work/cache/buildlib-xsh` was symlinked to the shared
`<MAIN>/.work/cache/buildlib-xsh` so the post-build `bootstrap-macho` runtime
note resolves; no tracked input changed.

## Problem measurement and fixes

Run-21/run-22 strict-v2 baseline (`<MAIN>/.work/frontier/main-d74-run-b/frontier.tsv`,
5,992 matched) records the three families in 27 files (454 rows total: 404
reference `passed`, 50 reference `skipped`; all 454 candidate `refused`):
`check.unresolved-call` 246, `check.unresolved-name` 158, `check.slice-type` 50.
Direct checks on base `3883038d` confirmed the remaining reproducers:

1. **Nested f-string interpolation inside a comprehension-bound interpolation**
   (`check.unresolved-name`, e.g. `value`, `kind`).
   Reproducer: `xsht check core/expr.xsh` in `<MAIN>/.work/xsh-ref` →
   `err[check.unresolved-name]: unresolved name 'value'` at
   `core/expr.xsh:782:45` (`[f"{value}" for value in caps]` inside the outer
   `f"{...}"`); same in `tests/xsh/stdlib/linux_net.xsh` (`kind` at
   `net_state.xsh:377:37`), `core/tests/test-net-state.xsh`, `core/tests/test-ip.xsh`.
   Root cause: `Parser.parse_fstring` appended inner f-string parts to the shared
   `p.fpart_*` arrays while parsing the outer interpolation expression, so the
   outer node's `[begin, begin+count)` range included the inner expression
   `value`; the checker then visited `value` outside the comprehension scope.
   `parse_fstring` now collects its parts locally and appends them only after
   the whole f-string is parsed, so nested ranges are disjoint and ordered.
2. **Dotted module calls in value-pipeline stages**
   (`check.unresolved-call`). `parse_pipe_stage` joins a dotted stage head into a
   single `NK_IDENT` name (`src.parse_words`, `surface.panel`,
   `surface.split_panel`). Base checks of
   `core/tests/test-btop-sources.xsh` / `core/lib/btop_render.xsh` /
   `core/lib/sys_source.xsh` / `core/tests/test-sys-block.xsh` reported
   `unresolved pure function call` at `sys_block.xsh:291:52`,
   `btop_render.xsh:543:89`, `btop_render.xsh:548:8`, `btop_render.xsh:550:8`.
   `Checker.call_expr` now splits a dotted identifier callee into a synthetic
   `NK_DOT` receiver/member pair and re-enters normal dot-call resolution, so
   used-module exports (`src.parse_words`, `surface.panel`, ...) resolve like
   direct calls and lower as `CK_CALL_FN`.
   Pattern-bound callables (`Ok(selected) => selected(4)`), local callables and
   module-contract exports (`let label = builder.label; label("marker")`) were
   accepted by base after the landed callable fix; tests in
   `checker_scope_tests.blood` keep them covered with non-callable negatives.
3. **`check.slice-type: cannot slice Any`** (`tests/xsh/stdlib/fs_prims.xsh`, 50
   rows). `fs.data_ranges` fell through `std_module_result` to `Any`, so
   `kept[1..]` at `fs_prims.xsh:593:10` failed. Added the reference record
   `FsDataRange {offset: Int, length: Int}` and typed `fs.data_ranges` as
   `Result[List[FsDataRange], Error]`. `check.slice-type` remains for concrete
   unsliceable types (negative control: slicing `Int`).
4. **Codec schema type operands** (`check.unresolved-name` `List`/`Int`/`Map`/
   `Str`/`Float`/`UInt`/`Any`/`Union`/`NonEmpty`, 9 rows in
   `tests/xsh/stdlib/codec-typed.xsh`). The checker now models
   `codec.decode_as(format, text, Schema)` and `codec.read_as(format, path, Schema)`
   with the mandatory trailing schema type expression resolved through the
   existing `resolve_type_expr_node` (including `List[T]`, `Map[K, V]`,
   `NonEmpty[T]`, `Union[...]`, aliases and records), validates operand order
   and spread rejection, returns `Result[Schema, Error]`, and rejects
   `codec.decode_as` as a value with `check.module-member`. The schema operand
   node is replaced in the checked AST with a sentinel `NK_STR` placeholder
   (recording the original node and re-resolving it on later checker passes so
   diagnostics are emitted once on the final pass) because lowering has no
   schema-operand form; the runtime call is still unsupported (gap below).
   Removal condition: delete the placeholder once `lower.blood` models the codec
   schema operand directly.

## Files changed

- `apps/bxsh/src/parser.blood`: `Parser.parse_fstring` defers f-string part
  appends until the outer f-string finishes.
- `apps/bxsh/src/checker.blood`: dotted pipe-stage callee rewrite in
  `Checker.call_expr`; `FsDataRange` builtin record and `fs.data_ranges` result
  typing; `codec.decode_as`/`codec.read_as` schema operand checking and
  placeholder lowering node (`SCHEMA_PLACEHOLDER`); `check.module-member` for
  codec schema projections.
- `apps/bxsh/tests/checker_scope_tests.blood` (new, 5 tests): f-string
  interpolation scope positive/negative plus runtime evaluation; callable
  pattern/local/module-call positives and non-callable negatives; dotted
  pipeline-stage module-call positive and unknown-module negative; codec schema
  positives and unknown-type/missing-schema/projection negatives;
  `fs.data_ranges` list slicing positive and `Int` slice negative.
- `receipts/checker-scope/{README.md,verify-s1.json,verify-x12a.json,verify-argv.json}`:
  sanitized receipt and oracle verification records.

## Probes and negative controls

Direct `xsht check` probes against the final binaries (from `<MAIN>/.work/xsh-ref`
for reference source files; reproducers in `<WT>/.work/tmp/probe`):

| Probe | Reference | Base `3883038d` | Final |
| --- | --- | --- | --- |
| `core/expr.xsh` | clean | `err[check.unresolved-name]: unresolved name 'value'` | clean |
| `tests/xsh/stdlib/linux_net.xsh` | clean | `err[check.unresolved-name]: unresolved name 'kind'` | clean |
| `tests/xsh/stdlib/fs_prims.xsh` | clean | `err[check.slice-type]: cannot slice Any` (`593:10`) | clean |
| `tests/xsh/stdlib/codec-typed.xsh` | clean | 9 rows `check.unresolved-name` (`List`, `Int`, ...) | clean |
| `tests/xsh/typed-callables.xsh` | clean | clean | clean |
| `tests/xsh/stdlib/module.xsh` | clean | clean | clean |
| `core/tests/test-btop-sources.xsh` + `core/tests/test-sys-block.xsh` | clean | `check.unresolved-call` `src.parse_words`, `surface.panel`, `surface.split_panel` | clean |
| all 27 run-21 target files | clean / reference rows | 454 refused rows (158/246/50) | clean check output |

Negative controls (final binary still rejects):

- `let f: Int = 1; let g = f(2)` → `err[check.unresolved-call]: unresolved pure function call 'f'`.
- `let g = missing_callable(2)` → `err[check.unresolved-call]`.
- `let value = 1; let bad = value[0..1]` → `err[check.slice-type]: cannot slice Int`.
- `let x = unknown_value + 1` and `let key = f"{missing_value}"` → `err[check.unresolved-name]`.
- `let value = codec.decode_as("ini", "port=1", target)` → `err[check.unknown-type]`.
- `let value = codec.decode_as("ini", "x=1")` → `err[check.require-target]`.
- `let decode = codec.decode_as` → `err[check.module-member]`.

## Commands and results

All commands run from `<WT>`; offline, shared cache.

- Build (final): `XDG_CACHE_HOME=<MAIN>/.work/cache HOME=<WT>/.work/home
  TMPDIR=<WT>/.work/tmp BLOOD_COLOR=never sh bootstrap/buildlib-tasks build.xsh run
  apps/build` → `dev-store HIT 5e9418e7...`, `total elapsed 121s`, chain `ok`
  (rc 0); binaries as recorded above.
- Staged workspace check: `(cd <WT>/.work/chain/apps-ws && env
  BLOOD_STD_STORE=<WT>/.work/chain/dev-std-store BLOOD_OBJ_CACHE=0
  "$ENTRY/stage4" --db <WT>/.work/chain/db-final-check --json check)` →
  `ok: true`, `diagnostics: []` (0 diagnostics), exit 0.
- `bxsh` tests (uncached fresh DB): `(cd <WT>/.work/chain/apps-ws && env
  BLOOD_STD_STORE=<WT>/.work/chain/dev-std-store BLOOD_OBJ_CACHE=0
  BLOOD_NO_VERDICT_CACHE=1 "$ENTRY/stage4" --db
  <WT>/.work/chain/db-final-test --json test bxsh)` → `ok: true`, exit 0,
  picked 353, executed 353, cached 0, passed 353, failed 0, skipped 0, refused
  0, omitted 0 (includes the 5 new `checker_scope_*` tests).
- S1 oracle (`scripts/oracle.py verify --sanitize-receipts`, `receipts/checker-scope/verify-s1.json`):
  `pass: true`, verdicts `{"match": 7}`, `problems: []`, `warnings: []`.
- x12a oracle (`x12a-selection.tsv`, `verify-x12a.json`): `pass: true`, verdicts
  `{"match": 2}`, `problems: []`.
- x10cli argv oracle (`x10cli-argv-selection.tsv`, `verify-argv.json`): `pass:
  true`, verdicts `{"match": 12}`, `problems: []`.
- Targeted strict-v2 sweep (27 target files, 454 rows): `<MAIN>/scripts/frontier.py
  run --candidate <WT>/.work/chain/out/xsht --candidate-xsh
  <WT>/.work/chain/out/xsh --source <MAIN>/.work/xsh-ref --reference-dir
  <WT>/apps/bxsh/compat/reference/native --timeout 30 --jobs 4 --memory-mb
  1024 --file <each of 27> --out-dir <WT>/.work/frontier/targeted-after`. Before
  (`<MAIN>/.work/frontier/main-d74-run-b/frontier.tsv`): matched 0, refused 454
  (`check.unresolved-call` 246, `check.unresolved-name` 158, `check.slice-type`
  50). After: elapsed 20.086s, matched 161 (`passed` 113, `skipped` 48),
  refused 0, differ 293 (`outcome/passed-to-failed` 289,
  `outcome/skipped-to-failed` 2, `error/trap-integer_overflow` 1,
  `signaled/signal-9` 1), `timeouts_excluded` 0, `problems` []; `protected`
  in_scope 0 (these files were not baseline-protected). The 293 residual
  differences are runtime/execution failures exposed after checker acceptance,
  outside this checker-scope change.
- Required landing gate (`scripts/frontier.py run --protected-baseline
  <MAIN>/apps/bxsh/compat/frontier/baseline.json --timeout 30 --jobs 8
  --memory-mb 1024 --out-dir <WT>/.work/frontier/protected-gate`): **not
  completed** — started on the final binaries (candidate SHA-256 `03d176ba...`
  snapshot, 902 cases staged) and terminated by the captain's 15:36Z wind-down
  before the host restart; no `protected-gate/run.json` was written. Run it on
  the merged/rebased tree before landing, then recheck any `timeouts_excluded`
  rows at `--timeout 180 --jobs 4 --memory-mb 2048`.

## Unsupported, deferred and gaps

- Linux/musl/ELF qualification: deferred (macOS arm64 only).
- Codec schema runtime: `codec.decode_as`/`codec.read_as` are accepted by the
  checker with typed results; `lower.blood` has no schema-operand lowering and
  the runtime has no schema-guided codec conversion, so executing such calls
  remains unsupported (`bxsh.unsupported: unsupported module call codec.decode_as`)
  and the 9 `codec-typed.xsh` reference-passed rows stay unmatched (checker-only
  acceptance). Schema operand diagnostics match `unknown type` /
  `module-member` / `require-target` intent.
- Dotted pipe-stage calls without a `_` placeholder (`x |> lib.f()`) still go
  through the existing method-stage path; the run-21 target rows all use `_`.
