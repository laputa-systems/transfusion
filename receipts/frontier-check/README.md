# Frontier check lane — loader/checker prelude slice

Scope: macOS arm64 only (`aarch64-apple-darwin`). This receipt covers a
bounded compatibility-frontier slice, not qualification. Production XSH and
the frozen reference source `$MAIN/.work/xsh-ref` were not modified.

## Inputs

| Input | Value |
| --- | --- |
| Base main | `349420c` |
| Worktree HEAD before work | `edd3238` |
| Branch | `lane/frontier-check` |
| Compiler store identity | `c580e06dc39b6550c04071477f3f0db493c24fd50b55a7bf7194e15fa868c770` |
| Shared dev store | `$CACHE/devbuild` |
| Compiler `stage4` SHA-256 | `fc7812caebd233a66e066c2f31e897b6e431e97f6e432f02fb8704d0f7a75435` |
| Built `xsh` | 599,520 bytes, SHA-256 `6deec0b37c8f83a06fab09334fe4097a90e9f62b90e2fb18ec142e19c5f8c54f` |
| Built `xsht` | 880,849 bytes, SHA-256 `be7de0f719872581b45aaf2a326f559be9f4665d516f7165802e5e0e47e1bc8e` |

`<WT>` is the lane worktree, `<CACHE>` the shared cache, `<MAIN>` the main
checkout. The worktree scratch cache `<WT>/.work/cache/buildlib-xsh` points at
`<CACHE>/buildlib-xsh` so the task script's post-build `bootstrap-macho` note
finds the shared runtime; this is ignored scratch environment, not a tracked
change.

## Changes

- `apps/bxsh/src/core.blood`: recover dotted `use` paths and `as` aliases from
  source spans; mark/parser-tail skip flag for the trailing items the parser
  produces on a `use` line; cached standard API inventory lookups; `USE_TAIL_FLAG`.
- `apps/bxsh/src/loader.blood`: resolve `use a.b` as `a/b.xsh` with the last
  segment as default binding, skip standard single-segment modules, search
  importer-relative paths then nearest `xsht-config.ini` `module_path` roots,
  report missing modules, and load transitively with canonical dotted names.
- `apps/bxsh/src/checker.blood`: resolve standard builtin/record types
  (`TestContext`, `Status`, `UInt`/`Float`/`Duration`, standard records), attach `TestContext` to `test`
  parameters, type bare variants, resolve `module.member` calls for the 45
  standard modules, resolve standard methods and common returns, read record
  fields from known schemas/fallbacks, implement lexical-scope activation for
  sibling shadowing and duplicate detection, allow implicit `Result` success
  tails, optional equality, and `??` coalescing types.
- `apps/bxsh/src/lower.blood`: skip parser `use`-tail items when lowering roots.
- `apps/bxsh/tests/frontier_check_contract_tests.blood`: seeded positive tests
  and negative controls (unknown type, unknown method, unresolved name,
  duplicate name, missing module, sibling shadowing, dotted use/alias/project
  root resolution).

No parser lexer grammar handles dotted `use` or standard module declarations;
the loader/checker recover them from the source line using the existing spans.

## Commands and results

Build (warm shared store HIT, rc=0 after scratch cache symlink above):

```sh
export XDG_CACHE_HOME=$MAIN/.work/cache HOME="$PWD/.work/home" TMPDIR="$PWD/.work/tmp" BLOOD_COLOR=never
sh bootstrap/buildlib-tasks build.xsh run apps/build
```

- `dev-store HIT` identity `c580e06d...`; both app builds `ok: true`,
  `bxsht.main` and `bxsh.main` rc=0, total 55s; `bootstrap-macho` post-note rc=0.

Blood test gate (18 picked, 18 passed, 0 failed, 0 refused):

```sh
ENTRY=$(awk '$1 == "dev-store" && $2 == "HIT" { print $3 }' .work/chain/logs/dev-apps-build.log | tail -n 1)
(cd .work/chain/apps-ws && env BLOOD_STD_STORE="$PWD/.work/chain/dev-std-store" BLOOD_OBJ_CACHE=0 \
    "$ENTRY/stage4" --db "$PWD/.work/chain/db-libs-check" --json test bxsh)
```

- Result: `picked 18, executed 12, cached 6, passed 18, failed 0, skipped 0, refused 0, ok true`.
- Negative controls in that gate expect and receive `check.unknown-type`,
  `check.unknown-method`, `check.unresolved-name`, `check.duplicate-name` and
  `load.file-not-found`; positive tests resolve test prelude methods/fields,
  standard modules, dotted imports, aliases and project roots.

S1 oracle verify (`apps/bxsh/parity/selection.tsv`):

```sh
python3 scripts/oracle.py verify \
  --reference-dir $MAIN/.work/ref --candidate-dir .work/chain/out \
  --reference-record apps/bxsh/compat/reference/reference-set.json \
  --build-record receipts/oracle/build/reference-build.json \
  --receipt-dir .work/tmp/oracle-final2 --path-receipts-dir .work/tmp/oracle-final2/path \
  --out .work/tmp/oracle-final2.json
```

- Result: `pass: true`, `problems: []`, `verdict_counts: {"match": 7}`.

Protected-8 frontier subset (`apps/bxsh/compat/frontier/baseline.json`):

```sh
python3 scripts/frontier.py run --candidate .work/chain/out/xsht --candidate-xsh .work/chain/out/xsh \
  --source $MAIN/.work/xsh-ref --reference-dir apps/bxsh/compat/reference/native \
  --out-dir .work/frontier/probe-protected-final2 --timeout 10 --jobs 2 --memory-mb 512 \
  --file tests/xsh/assertion-report-message.xsh --file tests/xsh/callable-map.xsh \
  --file tests/xsh/full-inference-signal-iteration.xsh --file tests/xsh/generic-proc-bare-returns.xsh \
  --file tests/xsh/stdlib/cpu.xsh --baseline apps/bxsh/compat/frontier/baseline.json
```

- Result: `matched: 8`, `regressed: []`, `problems: []`.

### Bounded file-scoped frontier slices

All runs compared against committed baseline rows for the exact same files;
no full sweep was run.

| Slice | Files | Baseline rows / first causes | Candidate rows / first causes |
| --- | --- | --- | --- |
| slice1-final | `branch-mismatch.xsh`, `assert.xsh`, `binding-defects.xsh`, `private-proc-returns.xsh`, `test-arch.xsh`, `test-uu-b2sum.xsh` | 56: load.file-not-found 18, unresolved-name 18, bare-print-ident 11, unknown-method 5, unknown-type 4 | 56: passed-to-failed 18, refused/diagnostic 20, bare-print-ident 11, type-mismatch 5, match 2 (outcomes: failed 18, refused 36, passed 2) |
| slice2-final | `local-inference.xsh`, `statement-route-oracles.xsh`, `check-compare.xsh`, `absence-lookups.xsh` | 102: unresolved-name 76, unknown-type 16, unknown-method 10 | 102: passed-to-failed 91, match 11 (outcomes: failed 91, passed 11, refused 0) |

The check/load first causes in scope dropped out of both slices
(unknown-type 20, unresolved-name 94, unknown-method 15, load.file-not-found 18
removed); check-passing tests now reach lowering/evaluation where unsupported
runtime constructs fail instead of refusing, and two tests that previously
refused now match. The remaining slice1 new `refused/check.type-mismatch` rows
are genuine remaining checker gaps (optional/branch narrowing). The 20
`refused/diagnostic` slice1 rows are `xsht: missing exact test ID` for
`core/tests/...` paths from `bxsht_runner.blood` exact-id discovery (it walks
only `tests/` and cannot reach `core/`, `bench/`, `dev/` or `formal/` case
symlinks); `bxsht_runner.blood` is forbidden to this lane. Direct verification
of `tests/xsh/test-arch.xsh` and `core/tests/test-arch.xsh` with `xsht check`
reports clean, so the checker changes are active; the runner discovery gap
blocks those roots until its owner updates it. `outcome/passed-to-failed` is
not a protected regression and is the expected next frontier layer (runtime
lowering/evaluation).

## Remaining gaps

- `NK_RUN`/`run.*` lowering and host process execution are still absent, so
  `showcase/tests/test-{bench,hosts-ping,hyperfine,perf-collapse,xfetch}.xsh`
  still fail at runtime (`membership on incompatible values` from the previous
  unit-valued run form); the showcase scripts also need parser/runtime support
  for `cli.parse`, `process`, `time`, etc. Not faked.
- Dotted `use` and `as` aliases are recovered by loader/checker from spans
  because parser.blood is owned by a parallel lane; once parser emits full use
  paths this adapter can be removed.
- Imported module parse errors (for example `core/tests/support/uu.xsh`) now
  surface as parser diagnostics rather than load.file-not-found; parser lane owns
  those grammar gaps. In addition, `bxsht_runner.blood` exact-id discovery walks
  only `tests/`, so `core/`, `bench/`, `dev/` and `formal/` case paths fail with
  `xsht: missing exact test ID` before loading; fixing that runner path is
  outside this lane
- Checker still rejects several constructs that need narrowing/optional/guarded
  control (`guarded-control.xsh`, `binding-defects.xsh`, `formatter-layout.xsh`,
  `private-proc-returns.xsh` print expressions), and `cd` command syntax.
- Standard module signatures beyond the explicitly typed `test`, `json`,
  `bytes`, `set` helpers use inventory names and dynamic `Any` results; method
  and field resolution is intentionally partial.
- `XSH_MODULE_PATH` environment roots are not read because adding
  `needs { std.sys.Env }` to the loader would require editing forbidden
  `main.blood` (`run_file` has no Env capability).
- Standards selection on the diff named `executable-contracts`,
  `os-boundaries`, and `typed-values`; seeded tests cover the executable
  contracts/negative controls, `os-boundaries` is a false trigger from the
  `is_symlink` method-name string, and string dispatch for language type names
  follows existing checker convention (not migrated to an enum in this slice).
