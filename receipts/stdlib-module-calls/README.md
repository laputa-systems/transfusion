# Lane stdlib-module-calls — unsupported stdlib module calls

Base: `origin/main` 8c962ee6 (strict-v2 baseline 13,181 ids).
Branch: `lane/stdlib-module-calls`.
Build: pinned store identity `23bbda29cabbb774133e1eae8dc5eb7200ef6efbce6c4a430de88f5794247ca0`
(`store HIT`, SDKROOT = Xcode MacOSX SDK pin, offline).

## Implemented

### `template.render` (11 rows, end to end)

Reference: `.work/xsh-ref/stdlib/template.xsh` (embedded XSH implementation of the
`template` module).

- `apps/bxsh/src/template_engine.blood` (new): Blood port of the reference
  template engine — byte lexer with `{{-` / `-}}` trim markers and comments,
  flat node-table parser with branch links/closes/defines, value arena copied
  from the evaluator store, Go-style truthiness, pipelines, fixed function
  table (`len`, `upper`, `lower`, `trim`, `join`, `default`, `quote`, `json`,
  `not`, `and`, `or`, `eq`, `ne`), `if`/`else if`/`else`, `range` over lists
  and sorted map keys, `with`, `define`/`template` calls with 64-level depth
  limit, and `template-syntax` / `template-render` errors with
  `template:LINE:COLUMN:` positions (columns count characters).
- `apps/bxsh/src/checker.blood`: `template.render` types as `Result[Str, Error]`
  and its `source` argument types as `Str` (`std_module_result`,
  `std_module_arg_type`).
- `apps/bxsh/src/evaluator.blood`: `call_module_host` dispatches
  `template.render` to the engine and maps failures to
  `x12a_make_err_kind` kinds `template-syntax` / `template-render`.
- `apps/bxsh/tests/frontier_template_engine_tests.blood` (new): focused
  bxsh test covering rendering, control flow, sorted map range, trim markers,
  pipelines, define/template, error kinds, and the annotation check rejection.

### Adjacent JSON fixes (shared encoder)

- `xa_json_encode_into` now encodes finite `Float` values with
  `xa_f64_display` and rejects non-finite floats (`CodecError.UnsupportedValue`).
- `json.write_lines(path, values, ensure_ascii)` implemented in
  `call_module_core` (encodes each value compactly on its own `\n`-terminated
  line; unsupported values fail with `CodecError.UnsupportedValue` before
  writing).

## Before / after (targeted frontier runs)

Command pattern:

```sh
env HOME="$PWD/.work/home" TMPDIR="$PWD/.work/tmp" BLOOD_COLOR=never \
  python3 <MAIN>/scripts/frontier.py run \
  --candidate "$PWD/.work/chain/out/xsht" --candidate-xsh "$PWD/.work/chain/out/xsh" \
  --source <MAIN>/.work/xsh-ref \
  --reference-dir <MAIN>/apps/bxsh/compat/reference/native \
  --baseline <MAIN>/apps/bxsh/compat/frontier/baseline.json \
  --file tests/xsh/stdlib/<file> --jobs 1 --timeout 300 --memory-mb 8192 \
  --out-dir "$PWD/.work/tmp/gate-<name>"
```

Baseline (13,181 strict-v2 frontier, `apps/bxsh/compat/frontier/frontier.tsv.gz`)
target-file rows vs after this lane:

| file | baseline matched | after matched | after unmatched | after verdicts |
|---|---|---|---|---|
| `template.xsh` | 0/11 | 11/11 | 0 | 11 match |
| `json.xsh` | 14/28 | 16/28 | 12 | 11 differ, 1 error/trap-integer_overflow |

Note: JSON gained `test_json_record_keys_are_sorted_in_every_encoder`
and `test_json_borrowed_encoding_keeps_scalars_sets_and_failures`
(write_lines + finite Float encoding and non-finite / non-JSON value
rejection). Remaining json rows: float decoding (`decode`/
`require(Float)`/`1e2`, 3 rows incl. trap/overflow), `ensure_ascii`
backslash escaping, `declared_keys` validation/path errors (2), `field_order`
output options, `json.lines` type retention, non-list path check status,
`json.decode("{")` error kind in the read/write-lines test, trace
`result.propagate`, and `require` extra-field preservation.

`protected.regressed: []`, `problems: []` in each targeted run.

## Validation

- `apps/check`: `ok: true`, 0 diagnostics (`CHECK_RC=0`, `ok True diags 0`).
- `test bxsh`: `ok: true`, `failed: 0` (`TEST_RC=0`; 300,458-byte result; includes
  the new `frontier_template_engine_tests` test).
- Oracles (`scripts/oracle.py verify` with `--reference-dir <MAIN>/.work/ref`,
  `--candidate-dir $PWD/.work/chain/out`, `--sanitize-receipts`):
  - s1: `pass: true`, `verdicts: {match: 7}`, `problems: []`
  - x12a: `pass: true`, `verdicts: {match: 2}`, `problems: []`
  - argv: `pass: true`, `verdicts: {match: 12}`, `problems: []`

## Remaining gaps and estimates (baseline unmatched rows per module)

Rows below are the state at the 8c962ee6 baseline; this lane only touched
`template.xsh` and `json.xsh` (no regressions elsewhere).

- **archive.xsh** (20 unmatched: 19 `unsupported module call archive.*` +
  1 assertion): needs the full xsh-archive engine in Blood — ustar/pax headers
  and long names, cpio, zip stored/deflate + CRC, gzip/bzip2/xz/lzma via
  `libs/compress`/`libs/xz-ext`, extraction policy (strip components,
  collision/links/special/modes/ownership, budgets), and `ArchiveError`
  variants/facets. Checker typing already exists. Estimate: large
  (~2,000+ lines Blood + host wiring), 20 rows.
- **sqlite.xsh** (22 unmatched, all refused `check.with-resource` because
  `sqlite.memory`/`sqlite.open` type as `Any`): needs libsqlite3 access
  (Blood std has no sqlite FFI; package `ffi` symbols would need sqlite3
  entry points), statement/parameter checks, transactions, busy timeout,
  closed-scope handles and structured `SqliteError` codes. Estimate: large
  (FFI/caps + ~1,200 lines), 22 rows.
- **net_sockets.xsh** (29 unmatched: 25 `net.listen`/`net.udp_bind`, 4
  assertion/effect checks): needs libc socket runtime (listen/accept/connect,
  send/recv/poll with deadlines, close/scope cleanup, UDP bind/send/recv,
  `within` interruption) plus the NetJob admission/scope model; TLS rows
  (~10: `test_tls_*`, TLS accept/close/credential) additionally need a TLS
  stack that Blood does not have. Estimate: very large; plain TCP/UDP could
  reach ~15 rows, TLS rows likely blocked.
- **net.xsh** (9 unmatched: 1 `net.request` unsupported, 8 behavior/mocks/
  job-capacity/ownership): needs `net.request` transport validation and
  NetJob single-consumption/ownership cleanup fixes. Estimate: moderate, 9 rows.
- **json.xsh** (12 unmatched after this lane): remaining are
  JSON float decoding (3 rows: `decode`/`require(Float)` grammar, overflow
  boundaries), `ensure_ascii` surrogate/backslash escaping and `field_order`
  output options, `declared_keys` duplicate/overflow validation and array path
  error paths, `json.lines` stream type retention, and `reduce-by` record
  canonicalization. Estimate: moderate (~250 lines), ~6–8 more rows.
- **process_prims.xsh** (15 unmatched): `process.new_session`/`session_id`/
  `group_id`/`kill_group`/`priority`/`rlimits`/`set_rlimit`/`parent_pid` and
  `unix.exec` + signal disposition survival. Estimate: moderate with libc
  syscalls, 15 rows.
- **tty_prims.xsh** (11 unmatched): `unix.ttyname`, `fadvise`,
  `foreground_group`, `controlling_tty`, `load_average`, `tty_mode`, tty
  attrs `when` argument, fd-stat pipe naming. Estimate: small-to-moderate
  syscall wrappers, up to 11 rows.
- **unix.xsh** (17 unmatched): mostly behavior/assertion differences in
  unix-fake replay validation, process-group signaling/reaping, plus
  `unix.signal_setup`/`pid1_setup`/`set_hostname`/`uptime_seconds`. Estimate:
  large surface, 17 rows.
- **fs.xsh** (20 unmatched): mostly stream/method behavior (`files`/`walk`
  returning streams vs lists, `Root` method routing incl. `filesystem_stats`,
  atomic write modes/hardlinks, remove-tree errors, executable field,
  `fs.chown`, lock error mapping). Estimate: moderate; ~1 unsupported API + 19
  behavior rows.
- **env.xsh** (12 unmatched): `env.string`/`env.int`/`env.list`/`env.Path`
  assignment scoping, non-UTF-8 preservation, overlay lookup, expression env
  blocks. Requires checker/lower/runtime work. Estimate: moderate-large, 12 rows.
- **path.xsh** (9 unmatched): `basename("/")`, executable through symlinks,
  raw-byte path display/interpolation, `resolve_lenient`, glob symlink
  traversal, lint fixes. Estimate: small-to-moderate, 9 rows.

## Negative controls / notes

- No negative controls beyond the existing bxsh test suite were added for the
  template engine; a new bxsh test asserts both rendering behavior and a
  checker rejection (`template.render(1, {})` -> `check.type-mismatch`).
- The template engine operates over a private value arena copied from the
  evaluator store, so no temporary store handles are created or leaked during
  render.
