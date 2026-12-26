# Frontier lower-c lane — remaining `lower.unsupported` families after lower-b2

Scope: **macOS arm64 only** (`aarch64-apple-darwin`), dev build on the campaign host.
Production XSH is unchanged; reference authority is pinned Rust XSH at
`6aa5a740ab1fb218bad6ec161c96edbfda9d99c8` in `<MAIN>/.work/xsh-ref` with probes from
`<MAIN>/.work/ref/{xsh,xsht}`. No BPOZ source or harness was copied; no roadmap, TODO
or pin edits.

## Inputs / branch

| Input | Value |
| --- | --- |
| Base | `origin/main` `84c2208b` |
| Branch | `lane/frontier-lower-c` |
| Dev-store entry | identity `5e9418e7aad93f581ccfa2e62e9f1ac3c62b936e1dc39af84679fa0d7eeedb1c` (HIT) |
| stage4 sha256 | `c3ee21e946aedfb12469d5bb210bc942593ff98e915c6a04df65faba6e66e348` |
| std-store manifest sha256 | `345972e6124c3c35dcfa9df5095890a7af920673349419a5362148a933efc83d` |
| Candidate `xsh` | 2,790,400 B, SHA-256 `f82431556dcc0a64ccc88616b2b3dbe211d98c9ba4cbd026460d262c4801a6a2` |
| Candidate `xsht` | 3,270,273 B, SHA-256 `4cdc8aac5683bf8c0e3b8be7a16086f1685859999691fe1ad9ddd4fb40f10909` |
| Host | macOS arm64 (Darwin), dev build |

Commands ran from `<WT>` with the shared offline cache:

```sh
export XDG_CACHE_HOME=<MAIN>/.work/cache
export HOME="$PWD/.work/home" TMPDIR="$PWD/.work/tmp" BLOOD_COLOR=never
sh bootstrap/buildlib-tasks build.xsh run apps/build
```

## Implementation

- `apps/bxsh/src/checker.blood`:
  - standard module calls always mark `CK_CALL_MODULE`; removed the
    `std_module_has_runtime` whitelist so every module call reaches lowering and
    unimplemented modules fail closed at evaluation with `EVAL_UNSUPPORTED`
    (`unsupported module call MODULE.MEMBER`) instead of a blanket lower refusal;
  - `std_module_result` infers `regex.captures_bytes`/`captures_host_bytes`
    (`Result[List[Capture?], Error]`), `regex.find_bytes`
    (`Result[List[Capture], Error]`), `unix.fd_stat` (`Result[FsStat, Error]`),
    `linux.network_dump` (`Result[LinuxNetworkDump, Error]`),
    `linux.sysctl_get`/`sysctl_set`; added builtin `Capture {start, end}` record;
  - standard call argument types for the regex byte matchers and `Capture` field
    shapes;
  - `env.Path.NAME` (`Result[Path, Error]`), `env.PathList.NAME`
    (`Result[List[Path], Error]`) and `env.PATH` (`EnvPathList`) dot typing, with
    `EnvPathList` `append`/`prepend` -> `Result[Unit, Error]`, `pop` ->
    `Result[Path, Error]`, Path-like `path` argument typing, and `p in env.PATH`
    membership; literal path-like text is accepted only as a source literal, a Str
    binding stays a `check.type-mismatch`;
  - `Set` `&`/`|` operator typing with element-type mismatch rejection;
  - dot module function references (`bytes.from_text`, `env.Path`, ...) recorded as
    `DOT_STD_FN_REF` values with `Result`/`fn` type for `map`/`where` stages;
  - format-string expressions (`f"{.}"`) scanned for placeholders so `map f"{.}"`
    is recognized as an inline callback;
  - `Bytes.trim`/`Bytes.lower` return `Bytes`.
- `apps/bxsh/src/lower.blood`:
  - `NK_DOT` lowerings for `env.Path.NAME`, `env.PathList.NAME` and `env.PATH`;
  - `NK_BIN` `&`/`|`/`-` on `Set` lowered to `OP_STD_METHOD` set union/intersection/
    difference selectors; other non-lowered operators stay fail-closed;
  - `??` on unresolved generic (`TY_INFER`) operands lowered dynamically through
    `OP_IS_TYPE` (Option/Result kind tests), `OP_JMP_IF_OPTION_NONE`,
    `OP_JMP_IF_ERR`, payload ops and `OP_PHI_MANY`; statically typed non-Option/
    Result operands still refuse lowering, and a fallback error-handler block on an
    inferred operand stays fail-closed;
  - standard module calls support record spreads (`...record`) in named arguments,
    expanding fields by `OP_FIELD_GET`; non-record spreads refuse lowering;
  - `NK_PIPE` `map` stage accepts module function references (`bytes.from_text`) and
    placeholders inside format strings; unresolved/multi-arg forms stay fail-closed;
  - `lw_expr_has_placeholder` recurses into format/path-format parts.
- `apps/bxsh/src/evaluator.blood`:
  - `regex.captures_bytes`/`captures_host_bytes`/`find_bytes` byte matcher (byte-wise
    pattern and input code points, capture maps `{start, end}`, unmatched groups as
    `null`, NUL input / invalid pattern / negative or out-of-range offset ->
    `regex-match` error, anchors and empty-match progress matching the reference);
  - `unix.fd_stat` via `std.os.Libc.fstat`, returning the same record shape as
    `fs.stat` (`kind`, `mode`, ...), `unix-fd-stat` errors on failure;
  - `env.Path.NAME`/`env.PathList.NAME`/`env.PATH` host lookups using the scoped env
    overlay, `EnvPathList` `append`/`prepend`/`pop` mutating the scoped PATH value,
    rejecting `:` in a single entry, and staging `?:`/membership through the existing
    `env_stack` overlays; missing `env.Path.NAME?` is the empty path, missing
    `env.PathList.NAME` is the `env-missing` error;
  - `Bytes.trim` (ASCII space/tab/LF/CR only, preserving `\v`/`\f` and high bytes)
    and `Bytes.lower` (ASCII A-Z) runtime;
  - `Path` vs `Str` value equality used by env PATH membership;
  - no new IR opcodes: generic `??` reuses existing branch/phi ops.
- `apps/bxsh/src/x12a_std.blood`:
  - Set selectors `XM_SET_UNION` 65, `XM_SET_INTERSECT` 66, `XM_SET_DIFF` 67 over the
    existing set constructor (dedupe/key order);
  - host env selectors `XH_ENV_PATH` 116, `XH_ENV_PATH_LIST` 117, `XH_ENV_PATHLIST`
    118, byte-preserving PATH split, list/path builders and result wrappers;
  - `x12a_regex_parse_pattern_cps`, byte-input regex searches and capture-map/list
    builders (`x12a_regex_captures_bytes`, `x12a_regex_find_bytes`,
    `x12a_regex_capture_map`, `x12a_regex_bytes_err`).
- `apps/bxsh/tests/frontier_lower_c_tests.blood`: 8 seeded tests — env Path/PathList,
  env PATH scope mutations and type-mismatch control, Set operators and type-mismatch
  control, regex byte captures/find errors, module record spread + map stage
  callables, generic coalesce + Bytes trim/lower, unimplemented std module runtime
  fail-closed, and fail-closed controls for static non-option `??`, yield streams,
  spawn run options/redirections and non-record module spread.
- `apps/bxsh/tests/frontier_lower_b_tests.blood`: the previous unimplemented-module
  lower refusal became a runtime `EVAL_UNSUPPORTED` check for `csv.decode` now that
  module calls lower; other fail-closed controls unchanged.

## Reference evidence

- SPEC (`<MAIN>/.work/xsh-ref/docs/SPEC.md`): 6.2 Operators (`??`, Set `&`/`|`/`-`,
  precedence), 6.4 Set literals, 6.10 Patterns, 8.4 Fallback with `??` (including
  error-handler blocks), 10.4 `env` scopes, 10.5 Environment access (`env.Path`,
  `env.PathList`, `env.PATH`), 11.6/13.1 pipelines, 13.3 Stages/callbacks.
- Registry: `crates/xsh-registry/src/signature/methods.rs` (Bytes `trim`/`lower`,
  EnvPathList `append`/`prepend`/`pop` with Path/PATH literal rules),
  `signature/modules.rs` (`regex.captures_bytes`/`find_bytes`, `unix.fd_stat`,
  `linux.network_dump`/`sysctl_*`), `signature/docs.rs` (unix fd_stat returns the
  same record as fs.stat), `records.rs` (`FsStat`, `EnvPathList`).
- Probes against `<MAIN>/.work/ref/{xsh,xsht}` and the candidate binaries:
  - env: `env ({PATH: "/usr/bin:/bin"}) { env.Path.PATH? }` -> `/usr/bin:/bin`;
    `env.PathList.PATH?` -> two Path entries; missing `env.Path.X?` -> empty path;
    missing `env.PathList.X?` -> `env-missing`; `env.PATH.append`/`prepend` ->
    `e"PATH"? == "/opt/xsh-prepended:/usr/bin:/bin:/opt/xsh-appended"`;
    `stored.prepend`/`env.PATH.pop` parity (both end at `/early:/usr/bin`);
    `env.PATH.append(dir)` with Str variable -> `check.type-mismatch` both binaries;
  - set: `left | right == set.from([...])`, `left & right`, `left - right`,
    `left | right & set.from(["d"])`, `set.from([3,1,2]) & set.from([2,3])` all pass
    identically on ref and candidate;
  - regex bytes: `regex.captures_bytes("(a)?(b)", bytes.from_ints([120,255,98])?,
    offset: 1, extended: true)?` -> len 10, `caps[0] == {start: 2, end: 3}`,
    `caps[1] == null`, `caps[2] == {start: 2, end: 3}`, `caps[9] == null`;
    `regex.find_bytes("^b|a*", b"baab", extended: true)?` -> `[{start:0,end:1},
    {start:1,end:3}, {start:3,end:3}, {start:4,end:4}]`; `"["`, offset `-1`/3, NUL
    input -> `regex-match` (same output/exit on ref and candidate);
  - `unix.fd_stat(1)?` -> `kind=file mode=33188`; `unix.fd_stat(9999)` -> Err with
    `unix-fd-stat` on both;
  - `["a","bc"] |> map(bytes.from_text) |> collect()`, `[1,2] |> map f"{.}"`,
    `process.command_argv(...spec)` record spread: identical `ys=2 1 2`,
    `labels=1,2`, `ok=true` on both;
  - generic `??`: `pure fallback_with_op(value, text: Str) { value ?? Ok(text.byte_len()) }`,
    `pure fallback_bare(value, other) { value ?? other }`, `pure plain(value) { value ?? 4 }`
    (`plain(3) == 3`, `plain(null) == 4`) and Option/Result unwrap parity; static
    `let x = 3; x ?? 4` still refused at lowering (reference types it via generic
    overload; candidate keeps this typed form fail-closed per lane contract);
  - `b" za ".trim()` / bytes trim of `[32,9,10,13,11,12,65,32,9,66,0,32]` -> length 7,
    first 11, last 0; `Bytes.lower` lowers ASCII only and preserves 255.

## Gates (final binary)

- Build: `sh bootstrap/buildlib-tasks build.xsh run apps/build` with shared cache ->
  `dev-store HIT 5e9418e7…`, `bxsh.main` and `bxsht.main` both `ok: true`
  (wrapper rc 1 only from the existing `bootstrap-macho` cached-runtime note).
- `stage4 --json check` (fresh DB `.work/chain/db-lc-check2`): `ok: true`, 0
  diagnostics.
- `stage4 --json test bxsh` uncached fresh DB (`.work/chain/db-lc-test2`): picked
  248, executed 248, cached 0, passed 248, failed 0, skipped 0, refused 0 (240 main
  + 8 lane tests).
- S1 oracle (`scripts/oracle.py verify`, `--sanitize-receipts`): `pass: true`,
  problems `[]`, 7/7 `match` (`receipts/frontier-lower-c/verify-s1.json`).
- x12a parity (`apps/bxsh/parity/x12a-selection.tsv`,
  `receipts/TRF-23/reference-set.json`): `pass: true`, problems `[]`, 2/2 `match`
  (`receipts/frontier-lower-c/verify-x12a.json`).
- x10cli argv parity (`apps/bxsh/parity/x10cli-argv-selection.tsv`,
  `receipts/TRF-39/argv-reference-set.json`): `pass: true`, problems `[]`, 12/12
  `match` (`receipts/frontier-lower-c/verify-argv.json`).
- Protected scoped strict-v2 sweep (`231` baseline files from
  `apps/bxsh/compat/frontier/baseline.json`, jobs 4, timeout 10, memory 512,
  `.work/frontier/lower-c-protected`): `problems: []`, `protected: count 882,
  matched 882, regressed []`; scope totals: reference 2561, matched 1060 (all
  `passed`), refused 0, differ 1501 (13 reference-timeout rows excluded under
  shared-host load).

## Targeted frontier measurement (affected files)

Scope: the 323 files containing rows from the eight measured families in
`<MAIN>/.work/frontier/main-84c-run-b/frontier.tsv` (their exact counts: standard
module call 596, `??` operand 243, module value 125, binary operator 73, NK_SPREAD 61,
NK_YIELD 49, spawn run options 47, map stage 37 = 1,231 refused rows; 5,685 total
tests in scope).

Before (`main-84c-run-b`): **5,685 tests — matched 217, refused 1,231, differ 4,237**;
all 1,231 refusals are the eight lane families above.

After (`strict-v2`, `.work/frontier/lower-c-targeted`, jobs 4, timeout 10,
memory 512; `problems: []`): **5,685 tests — matched 350 (all `passed`), refused
324, differ 5,011** (7 reference-timeout rows excluded). No previously matched row
regressed; the 217 pre-existing matches stayed, plus 133 new matches (114 from the
former eight-family refusals, 19 from previously differing rows).

| family | before rows | after match | after refused | after differ |
|---|---:|---:|---:|---:|
| standard module call | 596 | 64 | 169 | 363 |
| `??` operand | 243 | 43 | 0 | 200 |
| module used as value | 125 | 1 | 0 | 124 |
| binary operator | 73 | 4 | 59 | 10 |
| NK_SPREAD | 61 | 0 | 0 | 61 |
| NK_YIELD | 49 | 0 | 49 | 0 |
| spawn run options/redirs | 47 | 0 | 47 | 0 |
| map stage callable | 37 | 2 | 0 | 35 |

Remaining refusals in the targeted scope: 324 `lower.unsupported` — 153 `??`
operand (all in `tests/xsh/stdlib/cli.xsh` and `tests/xsh/system-report.xsh` from
unresolved map `get`/record field types), 59 binary operator (run byte pipelines
`run ... | run ...`), 49 `yield` streams, 47 spawn run options/redirections, and 16
`NK_PATFIELD` variant-pattern fields in `ssh-argv`/`ssh-exec`. The 324 refusals are
file-level classifications propagated to all tests in the affected files; the other
5,011 differences now execute and differ later (unimplemented std modules, output or
host-dependent behavior), with 0 previously matched rows regressed.

## Negative controls / fail-closed

- Stream producers (`yield` outside `collect`, lazy Stream values) remain
  `lower.unsupported` (`yield outside collect is not lowered`).
- Spawn run options and redirections remain `lower.unsupported` (`spawn run options
  and redirections are not lowered`), as do run byte pipelines `run ... | run ...`
  (`binary operator is not lowered`).
- Unimplemented standard modules (`cli`, `compression`, `dns`, `ssh`, `module`,
  `csv`, `crypto`, `elf`, `patch`, `sqlite`, `template`, `utils`, `syntax`, ...) now
  lower and fail closed at runtime with `EVAL_UNSUPPORTED`
  (`unsupported module call MODULE.MEMBER`); they are not emulated.
- Static `let x = 3; x ?? 4` still refuses lowering; a `??` error-handler block on an
  inferred operand still refuses lowering; non-record module spread still refuses.
- `ssh-argv`/`ssh-exec` `NK_PATFIELD` variant-pattern field resolution and remaining
  `??` on unresolved map/record field types (`tests/xsh/stdlib/cli.xsh`,
  `tests/xsh/system-report.xsh`) remain fail-closed.

## Gaps / deferred

- Streams (`NK_YIELD`), spawn run options/redirections (`NK_RUN`), run pipelines
  (`NK_BIN` `|` over `run`) and the `write accepts one text argument` family remain
  unimplemented and fail closed.
- `regex.captures_bytes`/`find_bytes` accept `extended`/`ignore_case` parameters but
  the candidate engine currently ignores both (default case-sensitive ERE-like
  matching); host-dialect `captures_host_bytes` uses the candidate engine rather than
  the platform libc regex.
- `env.Path`/`env.PathList` dot forms are accepted by the candidate checker even
  without `?`; reference rejects the bare form as a module-member value. The `?`
  forms and `??` fallbacks behave as probed.
- Remaining `??` inference gaps on unresolved map `get` / record fields (`cli.xsh`,
  `system-report.xsh`).
- `linux.network_dump`/`sysctl_get`/`sysctl_set` and `regex.captures_host_bytes`
  have typing/lowering coverage only to the extent probed; unimplemented runtime
  paths still fail closed with `EVAL_UNSUPPORTED`.

## Standards

`standards select --base 84c2208b` selected `error-model`, `executable-contracts`,
`lifecycle-concurrency`, `typed-values`; reviewed against the diff: executable
contracts are the seeded Blood tests plus oracle/frontier gates; typed values/error
model are respected by typed AST/IR, `check.*`/`lower.*`/`EVAL_UNSUPPORTED`/host
error-kind diagnostics; lifecycle items come from scoped `env.PATH` mutation and
remain fail-closed where incomplete.
