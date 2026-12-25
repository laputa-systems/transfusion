# TRF-39 — X10 CLI: `xsh` top-level option and script-argument surface parity

Ticket: TRF-39 (P2, Campaign X10). Completion lane: `lane/x10cli-argv`, worktree
`<WT>` (the lane worktree directory), from `origin/main`
`bddb9eab0ac6ef7358bf18446dcfd839ffa56817` (includes PR #26 `657a7ab` option
surface and PR #36 `48edd20` X12a real evaluator/process host support). The
earlier `lane/x10cli` commit `80525ec` landed the top-level option surface; this
branch wires guest `argv` through `apps/bxsh/src/main.blood`. No PR opened.

Scope: **macOS arm64 (`aarch64-apple-darwin`) only**. Linux/musl, ELF, PTY and
PID 1 behavior are unrun and unqualified. No X12a-owned files were edited
(`checker.blood`, `lower.blood`, `evaluator.blood`, `ir.blood`, `value.blood`,
`core.blood`, `lexer.blood`, `parser.blood`, `loader.blood`, `bxsht_runner.blood`,
`api_data.blood`, `x12a_std.blood` are unchanged). Production XSH
(`apps/bxsh/compat/**`, `locks/`, `provenance/`, `upstream/`, `bootstrap/`,
`build.xsh`, existing `scripts/`) is unchanged and no lock/pin was modified.

## Inputs

| Input | Value |
| --- | --- |
| Base / branch | `main` `bddb9eab0ac6ef7358bf18446dcfd839ffa56817`; work on `lane/x10cli-argv` |
| Pinned reference source | `.work/xsh-ref` at target `6aa5a740ab1fb218bad6ec161c96edbfda9d99c8` (read only; `src/entrypoints/xsh.rs`, `src/runner.rs`) |
| Reference `xsh` binary | `.work/ref/xsh` 48,232,880 B, SHA-256 `8e73634a55cc904b7373f4cebe94939064c84646c6436ae6e8dfac010259352c` |
| Reference `xsht` binary | `.work/ref/xsht` 57,352,688 B, SHA-256 `8e283d2be24ab41e2c4bc2ed97039bfe984a869a0e83be0e69e8179a3eaecce7` |
| Reference build record | `receipts/oracle/build/reference-build.json` (matches `.work/ref` digests) |
| Verified dev-store entry | identity `c580e06dc39b6550c04071477f3f0db493c24fd50b55a7bf7194e15fa868c770`, HIT |
| `stage4` compiler | 41,742,035 B, SHA-256 `fc7812caebd233a66e066c2f31e897b6e431e97f6e432f02fb8704d0f7a75435` |
| Sealed std-store manifest | SHA-256 `f644ab0b46cd11626f363c01de581f6512504cd9b3078c02d183e18acd6c28bb`; `sysroot.k2` 9,049 B SHA-256 `406c1d601230325576353580fb6dfc27002513f1512ac60c38565b01275b1d2a` |
| Candidate `out/xsh` | 1,297,888 B, SHA-256 `9b570f948a30580a0015c6d676c5e9486b8d52aac3e93243e4deb0e6161dbb35` |
| Candidate `out/xsht` | 1,529,361 B, SHA-256 `a350d0125fc00e054e5e6dae002abc5847ee5d3ad0b1a2e1bf590141f5a1dfe3` |
| Host | macOS 27.3 (Darwin 27.3.0), arm64, `sysctl.proc_translated` 0 |

Reference `.work/ref` was copied from the repo-level `transfusion/.work/ref`
(main checkout) into the lane's `.work/ref` so the paths in `oracle.py verify`
receipts resolve relative to the lane worktree.

## Implemented surface

`apps/bxsh/src/x10cli_args.blood` (from the option-surface phase) is the pure
top-level option and argument resolver:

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
  script arguments (`script_arg_index`).
- `x10cli_help_text()` reproduces the pinned `xsh --help` output byte for byte
  (1,131 bytes, SHA-256 `29efb7396f351e2b0a9c7f5f19e4779f6010492edcacb799d3490a6254b2843a`).
- `x10cli_validate_args(args, arg_start)` reports non-UTF-8 script arguments as
  `argument N is not valid UTF-8` with `N = script-arg index + 2`, checked only
  after the entry parses and checks (matching the reference, where parse/check
  diagnostics win).
- `x10cli_io_error_text(kind)` renders the Rust `std::io::Error` Display text
  (`<strerror> (os error <errno>)`) for read failures.

`apps/bxsh/src/main.blood` wires both the resolver and guest argv:

- `main()` reads raw OS argument bytes (`std.os.args_bytes()`), so invalid
  UTF-8 is detected before any lossy decoding, and calls `x10cli_run`.
- `x10cli_run` dispatches Help/Version/Startup/Reject/Run. A read of the script
  path through `std.sys.Fs.read_text` maps any `IoError` to
  `xsh: failed to read '<script>': <errno text>` and exit 2 before loading.
- `run_file(path, args, arg_start)` keeps the existing load -> check -> lower ->
  verify -> eval pipeline and diagnostic exit codes (2/3/4) for valid scripts:
  script-argument UTF-8 validation runs after check passes (reference ordering),
  then after verify it builds `guest: Vec<str>` from `args[arg_start..]` with
  `std.bytes.to_str` and calls `eval_program_args(mut p, default_limits(), guest)`
  instead of `eval_program`. Guest `main(...argv: List[Str])` now receives the
  trailing script arguments resolved by the launcher, including `SCRIPT -- ARGS`
  and `-- SCRIPT ARGS` forms. A defensive malformed-UTF-8 branch inside guest
  collection prints the same `xsh: argument N is not valid UTF-8` error (it is
  unreachable after `x10cli_validate_args`).
- Needs widened: `run_file`, `x10cli_run` and `main` now require
  `std.sys.Env` and `std.sys.Process` in addition to `Fs`, `Stdio`, `Libc`,
  matching `eval_program_args`'s host services; `apps/bxsh/package.blood`
  already declares `caps: [.Fs, .Env, .Stdio, .Process]`.
- Stdout write failures map to `xsh: failed to write stdout: ...` exit 1 like
  the reference launcher.

Not changed: `loader.load_program` still performs its own `read_text` for the
entry file; for regular script files (all parity fixtures) the pre-read is
identical and side-effect free.

## Parity selection and verification

### Option surface (38 cases)

`apps/bxsh/parity/x10cli-selection.tsv` holds 38 `xsh-file` cases covering:
no-arg help; `-h`/`--help`; `--help extra`; `-V` and `--version` with and
without trailing argument; `--startup` with and without trailing argument;
unknown short/long/lone-dash options; `-i`, `--interactive`, `--pid1`;
`--trace` and `--syscalls`; subcommands `run` and `check`; bare `--`;
`-- -x` / `-- --help` as missing paths; empty path; missing path; directory
path; `-- -x` / `-- -x a b` as dash-prefixed script; `main.xsh` with and without
trailing arguments; `SCRIPT -- ARGS`; `-- SCRIPT ARGS`; and arguments that look
like options (`--x`, `--help`, `--startup`, `-V`, `-x`, empty string) after the
script.

Reference observations: `receipts/TRF-39/reference-set.json` (per-case receipts
in `receipts/TRF-39/reference/cases/reference/`). Candidate verification with
`oracle.py verify` reports `pass: true`, `{"match": 38}`, no problems and no
warnings (`receipts/TRF-39/verify.json`, `receipts/TRF-39/verify/cases/{reference,candidate}/`).
S1 selection re-verified: `pass: true`, `{"match": 7}` (`receipts/TRF-39/s1-verify.json`).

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
| `x10cli-help` | `--help` | 0 | `xsh 0.0.1\n\nUsage:\n  xsh SCRIPT [ARGS...]\n  xsh -- SCRIPT [ARGS...]\n…` | (empty) | match |
| `x10cli-help-extra` | `--help extra` | 0 | `xsh 0.0.1\n\nUsage:\n  xsh SCRIPT [ARGS...]\n  xsh -- SCRIPT [ARGS...]\n…` | (empty) | match |
| `x10cli-help-short` | `-h` | 0 | `xsh 0.0.1\n\nUsage:\n  xsh SCRIPT [ARGS...]\n  xsh -- SCRIPT [ARGS...]\n…` | (empty) | match |
| `x10cli-interactive` | `-i` | 2 | (empty) | `xsh: interactive mode moved to `xshi`; run `xshi` instead\n` | match |
| `x10cli-interactive-long` | `--interactive` | 2 | (empty) | `xsh: interactive mode moved to `xshi`; run `xshi` instead\n` | match |
| `x10cli-missing` | `missing.xsh` | 2 | (empty) | `xsh: failed to read 'missing.xsh': No such file or directory (os error 2…` | match |
| `x10cli-noargs` | `(none)` | 0 | `xsh 0.0.1\n\nUsage:\n  xsh SCRIPT [ARGS...]\n  xsh -- SCRIPT [ARGS...]\n…` | (empty) | match |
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
| `x10cli-trace-moved` | `--trace` | 2 | (empty) | `xsh: trace options moved to `xsht trace`; run `xsht trace SCRIPT [ARGS..…` | match |
| `x10cli-trace-moved-syscalls` | `--syscalls` | 2 | (empty) | `xsh: trace options moved to `xsht trace`; run `xsht trace SCRIPT [ARGS..…` | match |
| `x10cli-unknown-dash` | `-` | 2 | (empty) | `xsh: unknown xsh option '-'\n` | match |
| `x10cli-unknown-long` | `--bogus` | 2 | (empty) | `xsh: unknown xsh option '--bogus'\n` | match |
| `x10cli-unknown-short` | `-x` | 2 | (empty) | `xsh: unknown xsh option '-x'\n` | match |
| `x10cli-version` | `--version` | 0 | `xsh 0.0.1\n` | (empty) | match |
| `x10cli-version-extra` | `--version extra` | 2 | (empty) | `xsh: --version does not take arguments\n` | match |
| `x10cli-version-short` | `-V` | 0 | `xsh 0.0.1\n` | (empty) | match |
| `x10cli-version-short-extra` | `-V extra` | 2 | (empty) | `xsh: -V does not take arguments\n` | match |

### Guest argv surface (12 cases, resolved)

The prior pending-X12a argv cases now verify. `apps/bxsh/parity/x10cli-argv-selection.tsv`
promotes them with reference record `receipts/TRF-39/argv-reference-set.json`
(per-case receipts in `receipts/TRF-39/argv-reference/`); candidate verification
reports `pass: true`, `{"match": 12}` (`receipts/TRF-39/verify-argv.json`,
per-case receipts in `receipts/TRF-39/argv-verify/`). The older
`receipts/TRF-39/pending-x12a-selection.tsv` with
`receipts/TRF-39/pending-x12a-reference-set.json` also now verifies
`pass: true`, `{"match": 12}` (`receipts/TRF-39/pending-x12a-verify.json`,
`receipts/TRF-39/pending-x12a-verify/`) and is kept as the historical bridge
selection.

| Case | Args | Ref exit | Ref stdout | Ref stderr | Candidate verdict |
| --- | --- | ---: | --- | --- | --- |
| `x10cli-argv-ab` | `argv.xsh a b` | 0 | `len=2\narg=[a]\narg=[b]\n` | (empty) | match |
| `x10cli-argv-dashdash` | `argv.xsh -- --` | 0 | `len=1\narg=[--]\n` | (empty) | match |
| `x10cli-argv-dashdash-a-dash-b` | `argv.xsh -- a -- b` | 0 | `len=3\narg=[a]\narg=[--]\narg=[b]\n` | (empty) | match |
| `x10cli-argv-dashdash-ab` | `argv.xsh -- a b` | 0 | `len=2\narg=[a]\narg=[b]\n` | (empty) | match |
| `x10cli-argv-dashdash-script-ab` | `-- argv.xsh a b` | 0 | `len=2\narg=[a]\narg=[b]\n` | (empty) | match |
| `x10cli-argv-dashdash-x` | `argv.xsh -- --x` | 0 | `len=1\narg=[--x]\n` | (empty) | match |
| `x10cli-argv-empty` | `argv.xsh -- ""` | 0 | `len=1\narg=[]\n` | (empty) | match |
| `x10cli-argv-help` | `argv.xsh --help` | 0 | `len=1\narg=[--help]\n` | (empty) | match |
| `x10cli-argv-none` | `argv.xsh` | 0 | `len=0\n` | (empty) | match |
| `x10cli-argv-space` | `argv.xsh a b` | 0 | `len=1\narg=[a b]\n` | (empty) | match |
| `x10cli-argv-startup` | `argv.xsh --startup` | 0 | `len=1\narg=[--startup]\n` | (empty) | match |
| `x10cli-argv-version` | `argv.xsh -V` | 0 | `len=1\narg=[-V]\n` | (empty) | match |

## Tests

`apps/bxsh/tests/x10cli_tests.blood` now has 10 tests (9 from the option phase
plus `x10cli_dispatch_guest_argv_reaches_spread_main`, a seeded `(seed: u64)`
test proving guest argv length and element values reach a spread `main(...argv)`
through `SCRIPT -- ARGS`, including an empty argument, a single plain argument,
and no arguments). Tests use `std.sys.Env.Test`, `std.sys.Stdio.Capture`,
`std.sys.MemFs`, `std.sys.Process.Test` and `std.os.Libc`; invalid UTF-8
ordering remains covered by `x10cli_dispatch_argument_utf8_validation_ordering`.

Stage4 uncached command and receipt:

```
cd <WT>/.work/chain/apps-ws
env BLOOD_STD_STORE=<WT>/.work/chain/dev-std-store BLOOD_OBJ_CACHE=0 \
  BLOOD_NO_VERDICT_CACHE=1 <CACHE>/devbuild/entries/c580e06d.../stage4 \
  --db <WT>/.work/chain/db-apps --json test bxsh
```

Result (`receipts/TRF-39/test-bxsh.json`): `ok: true`, `picked: 61`,
`executed: 61`, `passed: 61`, `failed: 0`, `skipped: 0`, `refused: 0`,
`exit_code: 0`, 0 cached. x10cli tests executed:

- `bxsh.x10cli_dispatch_argument_utf8_validation_ordering`
- `bxsh.x10cli_dispatch_guest_argv_reaches_spread_main`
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

## D10 smoke (unchanged Buildlib fixture)

Copied `.work/d10/ci_filter.xsh` (SHA-256
`c7491b854098a3c5048817510868be2e89329f9214d506f717a4e4f3ae277038`) and
`example-table.txt` (SHA-256
`121fe9d3e99f6d98022621a1cc634007a5118830d0a9d0ddcabb394fed35b54e`) into a
scratch directory and ran the committed candidate `out/xsh` under
`env -i PATH=/usr/local/bin:/usr/bin:/bin HOME=<run> TMPDIR=<run> LC_ALL=C.UTF-8`:

1. `xsh ci_filter.xsh -- paths example-table.txt TODO.md`
   - exit 0; stdout `code=false\ngroups={"code":false}\n` — 33 bytes, SHA-256
     `91c372e27bed373d51ea6eb566a49349312e0acf46dc29a17d880ed92e6a2d52`;
     stderr 0 bytes, SHA-256
     `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`.
   - byte-identical to the pinned reference output (`.work/d10/ref-run/paths.out`).
2. `CI_NEEDS='{"ci-filter":{"result":"failure"}}' xsh ci_filter.xsh -- aggregate`
   - exit 1; stdout 0 bytes; stderr `not ok: ci-filter failure\n` — 26 bytes,
     SHA-256 `c4ffc003d5e79816a5744d0bd289909e1159080003546fd677965e047e37927a`.
   - byte-identical to the pinned reference output (`.work/d10/ref-run/agg.err`).

Outputs and notes: `receipts/TRF-39/d10-smoke/{paths.out,paths.err,agg.out,agg.err,README.txt}`.
Both reference comparisons returned `cmp` equal (`paths-match-ref`,
`agg-match-ref`).

## Protected frontier subset

`python3 scripts/frontier.py run --candidate .work/chain/out/xsht
--candidate-xsh .work/chain/out/xsh --source <MAIN>/.work/xsh-ref
--reference-dir apps/bxsh/compat/reference/native --out-dir <WT>/.work/frontier/subset
--timeout 10 --jobs 2 --memory-mb 512 --baseline apps/bxsh/compat/frontier/baseline.json
--file tests/xsh/assertion-report-message.xsh --file tests/xsh/callable-map.xsh
--file tests/xsh/full-inference-signal-iteration.xsh
--file tests/xsh/generic-proc-bare-returns.xsh --file tests/xsh/stdlib/cpu.xsh`
ran 8 tests in the 5 selected files: `counts.matched: 8`, `differ: 0`,
`refused: 0`, `protected.matched: 8` (all 8 in-filter tests match; the command
exits 1 because `frontier.py` reports out-of-filter baseline ids as regressed
when a subset is run, which the brief says to ignore). Artifacts:
`receipts/TRF-39/frontier-subset/{run.json,frontier.tsv}`.

## Build and reproduce

```
export XDG_CACHE_HOME=<CACHE>
export HOME="$PWD/.work/home" TMPDIR="$PWD/.work/tmp" BLOOD_COLOR=never
mkdir -p .work/home .work/tmp
sh bootstrap/buildlib-tasks build.xsh run apps/build
```

The build log (`.work/chain/logs/dev-apps-build.log`) records `dev-store HIT`
on identity `<CACHE>/devbuild/entries/c580e06dc39b6550c04071477f3f0db493c24fd50b55a7bf7194e15fa868c770`,
a fresh per-worktree std-store copy, both `query-v2` `ok` builds (15 s and 8 s)
and the two `app` lines with the digests above. `scripts/bootstrap-macho.sh`
printed its cached-runtime note as non-fatal; the binaries are produced and
executable and are the ones verified.

Reference recording / candidate verification (option and argv selections):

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
  --scratch .work/tmp/x10cli-oracle-verify \
  --out receipts/TRF-39/verify.json --sanitize-receipts

python3 scripts/oracle.py record-reference \
  --selection apps/bxsh/parity/x10cli-argv-selection.tsv \
  --cases-root apps/bxsh/parity/cases --reference-dir .work/ref \
  --receipt-dir receipts/TRF-39/argv-reference \
  --scratch .work/tmp/x10cli-argv-ref \
  --build-record receipts/oracle/build/reference-build.json \
  --out receipts/TRF-39/argv-reference-set.json --sanitize-receipts

python3 scripts/oracle.py verify \
  --selection apps/bxsh/parity/x10cli-argv-selection.tsv \
  --cases-root apps/bxsh/parity/cases --reference-dir .work/ref \
  --candidate-dir .work/chain/out \
  --reference-record receipts/TRF-39/argv-reference-set.json \
  --build-record receipts/oracle/build/reference-build.json \
  --receipt-dir receipts/TRF-39/argv-verify \
  --scratch .work/tmp/x10cli-argv-verify \
  --out receipts/TRF-39/verify-argv.json --sanitize-receipts
```

## Negative controls

Option-surface mutant candidate `xsh` wrappers in `receipts/TRF-39/controls/`
delegate to the real candidate binary but alter one launcher behavior;
`receipts/TRF-39/run-controls.sh` renders them into a scratch bin dir
(`@CANDIDATE@` substituted, no host paths in committed templates) and runs
`oracle.py verify` on the 38-case option selection, requiring exit 1 (mismatch).
Each wrapper is strict POSIX `sh` with `set -eu`, explicit `TMPDIR`, trap
cleanup; `shellcheck --shell=sh --enable=check-extra-masked-returns` and
`dash -n` pass on all controls and runners. `busybox ash` was not installed on
this host, so the BusyBox run is deferred/unqualified.

| Control script | Mutation | Oracle result | Mismatch verdict / cases |
| --- | --- | --- | --- |
| `controls/candidate-help-extra.sh` | appends `extra\n` to stdout for no-arg/`-h`/`--help` | `pass: false`, `{match: 34, mismatch: 4}` | `stdout-mismatch` on `x10cli-noargs`, `x10cli-help`, `x10cli-help-short`, `x10cli-help-extra` |
| `controls/candidate-unknown-exit.sh` | exits 1 instead of 2 for `--bogus` | `pass: false`, `{match: 37, mismatch: 1}` | `termination-mismatch` on `x10cli-unknown-long` |
| `controls/candidate-missing-stderr.sh` | rewrites `No such file or directory` in stderr | `pass: false`, `{match: 34, mismatch: 4}` | `stderr-mismatch` on `x10cli-missing`, `x10cli-empty-path`, `x10cli-dashdash-option`, `x10cli-dashdash-help` |
| `controls/candidate-drop-argv.sh` | drops every trailing script argument | `pass: false`, `{match: 1, mismatch: 11}` on the 12-case argv selection | `stdout-mismatch` on 10 cases, plus `termination-mismatch,stdout-mismatch,stderr-mismatch` on `x10cli-argv-dashdash-script-ab` (which passes `--` as script) |

Raw receipts: `receipts/TRF-39/negative-controls/candidate-{help-extra,unknown-exit,missing-stderr,drop-argv}.json`.
The argv differential was additionally checked directly: candidate `xsh argv.xsh`
prints `len=0\n`, while `xsh argv.xsh -- a b` prints
`len=2\narg=[a]\narg=[b]\n` (saved as
`receipts/TRF-39/negative-controls/argv-{noargs,ab}.txt`); swapping the
expected output for the two runs would fail, and the drop-argv mutant shows
the recorded oracle expectation turning red. Reproduce with
`sh receipts/TRF-39/run-controls.sh [candidate-xsh-path]` and
`sh receipts/TRF-39/run-argv-controls.sh [candidate-xsh-path]` (defaults to
`<WT>/.work/chain/out/xsh`). A transient `oracle.py` `getpgid`
`ProcessLookupError` race was observed once on an earlier lane run; the final
control reruns had no `invalid-reference` or setup-error verdicts.

## Files changed on this branch

- `apps/bxsh/src/main.blood` (modified): guest argv collection from
  `args[arg_start..]` via `std.bytes.to_str` and `eval_program_args`; widened
  needs with `std.sys.Env` and `std.sys.Process`; option resolver dispatch,
  read-failure mapping and UTF-8 validation ordering retained.
- `apps/bxsh/tests/x10cli_tests.blood` (modified): added seeded
  `x10cli_dispatch_guest_argv_reaches_spread_main`; test layers include
  `std.sys.Process.Test`.
- `apps/bxsh/parity/x10cli-argv-selection.tsv` (new): 12 promoted argv cases.
- `receipts/TRF-39/`: updated `README.md`, `verify.json` + `verify/`,
  `verify-argv.json` + `argv-verify/`, `argv-reference-set.json` +
  `argv-reference/`, `pending-x12a-verify.json` + `pending-x12a-verify/` (now
  passing), `test-bxsh.json`, `check-bxsh.json`, `s1-verify.json`,
  `d10-smoke/`, `frontier-subset/`, `negative-controls/` + `controls/` +
  `run-argv-controls.sh`.
- Carried from the merged option-surface phase (#26): `apps/bxsh/src/x10cli_args.blood`,
  `apps/bxsh/parity/x10cli-selection.tsv`, `apps/bxsh/parity/cases/x10cli-*/`,
  `receipts/TRF-39/{reference-set.json,reference/,pending-x12a-selection.tsv,pending-x12a-reference-set.json,pending-x12a-reference/}`.

## Gaps / deferred

- **Fixed-arity `main(argv: List[Str])`:** the brief mentioned this form, but
  the pinned reference rejects it with `err[compact.main-missing-spread]`
  ("proc main must use the spread form `(...argv: List[Str])` to receive script
  arguments; ..."), while the current candidate evaluator accepts it and binds
  argv. This is evaluator/checker behavior in X12a-owned files and was not
  changed here or added as a parity case; the reference-matching spread form is
  verified 12/12. Reported for the captain/X12a to decide.
- **Byte main (`main(...argv: List[Bytes])`):** the reference selects raw-byte
  arguments for a byte-typed main; not probed or implemented here (X12a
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
- **Frontier subset exit status:** `frontier.py` exits 1 on a subset because
  baseline ids outside `--file` filters are listed as regressed; all 8 in-filter
  tests and `protected.matched: 8` match (the protected 486 baseline is
  unchanged).
- No Linux/musl/ELF or PTY/PID-1 qualification is claimed.

## Standards applied

`standards select --base bddb9eab0ac6ef7358bf18446dcfd839ffa56817` selects
`cli-interrupt`, `error-model`, `executable-contracts`, `lifecycle-concurrency`,
`portability`, `shell`, and `typed-values` for the changed control scripts,
tests and README. Applied: the argv control and runner are strict POSIX
`#!/bin/sh` with `set -eu`, explicit `TMPDIR`, `PATH` retaining
`/usr/sbin:/sbin`, and temp-file traps (`EXIT` plus `HUP`/`INT`/`TERM` handlers
mirroring the three existing lane controls, which exit 129/130/143 after
cleanup); `shellcheck --shell=sh --enable=check-extra-masked-returns` and
`dash -n` pass on the new control and runner (and on the existing controls and
runner). `cli-interrupt` and `lifecycle-concurrency` trigger only on the
wrapper's temp-file trap; both wrappers are instantaneous test doubles that
supervise no long-running work, clean their two temp files on normal and signal
exit, and leave no partial artifact. The CLI closed set is the `X10CliKind` enum
parsed at the boundary and rendered once; tests assert full CLI text only where
the reference launcher text is the compatibility contract.
