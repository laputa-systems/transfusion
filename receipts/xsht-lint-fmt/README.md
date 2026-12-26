# xsht lint and xsht fmt

Scope: macOS arm64 (`aarch64-apple-darwin`) only. Linux/musl are deferred and unqualified.

## Result

`xsht lint` and `xsht fmt` are implemented in the candidate `bxsh` package
against the pinned Rust XSH oracle (`<MAIN>/.work/ref/xsht`) and source tree
(`<MAIN>/.work/xsh-ref`). `xsht runtime-stats` is a fail-closed stub.

- `xsht lint`: `--fix`, `--only RULE[,RULE...]`, `--deny-notes`,
  `--list [--format text|jsonl]`, `--help`. `--runless` is recognized but
  fails closed with `xsht: bxsh.unsupported` (exit 2). Status 0 for a clean
  run or notes alone, 1 when a lint warning is reported (or a note under
  `--deny-notes`), 2 for check/read errors and bad options; highest status
  wins across files. `--fix` write failures are not mapped to a distinct
  status (gap).
  Text diagnostics match the reference renderer (`warn[code]: message`,
  file:line:col, excerpt with underline, `note:`, `help: ... -> ...`), the
  `xsht lint: N findings, M notes` line and the stage-timing summary line
  (including `, fix 0.00s` when `--fix` runs).
- `xsht fmt`: `--check`, `--help`; directory discovery with `[format] exclude`
  and `[format] line-width` validation (unknown or invalid config fails with
  `format.line-width`); rewrites files in place or reports
  `<path>: needs formatting` on stdout with exit 1 in `--check` mode; files
  with check errors are refused with the checker diagnostics and exit 2; a
  failed write reports the path and exits 4.
- Config support: root `exclude` and `include` globs, `[format] line-width`
  (validated, 120 default) and `[format] exclude`, `[lint] RULE = false` to
  disable a rule, `[lint.RULE] exclude` globs. `[lint] runless-except` is
  parsed but not enforced.
- `xsht help lint` / `xsht help fmt` and the root `xsht --help` text are
  byte-identical to the reference.

Implemented lint rules (20 of the 156 catalog entries):

`lint.path-constructor`, `lint.unsorted-imports`,
`lint.organize-top-level-consts`, `lint.boolean-guard`,
`lint.prefer-named-argument-pun`, `lint.redundant-close`,
`lint.identical-match-arms`, `lint.dollar-in-expression-string`,
`lint.redundant-newline-triple-string`, `lint.lookup-fallback`,
`lint.prefer-const`, `lint.needless-annotation`, `lint.unused-local`,
`lint.redundant-propagation`, `lint.redundant-tail-return`,
`lint.redundant-tail-return-binding`, `lint.redundant-ok-tail`,
`lint.redundant-default`, `lint.command-value`,
`lint.redundant-command-interpolation`.

Autofixes: unsorted import blocks (contiguous `use` block sorted by module
path and alias, refuses blocks containing comments), path constructor
(`Path("a")` -> `p"a"`), boolean guard (`if x <= 0 { return ... }` ->
`guard x > 0 else { ... }` where safe), lookup fallback (`x.get(i, d)` ->
`x.get(i) ?? d` only when the default is inert and the receiver's type is
known), needless annotation, tail return and tail return binding, triple
string newline compaction, preferential named argument pun, organize top-level
consts.

`--list` and `--list --format jsonl` print the full reference catalog (156
codes, byte-identical to the reference output). Rules outside the 20 above
are catalog-only: selecting one explicitly with `--only` fails closed with
`xsht: bxsh.unsupported` (exit 2); default runs simply do not report them.

## Inputs

- Base: `origin/main` `d42c4fca` (`chore(frontier): ratchet strict protected
  baseline to 882 (runs 17-18)`); strict protected baseline 882 outcomes in
  `apps/bxsh/compat/frontier/baseline.json`.
- Verified compiler store: `dev-store HIT` identity
  `5e9418e7aad93f581ccfa2e62e9f1ac3c62b936e1dc39af84679fa0d7eeedb1c`,
  `stage4_sha256` `c3ee21e946aedfb12469d5bb210bc942593ff98e915c6a04df65faba6e66e348`,
  `std_store_manifest_sha256`
  `345972e6124c3c35dcfa9df5095890a7af920673349419a5362148a933efc83d`.
  Build used the shared cache `TRANSFUSION_CACHE=<CACHE>` (worktree files are
  inputs only to staging, not to the compiler identity).
- Built binaries (raw sha256): `.work/chain/out/xsh`
  `6fc96b93e262a0ff88325d716eafc6826c1aac2f784e153ebbe683cfabbf43c3`
  (2,144,208 bytes); `.work/chain/out/xsht`
  `e2216abfeae0db47381e75d215661c719452200f74e26383b0b721abc66bfff7`
  (2,607,665 bytes).
- Host: macOS arm64, offline.

## Files changed

- `apps/bxsh/src/bxsht_runner.blood`: dispatch `lint`, `fmt`, `runtime-stats`
  stub; help topics `lint` and `fmt` in `xs_help_text`.
- `apps/bxsh/src/xsht_tool.blood` (new, 579 lines): shared config parsing
  (`[lint]`, `[format]`), discovery with excludes/globs, catalog lookup,
  lint diagnostic text renderer, file writes.
- `apps/bxsh/src/xsht_tool_data.blood` (new, 43 lines): captured reference
  `xsht lint --help`, `xsht fmt --help`, and 156-entry lint catalog data
  (`code|summary` rows derived from the reference `--list --format jsonl`).
- `apps/bxsh/src/xsht_lint.blood` (new, 2,097 lines): `xsht lint` CLI, file
  analysis prepass (locals, type flavors, mutability, assignments), the 20
  rules and their fix spans, fix application, text/jsonl output, status.
- `apps/bxsh/src/xsht_fmt.blood` (new, 126 lines): `xsht fmt` CLI, config
  validation, `--check` reporting, in-place rewrite.
- `apps/bxsh/src/xsht_fmt_impl.blood` (new, 282 lines): conservative token
  formatter; normalizes intra-line spacing around punctuation, operators,
  type arrows and keywords while preserving authored line structure,
  indentation and comments.
- `apps/bxsh/src/parser.blood`: brace heuristic treats `{ident}` as a record
  unless directly preceded by `$` (matches reference `Record` typing for
  `let b = {a}` while keeping `print ${a}` working); `parse_run_form` skips a
  `--accept=...` run option on `run.capture` / `run`, which the reference
  accepts and the candidate runtime already accepts every status for.
- `apps/bxsh/src/evaluator.blood`: `run.capture` passes the machine's current
  directory (`std.sys.in_dir`) to the spawned command; `Path.mkdir` uses
  `std.sys.Fs.make_dir_all`, matching the reference behavior for existing
  directories and nested parents (`mkdir(parents: true)`).
- `apps/bxsh/tests/xsht_lint_fmt_tests.blood` (new, 180 lines, 8 tests):
  list catalog and flag validation, unsorted imports fix and comment
  refusal, boolean guard fix and negative control, path constructor and
  dollar-in-string rule, lookup-fallback fix and unsafe-default note,
  annotation/tail-return fixes, triple-string compaction, fmt spacing/check/
  invalid input/config width error.
- `receipts/xsht-lint-fmt/README.md` (this receipt).

## Reference evidence

Probed `<MAIN>/.work/ref/xsht` and the candidate on the same inputs, with
timing values normalized (`in Xs`):

| probe | reference | candidate |
| --- | --- | --- |
| `lint --help` | text | byte-identical |
| `fmt --help` | text | byte-identical |
| `help lint`, `help fmt`, `help check`, `--help` | text | byte-identical |
| `lint --list` | 156 lines, rc 0 | byte-identical, rc 0 |
| `lint --list --format jsonl` | 156 lines, rc 0 | byte-identical, rc 0 |
| `lint --list --fix` | rc 2 | same rc 2 and error |
| `lint --only lint.unsorted-imports u.xsh` | rc 1, `warn[lint.unsorted-imports]` + sort help | same stderr/out (normalized) |
| `lint --only lint.path-constructor p.xsh` | rc 0, warning (not gating) | same stderr/out (normalized) |
| `lint --only lint.lookup-fallback --fix lf.xsh` | rc 0, rewrites `get(0, 7)` -> `get(0) ?? 7` | same file, summary now includes `fix` stage |
| `fmt --check` on unformatted file | rc 1, stdout `<file>: needs formatting` | same |
| `fmt` rewrite then `fmt --check` | rc 0, file `proc helper(a: Int) -> Int { return a }` | same |
| `fmt --check` on file with check error (`check.type-mismatch`) | rc 2, checker diagnostic on stderr | same |
| `fmt --check` on invalid main signature (checker lacks `compact.main-missing-spread`) | rc 2 | candidate rc 1, formats: checker fact gap |

Commands:

```sh
<MAIN>/.work/ref/xsht lint --help            # vs candidate
<MAIN>/.work/ref/xsht fmt --help             # vs candidate
<MAIN>/.work/ref/xsht lint --list [--format jsonl]
<MAIN>/.work/ref/xsht lint --only <rule> --fix <file>
<MAIN>/.work/ref/xsht fmt --check <file>
```

## Gates

Run from `<WT>` with
`TRANSFUSION_CACHE=<CACHE> XDG_CACHE_HOME=<CACHE> HOME=<WT>/.work/home
TMPDIR=<WT>/.work/tmp BLOOD_COLOR=never`, `ENTRY` from
`.work/chain/logs/dev-apps-build.log` `dev-store HIT`, and
`STD_STORE=<WT>/.work/chain/dev-std-store`:

```sh
sh scripts/bootstrap-chain.sh dev-apps-build
(cd .work/chain/apps-ws && env BLOOD_NO_VERDICT_CACHE=1 BLOOD_STD_STORE="$STD_STORE" \
  BLOOD_OBJ_CACHE=0 "$ENTRY/stage4" --db "$WT/.work/chain/db-final-check" --json check)
(cd .work/chain/apps-ws && env BLOOD_NO_VERDICT_CACHE=1 BLOOD_STD_STORE="$STD_STORE" \
  BLOOD_OBJ_CACHE=0 "$ENTRY/stage4" --db "$WT/.work/chain/db-final-test" --json test bxsh)
python3 scripts/oracle.py verify --reference-dir <MAIN>/.work/ref \
  --candidate-dir .work/chain/out \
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

- Build: `dev-store HIT 5e9418e7...`, `rc=0`, `dev-apps-build: ok` total
  elapsed 84s; both binaries listed above.
- `stage4 --json check` (fresh DB `db-final-check`, uncached): `ok: true`,
  0 diagnostics.
- `stage4 --json test bxsh` (fresh DB `db-final-test`, `BLOOD_NO_VERDICT_CACHE=1
  BLOOD_OBJ_CACHE=0`): picked 170, executed 170, cached 0, passed 170, failed
  0, skipped 0, refused 0, exit 0.
- S1 oracle: `pass: true`, verdicts `{"match": 7}`, problems `[]`.
- x12a oracle: `pass: true`, verdicts `{"match": 2}`, problems `[]`.
- x10cli argv oracle: `pass: true`, verdicts `{"match": 12}`, problems `[]`.

## Protected strict-882 sweep

The 882 protected `test_id`s in `apps/bxsh/compat/frontier/baseline.json`
live in 231 files (`.work/tmp/protected-files.txt`). Run:

```sh
python3 scripts/frontier.py run --candidate .work/chain/out/xsht \
  --candidate-xsh .work/chain/out/xsh --source <MAIN>/.work/xsh-ref \
  $(awk '{printf "--file %s ", $0}' .work/tmp/protected-files.txt) \
  --baseline apps/bxsh/compat/frontier/baseline.json --jobs 8 --timeout 10 \
  --memory-mb 512 --out-dir .work/frontier/protected
```

- `protected`: count 882, matched 882, regressed `[]`; `problems: []`.
- Same run covers 231 files / 2,561 tests: matched 940, differ 1,621,
  refused 0, elapsed 436.8s. Full-scope strict sweep was not run (bounded
  slice: scoped protected + targeted/affected runs below).

## Frontier before/after

Before rows come from the committed ratchet run
`apps/bxsh/compat/frontier/frontier.tsv.gz` (candidate d42c4fca). After rows
come from the fresh targeted run with the candidate binaries above.

### Targeted: 27 `lint-*`, `tooling-lint`, `formatter*`, `tooling-fmt` files (293 tests)

Command: same `frontier.py run` with `--file` for
`.work/tmp/target-files.txt`, `--out-dir .work/frontier/target`.

| verdict | before | after |
| --- | ---: | ---: |
| matched | 17 | 107 |
| differ | 271 | 181 |
| refused | 5 | 5 |
| problems | 0 | 0 |

Row transitions: `differ -> match` 90, any other transition 0, lost matches 0.
First-cause before: `outcome/passed-to-failed` 271, `match` 17,
`refused/lower.unsupported` 5. After: `outcome/passed-to-failed` 181,
`match` 107, `refused/lower.unsupported` 5.

Gained matches by file: formatter-layout 19, tooling-lint 17, tooling-fmt 11,
lint-annotations 9, lint-returns 9, lint-strings 6, lint-imports 4,
formatter 3, lint-locals 3, lint-guards 2, lint-lookup-fallback 2,
lint-redundant-close 2, lint-named-arguments 1, lint-notes 1,
lint-rule-repairs 1.

### Affected: 73 files with `unknown command 'lint'|'fmt'|'runtime-stats'` rows (828 tests)

Command: same `frontier.py run` with `--file` for
`.work/tmp/affected-files.txt`, `--out-dir .work/frontier/affected`.

| verdict | before | after |
| --- | ---: | ---: |
| matched | 130 | 247 |
| differ | 698 | 581 |
| refused | 0 | 0 |
| problems | 0 | 0 |

Row transitions: `differ -> match` 117, any other transition 0, lost matches
0. First-cause before: `outcome/passed-to-failed` 698, `match` 130. After:
`outcome/passed-to-failed` 581, `match` 247.

## Standards

`standards select --base d42c4fca` selected `error-model`,
`executable-contracts`, `lifecycle-concurrency`, `os-boundaries`,
`typed-values`. Direct review (no delegation harness in this lane):

- `executable-contracts`: 8 seeded Blood tests plus the frontier/oracle gates
  are the executable contract; every positive has a negative control (comment
  refusal, unsafe-default note, negative boolean guard, kept contextual
  annotation, invalid config width, invalid source refusing `fmt`).
- `typed-values`: rule codes and config formats are parsed once at the CLI
  edge; rule selection and catalog validation compare against interned
  catalog strings; the lint diagnostics and CLI text are the reference CLI
  compatibility contract, not internal decisions. No must-fix.
- `error-model`: exit codes 0/1/2/4 are the reference CLI contract; failures
  are classified by check diagnostics / read / write, not by message text.
  No new error hierarchy. No must-fix.
- `os-boundaries`: discovery uses the existing pinned std `walk_dir`/`lstat`
  surfaces already used by `xsht check`; writes go through the package's
  `host_fs_write` helper. No new raw OS calls or symlink policy. Skip.
- `lifecycle-concurrency`: no threads, tasks or processes are created; the
  trigger words are fmt keyword lists and the printed "thread time" summary.
  Skip.

## Workarounds and removal conditions

- `apps/bxsh/src/parser.blood` `parse_run_form` skips a `--accept=...` option
  (and its bracket argument) after `run.capture` / `run`; the candidate
  runtime accepts every exit status, so the option has no effect. Remove when
  the evaluator models `--accept` status sets.
- `apps/bxsh/src/evaluator.blood` `run.capture` sets the child working
  directory from the machine's `current_cwd()`; the candidate previously
  ignored a preceding `cd`. Applies to all `run.capture` invocations.
- `apps/bxsh/src/evaluator.blood` `Path.mkdir` uses `make_dir_all` (reference
  semantics for existing directories and parent creation); removes the
  previous `create_dir` failure on existing paths.
- Formatting is conservative: intra-line spacing only. Authored line breaks,
  indentation and blank lines are preserved, and line-width reflow/wrapping is
  not implemented. Config `line-width` is validated but not applied to layout.
- Summary timing values are printed as `0.00s` placeholders matching the
  reference line shape; the candidate has no stage clock wired into the
  runner.

## Unsupported, deferred and gaps

- 136 of 156 catalog lint rules are not implemented (listed by `--list` for
  catalog parity, fail closed under `--only` with `xsht: bxsh.unsupported`,
  exit 2, and are not reported by default runs).
- `xsht runtime-stats` is a stub (`xsht: bxsh.unsupported`, exit 2); the
  reference `--json REPORT` allocation-traffic instrumentation and help text
  are not implemented.
- Formatter reflow/line breaking is not implemented; only intra-line spacing
  is normalized. Many `formatter-layout.xsh` and `formatter.xsh` rows remain
  differ (181 differ rows remain in the targeted set).
- Candidate checker lacks `compact.main-missing-spread`; `xsht fmt` on such a
  file formats it where the reference refuses it with exit 2.
- `--runless` is recognized by `xsht lint` but always fails closed with
  `xsht: bxsh.unsupported` (exit 2); `[lint] runless-except` config is
  parsed but not enforced.
- `xsht lint --fix` ignores a failed file write instead of reporting exit 4;
  `xsht fmt` reports the failed write and exits 4.
- Default lint runs over directory arguments with reference-style discovery
  and config excludes; glob matching is a `*`/`**`/`?` subset, and the full
  reference config matrix (every key, precedence and invalid-config message)
  is covered only to the extent exercised by the probes and tests above.
- Full strict sweep over all 1,235 reference files was not run; the
  protected 882 outcomes, the 27-file targeted run, and the 73-file affected
  run are the evidence.
