# Frontier types lane — qualified and generic type references

Scope: macOS arm64 (`aarch64-apple-darwin`) only. This receipt covers the
re-anchored compatibility-frontier `refused/check.unknown-type` slice
(5,749 rows across 247 files), not platform qualification. Production XSH
and the frozen reference source `$MAIN/.work/xsh-ref` were not modified.

`<WT>` is the lane worktree, `<CACHE>` the shared cache, `<MAIN>` the main
checkout. The worktree scratch cache `<WT>/.work/cache/buildlib-xsh` points
at `<CACHE>/buildlib-xsh` so the task script's post-build `bootstrap-macho`
note finds the shared runtime; this is ignored scratch environment, not a
tracked change.

## Inputs

| Input | Value |
| --- | --- |
| Base main | `41319c2` (`origin/main` at branch start) |
| Merged `origin/main` before push | `071ec0e` (includes `6d53445` PR #38 CLI argv / PR #39 corpus docs, and `a68d14a`/`071ec0e` TRF-30 D10 receipt); merge commits `e0199a3` and `5240c90` |
| Compiler store identity | `c580e06dc39b6550c04071477f3f0db493c24fd50b55a7bf7194e15fa868c770` |
| Shared dev store | `<CACHE>/devbuild/entries/c580e06dc39b6550c04071477f3f0db493c24fd50b55a7bf7194e15fa868c770` (`verified store HIT`) |
| Compiler `stage4` SHA-256 | `fc7812caebd233a66e066c2f31e897b6e431e97f6e432f02fb8704d0f7a75435` (41,742,035 B) |
| `std_store_manifest_sha256` | `f644ab0b46cd11626f363c01de581f6512504cd9b3078c02d183e18acd6c28bb` |
| `std_store_sysroot_k2_sha256` | `406c1d601230325576353580fb6dfc27002513f1512ac60c38565b01275b1d2a` (9,049 B) |
| Host | macOS arm64 (`Darwin/arm64`) |
| Built `xsh` | 1,297,952 B, SHA-256 `6bc94915150a576ae3eeb7986f4848824856babd93005f2daefd44ff31ad180c` |
| Built `xsht` | 1,546,049 B, SHA-256 `249470f08213c3db31fc5aa66ca1727aa834cbc525812f2b880bd9f2c78545f2` |
| Frontier baseline | `apps/bxsh/compat/frontier/baseline.json` (protected 486 on main `48edd20`) |
| Slice baseline rows | `apps/bxsh/compat/frontier/frontier.tsv.gz` (identical slice counts to `$MAIN/.work/frontier/main-48e-run-a/frontier.tsv`) |

Commits on `lane/frontier-types`:

- `891f58b` `fix(bxsh): resolve qualified and generic type references`
- `6c748fd` `test(bxsh): cover qualified require schema targets`
- `e0199a3` merge `origin/main` (`6d53445`)
- `5240c90` merge `origin/main` (`071ec0e`, docs/D10 receipts only; no `apps/`, `libs/`, `scripts/`, `locks/` or identity-input changes, so the final binaries and gate results above apply unchanged)
- receipt commit: `receipts/frontier-types/README.md` plus this directory

## Changes

- `apps/bxsh/src/parser.blood`: capture generic type declaration parameter
  names as `NK_TYPEPARAM` children of `NK_TYPEDECL` instead of skipping the
  parameter list; non-generic declarations are unchanged.
- `apps/bxsh/src/core.blood`: store each alias's RHS node and declaration
  node (`alias_rhs`, `alias_decl`) so the checker can resolve aliases lazily
  in their own declaration parameter context.
- `apps/bxsh/src/checker.blood`:
  - resolve `mod.Type` / dotted module paths through the current module's
    `use` bindings (`find_qualified_type`, `find_module_type`), including
    aliases, records, enums and error families in imported modules;
  - resolve standard-module types: the pinned registry's standard module
    enum set (`archive.*`, `ssh.Certainty`, `sqlite.*`, `fs.Durability`,
    `net.Shutdown`) and standard inventory records, plus the standard error
    family names (`NetError`, `CodecError`, `ArchiveError`, `SshError`,
    `SqliteError`, alongside existing prelude names);
  - bind generic type declaration parameters to `Any` while resolving that
    declaration's alias RHS and record fields, and validate generic type
    arguments after resolving the named type;
  - model `NonEmpty[T]` as `List[T]` for type-reference acceptance, including
    `.require(NonEmpty[...])` type-expression positions;
  - resolve aliases lazily with their declaration parameter context;
  - extend type-expression resolution to qualified dotted names, named
    generic applications, and optional type expressions (`T?` in `require`).
- `apps/bxsh/tests/frontier_types_tests.blood`: three seeded tests:
  - `frontier_types_qualified_imported_types_resolve`: dotted `use` +
    `as` alias, imported record/enum/error/alias fields, qualified call
    return, qualified `require(forms.Count)`, and a loaded-module missing
    member negative control (`uu.Missing` stays `check.unknown-type`);
  - `frontier_types_generic_declarations_and_prelude_types_resolve`:
    generic record/alias declarations, `NonEmpty` type refs and `require`
    positions, `Int?` schema target, generic record schema target, and
    `ssh.Certainty` / `SshError`;
  - `frontier_types_unknown_declarations_stay_rejected`: negative controls
    for unknown qualified type with no module (`absent.Type`), unknown
    generic argument (`Box[MissingArg]`), unknown `NonEmpty` argument,
    unknown standard-module qualifier (`ssh.Nope`), unknown bare type, and
    unknown qualified `require` schema target.
- `receipts/frontier-types/slice-counts.tsv`: full per-file before/after
  counts for all 247 affected files.

No edits were made by this lane to `main.blood`, `x10cli_args.blood`,
`bxsht_runner.blood`, `evaluator.blood`, `x12a_*.blood`, `libs/`,
`scripts/`, `locks/`, `TODO.md`, `docs/roadmap.md`, `apps/bxsh/parity/` or
`apps/bxsh/compat/`. The `origin/main` merge brought PR #38's
`main.blood`/`x10cli_tests.blood` changes without local edits.

## Before/after — refused/check.unknown-type slice

Before (committed baseline, main `48edd20`): 5,749 rows on 247 files, all
first cause `refused/check.unknown-type`, across 93 distinct type names.
Top details: `uu.Scene` 2,457, `uu.Ran` 1,251, `contract.CommandSpec` 165,
`report_model.TextObservation` 140, `target_policy.HostOs` 124,
`NonEmpty` 69, `util_linux.Runtime` 57, `report.ObservationState` 57,
`syscpu.CpuSource` 56, `smart.SmartValues` 55.

After (full sweep `.work/frontier/types-full`): 5,749 rows on 247 files,
**unknown-type first-cause rows: 0**; an `xsht check --format json` scan of
all 247 files found zero remaining `check.unknown-type` diagnostics (not
only first diagnostics). All 5,749 rows remain refused under their next
checker cause:

| new first cause | rows | files |
| --- | ---: | ---: |
| `refused/check.argument-name` | 1,726 | 59 |
| `refused/check.type-mismatch` | 1,674 | 50 |
| `refused/check.unresolved-name` | 554 | 34 |
| `refused/check.display-conversion` | 502 | 21 |
| `refused/check.unknown-module-api` | 501 | 35 |
| `refused/check.unknown-variant` | 357 | 21 |
| `refused/check.unresolved-call` | 172 | 15 |
| `refused/check.duplicate-name` | 139 | 2 |
| `refused/check.unknown-method` | 123 | 9 |
| `refused/check.require-target` | 1 | 1 |
| **unknown-type** | **0** | **0** |

Largest affected files (full 247-file table in
[`slice-counts.tsv`](slice-counts.tsv)):

| file | before rows | after rows | after first cause |
| --- | ---: | ---: | --- |
| `tests/xsh/system-report.xsh` | 140 | 140 | `refused/check.unknown-variant` |
| `dev/tests/test-gates.xsh` | 133 | 133 | `refused/check.duplicate-name` |
| `core/tests/test-uu-numfmt-2.xsh` | 90 | 90 | `refused/check.type-mismatch` |
| `core/tests/test-uu-ls-1.xsh` | 84 | 84 | `refused/check.argument-name` |
| `core/tests/test-uu-sort-2.xsh` | 83 | 83 | `refused/check.argument-name` |
| `core/tests/test-uu-ls-2.xsh` | 81 | 81 | `refused/check.argument-name` |
| `core/tests/test-uu-cp-2.xsh` | 80 | 80 | `refused/check.argument-name` |
| `core/tests/test-uu-cp-3.xsh` | 80 | 80 | `refused/check.argument-name` |
| `core/tests/test-uu-mv-1.xsh` | 80 | 80 | `refused/check.type-mismatch` |
| `core/tests/test-uu-numfmt-1.xsh` | 80 | 80 | `refused/check.argument-name` |
| `core/tests/test-uu-sort-1.xsh` | 80 | 80 | `refused/check.argument-name` |
| `core/tests/test-uu-cksum-1.xsh` | 79 | 79 | `refused/check.argument-name` |
| `core/tests/test-uu-install-1.xsh` | 79 | 79 | `refused/check.type-mismatch` |
| `core/tests/test-uu-tail-1.xsh` | 79 | 79 | `refused/check.type-mismatch` |
| `core/tests/test-uu-seq-1.xsh` | 78 | 78 | `refused/check.type-mismatch` |

## Commands and gates

All commands run from `<WT>`.

Build (warm shared store HIT):

```sh
export XDG_CACHE_HOME=<CACHE>
export HOME="$PWD/.work/home" TMPDIR="$PWD/.work/tmp" BLOOD_COLOR=never
mkdir -p .work/home .work/tmp .work/cache
ln -s <CACHE>/buildlib-xsh .work/cache/buildlib-xsh
sh bootstrap/buildlib-tasks build.xsh run apps/build
```

Result: rc 0; `verified store HIT`; `dev-store HIT`; both `bxsh.main` and
`bxsht.main` builds `ok: true`, 0 diagnostics; `dev-apps-build ok`; final
binary hashes above.

Stage4 check (fresh DB, staged `apps-ws`):

```sh
ENTRY=$(awk '$1 == "dev-store" && $2 == "HIT" { print $3 }' .work/chain/logs/dev-apps-build.log | tail -n 1)
STD_STORE="$PWD/.work/chain/dev-std-store"
DB="$PWD/.work/chain/db-types-check-final"
(cd .work/chain/apps-ws && env BLOOD_STD_STORE="$STD_STORE" BLOOD_OBJ_CACHE=0 \
    "$ENTRY/stage4" --db "$DB" --json check)
```

Result: rc 0, `ok true`, **0 diagnostics**.

Stage4 `test bxsh` uncached (fresh DB, `BLOOD_OBJ_CACHE=0`):

```sh
DB="$PWD/.work/chain/db-types-test-final2"
(cd .work/chain/apps-ws && env BLOOD_STD_STORE="$STD_STORE" BLOOD_OBJ_CACHE=0 \
    "$ENTRY/stage4" --db "$DB" --json test bxsh)
```

Result: **picked 64, executed 64, cached 0, passed 64, failed 0,
skipped 0, refused 0**. Base `41319c2` had 60 existing tests; after merging
`origin/main` `6d53445` (PR #38 adds one `x10cli_tests.blood` test), the
suite is 61 existing + 3 new `frontier_types_*` tests = 64. All three new
tests appear in `choices` and pass (their negative controls observe
`check.unknown-type` with the expected undeclared names).

S1 oracle verify (final binaries):

```sh
python3 scripts/oracle.py verify \
  --reference-dir <MAIN>/.work/ref --candidate-dir .work/chain/out \
  --reference-record apps/bxsh/compat/reference/reference-set.json \
  --build-record receipts/oracle/build/reference-build.json \
  --receipt-dir .work/tmp/oracle-types-final --path-receipts-dir .work/tmp/oracle-types-final/path \
  --out .work/tmp/oracle-types-final.json
```

Result: `pass: true`, `problems: []`, `verdict_counts: {"match": 7}`.

Full frontier sweep with protected baseline:

```sh
python3 scripts/frontier.py run \
  --candidate .work/chain/out/xsht --candidate-xsh .work/chain/out/xsh \
  --source <MAIN>/.work/xsh-ref --reference-dir apps/bxsh/compat/reference/native \
  --out-dir .work/frontier/types-full --timeout 10 --jobs 2 --memory-mb 512 \
  --baseline apps/bxsh/compat/frontier/baseline.json
```

Result: EXIT 0, elapsed 377.752 s, complete full scope 1,235 files /
17,829 tests. Counts: matched **489**, refused 14,266, differ 3,074.
Protected: **count 486, matched 486, regressed []** — all 486 baseline
protected ids remain `match`. The 247 affected files contain **0 protected
ids**, so their in-filter protected regression count is 0; the full sweep
confirms all 486 globally. The 3 additional matches are
`tests/xsh/generic-constructors.xsh::test_generic_constructor_context_anchors_null_empty_and_unused_parameters`,
`...::test_generic_constructor_context_reaches_nested_container_instances`,
and `...::test_generic_constructor_uses_annotated_function_slots_and_returns`
(all reference `passed`, previously `passed-to-failed`), enabled by the
generic type declaration resolution; they are new matches, not baseline
protected ids.

Standards gate: `standards select --base 41319c2` and
`standards gate --base origin/main` (commit `6c748fd`) selected
`executable-contracts` and `typed-values`. The diff was reviewed directly
(no delegation harness in this lane) against both standards; no must-fix
findings. `executable-contracts` is satisfied by the seeded positive and
negative Blood tests and the frontier/oracle gates. `typed-values`: the
added comparisons are interned compiler source-name tokens and the pin's
standard module/enum/type name set resolved through the existing name
tables, not decisions on free-form error text or user data; the report
item is recorded here. No fix commit was needed; the reviewer worktree was
retired.

## Unsupported, deferred and gaps

- This lane eliminates the `check.unknown-type` slice only. All 5,749
  baseline rows remain refused under later checker causes listed above;
  no affected file's tests match the frozen reference yet. Those causes
  are separate lanes/scope.
- `NonEmpty[T]` resolves as `List[T]` for type-reference acceptance. The
  non-empty refinement itself (validated literals, `.first()`/`.last()`
  receiver methods, narrowing) is not modeled here, so tests that rely on
  those operations surface later causes such as `check.unknown-method` or
  `check.display-conversion`.
- Generic type declaration parameters bind to `Any` while resolving the
  declaration's fields/alias RHS; generic applications validate argument
  types and resolve the base declaration but do not instantiate per-use
  field substitution or rank-1 inference. The 3 newly matched
  `generic-constructors.xsh` tests are the measured subset that improved.
- Standard module enums (`archive.*`, `ssh.Certainty`, `sqlite.*`,
  `fs.Durability`, `net.Shutdown`) resolve as `Any`, not closed enum
  families/variants; standard error family names resolve as builtin
  record schemas without variant tables. Variant checking remains a later
  cause (for example `tests/xsh/ssh-connect.xsh` moves from unknown-type to
  `check.unknown-variant`).
- Linux/musl qualification is deferred; no cross-build was run or claimed.
- No PR was opened.
