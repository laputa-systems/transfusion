# TRF-23 — Buildlib CI-filter stdlib/host surface (macOS arm64)

## Scope

- Host/target: macOS arm64 (`aarch64-apple-darwin`) only. Linux/musl/ELF are
  deferred and not claimed.
- Lane: `lane/x12a`, feature work `faf9aa5` and receipts `eaabc91` on base
  `edd3238`, then merged with main:
  - `d3fe2d9` merge of main `3f40962` (PR #29/#30);
  - `6c7c3c5` merge of main `8dc778c` (PR #31 ratchet + PR #32
    frontier-parse);
  - `19c7f61` real-execution checker/lowering relaxations for the protected
    frontier slice;
  - `158cbe0` merge of main `ce669e9` (PR #33 frontier-parse-fix) with
    xsht-test host capability widening;
  - `9e68676` host test runtime helpers (`test.temp_*`, map indexing, Path
    parent/mkdir, Path words in `run.capture`).
  - Base main for the final tree: `ce669e9` (PR #33).  `apps/bxsh/src/main.blood`
    was not edited by this lane; `apps/bxsht/src/main.blood` only widened its
    `needs` clause with `std.sys.Process` (see below).
- Driver: unchanged pinned Buildlib fixture `ci_filter.xsh`
  (587 lines, SHA-256 `c7491b854098a3c5048817510868be2e89329f9214d506f717a4e4f3ae277038`)
  and `example-table.txt` SHA-256
  `121fe9d3e99f6d98022621a1cc634007a5118830d0a9d0ddcabb394fed35b54e`.
  The fixture was never modified or special-cased.

## Inputs and digests

- `<WT>` = lane worktree, `<MAIN>` = main checkout, `<CACHE>` = shared cache,
  `<LOCAL_BIN>` = local tools bin on PATH.
- Pinned reference binary: `<MAIN>/.work/ref/xsh`, SHA-256
  `8e73634a55cc904b7373f4cebe94939064c84646c6436ae6e8dfac010259352c`.
- Shared dev compiler store: identity
  `c580e06dc39b6550c04071477f3f0db493c24fd50b55a7bf7194e15fa868c770`
  (`dev-store HIT`), `stage4` SHA-256
  `fc7812caebd233a66e066c2f31e897b6e431e97f6e432f02fb8704d0f7a75435`.
- Staged std store: `<WT>/.work/chain/dev-std-store/sysroot.k2` SHA-256
  `406c1d601230325576353580fb6dfc27002513f1512ac60c38565b01275b1d2a`.
- Built candidates on the final merged tree (main `ce669e9`):
  - `out/xsh` 1,013,264 bytes, SHA-256
    `4f36bda7174d618cee5d1a0eda3cc688e7e26c0906fb8aba51bc06f4334379f0`
  - `out/xsht` 1,529,425 bytes, SHA-256
    `8e9fd812d84da788b38caece8dd65f6684f10a541930ce1330e57abfc0e92c48`
- Full digest list: [`digests.txt`](digests.txt).

## Merge integration

### Main `3f40962` (frontier-check, PR #29)

- Conflicts: only `apps/bxsh/src/checker.blood` (14 hunks); `core.blood`,
  `lower.blood`, `loader.blood`, `bxsht_runner.blood`, `main.blood`,
  `package.blood` auto-merged. Resolved `checker.blood` preserving both
  sides:
  - main's frontier-check work: module-root / dotted-`use` / alias resolution
    (`use_path`, `use_alias`, `find_module_by_path`), cached API inventory
    (`api_inventory_data`, `has_std_module`/`has_std_fn`/`has_std_record`/
    `has_std_method`), builtin prelude types and records (`TestContext`,
    `TestScriptOutput`, `Status`, `Record`, `Set`, `UInt`/`Float`/`Duration`),
    record equality, `Map[V]` one-argument type, ambient module typing,
    `std_method_result`/`std_module_result`/`std_call` fallbacks, lexical
    scope activation (`active_scope`/`next_scope`), implicit Result success
    tails, optional equality, `??` coalescing, `USE_TAIL_FLAG` root skipping,
    `TestContext` test parameter typing/`Any` test return.
  - TRF-23 stdlib typing: `Str`/`List`/`Map`/`Regex`/`Status`/`Path` methods,
    `json.decode`, `env.get`, `run.capture`, `Any.require(T)`, enum/error
    variants and patterns, records/collections/control flow, scope
    save/restore and `loc_base`/`loc_high` slot reuse.
- Runtime support added so main's protected frontier tests execute genuinely
  under TRF-23's real lowering/evaluator: `assert` failure rendering,
  builtin `AssertionError.Failed(message: Str)` family and Result-returning
  assertion errors, `test.expect(ctx, source, status: N)` over an in-process
  nested load/check/lower/verify/evaluate with captured stdout/stderr,
  `process.signal(name) -> Result[Signal, Error]`, parser `fail()` call
  disambiguation, block divergence typing, error-family `.message` typing,
  and variant placeholder register ordering.

### Main `8dc778c` (frontier-parse, PR #32)

- Conflicts: `checker.blood` (2 hunks), `lower.blood` (2 hunks),
  `parser.blood` (1 hunk); `lexer.blood`, `value.blood`, `core.blood`,
  `main.blood`, `loader.blood`, `bxsht_runner.blood` auto-merged.
- `parser.blood`: kept frontier-parse's `retry`/`ctx`/`with` statements and
  `fail` expression guard; TRF-23's function-call disambiguation for a
  function named `fail` (`fail()` passes through to call parsing, added as
  `peek_sym != SYM_LPAREN` on top of main's condition). TRF-23's assignment
  guard (`maybe_guard` after assignment) and `NK_ASSIGN`/`NK_FOR` index
  pattern parsing remain.
- `checker.blood`: merged main's `PK_RECORD`/`PK_LIST`/`PK_REST`/`PK_ALT`/
  `PK_ALIAS`/`PK_IS` pattern cases with TRF-23's `PK_LIT`/`PK_BOOL`/typed
  `PK_LIST`/`PK_VARIANT`/`PK_FAMILY`; for `PK_LIST` kept the typed element
  (falling back to `Any`); for `PK_FAMILY` removed main's early `return`
  placeholder in favour of TRF-23's real family-variant resolution. Merged
  main's `let pattern` handling and `NK_ASSIGN`/`NK_DEFER`/`NK_WAIT_UNTIL`/
  `NK_WHILE`/`NK_WITH` statements, added `NK_PARAM` locals in blocks.
  Removed main's placeholder `NK_LIST`/`NK_RECORD`/`NK_INDEX`/`NK_SLICE`/
  `NK_MATCH`/`NK_NULL`/`NK_COLLECT` expression fallbacks that would shadow
  TRF-23's real implementations; kept `NK_FLOAT`/`NK_PLACEHOLDER`/`NK_DURATION`/
  `NK_NULL`/`NK_CAST`/`NK_PIPE`/`NK_IS`/`NK_TRY`/`NK_SPAWN`/`NK_WAIT`/
  `NK_SCOPE`/`NK_SPREAD` and `SYM_AMP`/`SYM_PIPE` handling; kept main's `retry`
  handling in lower for `NK_TRY`/`NK_SPAWN`/`NK_WAIT`/`NK_SPREAD`.
- `lower.blood`: merged main's pattern binding (`PK_ALIAS`, `PK_RECORD`,
  `PK_ALT`, `PK_REST`, `PK_IS`, field sub-patterns), `NK_PARAM` skip, and
  statement lowerings (`NK_DEFER`, `NK_WHILE`, `NK_WITH`) with TRF-23's
  `bind_pattern`/`test_pattern` and real lowering; removed main's placeholder
  `NK_LIST`/`NK_RECORD`/`NK_MATCH`/`NK_COLLECT` expression fallbacks that
  would shadow TRF-23's real ones; kept `NK_FLOAT`/`NK_PLACEHOLDER`/`NK_DURATION`/
  `NK_CAST`/`NK_PIPE`/`NK_IS`/`NK_TRY`/`NK_SPAWN`/`NK_WAIT`/`NK_SPREAD`/`NK_SCOPE`.
- Post-merge fixture-driven fixes (all in lane-owned files, no fixture edit):
  - comprehension clauses bind through `pattern`/`bind_pattern` (named
    binders, `for x, i in` index patterns in checker/lower);
  - `maybe_guard` after assignment statements;
  - empty `{}` in a match-arm position is a block, not an empty record literal.
- Tree check: main's `apps/bxsh/src/x10cli_args.blood`,
  `apps/bxsh/tests/frontier_parse_tests.blood`, xsht-options code in
  `bxsht_runner.blood`, and `libs/formats/{json,ini,table}.blood` are present;
  no main `x12a-*` files. `main.blood` untouched by this lane.

### Main `ce669e9` (PR #33 frontier-parse-fix)

- `checker.blood` conflicts: kept TRF-23 real pattern/expression typing while
  taking main's `pattern_facet_type` / comprehension-element helpers,
  `require`/`require_exact`/`require_stripped` handling (unified with the
  TRF-23 `require` target inference), and ANY/Error-tolerant variant patterns.
  Positional variant binds (`Named(names)`, `Changed(tag, paths)`) keep their
  field types; main's NK_PAT child branch applies only to nested patterns.
- `lower.blood` conflicts: kept real assignment/index/slice/list/record/match/
  collect lowering; ignored main's placeholder-only lines.
- `tests/frontier_parse_tests.blood` from main adds 3 tests (comprehension
  binding, `.Variant {field}` facet binding, indexed list display).

### xsht test host capability (`bxsht_runner.blood` needs widening)

The captain authorized widening `needs` clauses only in
`apps/bxsh/src/bxsht_runner.blood` (plus compiler-forced package/entry/test
needs) so `xsht test` bodies can execute `run.capture` / `test.run_script`
instead of failing closed with `bxsh.unsupported: host service process is not
available`:

- `bxsht_runner.blood`: `xsht_test` and `bxsht_run` add `std.sys.Process`
  (Env already held).
- `apps/bxsht/src/main.blood`: `main` adds `std.sys.Process`.
- `xsht_options_tests.blood`/`xsht_selection_tests.blood`: provide blocks that
  call `xsht_test` add `std.sys.SystemProcess` (compiler-forced).
- `evaluator.blood`: `eval_fn_entry` uses the host evaluator body
  (`eval_fn_host`, needs Env/Process); the nested test runner used by
  `test.run_script`/`test.expect` uses the host body too (plain nested runner
  kept for the legacy `main.blood` path); `run.capture` accepts Path words;
  added `test.temp_path`/`test.temp_dir`/`test.temp_file` (real directories
  and files under a per-run `TestContext.temp_root` in `TMPDIR`), map
  indexing (`OP_MAP_AT`) and `Path.parent`/`Path.mkdir`.
- All xsht options, exact-id and selection behavior from main stays intact
  (60/60 bxsh tests pass, including main's xsht options/selection suites).

## What was implemented (TRF-23 feature commit)

Checker:

- Standard method typing for `Str` (`split`, `fields`, `lines`, `join`,
  `replace(..., with:)`, `find(..., start:)`, `starts_with`, `ends_with`,
  `byte_len`, `byte_slice`, `byte_at`, `is_empty`, `trim`, `count_chars`,
  `lower`, `upper`, `parse_int`), `List` (`len`, `is_empty`, `join`, `get`),
  `Map` (`len`, `is_empty`, `keys`, `values`), `Regex`
  (`matches`/`captures`), `Status` (`ok`, `exited_with`, `exited`, `signaled`),
  and `Path` (`read_text`, `write`, `display`).
- Module APIs `json.decode`, `env.get`, `run.capture --text/--bytes` returning
  typed response records, and `Any.require(T)` with target inference from an
  explicit schema expression or the expected type.
- Enum variants and error-family variants in expression and pattern positions
  (bare when module/expected-type determined, qualified `Family.Variant(...)`,
  unit error variants with implicit `message`, `.Variant` values and
  qualified `Enum.Variant` values).
- Records, list/map literals, comprehensions, `collect`/`yield`, assignments
  `=`/`+=`, `for`, `guard let`/`guard`, `if let`, `match` with literals, list
  patterns, variant bindings and guards, indexing and slicing, `??`, `?`,
  `fail`, `exit`, `eprint`, regex literals, `fp"..."`, `run.capture`, and
  contextual `Ok`/plain-`T` result returns.
- Scope restoration for sibling blocks/arms and duplicate-name checks.

Lowering and IR:

- New value kind `VK_LIST` with refcounted element storage and clean release.
- New IR ops: list construction/index/slice/concat, string slice, field get,
  option jumps/payload, multi-way phi, standard-method dispatch, JSON decode,
  require, env get, run capture, exit, eprint, fail, assertion detail,
  process signal, test.expect, plus option/status/run response type kinds and
  error-family metadata.
- Lowering for all constructs above, variadic call packing, guarded control
  flow, comprehension/collect loops, pattern tests/bindings, record/variant
  construction, and contextual result construction.

Evaluator:

- Byte/char string semantics matched to the pinned reference (`split`,
  `fields`, `lines`, `join`, `replace`, `find`, `byte_slice`, slices and
  negative literal list indexes, `count_chars`/`byte_len`).
- Runtime list/map/record/option/result/variant handling, field access,
  iteration over lists, maps and strings, and `collect`/`yield`.
- JSON decoder subset into runtime values and schema `require` for records,
  maps, lists, options and scalars, with sorted map keys matching the
  reference map order.
- Regex execution backed by the workspace `libs/formats` package.
- `env.get` via `std.sys.Env`; `run.capture --text` via `x12a_proc.blood`, a
  narrow seam over `std.sys.Process` (pending switch to `libs/proc`).
- Guest argument entry points and `exit` status propagation.
- Two evaluator bodies exist because Blood capability rows are transitive:
  the legacy `eval_fn` (only `Fs`/`Stdio`/`Libc`, called by untouched
  `main.blood`/`eval_fn_entry`) fails closed with `bxsh.unsupported` on
  `env.get`/`run.capture`; the host `eval_fn_host` (adds `Env`/`Process`) is
  used by `eval_program_args` / `run_file_args`.

### Guest argument API for the CLI lane

`apps/bxsh/src/main.blood` was **not** edited (X10 CLI lane owns it). The
evaluator exposes:

```blood
pub fn run_file_args(path: str, args: Vec<str>) -> u8
    needs { std.sys.Fs, std.sys.Stdio, std.sys.Env, std.sys.Process, std.os.Libc }

pub fn eval_program_args(mut p: Program, limits: Limits, args: Vec<str>) -> Outcome
    needs { std.sys.Fs, std.sys.Stdio, std.sys.Env, std.sys.Process, std.os.Libc }

pub fn x12a_guest_args() -> Vec<str> needs { std.sys.Env }
```

`x12a_guest_args()` returns process arguments after the script operand and
skips an optional leading `--` (harness probes with and without `--`).
The CLI lane should call `run_file_args(path, x12a_guest_args())` from
`main.blood`; its `main` needs `std.sys.Process` as well.

### Capability/dependency edits (compiler-forced, capability only)

- `apps/bxsh/package.blood`: added `.Process` to `caps` and a pure dependency
  `Dep { name: "formats", caps: [] }` for regex execution.
- `apps/bxsht/package.blood`: added `.Process` to `caps` and to the `bxsh`
  `Dep` caps (workspace refused otherwise). No behavior change.

## Commands run

Environment: macOS arm64; `PATH` adds `<LOCAL_BIN>` for `rg`; scratch under
`<WT>/.work/tmp/x12a` (disposable). `<CACHE>` is the shared cache
(`<MAIN>/.work/cache`).

```sh
export XDG_CACHE_HOME=<CACHE>
export HOME="$PWD/.work/home" TMPDIR="$PWD/.work/tmp" BLOOD_COLOR=never
sh bootstrap/buildlib-tasks build.xsh run apps/build        # dev-store HIT, ~30-50 s
.work/chain/out/xsht check .work/tmp/x12a/ci_filter.xsh      # exit 0, no diagnostics
STAGE4=<CACHE>/devbuild/entries/c580e06dc39b6550c04071477f3f0db493c24fd50b55a7bf7194e15fa868c770/stage4
(cd .work/chain/apps-ws && env BLOOD_STD_STORE="$PWD/../dev-std-store" BLOOD_OBJ_CACHE=0 \
  "$STAGE4" --db "$PWD/../db-fp-check" --json check)
(cd .work/chain/apps-ws && env BLOOD_STD_STORE="$PWD/../dev-std-store" BLOOD_OBJ_CACHE=0 \
  "$STAGE4" --db "$PWD/../db-fp-test" --json test bxsh)

python3 scripts/oracle.py verify \
  --reference-dir <MAIN>/.work/ref --candidate-dir .work/chain/out \
  --reference-record apps/bxsh/compat/reference/reference-set.json \
  --build-record receipts/oracle/build/reference-build.json \
  --receipt-dir receipts/TRF-23/verify-s1 \
  --path-receipts-dir receipts/TRF-23/verify-s1/path \
  --out receipts/TRF-23/verify-s1.json --sanitize-receipts

python3 scripts/oracle.py verify --selection apps/bxsh/parity/x12a-selection.tsv \
  --reference-dir <MAIN>/.work/ref --candidate-dir .work/chain/out \
  --reference-record receipts/TRF-23/reference-set.json \
  --build-record receipts/oracle/build/reference-build.json \
  --receipt-dir receipts/TRF-23/verify-x12a \
  --out receipts/TRF-23/verify-x12a.json --sanitize-receipts
```

The x12a parity selection has 2 cases; its reference record was produced with
`scripts/oracle.py record-reference --selection apps/bxsh/parity/x12a-selection.tsv
--reference-dir <MAIN>/.work/ref --receipt-dir receipts/TRF-23/reference
--scratch .work/tmp/x12a/scratch-ref --build-record
receipts/oracle/build/reference-build.json --out
receipts/TRF-23/reference-set.json --sanitize-receipts`.

Protected-8 frontier subset (scoped baseline of the 8 protected IDs from
main's `apps/bxsh/compat/frontier/baseline.json`; see note below):

```sh
python3 scripts/frontier.py run \
  --candidate .work/chain/out/xsht --candidate-xsh .work/chain/out/xsh \
  --source <MAIN>/.work/xsh-ref \
  --reference-dir apps/bxsh/compat/reference/native \
  --out-dir .work/frontier/probe-protected-fp3 --timeout 10 --jobs 2 --memory-mb 512 \
  --file tests/xsh/assertion-report-message.xsh --file tests/xsh/callable-map.xsh \
  --file tests/xsh/full-inference-signal-iteration.xsh --file tests/xsh/generic-proc-bare-returns.xsh \
  --file tests/xsh/stdlib/cpu.xsh --baseline .work/tmp/x12a/protected8-baseline.json
```

Result: `matched 8`, `regressed []`, `problems []`; artifacts in
[`frontier-protected-run.json`](frontier-protected-run.json) and
[`frontier-protected.tsv`](frontier-protected.tsv).

Note: `scripts/frontier.py run --baseline` compares every protected id in the
baseline against the selected rows; passing main's full 149-id baseline while
filtering to 5 files reports the 141 unselected ids as "regressed" even
though they were not run. The scoped baseline (copy of main's baseline with
only the 8 protected ids for these 5 files) is what yields the 8/8 result.
The full 149-id baseline sweep of the final tree is reported in the
[protected frontier gate](#protected-frontier-gate-149-ids-at-main-ffead90ce669e9-baseline)
section below.

Differential harness (scratch only, not committed): a copy of the staged
workspace in `.work/tmp/x12a/harness-ws` with its `bxsh/src/main.blood` main
patched to call `run_file_args(path, x12a_guest_args())` and add
`std.sys.Process` to `needs`, built with the verified `stage4` as
`bxsh.main -o .work/tmp/x12a/harness-xsh`. It is only used to execute the
unchanged fixture with arguments/environment while the CLI lane wires the
signature above. The differential runner runs reference `xsh` and the
scratch harness under `env -i PATH=/usr/local/bin:/usr/bin:/bin
HOME=<run> TMPDIR=<run> LC_ALL=C.UTF-8` in a scratch cwd containing the pinned
fixture, table and a dummy `README.md`, comparing exit status, stdout bytes
and stderr bytes. Per-case outputs and digests are in
[`differential/`](differential/).

## Results

### Checker diagnostics (unchanged `ci_filter.xsh`)

- Before (base tree, base `out/xsht` binary): exit 2, **67 diagnostics** —
  33 `check.unknown-method`, 16 `check.unresolved-name`, 10
  `check.type-mismatch`, 8 `check.unresolved-call`
  ([`checker-before.err`](checker-before.err)). This reconciles the TRF-21
  receipt's 53 against the current fixture/candidate digest (67 is the true
  count on base).
- After (merged tree): exit 0, **0 diagnostics**
  ([`checker-after.txt`](checker-after.txt)); all packages `ok: true`, 0
  diagnostics, packages `bxsh, bxsht, bytes, collections, formats, fsroot,
  hash, numeric, proc, time, unicode`
  ([`all-packages-check.json`](all-packages-check.json)).

### bxsh tests (uncached)

`stage4 --json test bxsh` on a fresh database: exit 0, `picked: 60`,
`executed: 60`, `passed: 60`, `failed: 0`, `skipped: 0`, `refused: 0`,
`omitted: 0`, `cached: 0` ([`test-bxsh.json`](test-bxsh.json)). This is
main's 54 tests (including PR #33's 3 new `frontier_parse_tests`;
`frontier_check_contract_tests` 6, `frontier_parse_tests` 9,
`ownership_tests` 12, `x10cli_tests` 9, `xsht_options_tests` 5,
`xsht_selection_tests` 13) plus 6 seeded tests in
`apps/bxsh/tests/x12a_tests.blood` (full fixture-surface checker acceptance;
string/list/collect method evaluation; JSON decode/`require` maps, records,
options and errors; `fp` read_text/report bytes; enum/error messages and
option patterns; negative controls for type-mismatch, unknown-method,
unresolved-name, hostless `env.get` fail-closed and out-of-range index trap).

### Oracle parity

- S1 selection (`apps/bxsh/parity/selection.tsv`): `pass: true`, verdicts
  `{"match": 7}` ([`verify-s1.json`](verify-s1.json), receipts under
  `verify-s1/`).
- X12a selection (`apps/bxsh/parity/x12a-selection.tsv`, cases
  `x12a-stdlib-methods` and `x12a-fs-read`): `pass: true`, verdicts
  `{"match": 2}` ([`verify-x12a.json`](verify-x12a.json)). These parity cases
  use no guest arguments/env/process so they run on the committed entry.

### Differential runs (reference `xsh` vs merged scratch harness)

All nine runs are byte-exact on exit status, stdout and stderr
([`differential/sha256.txt`](differential/sha256.txt)):

| Case | Ref/Cand exit | stdout bytes | stdout SHA-256 | stderr bytes | stderr SHA-256 |
| --- | ---: | ---: | --- | ---: | --- |
| `paths example-table.txt TODO.md` | 0 / 0 | 33 | `91c372e27bed373d51ea6eb566a49349312e0acf46dc29a17d880ed92e6a2d52` | 0 | empty (`e3b0c442…`) |
| `paths example-table.txt README.md` | 0 / 0 | 31 | `4a465f09f771312481a1d5df31b29ba7986d8b023633dd9945e291918da28116` | 0 | empty |
| `aggregate` (`CI_NEEDS` failure) | 1 / 1 | 0 | empty | 26 | `c4ffc003d5e79816a5744d0bd289909e1159080003546fd677965e047e37927a` |
| `aggregate` (`CI_NEEDS` success) | 0 / 0 | 0 | empty | 0 | empty |
| `aggregate a` (`a` skipped, allowed) | 0 / 0 | 0 | empty | 0 | empty |
| `aggregate` (`a` skipped, not allowed) | 1 / 1 | 0 | empty | 45 | `b775fd1b7f0c6c2e6eceb822567611d190389c9f5671ceeeab81681e63e16b7b` |
| `action` (`FILTER_MODE=aggregate`, failure) | 1 / 1 | 0 | empty | 26 | `c4ffc003…7927a` |
| `action` (`FILTER_MODE=aggregate`, pass) | 0 / 0 | 0 | empty | 0 | empty |
| `changes` (`GITHUB_EVENT_NAME=pull_request`, `GITHUB_REF=refs/pull/1/merge`) | 0 / 0 | 31 | `4a465f09…28116` | 0 | empty |

The two required qualified modes (`paths` and `aggregate` failure) exact
bytes: `code=false\ngroups={"code":false}\n` (33 bytes) and `not ok:
ci-filter failure\n` (26 bytes; the brief's "22 bytes" note was a miscount).

## Negative controls

[`negative-controls.log`](negative-controls.log):

1. **Mutated output goes red**: flipping one byte of the candidate `paths_todo`
   stdout yields SHA-256 `36b1071f...` vs reference `91c372e2...`; `cmp` exits
   1.
2. **Argument/env changes move both binaries identically**: table path change
   (`TODO.md` -> `README.md`) changes stdout sha to `4a465f09...` in both;
   `CI_NEEDS` failure/success/skippable and `action` mode changes match the
   pinned reference exactly (table above).
3. **Unsupported/unimplemented fails closed** on the committed legacy entry:
   `out/xsh` on `env.get` exits 4 with `bxsh.unsupported: host service env is
   not available`; on `run.capture` exits 4 with `bxsh.unsupported: host
   service process is not available`; malformed syntax exits 2 with
   `parse.unexpected-token` and no stdout.
4. Seeded negative assertions in `x12a_negative_controls_reject_and_fail_closed`
   (checker rejections, hostless fail-closed, out-of-range trap) run in the
   passing `bxsh` test suite.

## Files changed by this lane

Feature commit `faf9aa5`:

- `apps/bxsh/package.blood` — `.Process` capability, `formats` dep.
- `apps/bxsht/package.blood` — `.Process` capability on package and `bxsh`
  dep (compiler-forced).
- `apps/bxsh/src/{checker,lower,evaluator,ir,value,core,parser}.blood` —
  checker/lowering/IR/value extensions (plus merge conflict resolution in
  `checker`/`lower`/`parser`).
- `apps/bxsh/src/{x12a_std,x12a_proc}.blood` — runtime helpers and process
  capture seam.
- `apps/bxsh/tests/x12a_tests.blood` — 6 seeded tests.
- `apps/bxsh/parity/cases/{x12a-stdlib-methods,x12a-fs-read}/`,
  `apps/bxsh/parity/x12a-selection.tsv`.

Receipt commit `eaabc91` and the final merge/receipt commit:

- `receipts/TRF-23/` — this receipt and artifacts.

The merges bring in main's #26–#33 changes (`main.blood`, `bxsht_runner.blood`,
`loader.blood`, `core.blood`, `lexer.blood`, `x10cli_args.blood`, main
tests/parity cases, `libs/formats/*`, `receipts/frontier*`,
`receipts/frontier-parse*`). `apps/bxsh/src/main.blood` was not edited by
this lane. `apps/bxsh/src/bxsht_runner.blood` only widened `xsht_test` and
`bxsht_run` needs with `std.sys.Process`; `apps/bxsht/src/main.blood` widened
its `needs` with `std.sys.Process`; `apps/bxsh/tests/xsht_options_tests.blood`
and `xsht_selection_tests.blood` add `std.sys.SystemProcess` to the provide
blocks calling `xsht_test` (compiler-forced).

## Unsupported / deferred / gaps

- **CLI wiring pending**: committed `apps/bxsh/src/main.blood` (main's X10 CLI
  option surface) does not call `run_file_args`; the new `run_file_args` /
  `eval_program_args` / `x12a_guest_args` API needs the CLI lane to wire it and
  add `std.sys.Process` to `main`'s needs. Until then the committed `out/xsh`
  cannot pass guest argument/environment/process modes (fails closed with
  `bxsh.unsupported`, exit 4); differential verification used the scratch
  harness described above. (`apps/bxsht/src/main.blood` only widened its
  needs with `std.sys.Process` for `xsht test` host access.)
- **Process seam**: `run.capture --text` is implemented directly over
  `std.sys.Process` in `x12a_proc.blood` (text capture, exit/signal status,
  spawn-failure status). `libs/proc` has landed on main; switching the seam to
  consume it is pending. Run options (cwd/env/timeout/`--bytes`/streaming) and
  `run.text`/`run.status` forms are not implemented; spawn failure maps to
  `ok=false` rather than a typed `ProcessError` message, and error-path stderr
  wording is not byte-identical to the reference's traceback.
- **Fixture modes**: `paths`, `aggregate` (failure/success/skippable) and
  `action` aggregate plus `changes` pull-request fallback are byte-exact.
  `release-since`, `changes` with real git diff/`gh api` lookups, and `action`
  with `changes`/`release-since` inputs were not run (no GitHub/gh context);
  their checker/lowering/evaluator paths exist but are unqualified.
- **JSON/schema**: decoder supports null, bool, integers, strings (basic
  escapes including `\u` and surrogate pairs), arrays and objects; floating
  point numbers are rejected with an error (not decoded as Float), duplicate
  keys are not rejected, and `require` validates only the schema subset used
  by the fixture (records, maps, lists, options, Str/Int/Bool/Any). Schema
  failure messages omit the reference's `at path[index]` location detail but
  map to `Err(Error)` with `message`; missing optional fields are still
  reported missing (matching observed reference behavior).
- **Regex**: executes via `libs/formats` regex subset; invalid patterns in
  `matches`/`captures` return false/empty rather than a typed error.
- **Frontier-parse runtime**: frontier-parse's skeleton lowerings for
  `NK_RECORD`/`NK_MATCH`/`NK_CAST`/`NK_PIPE`/`NK_IS`/etc. remain placeholder
  or `Any`-typed in `checker`/`lower` where TRF-23 does not implement them
  (they compile in all-package check and the 60 bxsh tests pass).
- **Test/runtime additions scoped to merge protection**: `test.expect` uses an
  in-process nested evaluator capturing stdout/stderr (not a child process),
  supports the status check and returns `TestScriptOutput`; fragment
  (`stderr`/`stdout`/`args`/`stdin`) options are not implemented, and a status
  mismatch returns `Err(Error)` rather than a detailed assertion message.
  `process.signal(name)` parses common POSIX signal names including the `SIG`
  prefix; other process module functions remain typed-only fallbacks.
- **String/List surface**: implemented set is the methods listed above;
  `Str.len()` intentionally absent (reference has `count_chars`/`byte_len`),
  `Bytes`/`Set`/`Path` wider methods and nested record destructuring are not
  implemented.
- **Platform**: macOS arm64 only; no cross-build or Linux/musl claim.

## Protected frontier gate (149 ids at main `ffead90`/`ce669e9` baseline)

The captain confirmed the vacuous-pass finding on main `ce669e9` (a probe
`for x in [1,2] { assert false }` reports `ok` on main's xsht but FAILED on
the pinned reference; main `lower.blood` has no `NK_FOR` branch). The 149
"protected" outcomes were inflated by vacuous passes, so the decision is
option (1): real execution wins and the captain re-anchors the frontier
baseline honestly after this lane lands. Protected counts below are recorded
as information only.

Final full frontier sweep on this tree (`--jobs 2 --timeout 10 --memory-mb
512`, baseline `apps/bxsh/compat/frontier/baseline.json`):
complete 1235 files / 17829 tests, elapsed
274.3 s, problems `[]`:

- counts: `matched 486`, `refused 14266`, `differ 3077`; `matched_by_outcome` `{'cancelled': 0, 'failed': 17, 'not_executed': 0, 'passed': 469, 'skipped': 0, 'timed_out': 0}`
- protected-as-info: **49 / 149** match
  (main baseline); 100 differ due to real
  execution paths that need native xsh checker diagnostics and host stdlib
  modules outside TRF-23 scope.  Per-id rows in
  [`frontier-protected-full.tsv`](frontier-protected-full.tsv); remaining
  ids in [`frontier-regressions.tsv`](frontier-regressions.tsv); run summary
  in [`frontier-full-run.json`](frontier-full-run.json).
- first_cause: `{"error/memory-limit": 2, "error/trap-integer_overflow": 1, "match": 486, "outcome/passed-to-failed": 3001, "outcome/skipped-to-failed": 71, "outcome/skipped-to-passed": 1, "refused/check.argument-name": 1845, "refused/check.display-conversion": 1046, "refused/check.duplicate-name": 105, "refused/check.for-source": 91, "refused/check.index-type": 35, "refused/check.membership-type": 220, "refused/check.not-callable": 16, "refused/check.require-target": 11, "refused/check.slice-type": 155, "refused/check.type-mismatch": 1681, "refused/check.unknown-field": 23, "refused/check.unknown-method": 292, "refused/check.unknown-module-api": 35, "refused/check.unknown-type": 5749, "refused/check.unknown-variant": 84, "refused/check.unresolved-call": 1109, "refused/check.unresolved-name": 1712, "refused/parse.unexpected-token": 32, "refused/verify.invalid-ir": 25, "signaled/signal-15": 1}`

Progress across the lane slices (protected match, informational):

| Tree | Protected match / 149 | Notes |
| --- | ---: | --- |
| main `8dc778c` (before this lane) | 149 / 149 | 134 tests passed vacuously (no `NK_FOR`/std-call lowering) |
| lane `6c7c3c5` | 18 / 149 | real lowering added; checker refusals and runtime gaps |
| lane `19c7f61` | 37 / 149 | checker relaxations; all 67 refused files check clean |
| lane `9e68676` + main `ce669e9` | 49 / 149 | xsht-test host Process/Env + `test.temp_*`, map index, Path parent/mkdir |

### Checker/mostly-lowering relaxations from `19c7f61`


- `run.capture`/`run.text`/`run.status` command words accept `Str`, `Path`,
  `Any` and `List[Any]` spreads; `test.expect`/`test.run_script`/`test.run_xsh`
  args are not over-constrained; `run.status` uses `Status` record
  equivalence.
- `List` literals may mix element types when unconstrained (widening to
  `Any`); expected `List[T]` still checks elements, inside which
  `Option[T]`/`Result[T, Error]` contextual coercion is allowed.
- Record literals: expected `Map[K, V]` types the braces as a map literal;
  expected `Result[Record, E]`/`Option[Record]` unwraps to the inner record;
  builtin/open records accept unknown fields (`Any`); anonymous record
  literals use an open `Record` type so field access on them is allowed.
- `ty_eq`: `Status` is equivalent to the builtin `Status` record;
  `RunOutput` is equivalent to `Record`.
- `fail` accepts a `Str`, error-family value or variant (e.g. `fail .Offline()`)
  and types as the bottom error type.
- `+=`, `-=`, `*=`, `/=`, `%=` support Int (and `+=` List/Str) operands;
  indexing an `Any` stays `Any`; `range(...)` is typed as `List[Int]` and
  runtime loops over it; `test.run_script`/`test.run_xsh` return
  `Result[TestScriptOutput, Error]`; `Bytes.lines()` is `List[Bytes]`;
  `List.extend` is typed.
- Lowering/IR/evaluator: `range`, `test.run_script`/`test.run_xsh` (in-process
  nested evaluation via `x12a_run_nested`), `List.extend`, `Bytes.lines`,
  `Bytes` slices, short-circuit `and`/`or`, compound Int assignments, and a
  `TestContext` map argument for test functions.
- Fixed `std.text.push_byte` `requires b < 128` violations in `x12a_std.blood`
  (`push_scalar`, JSON string decoding, `replace`, `lower`, `upper`, slices).

These recovered the 67 files that had refused with `check.type-mismatch` /
`unknown-field` / `assign-type` / `index-type` / `unresolved-call`: all
previously-refused protected files now `xsht check` with 0 diagnostics.

### Why 149/149 is not reachable in this lane

The 149 protected outcomes at `main` `ffead90` were obtained on a tree that
did not execute the test bodies. In `3f40962`/`8dc778c`, `Lower.stmt` has no
`NK_FOR` branch and `Lower.expr` has no standard-module-call lowering, so a
`for` loop lowers to a unit constant and `test.expect(...)`/`test.run_script(...)`
lower to unit constants. 134 of the 149 protected tests wrap their calls in a
top-level `for` loop; those tests therefore reported `ok` without running any
assertion. Evidence: building main `3f40962` in scratch (`main-bxsht`),
`tests/xsh/mistakes.xsh::test_diagnostics_name_the_type_its_origin_the_rule_and_the_fix`
and `core/tests/test-true.xsh::test_true_succeeds_and_ignores_arguments` report
`ok`; a probe `tests/probe/loop.xsh` whose loop body asserts `!result.success`
for `test.run_script(ctx, "print \"hi\"")` reports `ok` on main but
`FAILED` on this branch, while the same statement outside the loop fails on
main with `question operand is not a Result`.

TRF-23 exists to make the sh dialect lower and evaluate real programs (the
`ci_filter.xsh` fixture depends on real loops, comprehensions, `run.capture`,
`env.get`, JSON, etc.). With real execution, a protected test matches the
native reference only when the candidate reproduces native behavior the test
asserts:

- `tests/xsh/mistakes.xsh`, `checker-*.xsh`, `checker-results.xsh`,
  `check-compare.xsh`, `checker-streams.xsh`, `sugar-conditionals.xsh`,
  `statement-value-contracts.xsh`, `local-inference.xsh`, `full-inference-*`,
  `numeric-aggregate-regressions.xsh`, `typing-capability-witnesses.xsh`,
  `handled-error-tracebacks.xsh`, `int-arithmetic-routes.xsh`,
  `list-append-top-level-aliasing.xsh`, `map-top-level-publication.xsh`,
  `generic-*` and the other meta tests assert exact native
  diagnostic codes (`check.bool-statement`, `check.ignored-result`,
  `check.dynamic-boundary`, `check.if-condition`, `check.stream-sort`,
  `check.local-inference`, `check.effect-violation`, ...), exact
  `run.capture`/`test.run_script` status and output text, and native stdlib
  modules (`system.locale_*`, `mime.*`, `shlex.*`, `unix.spawn_process_group`,
  `fs.children`, `bytes.*` methods) that bxsh does not implement.
- `xsht test` bodies now hold `Process`/`Env` (needs widened as authorized),
  so `run.capture`/`test.run_script` execute; remaining failures in those
  files are native checker diagnostics and unimplemented stdlib
  (`process.command_argv`/`process.run`, `system.locale_*`, `mime.*`,
  `shlex.*`, `fs.children`, `--compare-with` xsht options, redirects in run
  forms).

Preserving the other protected ids would require either (a) making test
bodies not execute (reverting real `for`/std-call lowering, which abandons
TRF-23 and breaks `ci_filter.xsh`), or (b) implementing the native xsh checker
diagnostic semantics and host stdlib subset that those tests assert (far
beyond TRF-23 and the files this lane owns). Neither is a TRF-23 fix. The
options for the campaign are: accept the frontier regressions with this
receipt, re-ratchet the frontier baseline after TRF-23 integrates (as was
done for `3f40962`), or gate merges on a frontier run measured on a tree whose
real execution is expected (or split the frontier gate by file).
