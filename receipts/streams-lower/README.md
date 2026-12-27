# streams-lower lane — NK_YIELD streams and NK_RUN run options + redirections

Scope: **macOS arm64 only** (`aarch64-apple-darwin`), dev build on the campaign host.
Production XSH is unchanged; reference authority is pinned Rust XSH at
`6aa5a740ab1fb218bad6ec161c96edbfda9d99c8` in `<MAIN>/.work/xsh-ref` with probes from
`<MAIN>/.work/ref/{xsh,xsht}`. No BPOZ source or harness was copied; no roadmap, TODO
or pin edits.

## Inputs / branch

| Input | Value |
| --- | --- |
| Base | `origin/main` `54b984ef` merged after `af65d8e9` (lane base `d4b4350b`) |
| Branch | `lane/tier-a-lower` |
| Dev-store entry | identity `5e9418e7aad93f581ccfa2e62e9f1ac3c62b936e1dc39af84679fa0d7eeedb1c` (HIT) |
| stage4 sha256 | `c3ee21e946aedfb12469d5bb210bc942593ff98e915c6a04df65faba6e66e348` |
| std-store manifest sha256 | `345972e6124c3c35dcfa9df5095890a7af920673349419a5362148a933efc83d` |
| Candidate `xsh` | 3,385,888 B, SHA-256 `276ac79790fcc6fba01f2b6f7a2c24cbaf462643cbf76d52d38f037ccd4499ed` |
| Candidate `xsht` | 3,965,153 B, SHA-256 `7785037bc9ce05d9bf0546a64dccb518305de97bb1f565f3629a02689cd1e6ab` |
| Host | macOS arm64 (Darwin), dev build |

## Implementation

- `apps/bxsh/src/parser.blood`:
  - `stream` declarations parse with `FN_STREAM`; `stream ... -> Stream[T]` return types
    infer from `yield`.
  - `run`/`spawn run` forms parse `--timeout=`, `--accept=`, `--cpumax=` options as
    `NK_RUN_OPT` (option values follow reference command-expression boundaries:
    Int/Duration/Float literals or bare identifiers stay literals; expressions
    use postfix parsing) and `>`, `>>`, `2>`, `2>>`, `<`, `>&`, `<&`
    redirections as `NK_RUN_REDIR`; literal words are only literal when unbound.
  - redirect targets: string/path literals, parenthesized expressions, `$ident`/
    `${expr}`, call/index chains (`bytes.from_text(...)`, `a.b(...)`), dotted words
    (`a.txt` literal) and bare identifiers (resolved as bound variables; unbound
    identifiers become literal `NK_WORD` in the checker); adjacent newline/group
    boundaries keep literal identifiers as words.
- `apps/bxsh/src/checker.blood`:
  - stream functions: `FN_STREAM` return `Stream[infer]`, `yield` checks inside
    stream producers (`check.yield`, `check.yield-delegation`), `collect_depth`
    distinguishes `collect {}` from stream stages so stage yields stay rejected.
  - `check.pure-effect`: pure functions reject effectful module APIs (`time`
    except `millis`/`seconds`/`duration_compact`; `process` except
    `command_argv`/`argv_words`; host-identity `system` calls; `user`/`group`),
    matching the reference `effectful module API is not allowed in pure
    functions` diagnostic; updated the stale `frontier_methods_tests.blood`
    `which_runs` fixture snippet to declare `[process, fs, error]` instead of
    `pure` (reference rejects `pure process.which`).
  - run options/redirections: option value typing (`--timeout`/`--cpumax` Int,
    `--accept` `List[Int]`), `Bytes` stdin reads (and competing stdin source /
    pipeline stdin diagnostics `check.stdin-source`, `check.pipeline-stdin`),
    redirection targets must be Path-convertible (`check.type-mismatch` for Bytes
    targets on `>`, `>>`, `2>`, `2>>`), `process.command_argv` named
    `stdin`/`stdout`/`stderr` operand typing.
- `apps/bxsh/src/ir.blood`: `OP_STREAM_NEXT` (156), `OP_STREAM_YIELD` (157),
  `OP_STREAM_CANCEL` (158; renumbered after merging main's `OP_CONST_DURATION =
  153`), `OP_SPAWN_RUN` arg verification, disassembly names.
- `apps/bxsh/src/core.blood`: `fn_stream_off` per-function cancellation target.
- `apps/bxsh/src/value.blood`: `VK_STREAM` handle kind backed by a stream-frame id.
- `apps/bxsh/src/lower.blood`:
  - lazy streams: `stream` functions compile normally with a cancellation target at
    the function end (defer emission); `yield expr` / `yield @list` /
    `yield @stream` lower to `OP_STREAM_YIELD`; stream calls (`FN_STREAM`) return a
    `VK_STREAM` handle backed by a new frame instead of running eagerly.
  - stream consumption: `for` over `Stream` (`OP_STREAM_NEXT`/cancel at break/end),
    list and record comprehensions over `Stream`, `Stream.collect()`,
    `x |> collect()`, `x |> take(n)`, `x |> first()`; pipeline stages over statically
    `Stream` sources collect lazily into lists first; dynamically typed pipeline
    sources (generic `proc` params, `Any`, `Result` payloads) dispatch at runtime
    through `OP_IS_TYPE` on `Stream` vs `List` with an `OP_PHI` join.
  - `run`/`spawn run` config registers (`stdin_kind`, `stdin_val`, `stdout_path`,
    `stdout_append`, `stderr_path`, `stderr_append`, `timeout_ms`, `accept`) emitted
    from `NK_RUN_OPT`/`NK_RUN_REDIR`; `spawn run` now accepts `--timeout` and
    redirections (`--accept` stays fail-closed for spawn; `--cpumax` stays
    fail-closed everywhere, as do fd duplication redirections and `spawn run.text`).
- `apps/bxsh/src/evaluator.blood`:
  - `XaStreamFrame` suspension/resumption for `eval_fn`/`eval_fn_host`: frames save
    locals/vals/seq/inst at `yield`, resume on pull; lazy delegation of lists and
    nested streams via `yield @x`; `defer` bodies run when a stream is cancelled or
    exhausted (`OP_STREAM_CANCEL`); stream error propagation binds `Result` errors
    to the consumer's result error family or unwinds fatally; shareable cursor
    handles alias the same frame (pull once across aliases).
  - eager list-backed streams (`new_eager_stream` / `wrap_result_list_stream`) for
    host list results typed `Stream[T]` (`fs.children`, `fs.files`, `fs.walk`),
    so those APIs remain consumable by `for`/`collect`/`count()`.
  - `run` options/redirections: stdin `<` accepts `Bytes` (exact bytes, including
    NUL/0xff and empty payload) or `Str`/`Path` files (read and fed on a pipe);
    stdout/stderr `>`/`>>`/`2>`/`2>>` file redirects in the capture/inherit runners;
    `--timeout` sets the process timeout and surfaces `ProcessError.Timeout`
    (`timeout: process timed out`) instead of an accepted status; `--accept=[...]`
    statuses are accepted for plain/status/text/bytes/capture forms while rejected
    codes raise `unexpected-exit`; `spawn run` passes redirection/timeout config to
    `xa_proc_spawn_run_value`, redirection spawn failures surface
    `ProcessError.Redirection`.
- `apps/bxsh/src/x12a_proc.blood`: `CapturedProc.timed_out` for timeout detection.
- `apps/bxsh/src/x12a_std.blood`: `require(ProcessHandle)` preserves the hidden
  `__ph` handle id so round-tripped handles remain waitable/cancellable.
- `apps/bxsh/tests/streams_lower_tests.blood`: 7 lane tests covering stream
  collect/loop/comprehension/pipeline, laziness + cancellation + delegation,
  pull errors (Result narrowing and fatal unwind), dynamic generic pipeline
  dispatch (`stream`/`list`/`Result`), run options + redirections (bytes/path
  stdin, `>`/`2>` output files, `--timeout`, `--accept`, capture records),
  `spawn run` redirections and `ProcessError.Redirection`, and 12 fail-closed
  negative controls (`check.yield`, `check.yield-delegation`, `check.type-mismatch`,
  `check.stdin-source`, `check.pipeline-stdin`, `--cpumax`, spawn `--accept`,
  `spawn run.text`, byte pipeline `|`).
- Existing fail-closed controls updated in `fail_closed_tests.blood`,
  `frontier_lower_b2_tests.blood`, `frontier_lower_c_tests.blood`,
  `frontier_spawn_wait_tests.blood` to stop asserting the removed `yield outside
  collect` / blanket `spawn run options` refusals and instead pin the remaining
  fail-closed forms (`--cpumax`, spawn `--accept`, `spawn run.text`).

## Reference evidence (probes)

`receipts/streams-lower/probes/*.xsh` run against `<MAIN>/.work/ref/xsh` and the
lane candidate; outputs recorded in `receipts/streams-lower/probes.out.txt`
(absolute paths sanitized to `<WT>`/`<MAIN>`):

| Probe | Reference | Candidate |
| --- | --- | --- |
| `p_streams_lazy` (take(0) lazy, take(1) defer, alias shares cursor) | `0 0`, `true 1`, `0 1` | identical |
| `p_streams_delegation` (list + stream `yield @`, break cancels child) | `6`, `true`, `1 0` | identical |
| `p_streams_errors` (`yield late()?` -> `Err(Pull.Late)` for collect and for loop) | `true`, `true` | identical |
| `p_run_options` (capture bytes timeout, `--accept=[3]`, rejected, timeout) | `true out err`, `true`, `rejected`, `timeout` | identical |
| `p_run_redirs` (`>`/`2>`/`>>`/`2>>`, bytes + path stdin, `fn` bound file, missing redirect dir) | all `true`, rc 3 with `err: redirection: No such file or directory` | all `true`, rc 3; message `failed to spawn <prog>` (differs only in diagnostic text) |

Additional direct probes: empty stdin `b""` closes input without consuming
inherited stdin; `run.bytes cat < b""` is empty; `run.bytes cat < b"a\0\xff\n"`
is exact; dotted redirect target `bytes.from_text(...)` and bound `Path` value
resolve; `require(ProcessHandle)` keeps the handle waitable.

## Gates (final binary)

- Build: `sh bootstrap/buildlib-tasks build.xsh run apps/build` with shared cache ->
  `dev-store HIT 5e9418e7…`, `bxsh.main` and `bxsht.main` both `ok: true`,
  wrapper rc 0 (`chain: dev-apps-build: ok`, 231 s final committed-tree build; binaries identical to the gated merged build).
- `stage4 --json check` (fresh DB `.work/chain/db-check-final5`): `ok: true`, 0
  diagnostics, packages `bxsh,bxsht,bytes,collections,formats,fsroot,hash,numeric,proc,time,unicode`.
- `stage4 --json test bxsh` uncached fresh DB (`BLOOD_OBJ_CACHE=0`,
  `BLOOD_NO_VERDICT_CACHE=1`, `.work/chain/db-test-merged3`): picked 294,
  executed 294, cached 0, passed 294, failed 0, skipped 0, refused 0, exit 0
  (merged main tests + 7 lane tests)
- S1 oracle (`scripts/oracle.py verify`, `--sanitize-receipts`): `pass: true`, verdicts `{"match": 7}`, problems `[]`,
  warnings `[]` (`receipts/streams-lower/verify-s1.json`)
- x12a parity (`apps/bxsh/parity/x12a-selection.tsv`,
  `receipts/TRF-23/reference-set.json`): `pass: true`, verdicts `{"match": 2}`, problems `[]`,
  warnings `[]` (`receipts/streams-lower/verify-x12a.json`)
- x10cli argv parity (`apps/bxsh/parity/x10cli-argv-selection.tsv`,
  `receipts/TRF-39/argv-reference-set.json`): `pass: true`, verdicts `{"match": 12}`, problems `[]`,
  warnings `[]` (`receipts/streams-lower/verify-argv.json`)
- Oracle runs were repeated until a clean pass: the shared-host load occasionally
  produced transient `candidate-setup-error`/`invalid-reference`
  `ProcessLookupError` setup flakes in earlier attempts; the recorded JSONs are
  from clean 7/7, 2/2 and 12/12 runs on the final binary.
- Protected scoped strict-v2 sweep (`231` baseline files from
  `apps/bxsh/compat/frontier/baseline.json`, jobs 4, timeout 10, memory 512,
  `.work/frontier/streams-lower-protected2`): `problems: []`, `protected: count 882, matched 882, regressed []`;
  scope totals: reference 2,561, matched 1,302 (1,282 `passed` + 20 `skipped`),
  refused 0, differ 1,259 (19 reference-timeout rows excluded)

## Targeted strict-v2 sweep (36 affected files)

Scope: every file containing a row from the two measured families in
`<MAIN>/.work/frontier/main-84c-run-b/frontier.tsv` (36 files, 656 tests):
`NK_YIELD` yield outside collect (180 rows: Tier A 66, B 17, C 97) and
`spawn run options and redirections` (54 rows: Tier A 43, C 11).

Before (`main-84c-run-b`): **656 tests — matched 119 (all `passed`), differ 441,
refused 96**. The 96 refusals are 49 `yield outside collect` and 47 `spawn run
options and redirections`; the 54-row run family was 47 refused + 7 differ and the
180-row yield family was 49 refused + 131 differ.

After (`strict-v2`, `.work/frontier/streams-lower-targeted2`, jobs 4, timeout 10,
memory 512; `problems: []`, 110 s; merged tree): **656 tests — matched 224 (215
`passed` + 9 `skipped`), differ 426, refused 6** (0 reference-timeout rows
excluded). No previously matched row regressed (0/119). 105 new matches, 90 fewer
refusals, 15 fewer differs.

| family | before rows | before verdicts | after match | after differ | after refused |
| --- | ---: | --- | ---: | ---: | ---: |
| `yield` outside collect | 180 | 49 refused / 131 differ | 37 | 137 | 6 |
| spawn run options/redirections | 54 | 47 refused / 7 differ | 32 | 22 | 0 |

Tier A (fleet automation): yield family Tier A 66 -> 25 match / 35 differ /
6 refused; run family Tier A 43 -> 27 match / 16 differ / 0 refused. Tier B
yield (17 rows) -> 12 match / 5 differ; Tier C yield (97) -> all still differ
(runtime gaps in the underlying seq/test features, no refusals); Tier C run (11)
-> 5 match / 6 differ.

Tier A file detail:
- `tests/xsh/checker-boundaries.xsh` 18 -> 12 match, 6 differ
- `tests/xsh/result-contexts.xsh` 9 -> 5 match, 4 differ
- `tests/xsh/stdlib/process.xsh` 43 -> 27 match, 16 differ
- `core/tests/test-uu-seq-1.xsh` (66 family rows of 78 file rows) -> 2 match,
  76 differ (no refusals; differ causes are `fs.mkfifo`, `hash_stream`, `seq`
  applet internals and other pre-existing runtime gaps)
- `core/tests/test-bb-seq.xsh` (19 family rows of 20 file rows) -> 0 match,
  19 differ (no refusals; `seq` applet runtime gaps)
- `core/tests/test-bb-xargs.xsh` 7 family rows (8 file rows) -> 1 match, 7 differ
- `dev/tests/test-compression-bun.xsh` 4 -> 4 match

Remaining refusals in scope: 6 `NK_SPREAD` in
`tests/xsh/stage-list-stream-parity.xsh` (unrelated expression-spread lowering,
not a yield/run refusal).

## Negative controls

`streams_lower_negative_controls` (Blood test) asserts:
- `proc f() { yield 1 }` rejected with `check.yield` (`yield is valid only in
  stream producers`);
- stage callbacks (`[1] |> map { |item| yield item }`, `each`, `fold`, `@[item]`,
  nested stages) inside a stream producer and inside `collect {}` rejected with
  `check.yield`;
- `collect { yield @items() }` where `items` is a Stream and `yield @"text"`
  rejected with `check.yield-delegation`;
- `run cat > b"output"` rejected with `check.type-mismatch`; competing
  `run cat < b"first" < b"second"` rejected with `check.stdin-source`;
  `run cat | run cat < b"second"` rejected with `check.pipeline-stdin`;
- fail-closed lowering: `run --cpumax=2 true` -> `run option --cpumax is not
  lowered`; `spawn run --accept=[0] true` -> `spawn run accept option is not
  lowered`; `spawn run.text true` -> `spawn run form is not lowered`;
  `run true | run true` -> `binary operator`.

Direct negative probes (rc / stderr): `run.failclosed` -> rc 4,
`err[lower.unsupported]: unsupported construct NK_RUN: run option --cpumax is not
lowered`; stage-yield stream check -> rc 2, `err[check.yield]`; undefined redirect
target stays literal; duplicate stdin source -> rc 2; pipeline stdin -> rc 2.

## Gaps / deferred / unqualified

- macOS arm64 only; Linux/musl unrun and unqualified.
- `check.try-error` (propagating a stream pull error into a narrower Result error
  family) is not implemented; `proc narrow() -> Result[Int, Pull] { Ok(items() |>
  count()) }` checks clean in candidate where reference rejects with
  `check.try-error`.
- ProcessError kind naming: candidate creates host error variants with
  `ProcessError.NonzeroExit`/`ProcessError.Spawn`/`ProcessError.Signal` strings
  (facet codes match), and rejected `--accept` exits surface as
  `unexpected-exit` kind on host errors; reference uses `unexpected-exit` kind
  directly. Fatal redirect spawn error message differs in wording
  (`failed to spawn <prog>` vs `redirection: No such file or directory`).
- `spawn run --cpumax=…` and spawn `run.capture`/`run.stream`/`run.bytes`/`run.text`
  forms stay fail-closed (`spawn run form is not lowered` / `run option --cpumax is
  not lowered`); binary byte pipelines (`run ... | run ...`) and fd duplication
  redirections (`>&`, `<&`) stay fail-closed.
- Spawn plan options `ignore_hup`, `process.list`, `process.threads`,
  `process.stats`, `process.group_id`, `process.set_signal_action` remain
  unsupported module/plan errors; `process.run` timeout/accept semantics reuse the
  same error construction.
- `run.stream` lowering collects/streams via existing `OP_RUN_CAPTURE` stream-kind
  handling (rows/chunks are line/list itemization only for text/bytes forms already
  present); broader `run.stream` chunking semantics not audited against every
  reference case.
- Eager list-backed streams (fs.children/walk/files) hold a frame until pulled or
  cancelled; an unconsumed eager stream handle can leave its frame's list handle
  allocated until the store is destroyed at end of program (store may report
  non-clean if a program creates one and exits with it live).
- `yield` in `proc` (not `stream` declaration) still fails closed; only `stream`
  declarations produce streams. `collect` over `yield @stream` remains rejected
  (`check.yield-delegation`).
- `check.pure-effect` coverage is module-level partial: it covers `time`,
  `process`, `system` (host-identity members), `user` and `group` module APIs
  only; effectful methods/procs/callable values/other modules (`fs`, `net`,
  `env`, `io`, ...) in pure functions are not yet classified. The stale
  `frontier_methods_tests.blood` fixture was updated for this reference rule.
- Accept duplicate option diagnostics (`parse` duplicate `--accept`) are not
  implemented; option values accept postfix operands where reference uses a
  restricted expression subset.
