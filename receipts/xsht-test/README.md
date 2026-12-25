# xsht test selection diagnostics and `test_roots` discovery

Scope: **macOS arm64 only** (`aarch64-apple-darwin`, Darwin arm64). This lane
fixes `xsht test` exact-ID module resolution and config-driven test discovery in
`apps/bxsh/src/bxsht_runner.blood`; it does not change pins, the reference
parser/checker/evaluator, `scripts/frontier.py`, the baseline under
`apps/bxsh/compat/frontier/`, or the rejected `lane/frontier-sweep` branch.

## Problem fixed

PR #20's `xsht test` only selected files found by walking `tests/`, so an
`--exact-id` naming a module outside `tests/` (for example `core/tests/...`,
`showcase/tests/...`, `dev/tests/...`) silently became
`xsht: missing exact test ID`, masking compiler diagnostics and preventing the
selected module from running. `xsht test` also ignored `xsht-config.ini`
`test_roots`, always walking `tests/`.

Changes:

- `--exact-id` resolves the module path (text before `::`) and loads it when it
  is an `.xsh` file under a configured test root, including outside `tests/`.
  A selected module's load/check/lower diagnostics are printed after
  `xsht: invalid selected native test module <path>:` (the `err[<code>]:` lines
  match frontier's `DIAG_CODE`) and exit 2. A valid module with an absent test
  name prints `xsht: missing exact test ID: <id>`. Invalid unselected modules
  do not block an exact set; exact IDs naming a module outside the configured
  roots remain missing IDs, matching native `xsht`.
- Without exact IDs, discovery walks the current directory's
  `xsht-config.ini` `test_roots` (default `tests/` when absent), supporting
  continuation lines, comments, quoting, key/section validation, and duplicate
  key errors. A configured `test_roots` replaces the default `tests/` root;
  `include` does not add test roots (native behavior).

## Inputs

| Input | Value |
| --- | --- |
| Base main SHA | `edd3238b26a076a353a463d41df2b535c0707299` |
| Branch | `lane/xsht-test` (from `origin/main`) |
| Host | Darwin arm64 |
| Dev store entry | `<CACHE>/devbuild/entries/c580e06dc39b6550c04071477f3f0db493c24fd50b55a7bf7194e15fa868c770` |
| Store identity | `c580e06dc39b6550c04071477f3f0db493c24fd50b55a7bf7194e15fa868c770` |
| `stage4` | 41,742,035 B, SHA-256 `fc7812caebd233a66e066c2f31e897b6e431e97f6e432f02fb8704d0f7a75435` |
| `std_store_manifest_sha256` | `f644ab0b46cd11626f363c01de581f6512504cd9b3078c02d183e18acd6c28bb` |
| `std-store/sysroot.k2` | 9,049 B, SHA-256 `406c1d601230325576353580fb6dfc27002513f1512ac60c38565b01275b1d2a` |
| `manifest.tsv` SHA-256 | `d9f72b2f606afc5028947c869bd5aff580a354d3db711b2035a5e91d2b405383` |
| Reference `xsht` | `<COMMON>/.work/ref/xsht` (pinned Rust XSH build; used for comparison only) |
| Reference source | `<COMMON>/.work/xsh-ref` (pinned XSH `6aa5a740`, symlinked into fresh case dirs) |

## Build

Run from `<WT>` with the shared cache:

```sh
export XDG_CACHE_HOME=<CACHE>
export TRANSFUSION_CACHE=<CACHE>
export HOME="$PWD/.work/home" TMPDIR="$PWD/.work/tmp" BLOOD_COLOR=never
sh bootstrap/buildlib-tasks build.xsh run apps/build
```

Result: `rc=0`, `dev-store HIT`
`c580e06dc39b6550c04071477f3f0db493c24fd50b55a7bf7194e15fa868c770`,
both builds `"ok":true`, total elapsed 65 s on the shared host. Outputs:

| Binary | Bytes | SHA-256 |
| --- | ---: | --- |
| `.work/chain/out/xsh` | 516,832 | `506deef560a32eab055b278228ac4dc4b4038b5322a3f48babf7901841f479c1` |
| `.work/chain/out/xsht` | 831,153 | `43cc606d5e5462a5a5ffa884cd9595d0d4d3b66627a38ce7db8d159eaec703e4` |

## Tests

Executable Blood tests added in `apps/bxsh/tests/xsht_selection_tests.blood`
(13 tests, using provided `MemFs`, `Stdio.Capture`, `Env.Test`):

- `xsht_exact_id_outside_tests_runs_selected_test`
- `xsht_exact_id_outside_tests_requires_configured_root`
- `xsht_exact_id_selected_invalid_module_reports_compiler_diagnostics`
- `xsht_exact_id_unknown_name_in_valid_outside_module_is_missing`
- `xsht_exact_id_unselected_invalid_module_does_not_block_selection`
- `xsht_exact_id_invalid_outside_configured_roots_is_missing`
- `xsht_config_test_roots_discovery_replaces_default_tests`
- `xsht_config_absent_uses_tests_directory_and_ignores_include`
- `xsht_config_continuation_comments_and_sections_follow_native_ini`
- `xsht_config_duplicate_key_rejected_as_input_error`
- `xsht_config_malformed_line_rejected_as_input_error`
- `xsht_config_key_and_section_collision_rejected`
- `xsht_config_unreadable_file_rejected_as_input_error`

Command:

```sh
ENTRY=$(awk '$1 == "dev-store" && $2 == "HIT" { print $3 }' .work/chain/logs/dev-apps-build.log | tail -n 1)
STD_STORE="$PWD/.work/chain/dev-std-store"
DB="$PWD/.work/chain/db-libs-check"
(cd .work/chain/apps-ws && env BLOOD_NO_VERDICT_CACHE=1 BLOOD_STD_STORE="$STD_STORE" \
    BLOOD_OBJ_CACHE=0 "$ENTRY/stage4" --db "$DB" --json test bxsh)
```

Result: `rc=0`, `ok: true`, `picked: 25`, `executed: 25`, `passed: 25`,
`failed: 0`, `skipped: 0`, `refused: 0`, `omitted: 0`, `exit_code: 0`
(12 existing `ownership_*` tests plus the 13 new selection/config tests; no
cached verdicts in the uncached run).

## Required single-case verification

Fresh temp case directory `<WT>/.work/tmp/verify-case` with every entry of
`<COMMON>/.work/xsh-ref` symlinked (same layout as frontier cases, `.work`
excluded), run with `XSH_PREPARED_CACHE=off`:

```sh
xsht test --exact-id \
  'tests/xsh/assertion-report-message.xsh::test_comparison_assertion_renders_optional_message_and_operands'
```

Candidate `.work/chain/out/xsht`: `rc=0`,
`running 1 tests` / `tests/xsh/assertion-report-message.xsh::test_comparison_assertion_renders_optional_message_and_operands ... ok` /
`test result: ok. 1 passed; 0 failed; 0 skipped`.
Reference `<COMMON>/.work/ref/xsht` in the same directory: `rc=0` with the same
test id `... ok 392ms` and identical summary. (Candidate omits the native
millisecond suffix on the `ok` line, a pre-existing runner report difference.)

## Negative controls and native comparison

`receipts/xsht-test/comparison.log` records a 10-case native-vs-candidate run
(`all-compared-ok`) produced by `receipts/xsht-test/compare_probe.py`
(`python3 receipts/xsht-test/compare_probe.py <COMMON>/.work/ref/xsht .work/chain/out/xsht`; run with host Python 3.9.6; `ty`/`ruff` are not installed on this host), covering exact IDs inside/outside configured roots, valid
and invalid modules, absent/unknown test names, unselected invalid modules,
config `test_roots` continuation/comments, absent config with `include`, and
malformed/duplicate config input. Key controls:

- **Selected invalid module outside `tests/`** (`core/tests/bad.xsh::gamma`
  with `test_roots = core/tests`): candidate exits 2 with
  `xsht: invalid selected native test module core/tests/bad.xsh:` followed by
  `err[check.type-mismatch]`, not `missing exact test ID`; reference agrees on
  exit code, first stderr line, and diagnostic code presence.
- **Unselected invalid module** (`tests/good.xsh` valid plus `tests/bad.xsh`
  invalid, exact ID `tests/good.xsh::gamma`): candidate exits 0 and runs only
  the selected test; the invalid sibling does not block selection.
- **Valid outside-tests module with unknown test name**:
  `--exact-id core/tests/valid.xsh::missing` exits 2 with
  `xsht: missing exact test ID: core/tests/valid.xsh::missing` and no `err[`.
- **Outside configured roots / no config**: exact IDs naming `core/tests/...`
  without matching config remain `missing exact test ID`, matching reference.
- **Malformed config** (`[lint]\nbad line\n`) exits 2 with
  ``xsht: invalid xsht-config.ini 'xsht-config.ini': expected `=` or `:` after the key``;
  **duplicate `test_roots`** exits 2 with
  ``xsht: invalid xsht-config.ini 'xsht-config.ini': duplicate key `test_roots` ``.
  Both match reference byte-for-byte in first line and exit code.

## Files changed

- `apps/bxsh/src/bxsht_runner.blood`
- `apps/bxsh/tests/xsht_selection_tests.blood`
- `receipts/xsht-test/README.md`
- `receipts/xsht-test/comparison.log`
- `receipts/xsht-test/compare_probe.py`

## Deferred / gaps

- Full `xsht-config.ini` diagnostics and key schema validation are deferred:
  unknown keys inside known sections (for example `[lint] wat = true`) are
  still accepted by the candidate instead of rejected as native does.
  `exclude` globs are not applied to test discovery. A present but unreadable
  or non-UTF-8 config is now rejected with a typed `XsTestConfig.Invalid`
  error rendered as `xsht: failed to read xsht-config.ini 'xsht-config.ini'`
  (native appends the OS/decoder reason).
- `--list` combined with `--exact-id` remains rejected by the candidate's
  pre-existing option-conflict check (``xsht: `--list` cannot combine with exact
  test selection``); native allows the combination. Preserved as-is because it
  is outside this lane's exact-resolution scope.
- Native config `module_path` / nearest-config module-root lookup for `use`
  imports used by the bxsh loader is not implemented; this lane only reads
  current-directory `xsht-config.ini` `test_roots`.
- `--exact-ids-file`, empty/duplicate exact-ID argument diagnostics, and the
  native `ok <ms>` timing suffix are not changed. `--exact-id` is still kept
  as a string and re-scanned for `::` (reviewer consider).
- No full frontier sweep or baseline ratchet was run in this lane; the captain
  queues the next sweep.
