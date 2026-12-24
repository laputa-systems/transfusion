# TRF-10 — Transfusion-owned XSH value libraries (`libs/`)

Scope: **macOS arm64 only** (`aarch64-apple-darwin`, Darwin 27.3.0, macOS 27.3
build 26C62). Six new pure-Blood library packages under `libs/`: `bytes`,
`collections`, `numeric`, `unicode`, `time` and `hash`. Production XSH
(`apps/bxsh`, `apps/bxsht`, `apps/bxsh/compat`) is unchanged; no BPOZ source was
copied; no lock, pin, provenance, upstream, bootstrap, script, `build.xsh`,
`TODO.md` or `docs/roadmap.md` file was edited. Donors under `upstream/blood/std/`
were read only.

`<WT>` denotes the lane worktree directory and `<CACHE>` the shared repo-level
`.work/cache` holding the verified devbuild seed; both are outside the committed
tree. All staged receipts under `receipts/TRF-10/` are sanitized.

## Inputs and pins

| Input | Value |
| --- | --- |
| Branch / base | `lane/l10` from `main` at `e1b4c9911e22edfa4587b224bf9775243e4548a1` |
| Buildlib launcher | `bootstrap/buildlib-tasks`, SHA-256 `414f5b44ba6c546fa7b5490f00bda1b2198b6ea308f6e2005bf01531ba4fd3ad` |
| Buildlib lock | `bootstrap/buildlib-tasks.lock`, SHA-256 `8ac4c5801165e46c56bce9bf444c9766c7e57cafd14c6550edfbcd1b5cc0d345` |
| Donor Blood source | `upstream/blood` pinned by `locks/blood.json` at commit `06a10fe07f89afd88bc2e7619cfab16b74f80ce7`, tree `daf01859ab6254bdf7c78f3d1af015a462da1a2e` |
| Dev-store entry | identity `bc3c026944837cfa542270be0393086821e60ec1b5d5ab69a35cda7d1e2dc1c7` (verified HIT) |
| `stage4` compiler | 41742035 bytes, SHA-256 `fc7812caebd233a66e066c2f31e897b6e431e97f6e432f02fb8704d0f7a75435` |
| `stage4` manifest | SHA-256 `6f45727d5be183e2ee310808d0feff5edb55904842fb6b51322edae4bb06d739` |
| Compiler hash (receipts) | `e79b4cc9469bb062605ee22cbce55df405d7e09394634c02497a9562cbbcac73` |
| `out/xsh` | 384192 bytes, SHA-256 `9eac94fbcdc142d810e1fa30167bacb184410570d85be2e22a1453992bfe31de` |
| `out/xsht` | 450577 bytes, SHA-256 `8fbf4a7560568bb7d3101de6af82ba07d2d143b9c44425eb87c6070a7f5f96e1` |

The two app binaries are byte-identical to the T06 pinned outputs: adding the
`libs/` packages did not change the built `xsh`/`xsht` artifacts. The existing
(unmodified) `scripts/bootstrap-chain.sh` stages every directory under `libs/`
that has a regular `package.blood` and writes `workspace.blood` with
`members: ["libs/*", "bxsh", "bxsht"]`; no script or workspace edit was needed.

## Packages delivered

Each package has a `Package { name, src: ".", caps: [] }` manifest and one Blood
source file (139–744 lines including inline `test` blocks, plus a 7-line
manifest). No capabilities, no
I/O, no live clock, no implicit fallbacks.

| Package | Files | Public surface summary | Tests |
| --- | --- | --- | --- |
| `libs/bytes` | `package.blood`, `bytes.blood` | `Order`, `compare`, `eq`, `starts_with`, `ends_with`, `is_ascii`, `trim_ascii`, `index_of`, `last_index_of`, `byte_at` over `[u8]` | 4 |
| `libs/collections` | `package.blood`, `collections.blood` | `Order`, `Span`, byte/string compare, prefix/suffix, ASCII trim, codepoint-free indexing, `split_spans`, `join_spans`, `join_bytes`, `join_str`, `repeat_byte`, `bytes_to_vec`, `str_bytes_vec` | 4 |
| `libs/numeric` | `package.blood`, `numeric.blood` | `ArithError`, `ParseError`; checked/wrapping/saturating `i64`/`u64` arithmetic, canonical base-10 `to_str_i64`/`to_str_u64`, strict canonical `parse_i64_canonical`/`parse_u64_canonical` returning `Result` | 5 |
| `libs/unicode` | `package.blood`, `unicode.blood` | `Utf8Error`/`Utf8ErrorKind`, `Utf16Error`/`Utf16ErrorKind`, `EncodedUtf8`; `decode_scalar`, `validate_utf8`, `scalar_count`, `scalars`, `encode_utf8_scalar`, `utf8_to_utf16`, `utf16_to_utf8_strict`, lossy U+FFFD decoders, ASCII case/category and small whitespace helpers | 7 |
| `libs/time` | `package.blood`, `time.blood` | `TimeError`, `MonotonicInstant`; seconds/nanoseconds conversions, checked timestamp/duration arithmetic, RFC 3339 subset parse/format over donor `std.time`, leap-year helper, pure monotonic elapsed | 4 |
| `libs/hash` | `package.blood`, `hash.blood` | `sha256_bytes`, `sha256_hex`, `sha256_str`, `verify_sha256_hex` (lowercase 64-hex check, digest comparison without early exit) | 2 |

Totals: 12 new files, 1893 lines, **26 tests, 26 passed, 0 failed, 0 refused,
0 skipped**.

## Commands run

Environment (isolated stores; `<CACHE>` = the verified shared devbuild cache):

```sh
export XDG_CACHE_HOME=<CACHE> TRANSFUSION_CACHE=<CACHE> \
       HOME="$PWD/.work/home" TMPDIR="$PWD/.work/tmp" BLOOD_COLOR=never
sh bootstrap/buildlib-tasks build.xsh run apps/build
ENTRY=$(awk '$1 == "dev-store" && $2 == "HIT" { print $3 }' \
        .work/chain/logs/dev-apps-build.log | tail -n 1)
DB="$PWD/.work/chain/db-libs-check"
(cd .work/chain/apps-ws && env BLOOD_STD_STORE="$ENTRY/std-store" \
  BLOOD_OBJ_CACHE=0 "$ENTRY/stage4" --db "$DB" --json check)
for p in bytes collections numeric unicode time hash; do
  (cd .work/chain/apps-ws && env BLOOD_STD_STORE="$ENTRY/std-store" \
    BLOOD_OBJ_CACHE=0 "$ENTRY/stage4" --db "$DB" --json test "$p.")
done
```

The `stage4` invocations run against the workspace staged by `apps/build`
(`<WT>/.work/chain/apps-ws`), using the verified store entry's `std-store` and
`stage4` with `BLOOD_OBJ_CACHE=0`.

## Results

- `apps/build`: exit 0 in 18 s, dev-store **HIT**
  (`<CACHE>/devbuild/entries/bc3c0269…`), `out/xsh` and `out/xsht` digests
  unchanged (see [`apps-build.log`](apps-build.log)).
- `stage4 --json check`: `ok: true`, packages
  `["bxsh","bxsht","bytes","collections","hash","numeric","time","unicode"]`,
  0 diagnostics; raw receipt in [`check.json`](check.json).
- Per-package tests (all `ok: true`, exit 0, `failed: 0`, `refused: 0`):

| Package | Picked | Passed | Failed | Receipt |
| --- | ---: | ---: | ---: | --- |
| `bytes` | 4 | 4 | 0 | [`test-bytes.json`](test-bytes.json) |
| `collections` | 4 | 4 | 0 | [`test-collections.json`](test-collections.json) |
| `numeric` | 5 | 5 | 0 | [`test-numeric.json`](test-numeric.json) |
| `unicode` | 7 | 7 | 0 | [`test-unicode.json`](test-unicode.json) |
| `time` | 4 | 4 | 0 | [`test-time.json`](test-time.json) |
| `hash` | 2 | 2 | 0 | [`test-hash.json`](test-hash.json) |

Selected test names (full names in the JSON receipts):

- `bytes`: ascii and trim; byte index lookups; compare is unsigned
  lexicographic; eq and prefix suffix.
- `collections`: byte indexing and buffers; compare and ordering; prefix suffix
  and ascii trim; split and join.
- `numeric`: checked arithmetic; format boundaries; parse canonical round trips;
  parse rejects malformed and overflow; wrapping and saturating arithmetic.
- `unicode`: category and ascii case; decode ascii and multibyte; decode rejects
  invalid utf8; encode scalar; ufffd lossy policies; utf16 encode decode
  roundtrip; validate count and iteration.
- `time`: duration and monotonic pure; epoch and conversions; leap years; rfc3339
  subset.
- `hash`: sha256 published vectors; sha256 verify and wrong digest rejection.

## Negative controls

1. **In-suite negative assertions** (all executed by the passing tests):
   - `bytes`/`collections`: unsigned ordering across the sign boundary
     (`\xff` > `\x00`, `\x7f` < `\x80`), non-equal/non-prefix/non-suffix inputs,
     empty-needle misses, non-ASCII bytes never trimmed.
   - `numeric`: canonical parse rejects `-0`, `+0`, `+1`, leading zeros, leading
     and trailing whitespace, sign-only, non-digits, `i64`/`u64` boundary overflow;
     checked arithmetic returns `Overflow`/`DivByZero` instead of wrapping.
   - `unicode`: invalid UTF-8 is rejected — lone continuation, overlong 2/3/4-byte
     forms, UTF-16 surrogates encoded in UTF-8 (U+D800/U+DFFF), values above
     U+10FFFF, invalid lead bytes `0xF5..0xFF`, truncated sequences, bad
     continuation indices; strict UTF-16 rejects unpaired high/low surrogates and
     high+ASCII; scalar encode rejects surrogates and > U+10FFFF; lossy decoders
     emit deterministic U+FFFD.
   - `time`: malformed RFC 3339 inputs are rejected (empty, date-only, missing
     zone, month 13, day 32, hour 24, second 60, Feb 29 in non-leap years,
     `not-a-time`); conversion/arithmetic overflow returns `Overflow`; reversed
     monotonic readings return `Reversed`.
   - `hash`: wrong digest, wrong input, truncated/long digest, uppercase hex and
     non-hex characters all return `false`.
2. **Selector refusal controls** ([`negative-controls.log`](negative-controls.log)):
   `stage4 --json test bytes` exits 2 with refusal
   `ambiguous: std.Gen.bytes, std.Tape.bytes, std.draw.bytes`;
   `stage4 --json test bytes.trim` exits 2 with `unknown test target`. This
   confirms the package selectors used above (`<pkg>.`) are neither empty nor
   silently ignored.
3. **Non-vacuity observed during development**: the `unicode` suite caught a real
   defect — `utf8_to_utf16(b"\xff")` reported `OutOfRange` instead of `InvalidLead`
   (`assert failed in unicode:…utf16 encode decode roundtrip`, line 666). The
   decoder was corrected to classify lead bytes `0xF5..0xFF` as `InvalidLead`, and
   the suite then passed 7/7. The test runner therefore fails on broken assertions.

## Donor provenance (read-only `upstream/blood/std/`)

No donor files were modified and no BPOZ source was used. The libraries either
delegate to donor primitives or implement new Transfusion code; the file headers
record the split:

- `bytes`: delegates `eq`, `starts_with`, `ends_with`, `is_ascii`, `trim_ascii`
  and `rfind_byte` to donor `std.bytes`; `compare`, `index_of` and `byte_at` are
  new.
- `collections`: delegates prefix/suffix/ASCII-trim/byte-buffer operations to
  donor `std.bytes` and `std.text`; compare, spans, split/join, indexing and copy
  helpers are new.
- `numeric`: delegates checked/wrapping/saturating arithmetic to `std.i64`/`std.u64`,
  formatting to `std.text.push_i64`/`push_u64`, and digit conversion/overflow to
  `std.num.parse_i64`/`parse_u64`; canonical validation and error types are new.
- `unicode`: scalar decoding rules follow donor `std.bytes.decode_utf8_at` /
  `validate_utf8` but are new code to report precise error kinds; scalar output
  uses donor `std.text.push_scalar`; UTF-16 surrogate arithmetic follows donor
  `std.utf16`. Lossy U+FFFD policies are new.
- `time`: wraps donor `std.time.Timestamp`, `Duration`, `is_leap`,
  `format_rfc3339` and `parse_rfc3339` in checked, `Result`-returning helpers;
  `TimeError`, `MonotonicInstant` and checked arithmetic are new. No function
  reads a clock.
- `hash`: wraps donor `std.crypto.sha256` and `std.enc.hex_32`. The donor marks
  `std.crypto.sha256` **EARLY PRE-ALPHA and UNAUDITED**; this package states that
  and restricts use to the KAT-tested one-shot path. Hex verification is new.

## Gaps and limitations

- The packages are workspace library members only; they are not yet wired into
  `apps/bxsh`/`apps/bxsht`, so production XSH behavior is unchanged and no new
  XSH compat/oracle claims are made.
- `unicode` covers UTF-8 validation/decoding/encoding, UTF-16 code-unit round
  trips, ASCII case/category and a small fixed whitespace set, not the full
  Unicode character database.
- `collections` and `bytes` are byte-oriented; splits and indices are byte
  offsets, not Unicode scalar offsets.
- `numeric` covers `i64`/`u64` and canonical base-10 only; no wider integers,
  radix parsing or float formatting.
- `time` has no live clock (values are injected); RFC 3339 support is the
  donor's strict subset and rejects leap seconds.
- `hash` provides SHA-256 only, via the donor crypto module noted above; the
  lossy UTF-8/UTF-16 replacement policy is the documented per-invalid-byte /
  per-unpaired-surrogate U+FFFD rule.
- Only macOS arm64 was built, checked and tested; Linux x86-64 musl is not
  qualified here.
- `.work/` scratch state (probe workspaces, DBs, logs) is uncommitted; only
  `libs/` and `receipts/TRF-10/` are added.
