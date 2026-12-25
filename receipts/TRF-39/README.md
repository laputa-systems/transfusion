# TRF-39 — X10 CLI: `xsh` top-level option and script-argument surface parity

Ticket: TRF-39 (P2, Campaign X10). Lane: `lane/x10cli`, worktree `<WT>` (the lane worktree directory), branch
`lane/x10cli`, base `main` `edd3238b26a076a353a463d41df2b535c0707299`
("docs(todo): close TRF-43 after corpus P0 intake and unblock TRF-44").

Scope: **macOS arm64 (`aarch64-apple-darwin`) only**. Linux/musl, ELF, PTY and
PID 1 behavior are unrun and unqualified. No X12a-owned files were edited
(`checker.blood`, `lower.blood`, `evaluator.blood`, `ir.blood`, `value.blood`,
`core.blood`, `lexer.blood`, `parser.blood`, `loader.blood`, `bxsht_runner.blood`,
`api_data.blood` are unchanged). Production XSH (`apps/bxsh/compat/**`,
`locks/`, `provenance/`, `upstream/`, `bootstrap/`, `build.xsh`, existing
`scripts/`) is unchanged, and no lock/pin was modified. No PR opened.

## Inputs

| Input | Value |
| --- | --- |
| Base / branch | `main` `edd3238b26a076a353a463d41df2b535c0707299`; work on `lane/x10cli` |
| Pinned reference source | `.work/xsh-ref` at target `6aa5a740ab1fb218bad6ec161c96edbfda9d99c8` (read only; `src/entrypoints/xsh.rs`, `src/runner.rs`) |
| Reference `xsh` binary | `.work/ref/xsh` 48,232,880 B, SHA-256 `8e73634a55cc904b7373f4cebe94939064c84646c6436ae6e8dfac010259352c` |
| Reference `xsht` binary | `.work/ref/xsht` 57,352,688 B, SHA-256 `8e283d2be24ab41e2c4bc2ed97039bfe984a869a0e83be0e69e8179a3eaecce7` |
| Reference build record | `receipts/oracle/build/reference-build.json` (matches `.work/ref` digests) |
| Verified dev-store entry | identity `c580e06dc39b6550c04071477f3f0db493c24fd50b55a7bf7194e15fa868c770`, HIT |
| `stage4` compiler | 41,742,035 B, SHA-256 `fc7812caebd233a66e066c2f31e897b6e431e97f6e432f02fb8704d0f7a75435` |
| Sealed std-store manifest | SHA-256 `f644ab0b46cd11626f363c01de581f6512504cd9b3078c02d183e18acd6c28bb`; `sysroot.k2` 9,049 B SHA-256 `406c1d601230325576353580fb6dfc27002513f1512ac60c38565b01275b1d2a` |
| Candidate `out/xsh` | 533,424 B, SHA-256 `935d0f3f3b2cce5533adb85d31b904c093bf5f41bcb302f7b6dc6f071493a920` |
| Candidate `out/xsht` | 831,169 B, SHA-256 `c2533a4839ef71b93e1eee8383b97cb1906248458247f2a9f063b72d306d1e4c` |
| Host | macOS 27.3 (Darwin 27.3.0), arm64, `sysctl.proc_translated` 0 |

Reference `.work/ref` was copied from the repo-level `transfusion/.work/ref`
(main checkout) into the lane's `.work/ref` so the paths in `oracle.py verify`
receipts resolve relative to the lane worktree.

## Implemented surface

`apps/bxsh/src/x10cli_args.blood` (new) is the pure top-level option and
argument resolver:

- `enum X10CliKind` (Help, Version, Startup, Run, Reject) and `struct X10CliAction`.
- `x10cli_resolve(args: [std.bytes.Bytes])` implements the pinned `xsh.rs`
  contract in order: no args -> help; leading `-V`/`--version`/`--startup` ->
  validate every argument's UTF-8, reject trailing arguments with
  `xsh: <option> does not take arguments`, `--startup` exits 0 silently,
  `-V`/`--version` prints `xsh 0.0.1`; leading `-h`/`--help` -> validate every
  argument's UTF-8 and print help (trailing valid arguments ignored, as in the
  reference); `--` requires a script path (``xsh: SCRIPT is required after `--` ``
  otherwise); `-i`/`--interactive`, `--pid1`, the seven trace options and the
  six subcommands emit the reference moved/unsupported diagnostics; any other
  `-`-leading word emits `xsh: unknown xsh option '<word>'`; otherwise the
  first word is the script path, and a `--` after the script separates trailing
  script arguments.
- `x10cli_help_text()` reproduces the pinned `xsh --help` output byte for byte
  (1,131 bytes, SHA-256 `29efb7396f351e2b0a9c7f5f19e4779f6010492edcacb799d3490a6254b2843a`
  equals the reference).
- `x10cli_validate_args(args, arg_start)` reports non-UTF-8 script arguments as
  `argument N is not valid UTF-8` with `N = script-arg index + 2` (matching
  `runner.rs::evaluator_with_script_arguments`), checked only after the entry
  parses and checks (matching the reference, where parse/check diagnostics win).
- `x10cli_io_error_text(kind)` renders the Rust `std::io::Error` Display text
  (`<strerror> (os error <errno>)`) for read failures.

`apps/bxsh/src/main.blood` wires the resolver into dispatch:

- `main()` reads raw OS argument bytes (`std.os.args_bytes()`), so invalid
  UTF-8 is detected before any lossy decoding, and calls `x10cli_run`.
- `x10cli_run` dispatches Help/Version/Startup/Reject/Run. A read of the script
  path through `std.sys.Fs.read_text` maps any `IoError` to
  `xsh: failed to read '<script>': <errno text>` and exit 2 before loading.
- `run_file(path, args, arg_start)` keeps the existing load -> check -> lower ->
  verify -> eval pipeline and diagnostic exit codes (2/3/4) for valid scripts,
  inserting script-argument UTF-8 validation after check passes.
- Stdout write failures map to `xsh: failed to write stdout: ...` exit 1 like
  the reference launcher.

Not changed: `loader.load_program` still performs its own `read_text` for the
entry file; for regular script files (all parity fixtures) the pre-read is
identical and side-effect free.

## Parity selection and verification

`apps/bxsh/parity/x10cli-selection.tsv` holds 38 `xsh-file` cases, each with a
staged case directory under `apps/bxsh/parity/cases/x10cli-*/` (39 directories
including the shared `x10cli-argv` fixture for the pending selection). The
verified selection covers: no-arg help; `-h`/`--help`; `--help extra`; `-V` and
`--version` with and without trailing argument; `--startup` with and without
trailing argument; unknown short/long/lone-dash options; `-i`, `--interactive`,
`--pid1`; `--trace` and `--syscalls`; subcommands `run` and `check`; bare `--`;
`-- -x` / `-- --help` as missing paths; empty path; missing path; directory
path; `-- -x` / `-- -x a b` as dash-prefixed script; `main.xsh` with and without
trailing arguments; `SCRIPT -- ARGS`; `-- SCRIPT ARGS`; and arguments that look
like options (`--x`, `--help`, `--startup`, `-V`, `-x`, empty string) after the
script, where the reference treats them as script arguments rather than
launcher options.

Reference observations were recorded with `oracle.py record-reference`
(`receipts/TRF-39/reference-set.json`, 38 cases, per-case receipts in
`receipts/TRF-39/reference/cases/reference/`). Candidate verification with
`oracle.py verify` reports `pass: true`, `verdict_counts: {"match": 38}`, no
problems and no warnings (`receipts/TRF-39/verify.json`, per-case receipts in
`receipts/TRF-39/verify/cases/{reference,candidate}/`, plus
`path-selection-{reference,candidate}.json`). The unchanged S1 selection was
re-verified with the same candidate binaries: `pass: true`, `{"match": 7}`
(`receipts/TRF-39/s1-verify.json`).

| Case | Args | Ref exit | Ref stdout | Ref stderr | Candidate verdict |
| --- | --- | ---: | --- | --- | --- |
| `x10cli-dashdash-dashfile` | `-- -x` | 0 | `dash\n` | (empty) | match |
| `x10cli-dashdash-dashfile-args` | `-- -x a b` | 0 | `dash\n` | (empty) | match |
| `x10cli-dashdash-help` | `-- --help` | 2 | (empty) | `xsh: failed to read '--help': No such file or directory (os error 2)\n` | match |
| `x10cli-dashdash-only` | `--` | 2 | (empty) | `xsh: SCRIPT is required after `--`\n` | match |
| `x10cli-dashdash-option` | `-- -x` | 2 | (empty) | `xsh: failed to read '-x': No such file or directory (os error 2)\n` | match |
| `x10cli-dashdash-script-args` | `-- main.xsh a b` | 0 | `ok\n` | (empty) | match |
| `x10cli-directory` | `sub` | 2 | (empty) | `xsh: failed to read 'sub': Is a directory (os error 21)\n` | match |
| `x10cli-empty-path` | `""` | 2 | (empty) | `xsh: failed to read '': No such file or directory (os error 2)\n` | match |
| `x10cli-help` | `--help` | 0 | `xsh 0.0.1\n\nUsage:\n  xsh SCRIPT [ARGS...]\n  xsh -- SCRIPT [ARGS...]\n  xsh …` | (empty) | match |
| `x10cli-help-extra` | `--help extra` | 0 | `xsh 0.0.1\n\nUsage:\n  xsh SCRIPT [ARGS...]\n  xsh -- SCRIPT [ARGS...]\n  xsh …` | (empty) | match |
| `x10cli-help-short` | `-h` | 0 | `xsh 0.0.1\n\nUsage:\n  xsh SCRIPT [ARGS...]\n  xsh -- SCRIPT [ARGS...]\n  xsh …` | (empty) | match |
| `x10cli-interactive` | `-i` | 2 | (empty) | `xsh: interactive mode moved to `xshi`; run `xshi` instead\n` | match |
| `x10cli-interactive-long` | `--interactive` | 2 | (empty) | `xsh: interactive mode moved to `xshi`; run `xshi` instead\n` | match |
| `x10cli-missing` | `missing.xsh` | 2 | (empty) | `xsh: failed to read 'missing.xsh': No such file or directory (os error 2)\n` | match |
| `x10cli-noargs` | `(none)` | 0 | `xsh 0.0.1\n\nUsage:\n  xsh SCRIPT [ARGS...]\n  xsh -- SCRIPT [ARGS...]\n  xsh …` | (empty) | match |
| `x10cli-pid1` | `--pid1` | 2 | (empty) | `xsh: PID 1 mode is not supported by `xsh`\n` | match |
| `x10cli-script` | `main.xsh` | 0 | `ok\n` | (empty) | match |
| `x10cli-script-arg-dash` | `main.xsh -x` | 0 | `ok\n` | (empty) | match |
| `x10cli-script-arg-dashdash` | `main.xsh -- --x` | 0 | `ok\n` | (empty) | match |
| `x10cli-script-arg-empty` | `main.xsh -- ""` | 0 | `ok\n` | (empty) | match |
| `x10cli-script-arg-help` | `main.xsh --help` | 0 | `ok\n` | (empty) | match |
| `x10cli-script-arg-startup` | `main.xsh --startup` | 0 | `ok\n` | (empty) | match |
| `x10cli-script-arg-version` | `main.xsh -V` | 0 | `ok\n` | (empty) | match |
| `x10cli-script-args` | `main.xsh a b` | 0 | `ok\n` | (empty) | match |
| `x10cli-script-dashdash-args` | `main.xsh -- a b` | 0 | `ok\n` | (empty) | match |
| `x10cli-startup` | `--startup` | 0 | (empty) | (empty) | match |
| `x10cli-startup-extra` | `--startup extra` | 2 | (empty) | `xsh: --startup does not take arguments\n` | match |
| `x10cli-subcommand-check` | `check` | 2 | (empty) | `xsh: xsh does not take subcommands; use xsht for tools\n` | match |
| `x10cli-subcommand-run` | `run` | 2 | (empty) | `xsh: xsh does not take subcommands; use xsht for tools\n` | match |
| `x10cli-trace-moved` | `--trace` | 2 | (empty) | `xsh: trace options moved to `xsht trace`; run `xsht trace SCRIPT [ARGS...]`\n` | match |
| `x10cli-trace-moved-syscalls` | `--syscalls` | 2 | (empty) | `xsh: trace options moved to `xsht trace`; run `xsht trace SCRIPT [ARGS...]`\n` | match |
| `x10cli-unknown-dash` | `-` | 2 | (empty) | `xsh: unknown xsh option '-'\n` | match |
| `x10cli-unknown-long` | `--bogus` | 2 | (empty) | `xsh: unknown xsh option '--bogus'\n` | match |
| `x10cli-unknown-short` | `-x` | 2 | (empty) | `xsh: unknown xsh option '-x'\n` | match |
| `x10cli-version` | `--version` | 0 | `xsh 0.0.1\n` | (empty) | match |
| `x10cli-version-extra` | `--version extra` | 2 | (empty) | `xsh: --version does not take arguments\n` | match |
| `x10cli-version-short` | `-V` | 0 | `xsh 0.0.1\n` | (empty) | match |
| `x10cli-version-short-extra` | `-V extra` | 2 | (empty) | `xsh: -V does not take arguments\n` | match |

### Pending X12a (guest argv forwarding)

Guest `export proc main(...argv: List[Str])` evaluation is owned by the X12a
lane. The CLI already resolves which words are script arguments
(`script_arg_index`) and validates their UTF-8 at the reference point, but the
current evaluator's `eval_program` invokes guest `main` with an empty argument
list and its checker does not yet support the spread `...argv` signature or
`argv.len()`. The 12 argv-dependent cases are therefore **not** in
`x10cli-selection.tsv`; they are recorded against the pinned reference in
`receipts/TRF-39/pending-x12a-reference-set.json` (per-case reference receipts
in `receipts/TRF-39/pending-x12a-reference/`) and verified against the current
candidate in `receipts/TRF-39/pending-x12a-verify.json` (12 `mismatch` — honest
pending-X12a evidence, not a pass). `receipts/TRF-39/pending-x12a-selection.tsv`
is the ready-to-run selection once X12a lands; re-verify it with the same
`oracle.py verify` invocation.

| Case | Args | Ref exit | Ref stdout | Ref stderr | Candidate verdict (pending X12a) |
| --- | --- | ---: | --- | --- | --- |
| `x10cli-argv-ab` | `argv.xsh a b` | 0 | `len=2\narg=[a]\narg=[b]\n` | (empty) | mismatch |
| `x10cli-argv-dashdash` | `argv.xsh -- --` | 0 | `len=1\narg=[--]\n` | (empty) | mismatch |
| `x10cli-argv-dashdash-a-dash-b` | `argv.xsh -- a -- b` | 0 | `len=3\narg=[a]\narg=[--]\narg=[b]\n` | (empty) | mismatch |
| `x10cli-argv-dashdash-ab` | `argv.xsh -- a b` | 0 | `len=2\narg=[a]\narg=[b]\n` | (empty) | mismatch |
| `x10cli-argv-dashdash-script-ab` | `-- argv.xsh a b` | 0 | `len=2\narg=[a]\narg=[b]\n` | (empty) | mismatch |
| `x10cli-argv-dashdash-x` | `argv.xsh -- --x` | 0 | `len=1\narg=[--x]\n` | (empty) | mismatch |
| `x10cli-argv-empty` | `argv.xsh -- ""` | 0 | `len=1\narg=[]\n` | (empty) | mismatch |
| `x10cli-argv-help` | `argv.xsh --help` | 0 | `len=1\narg=[--help]\n` | (empty) | mismatch |
| `x10cli-argv-none` | `argv.xsh` | 0 | `len=0\n` | (empty) | mismatch |
| `x10cli-argv-space` | `argv.xsh a b` | 0 | `len=1\narg=[a b]\n` | (empty) | mismatch |
| `x10cli-argv-startup` | `argv.xsh --startup` | 0 | `len=1\narg=[--startup]\n` | (empty) | mismatch |
| `x10cli-argv-version` | `argv.xsh -V` | 0 | `len=1\narg=[-V]\n` | (empty) | mismatch |

When the X12a spread-`main` evaluator entry point lands on `main`, the minimal
wiring change is in `run_file`/`x10cli_run`: pass the validated script-argument
texts (from `args[arg_start..]`) into the evaluator's guest-argv entry point.
The signature should be confirmed with the X12a lane/captain; no evaluator file
was touched here.

## Tests

`apps/bxsh/tests/x10cli_tests.blood` adds 9 tests (12 pre-existing ownership
tests remain): resolver coverage (help/version/startup, every rejected
option/subcommand/trace listing, script and separator parsing, invalid UTF-8 at
first argument/help/version/`--` and script-argument positions, IoKind message
rendering), and hermetic dispatch tests under `std.sys.Env.Test`,
`std.sys.Stdio.Capture`, `std.sys.MemFs` and `std.os.Libc` (help byte length and
prefix/suffix, version text, startup silence, reject diagnostics, missing and
directory read failures, script runs, and check-diagnostic precedence over
script-argument UTF-8 rejection).

Stage4 command and receipt:

```
cd <WT>/.work/chain/apps-ws
env BLOOD_STD_STORE=<WT>/.work/chain/dev-std-store BLOOD_OBJ_CACHE=0 \
  <CACHE>/devbuild/entries/c580e06d.../stage4 --db <WT>/.work/chain/db-apps --json test bxsh
```

Result (`receipts/TRF-39/test-bxsh.json`): `ok: true`, `picked: 21`,
`executed: 21`, `passed: 21`, `failed: 0`, `skipped: 0`, `refused: 0`,
`exit_code: 0`. Tests executed:

- `bxsh.ownership_bounded_arena_growth_reuses_slots_and_child_regions`
- `bxsh.ownership_cancellation_and_resource_budgets_reclaim_and_bound`
- `bxsh.ownership_closures_retain_captured_environment_until_last_destroy`
- `bxsh.ownership_cpu_count_is_pure_and_checked`
- `bxsh.ownership_cycles_are_rejected_and_references_stay_acyclic`
- `bxsh.ownership_destroy_reports_double_free_without_corrupting_store`
- `bxsh.ownership_error_unwind_and_trap_reclaim_store_cleanly`
- `bxsh.ownership_host_registry_tracks_registered_services_and_env_args`
- `bxsh.ownership_ir_is_verified_before_execution`
- `bxsh.ownership_nested_host_calls_are_clean_and_observe_memory_fs`
- `bxsh.ownership_nested_results_options_keep_payloads_and_release_recursively`
- `bxsh.ownership_store_aliases_share_cell_identity_and_release_explicitly`
- `bxsh.x10cli_dispatch_argument_utf8_validation_ordering`
- `bxsh.x10cli_dispatch_help_version_startup`
- `bxsh.x10cli_dispatch_read_failures_and_script_runs`
- `bxsh.x10cli_dispatch_reject_diagnostics`
- `bxsh.x10cli_io_error_messages_match_reference`
- `bxsh.x10cli_resolver_help_version_startup`
- `bxsh.x10cli_resolver_invalid_utf8_and_script_argument_validation`
- `bxsh.x10cli_resolver_rejects_options_and_missing_script`
- `bxsh.x10cli_resolver_scripts_and_separators`

`stage4 --json check` on the staged workspace: `ok: true`, 0 diagnostics,
packages `bxsh`,`bxsht`,`bytes`,`collections`,`formats`,`fsroot`,`hash`,`numeric`,`proc`,`time`,`unicode` (`receipts/TRF-39/check-bxsh.json`).

## Build and reproduce

```
export XDG_CACHE_HOME=<CACHE>
export HOME="$PWD/.work/home" TMPDIR="$PWD/.work/tmp" BLOOD_COLOR=never
mkdir -p .work/home .work/tmp
sh bootstrap/buildlib-tasks build.xsh run apps/build
```

The build log (`.work/chain/logs/dev-apps-build.log`) records `dev-store HIT`
on identity `<CACHE>/devbuild/entries/c580e06dc39b6550c04071477f3f0db493c24fd50b55a7bf7194e15fa868c770`,
a fresh per-worktree std-store copy, both `query-v2` `ok` builds (7 s each) and
the two `app` lines with the digests above. `scripts/bootstrap-macho.sh` printed
`bootstrap-macho: cached runtime missing ... run sh bootstrap/buildlib-tasks
build.xsh tasks --json first` as a non-fatal note; the binaries are produced
and executable and are the ones verified.

Reference recording / candidate verification:

```
python3 scripts/oracle.py record-reference \
  --selection apps/bxsh/parity/x10cli-selection.tsv \
  --cases-root apps/bxsh/parity/cases --reference-dir .work/ref \
  --receipt-dir receipts/TRF-39/reference \
  --scratch .work/tmp/x10cli-oracle-ref \
  --build-record receipts/oracle/build/reference-build.json \
  --out receipts/TRF-39/reference-set.json --sanitize-receipts

python3 scripts/oracle.py verify \
  --selection apps/bxsh/parity/x10cli-selection.tsv \
  --cases-root apps/bxsh/parity/cases --reference-dir .work/ref \
  --candidate-dir .work/chain/out \
  --reference-record receipts/TRF-39/reference-set.json \
  --build-record receipts/oracle/build/reference-build.json \
  --receipt-dir receipts/TRF-39/verify \
  --path-receipts-dir receipts/TRF-39/verify \
  --scratch .work/tmp/x10cli-oracle-verify \
  --out receipts/TRF-39/verify.json --sanitize-receipts
```

The pending-X12a set uses the same commands with
`receipts/TRF-39/pending-x12a-selection.tsv` and the `pending-x12a-*` receipt
paths.

## Negative controls

Three mutant candidate `xsh` wrappers in `receipts/TRF-39/controls/` delegate to
the real candidate binary but alter one launcher behavior; `receipts/TRF-39/run-controls.sh`
renders them into a scratch bin dir (`@CANDIDATE@` substituted, no host paths in
the committed templates) and runs `oracle.py verify` on the 38-case verified
selection, requiring exit 1 (mismatch). Each wrapper is strict POSIX `sh` with
`set -eu`, explicit `TMPDIR`, trap cleanup; `shellcheck --shell=sh
--enable=check-extra-masked-returns` and `dash -n` pass on all three and on
`run-controls.sh`. `busybox ash` was not installed on this host, so the BusyBox
run is deferred/unqualified.

| Control script | Mutation | Oracle result | Mismatch verdict / cases |
| --- | --- | --- | --- |
| `controls/candidate-help-extra.sh` | appends `extra\n` to stdout for no-arg/`-h`/`--help` | `pass: false`, `{match: 34, mismatch: 4}` | `stdout-mismatch` on `x10cli-noargs`, `x10cli-help`, `x10cli-help-short`, `x10cli-help-extra` |
| `controls/candidate-unknown-exit.sh` | exits 1 instead of 2 for `--bogus` | `pass: false`, `{match: 37, mismatch: 1}` | `termination-mismatch` on `x10cli-unknown-long` |
| `controls/candidate-missing-stderr.sh` | rewrites `No such file or directory` in stderr | `pass: false`, `{match: 34, mismatch: 4}` | `stderr-mismatch` on `x10cli-missing`, `x10cli-empty-path`, `x10cli-dashdash-option`, `x10cli-dashdash-help` |

Raw receipts: `receipts/TRF-39/negative-controls/candidate-{help-extra,unknown-exit,missing-stderr}.json`.
The three controls were run together with `sh receipts/TRF-39/run-controls.sh`
(exit 0 after confirming each oracle verify exited 1 as expected), after an
initial control run exposed a transient `oracle.py` `getpgid` `ProcessLookupError`
race on a fast-exiting reference process; the rerun above has no
`invalid-reference` or setup-error verdicts. Reproduce with
`sh receipts/TRF-39/run-controls.sh [candidate-xsh-path]` (defaults to
`<WT>/.work/chain/out/xsh`).

## Files changed

- `apps/bxsh/src/x10cli_args.blood` (new): CLI option/argument resolver, help text, UTF-8 validation, IoKind text.
- `apps/bxsh/src/main.blood` (modified): dispatch, stdout/read failure mapping, script-argument validation, raw argv read.
- `apps/bxsh/tests/x10cli_tests.blood` (new): 9 unit/dispatch tests.
- `apps/bxsh/parity/cases/x10cli-*/` (new, 39 dirs): staged fixtures (`main.xsh`, `-x` dash script, `argv.xsh`).
- `apps/bxsh/parity/x10cli-selection.tsv` (new): 38 verified parity cases.
- `receipts/TRF-39/`: this README, `reference-set.json` + `reference/`,
  `verify.json` + `verify/`, `s1-verify.json`, `test-bxsh.json`,
  `check-bxsh.json`, `pending-x12a-selection.tsv`,
  `pending-x12a-reference-set.json` + `pending-x12a-reference/`,
  `pending-x12a-verify.json`, `controls/*.sh`, `run-controls.sh`,
  `negative-controls/*.json`.

## Gaps / deferred

- **Guest argv forwarding (pending X12a):** script arguments are resolved and
  validated by the CLI but not yet passed into guest `main(...argv: List[Str])`;
  all 12 pending cases mismatch until X12a's evaluator entry point lands. This
  blocks D10's `xsh ci_filter.xsh -- <mode>` argv requirement at the evaluator
  boundary, not at the launcher boundary.
- **Byte main (`main(...argv: List[Bytes])`):** the reference selects raw-byte
  arguments for a byte-typed main; not implemented or probed here (X12a
  evaluator surface).
- **Source invalid UTF-8 diagnostic:** reference reports
  `err[source.invalid-utf8]` for a non-UTF-8 script file; the current loader
  reads through `Fs.read_text` and ignores the `Malformed` error (reads as
  empty). This predates TRF-39 and lives in `loader.blood`/`core.blood`
  (X12a-owned paths, not edited).
- **Non-regular script paths:** the CLI pre-reads the script to produce the
  reference read-failure message, so a FIFO or `/dev/stdin` would be consumed
  twice. Parity fixtures use regular files only; reference stdin-vs-file
  behavior for non-regular scripts was not probed.
- **`bootstrap-macho.sh` note:** cached runtime missing; not a TRF-39
  dependency (same note on base builds), binaries built and verified.
- **Oracle harness race:** once during control runs, a fast-exiting reference
  process triggered `ProcessLookupError` in `oracle.py`'s `os.getpgid` after
  `Popen`, yielding a transient `reference-setup-error` label on one case.
  Rerunning the same control cleared it; see negative controls section.
- No Linux/musl/ELF or PTY/PID-1 qualification is claimed.

## Standards applied

`standards select --base edd3238` selected `error-model`,
`executable-contracts`, `portability`, `shell`, and `typed-values` for the
added control scripts and tests. Applied: control scripts are strict POSIX
`#!/bin/sh` with `set -eu`, explicit `TMPDIR`, signal traps, `PATH` retaining
`/usr/sbin:/sbin`; shellcheck and `dash -n` clean. The CLI closed set is an enum
(`X10CliKind`) parsed at the boundary and rendered once; tests assert full CLI
text only where the reference launcher text is the compatibility contract.
