# Lane `evaluator-std-sub` — substitute upstream std in the live evaluator (pure primitives)

Base: branch `lane/evaluator-std-sub` from `origin/main` `4a46fbea`, rebased onto `26326727`
(sign-extend stat `dev`/`rdev` fix). Scope: `apps/bxsh/src/x12a_std.blood`,
`apps/bxsh/src/evaluator.blood`, deletion of dead `apps/bxsh/src/x12a_proc.blood`.
No `libs/`, regex/json groups, pins, scripts, `docs/roadmap.md` or `TODO.md` were changed.

## Result summary

| File | Before (LOC / bytes) | After (LOC / bytes) | Delta |
| --- | ---: | ---: | ---: |
| `apps/bxsh/src/x12a_std.blood` | 12,276 / 628,883 | 11,705 / 611,651 | -571 / -17,232 |
| `apps/bxsh/src/evaluator.blood` | 26,216 / 1,066,046 | 25,970 / 1,059,280 | -246 / -6,766 |
| `apps/bxsh/src/x12a_proc.blood` | 60 / 1,985 | 0 / 0 | -60 / -1,985 |
| **Total** | **38,552 / 1,696,914** | **37,675 / 1,670,931** | **-877 / -25,983** |

`wc -lc` from `4a46fbea` to the final lane tree. `evaluator.blood` includes the 10-line
`CapturedProc` struct moved there from the deleted `x12a_proc.blood` (+10 LOC / +157 B) and the
four-line stat sign-extension from `26326727` (+72 B); helper substitution alone is -256 LOC /
-6,995 B. `x12a_proc.blood` had zero callers for `x12a_run_capture`; `CapturedProc` is still the
return type of the wired `Machine.run_*_cfg` pipeline and moved next to `XaProcCapture`.

Group spans below are exact function-body spans (definition line through closing brace) measured
before/after in both files; the inventory row before-values used span-to-next-function and are
quoted where useful (`receipts/consolidation-inventory/inventory.tsv`, `README.md`).

## Per-group changes

| Group | Before LOC / B (inventory) | Before → After (function spans) | Donor symbols / retained adapter |
| --- | ---: | ---: | --- |
| `x12a_std::text-unicode` (inventory row) | 598 / 17,842 (excl. normalization tables) | 561 / 17,731 → 331 / 11,034 (-230 / -6,697) | `std.text.split`, `lines`, `splitn`, `find_sub_in`, `starts_with`, `ends_with`, `starts_with`/`ends_with` on bytes via `std.bytes`, `std.bytes.find`/`cmp`, `std.bytes.starts_with`/`ends_with`, `std.text.scalar_len`, `char_count`, `decode_char_bounded`, `is_whitespace`, `char_start_before`, `is_ascii_space`. Deleted `x12a_scalar_len`, `x12a_count_chars`, `x12a_scalar_at`, `x12a_scalar_is_space`, `x12a_byte_is_space`, `x12a_cp_at`, `x12a_cp_is_space`, `x12a_starts_with`/`ends_with`, `x12a_bytes_starts_with`/`ends_with`/`cmp`, dead `x12a_scalar_byte_len`, `x12a_split_words_unicode`. Retained: empty-separator scalar split in `x12a_split_parts`/`x12a_str_split_max` (donor `split("")` returns the whole string), `fields()` ASCII whitespace includes VT `0x0B` (`std.text.is_ascii_space` omits it; XSH includes it), Unicode `trim_unicode`/`unicode_ws_parts` use `std.text.is_whitespace` (donor set equals XSH White_Space) with `decode_char_bounded` so malformed tails never trap. |
| `x12a_std::text-list-store-helpers` (8 funcs) | 176 / 5,039 | 168 / 5,031 → 124 / 3,835 (-44 / -1,196) | `std.text.replace`, `std.text.join`, `std.bytes.next_line`, `std.text.char_count`/`scalar_len`. Store handle/refcount adapters kept (`x12a_list_of_strs`, `bytes_slice`, `str_slice`, `list_slice`, `list_concat`, `list_join`); `x12a_list_of_byte_lines` uses `std.bytes.next_line`; `x12a_str_replace` keeps the baseline empty-`from` behavior (`with` + text; donor returns input unchanged) and delegates non-empty replacement to `std.text.replace`. |
| `x12a_std::encodings` (8 funcs) | 240 / 8,079 | 222 / 7,954 → 175 / 6,409 (-47 / -1,545) | `std.enc.hex_nibble` (percent/hex nibble), `std.enc.base32_decode_vec` with `Standard`/`StandardNoPad`, `std.text.push_hex_u64` for dump/hex widths. Deleted `x12a_base32_val`, `x12a_push_hex_byte`, `x12a_push_hex_u64_width`. Retained XSH shim: `x12a_percent_decode` (XSH passes malformed `%` through literally and returns `bad_index` on UTF-8 revalidation; donor strict percent decoder fails `Malformed`), `x12a_push_octal_u64_width` (no donor octal formatter), `x12a_bytes_dump` formatting layout. |
| `x12a_std::numeric-parse` (7 funcs) | 438 / 18,624 | 408 / 18,331 → 284 / 13,473 (-124 / -4,858) | `std.num.parse_u64_radix`, `std.num.parse_i64`, `std.num.parse_f64`; deleted custom digit loops, `x12a_ascii_lower`, 100+ LOC float parser. Retained strict XSH adapters: canonical spelling/leading-zero/underscore rules in `x12a_parse_int_exact`/`parse_int_decimal_exact`/`parse_uint_exact`, `x12a_parse_u64_base` rejects leading `+` (donor richer grammar accepts it), `xa_num_parse` keeps prefix/hex-float/`nan(...)`/range-error semantics and calls donor `std.num.parse_f64` for the decimal tail. |
| `x12a_std::numeric-format` (29 funcs) | 806 / 28,685 | 765 / 28,506 → 686 / 26,411 (-79 / -2,095) | `std.text.push_u64_pad_start`, `std.text.push_hex_u64`/`push_hex_u64_upper`, `std.text.ascii_lower`/`is_ascii_digit`, `std.text.ascii_upper_str`, `std.text.push_pad_start`, `std.enc.hex_digit_in`, `std.f64.from_bits`, `std.text.is_ascii_space`. Deleted `xa_num_space`, `xa_num_lower`, `xa_num_isdigit`, `xa_num_from_bits`, `xa_num_hex_digit`. Retained XSH format algorithms (`x12a_format_number` `%f/%e/%g/%a`/zero, `xa_num_parse` hex/exponent, `x12a_num_exact`, `xa_num_parse`/`x12a_num_format_result`) because donor has no matching XSH format/range contract. |
| `x12a_std::hash` (12 funcs) | 406 / 14,983 | 380 / 13,880 → 370 / 13,511 (-10 / -369) | `std.enc.hex_32` for SHA-256/SHA3-256/SM-3 digests, `std.hash.crc32` for `crc32b`. Retained SHA-224 + SM-3 engines (no donor `sha224`/`sm3` in v0.0.25; `std.crypto` sha256 block helper is private), XSH validation/error kinds/messages, POSIX `crc`/`bsd`/`sysv` numeric checksums (`std.hash.crc32` is IEEE-32 only, not POSIX cksum). `std.crypto` remains EARLY PRE-ALPHA/UNAUDITED (donor README); no production approval implied. |
| `evaluator::encoding-hash` (7 inventory funcs; `xa_b64_val` helper also deleted) | 114 / 3,626 | 107 / 3,619 → 86 / 3,356 (-21 / -263; with `xa_b64_val` 115 / 3,927 → 86 / 3,356) | `std.enc.hex_32`, `std.enc.base64_decode_vec_with(..., .Lenient)`, `std.text.find_byte_from`/`is_ascii_hexdigit`, `std.text.ascii_lower_str`; deleted `xa_b64_val` and base64 bit-packing; retained XSH base64 whitespace/padding prevalidation and exact `invalid base64: ...` messages, digest dispatch, xattr hex clean/lower helpers. |
| `evaluator::bytes-debug` (3 funcs) | 45 / 1,251 | 42 / 1,248 → 40 / 1,124 (-2 / -124) | `std.text.push_hex_u64` for `\xNN` escapes, `std.bytes.validate_utf8` for `xa_bytes_is_utf8`. Retained XSH bytes debug display format and `xa_bytes_text_from_slice` byte→scalar display semantics. |
| `evaluator::text-utf8` (17 funcs) | 350 / 10,223 | 324 / 10,094 → 150 / 4,906 (-174 / -5,188) | `std.text.from_utf8_lossy`, `std.text.push_pad_start`, `std.text.strip_suffix` (`NotFound` catch keeps XSH trim-newline), `std.text.trim_bytes` closures, `std.text.skip_bytes`/`find_byte_from` closures, `std.text.scalar_at`; deleted `xa_trim_left`, `xa_trim_right`, `xa_split_dot`, `xa_split_colon_parts` (dead/callers use `std.text.split`), `xa_ascii_lower`/`xa_ascii_upper` (callers use `ascii_lower_str`/`ascii_upper_str`), `xa_split_into_roots` uses `std.text.split`. Retained XSH shlex/quote/split (XSH shell quoting grammar), `xa_split_ws`, `xa_utf8_clen`, `xa_repeat_byte` wrapper; `std.text.from_utf8_lossy` matches baseline `decode_lossy` sequence rules (ill-formed maximal subsequences). |
| `evaluator::parse` (3 funcs) | 86 / 2,481 | 75 / 2,372 → 29 / 1,016 (-46 / -1,356) | `std.num.parse_i64` behind `XaIntParse` adapters (`xa_parse_i64` rejects leading `+` and `i64.MIN` to keep old behavior; `xa_env_parse_i64` trims whitespace and accepts optional sign; `xa_parse_uint_at` keeps digit-prefix parser). |

## Exact commands

Replace `<WT>` with the lane worktree and `<MAIN>` with the shared checkout
(`/Users/josh/repos/laputa-systems/transfusion`); build uses the shared devbuild store identity
`4146322fddf656edc823cf824b7d0e214b8c72ed44dd3f84c5a7330d8b342aeb`.

```sh
# build (store HIT)
env HOME="$PWD/.work/home" TMPDIR="$PWD/.work/tmp" XDG_CACHE_HOME=<MAIN>/.work/cache \
    TRANSFUSION_CACHE=<MAIN>/.work/cache TRANSFUSION_TMP="$PWD/.work/tmp" \
    TRANSFUSION_DEV_STORE=<MAIN>/.work/cache/devbuild BLOOD_COLOR=never \
    sh bootstrap/buildlib-tasks build.xsh run apps/build

# check and bxsh tests
ENTRY=<MAIN>/.work/cache/devbuild/entries/4146322fddf656edc823cf824b7d0e214b8c72ed44dd3f84c5a7330d8b342aeb
(cd .work/chain/apps-ws && env BLOOD_STD_STORE="$PWD/../dev-std-store" BLOOD_OBJ_CACHE=0 \
  BLOOD_NO_VERDICT_CACHE=1 BLOOD_COLOR=never HOME="$PWD/../home" TMPDIR="$PWD/../tmp" \
  "$ENTRY/stage4" --db "$PWD/../db-evaluator-std-sub-check" --json check)
(cd .work/chain/apps-ws && env BLOOD_STD_STORE="$PWD/../dev-std-store" BLOOD_OBJ_CACHE=0 \
  BLOOD_NO_VERDICT_CACHE=1 BLOOD_COLOR=never HOME="$PWD/../home" TMPDIR="$PWD/../tmp" \
  "$ENTRY/stage4" --db "$PWD/../db-evaluator-std-sub-test" --json test bxsh)

# oracles (run from <MAIN>; candidate dir = <WT>/.work/chain/out)
python3 scripts/oracle.py verify --reference-dir <MAIN>/.work/ref --candidate-dir <WT>/.work/chain/out \
  --selection apps/bxsh/parity/selection.tsv --reference-record apps/bxsh/compat/reference/reference-set.json \
  --build-record receipts/oracle/build/reference-build.json \
  --receipt-dir <WT>/.work/tmp/ov-s1-final --path-receipts-dir <WT>/.work/tmp/ov-s1-final/path \
  --out <WT>/.work/tmp/ov-s1-final.json --sanitize-receipts
# x12a: --selection apps/bxsh/parity/x12a-selection.tsv --reference-record receipts/TRF-23/reference-set.json
# argv: --selection apps/bxsh/parity/x10cli-argv-selection.tsv --reference-record receipts/TRF-39/argv-reference-set.json

# protected landing gate (8,636 ids)
(cd <WT> && env HOME="$PWD/.work/home" TMPDIR="$PWD/.work/tmp" BLOOD_COLOR=never \
  python3 <MAIN>/scripts/frontier.py run --candidate "$PWD/.work/chain/out/xsht" \
  --candidate-xsh "$PWD/.work/chain/out/xsh" --source <MAIN>/.work/xsh-ref \
  --protected-baseline <MAIN>/apps/bxsh/compat/frontier/baseline.json \
  --jobs 8 --timeout 30 --memory-mb 1024 --out-dir "$PWD/.work/tmp/gate")

# infra re-run of the 41 regressed rows (all tests in their 26 containing files; --baseline)
(cd <WT> && env HOME="$PWD/.work/home" TMPDIR="$PWD/.work/tmp" BLOOD_COLOR=never \
  python3 <MAIN>/scripts/frontier.py run --candidate "$PWD/.work/chain/out/xsht" \
  --candidate-xsh "$PWD/.work/chain/out/xsh" --source <MAIN>/.work/xsh-ref \
  --baseline <MAIN>/apps/bxsh/compat/frontier/baseline.json \
  --file core/tests/test-gnu-cat.xsh ... [26 files] --jobs 4 --timeout 180 --memory-mb 2048 \
  --out-dir "$PWD/.work/tmp/gate-rerun")

# supplemental re-run for the 3 tests still over the 2048 MB cap
(cd <WT> && env HOME="$PWD/.work/home" TMPDIR="$PWD/.work/tmp" BLOOD_COLOR=never \
  python3 <MAIN>/scripts/frontier.py run --candidate "$PWD/.work/chain/out/xsht" \
  --candidate-xsh "$PWD/.work/chain/out/xsh" --source <MAIN>/.work/xsh-ref \
  --baseline <MAIN>/apps/bxsh/compat/frontier/baseline.json \
  --file core/tests/test-uu-expr-2.xsh --file dev/tests/test-stdlib-port.xsh \
  --jobs 2 --timeout 180 --memory-mb 4096 --out-dir "$PWD/.work/tmp/gate-rerun-4096")
```

The differential probe used `xsh .work/tmp/probe/lane.xsh` and `xsh .work/tmp/probe/hash.xsh`
against the reference `xsh`, the main `26326727` baseline binary, and the candidate
`<WT>/.work/chain/out/xsh`; probe sources are scratch (not committed).

## Verification

All commands run on macOS arm64 from the lane worktree `WT` with `MAIN` the shared checkout.

- **Build** (`apps/build`, store HIT identity `4146322f...b342aeb`):
  `sh bootstrap/buildlib-tasks build.xsh run apps/build` — ok, `bxsh.main` and `bxsht.main`
  built; logs `.work/tmp/build2.log` (`store HIT`).
- **Check**: `stage4 --db .work/chain/db-evaluator-std-sub-check --json check` — `ok: true`,
  `diagnostics: []` (0 diagnostics).
- **bxsh tests**: `stage4 --db .work/chain/db-evaluator-std-sub-test --json test bxsh` — `ok: true`,
  `picked: 377`, `executed: 377`, `passed: 377`, `failed: 0`, `skipped: 0` (lane base includes
  main `26326727` stat sign-extension fix; 377 is the test binary's bxsh count on this base).
- **Oracles** (`scripts/oracle.py verify`, candidate `<WT>/.work/chain/out`):
  - s1: `pass: true`, `verdicts: {match: 7}`, `problems: []`
  - x12a: `pass: true`, `verdicts: {match: 2}`, `problems: []`
  - argv: `pass: true`, `verdicts: {match: 12}`, `problems: []`
- **Protected frontier gate** (`scripts/frontier.py run --candidate out/xsht --candidate-xsh out/xsh
  --source MAIN/.work/xsh-ref --protected-baseline apps/bxsh/compat/frontier/baseline.json
  --jobs 8 --timeout 30 --memory-mb 1024`, `.work/tmp/gate`): elapsed 1549.8 s, `problems: []`,
  `protected.in_scope == protected.count == 8636`, `matched: 8595`, `regressed: 41`. All 41
  regressed ids were infrastructure rows on this heavily loaded host (other lanes running full
  gates; load average ~28): 31 `timeout/candidate` watchdog expiries and 10 `error` rows
  (9 `error/memory-limit` plus 1 `error/unknown` with empty detail), all on unrelated
  large/process/syslog/uucore files
  (`core/tests/test-gnu-*`, `test-uu-*`, `test-syslog-limit`, `dev/tests/test-stdlib-port`,
  `tests/xsh/process-stream-ownership`, `tests/xsh/stdlib/streams`, `tests/xsh/stream-producers`,
  `tests/xsh/within`, `tests/xsh/binding-publication-readers`), none on the touched helpers.
  `timeouts_excluded: 31`.
- **Infra re-run** (`--baseline <baseline> --file <26 files from regressed rows> --jobs 4
  --timeout 180 --memory-mb 2048`, `.work/tmp/gate-rerun`): elapsed 543.4 s, `problems: []`,
  824 tests in scope, 595 protected in scope, **592 matched, 38 of the 41 previously regressed
  ids now match**; the remaining 3 are all `error/memory-limit` ("memory cap exceeded") at
  2048 MB: `core/tests/test-uu-expr-2.xsh::test_uu_expr_deeply_nested_length`,
  `dev/tests/test-stdlib-port.xsh::test_the_committed_fixtures_are_identified_by_digest`,
  `dev/tests/test-stdlib-port.xsh::test_the_unicode_workload_is_restored_when_its_bytes_change`.
  No timeouts remained. (The two `test-stdlib-port` Unicode workload tests are the known ~3 GB
  RSS baseline tests; `receipts/blood-v0.0.25-candidate/README.md` rechecked the same two at
  `--memory-mb 4096`.) A supplemental `--timeout 180 --memory-mb 4096 --jobs 2` rerun of the
  two containing files (`core/tests/test-uu-expr-2.xsh`, `dev/tests/test-stdlib-port.xsh`,
  `.work/tmp/gate-rerun-4096`): elapsed 39.8 s, `problems: []`, 104 reference tests with 77
  protected in scope, **77 matched, `protected.regressed: []`**; the three remaining ids all
  report `passed/match` (`core/tests/test-uu-expr-2.xsh::test_uu_expr_deeply_nested_length`,
  `dev/tests/test-stdlib-port.xsh::test_the_committed_fixtures_are_identified_by_digest`,
  `dev/tests/test-stdlib-port.xsh::test_the_unicode_workload_is_restored_when_its_bytes_change`).
  Combining the full protected gate with the 2048 MB and 4096 MB infra re-runs, every one of the
  8,636 protected ids has matching evidence (8,595 from the gate + 38 from the 2048 MB re-run
  + 3 from the 4096 MB re-run), and `problems == []` in all three runs. No behavioral regression
  was found; the only non-matches are host watchdog and memory-cap infrastructure rows at the
  gate's original `--timeout 30 --memory-mb 1024` under load average ~28.

### Differential probe (before/after behavior)

A 128-line XSH probe (`.work/tmp/probe/lane.xsh`, 1,017 output lines, not committed) and a
14-line hash probe (`.work/tmp/probe/hash.xsh`) compared baseline
`xsh` (main `26326727`) with the candidate on numeric parse (`parse_int`, `parse_int_decimal`,
`parse_uint`, `parse_uint_positive`, `parse_float`, `system.parse_long_double`), `format_number`
and `system.format_long_double` across conversions/precisions, base32/base64/percent decode, bytes
dump, `fields`/`lines`/`split`/`wrap`/`trim`/`translate`/`delete`/`squeeze`, `replace`, byte
and char slices, `count_chars`, lossy decode of malformed UTF-8, and a hash/checksum probe.
- All non-float lines are byte-identical between baseline and candidate.
- The only candidate differences are five `parse_float` inputs (ten output lines) that now match the pinned
  reference `xsh` exactly (e.g. `0.30000000000000004` → `0.30000000000000004` instead of
  baseline `0.30000000000000010`; `1.7976931348623157e308` now nearest f64;
  `1.7976931348623159e308` now `Infinity`); the reference-vs-candidate diff has no `pf(` lines.
- Hash probe (all digest algorithms/lengths + crc/crc32b/bsd/sysv checksums): identical prior and
  after outputs.

## Negative controls / gaps

- Differential probe (baseline vs candidate) keeps errors failing closed with identical kinds/messages:
  `parse_int` rejects `""`/`"-"`/`"0x"`/overflow; `parse_uint_positive` rejects `"0"`, signed and
  hex forms; `parse_float` rejects `""`, `" "`, `"."`, `"1e"`, `"1e+"`, `"_1_"`, `"not-a-number"`;
  `percent_decode` returns error `bad_index` for `%ff`/`%c3`; `base32_decode` rejects invalid
  symbol/padding/length/trailing bits (`M!`, `A=======`, `========`, `MZXW6YTBOI=====`,
  `MZXW`, while `MZXW6===`/`MY======`/`mzxw6ytboi` decode); `base64_decode` rejects `%%%`, `=`, `Q`,
  `QQ=`, `QQ===`, `Q===`, `QQ==A`, `QQ=A`;
  `decode_lossy` of malformed sequences matches baseline byte-for-byte; all digest/checksum vectors
  unchanged. `git diff --check` clean on both source files.

- `std.crypto` is upstream-unaudited; SHA-224/SM-3 and POSIX numeric checksums remain project-owned (no donor v0.0.25 facility); crypto trust level is unchanged by this lane.
- Retained XSH adapters (not donor gaps to fix silently): `percent_decode` malformed-escape passthrough + `bad_index`; base64 whitespace/padding prevalidation and XSH error strings; strict canonical integer parse and `x12a_parse_int_exact` underscoring; `format_long_double`/`%a`/exact-decimal format semantics; `Str.replace("", with:)` baseline behavior; Unicode normalization/case tables; shlex/wrap; regex/json/CLI/TOML/path/glob/time/proc etc. are out of this lane's scope (separate lanes) and untouched.
- `std.text.split("")` and `split_whitespace` are intentionally not substitutes where XSH requires per-scalar empty separation or Unicode White_Space (`0x0B`/`0x85` etc.).
- Whole-repo strict-v2 sweep, full benchmark and native Linux qualification are not claimed; only the macOS arm64 lane gates above.
