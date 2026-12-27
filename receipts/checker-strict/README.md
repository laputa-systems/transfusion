# Tier A checker 2 (`checker-strict`) — acceptance, exit-status and diagnostic parity

Scope: **macOS arm64 only** (`aarch64-apple-darwin`), shared offline campaign cache.
Reference authority is pinned Rust XSH at `6aa5a740ab1fb218bad6ec161c96edbfda9d99c8`
in `<MAIN>/.work/xsh-ref` with probes from `<MAIN>/.work/ref/{xsh,xsht}`. No BPOZ
source or harness was copied. No Linux/musl/ELF work was run or claimed.

## Inputs

| Input | Value |
| --- | --- |
| Base | `origin/main` `a2b52ab771a0f99aee03bbad191583b4ae045523` |
| Merged main | `origin/main` `7ffd9794` (regress-fix-checks landed; merged before final gates) |
| Branch | `lane/tier-a-checker-strict` |
| Dev-store entry | identity `5e9418e7aad93f581ccfa2e62e9f1ac3c62b936e1dc39af84679fa0d7eeedb1c` (HIT) |
| stage4 sha256 | `c3ee21e946aedfb12469d5bb210bc942593ff98e915c6a04df65faba6e66e348` |
| Host | macOS arm64 (Darwin), shared offline cache |

Final binaries (`.work/chain/out`, built from merged `6596a7da`):

| Binary | Bytes | sha256 |
| --- | --- | --- |
| `xsh` | 3551648 | `524d21c589a704f9905623546a44cab6039fb0d9854d3bd706e0e2f40ef1bc98` |
| `xsht` | 4197057 | `ca79b29ab7dc0b25890e016d70da29a92562edb0073c825016b423c3f0d6779c` |

Commands ran from `<WT>` with:

```sh
export XDG_CACHE_HOME=<CACHE>
export TRANSFUSION_CACHE="$XDG_CACHE_HOME"
export HOME="$PWD/.work/home" TMPDIR="$PWD/.work/tmp" BLOOD_COLOR=never
```

## Files and fixes

- `apps/bxsh/src/parser.blood` — parser acceptance/diagnostic rules:
  - reserved words rejected where names belong (`let`/`var`/params/types/functions/`use`
    aliases) with `parse.expected-ident` and the reference rename label; `null`, `true`,
    `false` remain literal patterns; keyword field labels require explicit values
    (`parse.keyword-label-binding`); member names after `.` accept keywords
    (including `run.stream`/`run.text`); hyphenated binding/rest names rejected.
  - diagnostics aligned to reference codes/wording/spans: `parse.expected-expression`
    instead of generic unexpected-token in expression/pattern/type positions;
    `parse.required-signature`; `parse.unsupported-boolean-operator`, `parse.unsupported-then`,
    `parse.not-prefix`, `parse.unsupported-integer-division`, `parse.mixed-comparison`,
    `parse.comparison-chain` with joined-comparison rewrite, `parse.last-status`,
    `parse.stream-option-migration`, `parse.scope-command` `cd`/`env` rewrites,
    `parse.pipeline-hole` (span on the offending hole), `parse.expected-terminator`
    for spaced `?`, pattern-test propagation, match-arm separators, `fail`/`exit` arm
    commas, `print =` assignments, typed run groups/suffixes and `fmt`/`glob` adjacency,
    `parse.expected-token` typed command arguments and index closers.
  - parenthesized pattern tests (`(value is Str) < true`) marked so they are not
    mistaken for ungrouped mixed comparisons; duplicate comparison-chain diagnostics
    suppressed until the chain ends; braced match arms (`{ ... } else => ...`) and
    value-context spaced `f ?.name` accepted (statement-head `f ?.name` still rejected);
    run arguments starting with `(` parse their parenthesized value before any postfix.
- `apps/bxsh/src/checker.blood` — checker rules/codes (diagnostics slice only; merged
  main keeps the `pure_effect_module_api` / `effect_module_bit` / `ProcessThread`
  contract restore with identical semantics):
  - stream stages: `check.table-print`, `check.stream-sort` for list/map record keys,
    `check.stream-block-params` (one-parameter stages, two-parameter fold/reduce),
    `check.fold-seed` for untyped empty list fold seeds (including `init:`),
    `check.listcomp-iterator`, `check.listcomp-condition`, `check.mapcomp-iterator`;
  - `check.defer-control-flow` for `yield`/`return`/`break`/`continue` escaping a
    defer cleanup block.
- `apps/bxsh/src/xsht_lint.blood` — wired the dormant `xs_lint_rule_command_value`
  into the `NK_RUN` dispatch and detected parenthesized name/field command arguments
  (`lint.command-value`), matching the reference lint warning on `run grep (input)`.
- `apps/bxsh/tests/checker_strict_tests.blood` (new, 4 tests) — positive accepts and
  negative controls for reserved words/keyword labels, parser operator/scope/run
  diagnostics, stream/fold/defer checker diagnostics, and reference probe rewrites.
- `apps/bxsh/tests/fail_closed_tests.blood`, `repomod_check_typing_tests.blood`,
  `frontier_parse_tests.blood`, `frontier_check2_tests.blood`,
  `repomod_cli_tests.blood`, `xsht_tooling2_tests.blood` — expectations updated for
  the now-reference parser (`parse.pipeline-hole` at parse time, reserved `run` proc
  name, `parse.expected-ident`, `parse.expected-expression`). No check was weakened.

## Reference probes (before/after by diagnostic code)

Probes written under `.work/tmp/refcheck` and run with `<MAIN>/.work/ref/xsht check`
and candidate `.work/chain/out/xsht check`:

- Before lane parser fixes, the 85-case probe set in `.work/tmp/probe` had **25**
  candidates whose diagnostic-code sequence differed from the reference (examples:
  `scope5/6/7`: reference `parse.scope-command`, candidate `parse.expected-expression`;
  `stageflag`: reference `parse.stream-option-migration`, candidate
  `check.unresolved-call`; `spawn_typed`: reference `parse.expected-terminator`,
  candidate check errors; `kw_bind`: reference `parse.expected-ident`, candidate
  accepted; `dotdot_item`: reference `parse.expected-ident`, candidate accepted).
- After lane fixes, the 76-case reference/candidate probe set reports **19/76**
  differences, all same-exit-status and same first diagnostic code; remaining
  differences are secondary diagnostic counts/checker wording (listed in Gaps).
  Representative flips by code: `parse.scope-command` (cd/env rewrites),
  `parse.stream-option-migration` (`--desc` span), `parse.pipeline-hole`
  (hole span), `parse.not-prefix` (single error), `parse.unsupported-integer-division`,
  `parse.comparison-chain`, `parse.mixed-comparison`, `parse.required-signature`,
  `parse.keyword-label-binding`, `parse.expected-ident`, `parse.expected-terminator`,
  `parse.last-status`, `check.table-print`, `check.stream-sort`,
  `check.stream-block-params`, `check.fold-seed`, `check.listcomp-iterator`,
  `check.listcomp-condition`, `check.mapcomp-iterator`, `check.defer-control-flow`.
- Reference probes for the merged-main fixes: `run echo (a)` reports
  `check.unresolved-name` (reference and candidate), `run --accept= spawn ... --cpumax= a (`
  parses with no `[parse.` error (reference), `xc(exported proc run)` is rejected as a
  reserved word by both reference and candidate (fixture updated to `execute`), and
  `xsht lint` on `run grep (input)` reports `lint.command-value` in both.

## Gates (merged `7ffd9794` -> `6596a7da` tree)

- Build (`sh bootstrap/buildlib-tasks build.xsh run apps/build`): `dev-store HIT`
  identity `5e9418e7…`, `bxsh.main` ok, `bxsht.main` ok, `bootstrap-macho` ok,
  total 176 s, rc 0; final binaries above.
- Stage4 check (fresh DB `.work/tmp/db-check-m4`,
  `BLOOD_NO_VERDICT_CACHE=1 BLOOD_OBJ_CACHE=0 BLOOD_STD_STORE=.work/chain/dev-std-store`):
  `ok: true`, **0 diagnostics**, packages `bxsh,bxsht,bytes,collections,formats,fsroot,hash,numeric,proc,time,unicode`.
- Stage4 test `bxsh` uncached fresh DB (`.work/tmp/db-test-m4`):
  picked **329**, executed **329**, cached 0, passed **329**, failed **0**, skipped
  **0**, refused **0**.
- S1 oracle (`scripts/oracle.py verify --sanitize-receipts`, `apps/bxsh/parity/selection.tsv`,
  `apps/bxsh/compat/reference/reference-set.json`): `pass: true`, problems `[]`,
  warnings `[]`, **7/7** match (`verify-s1.json`; passed after two transient
  reference-setup retries under load).
- x12a oracle (`x12a-selection.tsv`, `receipts/TRF-23/reference-set.json`): `pass: true`,
  problems `[]`, **2/2** match (`verify-x12a.json`).
- x10cli argv oracle (`x10cli-argv-selection.tsv`, `receipts/TRF-39/argv-reference-set.json`):
  `pass: true`, problems `[]`, **12/12** match (`verify-argv.json`; passed after one
  transient candidate-setup retry under load).
- Protected-only landing gate (latest ratchet 5,355 protected ids, main checkout
  script, `.work/frontier/protected-gate6`):

```sh
python3 <MAIN>/scripts/frontier.py run \
  --candidate "$PWD/.work/chain/out/xsht" --candidate-xsh "$PWD/.work/chain/out/xsh" \
  --source <MAIN>/.work/xsh-ref \
  --reference-dir "$PWD/apps/bxsh/compat/reference/native" \
  --protected-baseline <MAIN>/apps/bxsh/compat/frontier/baseline.json \
  --timeout 30 --jobs 8 --memory-mb 1024 --out-dir "$PWD/.work/frontier/protected-gate6"
```

  Result: elapsed **779.3 s**, `problems: []`, `protected: count 5355, in_scope 5355,
  out_of_scope 0, matched 5332, regressed 23`; `counts: reference 5355, matched 5332,
  differ 23, refused 0, timeouts_excluded 17`. `first_cause: match 5332,
  timeout/candidate 17, outcome/passed-to-failed 5, error/runner-problem 1`.

  Triage of the 23 listed ids (rechecked at `--timeout 120`, `.work/frontier/gate6-recheck`;
  18/23 match at 120 s; one further at 600 s `.work/frontier/selcli-recheck`):
  - 17 candidate watchdog timeouts at 30 s (`gnu-expand`, `gnu-rm`, `gnu-unexpand`,
    `syslog-limit`, `uu-touch`, `ci-changes` ×7, `stream-producers`, `test-selection-cli`,
    `within` ×3) — 16 match at 120 s, `test-selection-cli` matches at 600 s (slow
    argument-limit fixture). Recorded as load/infra, not claimed as regressions.
  - 4 runtime regressions owned by `regress-fix-runtime` (not this lane):
    `core/tests/test-uu-stdbuf.xsh::test_uu_stdbuf_permission`,
    `dev/tests/test-core-cases.xsh::test_corrupt_inputs_or_oracles_and_extra_cleanup_artifacts_reject`,
    `dev/tests/test-core-cases.xsh::test_extra_directories_and_other_entries_reject`,
    `tests/xsh/run-accept-stream-capture.xsh::test_process_stream_timeout_waits_for_pipe_writers_after_child_exits`.
  - 1 runner-problem row (`run-accept-stream-capture` pipe-writers, re-ran as
    passed-to-failed at 120 s, same runtime class).
- Targeted strict-v2 sweep on the top 20 Tier A target files (646 reference tests;
  before from `<MAIN>/.work/frontier/main-54b-run-a/frontier.tsv`, after
  `.work/frontier/checker-strict-targeted-final/run.json`): `problems: []`, elapsed
  37.8 s, `matched 299` (was 240), `differ 347` (was 406), `refused 0`,
  `timeouts_excluded 0`, **0 target regressions**; 59 target rows differ→match
  (bucket exit-status 154 differ→140 differ/14 match; text 83 differ→55 differ/28 match).
  Earlier run on `d3bf1588` (.work/frontier/checker-strict-targeted) matched 289 (was
  240), 49 target rows differ→match, 0 target regressions.

## Negative controls

- Invalid sources in `checker_strict_tests.blood` must reject with the named reference
  code (reserved `let if`, keyword labels, split `||`/`&&`, `then`, prefix `not`,
  `//`/`div`, mixed ordering/pattern tests, comparison chains, invalid pipeline
  holes, typed command commas, `cd`/`env` scope spellings, missing signatures,
  `fmt`/`glob` adjacency, slice errors, `retry ... on`, stream/fold/defer errors).
- Valid controls must accept: keyword-record labels/members, `not in`, parenthesized
  comparisons, `sort-by(desc: true) .`, `cd (dir) { }`, `env` previews/`run` flags,
  valid fold/view/list comprehensions, typed reads, value-context `f ?.name`, braced
  match arms, and the full suite (329/329).

## Gaps / deferred

- Lexer-owned diagnostics remain unchanged (out of this lane's files): unterminated
  regex literal `rx"abc` is still accepted by the candidate lexer, and some compound
  escape diagnostics differ. Tier A parser-diagnostics rows depending on those stay open.
- `xsht lint --fix` migration for `parse.stream-option-migration` is not implemented.
- Remaining checker wording/code gaps observed: bare command calls report
  `check.unresolved-call`/`check.unresolved-name` instead of
  `check.unresolved-proc-command` (`f (1)`, `f.field (1)`, `env foo`); ordered
  comparison of a parenthesized comparison reports `check.type-mismatch` instead of
  `check.operator-type`; `sort-by` with an unresolved callback type omits
  `check.stream-sort`; several secondary parse diagnostics counts differ
  (`| |`, `then`, `retry ... on`, keyword-label follow-ups) with the expected first
  code present; `check.list-splice-type`, `check.par-map-captured-write` and
  empty stage-call `check.block-params` remain uncovered.
- Four protected runtime ids (`test-uu-stdbuf`, `test-core-cases` ×2,
  `run-accept-stream-capture` pipe-writers) remain for `regress-fix-runtime`.
- Linux/musl/ELF qualification and a full (non-scoped) strict sweep were not run.

## Standards

`standards select --base a2b52ab7` selected `error-model`, `executable-contracts`,
`lifecycle-concurrency`, `typed-values`. Reviewed the diff directly (delegated worker):
no new retry/backoff policy, process lifecycle, or string-decided runtime control was
added; parser/checker diagnostics are compatibility text contracts matched to the
pinned reference; executable contracts are the seeded tests and oracle/frontier gates.
No must-fix findings; no unrelated cleanup performed.
