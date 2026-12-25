# Frontier names lane — unresolved names and named arguments

Branch `lane/frontier-names`, started from `origin/main` `41319c2`, merged with
`origin/main` `4406da8e` (`54edae2e`) and then with `origin/main` `cbe2fa20`
(PR #42 frontier-types, on top of the Blood v0.0.22 promotion `c28f93ce`) in
`aa2a86e5`. Scope is macOS arm64 only. Commits on the branch:

- `b0664999` `feat(bxsh): resolve standard names and bind named arguments`
- `54edae2e` merge of `origin/main` `4406da8e`
- `aa2a86e5` merge of `origin/main` `cbe2fa20`

The lane owns `apps/bxsh/src/{checker,core,loader,x12a_std}.blood`,
`apps/bxsh/tests/frontier_names_tests.blood` and this receipt. The frozen XSH
source tree (`.work/xsh-ref`) and the protected 486 baseline are unchanged.

## Merge with PR #42 (`cbe2fa20`)

`origin/main` `cbe2fa20` touched `apps/bxsh/src/{checker,core,parser}.blood`
and added `apps/bxsh/tests/frontier_types_tests.blood` and
`receipts/frontier-types/`. Only `apps/bxsh/src/checker.blood` conflicted, in
two places: the `Checker` struct field list and `checker_new()`'s initializer.
PR #42 adds `type_params: Vec<u32>` (bound while checking generic type
declarations and aliases); this lane adds `cur_fn_decl`, `scratch`,
`cur_is_script`, `stage_blocks`, `loop_depth` and `without_depth`. The
resolution keeps both sets of fields in the struct and both initializers in
the constructor. `apps/bxsh/src/core.blood` (lane top-level `let` table and
`fn_top_decl` plus PR #42's `alias_rhs`/`alias_decl`) and
`apps/bxsh/src/parser.blood` auto-merged without conflicts. `resolve_type_ref`
is PR #42's lazy alias/qualified/generic resolution; the lane does not touch
it. Both PR #42's `frontier_types_*` tests and this lane's
`frontier_names_*` tests run and pass on the merged tree.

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
modified. The parser file in the merged tree is PR #42's.

## Gates (merged tree, Blood v0.0.22 compiler pin)

Warm build (`sh scripts/bootstrap-chain.sh dev-apps-build` with
`XDG_CACHE_HOME=TRANSFUSION_CACHE=<MAIN>/.work/cache`) reused the shared
verified store entry:

- `dev-store HIT` identity
  `6b2ddd248b46432b8963289ab38ba552fe9b0e332ca375b7b29b043523e1a7b5`
- store entry
  `<MAIN>/.work/cache/devbuild/entries/6b2ddd248b46432b8963289ab38ba552fe9b0e332ca375b7b29b043523e1a7b5`
- `stage4` sha256
  `c3ee21e946aedfb12469d5bb210bc942593ff98e915c6a04df65faba6e66e348`
- sealed std-store manifest sha256
  `345972e6124c3c35dcfa9df5095890a7af920673349419a5362148a933efc83d`
- both `bxsh.main` and `bxsht.main` checks `ok:true`, `diagnostics: []`,
  `rc=0`, total elapsed 66 s (11 s + 15 s build steps), producing:
- candidate `xsh` sha256
  `bec7121f299646f9f7b4312efea891d1e82b481eb311ea3cd529408b3210ec8b`
  (1,233,280 B)
- candidate `xsht` sha256
  `ad3abfa0989ee3a62fdca1b47d58880cf37471ea7fbfa4cdcf6fa3f88e421a86`
  (1,481,505 B)

Stage4 checks from the staged workspace `.work/chain/apps-ws` with
`BLOOD_STD_STORE=.work/chain/dev-std-store BLOOD_OBJ_CACHE=0`:

- `stage4 --db .work/chain/db-check-merged --json check` → `ok: true`,
  `diagnostics: []` (0 diagnostics).
- `stage4 --db .work/chain/db-test-merged --json test bxsh` (uncached:
  0 cached) → **67 picked, 67 executed, 0 cached, 67 passed, 0 failed,
  0 refused, 0 skipped**, `ok: true`, `exit_code: 0`. The 67 are the
  pre-existing `bxsh` tests plus PR #42's three `frontier_types_*` tests and
  this lane's three `frontier_names_*` tests.

S1 oracle (`python3 scripts/oracle.py verify`, shared `<MAIN>/.work/ref`
reference, candidate `.work/chain/out`, receipt
`apps/bxsh/compat/reference/reference-set.json`, build
`receipts/oracle/build/reference-build.json`):

- `pass: true`, `verdicts: {"match": 7}`, `problems: []`.

Protected baseline:

- Scoped frontier over the 163 files containing the protected 486 ids
  (`--jobs 2 --timeout 10 --memory-mb 512 --baseline
  apps/bxsh/compat/frontier/baseline.json`), 1,794 reference tests in scope:
  `matched 494` (477 passed, 17 failed), `differ 1,300`, `refused 0`,
  `problems: []`; `protected: count 486, matched 486, regressed []`.
  Elapsed 933.5 s.

Target-slice scoped frontier (the 196 files above, 3,557 reference test
bodies, same bounded flags and baseline, elapsed 1,051.6 s):

- run result: `matched 27` (18 passed + 9 failed), `differ 1,987`,
  `refused 1,543`, `problems: []`.
- first-cause distribution: `refused/check.unresolved-name` **0**,
  `refused/check.argument-name` **0**; the 3,557 rows moved to
  `outcome/passed-to-failed` 1,947, `refused/check.type-mismatch` 857,
  `refused/check.membership-type` 178, `refused/check.unknown-method` 115,
  `refused/check.display-conversion` 108, `refused/check.unresolved-call` 91,
  `refused/check.duplicate-name` 62, `refused/check.for-source` 40,
  `refused/check.slice-type` 35, `outcome/skipped-to-failed` 30,
  `match` 27, `refused/check.unknown-module-api` 25,
  `refused/check.assign-type` 12, `refused/verify.invalid-ir` 11,
  `refused/check.index-type` 9, `error/memory-limit` 8, `error/exit-101` 1,
  `timeout/timeout` 1.
- The `protected.regressed` list from this filter contains the 486 protected
  ids only because none of them live in the 196 target files (the two file
  sets are disjoint; 0 in-filter protected ids; out-of-filter baseline ids,
  ignored per the brief), and the runner exits 1 on unmatched rows. The
  in-scope protected check is the 163-file run above: 486/486 matched,
  0 regressed.
- Direct `.work/chain/out/xsht check --format json` over the 196 files
  (cwd `<MAIN>/.work/xsh-ref`) agrees: 0 files have `check.unresolved-name`
  or `check.argument-name` as their first diagnostic; 144 files produce no
  diagnostic at all; the remaining 52 start at `check.type-mismatch` 23,
  `check.display-conversion` 8, `check.unknown-method` 5,
  `check.membership-type` 4 and 12 other codes.

## Reproduce

```sh
export XDG_CACHE_HOME=<MAIN>/.work/cache
export TRANSFUSION_CACHE=<MAIN>/.work/cache
export HOME="$PWD/.work/home" TMPDIR="$PWD/.work/tmp" BLOOD_COLOR=never
mkdir -p .work/home .work/tmp
sh scripts/bootstrap-chain.sh dev-apps-build

ENTRY=$(awk '$1 == "dev-store" && $2 == "HIT" { print $3 }' \
  .work/chain/logs/dev-apps-build.log | tail -n 1)
STD_STORE="$PWD/.work/chain/dev-std-store"
(cd .work/chain/apps-ws && env BLOOD_STD_STORE="$STD_STORE" BLOOD_OBJ_CACHE=0 \
  "$ENTRY/stage4" --db "$OLDPWD/.work/chain/db-check-merged" --json check)
(cd .work/chain/apps-ws && env BLOOD_STD_STORE="$STD_STORE" BLOOD_OBJ_CACHE=0 \
  "$ENTRY/stage4" --db "$OLDPWD/.work/chain/db-test-merged" --json test bxsh)
```

`apps/bxsh/tests/frontier_names_tests.blood` is committed under
`apps/bxsh/tests` and staged by the build; no manual copy is needed.

Scoped frontier file lists derived from the committed baseline artifacts
(`apps/bxsh/compat/frontier/baseline.json` and
`apps/bxsh/compat/frontier/frontier.tsv.gz`):

```sh
python3 - <<'EOF' > .work/tmp/protected_files.txt
import json
b = json.load(open('apps/bxsh/compat/frontier/baseline.json'))
print('\n'.join(sorted({x['test_id'].split('::')[0] for x in b['protected']})))
EOF
python3 - <<'EOF' > .work/tmp/target_files.txt
import csv, gzip
rows = csv.DictReader(gzip.open('apps/bxsh/compat/frontier/frontier.tsv.gz', 'rt'), delimiter='\t')
files = sorted({r['path'] for r in rows if r['first_cause'] in
                ('refused/check.unresolved-name', 'refused/check.argument-name')})
print('\n'.join(files))
EOF

python3 scripts/oracle.py verify \
  --reference-dir <MAIN>/.work/ref --candidate-dir .work/chain/out \
  --reference-record apps/bxsh/compat/reference/reference-set.json \
  --build-record receipts/oracle/build/reference-build.json \
  --receipt-dir .work/tmp/fn/ov --path-receipts-dir .work/tmp/fn/ov/path \
  --out .work/tmp/fn/ov.json

ARGS=$(sed 's/^/--file /' .work/tmp/protected_files.txt | tr '\n' ' ')
python3 scripts/frontier.py run --candidate .work/chain/out/xsht \
  --candidate-xsh .work/chain/out/xsh \
  --source <MAIN>/.work/xsh-ref \
  --reference-dir apps/bxsh/compat/reference/native \
  $ARGS --jobs 2 --timeout 10 --memory-mb 512 \
  --baseline apps/bxsh/compat/frontier/baseline.json \
  --out-dir .work/frontier/names-protected-merged

ARGS=$(sed 's/^/--file /' .work/tmp/target_files.txt | tr '\n' ' ')
python3 scripts/frontier.py run --candidate .work/chain/out/xsht \
  --candidate-xsh .work/chain/out/xsh \
  --source <MAIN>/.work/xsh-ref \
  --reference-dir apps/bxsh/compat/reference/native \
  $ARGS --jobs 2 --timeout 10 --memory-mb 512 \
  --baseline apps/bxsh/compat/frontier/baseline.json \
  --out-dir .work/frontier/names-target-merged
```

## Remaining gaps / deferred

- Valid stream-stage expressions now pass the checker, but lowering
  (`apps/bxsh/src/lower.blood`, owned outside this lane) still does not
  evaluate stream stages; the checker tags stage calls with an unsupported
  standard-method selector so a runtime stage use fails rather than silently
  succeeding. Full stage runtime semantics remain a separate lane/bucket.
- Other first causes surfaced after the name/argument refusals move off the
  target buckets (checker/type inference/stdlib surface, listed above) are
  outside this slice; no protected id was changed and all 486 protected
  outcomes remain matched.
- The over-strict compatibility guards (mutable top-level bindings rejected
  from callables, stage runtime trap tag, `without`-scope command rejection,
  record-field assignment on `Any` rejected) are documented here as
  deliberate ratchet guards where the candidate checker lacks the reference's
  full inference/effect analysis; they are general rules, not per-fixture
  patches.
- macOS arm64 only; Linux/musl/ELF unrun and unqualified.
