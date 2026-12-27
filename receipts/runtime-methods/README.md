# Runtime methods: `bxsh.unsupported: unsupported method NAME` families (runtime-methods)

Scope: **macOS arm64 (`aarch64-apple-darwin`) only**; Linux, musl and ELF are
unqualified and deferred. Production XSH and the frozen reference source
`<MAIN>/.work/xsh-ref` (pinned target `6aa5a740ab1fb218bad6ec161c96edbfda9d99c8`)
were not modified. No BPOZ source or harness was copied. `<WT>` is this lane
worktree, `<MAIN>` the main checkout, `<CACHE>` the shared cache.

## Inputs

| Input | Value |
| --- | --- |
| Base main (lane start) | `a2b52ab771a0f99aee03bbad191583b4ae045523` |
| Base binaries (built for the before sweep from `a2b52ab7` sources) | `xsh` 3,468,848 B, SHA-256 `3d60eca31be20ab3fe117f58f03af0cb98e523d59833f176e062e256252ac78d`; `xsht` 4,048,033 B, SHA-256 `521705e58020c92d3f9ab0c49222e51e36eb2891d2ac8065ddea0461d32347db` |
| Merged main | `e4d5dab1` merged in `d76d72c5`, then `f8e58677` merged in `0fb76873` (frontier landing-gate tooling/docs only) |
| Compiler identity | `5e9418e7aad93f581ccfa2e62e9f1ac3c62b936e1dc39af84679fa0d7eeedb1c` (`dev-store HIT`) |
| Shared dev-store entry | `<CACHE>/devbuild/entries/5e9418e7aad93f581ccfa2e62e9f1ac3c62b936e1dc39af84679fa0d7eeedb1c` |
| `stage4` SHA-256 | `c3ee21e946aedfb12469d5bb210bc942593ff98e915c6a04df65faba6e66e348` |
| `manifest.tsv` SHA-256 | `7236e6d11d820ddc56d0ebd86547eae91bc05d21c0ad98357b74f7904e019274` |
| Final candidate binaries (merged tree) | `xsh` 3,717,104 B, SHA-256 `40eba9366999c4200a1f34ba2c0f0f3556cdea865059b67fbf9bdd278a079c42`; `xsht` 4,296,305 B, SHA-256 `c8e684a7e0ec9dc14fc3a809d7b9917728a08c7a43b4a0e6d5c97e9193ff1607` |
| Host | Darwin 27.3.0 arm64 (macOS 27.3, build 26C62) |
| Frontier baseline | `<MAIN>/apps/bxsh/compat/frontier/baseline.json` (strict-v2, 5,355 protected ids) |

Build recipe from `<WT>` (shared cache, no implicit downloads):

```sh
export XDG_CACHE_HOME=<MAIN>/.work/cache
export HOME="$PWD/.work/home" TMPDIR="$PWD/.work/tmp" BLOOD_COLOR=never
sh bootstrap/buildlib-tasks build.xsh run apps/build
```

## Problem measurement and receiver analysis

Baseline `bxsh.unsupported: unsupported method NAME` rows in
`<MAIN>/.work/frontier/main-54b-run-a/frontier.tsv`: **604 rows across 118
files** (40 unique method names; top: `compare` is not in this list — the top
families are `split` 119, `close` 83, `translate` 68, `dump` 65, `touch` 45,
`remove_dir` 30, `to_set` 27, `floor` 16, `sqrt` 14, `parse_float` 14,
`to_queue` 12, `components` 8, `write_lines` 7, `read_prefix` 7,
`close_matches` 7, `delete` 6, `format` 6, `normalize` 5, `unlink` 5,
`with_ext` 5, ...). Receiver types were fixed from the reference registry
`<MAIN>/.work/xsh-ref/crates/xsh-registry/src/signature/methods.rs` and
`src/runtime/eval/{lowered_run,lowered_ops}.rs` + probes:

- `Str`: `split(separator, maxsplit=-1)`, `translate(from, to)`, `wrap(width)`,
  `delete(chars)`, `squeeze(chars)`, `close_matches(candidates, limit=3,
  cutoff=0.6)`, `ord()`, `percent_decode(plus_as_space=false)`,
  `base32_decode()`, `trim()`, `trim_end()`, `nfc/nfd/nfkc/nfkd()`,
  `remove_combining()`, `parse_float()`, `parse_uint()`,
  `parse_uint_positive()`.
- `Bytes`: `split(separator)`, `dump(format="canonical"|"hex-u8"|"octal-u8")`,
  `byte_len()` is **not** a reference Bytes method (`len()` is); the lane's
  extra `byte_len` branch was removed to stay reference-faithful.
- `Float`: `floor/ceil/round` (`Result[Int, Error]`), `sqrt`, `abs`, `ln`,
  `exp`, `sin`, `cos`, `tan`, `pow(exp)`, `log(base=10)`, `atan2(other)`,
  `format(precision=6)`, `format_number(conversion, precision=6)`.
- `List`: `to_set()`, `to_queue()`, `first()`/`last()` on `NonEmpty`
  (`Stream.push(item)` returns `Unit`).
- `Map`: `set(key, value)` (persistent copy; `Map.get` supports non-Str keys
  with reference `map has no key ...` wording; `Map.set`).
- `Result`: `context(kind, message?)` preserves structured error payload and
  the error kind; appends ` (<kind>: <message>)` to `e.message`, nested calls
  append ` (<inner>)`.
- `Status`: `exit_code`/`signal_number`/`shell_code` error kind `status-kind`,
  `usage()` error kind `status-usage` with reference messages
  (`status was not an exit`, `status was not a signal`, `status was neither an
  exit nor a signal`, `no process was reaped for this status`); `time.measure`
  reports `user_ns`/`system_ns`/`max_rss_bytes` from `wait4_rusage` and segment
  fields.
- `Path`: `parent()`, `normalize()`, `components()`, `with_ext(ext)`,
  `exists(follow_symlinks=true)`, `read_prefix(count)`,
  `write_lines(lines)`, `write_new(data)`, `touch(create=true)`,
  `remove_dir()`, `unlink()`, `hardlink(at:)`, `rename(to:, overwrite=false)`,
  `resolve_lenient()`, and restored `readlink`/`remove(missing_ok=true)`.
  `exists` routes through the active `std.sys.Fs` provider (`MemFs`/`SystemFs`)
  instead of raw `std.os.stat`; error kinds match reference
  (`fs-read`, `fs-write`, `fs-touch`, `fs-rename`, `fs-remove-dir`,
  `fs-unlink`, `fs-hardlink`, `path-resolve`, `path-extension`, ...).
- `ProcessHandle.cancel(signal="TERM", kill_after=2000ms)` dispatch.
- `lower.blood` defer semantics: defers are block-scoped (registered in a
  block, emitted at that block's end; `continue`/`break` emit defers inside the
  loop before jumping; the function-body block is skipped so stream defers stay
  after `fn_stream_off`, and `try`/`retry` bodies run their defers on the error
  catch path too).
- `ProcessHandle`/`env` bytes: `xa_plan_env_entries`/`unix.exec_env` decode
  `Bytes` env values through UTF-8 lossy text (previously dropped, empty `TZ`).

## Files changed

- `apps/bxsh/src/evaluator.blood`: method dispatch and runtime implementations
  (Float, Str, Bytes, List/Stream queue, Map, Result.context, Status, Path,
  ProcessHandle.cancel, env Bytes values, provider-aware fs methods, `exists`
  default `follow_symlinks=true`, `resolve_lenient` relative paths).
- `apps/bxsh/src/x12a_std.blood`: helpers (Unicode scalar/trim/split/translate/
  wrap/percent/base32/dump/format_number/parse_int/parse_uint/parse_float exact
  parsers, close_matches, Unicode normalization tables (unidata 13.0.0
  canonical/compat/ccc/composition data), path helpers, `xa_env_val_text`).
- `apps/bxsh/src/checker.blood`: `Result.context -> Result` (same type),
  `Set/Stream` typing (`Stream.push -> Unit`, `List.to_queue`).
- `apps/bxsh/src/lower.blood`: block-scoped defers, loop marks,
  `last_block_defers` + `emit_defer_list` for `try`/`retry` error path.
- `apps/bxsh/src/value.blood`: `Store.new_variant_ctx` (variant carries error
  context text in the unused string slot for structured `Result.context`).
- `apps/bxsh/tests/runtime_methods_tests.blood` (new, 3 tests): pure
  string/number/bytes/unicode tables, fs/path/fsroot/queue/status/context
  roundtrips, and fail-closed negative controls (`stream-push` drained/canceled,
  `bytes-dump`, `text-wrap`, `path-extension`, `integer-bitset`,
  `unsupported method strings`).
- `receipts/runtime-methods/`: this file, `verify-s1.json`,
  `verify-x12a.json`, `verify-argv.json`, `probes.txt`, `probes/probes.xsh`.

## Reference evidence

- `probes/probes.xsh` (70 output lines across split/translate/wrap/delete/
  squeeze/trim/ord/upper/lower/close_matches/format/rounds/math/format_number/
  parse_float/parse_int/parse_uint/percent/base32/nfc/nfd/nfkc/nfkd/hangul/
  ordering/remove_combining/byte_slice/bytes.dump/set/queue/mapset/path parent/
  normalize/components/with_ext/Result.context/status/files write_lines,
  read_prefix, write_new EEXIST 17, exists, touch, symlink, dangling, rename,
  hardlink, unlink, remove_dir, path-resolve) is byte-identical between
  `<MAIN>/.work/ref/xsh` and the candidate `xsh` (`probes.txt`).
- Key probes: `split_str=a|b,c`, `split_bytes=4 1`, `wrap=hello|world;a|b|c`,
  `ord=65 233 true true`, `upper=CAFÉ|café|straße`,
  `close=apple|ape`, `fmt=0.12|0.38|2|4|-0.0|3.0`,
  `rounds=3 4 4 3 -3`, `math=4 8 3.5 0 0`,
  `fmtnum=12.38|12.4|1.2e+01|-12|FF`, `parse_float=3.142|1000`,
  `parse_ok=42 42 42`, `percent=a b|a+b|%q1%A%`, `base32=true true`,
  `nfkc=é Å fi 1⁄2 1 XII`, `hangul=true true`, `order=true`,
  `rmcomb=Creme Brulee — DZ हिनदी`,
  `rmcomb2=uber straße`, `dump=00000000  68 65 ...`,
  `sets=2 1 3`, `queue=a|b|c`, `mappersist=3 2 1`,
  `path=a a / a/b b .`, `comps=/|usr|lib|;0;.|a|`,
  `withext=dir/file.txt dir/file .foo.txt dir.txt`,
  `ctxmsg=invalid integer \`nope\` (using: here)`,
  `ctxvariant=outer (stage: preparation)`, `ctxnested=m (a: b) (c)`,
  `usage_ok=true`, `write_new_errno=17`, `link_exists=true true`,
  `dangling_exists=false false`, `resolve_lenient=.../absent/leaf`.
- `reference xsh` checked `dangling.exists()` is `false` by default (follows
  symlinks by default) and `exists(follow_symlinks: false)` is `true`; the
  implementation and tests match.
- `parse_uint`/`parse_int_decimal`/`parse_uint_positive` error kinds match the
  reference (`parse-int`, `parse-uint`, `parse-uint-positive`) and message
  formats; `parse_float` uses `parse-float` with `expected number` for an
  all-underscore/blank input.
- Unicode normalization uses Unicode 13.0.0 data (matching the reference
  table; `<WT>/.work/tmp` generator is disposable).

## Gates

(TBD: updated after final merged main gate run)

## Targeted strict-v2 affected-file sweep (before / after)

Scope: the 118 files carrying `unsupported method` rows in
`<MAIN>/.work/frontier/main-54b-run-a/frontier.tsv` (2,743 reference tests).
Command: `<MAIN>/scripts/frontier.py run --candidate <out>/xsht --candidate-xsh
<out>/xsh --source <MAIN>/.work/xsh-ref --reference-dir <WT>/apps/bxsh/compat/
reference/native --baseline <MAIN>/apps/bxsh/compat/frontier/baseline.json
--timeout 30 --jobs 8 --memory-mb 1024 --file <each of 118 files>`.

| Metric | Before (base a2b52ab7) | After (merged tree) |
| --- | ---: | ---: |
| elapsed_seconds | 807.955 | 1290.25 |
| reference | 2,743 | 2,743 |
| matched | 793 (passed 707, skipped 86) | **1,158** (passed 1,055, skipped 103) |
| differ | 1,921 | 1,556 |
| refused | 29 | 29 |
| timeouts_excluded | 32 | 58 |
| `unsupported method` rows (detail mentions) | 604 | **56** |
| protected in scope / matched | 779 / 772 | 779 / 761 |
| row flips | — | **378 differ→match** (302 directly from unsupported-method families), 13 match→differ (12 load timeouts + 1 pre-existing main `core-cases` store-not-clean) |

| Method family (`unsupported method NAME`) | Before | After |
| --- | ---: | ---: |
| `split` | 119 | 0 |
| `close` | 83 | 1 (fsroot child close after parent close, separate fsroot dispatch) |
| `translate` | 68 | 0 |
| `dump` | 65 | 0 |
| `touch` | 45 | 0 |
| `remove_dir` | 30 | 0 |
| `to_set` | 27 | 0 |
| `floor` | 16 | 0 |
| `parse_float` | 14 | 0 |
| `sqrt` | 14 | 0 |
| `to_queue` | 12 | 0 |
| `components` | 8 | 0 |
| `write_lines` | 7 | 0 |
| `read_prefix` | 7 | 0 |
| `close_matches` | 7 | 0 |
| `delete` | 6 | 0 |
| `format` | 6 | 0 |
| `normalize` | 5 | 0 |
| `unlink` | 5 | 0 |
| `with_ext` | 5 | 0 |
| `round` / `abs` / `ln` / `pow` / `atan2` | 4 / 4 / 4 / 2 / 1 | 0 |
| `hardlink` / `wrap` / `cancel` / `format_number` / `nfc` / `ord` / `set` / `context` / `first` / `nfd` / `nfkd` / `parent` / `percent_decode` / `base32_decode` | 1–3 each | 0 |
| `exists` | 5 | 5 (dev `performance` fixtures calling FsRoot methods; separate dispatch) |
| `upper` | 3 | 3 (negative checker cases in nested scripts where checker should reject) |
| `byte_len` | 2 | 2 (not a reference method on that receiver) |
| `name` / `bit_and` / `display` | 1 each | 1 each (unrelated nested script diagnostics) |
| **total** | **604** | **56** |

## Protected baseline (5,355 ids) gate

(TBD: updated after final merged main gate run)

## Negative controls

- `runtime_methods_queue_errors_are_fail_closed` (in `bxsh` test run): push to a
  drained queue traps `stream-push` / `already drained`; push to a canceled
  queue traps `stream-canceled`; push to a non-queue stream traps `stream-push`;
  invalid `dump` format traps `bytes-dump`; `wrap(0)` traps `text-wrap`;
  `with_ext("x/y")` traps `path-extension`; `bit_and(-1)` traps
  `integer-bitset`; `b"abc".strings()` still fails closed
  `EVAL_UNSUPPORTED: unsupported method strings`.
- `runtime_methods_path_fs_queue_state_and_cancel` asserts `test.error_kind`
  for `fs-read`, `fs-write`, `fs-rename`, `fs-remove-dir`, `fs-touch`,
  `path-resolve`, `map-missing`, `parse-int`, `status-kind`, `status-usage`.
- Reference negative probes: `test.error_kind` for `"not-a-number".parse_float`,
  `" "`, `"nope".parse_int`, `"+42".parse_uint`, `"-1".parse_uint`,
  `"0"`/`"+42"`/`"0x2a"`/`"nope"`.parse_uint_positive,
  `"0x10"`/`"+5"`/`" 5 "`/`"05"`/`"nope"`.parse_int_decimal,
  `1.0.format_number("f", precision: -1)`, `"%"`, `"%ff".percent_decode`,
  `"M!".base32_decode`, `report.read_prefix(-1)`, `sg.usage()/exit_code()/
  signal_number()/shell_code()`.

## Gaps / deferred (fail-closed)

- `Bytes.compare(other)` (returns record `{equal, byte, line, left, right}`;
  used by `core/comm.xsh`, 42 rows in `test-bb-comm.xsh`) is not implemented
  in this lane; it emits `unsupported method compare` (bytes compare is outside
  the selected families; still fail-closed).
- `FsRoot` methods used by newer dev/performance fixtures (`exists`/`name` on
  root paths, child root `close` after parent close) are handled by the
  separate `fsroot_call` dispatch, not this lane; rows stay fail-closed.
- Checker diagnostics for some negative cases (`flag.upper()` on Bool,
  `level.upper()` on enum, `null.upper()`, module `bit_and` misuse) are
  checker gaps exposed as nested messages; not runtime methods.
- Pre-existing main regressions reproduced on `origin/main` `e4d5dab1`
  binaries (same 37 files, `--timeout 120`, 32 regressed): `check.pure-effect`
  in `core/tests/test-kill.xsh` (5), `check.effect-violation` in
  `dev/tests/test-performance-*.xsh` (19), `core/tests/test-uu-stdbuf.xsh`
  (1), `dev/tests/test-ci-changes.xsh` push timeout (1),
  `dev/tests/test-core-cases.xsh` store-not-clean (2),
  `showcase/tests/test-px.xsh` (1), `tests/xsh/run-accept-stream-capture.xsh`
  (2), `tests/xsh/run-accept.xsh` `lower.unsupported NK_RUN` (1). These are
  tracked by the captain's `regress-fix-*` lanes.
- Host-load timeouts: under host load average 60–120, several `uu` applet rows
  hit the 30 s watchdog; they were rechecked at `--timeout 120` (see protected
  section).
- Linux/musl/ELF qualification is not claimed.
