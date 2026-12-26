# Frontier lower-b lane — test helper options and standard module call lowering

Scope: macOS arm64 (`Darwin 27.3.0 arm64`) only. This is compatibility-frontier
work, not platform qualification; no Linux/musl/ELF qualification is claimed.
Production XSH and the frozen reference source `<MAIN>/.work/xsh-ref` were not
modified. Pins, locks, provenance, scripts, libraries, compatibility baselines
and other lanes' files were not modified. Paths are sanitized: `<WT>` is the
lane worktree, `<MAIN>` the main checkout, `<CACHE>` the shared cache.

## Inputs

| Input | Value |
| --- | --- |
| Base | `origin/main` `5d8e47a606ad58ef64cbc34aec1535558ee3dc10` |
| Compiler | Blood v0.0.22 dev-store identity `5e9418e7aad93f581ccfa2e62e9f1ac3c62b936e1dc39af84679fa0d7eeedb1c` (`HIT`) |
| Candidate `xsh` | SHA-256 `f82b850c4a8fd432d7258fc4fb42d92bc2cc55070f74d88985f912a4af96eebd` |
| Candidate `xsht` | SHA-256 `8c229899f5f631ed2c110cdafc5c4dad06c38a4d36a7511b222dfb714bfd0943` |
| Protected baseline | `apps/bxsh/compat/frontier/baseline.json` (strict-v1, 340 protected) |

## Changes

- `apps/bxsh/src/lower.blood`: `test.run_script`/`test.run_xsh` and
  `test.expect` bind named and positional arguments to their reference
  signatures in declaration order (`ctx`, `source`, `args`/`script_args`,
  `env`, `stdin`, `name`; `test.expect` adds `status`, `stderr`, `stdout`).
  `OP_TEST_RUN` carries 7 operands (with kind flag for `run_xsh` and its
  `xsh_args`), `OP_TEST_EXPECT` carries 9, and defaults are emitted for omitted
  options. Unknown named options and extra positional forms still fail closed
  with `lower.unsupported`.
- `apps/bxsh/src/ir.blood`: verifier requires the 7-operand `OP_TEST_RUN` and
  9-operand `OP_TEST_EXPECT` operand layouts.
- `apps/bxsh/src/evaluator.blood`: evaluates the test options. Nested scripts
  receive the `env` overlay (visible to `env.get/get_or/bool` and module
  resolution), `stdin` bytes (visible to `io.stdin_*`), `args`, and `name`
  (used to build the temporary script path under `ctx.temp_root`). Nested
  stdout/stderr capture includes `io.write_stdout*`/`write_stderr*`.
  `test.expect` checks status then stderr/stdout fragments and returns
  `AssertionError.Failed` on mismatch. Nested scripts resolve `use` imports
  through file-relative lookup and `XSH_MODULE_PATH` (config roots remain the
  caller's responsibility). `run_xsh` accepts only empty/`--` xsh arguments;
  other xsh options fail closed with `EVAL_UNSUPPORTED`.
  Standard module coverage added: `system` (`uname`, `hostname`, `memory`,
  `os_release`, `execution_units`, `long_double_precision` for macOS arm64),
  `shlex` (`quote`, `join`, `split`), and `json` (`encode`, `encode_lines`,
  `get`, `read`, `write`). `call_module_core` also keeps top-level plain
  evaluation's `env` unsupported (`host service env is not available`) while
  allowing nested overlay lookup.
- `apps/bxsh/src/checker.blood`: adds `CK_CALL_TEST_RUN_XSH`, system record
  fields and result types, shlex/json result types and `json.get`'s 3-argument
  fallback type, registers `system`/`shlex`/`json` as runtime modules, checks
  arguments of Path methods that previously returned before walking their
  arguments (`exists`/`remove`/`write_atomic`/`symlink`/`metadata`/...), and
  tags record-field callable calls as `CK_CALL_FNVAL` (previously lowered as
  unresolved call targets).
- `apps/bxsh/tests/frontier_lower_b_tests.blood`: 7 seeded positive/negative
  tests covering option lowering/evaluation, nested module path resolution,
  shlex/json/system modules, mismatch failure, record-field callable calls,
  checker argument walking, and fail-closed unimplemented modules/options.

## Commands

Commands run from `<WT>` with
`XDG_CACHE_HOME=TRANSFUSION_CACHE=<CACHE> HOME=<WT>/.work/home
TMPDIR=<WT>/.work/tmp BLOOD_COLOR=never`:

```sh
sh bootstrap/buildlib-tasks build.xsh run apps/build
ENTRY=$(awk '$1 == "dev-store" && $2 == "HIT" { print $3 }' .work/chain/logs/dev-apps-build.log | tail -n 1)
STD_STORE="$PWD/.work/chain/dev-std-store"
(cd .work/chain/apps-ws && env BLOOD_NO_VERDICT_CACHE=1 BLOOD_STD_STORE="$STD_STORE" \
  BLOOD_OBJ_CACHE=0 "$ENTRY/stage4" --db "$PWD/../db-lower-b-check" --json check)
(cd .work/chain/apps-ws && env BLOOD_NO_VERDICT_CACHE=1 BLOOD_STD_STORE="$STD_STORE" \
  BLOOD_OBJ_CACHE=0 "$ENTRY/stage4" --db "$PWD/../db-lower-b-test" --json test bxsh)
python3 scripts/oracle.py verify --reference-dir <MAIN>/.work/ref \
  --candidate-dir .work/chain/out \
  --reference-record apps/bxsh/compat/reference/reference-set.json \
  --build-record receipts/oracle/build/reference-build.json \
  --receipt-dir .work/tmp/ov-s1 --path-receipts-dir .work/tmp/ov-s1/path \
  --out .work/tmp/ov-s1.json
python3 scripts/oracle.py verify --selection apps/bxsh/parity/x12a-selection.tsv \
  --reference-dir <MAIN>/.work/ref --candidate-dir .work/chain/out \
  --reference-record receipts/TRF-23/reference-set.json \
  --build-record receipts/oracle/build/reference-build.json \
  --receipt-dir .work/tmp/ov-x12a --out .work/tmp/ov-x12a.json
python3 scripts/oracle.py verify --selection apps/bxsh/parity/x10cli-argv-selection.tsv \
  --reference-dir <MAIN>/.work/ref --candidate-dir .work/chain/out \
  --reference-record receipts/TRF-39/argv-reference-set.json \
  --build-record receipts/oracle/build/reference-build.json \
  --receipt-dir .work/tmp/ov-argv --out .work/tmp/ov-argv.json
python3 scripts/frontier.py run --candidate .work/chain/out/xsht \
  --candidate-xsh .work/chain/out/xsh --source <MAIN>/.work/xsh-ref \
  $(awk '{printf "--file %s ", $0}' .work/tmp/protected-files.txt) \
  --baseline apps/bxsh/compat/frontier/baseline.json --jobs 8 --timeout 10 \
  --memory-mb 512 --out-dir .work/frontier/lower-b-protected
python3 scripts/frontier.py run --candidate .work/chain/out/xsht \
  --candidate-xsh .work/chain/out/xsh --source <MAIN>/.work/xsh-ref \
  --jobs 8 --timeout 10 --memory-mb 512 --out-dir .work/frontier/lower-b-full
```

## Gates

- Build: `sh bootstrap/buildlib-tasks build.xsh run apps/build` with
  `XDG_CACHE_HOME=TRANSFUSION_CACHE=<CACHE>` -> `dev-store HIT 5e9418e7...`,
  wrapper `rc=0`; both `bxsh.main` and `bxsht.main` built, binaries above.
- `stage4 --json check` (fresh DB `db-lower-b-check`, `BLOOD_OBJ_CACHE=0`):
  `ok: true`, 0 diagnostics.
- `stage4 --json test bxsh` uncached (fresh DB `db-lower-b-test`,
  `BLOOD_NO_VERDICT_CACHE=1 BLOOD_OBJ_CACHE=0`): picked 98, executed 98,
  cached 0, passed 98, failed 0, skipped 0, refused 0.
- S1 oracle: `pass: true`, problems `[]`, verdicts `{"match": 7}`.
- x12a oracle: `pass: true`, problems `[]`, verdicts `{"match": 2}`.
- argv oracle (`x10cli-argv-selection.tsv`, `receipts/TRF-39/argv-reference-set.json`):
  `pass: true`, problems `[]`, verdicts `{"match": 12}`.
- Protected scoped sweep (`--baseline apps/bxsh/compat/frontier/baseline.json`
  over the 100 protected files, 1,024 tests, jobs 8): protected count 340,
  matched 340, `regressed: []`, problems `[]`.
- Full strict sweep without `--baseline` into `.work/frontier/lower-b-full`
  (`--candidate .work/chain/out/xsht --candidate-xsh .work/chain/out/xsh
  --source <MAIN>/.work/xsh-ref --jobs 8 --timeout 10 --memory-mb 512`):
  complete full scope 1,235 files / 17,829 tests, `problems: []`; matched
  **500** (up from 340; all 500 passed), refused 14,872 (down from 15,798),
  differ 2,457 (up from 1,691). All 340 baseline protected ids appear as
  `match` in `.work/frontier/lower-b-full/frontier.tsv` (missing 0, notmatch
  0).
- Standards: `standards select --base 5d8e47a6` selected
  `executable-contracts` and `typed-values`. `executable-contracts` is met by
  the seeded positive/negative Blood tests and the frontier/oracle gates;
  `typed-values` concerns are the pinned language/API member names interned by
  the checker/lowerer and the reference error-kind contracts (`shlex-split`,
  `json-path`, `CodecError.UnsupportedValue`, `AssertionError.Failed`), not
  decisions on free-form user output or error text.

## Per-family counts

From committed `apps/bxsh/compat/frontier/frontier.tsv.gz`
(`refused/lower.unsupported`, 5,498 rows before):

| detail | before | after |
| --- | ---: | ---: |
| `standard module call is not lowered` | 1,326 | 2,877 |
| `test.expect option is not lowered` | 794 | 0 |
| `test.run_script option is not lowered` | 166 | 0 |
| `test.run_script positional option is not lowered` | 139 | 0 |
| `call target is not resolved by the checker` | 58 | 0 |
| all `refused/lower.unsupported` | 5,498 | 4,591 |
| strict matched total | 340 | 500 |

The `standard module call is not lowered` row total rises because the frontier
attributes one first failure per file: 120 files that previously stopped at
`test.expect`/`test.run_script` options, unresolved call targets or record-field
callable calls now reach a later unimplemented standard-module call (for
example `unix.open_fd` in `support.uu`, `cli.*`, `linux.*`). The total
`refused/lower.unsupported` count falls by 907 and strict matches rise by 160;
the remaining standard-module failures are left failing closed as listed
under Gaps. New non-protected diffs observed in the full sweep include one
SIGSEGV stack overflow in `tests/xsh/defer-blocks.xsh` (previously refused at
`test.run_script` positional lowering) and two extra `error/memory-limit` rows;
none are protected ids.

## Gaps / fail-closed dispositions

- `test.run_xsht_trace` remains runtime `EVAL_UNSUPPORTED` (trace capture is
  not implemented); `test.run_xsh` fails closed for xsh arguments other than
  empty/`--`.
- `test.skip` has no skip-outcome propagation in the runner, so reference
  `skipped` rows remain `skipped-to-failed` diffs.
- Bytes literal escape decoding in `lexer.blood` (outside this lane's owned
  paths) leaves `b"\xff\x00a"` as nine literal bytes, which blocks
  `tests/xsh/stdlib/test.xsh::test_run_script_captures_status_env_args_and_bytes`
  even though nested capture now records `io.write_stdout_bytes`.
- Standard modules still failing closed at lowering when not implemented:
  `unix.*`, `cli.*`, `linux.*`, `module.load`, `mime.*`, `yaml.*`, `toml.*`,
  `ini.*`, `user.*`, `compression.*`, `crypto.*`, `dns.*`, `elf.*`, `net.*`,
  `archive.*`, `csv.*`, `diff.*`, `hash.*`, `applet.*`, `patch.*`, `shlex`
  coverage is limited to `quote`/`join`/`split`. Within new runtime modules,
  unimplemented members still return `EVAL_UNSUPPORTED`: `system.parse_long_double`,
  `system.format_long_double`, `system.locale_numeric_info`,
  `system.locale_time_info`, `system.test_host`, and JSON
  `remove`/`set`/`write_lines`/`declared_keys`; `json.encode` ignores
  `field_order` and numeric/float JSON extension paths remain outside the
  existing IR surface.
- Test-process helpers `test.linux_fake`/`test.unix_fake` remain
  `EVAL_UNSUPPORTED`; `test.mock`/`test.calls`/`test.timeout` remain
  unimplemented.
- `process.argv_words` remains unsupported at runtime.
