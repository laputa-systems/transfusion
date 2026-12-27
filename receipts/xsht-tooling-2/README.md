# xsht tooling 2: lint dead-code/reachability rules, test runner options

Scope: macOS arm64 (`aarch64-apple-darwin`) only. Linux/musl and ELF
qualification are deferred and unrun. This lane covers the bounded slice
implemented below; the remaining Tier A xsht gaps are listed explicitly under
"Remaining gaps".

## Implemented

- `xsht lint` rules that previously failed closed with `xsht: bxsh.unsupported`:
  - `lint.dead-code` (flow analysis over statements/blocks: returns, breaks,
    continues, termination, guarded statements, if/if-let, while/loop/for,
    match arms, assert, fail, exit, wait-until, atomically/with scopes, try,
    match arm blocks; one finding per contiguous dead region).
  - `lint.unused-callable` (bundle-wide closed-world callable reachability:
    exports, `main`, `cli main`, entry tests, direct and dynamic references,
    module import aliases, default parameter expressions, local/parameter and
    resource-scope shadowing, signal hooks against final top-level bindings,
    recursive callables; diagnostics located in the declaring module and
    deduplicated across repeated module loads).
  - `lint.unused-const` (scope/shadow-aware identifier reads; exported and
    `_`-prefixed constants exempt).
  - `lint.unused-type` (type annotations, record/alias bodies, casts/patterns;
    exported and `_`-prefixed types exempt; diagnostic includes the reference
    manual-removal help line).
- `xsht-config.ini` `[dead-code]` section: `exclude = GLOB` disables
  `lint.dead-code`, `lint.unused-callable` and `lint.unused-export` for matching
  files; `public-api = GLOB` is parsed and retained in config for the
  unused-export rule follow-up.
- `lint.unused-local` scans only the function body instead of the whole file,
  so a local sharing a name with a file-level declaration is still reported
  as unused (matches reference scope resolution).
- `xsht test` runner:
  - `--cov --list` lists selection without executing (the `--cov` report path
    itself remains fail-closed).
  - `--nocapture` runs tests with capture disabled (test stdout/stderr goes
    directly to the runner's streams).
  - `--fail-fast` stops after the first failure; `running N tests` still names
    the full selection and unexecuted cases are not counted as skipped.
  - `--keep-temp` keeps a test's `ctx.temp_root`; test roots use reference
    naming `xsh-test-<pid>-<ns>-<index>-<test-name>`.
  - Failure output follows the reference report shape: case failure line,
    blank line, `failures:` block with `stdout:`/`stderr:` sections, failure
    detail, blank line before `test result:`; the failure detail is no longer
    written to stderr.
  - `--timeout`, `--jobs N>1`, `--cov` (without `--list`), `--cov-json` remain
    fail-closed with `xsht: bxsh.unsupported` (exit 2), and refusal still
    precedes selection/check diagnostics.
  - Legacy `proc test_*` declarations taking `TestContext` are rejected with
    `err[check.legacy-test-proc]` including "keep the exact declared name".
- `process.run` child stdout/stderr is captured into test capture buffers while
  test capture is active (and inherited directly under `--nocapture`).
- Runtime division-by-zero trap message uses the reference wording
  `division by zero`.
- Parser fixes required by the above: match arm `{ ... }` bodies with a single
  identifier/keyword (e.g. `{ return }`) parse as blocks unless the brace is a
  record literal; `atomically replace DEST as NAME { ... }` strips the
  `as NAME` marker from the destination expression instead of treating it as
  a type cast.

No Blood donor code was copied; the rules and runner handling are new code
implemented against the pinned reference `crates/xsht` behavior and tests.

## Files changed

- `apps/bxsh/src/xsht_lint.blood`: flow analysis and `lint.dead-code` scan;
  `lint.unused-callable` module/callable graph, scope walk, BFS and diagnostic
  ordering; `lint.unused-const` and `lint.unused-type` scans; unused-local body
  range; cross-file diagnostic deduplication; new rule selection entries.
- `apps/bxsh/src/xsht_tool.blood`: `XsToolCfg` `dead_excludes`/`public_api`,
  `[dead-code]` parsing (inline and indented lists), dead-group rule exclusion.
- `apps/bxsh/src/bxsht_runner.blood`: test option handling (`--nocapture`,
  `--fail-fast`, `--keep-temp`, `--cov --list`), failure report, legacy test
  proc diagnostic in test preparation, early refusal for remaining options.
- `apps/bxsh/src/parser.blood`: match arm brace heuristic (shorthand-only
  record early return), atomically destination `as NAME` handling.
- `apps/bxsh/src/evaluator.blood`: `Outcome.cap_out`/`cap_err`/`temp_root`,
  `eval_fn_entry_test(capture, keep_temp)`, reference `xsh-test-...` temp root
  naming, `process.run` capture under test capture, `division by zero` text.
- `apps/bxsh/tests/xsht_tooling2_tests.blood` (new): positive and negative
  controls for dead-code, unused-callable, unused-const, unused-type,
  `[dead-code] exclude`, and runner `--cov --list`/`--nocapture`/`--fail-fast`.
- `apps/bxsh/tests/xsht_options_tests.blood`: `--nocapture`, `--fail-fast` and
  `--keep-temp` expectations updated from fail-closed to supported.
- `apps/bxsh/tests/skip_parity_tests.blood`: failing-test detail expectation
  moved from stderr to stdout (reference report shape).
- `receipts/xsht-tooling-2/README.md` (this receipt).

## Negative controls in tests

- `xsht_tooling2_tests.blood`:
  - dead-code: loop-branch exit is reported once at `3:3`, but code after
    `for ... { return }` and `return when stop` is reachable (no warning);
    guarded match arms report dead code after all arms exit.
  - unused-callable: exported, test-called, and dynamic-value callables stay
    live; a callable shadowed by a local of the same name is still reported.
  - unused-const/unused-type: exported constants and annotations that use the
    type suppress findings; shadowing in function params does not hide the
    top-level const when it is the only declaration.
  - `[dead-code] exclude = *.xsh` disables dead-code and unused-callable while
    `lint.unused-local` still reports; a plain directory without config still
    reports dead code.
  - runner: `--cov --list` prints the selection without running; `--nocapture`
    lets test output through; `--fail-fast` runs only the first failing case.
- Existing `xsht_options_tests` keep fail-closed negative expectations for
  `--timeout`, `--jobs N>1`, `--cov-json`, `--cov` run reports, and `--api`
  without `--cov`.

## Reference evidence

Probed `<MAIN>/.work/ref/xsht` and the rebuilt candidate on the same inputs
(normalized: per-stage timing decimals and test temp path PIDs/ns; probe files
under `<WT>/.work/tmp/refprobe`):

| probe | reference | candidate after |
| --- | --- | --- |
| `lint --only lint.dead-code dead.xsh` | `warn[lint.dead-code]: unreachable code`, `:3:3`, label `this statement can never execute`, rc 1 | identical warning/location/label; only stage-timing decimals differ |
| `lint --only lint.unused-callable callables.xsh` | `warn[lint.unused-callable]: unused callable \`unused\`` at `:9:1`, rc 1 | identical after timing normalization |
| `lint --only lint.unused-callable mod/main.xsh` | reports `unused_helper` at `helper.xsh:11:1`, rc 1 | identical message/location/label; only timing decimals differ |
| `lint --only lint.unused-type type.xsh` | warning + `help: remove unused type declaration (apply manually)`, rc 1 | identical after timing normalization |
| `lint --only lint.unused-const const.xsh` | warning at `:1:1`, rc 1 | identical |
| `test --exact-id tests/a.xsh::fail_one` | failure report on stdout (`stdout:`/`stderr:` sections, blank line, test result), empty stderr, rc 1 | same report shape and rc; reference adds a duration suffix (`FAILED Nms`) and candidate reports `FAILED` |
| `test --keep-temp --fail-fast` | runs 2 tests, stops after first FAILED, keeps `xsh-test-...-test_alpha`, rc 1 | same assertions/exit; same duration-suffix delta |
| `test --cov --list --exact ...` | lists the selected ID, rc 0 | identical |
| `test --cov` / `--timeout` / `--jobs 2` / `--cov-json` | implemented / refused as applicable | still `xsht: bxsh.unsupported`, rc 2 (honest refusal) |

## Inputs

| Input | Value |
| --- | --- |
| Base main SHA | `d96e563d1d8b07574f3d8de1285431be9c4d8104`; origin/main moved to `defc83af3bd4e27f1fb434f23d650630aeca6179` and was merged before final gates |
| Branch | `lane/tier-a-xsht-tooling2` (worktree `.work/wt/xsht-tooling-2`) |
| Host | macOS arm64 (Darwin, `aarch64-apple-darwin`) |
| Dev store identity | `5e9418e7aad93f581ccfa2e62e9f1ac3c62b936e1dc39af84679fa0d7eeedb1c` (`dev-store HIT`) |
| `stage4_sha256` | `c3ee21e946aedfb12469d5bb210bc942593ff98e915c6a04df65faba6e66e348` (45,679,059 B) |
| `std_store_manifest_sha256` | `345972e6124c3c35dcfa9df5095890a7af920673349419a5362148a933efc83d` |
| `std_store_sysroot_k2_sha256` | `76653b87d6afc0ea716b385377d17257d6b012ccf1c10673d25b5f5ae229786a` |
| Built `.work/chain/out/xsh` | 3,385,936 B, SHA-256 `9cd640bfb3f70148293bba8eb4c7b6249e36fe91f34a41e100e6fb8e3b709c22` |
| Built `.work/chain/out/xsht` | 4,031,329 B, SHA-256 `ed0126f9faf99e4c4a1df7ea4fed49e4a586bb12dbdd1b19868b5059c3993347` |
| Reference binary | `<MAIN>/.work/ref/xsht` (pinned Rust XSH, comparison only) |
| Reference source | `<MAIN>/.work/xsh-ref` (pinned XSH `6aa5a740`) |

## Gates

Run from `<WT>` with
`XDG_CACHE_HOME=<MAIN>/.work/cache TRANSFUSION_CACHE=<MAIN>/.work/cache
HOME=<WT>/.work/home TMPDIR=<WT>/.work/tmp BLOOD_COLOR=never`, `ENTRY` from
`.work/chain/logs/dev-apps-build.log` `dev-store HIT`, and
`STD_STORE=<WT>/.work/chain/dev-std-store`:

```sh
sh bootstrap/buildlib-tasks build.xsh run apps/build
(cd .work/chain/apps-ws && env BLOOD_NO_VERDICT_CACHE=1 BLOOD_STD_STORE="$STD_STORE" \
  BLOOD_OBJ_CACHE=0 "$ENTRY/stage4" --db "$WT/.work/chain/db-final-check3" --json check)
(cd .work/chain/apps-ws && env BLOOD_NO_VERDICT_CACHE=1 BLOOD_STD_STORE="$STD_STORE" \
  BLOOD_OBJ_CACHE=0 "$ENTRY/stage4" --db "$WT/.work/chain/db-final-test3" --json test bxsh)
python3 scripts/oracle.py verify --reference-dir <MAIN>/.work/ref --candidate-dir .work/chain/out \
  --reference-record apps/bxsh/compat/reference/reference-set.json \
  --build-record receipts/oracle/build/reference-build.json \
  --receipt-dir .work/tmp/ov-s1 --out .work/tmp/ov-s1.json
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
```

- Build: `dev-store HIT 5e9418e7...`, `rc=0`, `dev-apps-build: ok`, total
  elapsed 130s post-merge (259s pre-merge); both binaries listed above.
- `stage4 --json check` (fresh DB `db-final-check3`, uncached): `ok: true`,
  0 diagnostics.
- `stage4 --json test bxsh` (fresh DB `db-final-test3`, `BLOOD_NO_VERDICT_CACHE=1
  BLOOD_OBJ_CACHE=0`): picked 299, executed 299, cached 0, passed 299, failed
  0, skipped 0, refused 0, exit 0. (Base main 294 + 5 new
  `xsht_tooling2_tests` tests; `xsht_options_tests` and `skip_parity_tests`
  expectations updated for newly reference-aligned output.)
- S1 oracle: `pass: true`, verdicts `{"match": 7}`, problems `[]`.
- x12a oracle: `pass: true`, verdicts `{"match": 2}`, problems `[]`.
- x10cli argv oracle: `pass: true`, verdicts `{"match": 12}`, problems `[]`.

## Protected strict-v2 sweep

Scope: the 231 files holding the original 882 protected `test_id`s from the
pre-ratchet baseline (`.work/tmp/protected-files.txt`, derived from
`git show eab780d6^:apps/bxsh/compat/frontier/baseline.json`), 2,561 reference
tests. Command:

```sh
python3 scripts/frontier.py run --candidate .work/chain/out/xsht \
  --candidate-xsh .work/chain/out/xsh --source <MAIN>/.work/xsh-ref \
  $(awk '{printf "--file %s ", $0}' .work/tmp/protected-files.txt) \
  --baseline apps/bxsh/compat/frontier/baseline.json --timeout 10 --jobs 4 \
  --memory-mb 512 --out-dir .work/frontier/protected-after-merged
```

Result (`.work/frontier/protected-after-merged/run.json`):

- `problems = []`, refused 0, 2,561 tests in scope: 1,312 matched (1,292 passed,
  20 skipped), 1,249 differ (non-protected/Tier A gaps), 17 timeouts excluded.
- Old 882 protected ids: all 882 present and matched (`old ids in rows 882,
  matched 882`); `protected.regressed` contains no old-882 id.
- The committed baseline is now 5,355 entries across the whole repository;
  `protected.regressed` lists 4,092 ids, of which 4,079 are outside this
  231-file scope (not run here; expected) and 13 are in-scope baseline-5,355
  ids that hit the 10 s candidate watchdog under shared-host load
  (`12` in `dev/tests/test-ci-changes.xsh`, `1` in
  `core/tests/test-syslog-limit.xsh`); none are in the old 882 or an outcome
  mismatch (all in-scope regressed causes are `timeout/candidate`; zero
  non-timeout in-scope baseline regressions). Retrying those two files alone
  on the same binaries with `--timeout 60 --jobs 2` matched 40/44 (reference
  itself timed out one test, candidate timed out 3), and with
  `--timeout 120 --jobs 2` matched 42/44 (reference timed out one
  `test-ci-changes` test, candidate timed out one `syslog-limit` test),
  confirming host-load timeouts rather than outcome regressions. The run
  above is the post-merge sweep (`.work/frontier/protected-after-merged`); the
  pre-merge sweep gave 1,311 matched / 1,250 differ / 14 in-scope timeouts.

## Targeted strict-v2 sweep (before/after)

Same 11 files, `--timeout 10 --jobs 4 --memory-mb 512`, baseline
`apps/bxsh/compat/frontier/baseline.json`. Before: base main `d96e563d`
binaries (`xsh 276ac797`, `xsht 7785037b`); after: binaries above.

```sh
python3 scripts/frontier.py run --candidate .work/chain/out/xsht \
  --candidate-xsh .work/chain/out/xsh --source <MAIN>/.work/xsh-ref \
  --file tests/xsh/lint-dead-code.xsh --file tests/xsh/lint-list-updates.xsh \
  --file tests/xsh/lint-collections.xsh --file tests/xsh/lint-unused-export.xsh \
  --file tests/xsh/lint2-records.xsh --file tests/xsh/grep-tool.xsh \
  --file tests/xsh/check-compare.xsh --file tests/xsh/tooling-check.xsh \
  --file tests/xsh/tooling-test.xsh --file tests/xsh/tooling-trace.xsh \
  --file tests/xsh/coverage-decisions.xsh \
  --baseline apps/bxsh/compat/frontier/baseline.json --timeout 10 --jobs 4 \
  --memory-mb 512 --out-dir .work/frontier/target-after
```

| file | before match/differ/timeout | after match/differ/timeout |
| --- | --- | --- |
| `lint-dead-code.xsh` | 0 / 27 / 0 | 27 / 0 / 0 |
| `tooling-test.xsh` | 7 / 12 / 1 | 12 / 7 / 1 |
| `lint-list-updates.xsh` | 1 / 10 / 0 | 1 / 10 / 0 |
| `lint-collections.xsh` | 0 / 10 / 0 | 0 / 10 / 0 |
| `lint-unused-export.xsh` | 0 / 8 / 0 | 0 / 8 / 0 |
| `lint2-records.xsh` | 2 / 16 / 0 | 2 / 16 / 0 |
| `grep-tool.xsh` | 0 / 43 / 0 | 0 / 43 / 0 |
| `check-compare.xsh` | 1 / 15 / 0 | 1 / 15 / 0 |
| `tooling-check.xsh` | 25 / 33 / 0 | 25 / 33 / 0 |
| `tooling-trace.xsh` | 7 / 10 / 0 | 7 / 10 / 0 |
| `coverage-decisions.xsh` | 0 / 5 / 0 | 0 / 5 / 0 |
| total (233 tests) | 43 matched, 190 differ | 75 matched, 158 differ |

## Remaining gaps (honest refusal / deferred)

- `xsht grep`, `xsht refactor`, `xsht desugar` remain `xsht: bxsh.unsupported`
  (43 grep-tool tests), as do `xsht ast`, `xsht grammar`, `xsht highlight`,
  `xsht profile`, `xsht ir-tags` (help pages only).
- `xsht check --compare-with` pairing/qualification remains fail-closed (15
  check-compare tests + 3 tooling-check compare tests), and `--annotate` /
  reveal-type diagnostics remain fail-closed or checker gaps.
- Remaining lint rules: `lint.prefer-list-comp`, `lint.prefer-map-comp`,
  `lint.prefer-empty-map-literal`, `lint.prefer-stream-producer`,
  `lint.prefer-string-concat`, `lint.prefer-list-compound-assignment`,
  `lint.prefer-record-constructor`, `lint.prefer-field-label`,
  `lint.prefer-map-literal`, `lint.prefer-list-element-assignment`, nested
  record update and `lint.unused-export` remain fail-closed for `--only`
  (or unimplemented in default runs): lint-collections 10, lint-list-updates
  10, lint2-records 16, lint-unused-export 8 tests still differ.
- `xsht test --timeout`, `--jobs N>1`, coverage instrumentation
  (`--cov` report, `--cov-json`, `--api`, nested process coverage) remain
  refused/unimplemented (coverage-decisions 5, tooling-test coverage 7,
  tooling-trace 10).
- `xsht check` diagnostic codes/wording and checker gaps
  (`parse.expected-*`, `check.unresolved-proc-command`, `check.reveal-type`,
  duplicate test names, dynamic boundaries) remain other lanes' checker work;
  tooling-check remains 33 differing tests.
- Test failure case lines omit the reference's per-case duration suffix
  (`FAILED Nms`); upstream tests only match the `FAILED` prefix, and candidate
  timing is not reported per case.
- macOS arm64 only; Linux/musl and ELF qualification are deferred and unrun.
