# Consolidation slice 1 — delete zero-caller `libs/` packages and formats units

Scope: **macOS arm64 only** (`aarch64-apple-darwin`). Base: `main` `4a46fbea255398772513a17ae7c35f4bbcede47`,
branch `lane/delete-dead-libs`, worktree `<WT>`. The branch merges `origin/main` `26326727`
(`fix(bxsh): sign-extend stat dev/rdev to match XSH`, merge commit `cabf774f`) before the final
gate; the deletion and test commits are `c98d58e4` and `86750098`. Toolchain: promoted Blood v0.0.25
(`apps/build` dev-store HIT identity `4146322fddf656edc823cf824b7d0e214b8c72ed44dd3f84c5a7330d8b342aeb`).
No pins (`locks/`, `upstream/`, `provenance/`), `scripts/`, `build.xsh`, `docs/roadmap.md`, `TODO.md`
or `apps/` production source was changed. Historical receipts (`TRF-10..13`) are kept as history.
Paths below are sanitized: `<WT>` is the lane worktree, `<MAIN>` the main checkout, `<CACHE>` the shared
`.work/cache`.

This is the deletion-first slice 1 requested by owner steering (2026-12-28 04:00Z): delete unused
implementations rather than porting or adapting them. It executes the zero-caller items from
`receipts/consolidation-inventory/README.md` and `inventory.tsv`.

## Caller probes (re-run before deleting; `rg` over `apps/`, `libs/`, `scripts/`, `build.xsh`, `benchmarks/`, `docs/`)

Probe pattern per package (negative lookbehinds exclude donor `std.<name>.` references; `api_data.blood` and
`xsht_tool_data.blood` carry XSH builtin documentation strings, not Blood references):

```sh
rg -n -P '(?<!std\.)(?<![A-Za-z0-9_.])bytes\.' apps/bxsh/src apps/bxsht/src apps/bxsh/tests libs benchmarks --glob '*.blood'
rg -n -P '(?<!std\.)(?<![A-Za-z0-9_.])collections\.' apps/bxsh/src apps/bxsht/src apps/bxsh/tests libs benchmarks --glob '*.blood'
rg -n -P '(?<!std\.)(?<![A-Za-z0-9_.])hash\.' apps/bxsh/src apps/bxsht/src apps/bxsh/tests libs benchmarks --glob '*.blood'
rg -n -P '(?<!std\.)(?<![A-Za-z0-9_.])numeric\.' apps/bxsh/src apps/bxsht/src apps/bxsh/tests libs benchmarks --glob '*.blood'
rg -n -P '(?<!std\.)(?<![A-Za-z0-9_.])time\.' apps/bxsh/src apps/bxsht/src apps/bxsh/tests libs benchmarks --glob '*.blood'
rg -n -P '(?<!std\.)(?<![A-Za-z0-9_.])proc\.' apps/bxsh/src apps/bxsht/src apps/bxsh/tests libs benchmarks --glob '*.blood'
rg -n -P '(?<!std\.)(?<![A-Za-z0-9_.])fsroot\.' apps/bxsh/src apps/bxsht/src apps/bxsh/tests libs benchmarks --glob '*.blood'
rg -n -P '(?<!std\.)(?<![A-Za-z0-9_.])formats\.(parse_table|glob_matches|groups_of|touched|report|parse_json|encode_json|json_|Regex|Json|Table)' apps libs scripts benchmarks --glob '*.blood'
rg -n '\bformats\.' apps libs scripts benchmarks --glob '*.blood' --glob '*.xsh' | rg -v 'api_data\.blood|xsht_tool_data\.blood'
rg -n '\bunicode\.' apps libs --glob '*.blood'
rg -n 'libs/' docs README.md AGENTS.md
```

Observed results:

- `bytes`, `collections`, `hash`, `numeric`, `time`, `proc`, `fsroot`: **zero** Blood package references in
  `apps/bxsh/src`, `apps/bxsht/src`, `apps/bxsh/tests`, `libs/`, `benchmarks/`. Remaining hits are (a) local
  variables named `bytes`/`numeric` (`bytes.len`, `numeric.len()`), (b) XSH source strings inside tests that
  exercise the XSH builtin modules `bytes.*`, `hash.*`, `time.*`, `formats.*` (evaluator-side, not the `libs/`
  packages), and (c) the deleted files' own internal code/comments.
- `formats.` in all `apps/`/`libs/`/`scripts/` Blood/XSH source: only 16 `evaluator.blood` references, all
  `formats.Ini*` / `formats.ini_encode` / `formats.ini_decode` (lines 6555–6644, 10025, 10040). No references to
  `formats.parse_table`, `formats.glob_matches`, `formats.groups_of`, `formats.touched`, `formats.report`,
  `formats.Regex`, `formats.Json` or `formats.Table` outside `libs/formats/{table,json,regex}.blood` themselves.
- `unicode.` in `apps/`/`libs/`: `libs/formats/ini.blood:89` (kept) and the deleted `libs/formats/table.blood`
  (removed); no direct app references. `libs/unicode` is retained because `ini.blood` calls
  `unicode.decode_scalar`.
- `libs/` in `docs/`, `README.md`, `AGENTS.md`: only generic layout/wiring text
  (`docs/roadmap.md:48`, `docs/toolchain.md:150-157`, `docs/blood-corpus.md:26`); **no doc names a deleted
  package** and no doc edit is required.
- `apps/bxsh/package.blood` `deps: [Dep { name: "formats", caps: [] }]` is unchanged (verified `git diff` empty).
- `scripts/bootstrap-chain.sh` is unchanged: its `libs/*` directory glob stages only real directories with a
  regular `package.blood`; after deletion it stages `libs/formats` and `libs/unicode`, writing
  `Workspace { members: ["libs/*", "bxsh", "bxsht"] }` and hashing four manifests (`bxsh`, `bxsht`,
  `formats`, `unicode`) instead of eleven.

## Files deleted (exact list)

Packages (whole directories, 14 files):

| Path | LOC | Bytes | Production LOC/B | Inline tests LOC/B (tests) |
| --- | ---: | ---: | ---: | ---: |
| `libs/bytes/bytes.blood` | 139 | 4,692 | 87 / 2,904 | 52 / 1,788 (4) |
| `libs/bytes/package.blood` | 7 | 196 | 7 / 196 | 0 (0) |
| `libs/collections/collections.blood` | 286 | 9,968 | 193 / 6,151 | 93 / 3,817 (4) |
| `libs/collections/package.blood` | 7 | 201 | 7 / 201 | 0 (0) |
| `libs/hash/hash.blood` | 94 | 4,097 | 58 / 1,926 | 36 / 2,171 (2) |
| `libs/hash/package.blood` | 7 | 242 | 7 / 242 | 0 (0) |
| `libs/numeric/numeric.blood` | 283 | 13,107 | 184 / 7,417 | 99 / 5,690 (5) |
| `libs/numeric/package.blood` | 7 | 229 | 7 / 229 | 0 (0) |
| `libs/time/time.blood` | 305 | 11,807 | 142 / 5,315 | 163 / 6,492 (4) |
| `libs/time/package.blood` | 7 | 214 | 7 / 214 | 0 (0) |
| `libs/proc/proc.blood` | 911 | 33,947 | 576 / 19,749 | 335 / 14,198 (13) |
| `libs/proc/package.blood` | 7 | 265 | 7 / 265 | 0 (0) |
| `libs/fsroot/fsroot.blood` | 2,052 | 83,743 | 1,081 / 43,189 | 971 / 40,554 (10) |
| `libs/fsroot/package.blood` | 7 | 245 | 7 / 245 | 0 (0) |

Zero-caller units inside `libs/formats/` (3 files):

| Path | LOC | Bytes | Production LOC/B | Inline tests LOC/B (tests) |
| --- | ---: | ---: | ---: | ---: |
| `libs/formats/json.blood` | 1,338 | 43,870 | 862 / 27,602 | 476 / 16,268 (7) |
| `libs/formats/regex.blood` | 1,236 | 42,259 | 922 / 31,175 | 314 / 11,084 (7) |
| `libs/formats/table.blood` | 552 | 18,249 | 348 / 10,280 | 204 / 7,969 (6) |

Total deleted: **17 files, 7,245 LOC / 267,331 bytes** — production **4,502 LOC / 157,300 B** (4,453 LOC /
155,708 B in sources plus 7 manifests at 49 LOC / 1,592 B) and inline tests **2,743 LOC / 110,031 B (62 tests)**.
`table` was confirmed zero-caller (`formats.parse_table`/`glob_matches`/`groups_of`/`touched`/`report` have no
callers); the XSH `table.print()`/`fields()` builtin path lives in `apps/bxsh/src/evaluator.blood` and is
untouched.

Kept and why:

- `libs/formats/ini.blood` (1,322 LOC / 47,604 B, 6 inline tests): live XSH `ini.decode`/`ini.encode`
  implementation through `evaluator.blood` `formats.Ini*`; no donor INI parser.
- `libs/formats/package.blood` (now 7 LOC / 214 B): manifest retained; doc comment updated to describe the
  remaining INI helper (was 8 LOC / 319 B). Package fields (`name`/`src`/`caps`) unchanged.
- `libs/unicode/unicode.blood` (744 LOC / 26,866 B, 7 inline tests) + `libs/unicode/package.blood`
  (7 LOC / 229 B): required by `libs/formats/ini.blood:89` (`unicode.decode_scalar`).
- `apps/` code untouched, including the dead `apps/bxsh/src/x12a_proc.blood` (separate evaluator lane).

## Before / after LOC and bytes

Measured with `wc -l -c` on base `4a46fbea` and after the deletions (with the formats manifest doc edit):

| Metric | Before | After (this slice) | Delta |
| --- | ---: | ---: | ---: |
| Files under `libs/` | 21 | 4 | −17 |
| Total LOC under `libs/` | 9,326 | 2,080 | **−7,246** |
| Total bytes under `libs/` | 342,349 | 74,913 | **−267,436** |
| Production LOC / bytes (deleted units only) | 4,502 / 157,300 | 0 | −4,502 / −157,300 |
| Inline test LOC / bytes (deleted units only) | 2,743 / 110,031 | 0 | −2,743 / −110,031 |
| Workspace members (check `packages`) | 11 (`bxsh`, `bxsht`, `bytes`, `collections`, `formats`, `fsroot`, `hash`, `numeric`, `proc`, `time`, `unicode`) | 4 (`bxsh`, `bxsht`, `formats`, `unicode`) | −7 |
| `libs/` kept files | `formats/{ini,json,regex,table,package}.blood`, `unicode/{unicode,package}.blood` | `formats/{ini,package}.blood`, `unicode/{unicode,package}.blood` | — |

After merging main `c6ee2a63` (which landed the independent `libs/compress` and `libs/xz` packages from
other lanes), `libs/` has 17 files / 5,333 LOC / 199,686 bytes as staged: `compress/{bzip2,compress}.blood` +
manifest (1,253 LOC / 41,973 B), `xz/` (1,960 LOC / 77,494 B, includes LICENSE/README/PROVENANCE), and the
retained `formats/ini.blood` + `formats/package.blood` + `unicode/*`; the seven deleted packages and the
three deleted formats units stay absent. Final-tree check `packages` is
`["bxsh", "bxsht", "compress", "formats", "unicode", "xz"]`.

Files added outside `libs/`: `apps/bxsh/tests/libs_bytes_contract_tests.blood` (60 LOC / 2,573 B) and this
receipt. No pins, locks, scripts or `apps/` production code changed.

## Test inventory before / after

Inline tests under `libs/` (all six-kind retirements recorded):

| Deleted unit | Inline tests retired | Replacement coverage (donor / bxsh tests) |
| --- | --- | --- |
| `libs/bytes` | 4: `compare is unsigned lexicographic`, `eq and prefix suffix`, `ascii and trim`, `byte index lookups` | **Ported unchanged as cases** to `apps/bxsh/tests/libs_bytes_contract_tests.blood::libs_bytes_contract_std_bytes_matches_retired_package` (donor `std.bytes.cmp`, `eq`, `starts_with`, `ends_with`, `is_ascii`, `trim_ascii`, `find_byte_opt`, `rfind_byte` plus a 3-line bounds-checked `byte_at` helper; sign-boundary `0x7f < 0x80`, `0xff > 0x00`, non-ASCII trim negative control retained). Donor tests: `upstream/blood/std/bytes_tests.blood` (`bytes.eq covers lengths...`, `find, rfind, rfind_byte...`, `find_non_ascii, is_ascii...`, `seeded starts_with, ends_with...`), `upstream/blood/std/bytes/ops_tests.blood` (`byte comparison stops at the first unequal unsigned lane...`, `find_byte, find_byte2, and find_byte3...`). XSH builtin tests: `apps/bxsh/tests/bytes_native_tests.blood`, `frontier_lower_c_tests.blood::frontier_lower_c_generic_coalesce_and_bytes_trim`, `runtime_methods_tests.blood::runtime_methods_string_number_and_bytes_families`. |
| `libs/collections` | 4: `compare and ordering`, `prefix suffix and ascii trim`, `split and join`, `byte indexing and buffers` | Donor: `std/text_tests.blood` (`join, repeat, and replace handle edge cases...`, `split_views and lines_views match the owned splits...`, `trim views match the owned trims...`, `cmp matches byte order across every word and half-word boundary`), `std/bytes_tests.blood`, `std/slice_tests.blood`, `std/vec_tests.blood`. bxsh: `frontier_lower_c_tests.blood::frontier_lower_c_generic_coalesce_and_bytes_trim`, `regress_fix_runtime_tests.blood::regress_runtime_str_whitespace_helpers_split_unicode_space`, `runtime_methods_tests.blood::runtime_methods_string_number_and_bytes_families`. |
| `libs/hash` | 2: `sha256 published vectors`, `sha256 verify and wrong digest rejection` | Donor: `upstream/blood/std/crypto/sha256_tests.blood` (`one-shot sha256, sha384, and Sha384 streaming/wipe match FIPS 180-4 vectors...`, `SHA-256, SHA-384, and SHA-512 match OpenSSL vectors and streaming parity...`), `std/hash_tests.blood`. bxsh XSH builtin tests: `frontier_std_module_members_tests.blood::frontier_std_module_members_hash_vectors_and_files` (sha256 vectors, `verify_file` mismatch/format negatives), `bytes_native_tests.blood::bytes_native_literal_roundtrips_lexer_constants_ir_and_eval`. |
| `libs/numeric` | 5: `format boundaries`, `parse canonical round trips`, `parse rejects malformed and overflow`, `checked arithmetic`, `wrapping and saturating arithmetic` | Donor: `std/num_tests.blood` (`checked add and sub and i64 saturating add handle boundaries`, `signed wrapping_neg...`, `u8 and u16 isqrt...`), `std/parse_tests.blood`, `std/text_tests.blood` (formatting). bxsh: `runtime_std2_tests.blood::runtime_std2_numeric_long_double`, `frontier_parse_tests.blood::frontier_parse_numeric_token_values`, `runtime_methods_tests.blood::runtime_methods_string_number_and_bytes_families`. |
| `libs/time` | 4: `epoch and conversions`, `leap years`, `rfc3339 subset`, `duration and monotonic pure` | Donor: `std/time_tests.blood` (`parse_rfc3339 leap years, month/day bounds, and RFC 3339 section 5.7 leap seconds`, `parse_rfc3339 and format_rfc3339 round-trip i64.MIN and i64.MAX boundaries`, `parse_rfc3339 validates each field...`), `std/sys_time_tests.blood` (`Clock.Live reads the host's epoch time and a monotonic clock that moves`). bxsh: `runtime_std_tests.blood::runtime_std_json_time_bytes_methods`, `runtime_std_tests.blood::runtime_std_time_measure_and_wait_timeout`, `checker_effect_bounds_tests.blood::checker_effect_bounds_genuine_time_effects_stay_refused`, `regress_fix_checks_tests.blood::regress_fix_checks_effect_bound_allows_pure_time_constructor`. |
| `libs/proc` | 13: malformed pre-spawn validation; missing program/bad cwd; wide argv + stdout/stderr/exit; cwd/env overrides; signal vs nonzero; timeout; raw-byte large capture; bidirectional pipes; cancellation prevents spawn; cancellation interrupts wait; abort TERM-ignoring child; closed stdin pipe; SIGTERM→SIGKILL supervision | Donor: `std/process_batch_tests.blood` (`run_batch reports a SIGKILLed child as Exit.Signal, never as success`, `run_batch kills a child past its budget and reports the signal`, `run_batch timeout kills child promptly even if grandchild holds pipe open`, `8-way load leaks zero file descriptors and zero zombie children`, `run_batch fails NotFound...`), `std/sys_host_tests.blood` (`process names its own program...`, `EPIPE maps to IoKind.BrokenPipe...`), `std/tasks_timeout_tests.blood`, `std/tasks_fork_cleanup_tests.blood`. bxsh: `runtime_signals_tests.blood` (kill probe/errors/hooks), `run_pipes_tests.blood` (`run_pipes_basic_capture_status_and_sigpipe`, `run_pipes_forms_errors_and_redirections`, `run_pipes_fd_duplication_status_and_usage`), `frontier_spawn_wait_tests.blood::frontier_spawn_wait_runtime_semantics`, `frontier_spawn_wait_handle_liveness_and_errors`, `streams_lower_tests.blood::streams_lower_spawn_run_redirections`, `regress_fix_runtime_tests.blood::regress_runtime_process_run_feeds_large_stdin_whole`, `regress_runtime_stream_timeout_keeps_its_error_kind_and_message`. |
| `libs/fsroot` | 10: lexical escapes; symlink escapes + missing typed errors; metadata kinds/sizes/modes; directory creation modes; atomic publish with explicit modes; copy file; deterministic bounded walk; tree digest; partial-failure cleanup; unreadable denied errors | Donor: `std/fs_ops_tests.blood` (`walk_dir lists a tree depth first in name order with depth and kind`, `walk_dir lists cyclic and dangling symlinks without following them and handles trailing slash`, `write_atomic cleans up temp files on failure and replaces symlinks without touching target`, `remove_all deletes depth-260 directory tree with bounded open DirFds...`, `DirFd open_dir_nofollow...`, `replace_file creates new files 0600 and preserves existing regular file modes`), `std/path_tests.blood`. bxsh: the wired XSH `FsRoot` builtin is covered by `frontier_std_module_more_tests.blood::frontier_std_module_more_fs_methods_and_roots`, `frontier_unix_path_tests.blood` (`frontier_unix_path_path_absolute_and_cpu_features`, `frontier_unix_path_identity_fd_pty_and_negative_controls`). Note: rooted confinement semantics remain unique to the evaluator's wired FsRoot implementation; this dead parallel `libs/fsroot` is not the tested implementation. |
| `libs/formats/json.blood` | 7: reference subset; escapes/unicode; float roundtrip; malformed coordinates; duplicate/depth; typed RunPage; typed needs/release | Donor: `std/json_tests.blood` (`strings decode, validate UTF-8 and hex escapes...`, `Value decodes leaves...`, `MAX_DEPTH 128 and 129 hold across skip_value...`, `Pull.with_surrogates enforces Reject...`), `std/json_derive_tests.blood`. bxsh XSH builtin tests: `runtime_std_tests.blood::runtime_std_json_time_bytes_methods`, `repomod_runtime_tests.blood::repomod_runtime_json_encode_and_toml_decode`, `frontier_lower_b_tests.blood::frontier_lower_b_shlex_and_json_modules`. |
| `libs/formats/regex.blood` | 7: release tag pattern/capture; group name pattern; strict anchors/unanchored search; capture no-match/unmatched; dot/classes/escapes; alternation/quantifiers/laziness; malformed/unsupported typed errors | Donor: `upstream/blood/pkg/regex/re2_vectors_tests.blood`, `regex_pcre_tests.blood`, `posix_dialect_tests.blood`, `v014_parity_tests.blood`, `compile_options_tests.blood`. bxsh XSH builtin tests: `runtime_regex_tests.blood` (`runtime_regex_value_methods_known_answers`, `runtime_regex_engine_flags_and_classes_known_answers`, `runtime_regex_method_negative_controls`), `frontier_lower_c_tests.blood::frontier_lower_c_regex_byte_captures`, `repomod_exec_tests.blood::repomod_exec_regex_replace_captures`, `repomod_runtime_tests.blood::repomod_runtime_unicode_regex_flags_and_captures`. |
| `libs/formats/table.blood` | 6: byte-exact glob with `*` crossing `/`; example table parse/groups; two groups/first match/table order; whitespace/comments/unicode/last-line dash; missing/malformed group errors; malformed rules/globs/undeclared groups | No donor table grammar. Closest XSH builtin coverage lives in the evaluator path: `runtime_std_tests.blood`, `frontier_std_module_more_tests.blood` (INI/x12a), `checker_strict_tests.blood::checker_strict_parser_operator_diagnostics` (`table.print` check), `x12a_tests.blood` (`fields()` splits); the retired `formats` table/glob unit had no callers and no direct XSH table consumer in this tree. |

Totals: 12 libs implementation files carried **75 inline tests** (26 TRF-10 + 10 TRF-11 + 13 TRF-12 + 26 TRF-13).
After this slice: **13 inline tests remain under `libs/`** (`formats/ini.blood` 6 + `unicode/unicode.blood` 7; total 13), **62 retired**, and **1 new bxsh test** ports the four `libs/bytes` cases.
`stage4 --json test formats -k 'formats.'` before: 26 picked/26 passed; after: **6 picked/6 passed** (all `formats.ini`
names, see below). `stage4 --json test unicode -k 'unicode.'`: **7 picked/7 passed**.

New test file: `apps/bxsh/tests/libs_bytes_contract_tests.blood` (60 LOC / 2,573 B) with
`libs_bytes_contract_std_bytes_matches_retired_package` asserting the four retired `libs/bytes` cases against
donor `std.bytes` (including `\xff > \x00`, `\x7f < \x80`, `caf\xc3\xa9` not ASCII, `b"\xa0x\xa0"` untrimmed,
and `byte_at(b"\xc3\xa9", 1) == 169`).

## Commands and results

All build/test/gate commands were run from `<WT>` with the shared verified store (`<Cache>` = `<MAIN>/.work/cache`):

```sh
mkdir -p .work/home .work/tmp
env HOME="$PWD/.work/home" TMPDIR="$PWD/.work/tmp" XDG_CACHE_HOME=<CACHE> \
    TRANSFUSION_CACHE=<CACHE> TRANSFUSION_TMP="$PWD/.work/tmp" \
    TRANSFUSION_DEV_STORE=<MAIN>/.work/cache/devbuild BLOOD_COLOR=never \
    sh bootstrap/buildlib-tasks build.xsh run apps/build
ENTRY=$(awk '$1 == "dev-store" && $2 == "HIT" { print $3 }' .work/chain/logs/dev-apps-build.log | tail -n 1)
STD_STORE="$PWD/.work/chain/dev-std-store"
DB="$PWD/.work/chain/db-after-check"
(cd .work/chain/apps-ws && env BLOOD_STD_STORE="$STD_STORE" BLOOD_OBJ_CACHE=0 \
    BLOOD_NO_VERDICT_CACHE=1 BLOOD_COLOR=never HOME="$PWD/../home" TMPDIR="$PWD/../tmp" \
    "$ENTRY/stage4" --db "$DB" --json check)
(cd .work/chain/apps-ws && env BLOOD_STD_STORE="$STD_STORE" BLOOD_OBJ_CACHE=0 \
    BLOOD_NO_VERDICT_CACHE=1 BLOOD_COLOR=never HOME="$PWD/../home" TMPDIR="$PWD/../tmp" \
    "$ENTRY/stage4" --db "$DB" --json test formats -k 'formats.')
```

- `apps/build`: rc 0, `dev-store HIT` identity `4146322fddf656edc823cf824b7d0e214b8c72ed44dd3f84c5a7330d8b342aeb`
  (verified store HIT, no rebuild of the chain; 79 s total for xsh 42 s + xsht 18 s + notes).
  Staged workspace after deletion contains only `libs/formats/{ini,package}.blood` and
  `libs/unicode/{unicode,package}.blood`; `workspace.blood` is `Workspace { members: ["libs/*", "bxsh", "bxsht"] }`;
  `apps/bxsh/tests/libs_bytes_contract_tests.blood` is staged.
  Output binaries before the `26326727` merge were byte-identical before/after the deletion
  (pre-merge `apps/build`, 79 s total for xsh 42 s + xsht 18 s + notes):
  - `.work/chain/out/xsh` sha256 `524b102e7fe88ec43c6d41535d5f8b9d6aa24f825fff5658ebcb6126106a5701` (4,048,896 B)
  - `.work/chain/out/xsht` sha256 `580c371464b83d27aa865b2155b41d65ac59e499e3d05e63384a2aa14f2634ec` (4,661,057 B)
  After merging `origin/main` `26326727` (evaluator `stat_dev` sign-extension) and rebuilding
  (70 s):
  - `.work/chain/out/xsh` sha256 `a45977baeae3545a285cdb96e161b31163299d500eea319c3bc392fb751c8187`
  - `.work/chain/out/xsht` sha256 `3936f74635b0a744da385e3c36a43b602f85dcfb1795000520e01e9994cec8ce`
  The merged workspace still stages only `libs/formats/{ini,package}.blood` and
  `libs/unicode/{unicode,package}.blood`.
- `stage4 --json check` (fresh `db-after-check`): exit 0, `ok: true`, `packages: ["bxsh","bxsht","formats","unicode"]`,
  `diagnostics: []`. Baseline check before deletion listed all 11 packages
  (`["bxsh","bxsht","bytes","collections","formats","fsroot","hash","numeric","proc","time","unicode"]`);
  deleted packages are absent from the package list (negative control).
- `stage4 --json test formats -k 'formats.'` (fresh `db-after-formats`): exit 0, `ok: true`, picked **6**,
  passed **6**, failed 0, skipped 0, refused 0 — names:
  `formats.ini decodes globals sections comments and whitespace`,
  `formats.ini decodes quoted values and indented continuations`,
  `formats.ini duplicate keys and key section conflicts match reference coords`,
  `formats.ini encode rejects unrepresentable keys sections nesting and duplicates`,
  `formats.ini encodes documents like the reference writer`,
  `formats.ini syntax errors report expected delimiters headers and coordinates`.
  Baseline `stage4 --json test formats -k 'formats.'` was 26 picked/26 passed (json 7, regex 7, table 6, ini 6);
  after deletion only the six ini tests remain.
- `stage4 --json test formats` (unfiltered, reaching scope): baseline picked 229 (26 formats + 203 bxsh
  HostEffectful tests reaching `formats`) → 228 passed, 1 failed (`bxsh.runtime_hash_unix_fd_info`); after picked
  **209** (6 formats + 203 bxsh) → **208 passed, 1 failed (same pre-existing test)**.
- `stage4 --json test bxsh` (fresh db, uncached): baseline (base `4a46fbea`) picked **377**, executed
  377, passed **376**, failed 1 (`bxsh.runtime_hash_unix_fd_info`); after deletion on the pre-merge tree
  picked **378**, executed 378, passed **377**, failed 1 (same test) — **+1 test**
  (`bxsh.libs_bytes_contract_std_bytes_matches_retired_package`), which passed. After merging
  `origin/main` `26326727`: picked **378**, executed **378**, cached 0, passed **378**, failed **0**,
  skipped 0, refused 0, `ok: true`, exit 0 (`db-merged-bxsh`).
- `stage4 --json test unicode -k 'unicode.'`: 7 picked / 7 passed / 0 failed (`db-merged-unicode`).
- Merged-tree re-verification (`cabf774f`): `stage4 --json check` (`db-merged-check`) exit 0, `ok: true`,
  `packages: ["bxsh","bxsht","formats","unicode"]`, `diagnostics: []`;
  `stage4 --json test formats -k 'formats.'` 6/6 passed; `test unicode -k 'unicode.'` 7/7 passed;
  `test bxsh` 378/378 passed.
- Final merged-tree verification (`23442d72`, after merging main `c6ee2a63`; `apps/build` HIT identity
  `4146322f…`; 50 s): check exit 0, `ok: true`, `packages: ["bxsh","bxsht","compress","formats","unicode","xz"]`,
  `diagnostics: []`; `test formats -k 'formats.'` 6/6 passed; `test unicode -k 'unicode.'` 7/7 passed;
  `test bxsh` 381 picked / 381 executed / **381 passed**, 0 failed (380 on main + the 1 ported test);
  `test compress` refused as ambiguous target (`std.compress.*`, `xz.compress` — compress is main's new lane,
  not this slice). Oracles re-run: s1 7/7, x12a 2/2, argv 12/12 (receipts `ov-final-*`).
- Negative controls:
  - `stage4 --json test collections` → exit 2, `ok: false`, `picked: 0`, `refused: 1`,
    `{"name":"collections","why":"unknown test target"}`.
  - `stage4 --json test bytes` → exit 2, `ok: false`, `picked: 0`, `refused: 1`,
    `{"name":"bytes","why":"ambiguous: std.Gen.bytes, std.Tape.bytes, std.draw.bytes"}` (no workspace member
    named `bytes`).
  - `stage4 --json test formats -k 'formats.'` selects zero json/regex/table tests after deletion.
- Baseline boot failure observed before the merge (not introduced by this lane):
  `bxsh.runtime_hash_unix_fd_info` failed on base `4a46fbea`. Repro: baseline staged workspace
  snapshot (`.work/tmp/apps-ws-baseline`, built from `4a46fbea` before any deletion) gave `picked 377,
  passed 376, failed 1`; running the test's generated XSH script directly with the baseline
  `.work/chain/out/xsh` failed:
  `assert null_info.dev == fs.stat(p"/dev/null")?.dev` → `left: -1964791033`, `right: 2330176263`.
  `fd_info.dev` was signed (`-1964791033`) while `fs.stat(...).dev` was unsigned (`2330176263`); base
  commit `45176c7a` introduced the dynamic comparison. Main `26326727` fixed the evaluator to
  sign-extend `stat dev/rdev`; after merging it, bxsh is 378/378 with 0 failures.

### Oracles (candidate `.work/chain/out`, rebuilt after deletion; re-run on the merged tree)

Run from `<MAIN>` with `--sanitize-receipts`:

```sh
python3 scripts/oracle.py verify --reference-dir <MAIN>/.work/ref --candidate-dir <WT>/.work/chain/out \
  --selection apps/bxsh/parity/selection.tsv --reference-record apps/bxsh/compat/reference/reference-set.json \
  --build-record receipts/oracle/build/reference-build.json --receipt-dir <WT>/.work/tmp/ov-s1 \
  --path-receipts-dir <WT>/.work/tmp/ov-s1/path --out <WT>/.work/tmp/ov-s1.json --sanitize-receipts
python3 scripts/oracle.py verify ... --selection apps/bxsh/parity/x12a-selection.tsv \
  --reference-record receipts/TRF-23/reference-set.json --receipt-dir <WT>/.work/tmp/ov-x12a --out <WT>/.work/tmp/ov-x12a.json
python3 scripts/oracle.py verify ... --selection apps/bxsh/parity/x10cli-argv-selection.tsv \
  --reference-record receipts/TRF-39/argv-reference-set.json --receipt-dir <WT>/.work/tmp/ov-argv --out <WT>/.work/tmp/ov-argv.json
```

Results (pre-merge and merged candidate): **s1 7/7 match**, **x12a 2/2 match**, **argv 12/12 match**; each
`pass: true`, `problems: []`, `warnings: []`, exit 0 (merged receipts `ov-merged-{s1,x12a,argv}.json`).

### Landing gate — 8,636 protected ids

Command (from `<WT>`, candidate rebuilt after merging `origin/main` `26326727`):

```sh
(cd <WT> && env HOME="$PWD/.work/home" TMPDIR="$PWD/.work/tmp" BLOOD_COLOR=never \
  python3 <MAIN>/scripts/frontier.py run --candidate "$PWD/.work/chain/out/xsht" \
  --candidate-xsh "$PWD/.work/chain/out/xsh" --source <MAIN>/.work/xsh-ref \
  --protected-baseline <MAIN>/apps/bxsh/compat/frontier/baseline.json \
  --jobs 8 --timeout 30 --memory-mb 1024 --out-dir "$PWD/.work/tmp/gate")
```

Gate result (first run, `--timeout 30 --memory-mb 1024`, 04:54:15Z–05:20:41Z, 26 min under host load
average ~30 with other lanes' gates running): `protected.count == 8636`, `protected.in_scope == 8636`,
`protected.matched == 8596`, `protected.out_of_scope == 0`, `problems == []`, **`protected.regressed == 40`**
(rc 1). All 40 regressed rows were infrastructure, not behavior diffs:
- 28 `timeout/candidate` ("watchdog expired"): `test-bb-expr::test_bb_expr_expr_works_2459ad09`,
  `test-gnu-chmod::test_gnu_chmod_usage_log`, `test-gnu-cksum::test_gnu_cksum_cksum_log`,
  `test-gnu-expand::test_gnu_expand_expand_log`, `test-gnu-ls::test_gnu_ls_stat_vs_dirent_log`,
  `test-gnu-misc::{test_gnu_misc_basename_log,test_gnu_misc_realpath_log}`,
  `test-gnu-paste::test_gnu_paste_paste_log`, `test-gnu-seq::{test_gnu_seq_seq_log,test_gnu_seq_seq_precision_log}`,
  `test-gnu-sort::test_gnu_sort_sort_debug_keys_log`, `test-gnu-tac::test_gnu_tac_tac_log`,
  `test-gnu-test::test_gnu_test_test_file_log`, `test-gnu-unexpand::test_gnu_unexpand_unexpand_log`,
  `test-syslog-limit::{test_a_busy_sender_survives_churn_by_others,test_sender_table_stays_bounded_under_churn_and_evicts_the_least_recently_used}`,
  `test-uu-chmod::test_uu_chmod_gnu_usage_matrix`, `test-uu-mkdir::{test_uu_mkdir_mkdir_concurrent_creation,test_uu_mkdir_mkdir_concurrent_non_recursive,test_uu_mkdir_umask_compliance}`,
  `test-uu-numfmt-2::test_uu_numfmt_suffixes`, `test-uu-sort-1::test_uu_sort_debug_key_annotations`,
  `test-uu-touch::test_uu_touch_touch_set_date_relative_smoke`,
  `tests/xsh/process-stream-ownership::test_break_reaps_process_stream_before_continuing`,
  `tests/xsh/stream-producers::test_process_stream_is_stopped_before_its_scope_defers`,
  `tests/xsh/within::{test_within_closes_its_deadline_however_the_body_leaves,test_within_reaches_parallel_stages_and_stream_pulls,test_within_timeout_is_not_captured_by_try}`.
- 11 `error/memory-limit` ("memory cap exceeded"): `test-cat::test_cat_preserves_non_utf8_bytes_across_chunks`,
  six `test-uu-fold-2::test_uu_fold_zero_width_*` ids (`bytes_from_file`, `bytes_in_column_mode`,
  `data_line_counts`, `spaces_from_file`, `spaces_in_character_mode`, `spaces_in_column_mode`),
  `dev/tests/test-stdlib-port::{test_the_committed_fixtures_are_identified_by_digest,test_the_unicode_workload_is_restored_when_its_bytes_change}`,
  `tests/xsh/binding-publication-readers::test_self_extension_preserves_every_element_and_snapshot`,
  `tests/xsh/stdlib/streams::test_count_and_group_by_preserve_large_group_counts_and_order`.
- 1 host-time flake: `test-uu-stat::test_uu_stat_date` (`stat -c %z /dev/ptmx` stdout carried the current
  date `2026-12-28 05:14:46... +0000`; reference passed).
`timeouts_excluded == 28`, `refused == 0`, `counts: {matched: 8596, differ: 40}`.
Per the common brief, the full 8,636-id gate was re-run at `--timeout 180 --memory-mb 2048`
(05:21:41Z–05:36:20Z, same `cabf774f` candidate): `protected.count == 8636`, `protected.in_scope == 8636`,
`protected.matched == 8634`, `protected.out_of_scope == 0`, `problems == []`, `protected.regressed` **2**:
- `dev/tests/test-stdlib-port.xsh::test_the_committed_fixtures_are_identified_by_digest`
- `dev/tests/test-stdlib-port.xsh::test_the_unicode_workload_is_restored_when_its_bytes_change`
Both `error/memory-limit` ("memory cap exceeded") at 2048 MB under shared-host load; `counts`:
`matched 8634, differ 2, timeouts_excluded 0, refused 0`.

Single-file re-check at `--jobs 1 --timeout 300 --memory-mb 4096` with `--baseline` (05:36:28Z–05:36:47Z):

```sh
python3 scripts/frontier.py run --candidate <WT>/.work/chain/out/xsht --candidate-xsh <WT>/.work/chain/out/xsh \
  --source <MAIN>/.work/xsh-ref --baseline <MAIN>/apps/bxsh/compat/frontier/baseline.json \
  --file dev/tests/test-stdlib-port.xsh --jobs 1 --timeout 300 --memory-mb 4096 --out-dir <WT>/.work/tmp/gate-stdlib-port
```

Result: rc 0, `protected.count == 8636`, `protected.in_scope == 10`, `protected.matched == 10`,
`protected.regressed == []`, `problems == []` — the two rows close as infrastructure-only, no behavior
regression.

Final-tree gate (branch merged with main `c6ee2a63`, merge commit `23442d72`; candidate rebuilt, xsh
`427dbf85ff568fedea2c921265deb8a2405005d01f13dca448e9cb97cdc18842`, xsht
`a88e8cf3f8590393ee0fbaf53fb8a4f3f23cb672646f714d7015c3879e54e0ab`):

```sh
(cd <WT> && env HOME="$PWD/.work/home" TMPDIR="$PWD/.work/tmp" BLOOD_COLOR=never \
  python3 <MAIN>/scripts/frontier.py run --candidate "$PWD/.work/chain/out/xsht" \
  --candidate-xsh "$PWD/.work/chain/out/xsh" --source <MAIN>/.work/xsh-ref \
  --protected-baseline <MAIN>/apps/bxsh/compat/frontier/baseline.json \
  --jobs 8 --timeout 180 --memory-mb 2048 --out-dir "$PWD/.work/tmp/gate-final")
```

Run 05:39:27Z–05:49:42Z (10 min 15 s): `protected.count == 8636`, `protected.in_scope == 8636`,
`protected.matched == 8634`, `protected.out_of_scope == 0`, `problems == []`, `protected.regressed` **2**
(the same `dev/tests/test-stdlib-port.xsh` memory-limit pair), `counts: {matched: 8634, differ: 2,
timeouts_excluded: 0, refused: 0}`. The pair was then re-run on this same candidate at
`--file dev/tests/test-stdlib-port.xsh --baseline <baseline> --jobs 1 --timeout 300 --memory-mb 4096`
(05:49:47Z–05:50:05Z): rc 0, `protected.count == 8636`, `protected.in_scope == 10`, `protected.matched == 10`,
`protected.regressed == []`, `problems == []` (the 14 `unmatched` rows are the non-protected tests in that
file, expected under `--baseline --file`).

Acceptance summary:
- default 30 s/1024 MB full gate (`cabf774f` candidate): 8,596 matched, 40 infrastructure rows (28 timeout,
  11 memory-limit, 1 host-time flake), 0 behavior diffs; re-run at 180 s/2048 MB: 8,634 matched, 2
  memory-limit rows; those 10 protected ids matched 10/10 at 300 s/4096 MB jobs 1.
- final tree (`23442d72`, main `c6ee2a63` merged): 180 s/2048 MB full gate 8,634 matched, 2 memory-limit
  rows; the same 10 protected ids matched 10/10 at 300 s/4096 MB jobs 1, `regressed: []`, `problems: []`.
No behavior regressions were observed on any run.

## Gaps and follow-ups

- The retired `libs/bytes`, `collections`, `hash`, `numeric`, `time`, `proc`, `fsroot`, `formats/json`,
  `formats/regex` and `formats/table` implementations are gone; any future caller must use the donor `std.*` /
  `pkg/regex` / evaluator builtin paths listed in `receipts/consolidation-inventory/first-slice-proposal.md`
  and the coverage table above. No compatibility shims were added.
- `apps/bxsh/src/x12a_proc.blood` remains dead app-side code (explicitly out of this slice; evaluator lane).
- `libs/formats/ini.blood` and `libs/unicode/` remain as retained owned code; donor INI/Unicode adapter work is
  out of scope for this deletion slice.
- The pre-existing `runtime_hash_unix_fd_info` failure on base `4a46fbea` was fixed by merged main
  `26326727`; no app-test gap remains on this branch (bxsh 381/381 after main `c6ee2a63`'s 3 new tests
  plus the 1 ported test; 378/378 on the `26326727` merge before `c6ee2a63`).
- `stage4 --json test formats` in the promoted v0.0.25 toolchain runs reaching bxsh HostEffectful tests
  (203) in addition to the 6 formats tests; formats-only regression is the `-k 'formats.'` command above.
- All claims are macOS arm64 only; no Linux/musl qualification is claimed.
