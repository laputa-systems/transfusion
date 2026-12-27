# run-pipes lane — byte pipelines and variant pattern fields

Scope: **macOS arm64 only** (`aarch64-apple-darwin`), dev build on the campaign host.
Production XSH is unchanged; reference authority is pinned Rust XSH at
`6aa5a740ab1fb218bad6ec161c96edbfda9d99c8` in `<MAIN>/.work/xsh-ref` with probes
from `<MAIN>/.work/ref/{xsh,xsht}`. No BPOZ source or harness was copied; no
roadmap, TODO or pin edits.

## Inputs / branch

| Input | Value |
| --- | --- |
| Base | `origin/main` `d96e563d` (lane base `ed6d264e`; merged `d96e563d` docs(frontier) before final build) |
| Branch | `lane/tier-a-runpipes` |
| Dev-store entry | identity `5e9418e7aad93f581ccfa2e62e9f1ac3c62b936e1dc39af84679fa0d7eeedb1c` (HIT, verified post-build) |
| stage4 sha256 | `c3ee21e946aedfb12469d5bb210bc942593ff98e915c6a04df65faba6e66e348` |
| std-store manifest sha256 | `345972e6124c3c35dcfa9df5095890a7af920673349419a5362148a933efc83d` |
| std-store sysroot.k2 sha256 | `76653b87d6afc0ea716b385377d17257d6b012ccf1c10673d25b5f5ae229786a` |
| Candidate `xsh` | 3,468,848 B, SHA-256 `3d60eca31be20ab3fe117f58f03af0cb98e523d59833f176e062e256252ac78d` |
| Candidate `xsht` | 4,048,033 B, SHA-256 `521705e58020c92d3f9ab0c49222e51e36eb2891d2ac8065ddea0461d32347db` |
| Host | macOS arm64 (Darwin), dev build |

## Implementation

- `apps/bxsh/src/parser.blood`:
  - `run ... | run ...` parses as a nested `NK_BIN` (`SYM_PIPE`) of `NK_RUN`
    segments (`Parser.parse_run_pipeline`), both in value position and after `try`;
    non-`run` segment after `|` reports `parse.pipeline-run`. `spawn run ...`
    stays `parse_run_form`, so spawn pipelines remain fail-closed.
- `apps/bxsh/src/checker.blood`:
  - pipeline typing: head chooses the form; `run.stream` heads reject with
    `check.pipeline-capture`; status heads allow later `run`/`run.status`, other
    heads require later plain `run` (`check.pipeline-capture`); stdin redirection
    or `<&` on later segments rejects with `check.pipeline-stdin`; `--cpumax` on
    later segments rejects with `check.pipeline-cpumax`; `try` over a pipeline
    uses the ProcessError family.
  - `StatusSegment` exposes `index`, `target`, `success`, `ok`, `kind`, `code`,
    `signal`, `error_kind`, `error_message`; `Status.usage()` returns
    `Result[StatusUsage, Error]` with `user_ns`, `system_ns`, `max_rss_bytes`.
  - `Result[Record, _].field` resolves the payload record field
    (`DOT_RESULT_FIELD`) and lowers through `OP_QUESTION` + `OP_FIELD_GET`,
    matching reference field access (also keeps existing `s.usage().max_rss_bytes`
    surface check green).
  - ssh API result typing (`SshSession`, `SshExecResult`, `SshInfo`,
    `connect_all`) returns `Result[_, SshError]` so variant payload patterns such
    as `Err(.Options {certainty, ..})` resolve their family fields.
- `apps/bxsh/src/ir.blood`: `OP_RUN_PIPELINE` (159), verified with `argc ==
  segments * 10` (argv + nine config registers per segment) and disassembled as
  `run_pipeline`.
- `apps/bxsh/src/lower.blood`:
  - pipeline lowering walks head statement/`?`/`try` propagation and emits
    `OP_RUN_PIPELINE` with each segment's argv and config (stdin bytes/path/dup,
    stdout/err files, append flags, timeout, accept list, stdout dup fd);
  - `run_config_regs` supports `<&` / `>&` fd duplication for non-spawn runs and
    keeps spawn fd duplication fail-closed (`spawn run fd duplication is not
    lowered`); `--cpumax` stays fail-closed.
- `apps/bxsh/src/evaluator.blood`:
  - `OP_RUN_PIPELINE` engine (`XaSegCfg`, `XaPipeSeg`, `XaPipeRun`,
    `XaPipeSpawnOut`, `XaRunConv`): creates raw `ProcSys` pipes, spawns every
    segment with `posix_spawnp` + `actions_dup` wiring (child stdout -> next
    stdin, capture pipe on last segment), own process group, and
    `SPAWN_SETSIGDEF` resetting `SIGPIPE` to default; honours per-segment stdout/
    stderr files, stdin bytes/path/fd, stdout dup fd; drains last stdout and
    merged stderr with nonblocking reads (16 MiB `capture-limit`), applies the
    minimum segment timeout (`timeout`), accepts per-segment `--accept` codes,
    treats `SIGPIPE` after a successful downstream exit as success, reaps each
    segment with `wait4` rusage, and builds status maps with segments and usage.
  - converts results: `pipeline-failure` / `nonzero-exit` / `unexpected-exit` /
    `redirection` / `timeout` / `capture-limit` / `invalid-utf8` / `spawn` /
    `not-found` error kinds and reference error messages (fatal renderer
    collapses ` exited with status ` to ` exited ` for run failure kinds); single
    `run.status` and single runs with fd duplication route through the same
    engine for usage/redirect semantics; `wait handle` reaps with
    `wait4_rusage` to attach usage.
- `apps/bxsh/src/x12a_std.blood`: status maps carry segment records and `__usage`;
  `x12a_capture_map_handles` builds capture records; status/capture helpers.
- `apps/bxsh/src/x12a_proc.blood`: unchanged.
- `apps/bxsh/tests/run_pipes_tests.blood`: 5 tests — basic capture/status/SIGPIPE,
  capture forms/errors/redirections (invalid UTF-8, capture limit, timeout,
  accept, records, missing exec, bad redirect, SIGPIPE), fd duplication + status
  usage (single, piped, `>&`, `<&`, spliced argv), variant pattern fields (local
  error family, local named enum, `SshError` pattern typing), and 9 fail-closed
  negative controls.
- `apps/bxsh/tests/streams_lower_tests.blood`: the byte-pipeline negative control
  now pins `run.stream` byte-pipeline rejection and spawn fd duplication
  fail-closed (`run true | run true` is lowered).

## Reference probes

`receipts/run-pipes/probes/*.xsh` run against `<MAIN>/.work/ref/xsh` and
`.work/chain/out/xsh`; outputs in `receipts/run-pipes/probes.out.txt`
(placeholders `<MAIN>` for the main checkout):

| Probe | Reference | Candidate |
| --- | --- | --- |
| `p_pipe_basic` (text/bytes/yes-head status, status value, SIGPIPE, stdout file redirect) | `basic-ok` rc 0 | identical |
| `p_pipe_errors` (pipeline-failure messages/kinds, invalid-utf8, capture-limit, timeout, redirection, accept, text/bytes capture records) | `errors-ok` rc 0 | identical |
| `p_pattern_fields` (named error-family fields, pattern field bindings) | `patfield-ok` rc 0 | identical |
| `p_pipe_status_usage` (`<&0`, status stderr dup, closed fd redirection error, piped status usage) | `status-usage-ok` rc 0, stderr `status-err` | identical |

## Gates (final binary)

- Build: `sh bootstrap/buildlib-tasks build.xsh run apps/build` with shared cache
  (`XDG_CACHE_HOME`/`TRANSFUSION_CACHE` = `<MAIN>/.work/cache`, isolated
  `HOME`/`TMPDIR`): `dev-store HIT 5e9418e7…`, post-build verify OK, wrapper rc 0
  (`chain: dev-apps-build: ok`; 164 s final committed-tree build).
- `stage4 --json check` on `.work/chain/apps-ws` (fresh DB
  `.work/chain/db-rp-check`): `ok: true`, 0 diagnostics, packages `bxsh`, `bxsht`,
  `bytes`, `collections`, `formats`, `fsroot`, `hash`, `numeric`, `proc`, `time`,
  `unicode`.
- `stage4 --json test bxsh` uncached fresh DB (`.work/chain/db-rp-test`,
  `BLOOD_OBJ_CACHE=0`, `BLOOD_NO_VERDICT_CACHE=1`): picked 299, executed 299,
  cached 0, passed 299, failed 0, skipped 0, refused 0, exit 0
  (294 base + 5 lane tests).
- S1 oracle (`scripts/oracle.py verify`, `--sanitize-receipts`): `pass: true`,
  verdicts `{"match": 7}`, problems `[]`, warnings `[]`
  (`receipts/run-pipes/verify-s1.json`).
- x12a parity (`apps/bxsh/parity/x12a-selection.tsv`,
  `receipts/TRF-23/reference-set.json`): `pass: true`, verdicts `{"match": 2}`,
  problems `[]`, warnings `[]` (`receipts/run-pipes/verify-x12a.json`).
- x10cli argv parity (`apps/bxsh/parity/x10cli-argv-selection.tsv`,
  `receipts/TRF-39/argv-reference-set.json`): `pass: true`, verdicts
  `{"match": 12}`, problems `[]`, warnings `[]`
  (`receipts/run-pipes/verify-argv.json`).
- Oracle runs were repeated until clean: host load occasionally produced a
  transient `reference-setup-error`/`invalid-reference` on S1; the recorded JSONs
  are clean 7/7, 2/2, 12/12 runs on the final binary.
- Protected scoped strict-v2 sweep (`231` files from
  `<MAIN>/.work/tmp/protected231.txt`, which is exactly the 231-file / 882-ID
  protected baseline of commit `d42c4fca`; run with the matching baseline
  snapshot `.work/tmp/protected882-baseline.json` (same content as
  `apps/bxsh/compat/frontier/baseline.json` at `d42c4fca`), jobs 4, timeout 10,
  memory 512, `.work/frontier/run-pipes-protected`): `problems: []`,
  `protected: count 882, matched 882, regressed []`; scope totals 2,561 reference
  tests — matched 1,304 (1,284 passed + 20 skipped), differ 1,257 (pre-existing
  runtime gaps: 1,226 passed-to-failed, 19 candidate + 1 reference timeouts
  excluded), refused 0. The current `baseline.json` at `d96e563d` ratcheted to
  5,355 protected IDs across 841 files; filtering it to the same 231 files gives
  1,276 protected IDs, of which 1,261 matched in the same frontier.tsv and 15
  newer load-sensitive dev/tooling rows timed out at 10 s under host load
  average 79–99 (none of the 882 legacy protected IDs regressed).

## Targeted strict-v2 sweep (8 files, 217 tests)

Scope: the 8 files carrying the measured families in
`<MAIN>/.work/frontier/main-54b-run-a/frontier.tsv` (re-measured on the base as
`.work/frontier/run-pipes-targeted-before`): `tests/xsh/run.xsh`,
`tests/xsh/stdlib/streams.xsh`, `tests/xsh/non-empty.xsh`, `tests/xsh/run-argv.xsh`,
`tests/xsh/stdlib/process_usage.xsh`, `tests/xsh/ssh-connect.xsh`,
`tests/xsh/ssh-exec.xsh`, `tests/xsh/ssh-argv.xsh`.

Before (`.work/frontier/run-pipes-targeted-before`, 217 tests): matched 0, differ
0, refused 217 — 186 `NK_BIN` (`binary operator is not lowered`) + 31
`NK_PATFIELD` (`variant pattern field was not resolved`).

After (`.work/frontier/run-pipes-targeted-after`, jobs 4, timeout 10, memory 512,
`problems: []`, 167 s): matched **65** (40 passed + 25 skipped), differ **61**,
refused **91**, 2 candidate-timeout rows excluded.

| family | before | after match | after differ | after refused |
| --- | ---: | ---: | ---: | ---: |
| `NK_BIN` byte pipelines | 186 refused | 40 (passed) | 55 (53 failed + 2 timeout) | 91 |
| `NK_PATFIELD` variant fields | 31 refused | 25 (skipped) | 6 (failed) | 0 |

Per file after:
- `tests/xsh/run.xsh` 67 -> 30 match, 37 differ (35 `passed-to-failed` from
  pre-existing checker/effect/traceback/report gaps, 2 candidate watchdog
  timeouts under shared-host load: `test_inherited_pipeline_returns_when_its_children_exit`,
  `test_inherited_run_returns_when_the_child_exits`)
- `tests/xsh/stdlib/streams.xsh` 91 -> 0 match, 91 refused; cause moved from
  `NK_BIN` to pre-existing `NK_PIPE: reduce-by options are not lowered`
  (unrelated stream option lowering)
- `tests/xsh/non-empty.xsh` 13 -> 1 match, 12 differ (pre-existing `first`/
  `last` method and NonEmpty validation gaps)
- `tests/xsh/run-argv.xsh` 10 -> 4 match, 6 differ (pre-existing argv/lint/
  empty-target checks)
- `tests/xsh/stdlib/process_usage.xsh` 5 -> 5 match (all passed, including
  waited-child and pipeline-segment usage)
- `tests/xsh/ssh-connect.xsh` 15 -> 9 match (skipped fixture cases), 6 differ
  (`bxsh.unsupported: unsupported module call ssh.connect`)
- `tests/xsh/ssh-exec.xsh` 14 -> 14 match
- `tests/xsh/ssh-argv.xsh` 2 -> 2 match

## Negative controls

`run_pipes_negative_controls` (Blood test) asserts:
- `run.stream --text printf a | run cat` rejected with `check.pipeline-capture`;
- `run printf a | run.text cat`, `run.text printf a | run.status cat`, and
  `run.status printf a | run.text cat` rejected with `check.pipeline-capture`;
- `run true | run cat < b"second"` rejected with `check.pipeline-stdin`;
- `run true | run --cpumax=2 true` rejected with `check.pipeline-cpumax`;
- `run true | true` rejected with `parse.pipeline-run`;
- lowering fails closed for `run --cpumax=2 true | run true` (`run option
  --cpumax is not lowered`) and `spawn run true >&2 ?` (`spawn run fd duplication
  is not lowered`).

## Gaps / deferred / unqualified

- macOS arm64 only; Linux/musl unrun and unqualified.
- `tests/xsh/stdlib/streams.xsh` stays file-level refused on the unrelated
  `NK_PIPE: reduce-by options are not lowered` stream-option gap; byte pipelines
  themselves compile in that file.
- `ssh` module runtime calls remain unsupported (`bxsh.unsupported: unsupported
  module call ssh.connect`); the PATFIELD fix resolves the ssh test files' check
  and lets fixture-skipped rows match, leaving 6 runtime-differ rows in
  `ssh-connect.xsh`.
- Two run.xsh tests timed out under host contention in the targeted sweep
  (`test_inherited_*_returns_when_*_exit`, watchdog 10 s); both are timing
  sensitive loops of many process spawns and are reported as candidate timeouts,
  not matches.
- Remaining `run.xsh`/`run-argv.xsh`/`non-empty.xsh` differs are pre-existing
  gaps outside this slice: effect-bound diagnostics (`a status form's ... requires
  the error effect`), traceback/trace module calls (`test.run_xsht_trace`),
  single-run ProcessError naming vs `nonzero-exit`/`invalid-utf8`/`capture-limit`
  error kind mapping in the legacy OP_RUN_CAPTURE path, `first`/`last` methods,
  `module.load`, process-error kind naming, and lint help.
- `--cpumax` (single or any pipeline segment) and spawn fd duplication stay
  fail-closed; `spawn run ... | run ...` remains unsupported (`binary operator is
  not lowered`).
- `run.stream` byte pipelines remain rejected by `check.pipeline-capture`; stream
  lowering beyond this slice is unchanged.
