# Tier A checker 2 (`checker-strict`) — acceptance, exit-status and diagnostic parity

Scope: **macOS arm64 only** (`aarch64-apple-darwin`), shared offline campaign cache.
Reference authority is pinned Rust XSH at `6aa5a740ab1fb218bad6ec161c96edbfda9d99c8`
in `<MAIN>/.work/xsh-ref` with probes from `<MAIN>/.work/ref/{xsh,xsht}`. No BPOZ
source or harness was copied. No Linux/musl/ELF work was run or claimed.

## Inputs

| Input | Value |
| --- | --- |
| Base | `origin/main` `a2b52ab771a0f99aee03bbad191583b4ae045523` |
| Merged main | `origin/main` `e4d5dab102e8f08a2b0930fb0e44304e61e0460c` (merged before final gates) |
| Branch | `lane/tier-a-checker-strict` |
| Dev-store entry | identity `5e9418e7aad93f581ccfa2e62e9f1ac3c62b936e1dc39af84679fa0d7eeedb1c` (HIT) |
| stage4 sha256 | `c3ee21e946aedfb12469d5bb210bc942593ff98e915c6a04df65faba6e66e348` |
| Host | macOS arm64 (Darwin), shared offline cache |

Final binaries (`.work/chain/out`):

| Binary | Bytes | sha256 |
| --- | --- | --- |
| `xsh` | 3551760 | `8b8bb3db770fdf95eeff49f3e2f1cea22221e87fedc1555a6d677010c58d7180` |
| `xsht` | 4147473 | `6250dff7ab94ba258ebaad0d4ff0898f2d414976d42eabd1744a95135f98964d` |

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
    suppressed until the chain ends.
- `apps/bxsh/src/checker.blood` — checker rules/codes:
  - stream stages: `check.table-print`, `check.stream-sort` for list/map record keys,
    `check.stream-block-params` (one-parameter stages, two-parameter fold/reduce),
    `check.fold-seed` for untyped empty list fold seeds (including `init:`),
    `check.listcomp-iterator`, `check.listcomp-condition`, `check.mapcomp-iterator`;
  - `check.defer-control-flow` for `yield`/`return`/`break`/`continue` escaping a
    defer cleanup block;
  - restored protected rules broken by merged main: `process.signals` is allowed in
    pure functions, pure `time` reads (`millis`/`seconds`/`duration_compact`) do not
    require the `time` effect bound while `time.now` does, and `process.threads`
    returns `ProcessThread` (processed fields `owner_pid`/`thread_id`/`thread_name`)
    instead of `ProcessEntry`.
- `apps/bxsh/tests/checker_strict_tests.blood` (new, 4 tests) — positive accepts and
  negative controls for reserved words/keyword labels, parser operator/scope/run
  diagnostics, stream/fold/defer checker diagnostics, and reference probe rewrites.
- `apps/bxsh/tests/fail_closed_tests.blood`, `repomod_check_typing_tests.blood`,
  `frontier_parse_tests.blood`, `frontier_check2_tests.blood`,
  `repomod_cli_tests.blood` — expectations updated for the now-reference parser
  (`parse.pipeline-hole` at parse time, reserved `run` proc name, `parse.expected-ident`,
  `parse.expected-expression`). No check was weakened.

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
- After final fixes, the 76-case reference/candidate probe set reports **19/76**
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
- Targeted Tier A `frontier.py` before/after (top 20 Tier A target files, 237 rows
  in the two target buckets): see Gate results below.

## Gates

- Build (`sh bootstrap/buildlib-tasks build.xsh run apps/build`): `dev-store HIT`
  identity `5e9418e7…`, `bxsh.main` ok, `bxsht.main` ok, `bootstrap-macho` ok,
  total 166 s, rc 0; final binaries above.
- Stage4 check (fresh DB `.work/tmp/db-check-final2`,
  `BLOOD_NO_VERDICT_CACHE=1 BLOOD_OBJ_CACHE=0 BLOOD_STD_STORE=.work/chain/dev-std-store`):
  `ok: true`, **0 diagnostics**, packages `bxsh,bxsht,bytes,collections,formats,fsroot,hash,numeric,proc,time,unicode`.
- Stage4 test `bxsh` uncached fresh DB (`.work/tmp/db-test-final2`):
  picked **305**, executed **305**, cached 0, passed **305**, failed **0**, skipped
  **0**, refused **0** (base 301 + 4 new lane tests).
- S1 oracle (`scripts/oracle.py verify --sanitize-receipts`, `apps/bxsh/parity/selection.tsv`,
  `apps/bxsh/compat/reference/reference-set.json`): `pass: true`, problems `[]`,
  warnings `[]`, **7/7** match (`verify-s1.json`).
- x12a oracle (`x12a-selection.tsv`, `receipts/TRF-23/reference-set.json`): `pass: true`,
  problems `[]`, **2/2** match (`verify-x12a.json`).
- x10cli argv oracle (`x10cli-argv-selection.tsv`, `receipts/TRF-39/argv-reference-set.json`):
  `pass: true`, problems `[]`, **12/12** match (`verify-argv.json`).
- Protected-only landing gate (latest ratchet 5,355 protected ids, main checkout
  script):

```sh
python3 <MAIN>/scripts/frontier.py run \
  --candidate "$PWD/.work/chain/out/xsht" --candidate-xsh "$PWD/.work/chain/out/xsh" \
  --source <MAIN>/.work/xsh-ref \
  --reference-dir "$PWD/apps/bxsh/compat/reference/native" \
  --protected-baseline <MAIN>/apps/bxsh/compat/frontier/baseline.json \
  --timeout 30 --jobs 8 --memory-mb 1024 --out-dir "$PWD/.work/frontier/protected-gate"
```

  Result: **PENDING**.
- Targeted strict-v2 sweep on the top 20 Tier A target files (646 reference tests;
  before from `<MAIN>/.work/frontier/main-54b-run-a/frontier.tsv`, after
  `.work/frontier/checker-strict-targeted/run.json`): `problems: []`,
  elapsed 1218.5 s, `matched 289` (was 240), `differ 357` (was 406),
  `refused 0`, `timeouts_excluded 0`, **0 target regressions**; 49 target rows
  differ→match (13 `CLI/process exit-status mismatch`, 18 `CLI stdout/stderr text
  mismatch`, 2 `check.listcomp-iterator`, 2 `parse.expected-expression`,
  `check.table-print`, `check.defer-control-flow`, `parse.scope-command`,
  `parse.unsupported-integer-division`, `parse.comparison-chain`, `parse.not-prefix`,
  `parse.stream-option-migration`, `parse.expected-ident`, `lower.unsupported`).
  Bucket before/after on those files: exit-status 154 differ→141 differ/13 match;
  text 83 differ→61 differ/22 match.

## Negative controls

- Invalid sources in `checker_strict_tests.blood` must reject with the named reference
  code (reserved `let if`, keyword labels, split `||`/`&&`, `then`, prefix `not`,
  `//`/`div`, mixed ordering/pattern tests, comparison chains, invalid pipeline
  holes, typed command commas, `cd`/`env` scope spellings, missing signatures,
  `fmt`/`glob` adjacency, slice errors, `retry ... on`, stream/fold/defer errors).
- Valid controls must accept: keyword-record labels/members, `not in`, parenthesized
  comparisons, `sort-by(desc: true) .`, `cd (dir) { }`, `env` previews/`run` flags,
  valid fold/view/list comprehensions, typed reads, and the unmodified base suite
  (305/305).

## Gaps / deferred

- Lexer-owned diagnostics remain unchanged (out of this lane's files): unterminated
  regex literal `rx"abc` is still accepted by the candidate lexer, and some compound
  escape diagnostics differ. Tier A parser-diagnostics rows depending on those stay open.
- `xsht lint --fix` migration for `parse.stream-option-migration` is not implemented
  in `xsht_lint.blood` (which this lane does not own); the parse diagnostic itself
  matches the reference.
- Remaining checker wording/code gaps observed: bare command calls report
  `check.unresolved-call`/`check.unresolved-name` instead of
  `check.unresolved-proc-command` (`f (1)`, `f.field (1)`, `env foo`); ordered
  comparison of a parenthesized comparison reports `check.type-mismatch` instead of
  `check.operator-type`; `sort-by` with an unresolved callback type omits
  `check.stream-sort`; several secondary parse diagnostics counts differ
  (`| |`, `then`, `retry ... on`, keyword-label follow-ups) with the expected first
  code present; `check.list-splice-type`, `check.par-map-captured-write` and
  empty stage-call `check.block-params` remain uncovered.
- Linux/musl/ELF qualification and a full (non-scoped) strict sweep were not run.

## Standards

`standards select --base a2b52ab7` selected `error-model`, `executable-contracts`,
`lifecycle-concurrency`, `typed-values`. Reviewed the diff directly (delegated worker):
no new retry/backoff policy, process lifecycle, or string-decided runtime control was
added; parser/checker diagnostics are compatibility text contracts matched to the
pinned reference; executable contracts are the seeded tests and oracle/frontier gates.
No must-fix findings; no unrelated cleanup performed.
