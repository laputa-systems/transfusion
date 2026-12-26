# Frontier check2 lane — membership, slice, for-source, assign, index, duplicate-name, unresolved-call, parse.unexpected-token

Scope: macOS arm64 (`aarch64-apple-darwin`) only. This receipt records a
compatibility-frontier slice of BXSH against the frozen native XSH reference
receipts. Production XSH, the frozen reference source tree (`$MAIN/.work/xsh-ref`)
and the pinned Blood compiler were not modified.

`<WT>` is the lane worktree, `<MAIN>` the main checkout, `<CACHE>` the shared
cache (`$MAIN/.work/cache`).

## Inputs

| Input | Value |
| --- | --- |
| Base main | `daf342f6` (`origin/main` at branch start) |
| Merged `origin/main` before push | `93e50957` (`chore(frontier): ratchet protected baseline to 610 on v0.0.22 main`); fast-forward merge, no conflicts, apps sources unchanged by the merge |
| Compiler store identity | `6b2ddd248b46432b8963289ab38ba552fe9b0e332ca375b7b29b043523e1a7b5` |
| Shared dev store | `<CACHE>/devbuild/entries/6b2ddd248b46432b8963289ab38ba552fe9b0e332ca375b7b29b043523e1a7b5` (`verified store HIT`) |
| Compiler `stage4` SHA-256 | `c3ee21e946aedfb12469d5bb210bc942593ff98e915c6a04df65faba6e66e348` |
| `std_store_manifest_sha256` | `345972e6124c3c35dcfa9df5095890a7af920673349419a5362148a933efc83d` |
| Host | macOS arm64 (`Darwin/arm64`) |
| Built `xsh` | 1,233,312 B, SHA-256 `579c965e2911c851448d9c29c4eaa795722a926f235985ddc586268db2bd7d75` |
| Built `xsht` | 1,498,017 B, SHA-256 `b2bbcf1080768a911d409e07700c715179c7a27188f3a87b5622715ec8baf4da` |
| Branch | `lane/frontier-check2` |

The protected baseline on `origin/main` (`93e50957`) is 610 ids across 199
files (the prior 486 ids across 163 files plus 124 ids ratcheted on main while
this lane ran; `receipts/frontier/baseline-protected-486.json` keeps the old
snapshot). All 610 protected ids were checked.

## Changes

- `apps/bxsh/src/parser.blood`:
  - accept `export nominal type ...` declarations (the `nominal` keyword was
    skipped only for bare `nominal type` declarations);
  - remove the pipeline-stage dot-suffix loop in `parse_pipe_stage` so a
    suffix after a stage call (`|> last()?.lower()`) applies to the pipeline
    value instead of being absorbed into the stage name;
  - parse a bare `@name` spread argument in a `run` form with `parse_run_var`
    so a following spaced `.` stays a command argument (`run ... lint @flags .`)
    instead of being read as a member access;
  - recognise `run.stream` forms (`RUN_STREAM_TEXT`, `RUN_STREAM_BYTES`).
- `apps/bxsh/src/checker.blood`:
  - membership operand typing for `Bytes` (Bytes needle), `Path` (Str/Path
    needle, with the `Path membership requires Str or Path` diagnostic), and
    records (Str needle; the builtin `Set` stand-in accepts any needle);
  - shared `iter_item_ty` for `for` loops, list comprehensions and record
    clauses: unwrap a `Result` container, iterate `Bytes` as `Int`, and accept
    the builtin `Set`/`Stream` record stand-ins;
  - record string indexing (`record["field"]`, literal key typed from the
    declared field, dynamic Str key typed `Any`, non-Str key rejected);
  - list pattern rest (`[head, ..tail]`) binds the rest variable to the list
    type rather than the element type;
  - duplicate-name ignores wildcard `_` bindings;
  - value-pipeline stages (`|>`): stream stages keep their existing checks;
    other calls with an identifier callee and no `_` hole check as a method
    call on the piped receiver (`|> join("-")`, `|> drop(2)`, `|> repeat(n)`),
    and other stages take the expression's type;
  - alias record constructors (`type Alias = Record`; `Alias(field: ...)`
    resolves to the underlying record's constructor);
  - default parameter literal type inference for unannotated parameters
    (`input = b""` -> Bytes, string/path/int/bool/list literals);
  - standard-module result typing for `bytes.*` (`concat`/`from_text` ->
    Bytes, `from_ints`/`zero`/`pack_le`/`pack_be`/`squeeze`/`read_at` ->
    `Result[Bytes, Error]`, `unpack_*`/`write_at`/`repeat_prefix_count` ->
    `Result[Int, Error]`, `resize`/`zero_at` -> `Result[Unit, Error]`,
    `copy`/`copy_file` -> `Result[Any, Error]`, `human` -> Str),
    `linux.recvfrom` -> `Result[{data: Bytes, address: Any}, Error]` (builtin
    record) and `Path.lines()` -> `Result[List[Str], Error]`.
- `apps/bxsh/tests/frontier_check2_tests.blood`: two seeded tests:
  - `frontier_check2_membership_slices_iteration_index_and_bindings_check`:
    positive checker coverage for nominal/record types, membership on
    records/Bytes/Path, Bytes/Result/Set/Stream iteration, slice/index of
    records and Bytes, alias constructors, `Path.lines()`, list pattern rest,
    compound assignment on rest, value pipeline method stages
    (`repeat`/`join`/`drop`/`map`+`last`) and `run.stream --bytes`;
  - `frontier_check2_negative_controls_still_reject_bad_operations`: 12
    negative controls (see below) asserting that real type/shape errors are
    still rejected.

No edits were made to `main.blood`, `x10cli_args.blood`, `bxsht_runner.blood`,
`evaluator.blood`, `lower.blood`, `loader.blood`, `libs/`, `scripts/`, `locks/`,
`provenance/`, `upstream/`, `TODO.md`, `docs/`, `apps/bxsh/parity/` or
`apps/bxsh/compat/`.

## Before/after — full frontier

Before (`<WT>/.work/frontier/check2-before`, binary built from `daf342f6` before
lane edits, full 1,235 files / 17,829 tests, bounded `--jobs 2 --timeout 10
--memory-mb 512`, elapsed 1,565.4 s): matched 610, refused 11,394, differ
5,825, problems `[]`; protected (then-current 486 baseline, before the
`93e50957` merge) 486/486 matched, regressed `[]`. Both full sweeps agree on
the same 610 matched rows; `93e50957` ratcheted those 610 rows, so the before
and after results are directly comparable.

Target buckets on that full before sweep:

| first cause | rows | files |
| --- | ---: | ---: |
| `refused/check.membership-type` | 442 | 15 |
| `refused/check.slice-type` | 198 | 10 |
| `refused/check.for-source` | 280 | 12 |
| `refused/check.assign-type` | 12 | 1 |
| `refused/check.index-type` | 44 | 3 |
| `refused/check.duplicate-name` | 340 | 17 |
| `refused/check.unresolved-call` | 235 | 9 |
| `refused/parse.unexpected-token` | 32 | 3 |
| total | 1,583 | 70 |

After (`<WT>/.work/frontier/check2-after`, final binaries, same bounded flags
and baseline `apps/bxsh/compat/frontier/baseline.json`, elapsed 1,574.7 s):
**matched 655** (618 passed, 37 failed), **refused 10,871**, **differ 6,303**,
problems `[]`. That is +45 matched and -523 refused versus before. First-cause
distribution of the full after sweep: `outcome/passed-to-failed` 6,118,
`refused/check.type-mismatch` 5,897, `refused/check.display-conversion` 1,983,
`refused/check.unknown-method` 1,029, `refused/check.unknown-module-api` 949,
`match` 655, `refused/check.unknown-variant` 503,
`refused/check.unknown-field` 177, `outcome/skipped-to-failed` 164,
`refused/verify.invalid-ir` 126, `refused/check.unresolved-call` **89**,
`refused/check.not-callable` 50, `refused/check.unknown-type` 29,
`error/memory-limit` 14, `refused/check.named-arg` 14,
`refused/check.unresolved-name` 13, `refused/check.require-target` 12,
`outcome/skipped-to-passed` 2, `timeout/timeout` 2, `error/exit-101` 1,
`error/trap-integer_overflow` 1, `signaled/signal-15` 1. Seven of the eight
target buckets (`check.membership-type`, `check.slice-type`,
`check.for-source`, `check.assign-type`, `check.index-type`,
`check.duplicate-name`, `parse.unexpected-token`) are **0** in the full after
sweep; `refused/check.unresolved-call` is 89 (was 235).

Of the 1,583 before rows in the 70 target files, the after sweep has 39
`match` (real execution parity), 465 `differ` (now executing), 1,079 `refused`
under later checker causes, and only 89 rows still in a target bucket
(`check.unresolved-call`). The 70 files' per-test after first causes are:
`check.type-mismatch` 578, `check.unknown-method` 234, `check.display-conversion`
132, `outcome/passed-to-failed` 419, `outcome/skipped-to-failed` 44, `match` 39,
`check.unresolved-call` 89, `check.unknown-module-api` 24,
`check.unknown-variant` 22, `error/memory-limit` 2.

The 70 files that held the 1,583 before rows, checked directly with the final
`xsht check --format json`, now have first causes: `OK` 31 files / 504 rows,
`check.type-mismatch` 17 / 578, `check.unknown-method` 9 / 234,
`check.display-conversion` 8 / 132, `check.unresolved-call` 2 / 89,
`check.unknown-module-api` 2 / 24, `check.unknown-variant` 1 / 22. Seven of the
eight targeted buckets are gone from their files (no diagnostics at all, first
or later); `check.unresolved-call` has 89 rows left in two files
(`tests/xsh/stdlib/module.xsh` 84 rows for module-contract callable fields
`label`/`build`, `tests/xsh/typed-callable-verifier.xsh` 5 rows for function
values `selected`/`recovered`/`fetched`), documented as gaps below. Per-file
before/after counts are in [`slice-counts.tsv`](slice-counts.tsv).

## Gates (final tree, macOS arm64)

Build (warm shared store HIT, `XDG_CACHE_HOME=<CACHE>`):

```sh
export HOME="$PWD/.work/home" TMPDIR="$PWD/.work/tmp" BLOOD_COLOR=never
sh bootstrap/buildlib-tasks build.xsh run apps/build
```

Result: `verified store HIT`; `dev-store HIT` identity `6b2ddd24...`; both
`bxsh.main` and `bxsht.main` built `ok: true`; `dev-apps-build ok`. Rebuilding
after the seeded-test fix produced the identical `xsh`/`xsht` SHA-256s above.

Stage4 checks from `.work/chain/apps-ws` with `BLOOD_STD_STORE=.work/chain/dev-std-store`
and `BLOOD_OBJ_CACHE=0`:

- `stage4 --db <WT>/.work/chain/db-check2-final3 --json check` -> `ok: true`,
  `diagnostics: []` (0 diagnostics), exit 0.
- `stage4 --db <WT>/.work/chain/db-test-check2-final4 --json test bxsh`
  (uncached: 0 cached) -> **picked 69, executed 69, cached 0, passed 69,
  failed 0, refused 0, skipped 0**, `ok: true`, exit 0. The 67 pre-existing
  bxsh tests plus the 2 new `frontier_check2_*` tests.

S1 oracle (`python3 scripts/oracle.py verify` with
`--reference-dir <MAIN>/.work/ref --candidate-dir .work/chain/out`,
`apps/bxsh/compat/reference/reference-set.json`,
`receipts/oracle/build/reference-build.json`): `pass: true`,
`verdict_counts: {"match": 7}`, `problems: []`.

X12a selection (`--selection apps/bxsh/parity/x12a-selection.tsv`,
`--reference-record receipts/TRF-23/reference-set.json`): `pass: true`,
`verdict_counts: {"match": 2}`, `problems: []`.

Protected baseline (full after sweep against
`apps/bxsh/compat/frontier/baseline.json`): **count 610, matched 610, regressed
`[]`** (the ratcheted baseline includes the original 486 ids across 163 files
and the 124 ids added on main in `93e50957`; `problems: []`). An additional
exact-id run of all 610 protected ids through the `scripts/frontier.py` harness
internals gave `rows 610, counts {"match": 610}`.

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
  "$ENTRY/stage4" --db "$OLDPWD/.work/chain/db-check2-final3" --json check)
(cd .work/chain/apps-ws && env BLOOD_STD_STORE="$STD_STORE" BLOOD_OBJ_CACHE=0 \
  "$ENTRY/stage4" --db "$OLDPWD/.work/chain/db-test-check2-final4" --json test bxsh)

python3 scripts/frontier.py run --candidate .work/chain/out/xsht \
  --candidate-xsh .work/chain/out/xsh --source <MAIN>/.work/xsh-ref \
  --reference-dir apps/bxsh/compat/reference/native \
  --out-dir .work/frontier/check2-after --timeout 10 --jobs 2 --memory-mb 512 \
  --baseline apps/bxsh/compat/frontier/baseline.json

python3 scripts/oracle.py verify --reference-dir <MAIN>/.work/ref \
  --candidate-dir .work/chain/out \
  --reference-record apps/bxsh/compat/reference/reference-set.json \
  --build-record receipts/oracle/build/reference-build.json \
  --receipt-dir .work/tmp/ov-final2 --path-receipts-dir .work/tmp/ov-final2/path \
  --out .work/tmp/ov-final2.json
python3 scripts/oracle.py verify --selection apps/bxsh/parity/x12a-selection.tsv \
  --reference-dir <MAIN>/.work/ref --candidate-dir .work/chain/out \
  --reference-record receipts/TRF-23/reference-set.json \
  --build-record receipts/oracle/build/reference-build.json \
  --receipt-dir .work/tmp/x12a-final2 --out .work/tmp/x12a-final2.json
```

`<WT>/.work/frontier/check2-before` was produced with the same frontier command
against the pre-edit binaries (and the pre-merge baseline).

## Negative controls

`frontier_check2_negative_controls_still_reject_bad_operations` asserts each
invalid input still produces the intended diagnostic (and the stage4 `test
bxsh` run above executes it):

| input | expected diagnostic |
| --- | --- |
| `let value = 1 in b"abc"` | `check.type-mismatch` |
| `let value = 1 in p"abc"` | `check.membership-type`, `Path membership requires Str or Path` |
| `for item in value` where `value: Int` | `check.for-source`, `cannot iterate over Int` |
| `value[0..1]` where `value: Int` | `check.slice-type`, `cannot slice Int` |
| `value[0]` where `value: Int` | `check.index-type`, `cannot index Int` |
| `let value = 1; let value = 2` | `check.duplicate-name` |
| `definitely_missing(1)` | `check.unresolved-call` |
| `let = 1` | `parse.unexpected-token` |
| `record[1]` (record indexed by Int) | `check.type-mismatch` |
| `for item in supplied` where `Result[Int, Error]` | `check.for-source` |
| `1 in row` (record membership with Int) | `check.type-mismatch` |
| `1 in text` (Str membership with Int) | `check.type-mismatch` |

## Standards

`standards select --base origin/main` selected `executable-contracts` and
`typed-values`; the diff was reviewed directly (no delegation harness in this
lane). `executable-contracts`: the new seeded Blood tests and the frontier /
oracle gates are the executable contract, with explicit negative controls.
`typed-values`: added comparisons are interned compiler name/type ids through
existing name/type tables (no decisions on free-form error text or user data);
diagnostic message text is rendered for output only. No must-fix finding.

## Unsupported, deferred and gaps

- `check.unresolved-call` still has 89 rows in the two files above; resolving
  module-contract callable fields and function values needs loader/lower/
  evaluator support (files outside this lane) and the checker gap was left
  rather than broadly accepting calls through unknown `Any` values, which
  regressed protected full-inference checks (status 0 vs required refusal).
- Module-qualified record constructors in imported modules (`monotonic.Reading`,
  `boot_clock.Boot`) moved off the parse bucket to `check.unknown-module-api`
  (24 rows over 5+19 files) because standard-module call dispatch does not yet
  resolve imported record constructors; parser errors are gone.
- `refused/check.assign-type` (12 rows, `tests/xsh/pattern-aliases.xsh`) moved to
  a clean check via the list-pattern rest fix.
- Other first causes surfaced after these buckets are outside this slice.
- macOS arm64 only; Linux/musl/ELF unrun and unqualified.
- No PR was opened.
