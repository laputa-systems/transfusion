# xsht tooling gaps: discovery paths, check/test/trace CLI parity, test capture

Scope: macOS arm64 (`aarch64-apple-darwin`) only. Linux/musl and ELF
qualification are deferred and unrun. This lane covers the `xsht` runner and
`test.*`/evaluator host seams listed in the lane brief; it does not change
pins, `scripts/`, `locks/`, `provenance/`, `bootstrap/`, `build.xsh`,
`apps/bxsh/compat/{pins.json,inventory,reference}`, `docs/roadmap.md` or
`TODO.md`.

## Classification of the Tier A cluster (main `6ec4f038`, run `main-84c-run-b`)

Tier A `outcome/passed-to-failed` is 2,608 rows. Root causes found by
probing the failing tests against the reference binary
(`<MAIN>/.work/ref/xsht`) and source (`<MAIN>/.work/xsh-ref`):

| Cluster (rows) | Root cause | This lane |
| --- | --- | --- |
| `checked.status.exited_with(2): xsht check: 0 files ...` (31 rows with `0 files`, 90 rows `checked.status...` overall), `...: xsht check: 1 file ... lower 0.00s` (7) | `xsht check` only accepted paths ending in `.xsh`. `test.temp_file` names files `checked.xsh-1` (index suffix after the extension), so explicit paths were walked as directories and silently became 0 files, exit 0. `xsht check` also ignored `xsht-config.ini` excludes/includes and never validated read errors. | Fixed in `bxsht_runner.blood`/`xsht_tool.blood`: shared config-aware discovery (`xs_tool_discover`), explicit paths taken as written (any extension), `xsh: failed to read '<p>': No such file or directory (os error 2)` plus exit 2, timing line emitted only when files were processed and only stages entered (matches reference `StageTimings::report`), `--strict` removed-option message, `--format` once, `--compare-with`/`--candidate-root` pairing and unsupported pairing. |
| `xsht: bxsh.unsupported` on `xsht lint`/`xsht fmt` (38 rows: 28 + 10) | Explicitly selected `--only` rules outside the 20 implemented lint rules (`lint.prefer-list-comp`, `lint2-*`, `check.bool-statement`, `check.ignored-result`, ...) fail closed; `--runless` fails closed. | Kept fail-closed (unimplemented rules still `xsht: bxsh.unsupported`, exit 2). General CLI gaps fixed: missing explicit file read message, config-aware explicit-directory excludes, lint timing line only names entered stages and is omitted at 0 files, fmt read error message. Rule implementation is a follow-up. |
| `xsht: unknown command 'trace'` (12 rows), `xsht: unknown command '<cmd>'` for reference commands | No `trace` dispatch; root help listed reference commands whose `--help`/`help` pages did not exist. | Added `xsht trace` CLI (reference option validation, `--trace-limit`/`--trace-top-syscalls` positive-integer messages, `--syscalls` Linux-only message, `--trace-format` message, missing-file `xsht trace: failed to read ...`), default text run summarizing real elapsed time on stderr or `--trace-file`; `--raw`/jsonl/flamegraph and profile event fidelity fail closed (`xsht: bxsh.unsupported`, exit 2). Added reference `--help`/`help CMD` pages for `ast`, `grammar`, `highlight`, `desugar`, `grep`, `profile`, `ir-tags`, `refactor` (previously `unknown command`); executing those commands fails closed. |
| `xsht test` selection/listing/progress/events rows (16 `test-selection-cli`, 14 `tooling-test`) | `xsht_test` listed `bad.xsh::broken` instead of `bad.xsh`; filter matching did not include file path; `--list`/`--list-json` were refused with exact selection; `--exact-ids-file`, `--progress`, `--events-jsonl` were unknown/refused; exact-filter misses were reported as missing IDs; invalid selected modules were rejected before listing. | Rewrote `xsht_test_wall`: sorted `XsTestSel` case list (valid module tests plus one invalid-module entry per invalid file, listed by path and failed on run), reference filter/exact-filter/exact-id rules and messages, `--exact-ids-file` JSON array validator (regular-file, 16 MiB, empty/non-string/duplicate/empty-ID errors), `--list-json` trailing newline, `--progress` messages, schema-1 `--events-jsonl` lifecycle ledger (`run_started`/`case_started`/`case_finished`/`run_finished`, `status` 0/1, counts), refusal of an existing events path without truncating, config-aware test discovery excludes. Kept honest refusals for `--timeout`, `--jobs N` (N>1), `--cov`, `--api --cov`, `--cov-json`, `--nocapture`, `--fail-fast`, `--keep-temp`. |
| `test.run_xsht_trace` (17), `test.unix_fake` (10), `test.mock` (8), `test.calls`/`test.timeout`/`test.linux_fake` etc. | No lowering/evaluator host implementations for these `test.*` helpers (module-call fallback reports `bxsh.unsupported: unsupported module call ...`). | Out of this bounded slice; recorded as remaining gap. Also fixed the host seam they need: `eval_fn_entry_clock` now enables output capture in test bodies and `run_inherit_env` applies the machine cwd and routes captured child stdout/stderr into `cap_out`/`cap_err` when `cap_active` (so `test.expect`/`run.capture --text` in test bodies see child output). |
| `assertion failed: output.status == 2` (28), `status is unknown` (47), `field access on non-record value` (10), `unsupported method push` (10), `schema check failed: unsupported target type` (8), `find on incompatible value` (8), `test.error_kind failed` (9) | Mostly nested-script checker/runtime semantics (owned by the Tier A runtime lanes) and `x12a_std` schema/require conversions. | One general `x12a_std` fix: `require(Record)` preserved the receiver's fields instead of rebuilding an empty zero-field schema (reference semantics: `Record` is the anonymous record type, `.require(Record)` validates and keeps keys); this was the cause of `"reason" in row.require(Record)?` failing in events reconciliation. Remaining evaluator semantics are out of slice. |
| Seven protected baseline tests plus two non-protected targeted tests matched before only because old `xsht check` silently ignored explicit non-`.xsh` temp files (0 files, exit 0) while the reference checked them | Real checker exposes pre-existing candidate parser/checker gaps: `print x; return Ok()` parse, stray `)` command word, `{}` after a command word closing its block, `run` option values holding words, nested f-string interpolation scanning, `get` pipeline stage, `on SIGNAL [effects] {}` signal hook, record membership `in` narrowing. Two non-protected losses remain pre-existing gaps: `lint-notes.xsh::test_check_is_unaffected_by_lint_notes` (`check.ignored-result` error) and `lint2-effects.xsh::test_fmt_lexical_ctx_keeps_value_and_label_and_converges` (`NK_SCOPE` lowering). | Fixed the general gaps in `parser.blood`, `lexer.blood`, `checker.blood`, `lower.blood` and `ir.blood`; all 882 protected baseline tests match (see Protected strict-v2 sweep). The two non-protected losses are recorded below. |

## Files changed

- `apps/bxsh/src/bxsht_runner.blood`: `xsht_check` rewrite (discovery,
  read error, timing line rules, `--strict`, `--format` once,
  `--compare-with`/`--candidate-root`, summary by code with dedup and first
  location); `xsht_test_wall` rewrite (`XsTestSel`, listing/selection
  ordering and errors, `--exact-ids-file` parser/validator, `--progress`,
  `--events-jsonl` ledger, config-aware discovery); `xsht_trace` command;
  reference help pages dispatch and honest `bxsh.unsupported` for known
  unimplemented commands.
- `apps/bxsh/src/xsht_tool.blood`: config-aware discovery for explicit
  directories (path skips and nearest-config excludes), explicit files kept
  as written, `xs_tool_read_error` naming the missing file.
- `apps/bxsh/src/xsht_lint.blood`: missing explicit file error, timing line
  only includes entered stages and is omitted when no file was processed.
- `apps/bxsh/src/xsht_fmt.blood`: missing explicit file error.
- `apps/bxsh/src/xsht_tool_data.blood`: reference help pages for `trace`,
  `ast`, `grammar`, `highlight`, `desugar`, `grep`, `profile`, `ir-tags`,
  `refactor` (captured verbatim from the pinned reference `xsht`).
- `apps/bxsh/src/evaluator.blood`: `eval_fn_entry_clock` captures test-body
  output; `run_inherit_env` honors the machine cwd and captures child
  stdout/stderr into the machine capture buffers when `cap_active`.
- `apps/bxsh/src/x12a_std.blood`: `require(Record)` keeps receiver fields.
- `apps/bxsh/src/parser.blood`: `parse_print` stops at `;` like the reference so
  `print x; return Ok()` is printed-then-returned; bare `)` command words are
  accepted; a `{}` after a bare-word statement closes its enclosing block like
  the reference command parser; `run` word arguments keep following `(...)` words
  across line breaks; calls allow a space before `(`, while a spaced empty `[]`
  stays a separate command argument instead of an empty index; nested f-string
  interpolation scanning handles quoted/triple/raw inner literals; `on SIGNAL
  [effects] {}` parses as `NK_SIGNAL_HOOK`.
- `apps/bxsh/src/lexer.blood`: f-string scanning tracks nested formatted,
  quoted, triple-quoted and raw literals inside interpolation expressions.
- `apps/bxsh/src/checker.blood`: `get` is a pipeline stage yielding the list
  element/result tail; `"key" in record` adds an `Any` field fact; signal hooks
  check their body and reject assignments inside the hook.
- `apps/bxsh/src/lower.blood`, `apps/bxsh/src/ir.blood`: `get` pipeline stage
  lowers to `SM_LIST_GET`; `NK_SIGNAL_HOOK` lowers to verified
  `OP_SIGNAL_HOOK`.
- `apps/bxsh/tests/xsht_tooling_gaps_tests.blood` (new): positive and
  negative controls for check/lint/fmt discovery and messages, test
  selection/listing/`--exact-ids-file`/`--progress`/`--events-jsonl`, trace
  validation/help/summary/trace-file.
- `apps/bxsh/tests/xsht_options_tests.blood`: updated expectations for the
  newly supported `--events-jsonl` and `--progress` options (positive
  ledger/progress assertions plus existing-path refusal); refusal tests for
  the remaining runner options unchanged.
- `receipts/xsht-tooling-gaps/README.md` (this receipt).

## Reference evidence

Diffed `<MAIN>/.work/ref/xsht` against the candidate on the same inputs
(probe directories under `<WT>/.work/tmp`):

| probe | reference | candidate after |
| --- | --- | --- |
| `check checked.xsh-1` (non-`.xsh` explicit file) | exit 2, `err[...]` diagnostics | same diagnostics for candidate's parser, exit 2 |
| `check missing.xsh` | `xsh: failed to read 'missing.xsh': No such file or directory (os error 2)` + timing line, exit 2 | identical text and exit |
| `check --strict f` | ``xsht: `xsht check --strict` was removed; dynamic boundaries are checked by default; remove `--strict` `` exit 2 | identical |
| `check --format json --format text f` | ``xsht: `xsht check --format` may be given once`` exit 2 | identical |
| `check --compare-with x f` | ``xsht: `--compare-with` and `--candidate-root` must be supplied together`` exit 2 | identical |
| `check --summary bad.xsh` | `xsht check summary:` with `<code>: N (first: file:line:col message)` | same format (codes/locations from candidate diagnostics) |
| `check` in dir with `exclude = ignored/**` | 0 errors, timing `1 file ...` | same |
| `lint missing.xsh` / `fmt missing.xsh` | `xsht: failed to read 'missing.xsh': No such file or directory (os error 2)`, exit 2 | identical |
| `lint --runless f` | exit 0/1 (rule implemented in reference) | `xsht: bxsh.unsupported`, exit 2 (honest refusal) |
| `trace --help` | 35-line help page | byte-identical |
| `help ast/grammar/highlight/desugar/grep/profile/ir-tags/refactor` | pages exit 0 | byte-identical |
| `trace` (default) | trace summary on stderr, stdout unchanged | summary on stderr, stdout unchanged, exit code from script |
| `trace --trace-limit 0`, `--trace-top-syscalls 0`, `--syscalls`, `--trace-format yaml`, `--wat`, missing script | specific `xsht: ...` messages exit 2 | identical messages/exits |
| `trace --raw` / `--trace-format jsonl` / `flamegraph` | per-event trace | `xsht: bxsh.unsupported`, exit 2 (honest refusal) |
| `test --list` sorted IDs, invalid module listed by path | `tests/a.xsh::alpha`, `tests/bad.xsh`, ... | identical |
| `test --exact` unmatched / `--exact-id` duplicate/missing / `--exact` without FILTER | exact `xsht: ...` messages exit 2 | identical |
| `test --exact-ids-file` bad JSON, empty/non-string, empty ID, duplicate, missing file, conflicts | exact messages | identical messages |
| `test --progress --list-json` | stderr discovery progress lines | identical lines, quiet without `--progress` |
| `test --events-jsonl out.jsonl` | schema-1 ledger; existing path refused | schema-1 ledger; existing path refused, file untouched |
| `test --jobs 2`, `--timeout`, `--cov`, `--fail-fast`, `--keep-temp`, `--nocapture`, `--cov-json` | implemented | `xsht: bxsh.unsupported`, exit 2 (honest refusal) |
| `xsht help grep`, `xsht grep --help` | exit 0 reference page | same |

## Inputs

| Input | Value |
| --- | --- |
| Base main SHA | `6ec4f0380d0c447b06fa389946b029540a930ba9` (origin/main) |
| Branch | `lane/xsht-tooling-gaps` (worktree `.work/wt/xsht-tooling-gaps`) |
| Host | macOS arm64 (Darwin, `aarch64-apple-darwin`) |
| Dev store identity | `5e9418e7aad93f581ccfa2e62e9f1ac3c62b936e1dc39af84679fa0d7eeedb1c` (`dev-store HIT`) |
| `stage4_sha256` | `c3ee21e946aedfb12469d5bb210bc942593ff98e915c6a04df65faba6e66e348` (45,679,059 B) |
| `std_store_manifest_sha256` | `345972e6124c3c35dcfa9df5095890a7af920673349419a5362148a933efc83d` |
| `std_store_sysroot_k2_sha256` | `76653b87d6afc0ea716b385377d17257d6b012ccf1c10673d25b5f5ae229786a` |
| Built `.work/chain/out/xsh` | 2,773,920 B, SHA-256 `ad25b715c033cd6574b1a24aefba26fd41d5c5debfec7938ded1224bd34b6449` |
| Built `.work/chain/out/xsht` | 3,336,401 B, SHA-256 `c87481b5b9fffea4c13b97ceefd7cf9a2277a389875d9e8640852b3538db0b17` |
| Reference binary | `<MAIN>/.work/ref/xsht` (pinned Rust XSH `6aa5a740`, comparison only) |
| Reference source | `<MAIN>/.work/xsh-ref` (pinned XSH `6aa5a740`) |

## Gates

Run from `<WT>` with `XDG_CACHE_HOME=<MAIN>/.work/cache`,
`TRANSFUSION_CACHE=<MAIN>/.work/cache`, `HOME=<WT>/.work/home`,
`TMPDIR=<WT>/.work/tmp`, `BLOOD_COLOR=never`, `ENTRY` from
`.work/chain/logs/dev-apps-build.log` (`dev-store HIT`), and
`STD_STORE=<WT>/.work/chain/dev-std-store`:

```sh
sh scripts/bootstrap-chain.sh dev-apps-build
(cd .work/chain/apps-ws && env BLOOD_NO_VERDICT_CACHE=1 BLOOD_STD_STORE="$STD_STORE" \
  BLOOD_OBJ_CACHE=0 "$ENTRY/stage4" --db "$WT/.work/chain/db-g-check" --json check)
(cd .work/chain/apps-ws && env BLOOD_NO_VERDICT_CACHE=1 BLOOD_STD_STORE="$STD_STORE" \
  BLOOD_OBJ_CACHE=0 "$ENTRY/stage4" --db "$WT/.work/chain/db-g-test" --json test bxsh)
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

- Build: `dev-store HIT` `5e9418e7...`; both `bxsh.main` and `bxsht.main`
  built (`ok: true`), final build `dev-apps-build` `ok`, total elapsed 60s.
- `stage4 --json check` (fresh DB, uncached): `ok: true`, 0 diagnostics.
- `stage4 --json test bxsh` (fresh DB, `BLOOD_NO_VERDICT_CACHE=1`,
  `BLOOD_OBJ_CACHE=0`): picked 250, executed 250, cached 0, passed 250,
  failed 0, skipped 0, refused 0, exit 0. (Base main 240 + 10 new
  `xsht_tooling_gaps_tests` tests; two `xsht_options_tests` expectations
  updated for newly supported `--events-jsonl`/`--progress`.)
- S1 oracle: `pass: true`, problems `[]` (7 cases).
- x12a oracle: `pass: true`, problems `[]` (2 cases).
- x10cli argv oracle: `pass: true`, problems `[]` (12 cases).

## Remaining gaps (honest refusal / deferred)

- `test.*` helpers `run_xsht_trace`, `unix_fake`, `linux_fake`, `mock`, `calls`,
  `timeout` (and any remaining `test.*` beyond `ok/eq/ne/error_kind/fail/skip/
  run_script/run_xsh/expect/temp_*`) are not lowered/evaluated; they still
  report `bxsh.unsupported: unsupported module call test.<name>` (out of this
  bounded slice).
- `xsht trace` implements option validation, help, default text run and
  `--trace-file` summary; `--raw`, `--trace-format jsonl`, `--trace-format
  flamegraph`, and syscall tracing are refused with `xsht: bxsh.unsupported`
  (exit 2) rather than faked.
- `xsht ast`, `grammar`, `highlight`, `desugar`, `grep`, `profile`, `ir-tags`,
  `refactor`: `--help`/`help CMD` pages match the reference byte-for-byte and
  are served from the generated catalog; executing them fails closed with
  `xsht: bxsh.unsupported` (exit 2). `xsht runtime-stats` remains a fail-closed
  stub. `xsht check --annotate`, and `--compare-with`/`--candidate-root` when
  both are supplied, fail closed (`bxsh.unsupported`); missing pairing is
  reported with the reference message.
- `xsht lint`: `--runless` and `--only` for rules outside the 20 implemented
  rules fail closed; check-family fixes (`check.bool-statement`,
  `check.ignored-result`, etc.) are catalog-only. Config `[lint]` switches and
  `[lint.RULE] exclude` still apply; `[lint] runless-except` is parsed but
  unused while `--runless` is refused.
- `xsht test`: `--timeout`, `--jobs N` for N>1, `--cov`, `--api --cov`,
  `--cov-json`, `--nocapture`, `--fail-fast`, `--keep-temp` remain refused with
  `xsht: bxsh.unsupported` (option validation and native error messages are
  preserved). `--events-jsonl` writes the schema-1 lifecycle ledger with one
  sequential worker (`workers: 1`, `start_offset_ns: 0`, `duration_ns: 0` at
  case level, real run duration at `run_finished`, `reason: {}` because the
  candidate JSON layer elides `null` object fields); no coverage report, no
  worker queues/timeouts/fail-fast settlement.
- `xsht check`/`lint`/`fmt` diagnostic wording is still the candidate
  parser/checker's (`parse.unexpected-token` etc.); only the CLI contract
  (discovery, options, exit codes, timing-line shape, summary format, missing
  file message) was aligned to the reference.
- Two non-protected tests in the targeted slice stop matching after the
  discovery fix because the pre-existing checker/lowering gaps are now reached
  honestly: `tests/xsh/lint-notes.xsh::test_check_is_unaffected_by_lint_notes`
  (`check.ignored-result` reported as an error by the candidate checker where
  the reference does not report it during `xsht check`) and
  `tests/xsh/lint2-effects.xsh::test_fmt_lexical_ctx_keeps_value_and_label_and_converges`
  (`NK_SCOPE` env/cd/atomically/ctx scopes are not lowered).
- macOS arm64 only; Linux/musl and ELF qualification are deferred and unrun.

## Protected strict-v2 sweep

Protected 882 `test_id`s from `apps/bxsh/compat/frontier/baseline.json` span
231 files (`.work/tmp/protected-files.txt`). Command:

```sh
python3 scripts/frontier.py run --candidate .work/chain/out/xsht \
  --candidate-xsh .work/chain/out/xsh --source <MAIN>/.work/xsh-ref \
  $(awk '{printf "--file %s ", $0}' .work/tmp/protected-files.txt) \
  --baseline apps/bxsh/compat/frontier/baseline.json --timeout 10 --jobs 4 \
  --memory-mb 512 --out-dir .work/frontier/protected-after
```

Result (`.work/frontier/protected-after/run.json`): `protected.count = 882`,
`protected.matched = 882`, `protected.regressed = []`. Full 231-file scope
(2,561 reference tests): 1,089 matched, 1,472 differ (non-protected remaining
Tier A gaps), 6 timeouts excluded, 0 refused, `problems = []`, elapsed 137s.

## Frontier before/after

Targeted strict-v2 sweep over the 45 affected files (`tooling-lint.xsh`,
`lint-*.xsh`, `lint2-*.xsh`, `formatter-*.xsh`, `formatter.xsh`,
`parser-diagnostics.xsh`, `tooling-check.xsh`, `checker-modules.xsh`,
`checker-streams.xsh`, `checker-records.xsh`, `tooling-trace.xsh`,
`tooling-commands.xsh`, `test-selection-cli.xsh`, `tooling-test.xsh`,
`xsht-help.xsh`; 632 Tier A tests). Before rows: committed
`main-84c-run-b/frontier.tsv` (main `6ec4f038`, binaries
`xsh 821ec04c` / `xsht c5592500`). After rows: fresh run with the binaries
above, `--timeout 10 --jobs 4 --memory-mb 512` (`.work/frontier/target-after`).

| verdict / cause | before | after |
| --- | ---: | ---: |
| matched | 182 | 210 |
| differ | 450 | 422 |
| outcome/passed-to-failed | 450 | 421 |
| timeout/candidate | 0 | 1 |
| problems | 0 | 0 |

Transitions: `differ -> match` 30, `match -> differ` 2, `match -> match` 180,
`differ -> differ` 420. The one `timeout/candidate` row is
`test-selection-cli.xsh::test_exact_ids_file_accepts_selection_larger_than_argument_limit`
(watchdog expired at `--timeout 10`; it was `differ` before). Flips:

- `test-selection-cli.xsh`: 11 tests (listing order/invalid modules, exact-id/
  exact-filter rules, `--exact-ids-file`, `--events-jsonl` reconciliation,
  `--progress`).
- `tooling-trace.xsh`: 6 tests (trace default run, trace-file, argv passing,
  zero `--trace-limit`/`--trace-top-syscalls`, non-Linux `--syscalls`).
- `tooling-check.xsh`: `test_check_defaults_to_current_directory_and_respects_excludes`,
  `test_check_format_is_given_once`,
  `test_check_strict_option_reports_default_dynamic_policy_before_loading`.
- `parser-diagnostics.xsh`: `test_bytes_literal_rejects_a_unicode_escape`,
  `test_old_schema_helper_name_is_a_plain_call`,
  `test_signal_hook_requires_effects_and_a_duration_option`.
- `checker-modules.xsh`: `test_checker_rejects_linux_names_moved_to_unix`.
- `checker-records.xsh`: `test_checker_list_compound_assignment_points_at_scalar_rhs`,
  `test_checker_treats_old_schema_helper_name_as_unresolved_call`.
- `tooling-commands.xsh`: `test_grep_help_keeps_examples_with_grep`,
  `test_help_topic_uses_the_generated_command_catalog`.
- `tooling-test.xsh`: `test_declaration_discovery_preserves_names_and_runs_each_once`.
- `xsht-help.xsh`: `xsht_primary_help_is_offline_complete_and_ends_with_the_owned_footer`.

Lost matches (2, both outside the protected baseline; they matched before only
because old `xsht check` skipped explicit non-`.xsh` temp files):
`lint-notes.xsh::test_check_is_unaffected_by_lint_notes` (pre-existing
`check.ignored-result` error during check) and
`lint2-effects.xsh::test_fmt_lexical_ctx_keeps_value_and_label_and_converges`
(pre-existing `NK_SCOPE` lowering gap).
