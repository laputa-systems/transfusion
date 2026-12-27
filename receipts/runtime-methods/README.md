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
| Merged main | `e4d5dab1` (`d76d72c5`), `f8e58677` (`0fb76873`), `5689b98e` (`5d8a3f52`), `2d045c15` (`521598fa`), `7ffd9794` (`f8586f27`), `d56c20a0` (`6d00e205`), `d74c7f52` (`ccc413f7`, includes `regress-fix-checks` and `regress-fix-runtime`), `d328521b` (`839dbb3f`, callables; lane reconciliation `756a5ce7`), `7570a866` (`554cc69d`, runtime-std-3 + 5,992 ratchet `722f492c`) |
| Compiler identity | `5e9418e7aad93f581ccfa2e62e9f1ac3c62b936e1dc39af84679fa0d7eeedb1c` (`dev-store HIT`) |
| Shared dev-store entry | `<CACHE>/devbuild/entries/5e9418e7aad93f581ccfa2e62e9f1ac3c62b936e1dc39af84679fa0d7eeedb1c` |
| `stage4` SHA-256 | `c3ee21e946aedfb12469d5bb210bc942593ff98e915c6a04df65faba6e66e348` |
| `manifest.tsv` SHA-256 | `7236e6d11d820ddc56d0ebd86547eae91bc05d21c0ad98357b74f7904e019274` |
| Final candidate binaries (merged tree `7570a866` + lane `f7b1f47d`, build34) | `xsh` 3,948,992 B, SHA-256 `edf21217ab45cd57b34638cf80f86f91609f1790036f90d527aea69779b2b19f`; `xsht` 4,610,897 B, SHA-256 `c998f7fc5a29eba28e03f5652d15e7b82a1fddeafdc60842f97becbe3ed5fd11` |
| Host | Darwin 27.3.0 arm64 (macOS 27.3, build 26C62) |
| Frontier baseline | `<MAIN>/apps/bxsh/compat/frontier/baseline.json` (strict-v2, **5,992** protected ids, SHA-256 `dbd405f7a6e79d4997cdaf770bdfde7a9058b774e4c5e1fe57fb91dfe672e09c`) |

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
  catch path too). Stream producers keep a cancel-cleanup dispatch at
  `fn_stream_off`: each `yield` records the active defer list in a
  `stream_cancel_slot` selector, and stream cancellation resumes into a
  per-yield LIFO cleanup that runs the defers active at the suspension point
  (block-scoped `inner` then enclosing `outer`) before returning.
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
  `last_block_defers` + `emit_defer_list` for `try`/`retry` error path,
  stream producer cancel dispatch (`stream_cancel_slot`/`stream_cancel_nodes`/
  `stream_cancel_marks`, `emit_stream_exit`, per-yield selector set/reset).
- `apps/bxsh/src/value.blood`: `Store.new_variant_ctx` (variant carries error
  context text in the unused string slot for structured `Result.context`).
- `apps/bxsh/tests/runtime_methods_tests.blood` (new, 3 tests): pure
  string/number/bytes/unicode tables, fs/path/fsroot/queue/status/context
  roundtrips, and fail-closed negative controls (`stream-push` drained/canceled,
  `bytes-dump`, `text-wrap`, `path-extension`, `integer-bitset`,
  `unsupported method strings`).
- `receipts/runtime-methods/`: this file, `verify-s1.json`,
  `verify-x12a.json`, `verify-argv.json`, `probes.txt`, `probes/probes.xsh`,
  `protected-gate.json`, `recheck-180.json`.

## Fixes (gates found, lane scope)

- `Str.words`/`Str.count_words`/`text.fields` split on Unicode whitespace
  (`x12a_unicode_ws_parts` using `char::is_whitespace` scalar set), matching
  reference; this also fixed `core/tests/test-gnu-wc.xsh::test_gnu_wc_wc_nbsp_log`
  once `LC_ALL` bytes reach the applet (same upstreamed fix `cd6e591f`).
- `Path.parent()` keeps a leading `/` without doubling it (`p"/a" -> p"/"`,
  `p"/a/b" -> p"/a"`), fixing `core/tests/test-bb-dirname.xsh`.
- Block-scoped `defer`: defers registered inside a block run at that block's
  end, `continue`/`break` emit them before jumping, function-body defers stay
  at the function end, and `try`/`retry` bodies emit their defers on the error
  catch path (fixes
  `tests/xsh/assert.xsh::test_assert_message_failure_takes_precedence_and_runs_cleanup`).
- Stream producer cancel cleanup: a suspended producer cancelled while inside a
  block with a `defer` now runs the block-scoped defers active at the yield
  point. The lowering records the active defer list per `yield` in a
  `stream_cancel_slot` selector; `fn_stream_off` (the runtime cancel target)
  dispatches to a per-yield LIFO cleanup before returning, and the selector is
  reset after a normal resume. Fixes
  `tests/xsh/defer-blocks.xsh::test_defer_blocks_unwind_started_stream_on_early_consumer_exit`
  and
  `tests/xsh/lexical-blocks.xsh::test_bare_blocks_preserve_stream_cancellation_cleanup`
  (and keeps the reference full-consumption ordering `gen:1 got:1 inner:1 gen:2
  got:2 inner:2 outer done`).
- Merge reconciliation with callables (`d328521b`) and runtime-std-3
  (`7570a866`): `Lower` keeps both the atom/`break_vals` cleanup fields and the
  block-scoped defer marks (`defer_loop_marks`, `fn_body_node`,
  `defer_hold_node`, `last_block_defers`, `stream_cancel_*`) with all fields in
  the `Lower` literal; `continue`/`break` run defer cleanup then atom cleanup.
  Removed shadowing `rename`/`context`/`temp_sibling` stubs that main now
  provides (commit `756a5ce7`).
- `Path.exists(follow_symlinks=true)` by default (reference), routed through
  the active `std.sys.Fs` provider so `MemFs` fixtures work.
- `Path.resolve_lenient()` resolves relative paths against cwd before walking
  parents (reference `std::fs::canonicalize`), fixing relative absent paths.
- `unix.exec_env`/`Process.command_argv` decode `Bytes` env values into text
  (previously empty), so `TZ`/`LC_ALL` bytes reach child applets.
- `parse_int`/`parse_int_decimal`/`parse_uint`/`parse_uint_positive`/
  `parse_float` use reference-error kinds and exact parser messages;
  `Result.context`, status error kinds (`status-kind`, `status-usage`), and
  `time.measure` rusage fields match reference probes.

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

## Gates (final merged tree `7570a866` + lane `f7b1f47d`, build34)

- Build (`sh scripts/bootstrap-chain.sh dev-apps-build` with shared
  `XDG_CACHE_HOME=<MAIN>/.work/cache`, isolated `HOME`/`TMPDIR`,
  `BLOOD_COLOR=never`): `dev-store HIT 5e9418e7…`, `bxsh.main` and
  `bxsht.main` `rc=0`, `diagnostics: []`; built `xsh` 3,948,992 B SHA-256
  `edf21217ab45cd57b34638cf80f86f91609f1790036f90d527aea69779b2b19f`,
  `xsht` 4,610,897 B SHA-256
  `c998f7fc5a29eba28e03f5652d15e7b82a1fddeafdc60842f97becbe3ed5fd11`.
  (`chain: note failed: bootstrap-macho.sh` appears in the chain log when the
  note step runs without `XDG_CACHE_HOME`; the binaries build cleanly and the
  note step is non-fatal.)
- `stage4 --json check` (fresh DB `db-check-33`, staged workspace, `BLOOD_OBJ_CACHE=0`):
  `ok: true`, 0 diagnostics.
- `stage4 --json test bxsh` (fresh DB `db-test-33`, `BLOOD_OBJ_CACHE=0`,
  `BLOOD_NO_VERDICT_CACHE=1`): picked **348**, executed 348, cached 0, passed
  **348**, failed 0, skipped 0, refused 0, omitted 0, `ok: true`, exit_code 0.
- S1 oracle (`scripts/oracle.py verify --sanitize-receipts`): `pass: true`,
  verdicts `{"match": 7}`, problems `[]`, warnings `[]`
  (`verify-s1.json`; one host-load `candidate-setup-error` retry).
- x12a oracle (`apps/bxsh/parity/x12a-selection.tsv`): `pass: true`, verdicts
  `{"match": 2}`, problems `[]` (`verify-x12a.json`; one `invalid-reference`
  retry).
- x10cli argv oracle (`apps/bxsh/parity/x10cli-argv-selection.tsv`): `pass:
  true`, verdicts `{"match": 12}`, problems `[]` (`verify-argv.json`; retried
  for host-load `invalid-reference`/candidate setup flakes).
- Consolidated probe `probes/probes.xsh` (70 lines): identical to
  `<MAIN>/.work/ref/xsh` on the final binaries after path normalization
  (`probes.txt`).
- Targeted `defer-blocks`/`lexical-blocks` spot check: 35 tests, matched 13
  (both previous stream-cancel regressions pass; up from 10 matched on main).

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

## Protected baseline (5,992 ids) gate (final merged tree)

Command (captain landing gate, main checkout `scripts/frontier.py`):

```sh
python3 <MAIN>/scripts/frontier.py run --candidate <WT>/.work/chain/out/xsht \
  --candidate-xsh <WT>/.work/chain/out/xsh --source <MAIN>/.work/xsh-ref \
  --reference-dir <WT>/apps/bxsh/compat/reference/native \
  --protected-baseline <MAIN>/apps/bxsh/compat/frontier/baseline.json \
  --timeout 30 --jobs 8 --memory-mb 1024 --out-dir <WT>/.work/frontier/protected-gate
```

Result (`protected-gate.json`, host load average ~85):

- `elapsed_seconds`: 415.06
- `counts`: reference **5,992**, matched **5,982** (passed 4,902, skipped
  1,078, matched failed 2), differ 10, refused 0, timeouts_excluded 8,
  unmatched 10
- `protected`: count **5,992**, in_scope **5,992**, matched **5,982**,
  out_of_scope 0, `problems: []`
- `regressed` at `--timeout 30`: **10**, all infrastructure/load rows — 8
  `timeout/candidate` watchdog expiries (`test_gnu_rm_hash_log`,
  `test_syslog-limit…counters_sum…`, `test_ci_changes…newest_publication…`,
  `test_process_stream_is_stopped_before_its_scope_defers`,
  `test_exact_ids_file…`, `test_within_closes_its_deadline…`,
  `test_within_reaches_parallel_stages…`,
  `test_within_timeout_is_not_captured_by_try`), 1 `error/unknown`
  (`test_ci_changes…a_push_onto_a_passing_tip…`), 1 `error/memory-limit`
  (`test_tee_streams_multiple_chunks_without_reopening_outputs`). Zero behavior
  mismatches.
- Recheck of those 7 files at `--timeout 180 --jobs 4 --memory-mb 2048`
  (`recheck-180.json`, 439.44 s): protected in_scope 92, matched **92**,
  `regressed: []`; all 10 previously unmatched ids matched (`passed`/`passed`).
- Accounting: 5,982 matched at 30 s + 10 rechecked matched at 180 s =
  **5,992/5,992 protected ids matched**; none claimed as matched from the 30 s
  timeout rows.

Earlier triage gates during the lane (recorded for the audit trail):
- `e4d5dab1` + lane (build20, before merging `regress-fix-checks`/`runtime`):
  3,718.1 s, matched 5,284/5,355, 71 regressed; 31 reproduced on unmodified
  `origin/main` binaries (`test-kill` check.pure-effect x5,
  `test-performance-*` check.effect-violation x19, `uu-stdbuf`, `ci-changes`,
  `core-cases` x2, `px`, `run-accept-stream-capture` x2, `run-accept`
  lower.unsupported), 8 fixed in-lane (`bb-dirname`, `uu-touch`, `assert`
  cleanup, syslog-limit, codegen, inference-measurement,
  performance-abstraction, tokei-scenario), 32 load timeouts.
- `7ffd9794` + lane (build26, after `regress-fix-checks`): 575.3 s, matched
  5,332/5,355, 23 regressed = 18 timeouts + 5 failures (3 reproduced on main
  binaries + gnu-wc NBSP from `count_words`/`words` Unicode whitespace gap,
  fixed in-lane and upstreamed in `cd6e591f`; run-accept-stream flake matched
  at 120 s).
- `d56c20a0` + lane (build28, before `regress-fix-runtime`): 678.4 s, matched
  5,336/5,355, 19 regressed = 16 load/infra rows (all matched at 120 s) +
  3 pre-existing main failures (`uu-stdbuf`, `core-cases` x2) fixed by
  `regress-fix-runtime`.
- `d74c7f52` + lane (build29, 5,355 ids): 954.1 s, matched 5,326; 29 infra
  rows rechecked at 120 s/240 s (26 + 3) and all matched (`regressed: []` on
  recheck).
- `7570a866` + lane build32 (before the stream-cancel defer dispatch), 5,992
  ids: 293.6 s (warm verdict cache), 5,983 matched, 9 regressed — 7 infra
  (rechecked) and 2 stream-cancel defer regressions fixed by `f7b1f47d`.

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
- Main pre-existing regressions encountered during the merge (`e4d5dab1` /
  `7ffd9794` mains) were reproduced on unmodified main binaries and fixed by
  `lane/regress-fix-checks` and `lane/regress-fix-runtime` (merged into main
  before the final gate); the final tree has no behavior regressions.
- Host-load timeouts: under host load average 70–150, several `uu`/`ci`/`within`
  rows hit the 30 s watchdog; the 10 unmatched rows from the final 5,992-id
  gate were rechecked at `--timeout 180` and matched (see protected section).
- Linux/musl/ELF qualification is not claimed.
