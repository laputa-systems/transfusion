# Lane `stdlib-archive` — `archive` module engine

## Scope

macOS arm64 (`aarch64-apple-darwin`) only; no Linux, musl or cross-build claims.
Base main `ec368fa5`; branch `lane/stdlib-archive`; worktree
`.work/wt/stdlib-archive`. Reference source: `$MAIN/.work/xsh-ref` (`crates/xsh-archive/`
and `src/modules/archive/mod.rs`). Candidate binaries built from shared dev-store identity
`23bbda29cabbb774133e1eae8dc5eb7200ef6efbce6c4a430de88f5794247ca0`:

- `xsh` 5,341,840 bytes, SHA-256 `79b3efef5bf3b64713a76edb94bb1307608d6cc101cacb3901b7e14c110c1b7a`
- `xsht` 6,152,609 bytes, SHA-256 `409f6da956839ce88cd106d0b58e8853de2a615647fd4f560cc8edf8f55f7e89`

## Per-file changes (before `ec368fa5` → after)

| File | Before (LOC / bytes) | After (LOC / bytes) | Delta |
| --- | ---: | ---: | ---: |
| `apps/bxsh/src/archive_engine.blood` | new | 2,189 / 91,694 | +2,189 / +91,694 |
| `apps/bxsh/src/evaluator.blood` | 30,949 / 1,273,234 | 31,595 / 1,301,431 | +646 / +28,197 |
| `apps/bxsh/src/checker.blood` | 16,317 / 705,224 | 16,320 / 705,439 | +3 / +215 |
| `apps/bxsh/tests/archive_engine_tests.blood` | new | 116 / 5,058 | +116 / +5,058 |
| `apps/bxsh/tests/repomod_check_display_tests.blood` | 138 / 11,669 | 138 / 11,676 | +0 / +7 |
| `libs/compress/compress.blood` | 257 / 10,806 | 262 / 10,999 | +5 / +193 |

What changed:

- **`archive_engine.blood`** (new): Blood port of the reference `xsh-archive` engine covering
  tar (ustar/GNU/PAX long names, PAX global-header skipping, symlinks/hardlinks, metadata),
  cpio newc, zip central-directory entries (stored/deflated, CRC validation), archive creation
  (tar/cpio; zip creation returns `Unsupported` as in the reference), bounded decompression
  (gzip/bzip2/xz/lzma/zstd through `libs/compress`), limits (`max_output`, `max_entry`,
  `max_entries`), path normalization and escape rejection, and staged root-confined extraction
  with collision/link/special/mode/ownership policies and atomic publication. Error kinds are
  the `ArchErrorKind` enum; `arch_error_kind_name` is the single name adapter used at the XSH
  module boundary.
- **`apps/bxsh/src/evaluator.blood`**: dispatch `archive.list`/`extract`/`create`/`compress`/
  `decompress`/`decompress_bytes` in both module call paths; argument/tag decoding and
  Path/Bytes/Stream[Bytes] source loading; `ArchiveEntry` record construction with Option
  fields (`link_name` included); `ArchiveError` structured results with declared fields
  (`message`, `format`, `entry`, `offset`) plus runtime-only errno/span/call-path slots used
  by the existing HostIo facet comparison and propagated-error traceback reporting; paired
  `call_spans` call-stack tracking; archive HostIo facet classification; and exported engine
  helpers.
- **`apps/bxsh/src/checker.blood`**: archive module results now carry the `ArchiveError` family
  type (so `.Open`, `.Limit`, `.Unsupported`, etc. resolve contextually), and
  `ArchiveError.format` is typed `Option<archive.Format>`.
- **`apps/bxsh/tests/archive_engine_tests.blood`** (new): focused Blood contracts for tar
  create/open/extract round-trip, `max_entries` limit, `../` escape rejection (`Unsafe`),
  zip non-seekable stream (`NeedsSeek`), zip behind gzip (`Unsupported`), and gzip
  decompression bomb limit (`Limit`) versus full decompression.
- **`apps/bxsh/tests/repomod_check_display_tests.blood`**: updated the expected type-mismatch
  detail to `Result[Unit, ArchiveError]` after the checker result-type correction.
- **`libs/compress/compress.blood`**: `xz_decode` preserves the xz decoder's `Truncated`,
  `OutputTooLarge`, and `ChecksumMismatch` classes instead of collapsing every failure to
  `Corrupt`.

## Commands and results

Build (offline shared store HIT):

```sh
MAIN=/Users/josh/repos/laputa-systems/transfusion
env HOME="$PWD/.work/home" TMPDIR="$PWD/.work/tmp" XDG_CACHE_HOME="$MAIN/.work/cache" \
    TRANSFUSION_CACHE="$MAIN/.work/cache" TRANSFUSION_TMP="$PWD/.work/tmp" \
    TRANSFUSION_DEV_STORE="$MAIN/.work/cache/devbuild" BLOOD_COLOR=never \
    SDKROOT=/Applications/Xcode.app/Contents/Developer/Platforms/MacOSX.platform/Developer/SDKs/MacOSX.sdk \
    sh bootstrap/buildlib-tasks build.xsh run apps/build
```

Result: `dev-store HIT` identity `23bbda29…`, `apps/build` rc 0, both binaries built.

Apps check (0 diagnostics):

```sh
ENTRY="$MAIN/.work/cache/devbuild/entries/23bbda29cabbb774133e1eae8dc5eb7200ef6efbce6c4a430de88f5794247ca0"
(cd "$PWD/.work/chain/apps-ws" && env BLOOD_STD_STORE="$PWD/../dev-std-store" BLOOD_OBJ_CACHE=0 \
    BLOOD_NO_VERDICT_CACHE=1 BLOOD_COLOR=never HOME="$PWD/../home" TMPDIR="$PWD/../tmp" \
    "$ENTRY/stage4" --db "$PWD/../db-stdlib-archive-check-final2" --json check)
```

Result: `ok: true`, `diagnostics: []` (0 diagnostics).

Blood tests (`test bxsh`):

```sh
(cd "$PWD/.work/chain/apps-ws" && env BLOOD_STD_STORE="$PWD/../dev-std-store" BLOOD_OBJ_CACHE=0 \
    BLOOD_NO_VERDICT_CACHE=1 BLOOD_COLOR=never HOME="$PWD/../home" TMPDIR="$PWD/../tmp" \
    "$ENTRY/stage4" --db "$PWD/../db-stdlib-archive-test-final2" --json test bxsh)
```

Result: `ok: true`, `picked: 454`, `executed: 454`, `passed: 454`, `failed: 0`, `skipped: 0`, `refused: 0`.

Targeted frontier (`tests/xsh/stdlib/archive.xsh`):

```sh
python3 "$MAIN/scripts/frontier.py" run \
    --candidate "$PWD/.work/chain/out/xsht" --candidate-xsh "$PWD/.work/chain/out/xsh" \
    --source "$MAIN/.work/xsh-ref" \
    --baseline "$MAIN/apps/bxsh/compat/frontier/baseline.json" \
    --jobs 1 --timeout 300 --memory-mb 8192 --file tests/xsh/stdlib/archive.xsh \
    --out-dir "$PWD/.work/tmp/gate-archive-final"
```

- Before (strict-v2 baseline): 21 rows — 19 `outcome/passed-to-failed`, 1
  `host-blocked/failed`, 1 skipped match.
- After: `reference: 21`, `matched: 20` (19 passed, 1 skipped), `differ: 1`
  (`host-blocked/failed`), `protected: {in_scope: 1, matched: 1, regressed: []}`,
  `problems: []`.
- Negative/control rows: `test_archive_extraction_policy_and_budgets` is host-blocked on this
  host for both reference and candidate (the exact-modes assertion
  `fp"{root}/exact-modes/setuid".metadata()?.mode % 4096 == 0o4755` fails on this macOS host);
  frontier's judge never matches host-blocked rows. `test_archive_extract_keeps_an_inherited_set_group_id_bit_with_plain_modes`
  is skipped (Linux-only).

Related targeted frontier on 8 archive-referencing files
(`checker-modules.xsh`, `checker-commands.xsh`, `lowering-coverage.xsh`,
`target-typed-variants.xsh`, `stdlib/fs_root_methods.xsh`, `stdlib/mime.xsh`,
`expression-route-oracles.xsh`, `named-argument-spreading.xsh`):

- `reference: 221`, `matched: 155` (153 passed, 2 skipped), `differ: 52`, `refused: 14`,
  `protected: {in_scope: 153, matched: 153, regressed: []}`, `problems: []`.

Oracles (`scripts/oracle.py verify` against `$MAIN/.work/ref`):

- s1 (`apps/bxsh/parity/selection.tsv`): 7/7 match, `problems: []`.
- x12a (`apps/bxsh/parity/x12a-selection.tsv`): 2/2 match, `problems: []`.
- argv (`apps/bxsh/parity/x10cli-argv-selection.tsv`): 12/12 match, `problems: []`.

## Standards gate self-review

`~/usr/bin/standards select --base ec368fa5` selected `error-model`,
`executable-contracts`, `os-boundaries`, and `typed-values`.
Applied: `ArchErrorKind` enum with one boundary name adapter; `ArchiveError` typed family
results and `Option<archive.Format>` field; explicit symlink/special/collision policy handling,
staged extraction and atomic publish, NUL-terminated FFI path buffers; executable Blood tests
with rejection/limit negative controls; updated type-diagnostic expectation. Delegated review
was not used because this lane brief forbids spawning subagents; the changed diff was reviewed
directly against the selected standards.

## Gaps / follow-ups

- Non-UTF-8 archive member names and source/destination paths are carried as UTF-8 `str`
  inside the engine and decoded lossily at the XSH boundary; the reference preserves raw path
  bytes. No `archive.xsh` row covers non-UTF-8 names.
- Entry format kinds remain internal i64 constants converted to `archive.EntryKind` at the
  module boundary; the closed-set `ArchiveError` kinds are enum-typed.
- Remaining unmatched rows in the broader related-file frontier are pre-existing baseline
  differences in those files, not regressions (`protected.regressed: []`).
