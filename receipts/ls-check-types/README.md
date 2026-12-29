# ls check types — optional literal patterns and `unix.tty_attrs` (ls-check-types)

Scope: **macOS arm64 (`aarch64-apple-darwin`) only**; Linux, musl and ELF are
unqualified and deferred. Production XSH and the frozen reference source
`<MAIN>/.work/xsh-ref` were not modified. `<WT>` is this lane worktree,
`<MAIN>` the main checkout.

## Inputs

| Input | Value |
| --- | --- |
| Lane base | `51fcf3211a8285f1e6ae42faeeccec833467bdf1` (`origin/main`) |
| Compiler identity | `23bbda29cabbb774133e1eae8dc5eb7200ef6efbce6c4a430de88f5794247ca0` (`dev-store HIT`) |
| Candidate binaries | `xsh` 4,828,176 B SHA-256 `bd53fb56267a539dd038c177e0aaa50e8a5776b5d0680178eda3191630075d01`; `xsht` 5,473,409 B SHA-256 `5a15704083d90092407e70773581785e69e5341df3b449213a7b72c005ed728e` |
| Host | Darwin 27.3.0 arm64 (macOS 27.3) |
| Frontier baseline | `<MAIN>/apps/bxsh/compat/frontier/baseline.json` strict-v2, **12,116** protected ids, SHA-256 `cbeb06f54925aef17f6be107c2a1cd6283d3a5818f43b14066d418879b203cf8` |

Build (offline shared verified store):

```sh
env HOME="$PWD/.work/home" TMPDIR="$PWD/.work/tmp" \
    XDG_CACHE_HOME=<MAIN>/.work/cache TRANSFUSION_CACHE=<MAIN>/.work/cache \
    TRANSFUSION_TMP="$PWD/.work/tmp" TRANSFUSION_DEV_STORE=<MAIN>/.work/cache/devbuild \
    BLOOD_COLOR=never SDKROOT=/Applications/Xcode.app/Contents/Developer/Platforms/MacOSX.platform/Developer/SDKs/MacOSX.sdk \
    sh bootstrap/buildlib-tasks build.xsh run apps/build
```

## Root cause

1. **Checker rejected literal match patterns against optional scrutinees.**
   `core/ls.xsh:3318` matches `quiet_match(style, TIME_STYLE_NAMES)` whose
   declared return type is `Str?`; the four `"…" => ["…", "…"]` arms are
   string literal patterns against `Option[Str]`. The reference checker
   accepts `T` against `Optional[T]` (`Type::matches_expected` rules
   `(actual, Optional(expected)) => actual.matches_expected(expected)` and
   `(Null, Optional(_)) => true`) and checks literal patterns with
   `expect_type(value_ty, &actual)`. The candidate `Checker.pattern` compared
   the literal type directly with `ty_eq(p, ty, lit)`, so `Str?` != `Str`
   emitted `err[check.type-mismatch]: expected Str, found Str?` at four arms.
   The runtime already implemented optional literal matching (lowerer emits
   `OP_EQ`, evaluator unwraps `VK_OPTION` on either side), so the rejection was
   check-only.
2. **`unix.tty_attrs` had no runtime handler.** With the check clean,
   `ls.xsh` still failed at startup in `stdout_is_tty()` →
   `unix.tty_attrs(1)` with `bxsh.unsupported: unsupported module call
   unix.tty_attrs`. The candidate evaluator had no `tty_attrs` dispatch
   branch, even though the checker typed it and `api_data` listed it.

## Changes

- `apps/bxsh/src/checker.blood`: added `pattern_subject_unwrap` (strips
  `TY_OPTION` layers) and `pattern_literal_fits` / `pattern_string_fits`
  (unwrap the scrutinee before comparing literal types; string literal
  patterns still accept `Path`). Applied to literal pattern checks in
  `Checker.pattern`: fstring/pathfmt, bytes literal, int/float, bytes and
  string literals, and bool patterns.
- `apps/bxsh/src/evaluator.blood`: added `unix.tty_attrs(fd)` dispatch using
  `ioctl` `TIOCGETA` (Darwin `0x40487413`, Linux `TCGETS` `0x5401`) and
  `xa_unix_tty_attrs_result`, decoding the termios struct into the
  `UnixTtyAttrs` record (`iflag`, `oflag`, `cflag`, `lflag`, `line`, `ispeed`,
  `ospeed`, `echo`, `raw`, `crnl`, `control_chars`) and returning an error
  result with the host errno for non-terminal descriptors, matching the
  reference `modules/unix.rs` semantics.
- `apps/bxsh/tests/repomod_check_typing_tests.blood`: new
  `repomod_typing_match_optional_literal_patterns` covering optional `Str?`,
  `Int?`, `Bool?`, `Bytes?`, `Path?` literal arms plus negative controls for
  type-mismatched literals.
- `receipts/ls-check-types/{README.md,verify-s1.json,verify-x12a.json,verify-argv.json}`.

## Before / after

### Direct checks

| Probe | Before | After |
| --- | --- | --- |
| `xsht check core/ls.xsh` (in `.work/xsh-ref`) | exit 2, 4 `check.type-mismatch` diagnostics (3319:16, 3320:16, 3321:11, 3322:14) | exit 0, 0 diagnostics |
| `xsht check core/tests/test-uu-ls-{1,2,3}.xsh`, `test-ls.xsh`, `test-gnu-ls.xsh` | blocked by `core/ls.xsh` check | exit 0, 0 diagnostics each |
| `xsh core/ls.xsh -1` / `-la` / `--time-style=full-iso -l a.txt` / `--time-style=iso -l a.txt` | exit 4 `bxsh.unsupported: unsupported module call unix.tty_attrs` | exit 0; `-la` stdout diff against reference `xsh` is empty (`diff` exit 0) |
| `xsht test --exact-id` on 4 ls tests (`test_uu_ls_invalid_flag`, `test_uu_ls_quoting_ls_quoting_space`, `test_ls_lists_names_sorted_one_per_line`, `test_ls_directory_operands_and_headers`) | blocked | 3/3 then 1/1 `ok` |

### Apps and bxsh

- `stage4 --json check` in `apps-ws`: `ok true`, `diagnostics: []`.
- `stage4 --json test bxsh` in `apps-ws`: `ok true`, `passed 424`, `failed 0`,
  `skipped 0`, `refused 0` (includes the new test).

### Oracles

| Selection | Result | Receipt |
| --- | --- | --- |
| s1 | 7/7 match, `problems: []` | `verify-s1.json` |
| x12a | 2/2 match, `problems: []` | `verify-x12a.json` |
| argv | 12/12 match, `problems: []` | `verify-argv.json` |

### Targeted frontier (strict-v2 baseline 12,116 protected ids)

Baseline `frontier.tsv.gz` before this lane over the five ls test files: **297
rows**, **20 match** (protected), **277 differ** (212 rows whose detail cites
`check.type-mismatch`, 64 other assertion failures, 1 timeout).

After, per-file targeted runs with `--baseline` (each run's `problems: []`):

| File | Rows | Match after | Protected in scope / matched | Regressed | Remaining non-match |
| --- | --- | --- | --- | --- | --- |
| `core/tests/test-uu-ls-1.xsh` | 84 | 74 | 6 / 6 | [] | 10 = 4 passed-to-failed, 6 host-blocked/failed |
| `core/tests/test-uu-ls-2.xsh` | 81 | 77 | 4 / 4 | [] | 4 = 3 passed-to-failed, 1 host-blocked/failed |
| `core/tests/test-uu-ls-3.xsh` | 34 | 34 | 2 / 2 | [] | 0 |
| `core/tests/test-ls.xsh` | 54 | 50 | 2 / 2 | [] | 4 = 2 passed-to-failed, 1 host-blocked/failed, 1 failure-class-only |
| `core/tests/test-gnu-ls.xsh` | 44 | 35 | 6 / 6 | [] | 9 = 5 passed-to-failed, 2 host-blocked/failed, 1 failure-class-only, 1 passed-to-skipped |
| **Total** | **297** | **270** (was 20) | **20 / 20** | **[]** | **27** |

250 of the 277 baseline `differ` rows flipped to `match`; 14 are
`outcome/passed-to-failed`, 10 `host-blocked/failed`, 2
`failure-class-only`, 1 `outcome/passed-to-skipped`.

Reproduction commands:

```sh
# per-file targeted frontier (repeat for each file; --jobs 2 shown)
(cd <WT> && env HOME="$PWD/.work/home" TMPDIR="$PWD/.work/tmp" BLOOD_COLOR=never \
  python3 <MAIN>/scripts/frontier.py run --candidate "$PWD/.work/chain/out/xsht" \
  --candidate-xsh "$PWD/.work/chain/out/xsh" --source <MAIN>/.work/xsh-ref \
  --baseline <MAIN>/apps/bxsh/compat/frontier/baseline.json \
  --file core/tests/test-uu-ls-1.xsh --jobs 2 --timeout 300 --memory-mb 8192 \
  --out-dir "$PWD/.work/tmp/frontier-ls1")
```

## Remaining gaps

These are pre-existing ls runtime/support gaps, not caused by this change; they
were also failing in the baseline (some reference rows fail or are skipped):

- **14 passed-to-failed**: `-p` indicator type from directory read
  (`test_ls_indicator_takes_types_from_the_directory_read`), permission-denied
  exit status 1 vs 2 (`test_ls_long_reports_inaccessible_entries_as_minor_failure`,
  `test_ls_long_stat_failure_is_reported`, `test_uu_ls_ls_long_stat_failure_is_reported`,
  `test_uu_ls_ls_perm_io_errors`, `test_gnu_ls_stat_failed_log`), `-f` sort
  override (`test_uu_ls_f_overrides_sort_flags`), raw-byte argv/stdin
  redirection paths (`test_uu_ls_invalid_utf8_option_is_rejected_with_raw_diagnostic`,
  `test_uu_ls_ls_align_unquoted`, `test_uu_ls_ls_align_unquoted_multiline`,
  `test_uu_ls_ls_invalid_quoting_style_env_var_non_utf8`), and gnu log tests
  (`date` fixture check error `check.named-arg: parameter supplied more than
  once` in `test_gnu_ls_abmon_align_log`/`test_gnu_ls_ls_time_log`,
  `count_lines on non-Str value` in `test_gnu_ls_recursive_log`,
  `test_gnu_ls_removed_directory_log`, `test_gnu_ls_stat_dtype_log`).
- **10 host-blocked/failed**: non-UTF-8 byte-name tests fail with
  `failure.errno ?? 0) in [84, 92]: No such file or directory` (expected host
  constraint / reference also fails).
- **2 failure-class-only**: capability color ordering
  (`test_ls_capability_colors_precede_executables_and_suffixes`) and
  `test_gnu_ls_ls_misc_log` (`error: symlink failed`).
- **1 passed-to-skipped**: `test_gnu_ls_stat_dtype_log`.

Not run: full landing gate (the captain runs the pair); this lane only ran
per-file targeted frontier subsets and recorded their `protected.regressed: []`.

## Standards gate

`standards select --base 51fcf321` selected `executable-contracts` (test file
and receipt) and `typed-values` (evaluator/checker diff). With no subagents
allowed in this lane, the change was reviewed directly against both standards'
`## Code` sections: no must-fix findings. The checker fix carries a regression
test with positive optional-literal cases and negative mismatched-literal
controls; the `unix.tty_attrs` runtime path is exercised indirectly by the ls tests
that failed before (`test_ls_lists_names_sorted_one_per_line`, etc.) and
the spot runs, not by a dedicated record-field unit test — recorded as a
consider finding rather than widening this lane's scope.
