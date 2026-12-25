# TRF-23 — Buildlib CI-filter stdlib/host surface (macOS arm64)

## Scope

- Host/target: macOS arm64 (`aarch64-apple-darwin`) only. Linux/musl/ELF are
  deferred and not claimed.
- Lane: `lane/x12a`; worktree base HEAD `edd3238` (ticket brief nominal base
  `349420c`; branch HEAD had advanced by the captain's docs commits).
- Feature commit: `faf9aa5 feat(bxsh): checker, evaluator and host runtime
  surface for ci_filter` (this receipt is committed separately).
- Driver: unchanged pinned Buildlib fixture `ci_filter.xsh`
  (587 lines, SHA-256 `c7491b854098a3c5048817510868be2e89329f9214d506f717a4e4f3ae277038`)
  and `example-table.txt` SHA-256
  `121fe9d3e99f6d98022621a1cc634007a5118830d0a9d0ddcabb394fed35b54e`.
  The fixture was never modified or special-cased.

## Inputs and digests

- Pinned reference binary: `.work/ref/xsh`, SHA-256
  `8e73634a55cc904b7373f4cebe94939064c84646c6436ae6e8dfac010259352c`.
- Shared dev compiler store: identity
  `c580e06dc39b6550c04071477f3f0db493c24fd50b55a7bf7194e15fa868c770`
  (`dev-store HIT`), `stage4` SHA-256
  `fc7812caebd233a66e066c2f31e897b6e431e97f6e432f02fb8704d0f7a75435`.
- Staged std store: `.work/chain/dev-std-store/sysroot.k2` SHA-256
  `406c1d601230325576353580fb6dfc27002513f1512ac60c38565b01275b1d2a`.
- Built candidates (final):
  - `out/xsh` 765,168 bytes, SHA-256
    `b4d59afc35f9dca236600ec097a3acc2c1d0e98178b891463c75b32c1f1268f1`
  - `out/xsht` 1,062,897 bytes, SHA-256
    `703bd4cad09ab0da16159ffc8be94a3f7a9b22b7b16871fa88b98ba975dbddcb`
- Full digest list: [`digests.txt`](digests.txt).

## What was implemented

Checker (`apps/bxsh/src/checker.blood`):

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
  unit error variants with implicit `message`, `.Variant` values and qualified
  `Enum.Variant` values).
- Records, list/map literals, comprehensions, `collect`/`yield`, assignments
  `=`/`+=`, `for`, `guard let`/`guard`, `if let`, `match` with literals, list
  patterns, variant bindings and guards, indexing and slicing, `??`, `?`,
  `fail`, `exit`, `eprint`, regex literals, `fp"..."`, `run.capture`, and
  contextual `Ok`/plain-`T` result returns.
- Scope restoration for sibling blocks/arms and duplicate-name checks.

Lowering and IR (`apps/bxsh/src/lower.blood`, `ir.blood`, `value.blood`,
`core.blood`):

- New value kind `VK_LIST` with refcounted element storage and clean release.
- New IR ops: list construction/index/slice/concat, string slice, field get,
  option jumps/payload, multi-way phi, standard-method dispatch, JSON decode,
  require, env get, run capture, exit, eprint, fail, plus option/status/run
  response type kinds and error-family metadata.
- Lowering for all constructs above, variadic call packing, guarded control
  flow, comprehension/collect loops, pattern tests/bindings, record/variant
  construction, and contextual result construction.

Evaluator (`apps/bxsh/src/evaluator.blood`, `x12a_std.blood`,
`x12a_proc.blood`):

- Byte/char string semantics matched to the pinned reference (`split`,
  `fields`, `lines`, `join`, `replace`, `find`, `byte_slice`, slices and
  negative literal list indexes, `count_chars`/`byte_len`).
- Runtime list/map/record/option/result/variant handling, field access,
  iteration over lists, maps and strings, and `collect`/`yield`.
- JSON decoder subset into runtime values and schema `require` for records,
  maps, lists, options and scalars, with sorted map keys (matching reference
  map order).
- Regex execution backed by the workspace `libs/formats` package.
- `env.get` via `std.sys.Env`; `run.capture --text` via `x12a_proc.blood`, a
  narrow seam over `std.sys.Process` (pending switch to `libs/proc`).
- Guest argument entry points (see below) and `exit` status propagation.
- Two evaluator bodies exist because Blood capability rows are transitive:
  the legacy `eval_fn` (only `Fs`/`Stdio`/`Libc`, called by the untouched
  `main.blood::run_file` and `eval_fn_entry`) fails closed with
  `bxsh.unsupported` on `env.get`/`run.capture`; the host
  `eval_fn_host` (adds `Env`/`Process`) is used by `eval_program_args` /
  `run_file_args`.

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
skips an optional leading `--` (verified by harness probes with and without
`--`). The CLI lane should call `run_file_args(path, x12a_guest_args())` from
`main.blood`; its `main` needs `std.sys.Process` as well (the scratch harness
uses `needs { std.sys.Stdio, std.sys.Env, std.sys.Fs, std.sys.Process,
std.os.Libc }`).

### Capability/dependency edits (both compiler-forced, capability only)

- `apps/bxsh/package.blood`: added `.Process` to `caps` and a pure dependency
  `Dep { name: "formats", caps: [] }` for regex execution.
- `apps/bxsht/package.blood`: added `.Process` to `caps` and to the `bxsh`
  `Dep` caps (workspace refused otherwise). No behavior change.

## Commands run

Environment: `macOS arm64`, `PATH` includes `/Users/josh/usr/bin` for `rg`;
scratch under `.work/tmp/x12a` (disposable). <WT> = worktree root.

```sh
export XDG_CACHE_HOME=/Users/josh/repos/laputa-systems/transfusion/.work/cache
export HOME="$PWD/.work/home" TMPDIR="$PWD/.work/tmp" BLOOD_COLOR=never
sh bootstrap/buildlib-tasks build.xsh run apps/build        # dev-store HIT, ~33-53 s
.work/chain/out/xsht check .work/tmp/x12a/ci_filter.xsh      # exit 0, no diagnostics
STAGE4=/Users/josh/repos/laputa-systems/transfusion/.work/cache/devbuild/entries/c580e06dc39b6550c04071477f3f0db493c24fd50b55a7bf7194e15fa868c770/stage4
(cd .work/chain/apps-ws && env BLOOD_STD_STORE="$PWD/../dev-std-store" BLOOD_OBJ_CACHE=0 \
  "$STAGE4" --db "$PWD/../db-bxsh-test-fresh" test bxsh)

python3 scripts/oracle.py verify \
  --reference-dir /Users/josh/repos/laputa-systems/transfusion/.work/ref \
  --candidate-dir .work/chain/out \
  --reference-record apps/bxsh/compat/reference/reference-set.json \
  --build-record receipts/oracle/build/reference-build.json \
  --receipt-dir receipts/TRF-23/verify-s1 \
  --path-receipts-dir receipts/TRF-23/verify-s1/path \
  --out receipts/TRF-23/verify-s1.json --sanitize-receipts

python3 scripts/oracle.py verify --selection apps/bxsh/parity/x12a-selection.tsv \
  --reference-dir /Users/josh/repos/laputa-systems/transfusion/.work/ref \
  --candidate-dir .work/chain/out \
  --reference-record receipts/TRF-23/reference-set.json \
  --build-record receipts/oracle/build/reference-build.json \
  --receipt-dir receipts/TRF-23/verify-x12a \
  --out receipts/TRF-23/verify-x12a.json --sanitize-receipts
```

The x12a parity selection has 2 cases; its reference record was produced with
`scripts/oracle.py record-reference --selection apps/bxsh/parity/x12a-selection.tsv
--reference-dir .work/ref --receipt-dir receipts/TRF-23/reference --scratch
.work/tmp/x12a/scratch-ref --build-record receipts/oracle/build/reference-build.json
--out receipts/TRF-23/reference-set.json --sanitize-receipts`.

Differential harness (scratch only, not committed): a copy of the staged
workspace in `.work/tmp/x12a/harness-ws` with its `bxsh/src/main.blood` main
patched to call `run_file_args(path, x12a_guest_args())` and add
`std.sys.Process` to `needs`, built with the verified `stage4` as
`bxsh.main -o .work/tmp/x12a/harness-xsh`. It is only used to execute the
unchanged fixture with arguments/environment while the CLI lane wires the
signature above:

```sh
python3 - <<'PY'  # patch scratch harness main.blood only (not the repo)
# main() => run_file_args(path, x12a_guest_args()); needs adds std.sys.Process
PY
(cd .work/tmp/x12a/harness-ws && env BLOOD_STD_STORE=<WT>/.work/chain/dev-std-store \
  BLOOD_OBJ_CACHE=0 "$STAGE4" --db <WT>/.work/chain/db-harness --json build bxsh.main \
  -o <WT>/.work/tmp/x12a/harness-xsh)
```

The differential runner runs reference `xsh` and the scratch harness under
`env -i PATH=/usr/local/bin:/usr/bin:/bin HOME=<run> TMPDIR=<run>
LC_ALL=C.UTF-8` in a scratch cwd containing the pinned fixture, table and a
dummy `README.md`, comparing exit status, stdout bytes and stderr bytes. Per
case outputs and digests are in [`differential/`](differential/).

## Results

### Checker diagnostics (unchanged `ci_filter.xsh`)

- Before (base main `edd3238`, committed `out/xsht` base binary): exit 2,
  **67 diagnostics** — 33 `check.unknown-method`, 16
  `check.unresolved-name`, 10 `check.type-mismatch`, 8
  `check.unresolved-call` ([`checker-before.err`](checker-before.err)).
  This reconciles the TRF-21 receipt's 53 against the current fixture/candidate
  digest (67 is the true count on base).
- After (feature commit `faf9aa5`): exit 0, **0 diagnostics**
  ([`checker-after.txt`](checker-after.txt)).

### bxsh tests

`stage4 --json test bxsh` on a fresh database: exit 0, `picked: 17`,
`executed: 17`, `passed: 17`, `failed: 0`, `skipped: 0`, `refused: 0`,
`omitted: 0` ([`test-bxsh.txt`](test-bxsh.txt)). Includes the 11 existing
ownership probes and 6 new seeded tests in
`apps/bxsh/tests/x12a_tests.blood` (full fixture-surface checker acceptance;
string/list/collect method evaluation; JSON decode/`require` maps, records,
options and errors; `fp` read_text/report bytes; negative controls for
type-mismatch, unknown-method, unresolved-name, hostless `env.get` fail-closed
and out-of-range index trap).

### Oracle parity

- S1 selection (`apps/bxsh/parity/selection.tsv`): `pass: true`, verdicts
  `{"match": 7}` ([`verify-s1.json`](verify-s1.json), receipts under
  `verify-s1/`).
- X12a selection (`apps/bxsh/parity/x12a-selection.tsv`, cases
  `x12a-stdlib-methods` and `x12a-fs-read`): `pass: true`, verdicts
  `{"match": 2}` ([`verify-x12a.json`](verify-x12a.json)). Note these parity
  cases use no guest arguments/env/process so they run on the committed
  legacy-entry `out/xsh`/`out/xsht`.

### Differential runs (reference `xsh` vs scratch harness)

All nine runs are byte-exact on exit status, stdout and stderr
([`differential/sha256.txt`](differential/sha256.txt)):

| Case | Ref/Cand exit | stdout bytes | stdout SHA-256 | stderr bytes | stderr SHA-256 |
| --- | ---: | ---: | --- | ---: | --- |
| `paths example-table.txt TODO.md` | 0 / 0 | 33 | `91c372e27bed373d51ea6eb566a49349312e0acf46dc29a17d880ed92e6a2d52` | 0 | empty |
| `aggregate` (`CI_NEEDS` failure) | 1 / 1 | 0 | empty | 26 | `c4ffc003d5e79816a5744d0bd289909e1159080003546fd677965e047e37927a` |
| `paths example-table.txt README.md` | 0 / 0 | bounded | `4a465f09f771312481a1d5df31b29ba7986d8b023633dd9945e291918da28116` | 0 | empty |
| `aggregate` (`CI_NEEDS` success) | 0 / 0 | 0 | empty | 0 | empty |
| `aggregate a` (skipped job allowed) | 0 / 0 | 0 | empty | 0 | empty |
| `aggregate` (skipped job not allowed) | 1 / 1 | 0 | empty | 26 | `c4ffc003d5e79816a5744d0bd289909e1159080003546fd677965e047e37927a` |
| `action` (`FILTER_MODE=aggregate`, failure) | 1 / 1 | 0 | empty | 26 | `c4ffc003d5e79816a5744d0bd289909e1159080003546fd677965e047e37927a` |
| `action` (`FILTER_MODE=aggregate`, pass) | 0 / 0 | 0 | empty | 0 | empty |
| `changes` (pull_request default fallback) | 0 / 0 | 31 | `4a465f09f771312481a1d5df31b29ba7986d8b023633dd9945e291918da28116` | 79 | `30b87c5e5008dd19f7875b9f659299c450e22846f0c422611e89776cd7ab1ed3` |

The two required qualified modes (`paths` and `aggregate` failure) exact bytes:
`code=false\ngroups={"code":false}\n` (33 bytes) and `not ok: ci-filter
failure\n` (26 bytes, matching the reference's actual 26 bytes; the brief's
"22 bytes" note was a miscount).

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

## Files changed

Feature commit `faf9aa5`:

- `apps/bxsh/package.blood` — add `.Process` capability and `formats` dep.
- `apps/bxsht/package.blood` — add `.Process` capability to package and `bxsh`
  dep (compiler-forced).
- `apps/bxsh/src/checker.blood`, `lower.blood`, `evaluator.blood`, `ir.blood`,
  `value.blood`, `core.blood`, `parser.blood` — checker/lowering/IR/value
  extensions and assignment-guard parsing.
- `apps/bxsh/src/x12a_std.blood`, `x12a_proc.blood` — runtime string/JSON/schema
  helpers and process capture seam.
- `apps/bxsh/tests/x12a_tests.blood` — 6 seeded tests.
- `apps/bxsh/parity/cases/x12a-stdlib-methods/`,
  `apps/bxsh/parity/cases/x12a-fs-read/`,
  `apps/bxsh/parity/x12a-selection.tsv` — new parity cases.
- `receipts/TRF-23/` — this receipt and artifacts (separate commit).

Not touched: `apps/bxsh/src/main.blood`, `apps/bxsh/src/bxsht_runner.blood`,
`scripts/`, `build.xsh`, `locks/`, `provenance/`, `bootstrap/`,
`apps/bxsh/compat/**`, `TODO.md`, `docs/roadmap.md`.

## Unsupported / deferred / gaps

- **CLI wiring pending**: committed `apps/bxsh/src/main.blood` still calls
  `run_file(path)` with no argument/host support; the new `run_file_args` /
  `eval_program_args` / `x12a_guest_args` API needs the X10 CLI lane to call
  it and add `std.sys.Process` to `main`'s needs. Until then the committed
  `out/xsh` cannot pass guest argument/environment/process modes (fails closed
  with `bxsh.unsupported`, exit 4); differential verification used the scratch
  harness described above. `xsht` test execution (`eval_fn_entry`) also uses
  the legacy capability-limited evaluator, so process/env guest programs are
  not exercised via `xsht test`.
- **Process seam**: `run.capture --text` is implemented directly over
  `std.sys.Process` in `x12a_proc.blood` (text capture, exit/signal status,
  spawn-failure status). `libs/proc` has landed on main; switching the seam to
  consume it is pending. Run options (cwd/env/timeout/`--bytes`/streaming) and
  `run.text`/`run.status` forms are not implemented; spawn failure maps to
  `ok=false` rather than a typed `ProcessError` message, and error-path
  stderr wording is not byte-identical to the reference's traceback.
- **Fixture modes**: `paths` and `aggregate` (failure/success/skippable) and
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
- **String/List surface**: implemented set is the methods listed above;
  `Str.len()` intentionally absent (reference has `count_chars`/`byte_len`),
  `Bytes`/`Set`/`Path` wider methods, `str + str` only, map index syntax and
  nested record destructuring are not implemented.
- **Platform**: macOS arm64 only; no cross-build or Linux/musl claim.
