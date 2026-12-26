# P1 bytes-native lane — native Blood byte containers for XSH `Bytes`

Scope: **macOS arm64 only** (`aarch64-apple-darwin`), dev build on the campaign host.
Production XSH is unchanged; reference authority is pinned Rust XSH at
`6aa5a740ab1fb218bad6ec161c96edbfda9d99c8` in `<MAIN>/.work/xsh-ref` with probes
from `<MAIN>/.work/ref/{xsh,xsht}`. No BPOZ source or harness was copied.

## Inputs / branch

| Input | Value |
| --- | --- |
| Base | `origin/main` `052413b32291f3335650ed22838dbfd2af6a60ea` |
| Branch | `lane/bytes-native` |
| Dev-store entry | identity `5e9418e7aad93f581ccfa2e62e9f1ac3c62b936e1dc39af84679fa0d7eeedb1c` (HIT) |
| stage4 sha256 | `c3ee21e946aedfb12469d5bb210bc942593ff98e915c6a04df65faba6e66e348` |
| std-store manifest sha256 | `345972e6124c3c35dcfa9df5095890a7af920673349419a5362148a933efc83d` |
| Host | macOS arm64 (Darwin), shared offline cache |

Commands ran from `<WT>` with the shared offline cache:

```sh
export XDG_CACHE_HOME=<CACHE>
export HOME="$PWD/.work/home" TMPDIR="$PWD/.work/tmp" BLOOD_COLOR=never
```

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

- `apps/bxsh/src/{core,value,lexer,parser,checker,lower,ir,evaluator,x12a_std,x12a_proc}.blood`
- `apps/bxsh/tests/bytes_native_tests.blood` (7 new seeded tests)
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
| `Path.parse_bytes(b"\xff")?.bytes().hex()` | lossy str path | `ff` (raw path bytes) | fail-closed `Err`: `byte data is not valid UTF-8 at byte 0` (gap below) |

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

Existing bytes tests (`frontier_std_module_members_tests.blood`,
`test_expect_parity_tests.blood`, `frontier_unix_path_tests.blood`,
`frontier_eval_tests.blood`, `frontier_type_mismatch_tests.blood`,
`frontier_spawn_wait_tests.blood`) remain in the suite.

## Gates

PENDING

## Gaps / deferred

- `Path`/`VK_PATH` remains UTF-8 `str`-backed in this lane. `Path.parse_bytes`
  validates UTF-8 and fails closed with `Err` message
  `byte data is not valid UTF-8 at byte N` (`path-utf8`) instead of reference
  XSH's lossless raw-OsString path; NUL rejection (`paths cannot contain NUL
  bytes`) matches reference. Raw non-UTF-8 path bytes are therefore not
  representable yet.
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
