# Frontier names lane — unresolved names and named arguments

Branch `lane/frontier-names` from `origin/main` `41319c2`. Scope is macOS
arm64 only. The lane owns `apps/bxsh/src/{checker,core,loader,x12a_std}.blood`,
`apps/bxsh/tests/frontier_names_tests.blood` and this receipt. The frozen XSH
source tree (`.work/xsh-ref`) and the protected 486 baseline are unchanged.

## Target slices (baseline `main` `48edd20`, 17,829 rows)

The two targeted first-cause buckets in `apps/bxsh/compat/frontier/frontier.tsv.gz`:

| bucket | rows | files |
| --- | ---: | ---: |
| `refused/check.unresolved-name` | 1,712 | 120 |
| `refused/check.argument-name` | 1,845 | 76 |

Those 196 files contain 3,557 rows total (all refused at baseline: 1,712
`check.unresolved-name`, 1,845 `check.argument-name`).

## What changed

General checker/name/argument rules, not fixture special-casing:

- `apps/bxsh/src/core.blood`: module-level `let` binding table (type, module,
  declaration order, mutable flag), `fn_top_decl` positions, and diagnostic
  truncation helpers used by the checker pre-pass.
- `apps/bxsh/src/checker.blood`:
  - Named arguments bind by label (`check_call_fn`): positional arguments bind
    the next positional slot, named arguments bind the matching parameter,
    defaults may be skipped, `...record` spreads bind field labels, and
    unknown/repeated parameters are `check.named-arg`.
  - Builtin `Path` namespace/constructor expressions (`Path(...)`,
    `Path.parse_bytes(...)`) check as the standard path type instead of
    unresolved names.
  - Pipeline stage recognition and checking: standard stage names and stream
    adapters (`text.lines`, `bytes.chunks`, `json.lines`, `json.stream`,
    `table.print`, `collect`, `min`, `max`, `reduce-by`, callable stages)
    resolve instead of producing `check.unresolved-name`/`unresolved-call`;
    adapters check source types/arity, aggregates check inputs, and callable
    stages check statically known signatures, erased callables, duplicate
    callables, pure callables, and stage-block loop-control/yield context.
  - Module-level `let` pre-pass and lookup: top-level bindings are visible to
    later callables and through module namespace members (`module.CONST`,
    `module.let`), with mutable top-level bindings rejected from callables.
  - Clause-keyword spill handling for the parser's split forms of `within`,
    `every`, `when`/`unless`/`backoff`/`until`/`on`; `_` and `.` placeholders
    accepted in value positions; `Path` as a bare builtin value.
  - Local `const` pattern field fix, `NK_DOT`/`NK_INDEX` assignment targets,
    record pattern field typing, record comprehension clauses, computed
    field labels, record-field callable calls, and `without` scope effect
    rejection for command expressions.
- `apps/bxsh/tests/frontier_names_tests.blood`: three seeded tests covering
  the positive rules (Path namespace, adapters, clauses, placeholders, named
  argument puns/labels/spreads, local consts, record field/index assignment,
  record patterns, module consts/lets/named imports) and negative controls
  (undeclared names, unknown/repeated named arguments, keyword-spilled
  conditions with undeclared names, `Path.parse_bytes` wrong type, unknown
  `Path` API, later top-level binding not visible earlier, missing stage).

No production XSH, parser, lexer, lowerer, evaluator or script files were
modified.

## Gates

Warm build (`apps/build`) reused the shared verified store entry:

- `dev-store HIT` identity `c580e06dc39b6550c04071477f3f0db493c24fd50b55a7bf7194e15fa868c770`
- store entry `<MAIN>/.work/cache/devbuild/entries/c580e06dc39b6550c04071477f3f0db493c24fd50b55a7bf7194e15fa868c770`
- `stage4` sha256 `fc7812caebd233a66e066c2f31e897b6e431e97f6e432f02fb8704d0f7a75435`
- candidate `xsh` sha256 `a77ff86bdf5e741ba15b07e20b2b760118f43d4fd693f4288ddcbc06b5fe7246` (1,079,568 B)
- candidate `xsht` sha256 `f9399f2c5c5e6c05d4b41855d03a43ab20844358b948061f93a3d8625b25bdc6` (1,579,041 B)
- warm `apps/build` with `TRANSFUSION_CACHE=<MAIN>/.work/cache` reported
  `verified store HIT`, both `bxsh.main` and `bxsht.main` checks `ok:true`,
  `rc=0` in 95 s, and produced the same two candidate binary digests above.
  (An earlier invocation without `TRANSFUSION_CACHE` built the same binaries
  but its ad-hoc Mach-O note failed because the worktree-local cache lacks the
  Buildlib runtime; the shared-cache run above is the recorded gate.)

Stage4 checks from the staged workspace `.work/chain/apps-ws` with
`BLOOD_STD_STORE=.work/chain/dev-std-store BLOOD_OBJ_CACHE=0`:

- `stage4 --db .work/chain/db-check-final --json check` → `ok: true`,
  `diagnostics: []` (0 diagnostics).
- `stage4 --db .work/chain/db-test-final --json test bxsh` (uncached:
  0 cached) → **63 picked, 63 executed, 0 cached, 63 passed, 0 failed,
  0 refused, 0 skipped**, `ok: true`. Three are the new `frontier_names_*`
  tests; the other 60 are the existing `bxsh` tests.

S1 oracle (`python3 scripts/oracle.py verify`, shared `<MAIN>/.work/ref`
reference, candidate `.work/chain/out`, receipt `apps/bxsh/compat/reference/reference-set.json`,
build `receipts/oracle/build/reference-build.json`):

- `pass: true`, `verdicts: {"match": 7}`, `problems: []`.

Protected baseline:

- Scoped frontier over the 163 files containing the protected 486 ids
  (`--jobs 4 --timeout 10 --memory-mb 512 --baseline apps/bxsh/compat/frontier/baseline.json`),
  1,794 reference tests in scope: `matched 494`, `differ 1,300`, `refused 0`,
  `protected: count 486, matched 486, regressed []`.

Target-slice scoped frontier (the 196 files above, 3,557 reference test
bodies, same bounded flags and baseline):

- run result: `matched 27` (18 passed + 9 failed), `differ 1,987`,
  `refused 1,543`, `problems: []`.
- first-cause distribution: `refused/check.unresolved-name` **0**,
  `refused/check.argument-name` **0**; the 3,557 rows moved to
  `outcome/passed-to-failed` 1,952, `refused/check.type-mismatch` 857,
  `refused/check.membership-type` 178, `refused/check.unknown-method` 115,
  `refused/check.display-conversion` 103, `refused/check.unresolved-call` 91,
  `refused/check.duplicate-name` 62, `refused/check.for-source` 40,
  `refused/check.slice-type` 35, `outcome/skipped-to-failed` 30, `match` 27,
  `refused/check.unknown-type` 20, `refused/check.assign-type` 12,
  `refused/verify.invalid-ir` 11, `refused/check.unknown-module-api` 10,
  `refused/check.index-type` 9, `error/memory-limit` 3, `error/exit-101` 1,
  `timeout/timeout` 1.
- The `protected.regressed` list from this filter contains the 486 protected
  ids only because none of them live in the 196 target files (out-of-filter
  baseline ids; ignored per the brief). The in-scope protected check is the
  163-file run above: 486/486 matched, 0 regressed.
- Direct `xsht check` over the 196 files agrees: none has an
  `unresolved-name` or `argument-name` first diagnostic; a large subset now
  checks clean (no diagnostic).

## Reproduce

```sh
export XDG_CACHE_HOME=<MAIN>/.work/cache
export HOME="$PWD/.work/home" TMPDIR="$PWD/.work/tmp" BLOOD_COLOR=never
mkdir -p .work/home .work/tmp
sh bootstrap/buildlib-tasks build.xsh run apps/build

ENTRY=$(awk '$1 == "dev-store" && $2 == "HIT" { print $3 }' \
  .work/chain/logs/dev-apps-build.log | tail -n 1)
STD_STORE="$PWD/.work/chain/dev-std-store"
(cd .work/chain/apps-ws && env BLOOD_STD_STORE="$STD_STORE" BLOOD_OBJ_CACHE=0 \
  "$ENTRY/stage4" --db "$OLDPWD/.work/chain/db-check-final" --json check)
cp apps/bxsh/tests/frontier_names_tests.blood .work/chain/apps-ws/bxsh/tests/
(cd .work/chain/apps-ws && env BLOOD_STD_STORE="$STD_STORE" BLOOD_OBJ_CACHE=0 \
  "$ENTRY/stage4" --db "$OLDPWD/.work/chain/db-test-final" --json test bxsh)

python3 scripts/oracle.py verify \
  --reference-dir <MAIN>/.work/ref --candidate-dir .work/chain/out \
  --reference-record apps/bxsh/compat/reference/reference-set.json \
  --build-record receipts/oracle/build/reference-build.json \
  --receipt-dir .work/tmp/fn/ov --path-receipts-dir .work/tmp/fn/ov/path \
  --out .work/tmp/fn/ov.json

python3 scripts/frontier.py run --candidate .work/chain/out/xsht \
  --candidate-xsh .work/chain/out/xsh \
  --source <MAIN>/.work/xsh-ref --jobs 4 --timeout 10 --memory-mb 512 \
  --baseline apps/bxsh/compat/frontier/baseline.json \
  --out-dir .work/frontier/names-protected \
  $(sed 's/^/--file /' .work/tmp/protected_files.txt)

python3 scripts/frontier.py run --candidate .work/chain/out/xsht \
  --candidate-xsh .work/chain/out/xsh \
  --source <MAIN>/.work/xsh-ref --jobs 4 --timeout 10 --memory-mb 512 \
  --baseline apps/bxsh/compat/frontier/baseline.json \
  --out-dir .work/frontier/names-target \
  $(sed 's/^/--file /' .work/tmp/target_files.txt)
```

## Remaining gaps / deferred

- Valid stream-stage expressions now pass the checker, but lowering
  (`apps/bxsh/src/lower.blood`, owned outside this lane) still does not
  evaluate stream stages; the checker tags stage calls with an unsupported
  standard-method selector so a runtime stage use fails rather than silently
  succeeding. Full stage runtime semantics remain a separate lane/bucket.
- Other first causes surfaced after the name/argument refusals move off the
  target buckets (checker/type inference/stdlib surface) are outside this
  slice; no protected id was changed and all 486 protected outcomes remain
  matched.
- The over-strict compatibility guards (mutable top-level bindings rejected
  from callables, stage runtime trap tag, `without`-scope command rejection,
  record-field assignment on `Any` rejected) are documented here as
  deliberate ratchet guards where the candidate checker lacks the reference's
  full inference/effect analysis; they are general rules, not per-fixture
  patches.
- macOS arm64 only; Linux/musl/ELF unrun and unqualified.
