# Frontier spawn/wait postfix binding lane

Scope: macOS arm64 (`aarch64-apple-darwin`, Darwin 27.3.0, macOS 27.3 build
26C62) only. This receipt covers the compatibility-frontier
`check.unknown-method` and `check.unknown-field` rows caused by `spawn`/`wait`
operand precedence. It is not platform qualification and makes no Linux, musl
or ELF claim. Production XSH, pins, locks, provenance, upstream snapshots,
scripts, library code and the frozen reference tree were not modified.

`<WT>` is the lane worktree, `<MAIN>` the main checkout and `<CACHE>` the
shared cache.

## Inputs

| Input | Value |
| --- | --- |
| Base main | `42213ad9` (`42213ad9027ec2b91e3bfaf7e9bf2b0da750fe43`) |
| Lane branch | `lane/spawn-postfix` |
| Compiler identity | `5e9418e7aad93f581ccfa2e62e9f1ac3c62b936e1dc39af84679fa0d7eeedb1c` (`dev-store HIT`) |
| Shared dev store entry | `<CACHE>/devbuild/entries/5e9418e7aad93f581ccfa2e62e9f1ac3c62b936e1dc39af84679fa0d7eeedb1c` |
| `stage4` SHA-256 | `c3ee21e946aedfb12469d5bb210bc942593ff98e915c6a04df65faba6e66e348` (45,679,059 B) |
| Sealed std-store `sysroot.k2` SHA-256 | `76653b87d6afc0ea716b385377d17257d6b012ccf1c10673d25b5f5ae229786a` |
| Built `xsh` | 1,995,280 B, SHA-256 `e67e1d8b4a572770e074df3ef56834106a878a5c814a7bb68014100a1a3248aa` (normalized `73ab3cef852bb31dfa12cf81a4b114467362f0d8ea8bbd4e26370a62ff3883fd`, content `c4a340f31ec77c838e426e32bf671a8132a2227dcca9ff3936f1ad06f38de6fc`) |
| Built `xsht` | 2,243,537 B, SHA-256 `cc079fbb151105789df235918ea0227aeedf26a9313b5eb54edd28837f21a9e6` (normalized `b7e595c6008e704a1fd930d46214b2c24cf8f5a5f61e906987188622d9965dbf`, content `93b28908f5273631d8262a041e5bd5e090a2c654b0e77805433dbeb6721ce99b`) |
| Frontier baseline | `apps/bxsh/compat/frontier/baseline.json` (strict-v1, protected 340 over 100 files) |

## Merged tree (origin/main `d42c4fca`)

`origin/main` advanced to `d42c4fca` (`chore(frontier): ratchet strict
protected baseline to 882 (runs 17-18)`), carrying `0d112410` (frontier-lower-a
merged with time-clocks) and `e6f6b996`. Merged `d42c4fca` into
`lane/spawn-postfix` in merge commit `de759680`; the merge had no conflict
regions (git auto-merged `checker.blood`; both sides verified intact:
`parse_postfix_after`/`parse_postfix_operand_without_question`, ProcessHandle
fields, `cancel` result, removed `NK_WAIT` `NK_QUESTION` shortcut, and
lower-a's `NK_TRY`/checker changes plus time-clocks evaluator/clock changes).
A follow-up commit adjusts the new lane test: after lower-a's `Result` inner
method dispatch, `let handle = spawn c; handle.cancel(...)` checks cleanly
(matching the reference) instead of `check.unknown-method`, so the test now
asserts that acceptance and keeps a `handle.nope` `check.unknown-field`
negative control.

Merged-tree inputs:

| Input | Value |
| --- | --- |
| Merged main | `d42c4fca` (merge commit `de759680`) |
| Compiler identity | `5e9418e7aad93f581ccfa2e62e9f1ac3c62b936e1dc39af84679fa0d7eeedb1c` (`dev-store HIT`) |
| `stage4` SHA-256 | `c3ee21e946aedfb12469d5bb210bc942593ff98e915c6a04df65faba6e66e348` (45,679,059 B) |
| Built `xsh` | 2,144,208 B, SHA-256 `87469bed227ef1f1c1ea8f9ee98368ed5e041c4554f28a7739a3989f1a968a13` (normalized `5d75d15e32388f5838c6b85ec73e5ea53332c09cc1d9bcae44278f51f3dc99d1`, content `617afa55c120a66e1005ba7f59c60dfd9ba6d97a10b30eac8b0e23f6f83dd324`) |
| Built `xsht` | 2,392,449 B, SHA-256 `f120474df180d96459002065f403007e71fb28a66ff8ee792304cb4a52b807b5` (normalized `1a38edaa90bf546ad101c7b4fe3eaac06a91a41cfa87b442aa6a49074f8f4f60`, content `197bfcf58aa3e949410e3dd1f264e744115594627c48685bde0f98bc2661ca2f`) |
| Frontier baseline | `apps/bxsh/compat/frontier/baseline.json` (strict-v1, protected **882** over **231** files, up from 340 over 100) |

Merged-tree gates:

| Gate | Command | Result |
| --- | --- | --- |
| Build | `sh bootstrap/buildlib-tasks build.xsh run apps/build` | `dev-store HIT 5e9418e7...`, `bxsh.main` and `bxsht.main` `ok:true`, wrapper ok (33 s total) |
| Workspace check | `stage4 --db <WT>/.work/chain/db-spawn-merged-check2 --json check` in `.work/chain/apps-ws` with `BLOOD_STD_STORE=<WT>/.work/chain/dev-std-store BLOOD_OBJ_CACHE=0` | `ok: true`, `diagnostics: []` (0 diagnostics), rc 0 |
| bxsh tests | `stage4 --db <WT>/.work/chain/db-spawn-merged-test2 --json test bxsh` with `BLOOD_NO_VERDICT_CACHE=1 BLOOD_OBJ_CACHE=0` | picked 167, executed 167, cached 0, passed 167, failed 0, skipped 0, refused 0, exit 0 (162 base + 5 new `frontier_spawn_postfix_*`) |
| S1 oracle | `python3 scripts/oracle.py verify --reference-dir <MAIN>/.work/ref --candidate-dir .work/chain/out --reference-record apps/bxsh/compat/reference/reference-set.json --build-record receipts/oracle/build/reference-build.json --receipt-dir .work/tmp/ov-m2-s1 --path-receipts-dir .work/tmp/ov-m2-s1/path --out .work/tmp/ov-m2-s1.json` | `pass: true`, `problems: []`, verdicts `{"match": 7}`, warnings `[]` |
| x12a oracle | same with `--selection apps/bxsh/parity/x12a-selection.tsv --reference-record receipts/TRF-23/reference-set.json` | `pass: true`, `problems: []`, verdicts `{"match": 2}` |
| x10cli argv oracle | same with `--selection apps/bxsh/parity/x10cli-argv-selection.tsv --reference-record receipts/TRF-39/argv-reference-set.json` | `pass: true`, `problems: []`, verdicts `{"match": 12}` |
| Protected strict-882 sweep | `python3 scripts/frontier.py run --candidate .work/chain/out/xsht --candidate-xsh .work/chain/out/xsh --source <MAIN>/.work/xsh-ref --reference-dir apps/bxsh/compat/reference/native --file <each of the 231 files from the 882 baseline> --baseline apps/bxsh/compat/frontier/baseline.json --jobs 4 --timeout 10 --memory-mb 512 --out-dir .work/frontier/spawn-postfix-protected-882` | 231 files / 2,561 tests, elapsed 79.4 s; matched **882**, refused 0, differ 1,679; protected count 882, matched **882**, regressed `[]`, problems `[]` |

The initial base (`42213ad9`) snapshot below is kept as recorded; the merged
tree above supersedes its gate numbers.

## Root cause and fix

Measured on main `42213ad9` (captain sweep `main-422-run-a`): 1,610 rows
refused at check with `Result[ProcessHandle, ProcessError]` as the receiver:
1,379 `check.unknown-method` `cancel` (37 files), 188 `check.unknown-field`
`pid` (13 files) and 43 `check.unknown-field` `argv` (1 file). The parser
parsed `spawn <expr>?` as `NK_SPAWN(NK_QUESTION(<expr>))` because the spawn
operand used `parse_postfix`, which consumed `?`; `wait <expr>?` had the same
shape. The spawn/wait result therefore stayed `Result[ProcessHandle,
ProcessError]` and later fields/methods failed at check. The pinned reference
parses `?` on the whole spawn/wait form (`(spawn <expr>)?`, `(wait <expr>)?`),
while the operand keeps `.`, `()` and `[]`.

- `apps/bxsh/src/parser.blood`
  - `Parser.parse_postfix_after` gained `allow_question: bool`; existing
    expression, pipeline-continuation and `parse_postfix` callers pass `true`.
  - New `Parser.parse_postfix_operand_without_question` parses a primary plus
    `.`, `()` and `[]` only; `spawn` (non-run form) and `wait` operands use it,
    so a following `?` and any chain after it (`.cancel()`, `.pid`, ...) apply
    to the `NK_SPAWN`/`NK_WAIT` node through the outer postfix parser.
  - `spawn run ...` and `run <expr>?` paths are unchanged.
- `apps/bxsh/src/checker.blood`
  - `ProcessHandle` record fields now match the reference:
    `pid: Int`, `command: Str`, `argv: List[Str]`, `detached: Bool`.
  - `ProcessHandle.cancel` types as `Result[Unit, ProcessError]`; its
    `signal: Str` and `kill_after: Int` (Duration) parameters are checked.
  - `NK_WAIT` no longer special-cases a `NK_QUESTION` child: `wait h?` is now
    `NK_QUESTION(NK_WAIT(h))` and unwraps `Result[Status, ProcessError]` to
    `Status`, while `wait (h?)` types as `Result[Status, ProcessError]` like
    the reference, and `wait hs?` unwraps to `List[Status]`.
  - `Status` field reads use the reference fixed fields
    (`ok`, `success`, `kind`, `segments`); field-style access to method names
    (`s.exit_code`, `s.exited_with`, `s.shell_code`, `s.signal_number`) is
    `check.unknown-field`, while calls (`s.exited_with(0)`,
    `s.exit_code()`, ...) keep their reference result types (`Bool` or
    `Result[Int, Error]`). The `Status` dispatch is ordered before the generic
    builtin-record branch so annotated `Status` values get the same fixed
    field set as `wait` results.

`lower.blood` was not changed: runtime `spawn`/`wait` lowering is still
unsupported on main, so successful checks now stop at
`lower.unsupported: unsupported construct NK_SPAWN/NK_WAIT: try/spawn/wait
forms are not lowered` (the expected later-stage bucket for this slice).

## Reference probes

Probe files in a scratch directory; commands:
`<MAIN>/.work/ref/xsht check --format json <FILE>` and
`<WT>/.work/chain/out/xsht check --format json <FILE>`.

Findings, all matching the reference where applicable:

| Shape | Reference | Candidate |
| --- | --- | --- |
| `spawn process.command_argv(...)?` + `defer h.cancel(kill_after: 100ms)` | no diagnostics | no check diagnostics; `lower.unsupported NK_SPAWN` |
| `spawn c?` assigned to `ProcessHandle`, then `.pid`/`.argv`/`.cancel(...)`/`?` | accepted | accepted (check), `lower.unsupported NK_SPAWN` |
| `wait h?` assigned to `Status`; `wait h?.exited_with(0)` | accepted | accepted (check), `lower.unsupported NK_SPAWN`/`NK_WAIT` |
| `wait hs?` assigned to `List[Status]` | accepted | accepted |
| `wait (h?)` assigned to `Result[Status, ProcessError]` | accepted | accepted |
| `spawn run echo hi?` assigned to `ProcessHandle` | accepted | accepted |
| `(spawn c)?` | `check.redundant-parens` only | accepted (candidate has no redundant-parens rule; `lower.unsupported NK_SPAWN`) |
| `spawn c` assigned to `ProcessHandle` | `check.type-mismatch` | `check.type-mismatch` |
| `wait (h?)` assigned to `Status` | `check.type-mismatch` | `check.type-mismatch` |
| `s.exit_code` field read on `Status` | `check.unknown-field` | `check.unknown-field` |
| `s.exited_with(0)` / `s.shell_code()` on `Status` | accepted (`Bool` / `Result[Int, Error]`) | accepted |

Full sanitized probe capture:

```
### spawn_question.xsh
> proc main() {
>   let h = spawn process.command_argv("cat", ["cat"], ".", {}, b"", "o.txt", "e.txt", timeout: 5s)?
>   defer h.cancel(kill_after: 100ms)
> }
-- reference:
-- candidate:
{"code":"lower.unsupported","severity":"error","message":"unsupported construct NK_SPAWN: try/spawn/wait forms are not lowered","file":"spawn_question.xsh","start_line":2,"start_column":11,"end_line":2,"end_column":98,"labels":[{"style":"primary","file":"spawn_question.xsh","start_line":2,"start_column":11,"end_line":2,"end_column":98,"text":"try/spawn/wait forms are not lowered"}],"notes":[],"helps":[],"fixes":[]}
### spawn_field_chain.xsh
> proc t(c: Command) [process, error] {
>   let pid: Int = spawn c?.pid
>   let argv: List[Str] = spawn c?.argv
>   let unit: Unit = spawn c?.cancel(kill_after: 100ms)?
> }
-- reference:
-- candidate:
{"code":"lower.unsupported","severity":"error","message":"unsupported construct NK_SPAWN: try/spawn/wait forms are not lowered","file":"spawn_field_chain.xsh","start_line":2,"start_column":18,"end_line":2,"end_column":25,"labels":[{"style":"primary","file":"spawn_field_chain.xsh","start_line":2,"start_column":18,"end_line":2,"end_column":25,"text":"try/spawn/wait forms are not lowered"}],"notes":[],"helps":[],"fixes":[]}
### wait_question.xsh
> proc main() [process, error] {
>   let h = spawn run true?
>   let st: Status = wait h?
>   assert st.exited_with(0)
> }
-- reference:
-- candidate:
{"code":"lower.unsupported","severity":"error","message":"unsupported construct NK_SPAWN: try/spawn/wait forms are not lowered","file":"wait_question.xsh","start_line":2,"start_column":11,"end_line":2,"end_column":25,"labels":[{"style":"primary","file":"wait_question.xsh","start_line":2,"start_column":11,"end_line":2,"end_column":25,"text":"try/spawn/wait forms are not lowered"}],"notes":[],"helps":[],"fixes":[]}
### wait_field_chain.xsh
> proc t(h: ProcessHandle) [process, error] {
>   let ok: Bool = wait h?.exited_with(0)
> }
-- reference:
-- candidate:
{"code":"lower.unsupported","severity":"error","message":"unsupported construct NK_WAIT: try/spawn/wait forms are not lowered","file":"wait_field_chain.xsh","start_line":2,"start_column":18,"end_line":2,"end_column":24,"labels":[{"style":"primary","file":"wait_field_chain.xsh","start_line":2,"start_column":18,"end_line":2,"end_column":24,"text":"try/spawn/wait forms are not lowered"}],"notes":[],"helps":[],"fixes":[]}
### spawn_parens.xsh
> proc t(c: Command) [process, error] {
>   let h: ProcessHandle = (spawn c)?
> }
-- reference:
{"code":"check.redundant-parens","severity":"error","message":"parentheses do not change how this expression parses","file":"spawn_parens.xsh","start_line":2,"start_column":26,"end_line":2,"end_column":35,"labels":[{"style":"primary","file":"spawn_parens.xsh","start_line":2,"start_column":26,"end_line":2,"end_column":35,"text":"remove these parentheses"}],"notes":[],"helps":["remove the parentheses"],"fixes":[{"message":"remove the parentheses","file":"spawn_parens.xsh","start_line":2,"start_column":26,"end_line":2,"end_column":35,"start_offset":63,"end_offset":72,"replacement":"spawn c"}]}
-- candidate:
{"code":"lower.unsupported","severity":"error","message":"unsupported construct NK_SPAWN: try/spawn/wait forms are not lowered","file":"spawn_parens.xsh","start_line":2,"start_column":27,"end_line":2,"end_column":34,"labels":[{"style":"primary","file":"spawn_parens.xsh","start_line":2,"start_column":27,"end_line":2,"end_column":34,"text":"try/spawn/wait forms are not lowered"}],"notes":[],"helps":[],"fixes":[]}
### spawn_run_question.xsh
> proc t() [process, error] {
>   let h: ProcessHandle = spawn run echo hi?
> }
-- reference:
-- candidate:
{"code":"lower.unsupported","severity":"error","message":"unsupported construct NK_SPAWN: try/spawn/wait forms are not lowered","file":"spawn_run_question.xsh","start_line":2,"start_column":26,"end_line":2,"end_column":43,"labels":[{"style":"primary","file":"spawn_run_question.xsh","start_line":2,"start_column":26,"end_line":2,"end_column":43,"text":"try/spawn/wait forms are not lowered"}],"notes":[],"helps":[],"fixes":[]}
### wait_paren_question.xsh
> proc t(h: ProcessHandle) [process, error] {
>   let pending: Result[Status, ProcessError] = wait (h?)
> }
-- reference:
-- candidate:
{"code":"lower.unsupported","severity":"error","message":"unsupported construct NK_WAIT: try/spawn/wait forms are not lowered","file":"wait_paren_question.xsh","start_line":2,"start_column":47,"end_line":2,"end_column":56,"labels":[{"style":"primary","file":"wait_paren_question.xsh","start_line":2,"start_column":47,"end_line":2,"end_column":56,"text":"try/spawn/wait forms are not lowered"}],"notes":[],"helps":[],"fixes":[]}
### spawn_no_question.xsh
> proc t(c: Command) [process, error] {
>   let h: ProcessHandle = spawn c
> }
-- reference:
{"code":"check.type-mismatch","severity":"error","message":"type mismatch","file":"spawn_no_question.xsh","start_line":2,"start_column":26,"end_line":2,"end_column":33,"labels":[{"style":"primary","file":"spawn_no_question.xsh","start_line":2,"start_column":26,"end_line":2,"end_column":33,"text":"expected ProcessHandle, found Result[ProcessHandle, ProcessError]"}],"notes":[],"helps":["unwrap it with `?` (propagate), `?? fallback` (recover), or `match`"],"fixes":[]}
-- candidate:
{"code":"check.type-mismatch","severity":"error","message":"type mismatch","file":"spawn_no_question.xsh","start_line":2,"start_column":26,"end_line":2,"end_column":33,"labels":[{"style":"primary","file":"spawn_no_question.xsh","start_line":2,"start_column":26,"end_line":2,"end_column":33,"text":"expected ProcessHandle, found Result[ProcessHandle, ProcessError]"}],"notes":[],"helps":[],"fixes":[]}
### wait_paren_status.xsh
> proc t(h: ProcessHandle) [process, error] {
>   let st: Status = wait (h?)
> }
-- reference:
{"code":"check.type-mismatch","severity":"error","message":"type mismatch","file":"wait_paren_status.xsh","start_line":2,"start_column":20,"end_line":2,"end_column":29,"labels":[{"style":"primary","file":"wait_paren_status.xsh","start_line":2,"start_column":20,"end_line":2,"end_column":29,"text":"expected Status, found Result[Status, ProcessError]"}],"notes":[],"helps":["unwrap it with `?` (propagate), `?? fallback` (recover), or `match`"],"fixes":[]}
-- candidate:
{"code":"check.type-mismatch","severity":"error","message":"type mismatch","file":"wait_paren_status.xsh","start_line":2,"start_column":20,"end_line":2,"end_column":29,"labels":[{"style":"primary","file":"wait_paren_status.xsh","start_line":2,"start_column":20,"end_line":2,"end_column":29,"text":"expected Status, found Result[Status, ProcessError]"}],"notes":[],"helps":[],"fixes":[]}
### status_fields.xsh
> proc t(s: Status) {
>   let a: Bool = s.exited_with(0)
>   let b: Result[Int, Error] = s.shell_code()
>   let c = s.exit_code
> }
-- reference:
{"code":"check.unknown-field","severity":"error","message":"unknown field `exit_code` on Status","file":"status_fields.xsh","start_line":4,"start_column":11,"end_line":4,"end_column":22,"labels":[{"style":"primary","file":"status_fields.xsh","start_line":4,"start_column":11,"end_line":4,"end_column":22,"text":"Status has no field `exit_code`"}],"notes":[],"helps":[],"fixes":[]}
-- candidate:
{"code":"check.unknown-field","severity":"error","message":"unknown field `exit_code` on Status","file":"status_fields.xsh","start_line":4,"start_column":11,"end_line":4,"end_column":22,"labels":[{"style":"primary","file":"status_fields.xsh","start_line":4,"start_column":11,"end_line":4,"end_column":22,"text":"unknown field"}],"notes":[],"helps":[],"fixes":[]}
```

## Tests

`apps/bxsh/tests/frontier_spawn_postfix_tests.blood` (new, 5 tests):
positive check of `spawn c?` handle fields/methods, `wait h?`/`wait hs?`,
`wait h?.exited_with(0)`, `wait (h?)` as `Result[Status, ProcessError]`,
`spawn run true?`, `spawn c?.cancel(...)` chains, and `Status` fields/methods;
negative controls for wrong field/method result types, missing `?` on spawn,
`wait` on a non-handle (`check.wait-target`), `wait (h?)` assigned to `Status`
(`check.type-mismatch`), and field-style `Status` method names
(`check.unknown-field`); plus a check-passes-then-lower-rejects control
(`lower.unsupported` `NK_SPAWN` and `NK_WAIT`).

## Gates

All commands from `<WT>` with `XDG_CACHE_HOME=<CACHE>`,
`TRANSFUSION_CACHE=<CACHE>`, `HOME=<WT>/.work/home`, `TMPDIR=<WT>/.work/tmp`,
`BLOOD_COLOR=never`.

| Gate | Command | Result |
| --- | --- | --- |
| Build | `sh bootstrap/buildlib-tasks build.xsh run apps/build` | `dev-store HIT 5e9418e7...`, `bxsh.main` and `bxsht.main` `ok:true`, wrapper ok (35 s total) |
| Workspace check | `stage4 --db <WT>/.work/chain/db-spawn-check --json check` in `.work/chain/apps-ws` with `BLOOD_STD_STORE=<WT>/.work/chain/dev-std-store BLOOD_OBJ_CACHE=0` | `ok: true`, `diagnostics: []` (0 diagnostics), rc 0 |
| bxsh tests | `stage4 --db <WT>/.work/chain/db-spawn-test --json test bxsh` with `BLOOD_NO_VERDICT_CACHE=1 BLOOD_OBJ_CACHE=0` | picked 158, executed 158, cached 0, passed 158, failed 0, skipped 0, refused 0, exit 0 (153 base tests + 5 new `frontier_spawn_postfix_*`) |
| S1 oracle | `python3 scripts/oracle.py verify --reference-dir <MAIN>/.work/ref --candidate-dir .work/chain/out --reference-record apps/bxsh/compat/reference/reference-set.json --build-record receipts/oracle/build/reference-build.json --receipt-dir .work/tmp/ov-spawn-s1 --path-receipts-dir .work/tmp/ov-spawn-s1/path --out .work/tmp/ov-spawn-s1.json` | `pass: true`, `problems: []`, verdicts `{"match": 7}`, warnings `[]` |
| x12a oracle | same with `--selection apps/bxsh/parity/x12a-selection.tsv --reference-record receipts/TRF-23/reference-set.json` | `pass: true`, `problems: []`, verdicts `{"match": 2}` |
| x10cli argv oracle | same with `--selection apps/bxsh/parity/x10cli-argv-selection.tsv --reference-record receipts/TRF-39/argv-reference-set.json` | `pass: true`, `problems: []`, verdicts `{"match": 12}` |
| Protected strict-340 sweep | `python3 scripts/frontier.py run --candidate .work/chain/out/xsht --candidate-xsh .work/chain/out/xsh --source <MAIN>/.work/xsh-ref --reference-dir apps/bxsh/compat/reference/native --file <each of the 100 protected files> --baseline apps/bxsh/compat/frontier/baseline.json --jobs 4 --timeout 10 --memory-mb 512 --out-dir .work/frontier/spawn-postfix-protected` | 100 files / 1,024 tests, elapsed 83.6 s; matched **380**, refused 0, differ 644; protected count 340, matched **340**, regressed `[]`, problems `[]` |

## Frontier measurement

### Targeted affected-files sweep (48 files, 1,610 tests)

Affected files are the files named by the 1,610 main `42213ad9` rows whose
first cause was `Result[ProcessHandle, ProcessError]` (37 `cancel` files plus
the `pid`/`argv` files; 48 files total). Command:

```
python3 scripts/frontier.py run --candidate .work/chain/out/xsht \
  --candidate-xsh .work/chain/out/xsh --source <MAIN>/.work/xsh-ref \
  --reference-dir apps/bxsh/compat/reference/native \
  $(awk '{printf "--file %s ", $0}' .work/tmp/affected-files.txt) \
  --jobs 4 --timeout 10 --memory-mb 512 \
  --out-dir .work/frontier/spawn-postfix-affected-nobaseline
```

Result: rc 0, elapsed 411.9 s, scope 48 files / 1,610 tests; `problems: []`;
counts matched 0, refused 1,610, differ 0. First-cause movement on those
1,610 rows:

| First cause | Before (main `42213ad9`) | After |
| --- | ---: | ---: |
| `refused/check.unknown-method` (`cancel` on Result) | 1,379 | **0** |
| `refused/check.unknown-field` (`pid`/`argv` on Result) | 231 | **0** |
| `refused/check.unknown-field` (other) | 0 | 15 (`handle` in record literal, pre-existing) |
| `refused/lower.unsupported` | 0 | 1,431 (893 `NK_SPAWN`, 531 `NK_CALL` std module call, 7 `NK_PIPE`) |
| `refused/check.type-mismatch` | 0 | 101 |
| `refused/check.display-conversion` | 0 | 45 |
| `refused/check.slice-type` | 0 | 18 |

The 15 remaining `check.unknown-field` rows are `unknown field 'handle' in
record literal` in `core/tests/test-nsenter.xsh` and
`core/tests/test-util-linux-storage-regressions.xsh`, unrelated to
`ProcessHandle`. No `Result[ProcessHandle, ProcessError]` receiver row remains
in these 48 files.

### Full strict sweep (1,235 files, 17,829 tests)

```
python3 scripts/frontier.py run --candidate .work/chain/out/xsht \
  --candidate-xsh .work/chain/out/xsh --source <MAIN>/.work/xsh-ref \
  --reference-dir apps/bxsh/compat/reference/native \
  --baseline apps/bxsh/compat/frontier/baseline.json \
  --jobs 4 --timeout 10 --memory-mb 512 \
  --out-dir .work/frontier/spawn-postfix-full
```

Result: rc 0, elapsed 1,137.1 s, complete full scope 1,235 files / 17,829
tests; `problems: []`; counts matched 684, refused 14,350, differ 2,795;
protected count 340, matched **340**, regressed `[]`.

Before (`main-422-run-a` on main `42213ad9`) vs after (this lane):

| First cause | Before | After |
| --- | ---: | ---: |
| matched | 684 | 684 |
| `refused/lower.unsupported` | 9,235 | 10,784 |
| `outcome/passed-to-failed` | 2,743 | 2,743 |
| `refused/check.type-mismatch` | 2,314 | 2,310 |
| `refused/check.unknown-method` | 1,427 | **48** |
| `refused/check.display-conversion` | 595 | 640 |
| `refused/check.unknown-field` | 350 | **134** |
| `refused/check.unresolved-call` | 145 | 145 |
| `refused/check.unresolved-name` | 92 | 92 |
| `refused/check.slice-type` | 69 | 87 |
| `refused/check.wait-target` | 13 | **0** |
| other causes (unchanged) | 162 | 162 |

The 48 remaining `check.unknown-method` rows are the unrelated
`unknown method 'call' on Fn[Result[Str, Error]]` rows. The 134 remaining
`check.unknown-field` rows are `handle` on Server (61), `child`/`handle` in
record literals (49), `handle` in record literals exposed from the affected
files (15) and `items` on List[Int] (9); none names
`Result[ProcessHandle, ProcessError]`.

### Protected scope

`main-422-run-a` on the same 100 protected files: 1,024 tests, matched 380,
refused 0, differ 644 (protected 340/340). After this lane: identical 380
matched / 644 differ and protected 340/340 with `regressed: []`,
`problems: []`.

## Standards gate

`standards select --base 42213ad9` selected `executable-contracts`,
`lifecycle-concurrency` and `typed-values`; reviewed directly against the
changed diff as a delegated lane worker:

- `executable-contracts`: the new `frontier_spawn_postfix_tests.blood` file is
  the executable contract with positive and negative controls; no prose
  authority was added.
- `lifecycle-concurrency`: skip. The trigger is the literal `spawn` keyword in
  parser/test text; no task or process lifecycle is added or changed.
- `typed-values`: no new free-form decisions. The method-dispatch string
  comparisons added (`recv == "ProcessHandle"`, `member == "cancel"`) follow
  the checker's existing receiver/method-name dispatch table; converting that
  table to enums is an existing-file follow-up outside this lane.

## Files changed

- `apps/bxsh/src/parser.blood`
- `apps/bxsh/src/checker.blood`
- `apps/bxsh/tests/frontier_spawn_postfix_tests.blood`
- `receipts/spawn-postfix/README.md`


## Gaps / deferred

- Runtime `spawn`/`wait` lowering is still unsupported (main behavior):
  these forms now check and stop at `lower.unsupported` `NK_SPAWN`/`NK_WAIT`.
  A runtime/lowering lane must implement them before any affected test can
  match at execution.
- Reference `check.redundant-parens` is not implemented in the candidate:
  `(spawn c)?` and `spawn (c)?` are accepted by the candidate (and reach
  `lower.unsupported`) while the reference reports only that rule for them.
- Reference implicit `Result` method propagation on merged main (`d42c4fca`)
  now matches for methods via lower-a's inner-method dispatch (`(spawn
  c).cancel()`, `(wait h).exited_with(0)` check like the reference).
  Implicit `Result` *field* propagation remains a gap: candidate reports
  `check.unknown-field` (`pid` on `Result[ProcessHandle, ProcessError]`),
  while reference propagates and accepts `(spawn c).pid`. No frozen test in
  the targeted 48 files needs it.
- `Status.usage()` still returns `Any` in the candidate (the reference types it
  `Result[ChildUsage, Error]`); `ChildUsage` field typing is not in this slice.
- A field-style `Status` method access is rejected as `check.unknown-field`
  with a short label (`unknown field`) rather than the reference's
  `Status has no field ...` label text; the diagnostic code matches.
- `spawn c ? .pid` (space between `?` and `.`) is accepted by the candidate
  while the reference's trailing statement-`?` rule rejects that spacing;
  ordinary `spawn c?.pid` and `spawn c ?` forms match.
- macOS arm64 only; no Linux/musl/ELF qualification was run or claimed.
