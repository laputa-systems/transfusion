# Tier A runtime 2 slice: `system` long-double and locale runtime (runtime-std-2)

Scope: **macOS arm64 (`aarch64-apple-darwin`) only**, dev build from the verified shared
compiler store. Production XSH and the frozen reference source `<MAIN>/.work/xsh-ref`
(pinned target `6aa5a740ab1fb218bad6ec161c96edbfda9d99c8`) were not modified. No BPOZ
source or harness was copied. No new dependency, FFI, C shim, package manifest or pin
changed. Linux, musl and ELF are unqualified and deferred.

`<WT>` is this lane worktree, `<MAIN>` the main checkout, `<CACHE>` the shared cache.

## Inputs / branch

| Input | Value |
| --- | --- |
| Base main | `ed6d264e0270c8d860fc2eed572f3f39c3f42fcf` at lane start |
| Merged main | `d96e563d1d8b07574f3d8de1285431be9c4d8104` (`docs(frontier): classify passed-to-failed rows by cause (run-19)`) merged in `9e469a017480791a546c772b4eb26bd1508db076` (auto-merge, `receipts/p2f-classification/*` added); then `defc83af3bd4e27f1fb434f23d650630aeca6179` (`fix(frontier): tolerate slow ps during sweep cleanup and rss checks`) merged in `db082eea604d88f9a60fbb304dab35d6925625ea` (auto-merge, `scripts/frontier.py` + `scripts/target_runner.py` only; all gates re-run on `db082eea`) |
| Implementation commit | `b05db9ebed49fa5878a8293eca5944dac02fc4f1` (`feat(bxsh): implement system long double and locale runtime`) |
| Branch | `lane/tier-a-runtime-std2` |
| Base binaries | xsh `276ac79790fcc6fba01f2b6f7a2c24cbaf462643cbf76d52d38f037ccd4499ed`, xsht `7785037bc9ce05d9bf0546a64dccb518305de97bb1f565f3629a02689cd1e6ab` |
| Compiler identity | `5e9418e7aad93f581ccfa2e62e9f1ac3c62b936e1dc39af84679fa0d7eeedb1c` (`dev-store HIT`) |
| Shared dev-store entry | `<CACHE>/devbuild/entries/5e9418e7aad93f581ccfa2e62e9f1ac3c62b936e1dc39af84679fa0d7eeedb1c` |
| `stage4` SHA-256 | `c3ee21e946aedfb12469d5bb210bc942593ff98e915c6a04df65faba6e66e348` (45,679,059 B) |
| Entry manifest SHA-256 | `7236e6d11d820ddc56d0ebd86547eae91bc05d21c0ad98357b74f7904e019274` |
| Sealed std-store manifest SHA-256 | `345972e6124c3c35dcfa9df5095890a7af920673349419a5362148a933efc83d` |
| Built `xsh` (merged tree) | 3,435,616 B, SHA-256 `f1e9bdafdfdae5e1e67e778e9a2326bb552c66021534c6fbd82aeab970ffd865` |
| Built `xsht` (merged tree) | 4,014,849 B, SHA-256 `dca5d2261e3d3e3eb29c422ed08fa440bb08ec88208284b85b46689ed1670eab` |
| Host | macOS 27.3 (build 26C62), arm64 |
| Frontier baseline | `apps/bxsh/compat/frontier/baseline.json` at base main is the ratcheted **5355**-protected / 841-file baseline (`eab780d6`); the requested **882**-protected / 231-file gate is verified against the frozen `d42c4fca` baseline content (see Gates) |

Build recipe from `<WT>` (shared cache, offline; `TRANSFUSION_CACHE` must name the shared
cache so the chain's internal note sees the cached Buildlib runtime):

```sh
export TRANSFUSION_CACHE=<CACHE>
export XDG_CACHE_HOME=<CACHE>
export HOME="$PWD/.work/home" TMPDIR="$PWD/.work/tmp" BLOOD_COLOR=never
sh bootstrap/buildlib-tasks build.xsh run apps/build
```

## Problem measurement (base main)

Joined `<MAIN>/.work/frontier/main-54b-run-a/frontier.tsv` with
`apps/bxsh/compat/fleet-audit/results-rust/test-tier-map.tsv.gz`:

- Tier A `outcome/passed-to-failed` rows with detail
  `bxsh.unsupported: unsupported module call MODULE.MEMBER`: 189 rows. Top families:
  `module.load` 19, `test.run_xsht_trace` 18, `fs.lock` 14, `test.mock` 12,
  `sqlite.memory` 11, `test.unix_fake` 10, `test.linux_fake` 9, `sqlite.open` 6,
  `resource.release` 6, `resource.errdefer` 3, smaller families.
- Across all tiers, `system.*` was the largest non-Tier-A missing runtime family:
  `system.format_long_double` 54, `system.locale_numeric_info` 4,
  `system.locale_time_info` 4, `system.parse_long_double` 2 (64 rows over 8 files;
  `tests/xsh/stdlib/{numeric,locale}.xsh`, `core/tests/test-printf.xsh`,
  `test-bb-printf.xsh`, `test-uu-printf-{1,2}.xsh`, `test-uu-sort-{1,2}.xsh`).
- The checker already typed these calls permissively (`Any`) and lowering reached the
  evaluator, where all 64 failed as `bxsh.unsupported: unsupported module call system.*`.

## Implementation

Reference authority: `<MAIN>/.work/xsh-ref/src/modules/{numeric.rs,numeric/long_double.c,locale.rs}`,
`src/runtime/eval/lowered_run.rs` (`RuntimeOp::Numeric*`, `LocaleNumericInfo`, `LocaleTimeInfo`),
`crates/xsh-registry/src/signature/modules.rs` (`system_module`), and
`tests/xsh/stdlib/{numeric,locale}.xsh` plus `core/printf.xsh`. Blood donor provenance:
`upstream/blood/std/parse/float.blood` (`std.num.parse_f64` reused for decimal parsing),
`std.text` (`push_byte`, `push_u64`, `starts_with`), `std.f64.to_bits/from_bits`.

- `apps/bxsh/src/x12a_std.blood` (+915 lines): pure Blood `system` numeric/locale runtime
  (no C FFI; macOS `long double` is binary64, `long_double_precision() == 53`).
  - `xa_num_parse`: C `strtod`-compatible scanner: leading ASCII whitespace, sign,
    case-insensitive `inf`/`infinity`, `nan`/`nan(n-char-seq)`, hex floats (`0x...p±exp`)
    with exact short mantissas and rounding, decimal floats delegated to
    `std.num.parse_f64`, partial consumption, huge-exponent clamping, and
    `range_error` matching macOS probes (decimal subnormal/overflow/underflow and hex
    underflow-to-zero; exact hex subnormals are not ranged).
  - `x12a_num_order_key`: exact total-order key matching the reference C shim:
    `0` no conversion, `1` nan, `2`/`6` ±inf, `4` zero (both signs), `3`/`5` ±finite
    with `frexp` exponent bits (`e ^ 0x80000000`, complemented for negatives) and 53
    mantissa bits, 86 chars.
  - `x12a_num_exact`: exact decimal digits of a binary64 value (`m * 2^e` or
    `m * 5^k / 10^k`, trailing-zero stripping bounded at scale 0).
  - `x12a_num_format_f/e/g/a` and zero/special formatters: exact round-to-nearest-even
    for `%f`/`%F` at arbitrary precision (chunked zero fill for large precision),
    `%e`/`%E` significant-digit rounding with `e±dd`, `%g`/`%G` style switching and
    trailing-zero trimming, `%a`/`%A` normalized hex floats with precision rounding,
    `alternate`, signed zero, `inf`/`nan` (sign dropped for nan, as the macOS strtold
    probe shows), case handling, and chunked padding for 20M-scale widths.
  - `x12a_locale_numeric` / `x12a_locale_time`: validation and metadata tables matching
    the reference on this host: `C`/`POSIX`/`C.UTF-8` (`.`/empty; Jan..Dec),
    `sv_SE` (`,` / `c2 a0`; Swedish months), `fr_FR.UTF-8` (`,` / `e2 80 af`;
    `janv. févr. mars avr. mai juin juil. août sept. oct. nov. déc.`),
    `en_US` (`.`/`,`; English months), `hu_HU.UTF-8` (`jan. febr. márc. ápr. máj.
    jún. júl. aug. szept. okt. nov. dec.`), `ja_JP.UTF-8` (` 1月`..`12月`), with
    `locale-name`/`locale-unavailable` errors.
- `apps/bxsh/src/evaluator.blood` (+90 lines): `call_module_core` dispatch for
  `system.parse_long_double`, `system.format_long_double` (unwraps `Option[Int]`
  precision as well as direct `Int`), `system.locale_numeric_info`,
  `system.locale_time_info`; result records `{consumed, range_error, order_key}`,
  `{text, consumed, range_error}`, `{decimal_point, thousands_separator}`,
  `{abbreviated_months}` and `numeric-long-double` error kind/messages
  (`conversion must be f, F, e, E, g, G, a, or A`, `precision must be nonnegative`,
  `precision exceeds C int`). Unimplemented `system` members and all other modules
  remain fail-closed `bxsh.unsupported`.
- `apps/bxsh/tests/runtime_std2_tests.blood` (new, 2 tests): `runtime_std2_numeric_long_double`
  (embedded XSH assertions for parse/order-key/format matrix, huge precision, error kinds,
  locale metadata/errors) and `runtime_std2_negative_controls_fail_closed`
  (`fs.umask` still `bxsh.unsupported`, failed assertion traps, bad conversion `Err`).

## Reference evidence

`probes.txt` and `probes/{numeric_probe,locale_probe}.xsh` in this directory. Both scripts
run identically (rc 0 and identical stdout) on `<MAIN>/.work/ref/xsh` and the final
candidate `xsh` (`f1e9bdaf…`). Additional direct printf-applet probes through
`<MAIN>/.work/xsh-ref/core/printf.xsh` (table in `probes.txt`) cover `% +5.1f`,
`%.30f 0.1`, `%a 0x1p-1074`, `%f 20`, `%.2e`, `%g`, `%.70123f 3.25`, `%f 0xF1.1F`
and `%a .999`.

## Affected-file targeted strict-v2 sweep (before / after)

8 affected files (382 reference tests), before = base main binaries (`276ac797`/`7785037b`),
after = final merged-tree binaries (`f1e9bdaf`/`dca5d226`); same command shape:

```sh
python3 scripts/frontier.py run \
  --candidate <WT>/.work/chain/out/xsht --candidate-xsh <WT>/.work/chain/out/xsh \
  --source <MAIN>/.work/xsh-ref \
  --file core/tests/test-bb-printf.xsh --file core/tests/test-printf.xsh \
  --file core/tests/test-uu-printf-1.xsh --file core/tests/test-uu-printf-2.xsh \
  --file tests/xsh/stdlib/numeric.xsh --file tests/xsh/stdlib/locale.xsh \
  --file core/tests/test-uu-sort-1.xsh --file core/tests/test-uu-sort-2.xsh \
  --jobs 4 --timeout 10 --memory-mb 512 --out-dir <WT>/.work/tmp/frontier-std2-{before,after}
```

| Measure | Before | After |
| --- | ---: | ---: |
| reference tests | 382 | 382 |
| matched | 76 (passed 62, skipped 14) | **138** (passed 124, skipped 14) |
| differ | 306 | 244 |
| refused | 0 | 0 |
| timeouts excluded | 3 | 4 |
| problems | `[]` | `[]` |

Target rows (64 with `unsupported module call system.*` before): **57 matched after**
(54 format/4 locale_numeric/4 locale_time/2 parse minus 7 remaining), 62 total
differ→match flips (5 additional non-target rows: float overflow/underflow,
float arg invalid, float arg whitespace, C-locale character warning bytes,
numeric ordinary-procedure-names), **0 match regressions**.

Remaining 7 target rows (all fail at deeper, pre-existing non-`system` causes):

- `core/tests/test-printf.xsh::test_printf_hex_float_input_and_unsigned_wraparound`:
  `comparison on incompatible values` in the frozen printf applet's integer conversion
  path (`%x`/`%u` operands), reached now that the `%f` float path succeeds.
- `core/tests/test-uu-printf-2.xsh::test_uu_printf_precision_above_formatter_limit`:
  candidate emits the expected 70,125-byte `3.25` + zeros stdout, then trips the
  evaluator's default 65,536 live-value budget in its 70,121-iteration range loop.
- 5 locale-dependent `sort` rows (`test_uu_sort_human_numeric_blank_thousands_sep_locale`,
  `test_uu_sort_month_sort_{french_embedded_blanks,french_locale,hungarian_locale,japanese_locale}`):
  `locale_*` calls now succeed and match reference metadata, then `core/sort.xsh` fails
  at `lower.unsupported: unsupported construct NK_BIN: ??` (`??` lowering gap).

Timeout delta: `test_uu_printf_mb_input` (not a target row) timed out under the
concurrent multi-lane host load (load average ~75-79 during sweeps); the other three
timeouts are pre-existing (`test_uu_printf_partial_char_posixly_correct`,
`test_uu_sort_dictionary_and_nonprinting_conflicts`, `test_uu_sort_fifo_without_trailing_newline`).

## Gates (merged tree)

| Gate | Result |
| --- | --- |
| `apps/build` | `dev-store HIT 5e9418e7…`, `rc=0`, 0 diagnostics, 45 s bxsh + 38 s bxsht, binaries `f1e9bdaf…` / `dca5d226…` |
| `stage4 --json check` (fresh DB `db-final-check`) | `ok: true`, `diagnostics: []` |
| `stage4 --json test bxsh` uncached (fresh DB `db-final-test`, `BLOOD_NO_VERDICT_CACHE=1`, `BLOOD_OBJ_CACHE=0`) | picked **296**, executed 296, cached 0, passed **296**, failed 0, skipped 0, refused 0, exit 0 |
| S1 oracle (`scripts/oracle.py verify`, sanitized) | `pass: true`, problems `[]`, verdicts `{"match": 7}` (`verify-s1.json`) |
| x12a parity (`x12a-selection.tsv`, `receipts/TRF-23/reference-set.json`) | `pass: true`, problems `[]`, verdicts `{"match": 2}` (`verify-x12a.json`) |
| x10cli argv parity (`x10cli-argv-selection.tsv`, `receipts/TRF-39/argv-reference-set.json`) | `pass: true`, problems `[]`, verdicts `{"match": 12}` (`verify-argv.json`) |
| Protected strict-v2 sweep (882-protected / 231-file baseline content from `d42c4fca`, `--baseline`, `--jobs 4 --timeout 10 --memory-mb 512`, 2,561 tests) | matched **1,308** (1,288 passed + 20 skipped), differ 1,253, refused 0, timeouts excluded 16, problems `[]`; **protected count 882, matched 882, regressed `[]`** (elapsed 1361.9 s on final merged tree `db082eea`; an identical result was recorded before the second merge at 1545.7 s; `<WT>/.work/tmp/frontier-std2-protected`) |

## Negative controls

- `runtime_std2_negative_controls_fail_closed`: `fs.umask` still fails closed with
  `bxsh.unsupported: unsupported module call fs.umask`; a failing assertion traps;
  `system.format_long_double("1", "%f")` returns `Err` (not fake success).
- `runtime_std2_numeric_long_double`: asserts `Err` for bad conversion, negative
  precision and `precision: 2147483648`, and `locale-name`/`locale-unavailable` errors.
- Existing `fail_closed_tests` and all other 294 base tests stay green in the 296-test run.

## Gaps / deferred

- **Tier A families in the brief are not implemented in this slice** and stay fail-closed
  `bxsh.unsupported`: `test.run_xsht_trace` (18), `fs.lock` (14), `test.mock` (12),
  `module.load` (19), `sqlite.memory`/`sqlite.*` (17), `test.unix_fake` (10),
  `test.linux_fake` (9), `resource.release`/`resource.errdefer` (9), `fs.access`/`fs.umask`,
  `bytes.read_at`, `process.threads/stats/signals/spawn`, `compression.transform`,
  `codec.*`, `yaml.*` and remaining smaller module-call families. None were faked;
  `call_module_core` still returns the stable `bxsh.unsupported: unsupported module call`
  error for them.
- The 7 remaining target rows above are deeper non-`system` gaps (evaluator integer
  comparison, 65,536 value budget for 70k-iteration loops, `??` lowering in `sort.xsh`).
- The repository baseline at base main is the ratcheted 5355-protected / 841-file
  baseline; the full 5355 sweep was not run here (the 882/231 gate requested in the brief
  was run against the frozen baseline content from `d42c4fca`; current baseline is a
  superset of its 882 protected IDs). Host load averaged ~75-79 with concurrent lanes
  during sweeps; timeout counts are load-sensitive.
- `format_long_double`/`parse_long_double` collide with no other system members; locale
  tables cover the macOS locales exercised by the affected tests, and unknown locale names
  return `locale-unavailable` without probing host libc.
- Linux/musl/ELF qualification is not claimed; all evidence is macOS arm64 native.
- Standards gate: `standards select --base ed6d264e` selects `executable-contracts` and
  `typed-values` for this lane (the merged origin/main `receipts/p2f-classification/classify.py`
  also triggers `cli-interrupt`, `design-cli`, `lifecycle-concurrency`, `python`; that file is
  upstream main content, not this lane's work). Reviewed directly on the lane diff:
  `executable-contracts` is met by the two native tests, the reference probes and the
  affected-file frontier rows; `typed-values` is met within the evaluator's established
  string module/member dispatch convention (closed sets are reference error-kind and
  conversion strings asserted by tests; no new runtime decision reads error messages).
