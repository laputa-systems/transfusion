# Tier A runtime: std `cli` / GNU applet / `args` module surface (runtime-cli-args)

Scope: macOS arm64 (`aarch64-apple-darwin`) only. No Linux, musl, ELF or cross-build
qualification is claimed. Production XSH is unchanged; reference authority is pinned Rust
XSH at `6aa5a740ab1fb218bad6ec161c96edbfda9d99c8` in `<MAIN>/.work/xsh-ref` with probes
from `<MAIN>/.work/ref/xsh`. No BPOZ source or harness was copied; no roadmap, TODO or pin
edits. All evidence is from the native macOS arm64 host.

`<WT>` is the lane worktree, `<MAIN>` the main checkout and `<CACHE>` the shared cache.

## Inputs

| Input | Value |
| --- | --- |
| Base main | `d4b4350b88be40b679c6612c40ec6b43e6589bb7` at lane start; merged `origin/main` `af65d8e9` (`af65d8e94d1827d16ebc0b9227c034acce104e3f`, one-line `Checker.name_is_unbound` fix) in merge commit `0ea9dfa9` |
| Lane branch | `lane/tier-a-cli-args` (lane commit `640d787b`, merge commit `0ea9dfa9`) |
| Base binaries | xsh `ddba7ca3eabe295574f7ab493574c6a1c6235115ce44edbe0dec1a7840826384`, xsht `9c69d10b502d34df385c254d89a88b9d2f96e9b0acc1048ed32481dbc512ccb3` |
| Compiler identity | `5e9418e7aad93f581ccfa2e62e9f1ac3c62b936e1dc39af84679fa0d7eeedb1c` (`dev-store HIT`) |
| Shared dev store entry | `<CACHE>/devbuild/entries/5e9418e7aad93f581ccfa2e62e9f1ac3c62b936e1dc39af84679fa0d7eeedb1c` |
| `stage4` SHA-256 | `c3ee21e946aedfb12469d5bb210bc942593ff98e915c6a04df65faba6e66e348` |
| Entry manifest SHA-256 | `7236e6d11d820ddc56d0ebd86547eae91bc05d21c0ad98357b74f7904e019274` |
| Sealed std-store manifest SHA-256 | `345972e6124c3c35dcfa9df5095890a7af920673349419a5362148a933efc83d` |
| Built `xsh` (merged tree) | SHA-256 `33a3f11ca2cc597ae5a8812d9d7326f5e5322fcd1d5dcd3a33504dda3c47faae` |
| Built `xsht` (merged tree) | SHA-256 `745d46cb7ca50b2f0f4680f09f4b5283e7a32640e0ac9bdb9b0b70a106f2f311` |
| Host | macOS arm64 (Darwin/arm64) |
| Frontier baseline | `apps/bxsh/compat/frontier/baseline.json` (strict-v1, protected **882** over **231** files) |

## Problem

In the frozen frontier (`<MAIN>/.work/frontier/main-84c-run-b/frontier.tsv`) the Tier A
rows for `tests/xsh/stdlib/cli.xsh` (13), `tests/xsh/stdlib/cli_gnu.xsh` (17) and
`tests/xsh/stdlib/args.xsh` (11) were blocked by missing runtime dispatch for the
`cli` standard module (the `args` and `cli_gnu` files exercise `cli.parse`,
`cli.applet` GNU mode, `cli.commands`, `cli.usage`, `cli.tokens`, `cli.parse_full`).
The checker already typed the module surface; lowering and evaluation refused or
returned `bxsh.unsupported: unsupported module call cli.*` and, for `cli.xsh`, the
`??` operand on an erased `Any` result refused lowering.

## Implementation

- `apps/bxsh/src/x12a_std.blood` (+3,982 lines): reference `cli` module semantics.
  - Schema descriptor interpreter: Str shorthand and record descriptors (`form`,
    `kind`/`type`, `long`/`short`, `positional`, `required`, `hidden`, `default`,
    optional `choices`, `conflicts`, `requires`, `required_group`, `deprecated`,
    `help`, `env`, `min`/`max`, `positive`, `nonzero`, `exists`, `file`, `dir`,
    `repeated`, `flag`, `optional_value`, `optional_default`, `numeric`, `stop`,
    `gnu` config), reserved `-h`/`--help` rules, sorted-name schema reading, and
    reference `cli-parse` error text (`unsupported option type`,
    `option ... descriptor must be Str or Record`, etc.).
  - Usage renderer (`cli.usage`): positional/option sections, hidden/deprecated
    handling, inferred `[KIND]` metavariables, `-h, --help` footer.
  - Strict parser (`cli.parse`/`cli.applet`): long/short clusters, attached values,
    `--opt=value`, optional values, repeated options, positional/variadic rest,
    defaults, env fallback, choices/min/max/positive/nonzero/file/dir/conflict/
    require/required-group validation, `--` terminator, duplicate scalar rejection,
    help detection (including clusters carrying an unclaimed `h`), help as
    `cli-help` error, usage-appended `cli-parse` errors.
  - GNU `getopt_long` mode (`gnu` record): argument permutation, abbreviation,
    short clusters with attached values, optional values attach-only, numeric digit
    runs, repeated options, stop options, configured program name/status,
    `unrecognized option`/`option requires an argument`/`invalid option argument`
    diagnostics.
  - `cli.parse_full`: `{values, sources, warnings}` record with `argv`/`env`/
    `default`/`absent`/`optional_default` sources and deprecation warnings in
    reference order.
  - `cli.commands`: command tree/alias/form routing, positional/rest conversion,
    per-command option splitting (`split_command_options`), `rootless_default` and
    `fallback_command`, `Command` `command`/`action` fields, `unknown command`,
    `missing command` errors.
  - `cli.tokens`: long/short/operand tokenization with value-flag tracking,
    `--` handling, negative-number/`-` operands, attached and separate values.
  - Unimplemented members stay fail closed: `call_module_host` dispatches only the
    six registered `cli` members; anything else falls to `call_module_core` and
    returns `bxsh.unsupported: unsupported module call ...` (control:
    `frontier_lower_b_unimplemented_modules_fail_closed` and the lane's
    `csv.decode` control).
- `apps/bxsh/src/evaluator.blood`: `Machine.command_name` (script name for default
  `command`), `xacli_module_call` dispatch, `xacli_finish_main_value` /
  `xacli_stop_error` boundary for unhandled `cli-help` (usage on stdout, status 0)
  and usage-carrying `cli-parse` (stderr message+usage, status 2/GNU status),
  `xa_format_duration_ms` display for duration values (`1s`, `250ms`, `2m`, `1h`,
  `1500ms`).
- `apps/bxsh/src/value.blood`: `Store.new_duration` / `Store.is_duration` (duration
  values remain `VK_INT` milliseconds with an internal duration marker so existing
  integer equality/arithmetic keeps working while display matches reference).
- `apps/bxsh/src/ir.blood` / `apps/bxsh/src/lower.blood`: `OP_CONST_DURATION`
  (`153`) for `NK_DURATION` literals; `??` lowering accepts an `Any` operand
  (`TY_ANY`) alongside inferred operands so `map.get(...) ?? fallback` lowers.
- `apps/bxsh/src/checker.blood`: `cli` standard-module typing: result types for
  `applet`/`commands` (`Record`), `usage` (`Str`), argument types for all six
  members, and `cli.parse_full` result typing as `{values: <schema record or
  Record>, sources: <schema-shaped Str record or Record>, warnings: List[Str]}` so
  `full.sources.count` and `full.sources.get(...)` resolve like reference. (Field
  types stay erased per the existing checker model; negative controls still
  reject wrong argument types and unknown module APIs.)
- `apps/bxsh/tests/runtime_cli_args_tests.blood` (2 native tests): embedded XSH
  tests exercising tokens/usage/parse/parse_full/applet/commands/gnu plus boundary
  and fail-closed controls (see below).

## Reference evidence

`probes.txt` (in this directory) compares `<MAIN>/.work/ref/xsh` and the merged-tree
candidate `xsh` (`33a3f11c...`) on the sanitized scripts under `probes/`:

- `usage.xsh`, `parse_flags.xsh`, `duration.xsh`, `commands.xsh`, `applet.xsh`:
  rc 0 and stdout byte-identical to reference (usage rendering incl. hidden and
  deprecated entries; parsed values, parse_full JSON incl. sources/warnings order,
  deprecated warning order, env fallback; duration display `1s 250ms 2m 1h 1500ms`;
  command alias/action/rest and error messages; GNU cluster/abbreviation/optional
  value/stop option).
- `help_boundary.xsh`, `error_boundary.xsh`, `gnu_boundary.xsh --bogus`: rc 0/2/2
  and stdout/stderr byte-identical (help text on stdout; usage-appended rejection;
  `demo: unrecognized option '--bogus'` + `Try 'demo --help' for more information.`).
- Negative controls: `negative_unknown_member.xsh` rejected by both with
  `check.unknown-module-api` rc 2; `negative_tokens_type.xsh` rejected by both with
  `check.type-mismatch` rc 2.
- `descriptor_boundary.xsh` (dynamic schema with `kind: "Nope"`): both abort with
  rc 3 and `unsupported option type \`Nope\`` with no usage text; the candidate's
  top-level script route prints the message without the reference's `err: <kind>:`
  prefix and traceback frames (pre-existing script-error presentation gap; the
  nested `test.expect` route the reference cli tests use renders `err: cli-parse:`
  and matches, as shown by the 41/41 targeted sweep).

Reference `xsht test --exact-id` checks happened through the frontier runner below.

## Affected-file strict sweep (41 rows: 13 cli + 17 cli_gnu + 11 args)

Command (base-main before, lane after; re-run identically on the merged tree
(`<WT>/.work/tmp/frontier-cli-merge`, 41/41 match) after merging `af65d8e9`):

```sh
python3 scripts/frontier.py run \
  --candidate <WT>/.work/chain/out/xsht --candidate-xsh <WT>/.work/chain/out/xsh \
  --source <MAIN>/.work/xsh-ref \
  --file tests/xsh/stdlib/cli.xsh --file tests/xsh/stdlib/cli_gnu.xsh \
  --file tests/xsh/stdlib/args.xsh \
  --jobs 4 --timeout 20 --memory-mb 768 --out-dir <WT>/.work/tmp/frontier-cli-final
```

| Measure | Before (base `d4b4350b` binaries) | After (lane binaries) |
| --- | ---: | ---: |
| matched | 0 | **41** |
| differ | 28 | 0 |
| refused | 13 | 0 |
| `tests/xsh/stdlib/cli.xsh` | 13 refused (`?? operand is not Option or Result`) | **13 match** |
| `tests/xsh/stdlib/cli_gnu.xsh` | 17 differ (`unsupported module call cli.applet` etc.) | **17 match** |
| `tests/xsh/stdlib/args.xsh` | 11 differ (`unsupported module call cli.parse`/`cli.parse_full`/`cli.commands` etc.) | **11 match** |

Before details: 14 `bxsh.unsupported: unsupported module call cli.applet`,
5 `cli.parse`, 1 `cli.commands`, 1 `cli.parse_full`, 13 `lower.unsupported: ??
operand is not Option or Result`, 4 assertion failures in `cli_gnu.xsh` tests
(`demo: unrecognized option ...`, `ran.status == 1`, `phrase.status == 2`).
After: 41 match, 0 differ, 0 refused.

## Gates (final tree)

```sh
export XDG_CACHE_HOME=<CACHE>
export HOME="$PWD/.work/home" TMPDIR="$PWD/.work/tmp" BLOOD_COLOR=never
sh bootstrap/buildlib-tasks build.xsh run apps/build
ENTRY=$(awk '$1 == "dev-store" && $2 == "HIT" { print $3 }' .work/chain/logs/dev-apps-build.log | tail -n 1)
STD_STORE="$PWD/.work/chain/dev-std-store"
(cd .work/chain/apps-ws && env BLOOD_NO_VERDICT_CACHE=1 BLOOD_STD_STORE="$STD_STORE" \
  BLOOD_OBJ_CACHE=0 "$ENTRY/stage4" --db "$PWD/../db-gate-check" --json check)
(cd .work/chain/apps-ws && env BLOOD_NO_VERDICT_CACHE=1 BLOOD_STD_STORE="$STD_STORE" \
  BLOOD_OBJ_CACHE=0 "$ENTRY/stage4" --db "$PWD/../db-gate-test" --json test bxsh)
```

| Gate | Result |
| --- | --- |
| `dev-apps-build` | `dev-store HIT 5e9418e7...`, `bxsh.main`/`bxsht.main` `ok:true`, 0 diagnostics, build ok (84 s, merged tree) |
| `stage4 --json check` | `ok: true`, `diagnostics: []` (0 diagnostics) |
| `stage4 --json test bxsh` uncached | picked **282**, executed 282, cached 0, passed **282**, failed 0, skipped 0, refused 0, exit 0 |
| S1 oracle (`reference-set.json`) | `pass: true`, `problems: []`, `verdict_counts: {"match": 7}` |
| x12a oracle (`x12a-selection.tsv`) | `pass: true`, `problems: []`, `verdict_counts: {"match": 2}` |
| x10cli argv oracle (`x10cli-argv-selection.tsv`) | first attempt hit the known transient `invalid-reference: 1` reference-setup flake (`match: 11`); retry `pass: true`, `problems: []`, `verdict_counts: {"match": 12}` |
| Protected strict-v2 sweep (231 files / 2,561 tests / 882 protected IDs, `--baseline apps/bxsh/compat/frontier/baseline.json --jobs 4 --timeout 10 --memory-mb 512`, elapsed 209.9 s) | matched **1,242** (882 protected + 360 extra), refused 0, differ 1,319; `protected: {count: 882, matched: 882, regressed: []}`, `problems: []`; candidate hashes match the merged binaries above |

Oracle outputs were written under `<WT>/.work/tmp/oracle-final/` and (merged tree)
`<WT>/.work/tmp/oracle-merge/` (disposable, sanitized); they are not committed.
The merged-target sweep output is under `<WT>/.work/tmp/frontier-cli-merge/` and
`<WT>/.work/tmp/frontier-protected/`.

## Native test controls (`runtime_cli_args_tests.blood`)

- `runtime_cli_args_parse_usage_tokens_commands`: embedded XSH test for token
  spellings including rejected value-flag cases (`-I`/`--output` missing values),
  usage text for positional/required/hidden/deprecated/arguments, strict parse
  defaults/optional/rest/`--`, `cli-help`/`cli-parse` error kinds and duplicate
  flag rejection, parse_full JSON/sources/env/deprecation warnings, applet
  conflict reset, GNU cluster/abbreviation/stop option/conflict handling, commands
  alias/root/rest/verbose and error messages.
- `runtime_cli_args_boundary_and_fail_closed`: nested `test.expect` scripts for
  help boundary (status 0, usage on stdout, no body run), usage rejection (status
  2, usage on stderr, no body run), dynamic bad descriptor (status 3,
  `cli-parse: unsupported option type` with no usage), GNU bad option (status 2,
  `unrecognized option` + Try line), `test.error_kind` and message controls;
  fail-closed controls: `csv.decode` reaches `EVAL_UNSUPPORTED` with
  `unsupported module call csv.decode` and a clean store; `cli.not_a_member` is
  rejected with `check.unknown-module-api`; `cli.tokens("not-a-list")` is rejected
  with `check.type-mismatch`. The pre-final run of this test failed at
  `assert !p.has_errors()` when the embedded source contained a lowering error,
  showing the control is not vacuous.

## Coding standards gate

`standards select --base d4b4350b` selected four standards; checked directly on the
lane diff (delegated lane worker, no extra review session):

- `executable-contracts`: runtime behavior is pinned by the two native tests and
  the 41 reference frontier rows; the receipt is explanatory only.
- `platform`: no target-selection code changed; scope remains macOS arm64.
- `security`: the only `secret`-named token is a hidden-option fixture in a test;
  no credentials, untrusted input, or shell/eval boundary changed.
- `typed-values`: the `cli` module's public contract is reference-defined
  string schema descriptors and error kind/message text; kept as the pinned
  reference API, with tests asserting full CLI text where text is the contract.

## Gaps / deferred

- `cli.parse` static descriptor validation (`check.cli-descriptor`) for literal
  bad schemas is still a checker gap in the candidate: reference rejects
  `cli.parse([], {count: {kind: "Nope"}})` at check time (rc 2,
  `err[check.cli-descriptor]`), while the candidate accepts it and rejects at
  runtime (rc 3, `cli-parse: unsupported option type`). Dynamic schemas (the
  reference tests' runtime path) match. Not weakened; no test relies on the
  candidate accepting a bad literal schema.
- Top-level script route (`<WT>/.work/chain/out/xsh script.xsh`) prints an
  uncaught error's message without the reference's `err: <kind>:` prefix and
  traceback frames for non-usage errors (pre-existing presentation gap; usage and
  help CLI boundary stops are byte-identical; nested `test.expect` route includes
  the prefix and matches).
- `cli main` runtime `--opt=DURATION` supplied values still parse as plain Int
  (pre-existing `cli main` runtime gap; defaults now display as Duration because
  duration literals carry the marker). Not exercised by the three Tier A files.
- Duration arithmetic results (`1s + 500ms`) are plain ints without the duration
  marker, so their display is milliseconds; duration display via `cli` values and
  literals matches reference. No Tier A row covers arithmetic display.
- `cli` module members only (6 registered); unimplemented module members are
  fail-closed as described above. Linux/musl/ELF qualification is out of scope.
