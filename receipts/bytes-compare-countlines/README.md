# bytes-compare-countlines lane — `Bytes.compare` and `Bytes.count_lines`

Scope: macOS arm64 only (`aarch64-apple-darwin`), candidate `bxsh` dev build from
pinned store `23bbda29cabbb774133e1eae8dc5eb7200ef6efbce6c4a430de88f5794247ca0`
against reference XSH source `.work/xsh-ref` and reference binaries `.work/ref`.
No pins, `scripts/`, `locks/`, `upstream/`, `docs/roadmap.md` or `TODO.md` changed.

## Inputs

| Input | Value |
| --- | --- |
| Base | `origin/main` `51fcf321` |
| Branch | `lane/bytes-compare-countlines` |
| Candidate `xsh` | 4,828,176 B, SHA-256 `fae676bb7636ee1ae90e7f8120f1f0c1f03d697e647c157874bf6d537cbf5c64` |
| Candidate `xsht` | 5,473,409 B, SHA-256 `3e6052967cab38362bacb8bfbb94f4e510736e7b4aa03cc795da41ea63e8c870` |
| Dev-store identity | `23bbda29cabbb774133e1eae8dc5eb7200ef6efbce6c4a430de88f5794247ca0` (HIT) |

## Root cause

- `apps/bxsh/src/evaluator.blood::Machine.call_method_core` had no `VK_BYTES` arm
  for `compare`, so `core/comm.xsh` / `core/join.xsh` (`left.compare(right)` on
  `Bytes`) reached the bottom of method dispatch and trapped with
  `bxsh.unsupported: unsupported method compare` (exit 4).
- The same function's `count_lines` arm accepted only `VK_STR`
  (`count_lines on non-Str value`, exit 3). `core/wc.xsh` (`data.count_lines()` on
  `Bytes`), `core/lib/sed.xsh`, `core/lib/diffutils.xsh` and `core/nc.xsh` use it
  on `Bytes`.
- `apps/bxsh/src/checker.blood::std_method_result` did not type `Bytes.compare`
  (fell through to `Any`, so fields were unchecked) and did not type
  `Bytes.count_lines` (also `Any`); `text.count_lines` was typed in the text
  module branch, not the receiver branch.

## Implementation

- `apps/bxsh/src/evaluator.blood:12675` `rk == VK_BYTES && member == "compare"`:
  scans `left` and `right` byte views; first differing index is 1-based `byte`
  and `line` is 1-based counting `\n` bytes in the common prefix; `left`/`right`
  are the byte values at the difference (missing side `-1` for a shorter
  prefix); equal inputs return `(true, 0, 0, -1, -1)`. Matches reference
  `.work/xsh-ref/src/modules/bytes.rs:54 compare_record` / `:721 compare_fields`
  and `lowered_ops.rs:2528`.
- `apps/bxsh/src/evaluator.blood:12721` `member == "count_lines"`: for `VK_BYTES`
  returns 0 for empty input, otherwise the `\n` byte count, plus one when the
  last byte is not `\n` (reference `text_bytes.rs:36 count_lines_bytes`). The
  existing `VK_STR` path (`x12a_lines_parts`) is unchanged.
- `apps/bxsh/src/checker.blood:3188` adds builtin record `BytesCompare`
  `{equal: Bool, byte: Int, line: Int, left: Int, right: Int}` (reference
  `xsh-registry/src/signature/methods.rs:1919 bytes_compare_type`), and
  `:9743` types `Bytes.count_lines` as `Int` and `Bytes.compare` as
  `BytesCompare`.

## Verification

Build (from the lane worktree, `MAIN=/Users/josh/repos/laputa-systems/transfusion`):

```sh
mkdir -p .work/home .work/tmp
env HOME="$PWD/.work/home" TMPDIR="$PWD/.work/tmp" XDG_CACHE_HOME="$MAIN/.work/cache" \
    TRANSFUSION_CACHE="$MAIN/.work/cache" TRANSFUSION_TMP="$PWD/.work/tmp" \
    TRANSFUSION_DEV_STORE="$MAIN/.work/cache/devbuild" BLOOD_COLOR=never \
    SDKROOT=/Applications/Xcode.app/Contents/Developer/Platforms/MacOSX.platform/Developer/SDKs/MacOSX.sdk \
    sh bootstrap/buildlib-tasks build.xsh run apps/build
```

Store HIT identity `23bbda29…`; `apps/build` rc=0.

- `xsht check` on `core/comm.xsh`, `core/join.xsh`, `core/wc.xsh`: rc=0,
  `3 files ... 0 diagnostics`.
  Negative controls: `Int.compare(b"a")` → `check.unknown-method` (`unknown method
  compare on Int`); `let e: Int = (b"a".compare(b"b")).equal` → `check.type-mismatch`
  (`expected Int, found Bool`).
- Direct probe run of 19 `compare`/`count_lines` edge cases (empty, equal,
  differing byte, differing after `\n`, shorter left/right prefix, newline vs
  non-newline, trailing `\n`, blank lines, `\r\n`) against reference `.work/ref/xsh`:
  stdout and exit code identical.
- Spot runs from `.work/xsh-ref`: `xsh core/comm.xsh a b`, `xsh core/join.xsh a b`,
  `xsh core/wc.xsh -l a` match reference output and exit code 0.
- `apps check` via stage4: `"ok":true`, `"diagnostics":[]` (0 diagnostics).
- `test bxsh` via stage4: 423 passed, 0 failed, 0 skipped, rc=0.
- Oracles (`scripts/oracle.py verify` with `--sanitize-receipts`):
  - s1: 7/7 match, `problems: []`
  - x12a: 2/2 match, `problems: []`
  - argv: 12/12 match, `problems: []`

### Targeted frontier (`scripts/frontier.py run`, `--jobs 1 --timeout 300 --memory-mb 8192`)

Command per file (`--file <path>`, `--baseline $MAIN/apps/bxsh/compat/frontier/baseline.json`,
`--source $MAIN/.work/xsh-ref`, candidate dirs `.work/chain/out`). Protected
baseline count 12,116.

| File | Before (baseline `frontier.tsv.gz`) | After matched | After differ | protected in_scope / matched / regressed |
| --- | --- | --- | --- | --- |
| `core/tests/test-uu-comm.xsh` | 7 passed, 36 passed→failed, 1 skipped | 44/44 (43 passed, 1 skipped) | 0 | 8 / 8 / `[]` |
| `core/tests/test-uu-join.xsh` | 10 passed, 32 passed→failed, 1 failed→failed, 1 skipped | 42/44 (41 passed, 1 skipped) | 2: 1 passed→failed `test_uu_join_non_unicode` (`spawn: raw byte argv does not support stdin redirection`); 1 host-blocked/failed `test_uu_join_join_non_utf8_paths` (reference also failed, unchanged) | 11 / 11 / `[]` |
| `core/tests/test-uu-wc.xsh` | 19 passed, 38 passed→failed, 2 skipped | 58/59 (56 passed, 2 skipped) | 1: `test_uu_wc_files0_from_dir` (`redirection: stdin path is not a regular file`) | 21 / 21 / `[]` |

Totals in the three files: comm 36→0 passed-to-failed, join 32→1, wc 38→1;
`problems: []` and `protected.regressed: []` in all three runs.

### Extra targeted run (other `compare`/`count_lines` users, same options, 7 files)

`test-bb-comm.xsh` (8/8 passed, was 8 failed), `test-comm.xsh` (10/10 passed, was
8 failed / 2 passed), `test-gnu-join.xsh` (1/1 passed, was 1 failed),
`test-bb-wc.xsh` (5/5 passed, was 2 failed / 3 passed), `test-join.xsh`
(9 passed vs 10 before; remaining `test_join_non_utf8_separator` fails on
`spawn: raw byte argv does not support stdin redirection`, plus reference-failed
`test_join_non_utf8_file_names`), `test-wc.xsh` (21 passed + 1 skipped vs 7 passed
before; remaining `test_wc_sparse_totals_and_alignment_overflow` fails with
pre-existing `load.file-not-found` in a temp script path), `test-gnu-wc.xsh`
(3 passed + 1 skipped vs 1 passed before; remaining `files0_log`,
`parallel_log`, `total_log` fail on stdin/stdout/load issues distinct from
`count_lines`). Overall 59/65 matched, protected in_scope 15 / matched 15 /
regressed `[]`.

## Standards

`standards select --base 51fcf321` selects `typed-values` on
`apps/bxsh/src/checker.blood` because the added lines extend the existing
string-keyed method/record dispatch (`member == "compare"`,
`name == "BytesCompare"`). Skip: `member` and `name` are parsed XSH standard
library identifiers dispatched by the existing `std_method_result` /
`add_builtin_record_fields` tables across the whole file; this change adds one
arm to that existing dispatch (and a typed record for its result) rather than a
new closed string field or a decision on error text.

## Gaps

- `test_uu_join_non_unicode`, `test_join_non_utf8_separator` need raw byte argv
  with stdin redirection (`spawn: raw byte argv does not support stdin redirection`).
- `test_uu_wc_files0_from_dir` needs stdin redirection from a directory
  (`redirection: stdin path is not a regular file`).
- `test_wc_sparse_totals_and_alignment_overflow` and `test_gnu_wc_wc_total_log`
  hit a pre-existing temp-script `load.file-not-found` path issue.
