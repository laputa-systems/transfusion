# Frontier lower-b lane — test helper options and standard module call lowering

Scope: macOS arm64 (`Darwin 27.3.0 arm64`) only. This is compatibility-frontier
work, not platform qualification; no Linux/musl/ELF qualification is claimed.
Production XSH and the frozen reference source `<MAIN>/.work/xsh-ref` were not
modified. Pins, locks, provenance, scripts, libraries, compatibility baselines
and other lanes' files were not modified. Paths are sanitized: `<WT>` is the
lane worktree, `<MAIN>` the main checkout, `<CACHE>` the shared cache.

## Merged-tree update (`origin/main` `a8074258`, merge `7974ad08`)

`origin/main` advanced to `a8074258` (PR #54 frontier-mismatch: `checker.blood`,
`core.blood`, 13 new `frontier_mismatch_tests` and PR #55 D10 receipts) after
the `f0ff3609` merge. Merge commit `7974ad08` resolves the only conflict
(`apps/bxsh/src/checker.blood`); `evaluator.blood`, `lower.blood`, `ir.blood`,
`x12a_std.blood`, `core.blood` and the test files auto-merged.

Conflict resolution kept both sides:

- Replaced the lane's older-style `std_module_result` body with main's rewritten
  table (hoisted `it`/`st`/`bo`/`by`/`pt`/`ut`/`er`, `record_ty`/
  `result_record_ty`, `system` typing via `Uname`/`MemInfo`/`ExecUnits`/
  `OsRelease`, json `encode`/`encode_lines`/`decode`/`get`/`read`/`remove`/
  `set`/`write`/`write_lines`; main's `fs`/`unix`/`process`/`user`/`group`/
  `tui`/`time`/`hash`/`env`/`io`/`regex`/`cpu`/`error`/`cli`/`applet`/`linux`
  tables); kept the lane's `shlex` typing block and the `json.get` 3-argument
  fallback typing in `Checker.std_call`.
- Registered `system` and `shlex` in `std_module_has_runtime` (main `a8074258`
  types `system.*` but did not mark it runtime; the lane's evaluator
  implements it). Removed the duplicate registration pair created by the
  auto-merge.
- Dropped the lane's duplicate `Uname`/`SystemMemory`/`SystemOsRelease`/
  `SystemExecutionUnits` `add_builtin_record_fields` branches because main's
  `Uname`/`MemInfo`/`ExecUnits`/`OsRelease` branches cover the same fields.
- Kept the lane's `CK_CALL_TEST_RUN_XSH` tagging and 7-operand/9-operand test
  helper lowering, `CK_CALL_FNVAL` for record-field callable calls,
  `method_args_plain` argument walking on `ext`/`ext_or`,
  `remove`/`write_atomic`/`chmod`/`symlink` and `metadata`/`stat`/`du`, the
  evaluator nested test runner options and system/shlex/json
  `call_module_core` implementations.
- Main's test files (`ownership_tests`, `fail_closed_tests`,
  `frontier_methods_tests`, `frontier_mismatch_tests`, `repomod_runtime_tests`)
  are kept alongside `frontier_lower_b_tests`.

Merged-tree identities and gates:

| Input | Value |
| --- | --- |
| Merged main | `a80742589555499fc385b98dad6992ddac97851a` (PR #54 frontier-mismatch) |
| Merge commit | `7974ad08` (parents `570c2fc1` and `a8074258`) |
| Compiler | Blood v0.0.22 dev-store identity `5e9418e7aad93f581ccfa2e62e9f1ac3c62b936e1dc39af84679fa0d7eeedb1c` (`HIT`) |
| Merged `xsh` | `1,962,176 B`, SHA-256 `a9a5c742d2353e71aec7e9c65f1772f7d27da88ec02cb0479059f31c1090ae7f` |
| Merged `xsht` | `2,210,433 B`, SHA-256 `d9244629e34316ef1ab86253881fc13fc83f0a522691b57fc53f60302d03dc5f` |

Merged-tree gates (same commands as below):

- Build: `dev-store HIT 5e9418e7...`, wrapper `rc=0`, both `bxsh.main` and
  `bxsht.main` `ok:true` with 0 diagnostics.
- `stage4 --json check` (fresh DB `db-lb4-check`): `ok: true`, 0 diagnostics.
- `stage4 --json test bxsh` uncached (fresh DB `db-lb4-test`,
  `BLOOD_NO_VERDICT_CACHE=1 BLOOD_OBJ_CACHE=0`): picked 119, executed 119,
  cached 0, passed 119, failed 0, skipped 0, refused 0 (99 main + 13
  `frontier_mismatch_*` + 7 `frontier_lower_b_*`).
- S1 oracle: `pass: true`, problems `[]`, verdicts `{"match": 7}`.
- x12a oracle: `pass: true`, problems `[]`, verdicts `{"match": 2}`.
- argv oracle (`x10cli-argv-selection.tsv`, `receipts/TRF-39/argv-reference-set.json`):
  `pass: true`, problems `[]`, verdicts `{"match": 12}`.
- Scoped strict-340 protected sweep (`--baseline
  apps/bxsh/compat/frontier/baseline.json`, 100 protected files, 1,024 tests,
  `--jobs 4 --timeout 10 --memory-mb 512`, elapsed 527.6 s, `problems: []`):
  `matched 372` (all passed), `refused 0`, `differ 652`; **protected 340/340
  matched, `regressed []`**. First-cause buckets: `match 372`,
  `outcome/passed-to-failed 651`, `error/memory-limit 1`. The lane matches one
  more protected-file test than main `a8074258`'s own scoped sweep (371 matched
  / 653 differ); the known `test-boot-clock` live-clock flake did not fire on
  this run.

An earlier pre-dedupe build of the same merge (`xsh` `f173e4d8...`, `xsht`
`d86d3c51...`, before removing the duplicate `system`/`shlex` runtime
registration) scored the same gates and a scoped sweep of `matched 371`,
`refused 0`, `differ 653`, where the protected id
`core/tests/test-boot-clock.xsh::test_the_live_boot_clock_is_ahead_of_the_process_monotonic_origin`
hit the known same-ms timing flake (`assertion failed: boot.ns > stamp.ns`);
rerunning `core/tests/test-boot-clock.xsh` alone passed that id (4 matched, 1
differ: the non-protected `test_a_boot_reading_is_neither_a_stamp_nor_wall_time`
also differs there). No time code was changed; the final build passed clean.
A full 17,829-test sweep was not rerun for this merge (scoped sweep + oracles
only, matching PR #54's own verification scope); the last full sweep was the
`f0ff3609` merge (`.work/frontier/lower-b-full2`, matched 573, refused 14,879,
differ 2,377).

## Merged-tree update (`origin/main` `f0ff3609`, merge `99ccb729`)

The lane was merged with `origin/main` `f0ff3609` (PR #53 repomod-runtime) in
merge commit `99ccb729`. Conflict resolution kept both sides:

- `checker.blood` `std_module_has_runtime`: main's `codec`/`toml`/`set` plus the
  lane's `system`/`shlex` and main's `json`.
- `checker.blood` Path methods: main's `Result[Bool, Error]` for
  `exists/executable/is_dir/is_file/is_symlink`, `relative_to/strip_prefix`,
  `ext/ext_or`, and `glob`, with `method_args_plain` argument walking added to
  `ext/ext_or` (and kept on `remove`/`write_atomic`/`chmod`/`symlink`/
  `metadata`/`stat`/`du`).
- `evaluator.blood` nested `test.run_script` runner: kept the lane's stdin/env
  overlay setup and added main's `cli_has_entries`/`x12a_cli_prevalidate`
  dispatch; removed the now-dead duplicate `json.encode` branch so the lane's
  `json.encode/encode_lines/get/read/write` implementation is the only one
  (main's `codec.encode` still uses `x12a_json_encode`).
- `lower.blood`, `ir.blood`, `x12a_std.blood` auto-merged; main's new lowering
  and runtime helpers are preserved.
- Main's test adjustments (`ownership_tests`, `fail_closed_tests`,
  `frontier_methods_tests`, new `repomod_runtime_tests`) are kept alongside
  `frontier_lower_b_tests`.

Merged-tree identities and gates:

| Input | Value |
| --- | --- |
| Merged main | `f0ff3609fc8b867b24331cc6cbd5ee80b9a19299` (PR #53; `origin/main` later moved to `a8074258`, not merged here) |
| Merge commit | `99ccb729` (branch commits `e8a5d32d`, `99ccb729`, receipt update) |
| Compiler | Blood v0.0.22 dev-store identity `5e9418e7aad93f581ccfa2e62e9f1ac3c62b936e1dc39af84679fa0d7eeedb1c` (`HIT`) |
| Merged `xsh` | `1,846,544 B`, SHA-256 `c844303c53f3fff39647ac0cb4164a77b92a162294e7d74e159cd2cd428f54fc` |
| Merged `xsht` | `2,111,201 B`, SHA-256 `48f825d062ed95b971a7949c04adb5c73304c4176af15a4056cd62303490863c` |

Merged-tree gates (same commands as below):

- Build: `dev-store HIT 5e9418e7...`, wrapper `rc=0`, both `bxsh.main` and
  `bxsht.main` `ok:true` with 0 diagnostics.
- `stage4 --json check` (fresh DB `db-lower-b-check`): `ok: true`, 0
  diagnostics.
- `stage4 --json test bxsh` uncached (fresh DB `db-lower-b-test`,
  `BLOOD_NO_VERDICT_CACHE=1 BLOOD_OBJ_CACHE=0`): picked 106, executed 106,
  cached 0, passed 106, failed 0, skipped 0, refused 0 (99 main + 7
  `frontier_lower_b_*`).
- S1 oracle: `pass: true`, problems `[]`, verdicts `{"match": 7}` (earlier
  attempts hit the known transient oracle `ProcessLookupError` setup error).
- x12a oracle: `pass: true`, problems `[]`, verdicts `{"match": 2}`.
- argv oracle (`x10cli-argv-selection.tsv`, `receipts/TRF-39/argv-reference-set.json`):
  `pass: true`, problems `[]`, verdicts `{"match": 12}` (earlier attempt hit
  one transient `invalid-reference` setup error).
- Protected scoped strict-340 sweep (`--baseline
  apps/bxsh/compat/frontier/baseline.json`, 100 protected files, 1,024 tests,
  `--jobs 4`): protected count 340, matched 340, `regressed: []`,
  `problems: []` (350 matched total).
- Full strict sweep without `--baseline` into `.work/frontier/lower-b-full2`
  (`--jobs 8 --timeout 10 --memory-mb 512`): complete full scope 1,235 files /
  17,829 tests, `problems: []`; matched **573** (all passed), refused 14,879,
  differ 2,377; all 340 baseline protected ids appear as `match` (missing 0,
  notmatch 0).

Merged first-cause distribution (non-matching rows):

| first cause | merged | lower-b alone | baseline |
| --- | ---: | ---: | ---: |
| `refused/check.type-mismatch` | 10,146 | 7,824 | 7,833 |
| `refused/lower.unsupported` | 1,900 | 4,591 | 5,498 |
| `outcome/passed-to-failed` | 2,355 | 2,414 | 1,686 |
| `refused/check.display-conversion` | 2,299 | 2,130 | 2,140 |
| `matched` | 573 | 500 | 340 |
| `refused/check.slice-type` | 209 | 27 | 27 |
| `refused/check.unresolved-call` | 145 | 145 | 145 |
| `refused/check.unresolved-name` | 92 | 77 | 77 |
| `refused/check.unknown-type` | 46 | 46 | 46 |
| `refused/check.unknown-method` | 19 | 0 | 0 |
| `outcome/skipped-to-failed` | 18 | 37 | 2 |
| `refused/check.named-arg` | 14 | 14 | 14 |
| `refused/check.unknown-field` | 9 | 9 | 9 |
| `error/memory-limit` | 3 | 5 | 3 |
| `signaled/signal-11` | 1 | 1 | 0 |

Merged per-family before → after (committed baseline → merged sweep):

| detail | baseline | lower-b alone | merged |
| --- | ---: | ---: | ---: |
| `standard module call is not lowered` | 1,326 | 2,877 | 645 |
| `test.expect option is not lowered` | 794 | 0 | 0 |
| `test.run_script option is not lowered` | 166 | 0 | 0 |
| `test.run_script positional option is not lowered` | 139 | 0 | 0 |
| `call target is not resolved by the checker` | 58 | 0 | 0 |
| all `refused/lower.unsupported` | 5,498 | 4,591 | 1,900 |
| strict matched total | 340 | 500 | 573 |

The remaining 645 `standard module call is not lowered` rows (45 files) are
mostly `unix.*` (289 call sites), `cli.*` (232), `linux.*` (141), `mime.*`,
`ini.*`, `yaml.*`, `toml.*`, `codec.*`, `csv.*`, `module.load`, `user.*`,
`system.*`, `compression.*`, `dns.*`, `crypto.*`, `net.*`, `elf.*`, `archive.*`,
`applet.*`, all still failing closed.

## Earlier lane-only inputs (`origin/main` `5d8e47a6`)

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
- Standard modules still failing closed at lowering when not implemented
  (645 rows / 45 files on the merged tree): mostly `unix.*`, `cli.*`,
  `linux.*`, `module.load`, `mime.*`, `ini.*`, `yaml.*`, `toml.*`, `codec.*`,
  `csv.*`, `user.*`, `system.*`, `compression.*`, `dns.*`, `crypto.*`, `net.*`,
  `elf.*`, `archive.*`, `applet.*`, `patch.*`, `hash.*`, `diff.*`.
  Main's merged work covers `codec`/`toml`/`set`/`fs.children`/IO stdin and
  main's pipelines/cli dispatch. The lane's `shlex` covers
  `quote`/`join`/`split`; `system` covers `uname`/`hostname`/`memory`/
  `os_release`/`execution_units`/`long_double_precision`; `json` covers
  `encode`/`encode_lines`/`get`/`read`/`write`. Unimplemented members still
  return `EVAL_UNSUPPORTED`: `system.parse_long_double`,
  `system.format_long_double`, `system.locale_numeric_info`,
  `system.locale_time_info`, `system.test_host`, and JSON
  `remove`/`set`/`write_lines`/`declared_keys`; `json.encode` ignores
  `field_order` and numeric/float JSON extension paths remain outside the
  existing IR surface.
- Test-process helpers `test.linux_fake`/`test.unix_fake` remain
  `EVAL_UNSUPPORTED`; `test.mock`/`test.calls`/`test.timeout` remain
  unimplemented.
- `process.argv_words` remains unsupported at runtime.
- Nested `test.run_script`/`test.expect` scripts resolve `use` imports through
  file-relative lookup and the call's `XSH_MODULE_PATH` env overlay only; the
  outer `xsht-config.ini` `module_path` roots are not inherited (the reference
  test runner passes its module root to the child). This is why the
  non-protected `core/tests/test-boot-clock.xsh::test_a_boot_reading_is_neither_a_stamp_nor_wall_time`
  differs (it expects `[check.type-mismatch]` from an inner script that imports
  `core.lib.*`).
- One non-protected `signaled/signal-11` (stack overflow in
  `tests/xsh/defer-blocks.xsh`) remains; `refused/check.unknown-method` 19 and
  `refused/check.slice-type` 209 come from main's newer checker surface, not
  this lane.
