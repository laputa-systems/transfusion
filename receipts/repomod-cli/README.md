# Repomod CLI grammar lane (P1 Repomod gap 1)

## Scope

- Host/target: macOS arm64 (`Darwin arm64`, Darwin 27.3.0, macOS 27.3 build
  26C62) only. Linux/musl/ELF are unrun and unqualified.
- Branch: `lane/repomod-cli`; base `origin/main` `d9d5dbbb` (merged
  `origin/main` `eb693f6b` for the feature commit `0d9f6a2b`, then merged
  `origin/main` `4478606c` in merge commit `283243f6`, keeping PR #47
  frontier-check2 and PR #48 frontier-eval checker/evaluator/IR/stdlib work).
- Task: the `cli main` declaration grammar and the Repomod script language
  surface, driven by the five unchanged Repomod workloads' parse diagnostics.
  Evaluator/lowering/host runtime gaps stay owned by `lane/repomod-runtime`.
- No PR opened.

## Inputs

| Input | Pin / digest |
| --- | --- |
| Stuff (staged offline with `git archive`, disposable `<WT>/.work/tmp/stuff`) | `3bc0b34cddd332c4b0ceaaaa334e0fff2b743068` |
| Buildlib (staged offline, disposable `<WT>/.work/tmp/buildlib`) | `57aabfcf3b933e810193cf271f84a95f17e5ae0f` |
| Verified dev-store entry | identity `5e9418e7aad93f581ccfa2e62e9f1ac3c62b936e1dc39af84679fa0d7eeedb1c`, HIT |
| `stage4` compiler | 45,679,059 B, SHA-256 `c3ee21e946aedfb12469d5bb210bc942593ff98e915c6a04df65faba6e66e348` |
| Sealed std-store manifest | SHA-256 `345972e6124c3c35dcfa9df5095890a7af920673349419a5362148a933efc83d`; `sysroot.k2` 9,295 B SHA-256 `76653b87d6afc0ea716b385377d17257d6b012ccf1c10673d25b5f5ae229786a` |
| Reference `xsh` / `xsht` (copied to `<WT>/.work/ref`) | `8e73634a55cc904b7373f4cebe94939064c84646c6436ae6e8dfac010259352c` / `8e283d2be24ab41e2c4bc2ed97039bfe984a869a0e83be0e69e8179a3eaecce7` |
| Candidate `xsh` (`out/xsh`, merged tree) | 1,449,264 B, SHA-256 `c91ece5391e2014a69f4477e5293bcfc569dab3417ae5defa3e495b2998b9302` |
| Candidate `xsht` (`out/xsht`, merged tree) | 1,697,281 B, SHA-256 `55dafbd483cac91f4ea69cea263db55be8c80637536dee78442cee630648188d` |
| Baseline candidate (`xsh-before`, main `bec7121f…`) | 1,233,280 B, SHA-256 `bec7121f299646f9f7b4312efea891d1e82b481eb311ea3cd529408b3210ec8b` |

## Changes

- Merge `283243f6` (origin/main `4478606c`): one conflict in
  `checker.blood` between this lane's CLI validation functions and main's
  `default_param_type`; resolved by keeping both (`validate_cli_entries`
  closed, then main's `default_param_type` unchanged before
  `register_function_node`), with main's `default_param_type` parameter
  inference and all frontier-check2/eval changes preserved. `parser.blood`
  auto-merged (no main changes in the extracted parameter/capability clauses).
- `apps/bxsh/src/parser.blood`
  - `FN_CLI` flag; shared `parse_param_clause` / `parse_cap_clause` extracted
    from `parse_fn` (unchanged behavior) and reused by `parse_cli`.
  - `parse_cli` accepts `cli main [sub ...](params) [caps] with { metadata }
    { body }`: command paths, typed/named/defaulted/variadic parameters,
    effect lists, and the metadata record parsed with the record-literal
    expression grammar. Parsed as `NK_FN` with flags `FN_PROC | FN_CLI`, fn
    name `cli.<segment>.<segment>...`, children `NK_PARAM*`, `NK_CAP*`,
    optional metadata `NK_RECORD`, then the body `NK_BLOCK` last (the existing
    checker/lowering conventions rely only on `NK_PARAM` children and last
    child body, so no lowering/evaluator edit was needed).
  - Reference parser diagnostics: `parse.cli-entry-name` when the first path
    segment is not `main` (help text suggests `cli main(...)` /
    `cli main other(...)`), `parse.cli-entry-scope` for nested declarations,
    `parse.export-target` for `export cli`. `cli` remains an ordinary
    identifier elsewhere (function parameters, `$cli` command words).
- `apps/bxsh/src/checker.blood`
  - `FN_CLI` entries default to `Result[Unit, Error]` so command bodies that
    tail-call a `Result` proc (`json_output(...)`) type-check.
  - `check.cli-entry` validations matching the pinned reference diagnostics:
    entry-module-only (`cli main` forbidden in imported modules), duplicate
    command paths after snake_case→kebab-case normalization, conflict with
    another top-level `main` declaration, reserved `help` subcommand, reserved
    `help` parameter, group-entry signature (no parameters or one final rest
    `List[Str]`), supported parameter types (scalar `Int`/`UInt`/`Duration`/
    `Str`/`Bool`/`Path`, defaulted scalar lists, final rest `List[Str]`/
    `List[Path]`, or a `List[...]` named in metadata `parameters.<name>`),
    and path defaults that cannot be represented as `Path` (NUL bytes).
  - CLI entries are intentionally not registered as callables named `main`
    (fn names are `cli.main...`), so `let callable = main` stays
    `check.unresolved-name`/`check.unresolved-call` as in the reference.
- `apps/bxsh/tests/repomod_cli_tests.blood` — 5 new tests:
  declaration grammar + AST shape (params/defaults/rest/caps/metadata nesting
  and expressions), identifier non-reservation, malformed declaration
  negative controls, group-entry signature positives/negatives, and the
  reference validation rules (parse.cli-entry-name/scope/export-target,
  duplicate path, proc-main conflict, reserved help, Record/Float/unformed
  list parameters, metadata form list acceptance, NUL Path default).
- `receipts/repomod-cli/`: this README, `check.json`, `test-bxsh.json`,
  `verify-s1.json`, `verify-x12a.json`, `verify-argv.json` (+ per-case
  receipt dirs), `per-file-parse.json`, `workflows-probe.json`,
  `protected-summary.json`.

No edits were made to `evaluator.blood`, `lower.blood`, `ir.blood`,
`x12a_std.blood`, `x12a_proc.blood`, `main.blood`, `x10cli_args.blood`,
`bxsht_runner.blood`, `libs/`, `scripts/`, `locks/`, `provenance/`,
`upstream/`, `TODO.md`, `docs/`, `apps/bxsh/parity/` or
`apps/bxsh/compat/`. Main's merged `evaluator.blood`, `lower.blood`, `ir.blood`,
`x12a_std.blood`, and new tests/receipts are untouched by this lane.

## Commands and gates

Environment: `<CACHE>` is the shared main-checkout cache
(`<MAIN>/.work/cache`); `<WT>` is this worktree; scratch under `<WT>/.work/tmp`.

```sh
export XDG_CACHE_HOME=<CACHE> TRANSFUSION_CACHE=<CACHE>
export HOME="$PWD/.work/home" TMPDIR="$PWD/.work/tmp" BLOOD_COLOR=never
sh scripts/bootstrap-chain.sh dev-apps-build
```

- `dev-apps-build`: `verified store HIT` identity
  `5e9418e7…`, both builds ok, `ok` chain summary (log
  `<WT>/.work/chain/logs/dev-apps-build.log`). Earlier runs without
  `TRANSFUSION_CACHE=<CACHE>` produced the same HIT but failed the final
  `bootstrap-macho.sh` note because the per-worktree cache lacked the pinned
  Buildlib XSH runtime; setting both cache variables fixes it.

```sh
STAGE4=<CACHE>/devbuild/entries/5e9418e7…/stage4
(cd .work/chain/apps-ws && env BLOOD_STD_STORE=<WT>/.work/chain/dev-std-store \
  BLOOD_OBJ_CACHE=0 "$STAGE4" --db <WT>/.work/chain/db-repomod-cli-check --json check)
(cd .work/chain/apps-ws && env BLOOD_STD_STORE=<WT>/.work/chain/dev-std-store \
  BLOOD_OBJ_CACHE=0 "$STAGE4" --db <WT>/.work/chain/db-repomod-cli-test --json test bxsh)
```

- Fresh-DB `stage4 --json check`: `ok: true`, `diagnostics: []`
  ([`check.json`](check.json)).
- Fresh-DB uncached `stage4 --json test bxsh`: `picked 79`, `executed 79`,
  `passed 79`, `failed 0`, `cached 0`, `exit_code 0`
  ([`test-bxsh.json`](test-bxsh.json)); the 5 `repomod_cli` tests and main's 7
  new frontier-check2/eval tests all ran.

```sh
python3 scripts/oracle.py verify --reference-dir .work/ref \
  --candidate-dir .work/chain/out \
  --reference-record apps/bxsh/compat/reference/reference-set.json \
  --build-record receipts/oracle/build/reference-build.json \
  --receipt-dir receipts/repomod-cli/verify-s1 \
  --path-receipts-dir receipts/repomod-cli/verify-s1/path \
  --scratch .work/tmp/repomod-cli-oracle-s1 \
  --out receipts/repomod-cli/verify-s1.json --sanitize-receipts
python3 scripts/oracle.py verify --selection apps/bxsh/parity/x12a-selection.tsv \
  --cases-root apps/bxsh/parity/cases --reference-dir .work/ref \
  --candidate-dir .work/chain/out \
  --reference-record receipts/TRF-23/reference-set.json \
  --build-record receipts/oracle/build/reference-build.json \
  --receipt-dir receipts/repomod-cli/verify-x12a \
  --scratch .work/tmp/repomod-cli-oracle-x12a \
  --out receipts/repomod-cli/verify-x12a.json --sanitize-receipts
python3 scripts/oracle.py verify --selection apps/bxsh/parity/x10cli-argv-selection.tsv \
  --cases-root apps/bxsh/parity/cases --reference-dir .work/ref \
  --candidate-dir .work/chain/out \
  --reference-record receipts/TRF-39/argv-reference-set.json \
  --build-record receipts/oracle/build/reference-build.json \
  --receipt-dir receipts/repomod-cli/verify-argv \
  --scratch .work/tmp/repomod-cli-oracle-argv \
  --out receipts/repomod-cli/verify-argv.json --sanitize-receipts
```

- S1: `pass: true`, `{"match": 7}` ([`verify-s1.json`](verify-s1.json)).
- x12a: `pass: true`, `{"match": 2}` ([`verify-x12a.json`](verify-x12a.json)).
- x10cli argv: `pass: true`, `{"match": 12}`
  ([`verify-argv.json`](verify-argv.json)); one `invalid-reference`
  `reference-setup-error` drift on `x10cli-argv-dashdash-x` on the first
  attempt (transient reference setup flake), clean on retry.

Scoped protected check (199 sorted unique file prefixes derived from
`apps/bxsh/compat/frontier/baseline.json` protected ids; 2,477 reference tests
in those files):

```sh
args=""
while IFS= read -r f; do args="$args --file $f"; done < .work/tmp/protected-files.txt
eval python3 scripts/frontier.py run \
  --candidate .work/chain/out/xsht --candidate-xsh .work/chain/out/xsh \
  --source .work/xsh-ref --reference-dir apps/bxsh/compat/reference/native \
  --out-dir .work/frontier/repomod-cli-merged-protected \
  --timeout 10 --jobs 4 --memory-mb 512 $args \
  --baseline apps/bxsh/compat/frontier/baseline.json
```

- `count: 610`, `matched: 609`, `problems: []`, `regressed:
  ["tests/xsh/signature-cli-subcommands.xsh::test_missing_or_unknown_subcommand_is_a_usage_error"]`
  ([`protected-summary.json`](protected-summary.json)). Overall in-filter run:
  741 matched of 2,477 (`passed` 710, `failed` 31), 0 refused, `problems: []`.
  No other protected id regressed.

## Reproduce probe

Before/after on the staged cli.xsh with the D10 `workflows` stdin/env (argv
`rule workflows`; 193 B JSON stdin `{"operation": "files", "checkout":
"<staged-buildlib>", "repository": "laputa-systems/buildlib", "fork": false,
"changed": []}`, SHA-256 `82fc71b28c7517b95ffc3d682dc79f1084ffaabd2ad4ed3ab416f52927e4eb29`;
`REPOMOD_CATALOG=<stuff>/fleet/catalog.toml`), and per-file runs:

```sh
export HOME="$PWD/.work/home" TMPDIR="$PWD/.work/tmp" \
  REPOMOD_CATALOG="$PWD/.work/tmp/stuff/fleet/catalog.toml"
<binary> .work/tmp/stuff/xsh/repomod/cli.xsh rule workflows \
  < .work/tmp/repomod-cli-receipt/workflows.stdin.json
<binary> .work/tmp/stuff/xsh/repomod/<file>.xsh < /dev/null
```

| Probe | Before (`bec7121f…`) | After (`c91ece53…`, merged tree) |
| --- | --- | --- |
| `cli.xsh rule workflows` exit | 2 | 2 |
| parse errors / check errors | 597 / 0 | 0 / 4616 |
| stderr bytes / SHA-256 | 81,554 / `ddf3038dd06176cc1776e4440a942c7149503833832102f7075743078006da79` | 1,067,695 / `7b2559e93ad44f9d5f2634a5e6331ba469f4b4ce203b1cdd2a35618b50f65f3d` |
| first diagnostic | `err[parse.unexpected-token]: expected ')'` at `cli.xsh:51:22` | `err[check.display-conversion]: value of type Any cannot be displayed by print` at `cli.xsh:47:10` |

Per file (parse errors before → after; all six `xsh/repomod/*.xsh` parse with 0
parse errors after the change):
`cli.xsh` 597 → 0; `rule.xsh` 0 → 0; `workflows.xsh` 0 → 0;
`language_sources.xsh` 0 → 0; `conventional_commits.xsh` 0 → 0; `tools.xsh`
0 → 0. Full per-file first-diagnostic rows are in
[`per-file-parse.json`](per-file-parse.json); the workflows probe values are in
[`workflows-probe.json`](workflows-probe.json). The first remaining diagnostic
for every file is a pre-existing module/checker gap (`check.display-conversion`
`Any`/`Option[Str]`, `check.type-mismatch` `Path / Str`, `check.unknown-method`
`require`), not a parse error; `check.cli-entry` count is 0 on cli.xsh.

## Negative controls

- Parser negatives: `cli main` missing `(` and `cli main(name: )` and
  `cli main() with 5 { … }` all report `parse.unexpected-token` and exit 2;
  `cli other()` reports `parse.cli-entry-name`; nested `cli main` reports
  `parse.cli-entry-scope`; `export cli` reports `parse.export-target`.
- Checker negatives: `check.cli-entry` fires with the pinned reference messages
  for duplicate paths, `proc main` coexistence, reserved `help` subcommand,
  `help` parameter, `Record` parameter type, `Float`, non-default/non-form
  `List[Str]`, and NUL `Path` default. Positives keep `render_diags() == ""`
  for valid rest/group/leaf signatures and metadata-formed `List[Str]`.
- Unbound parameter control: `cli main(marker: Str) { assert missing == marker }`
  still reports `check.unresolved-name`, proving parameters are bound in the
  command body.
- Identifier control: `pure facet(cli: Path) -> Path { cli }`, top-level
  `let kept = facet(p"a")` and `run.capture --text $cli phases` parse and
  check clean.
- The invalid-shape diagnostics were independently compared against the pinned
  reference binary `.work/ref/xsh --help` (disposable probe under
  `.work/tmp/ref-probe`): same codes and first message lines for all seven
  invalid declaration shapes and the NUL path default.

## Gaps, unsupported and deferred

- **CLI runtime dispatch and argument parsing are not implemented here**
  (owned by `lane/repomod-runtime`): bodies are checked and lowered as
  functions named `cli.main...`, metadata records are represented as AST child
  records but not lowered or dispatched, and `xsh` does not yet parse argv,
  evaluate lazy defaults, or print usage/help. The five Repomod workloads now
  reach the checker (exit 2, 0 parse errors, 4616 check diagnostics on cli.xsh
  with the merged checker) instead of dying at parse time.
- Metadata validation is partial: metadata field/form shapes, unknown keys,
  form collisions, `min` constraints and default-effect checks are not
  validated in this lane (checker only validates the declaration interface
  rules listed above). No evaluator/`lower.blood` edits were made.
- `cli` declarations are accepted at module top level only (nested ones report
  `parse.cli-entry-scope`); imported-module entries report `check.cli-entry`.
- Protected regression: `tests/xsh/signature-cli-subcommands.xsh::test_missing_or_unknown_subcommand_is_a_usage_error`
  (609/610 protected ids match on the merged tree; the captain accepted it as
  a known vacuous/`test.expect` partial-vacuous match and asked not to hack it
  back). Before this change every `cli main` script
  died at parse time with exit 2, so the test's `test.expect(..., status: 2)`
  matched without running anything; its embedded `TOOL` script is valid and
  now parses and checks cleanly (matching the reference). The nested run needs
  CLI command dispatch to exit 2 for missing/unknown subcommands before
  top-level statements execute; that is evaluator/lowering runtime work owned
  by `lane/repomod-runtime`. Candidate lowering keeps only source and status
  for `test.expect` (its `args`/`stderr`/`usage` options are dropped), so the
  id is in the audit #46 `test.expect` semantic-only suspect class. A checker
  refusal for multi-command scripts would make the gate green only by
  rejecting valid Repomod scripts, so it was not added; once runtime dispatch
  lands (or the fail-closed strict baseline ratchet is applied) this id passes.
  The initial full run also hit a transient `xsht: missing exact test ID`
  refusal on `showcase/tests/test-flamegraph.xsh::test_flamegraph_rejects_non_integer_sample_counts`;
  exact-id direct rerun and the merged-tree scoped run pass, so it is not a
  source regression.
- Unrun/deferred: Linux/musl/ELF qualification; the optional D10 `substitute`,
  `missing` and `titles` cases still stop at runtime/check gaps (same
  pre-existing module check diagnostics as before plus runtime surfaces).
