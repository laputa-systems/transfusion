# P1 bytes-native lane — native Blood byte containers for XSH `Bytes`

Scope: **macOS arm64 only** (`aarch64-apple-darwin`), dev build on the campaign host.
Production XSH is unchanged; reference authority is pinned Rust XSH at
`6aa5a740ab1fb218bad6ec161c96edbfda9d99c8` in `<MAIN>/.work/xsh-ref` with probes
from `<MAIN>/.work/ref/{xsh,xsht}`. No BPOZ source or harness was copied.

## Inputs / branch

| Input | Value |
| --- | --- |
| Base | `origin/main` `052413b32291f3335650ed22838dbfd2af6a60ea` |
| Merged main | `origin/main` `7efd6b0e31444e2635c27cc2f0ca012f80eacc06` (strict-v2 frontier judge `9fe23a7f` + std-module-more `9120e463`) |
| Branch | `lane/bytes-native` |
| Dev-store entry | identity `5e9418e7aad93f581ccfa2e62e9f1ac3c62b936e1dc39af84679fa0d7eeedb1c` (HIT) |
| stage4 sha256 | `c3ee21e946aedfb12469d5bb210bc942593ff98e915c6a04df65faba6e66e348` |
| std-store manifest sha256 | `345972e6124c3c35dcfa9df5095890a7af920673349419a5362148a933efc83d` |
| Host | macOS arm64 (Darwin), shared offline cache |

Commands ran from `<WT>` with the shared offline cache:

```sh
export XDG_CACHE_HOME=<CACHE>
export TRANSFUSION_CACHE="$XDG_CACHE_HOME"
export HOME="$PWD/.work/home" TMPDIR="$PWD/.work/tmp" BLOOD_COLOR=never
```

`TRANSFUSION_CACHE` keeps the worktree lane on the shared Buildlib cache:
`scripts/bootstrap-chain.sh` otherwise rewrites `XDG_CACHE_HOME` to the
worktree's `.work/cache`, which lacks the cached Buildlib runtime used by the
`bootstrap-macho.sh` note step. With `TRANSFUSION_CACHE` set, `dev-apps-build`
completes with `bootstrap-macho` ok and `dev-store post-build-verify OK`.

## Merge of `origin/main` `7efd6b0e`

Main moved after the lane base; merged before pushing. One conflict in
`apps/bxsh/src/evaluator.blood` (`fs.read_text`/`fs.read_bytes` and
`Path.read_bytes`): kept main's host error reporting/facets (`x12a_io_err_message`,
`xa_io_errno`, `host_result_err`) and the lane's raw `std.sys.Fs.read_os` byte
reads; `fs.read_bytes` and `Path.read_bytes` now return `xa_ok_bytes_vec` with
kind `fs-read` instead of a text read. Main's new bytes-returning surfaces were
migrated onto the native container: `fsroot.read_bytes`/`read_result`/
`read_regular` read raw bytes via `read_os` (raw `ff00`/`ff0041` matches reference
probes); `Str.base64_decode` decodes into `Vec<u8>` (`XaBytesDec.bytes`) instead
of UTF-8 scalar encoding; `tui.read_secret` reads queued stdin bytes and decodes
lossily through `std.sys.decode_utf8_lossy` (reference `from_utf8_lossy`). All
other main additions auto-merged; duplicate-definition scan and stage4 check
passed on the merged tree.

## Native byte container design

- `apps/bxsh/src/core.blood`: `Program.byte_blobs: Vec<u8>` is a program-level
  raw literal arena with `Program.add_bytes(Vec<u8>) -> offset` and
  `Program.byte_slice_copy(offset, len) -> Vec<u8>`.
- `apps/bxsh/src/value.blood`: `Store.bytes: Vec<Vec<u8>>` holds `VK_BYTES`
  payloads per value slot, parallel to `strs`/`ints`; slot reuse replaces the
  row and destroying a `VK_BYTES` slot releases its buffer. New accessors:
  `new_bytes` (UTF-8 `str` bytes copy at explicit text->bytes boundary),
  `new_bytes_slice`, `new_bytes_vec`, `byte_len`, `byte_view`, `byte_owned`,
  `byte_at`. `VK_BYTES` never reads `Store.strs`.
- `apps/bxsh/src/lexer.blood`: `decode_bytes_escapes` decodes raw bytes for
  `\n \r \t \0 \\ \" \xHH` with no UTF-8 validation; `\u` reports
  `lex.invalid-bytes-escape` (`unicode escapes are not valid in bytes literals`),
  other/malformed escapes report `lex.invalid-escape`. `TK_BYTES` carries
  `tok_text = blob offset`, `tok_i = byte length`.
- `apps/bxsh/src/parser.blood`: `NK_BYTES` carries `ast_a = offset`,
  `ast_b = byte length`; bytes literal patterns (`PK_LIT`, `ast_c = 1`) carry
  `ast_b = offset`, `ast_d = length`.
- `apps/bxsh/src/ir.blood` + `lower.blood`: `OP_CONST_BYTES` uses `ir_a =
  blob offset`, `ir_b = byte length`; verifier bounds-checks both against
  `Program.byte_blobs` instead of the UTF-8 string pool. Pattern literals emit
  `OP_CONST_BYTES` with byte equality.
- `apps/bxsh/src/checker.blood`: print literal `b"..."` sets `Bytes` type so
  lowering displays it through `Machine.display_value`; bytes patterns type-check
  on `ast_c == 1` instead of a zero string id.
- `apps/bxsh/src/evaluator.blood` and `x12a_std.blood`: byte consumers use raw
  byte views/owned buffers:
  - methods: `len`/`byte_len`, `byte_at`, slices (`x[a..b]`), `hex`, `base64`,
    `base32`, `md5`/`sha1`/`sha256`/`sha512`, `utf8` (UTF-8 validated,
    reference message `byte data is not valid UTF-8 at byte N`), `lines`,
    `find`, `starts_with`/`ends_with`, `is_empty`, `concat`, `from_text`,
    `from_ints`, `zero`, `pack_le/be`, `unpack_le/be`, `squeeze`,
    `repeat_prefix_count`, `human`, `bytes.chunks`; `bytes` matching, equality
    and ordering compare raw bytes; `print b"..."` renders reference debug
    `b"..."` with `\n \r \t \\ \" \xHH` escapes.
  - I/O: `Path.read_bytes`/`fs.read_bytes` read raw bytes via
    `std.sys.Fs.read_os`; `Path.write`/`write_atomic`/`fs.write` write raw byte
    payloads through `host_fs_write_bytes`; `io.stdin_bytes`/`stdin_read`,
    `io.write_stdout_bytes`/`write_stderr_bytes` use raw bytes; process
    `command_argv` stdin bytes and `run.capture --bytes` capture raw child
    stdout/stderr via `std.sys.run_bytes` (`CapturedProc.stdout/stderr:
    Vec<u8>`, nested test stdin `Vec<u8>`, `Machine.stdin_data: Vec<u8>`);
    `test.temp_file(contents: Bytes)` writes raw bytes; `unix.read_fd`/
    `write_fd` use raw bytes.
  - codecs/hash: `hash.*` and `crc32` hash raw bytes (and raw file bytes for
    path digests); `codec.decode` requires `Str`; `codec.encode("json", ...)`
    rejects `Bytes` (and nested bytes) with reference message
    `Bytes is not JSON-compatible; convert Path, Bytes, Status, Result, and
    errors explicitly`; evaluator JSON encoder returns unsupported for bytes.
- `apps/bxsh/src/x12a_proc.blood`: `CapturedProc` raw stdout/stderr payloads.

### Escape workarounds removed

- `lexer.blood` `decode_bytes_escapes` `\n`-only decoding and raw-text fallback
  (previously `b"\xff\x00\n\xfe"` stayed literal source bytes `5c78…`, length
  14); replaced by full raw byte decoding and native arena.
- `evaluator.blood` byte operations no longer round-trip through `str`
  (`xa_push_text_byte` encoding bytes >= 128 as UTF-8 scalars,
  `xa_ok_str_as_bytes`, `x12a_list_of_bytes(Vec<str>)`,
  `x12a_bytes_slice(str)`); dead helpers removed.
- `value.blood` `VK_BYTES` payload no longer lives in `Store.strs` via UTF-8
  `str`; `new_bytes` converts UTF-8 text to bytes only at explicit text->bytes
  boundaries.

## Files changed

- `apps/bxsh/src/{core,value,lexer,parser,checker,lower,ir,evaluator,x12a_std,x12a_proc,main}.blood`
- `apps/bxsh/tests/bytes_native_tests.blood` (8 new seeded tests)
- `receipts/bytes-native/README.md`

## Reference evidence

Probes against `<MAIN>/.work/ref/xsh` and baseline main candidate (`out/xsh`
from before this lane) with the same `.xsh` probe files:

| Probe | Baseline main candidate | Reference XSH | After (this lane) |
| --- | --- | --- | --- |
| `let x = b"\xff\x00\n\xfe"; x.hex(); x.len()` | `5c7866665c7830305c6e5c786665` / 14 (raw fallback workaround) | `ff000afe` / 4 | `ff000afe` / 4 |
| byte ops: `byte_at(0)==255`, starts/ends, find, slice, `in`, lines, squeeze | assertion failed `a.byte_at(0) == 255` | `ops-ok` | `ops-ok` (tested in `bytes_native_tests.blood`) |
| `b"\q"` | accepted silently (no lex diagnostic) | `lex.invalid-escape` | `lex.invalid-escape` |
| `b"\u{41}"` | accepted silently | `lex.invalid-bytes-escape` (`bytes literals use byte escapes only`) | `lex.invalid-bytes-escape` |
| `print b"\xff\x00A\n\""` / `print b""` | `b"..."` string reconstruction | `b"\xff\x00A\n\""` / `b""` | same debug format (display test) |
| `b"\xffA".utf8()` error | n/a (lossy/str-backed) | `byte data is not valid UTF-8 at byte 0` | same message |
| `codec.encode("json", b"\xff")` | encoded as empty/text | `CodecError.UnsupportedValue`: `Bytes is not JSON-compatible; convert Path, Bytes, Status, Result, and errors explicitly` | same message (test) |
| `Path.parse_bytes(b"\xff")?.bytes().hex()` | lossy str path | `ff` (raw path bytes) | `ff` (raw path bytes, tested) |
| `b"raw\xffarg"` OS argv to `proc main(...argv: List[Bytes])` | rejected / lossy | `raw\xffarg\0` exact | exact raw bytes (direct probe + `bytes_native_raw_path_and_argv`) |
| `b"dir/bad\xffname" as Path` bytes/display/ends_with | literal source text | raw `6469722f626164ff6e616d65`, display `dir/bad\u{fffd}name`, affix true | same (protected row restored) |

## Tests

`apps/bxsh/tests/bytes_native_tests.blood` adds 7 seeded tests:

1. `bytes_native_literal_roundtrips_lexer_constants_ir_and_eval`: inspects
   `TK_BYTES` blob offset/length, `NK_BYTES` offsets, `OP_CONST_BYTES`
   offset/length, and evaluates non-UTF-8 literal round-trip assertions
   (`b"\xff\x00\xfe"`) across bytes methods, slicing, membership, `bytes.*`,
   `hash.*`, lines, chunks.
2. `bytes_native_debug_display_matches_reference`: `print` of raw non-UTF-8
   literal and empty literal matches reference debug escapes.
3. `bytes_native_negative_controls_fail_closed`: invalid escapes/unicode
   escapes rejected; `Bytes` is not `Str`; `b"\xff" as Str` traps; invalid UTF-8
   `.utf8()` Err message; `Path.parse_bytes(b"\xff")` Err; `bytes.from_text(Bytes)`
   runtime trap; `codec.encode` JSON bytes Err; `codec.decode` rejects Bytes.
4. `bytes_native_fs_write_read_roundtrip`: raw `Path.write`/`read_bytes`/
   `write_atomic` with `ff00fe`/`8000`, text write/read still works.
5. `bytes_native_process_stdin_stdout_bytes`: `run.capture --bytes` raw stdout
   `ff0041`; `process.command_argv(..., stdin: b"\xff\x00\xfe", stdout: path)` +
   `process.run` writes raw `ff00fe`.
6. `bytes_native_io_stdout_stderr_bytes`: `io.write_stdout_bytes`/
   `write_stderr_bytes` preserve raw bytes in `Stdio.Capture.stdout_bytes`/
   `stderr_bytes`.
7. `bytes_native_stdin_bytes_and_utf8_boundary`: `io.stdin_bytes` raw `ff00`;
   `io.stdin_text` invalid UTF-8 returns Rust-compatible error message.
8. `bytes_native_raw_path_and_argv`: raw non-UTF-8 `Bytes as Path` keeps native
   bytes (`bytes()`, lossy `display()`, `starts_with`/`ends_with`),
   `Path.parse_bytes(b"raw\xff name")` returns a raw path, and
   `process.command_argv`/`process.run` pass a raw `Path` argv word to
   `/bin/echo` (`raw\xffarg\n`).

Existing bytes tests (`frontier_std_module_members_tests.blood`,
`test_expect_parity_tests.blood`, `frontier_unix_path_tests.blood`,
`frontier_eval_tests.blood`, `frontier_type_mismatch_tests.blood`,
`frontier_spawn_wait_tests.blood`) remain in the suite. On the base
`052413b3` tree the suite was 228 main + 7 lane = 235 picked/executed/passed
(0 failed); on the merged `7efd6b0e` tree it is 231 main (incl. main's 3
std-module-more tests) + 8 lane = 239 picked/executed/passed (0 failed).

## Gates (merged `7efd6b0e` tree)

- Build: `sh scripts/bootstrap-chain.sh dev-apps-build` with the shared cache
  (`XDG_CACHE_HOME=<CACHE> TRANSFUSION_CACHE=<CACHE>`) -> `dev-store HIT`
  identity `5e9418e7aad93f581ccfa2e62e9f1ac3c62b936e1dc39af84679fa0d7eeedb1c`,
  `bxsh.main` `ok: true` (41 s) and `bxsht.main` `ok: true` (42 s),
  `bootstrap-macho` ok, `dev-store post-build-verify OK`, total 127 s.
  Artifacts: `xsh` 2,773,888 B sha256
  `873ac93b656ba99cb3115f3bd84f6a1fdf40bf229f14b005f557ffeda96fd234`; `xsht`
  3,204,113 B sha256
  `a381b3d8f9558bb7938c767b6598e5ee47605994291c8f26b1931ebfacc2706f`.
- Stage4 check (fresh DB `.work/chain/db-check-bytes2`): `ok: true`, 0
  diagnostics, packages `bxsh,bxsht,bytes,collections,formats,fsroot,hash,numeric,proc,time,unicode`.
- Stage4 test bxsh (fresh DB `.work/chain/db-test-final-bytes`, uncached):
  picked 239, executed 239, cached 0, passed 239, failed 0, skipped 0, refused 0.
- S1 oracle (`scripts/oracle.py verify --sanitize-receipts`,
  `apps/bxsh/parity/selection.tsv`, reference record
  `apps/bxsh/compat/reference/reference-set.json`): `pass: true`, problems `[]`,
  7/7 `match` (`verify-s1.json`; clean attempt 1 on the final binaries).
- x12a oracle (`x12a-selection.tsv`, `receipts/TRF-23/reference-set.json`):
  `pass: true`, problems `[]`, 2/2 `match` (`verify-x12a.json`, clean attempt 1).
- x10cli argv oracle (`x10cli-argv-selection.tsv`,
  `receipts/TRF-39/argv-reference-set.json`): `pass: true`, problems `[]`, 12/12
  `match` (`verify-argv.json`, clean attempt 1 on the final binaries).
- Protected strict sweep (strict-v2 `scripts/frontier.py`, 231 baseline files
  from `apps/bxsh/compat/frontier/baseline.json`, `--jobs 4 --timeout 30
  --memory-mb 512 --baseline apps/bxsh/compat/frontier/baseline.json`,
  `out-dir .work/frontier/bytes-native-protected2`): candidate `xsh`
  `873ac93b...` / `xsht` `a381b3d8...`; `protected: count 882, matched 882,
  regressed []`, `problems: []`, judge `strict-v2`; scope totals: reference
  2561, matched 1058 (all `passed`), refused 0, differ 1503, timeouts_excluded 5.
  (An earlier sweep before the raw-Path support matched 880/882 with the two
  raw-bytes rows regressed; the two-file recheck and final sweep match them.)

## Standards

`standards select --base 052413b3` selected `error-model`,
`executable-contracts`, `lifecycle-concurrency`, `os-boundaries`, `python`,
`typed-values`. Reviewed against the diff: executable contracts are the seeded
`bytes_native_tests.blood` cases plus the oracle/frontier gates; error-model
uses existing host error/result kinds and fails closed for unsupported raw
process options; lifecycle-concurrency's raw `process.run` fallback runs
`std.sys.run_raw_inherit` synchronously (reaped by std, no leaked child) and
fails closed for detach/timeout/stdin-pipe; os-boundaries gives raw paths a
NUL sentinel at UTF-8 boundaries so Fs rejects them, and raw argv uses
`RawCommand`; typed-values has no text-decided control flow outside
compatibility message assertions in tests; `python` covers main's merged
`scripts/frontier.py`, not lane-authored code.

## Gaps / deferred

- `Path` now holds raw bytes for non-UTF-8 payloads in `Store.bytes`
  (`Store.new_path_bytes`/`path_is_raw`/`path_byte_owned`/`raw_path_display`):
  `Bytes as Path`, `Path.parse_bytes`, `Path.bytes`, lossy `Path.display`,
  `starts_with`/`ends_with`, `is_empty` and Path equality use raw bytes.
  The protected rows `test_xsh_byte_main_receives_exact_os_arguments` and
  `test_path_component_queries_keep_native_bytes` regressed initially when raw
  bytes stopped round-tripping through UTF-8 `str` and were restored by this
  support. Filesystem/Path methods that still take UTF-8 text fail closed on
  raw paths (`EVAL_TRAP: Path method requires UTF-8 path text`); raw
  `Path` -> `Str` casts fail closed, and `xa_text_of` returns a NUL sentinel
  so std Fs/module boundaries reject raw paths instead of resolving a lossy
  path. Full native-OsPath fs routing remains open.
- Raw process argv: `process.command_argv` records raw word bytes in the plan
  (`argv_bytes`/`target_bytes`); `process.run` on a plan with non-UTF-8 argv
  bytes runs via `std.sys.RawCommand` + `std.sys.run_raw_inherit` with
  Inherit/File/Null streams (`XAProcPlan.raw_argv`). Raw argv with
  `spawn`/`stream`/detach/timeout/stdin-pipe/custom env stays fail-closed
  (`spawn` error).
- `xsh` accepts non-UTF-8 OS arguments only when the entry has a single spread
  `proc main(...argv: List[Bytes])`; it then forwards raw `std.os.args_bytes()`
  through `eval_program_args_bytes_clock` and `x12a_main_argv_bytes`, and
  `args` reads the raw list. Entry points without a bytes main still reject
  non-UTF-8 args with `xsh: argument N is not valid UTF-8` before effects.
- `fs.read_bytes`/`fs.write` module functions are rejected by the checker API
  inventory as `check.unknown-module-api` (matching reference XSH inventory);
  file byte I/O is exposed through `Path.read_bytes`/`write`/`write_atomic`.
- Nested test-run output capture (`Machine.cap_out/cap_err`) stays `Str`-backed:
  `io.write_*_bytes` in a captured nested run fails closed (`EVAL_TRAP`) if the
  bytes are not valid UTF-8; direct `Stdio.write_*` (tested) and process
  captures are raw.
- `bytes.slice(...)` method is type-resolved by the checker but has no dedicated
  evaluator method dispatch; byte slices are tested via indexing syntax
  (`x[a..b]`), which is lowered via `OP_STR_SLICE` on raw bytes. Existing
  method/API gaps outside the lane remain.
- `Path.bytes_lines`, `bytes.read_at`/`write_at`/`resize`/`copy*` filesystem
  helper APIs and archive/compression byte surfaces are not implemented in this
  lane.
- Linux/musl and ELF surfaces are deferred/unrun (macOS arm64 only).
