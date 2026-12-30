# lint-effects

Scope: macOS arm64 (`aarch64-apple-darwin`) only. Linux/musl deferred.

Base: `origin/main` `ec368fa5` (`docs(TRF-41): regenerate v0.0.25 at 13332 (restored pair)`),
strict-v2 baseline 13,332 (`apps/bxsh/compat/frontier/baseline.json`).

## Result

Committed on `lane/lint-effects`:

- `ad23be58` `feat(xsh): infer exported effects and parse ctx and test clauses`
- `11f35cff` `feat(lint): add effect annotation rules and fixes`

Implemented against the pinned reference (`.work/xsh-ref`, oracle binaries
`.work/ref/xsht` / `.work/ref/xsh`):

- Effect-annotation lint rules with fixes: `lint.missing-effects`,
  `lint.prefer-inferred-private-effects` (also the cross-module redundant
  clause report), `lint.prefer-signature-cli`, `lint.try-result-assertion`.
  `xsht lint --only` accepts these codes; default runs report them; `--fix`
  validates the rewritten file (loaded by path so relative imports resolve),
  re-checks, and iterates to a fixed point.
- Parser: `ctx` blocks accept any label expression (`ctx label() { ... }`,
  `ctx f"..." { ... }`, `ctx 7 { ... }` -> `check.type-mismatch` like the
  reference) using the reference lookahead rule (`{` before a depth-0
  statement terminator, glued `ctx` and `.` rejected); capability nodes carry
  source spans for fixes; `test name [caps] { ... }` parses and bounds effect
  clauses.
- Checker/runtime: exported effects are inferred and carried through module
  value record types (functions as named callable references), so importers
  see and reject inferred effects and infer exports satisfy module contracts;
  body-required effect masks and exact-clause redundancy (recursion-aware
  fixed point) feed the lints and the runtime module contract check now reads
  the solved effect mask (`x12a_std`).

## Sub-cause table (14 baseline failures)

| Sub-cause | Rows flipped |
| --- | --- |
| `xsht lint` refused `lint.missing-effects` / `lint.prefer-inferred-private-effects` with `bxsh.unsupported` | `lint-effects.xsh` 5 rows |
| `lint.prefer-inferred-private-effects` removal rules (streams/comments/bracketed params, recursion, configurable + convergent, no reinsertion) | `lint2-effects.xsh` 4 rows |
| Lexical `ctx` block parsing + label effect visiting | `lint2-effects.xsh` 1 row |
| `lint.prefer-signature-cli` literal schema fix | `lint2-effects.xsh` 1 row |
| `lint.try-result-assertion` advice | `lint2-effects.xsh` 1 row |
| Inferred export effects through module values | `exported-effects.xsh` 1 row |
| Inferred exports satisfying module contracts | `exported-effects.xsh` 1 row |
| Redundant private clause reported across modules | `exported-effects.xsh` 1 row |

## Before/after per touched test file (baseline -> gate-final)

| File | Baseline passed | After passed/matched |
| --- | --- | --- |
| `tests/xsh/lint-effects.xsh` | 0 / 5 | 5 / 5 |
| `tests/xsh/lint2-effects.xsh` | 5 / 11 | 11 / 11 |
| `tests/xsh/exported-effects.xsh` | 4 / 7 | 7 / 7 |
| Total | 9 / 23 (14 unmatched) | 23 / 23 (0 unmatched) |

## Verification (exact commands, all run in the worktree)

Build (verified shared store HIT `23bbda29cabbb774133e1eae8dc5eb7200ef6efbce6c4a430de88f5794247ca0`):

```sh
env HOME="$PWD/.work/home" TMPDIR="$PWD/.work/tmp" XDG_CACHE_HOME=$MAIN/.work/cache \
    TRANSFUSION_CACHE=$MAIN/.work/cache TRANSFUSION_TMP="$PWD/.work/tmp" \
    TRANSFUSION_DEV_STORE=$MAIN/.work/cache/devbuild BLOOD_COLOR=never \
    SDKROOT=/Applications/Xcode.app/Contents/Developer/Platforms/MacOSX.platform/Developer/SDKs/MacOSX.sdk \
    sh bootstrap/buildlib-tasks build.xsh run apps/build
```

Built binaries: `.work/chain/out/xsh` sha256
`553c9cd5560a590a6d5f346985e0f5ae08b98f285bb0066638498c3c17c6f5c2` (5,209,392 bytes);
`.work/chain/out/xsht` sha256
`83d015e3394353fee9cee2a60a635d6bd0c7de8b19c38e1d7ab2426eb18f81fa` (6,036,657 bytes).

Targeted frontier (`.work/tmp/gate-final/run.json`):

```sh
python3 $MAIN/scripts/frontier.py run --candidate .work/chain/out/xsht --candidate-xsh .work/chain/out/xsh \
  --source $MAIN/.work/xsh-ref --baseline $MAIN/apps/bxsh/compat/frontier/baseline.json \
  --jobs 1 --timeout 300 --memory-mb 8192 --out-dir .work/tmp/gate-final \
  --file tests/xsh/lint-effects.xsh --file tests/xsh/lint2-effects.xsh --file tests/xsh/exported-effects.xsh
```

Result: `counts.matched == 23`, `differ == 0`, `unmatched == 0`; protected
`in_scope == 9`, `matched == 9`, `regressed == []`; `problems == []`.

Broader regression sample (the same 94 files as the pre-change sample; 1,183
reference rows, `.work/tmp/regress-final/run.json`):

```sh
python3 $MAIN/scripts/frontier.py run --candidate .work/chain/out/xsht --candidate-xsh .work/chain/out/xsh \
  --source $MAIN/.work/xsh-ref --baseline $MAIN/apps/bxsh/compat/frontier/baseline.json \
  --jobs 4 --timeout 300 --memory-mb 8192 --out-dir .work/tmp/regress-final \
  $(sed 's/^/--file /' .work/tmp/regress-files.txt)
```

Result: `matched == 572`, `differ == 611` (pre-existing non-adopted rows, same
as before), protected `in_scope == 555`, `matched == 555`, `regressed == []`,
`problems == []`.

Apps check (0 diagnostics):

```sh
(cd .work/chain/apps-ws && env BLOOD_STD_STORE="$WT/.work/chain/dev-std-store" BLOOD_OBJ_CACHE=0 \
  BLOOD_NO_VERDICT_CACHE=1 BLOOD_COLOR=never HOME="$WT/.work/home" TMPDIR="$WT/.work/tmp" \
  "$ENTRY/stage4" --db "$WT/.work/chain/db-lint-effects-check" --json check)
```

Result: `ok: true`, `diagnostics: []`.

`test bxsh`: `ok: true`, `passed: 455`, `failed: 0`, `executed: 455`
(including the new `apps/bxsh/tests/effects_lint_tests.blood` tests).
One full run under concurrent host load showed
`bxsh.runtime_fs_prims_mounts_statvfs_data_ranges` failing (`outcome.status`
1); running that test alone passed (`1/1`), and the full rerun passed 455/455,
so it is an environment/concurrency flake, not a regression.

Oracles (`scripts/oracle.py verify` with `--sanitize-receipts`):
s1 7/7, x12a 2/2, argv 12/12, `problems: []`
(`.work/tmp/ov-s1.json`, `.work/tmp/ov-x12a.json`, `.work/tmp/ov-argv.json`).

## Negative controls

- Reference vs candidate on `ctx 7 { print "x" }`: both report
  `check.type-mismatch` (expected Str, found Int); the old candidate
  expectation `check.unresolved-name` was stale and updated.
- Reference full `xsht lint --fix` on the tempdir fixture removes
  `[fs, error]` from the private `stage` proc; candidate now produces the
  same shape, and `xsht_lint_prefer_tempdir_fix` expected text was updated to
  the reference behavior.
- Redundancy negative controls in unit tests: `proc keep() [time] -> Int { 42 }`
  (declared superset) and recursive `proc empty_cycle() [time] { empty_cycle() }`
  are not flagged; `spin(count)` recursion whose body needs `time` is flagged.
- `test unrestricted { let _ = time.now() }` is rejected with
  `check.effect-violation`; `test restricted [] { ... }` is bounded.

## Gaps

- `lint.prefer-signature-cli` supports the reference scalar kinds
  (`Str`, `Int`, `UInt`, `Bool`, `Path`, `Duration`) and literal defaults seen
  in the reference tests; other parameter kinds/default shapes are not
  rewritten.
- `lint.try-result-assertion` only fires for direct identifier/dot calls with
  literal-like arguments (matching the covered reference rows).
- Remaining catalog lint rules outside this lane's scope stay
  unimplemented and fail closed with `bxsh.unsupported` under `--only`.
- Linux/musl qualification deferred (campaign is macOS arm64 only).
