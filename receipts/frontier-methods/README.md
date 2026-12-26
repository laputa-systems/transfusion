# Frontier methods lane — standard methods, variants and module APIs

Scope: macOS arm64 (`aarch64-apple-darwin`) only. This receipt covers the
compatibility-frontier `check.unknown-method`, `check.unknown-module-api`,
`check.unknown-variant`, `check.unknown-field`, `check.not-callable` and
`check.require-target` slices after the merged frontier-types and
frontier-names work, not platform qualification. Production XSH and the frozen
reference source `<MAIN>/.work/xsh-ref` were not modified.

`<WT>` is the lane worktree, `<CACHE>` the shared cache, `<MAIN>` the main
checkout. The lane started from `origin/main`
`daf342f639969cc148eab3852b2d8007c8e71986` and was later merged with
`origin/main` `4478606c53f91ed23bca4ce4c560f84e03931abe` (PR #46 audit, #47
frontier-check2, #48 frontier-eval, v0.0.22 promotion) in merge commit
`80c2c43c`.

## Merged-tree update (`origin/main` `4478606c`, identity `5e9418e7`)

Merge commit `80c2c43c` resolved seven conflict regions in
`apps/bxsh/src/checker.blood` keeping main's merged checker work and this
lane's changes:

- record literal spread fields (took main's spread-field handling);
- `std_method_result`: kept main's Str/Path-methods union and `ty_result_*`
  helpers together with this lane's Int/Float, RelPath, NonEmpty and Bytes
  entries;
- `method_call` dispatch: this lane's inventory-based `std_method_lookup`
  (including Path -> Str fallback and Option inner forwarding) with main's
  `CK_CALL_METHOD_NATIVE` tagging;
- `std_call` / `std_module_result`: kept main's `std_module_has_runtime` and
  `CK_CALL_MODULE` dispatch plus this lane's `std_module_arg_type`
  (`fs.executable`, `error.failure`, archive enum arguments);
- `std_method_arg_type` and `ty_result_*` helpers both kept;
- remaining conflicts (narrowing facts, patterns, module APIs) auto-merged or
  kept both sides.

Follow-up commit `9d08adf0` typed `process.which` as `Result[Path, Error]`
(was `Result[Str, Error]`, which left 4 `is_file`/`is_symlink`/`name`
unknown-method rows in `path_sinks_argv.xsh`), `Bytes.slice` as `Bytes` (was
`Result[Bytes, Error]`, which broke `ethtool_decode.xsh`/`syslog_kmsg.xsh`
byte chains), and resolved module-qualified error-family constructors
(`stages.StageError.MissingTool(...)`, `helper.HelperError.Bad(...)`).

Final merged-tree build (`dev-apps-build`, `dev-store HIT` identity
`5e9418e7aad93f581ccfa2e62e9f1ac3c62b936e1dc39af84679fa0d7eeedb1c`):

| Input | Value |
| --- | --- |
| Merged main | `4478606c53f91ed23bca4ce4c560f84e03931abe` |
| Compiler identity | `5e9418e7aad93f581ccfa2e62e9f1ac3c62b936e1dc39af84679fa0d7eeedb1c` |
| Shared dev store | `<CACHE>/devbuild/entries/5e9418e7aad93f581ccfa2e62e9f1ac3c62b936e1dc39af84679fa0d7eeedb1c` (`dev-store HIT`) |
| Built `xsh` | 1,465,792 B, SHA-256 `668da47d11cba2b1ac31beacd3cb811901596c5b09715d7a5ef87fb67207b8d6` |
| Built `xsht` | 1,713,841 B, SHA-256 `60e6da3c93879c2e271221e2c1a60e7e4b6a4074059f3b821a2745d6f45078d6` |
| Frontier baseline | `apps/bxsh/compat/frontier/baseline.json` (protected 610 on main `daf342f6`, 199 files) |
| Merge/fix commits | `80c2c43c` merge `origin/main`; `9d08adf0` `fix(bxsh): type process.which, Bytes.slice and module error constructors` |

Merged-tree gates (same commands as below, fresh DBs `db-merge-check` /
`db-merge-test`):

- `dev-apps-build`: `dev-store HIT 5e9418e7...`, both builds `ok:true`, 0
  diagnostics, wrapper ok.
- `stage4 --json check`: `ok: true`, `diagnostics: []`.
- `stage4 --json test bxsh` uncached: **picked 79, executed 79, cached 0,
  passed 79, failed 0, skipped 0, refused 0**, exit 0 (61 pre-existing + 3
  frontier_types + 3 frontier_names + 2 frontier_check2 + 5 frontier_eval + 5
  frontier_methods).
- S1 oracle: first run returned `candidate-setup-error` for
  `s1-host-service` (transient); clean retry with fresh receipt dir returned
  `pass: true`, `problems: []`, verdicts `{"match": 7}`.
- x12a parity oracle: `pass: true`, `problems: []`, verdicts `{"match": 2}`.

Merged-tree check-diagnostic scan (all 1,235 reference files, first-file
weighted by test bodies) after final build: `check.unknown-method` 0,
`check.unknown-module-api` 0, `check.unknown-variant` 0,
`check.unknown-field` 9 (parser record-shorthand `items`), `check.not-callable`
0, `check.require-target` 0.

Full frontier sweep on the merged tree (`.work/frontier/methods-full`, command
as below, `--baseline apps/bxsh/compat/frontier/baseline.json`): elapsed
683.9 s, complete full scope 1,235 files / 17,829 tests; counts matched
**937** (890 passed + 46 failed + 1 timed_out), refused 10,311, differ 6,581;
protected **count 610, matched 610, regressed `[]`**, problems `[]`.

Before (main `4478606c`, PR #47/#48 merged) vs after (this merged lane) on the
same frozen frontier (first-cause test counts; before from main's merged
frontier state, after from `.work/frontier/methods-full/run.json`):

| first cause | before on main | after |
| --- | ---: | ---: |
| matched | 815 | **937** |
| `refused/check.unknown-method` | 788 | **0** |
| `refused/check.unknown-module-api` | 1,200 | **0** |
| `refused/check.unknown-variant` | 449 | **0** |
| `refused/check.unknown-field` | 199 | **9** |
| `refused/check.not-callable` | 50 | **0** |
| `refused/check.require-target` | 12 | **0** |

The 9 remaining `check.unknown-field` rows are `items` on `List[Int]` in
`tests/xsh/shared-list-values.xsh` (parser record-shorthand gap below).

Initial `daf342f6` before/after (check-diagnostic scan) for reference:
`check.unknown-method` 722 -> 0, `check.unknown-module-api` 900 -> 0,
`check.unknown-variant` 481 -> 0, `check.unknown-field` 177 -> 9,
`check.not-callable` 50 -> 0, `check.require-target` 12 -> 0.

## Inputs (initial `daf342f6` lane work)

| Input | Value |
| --- | --- |
| Base main | `daf342f6` (no merge from `origin/main` was needed) |
| Compiler identity | `6b2ddd248b46432b8963289ab38ba552fe9b0e332ca375b7b29b043523e1a7b5` |
| Shared dev store | `<CACHE>/devbuild/entries/6b2ddd248b46432b8963289ab38ba552fe9b0e332ca375b7b29b043523e1a7b5` (`dev-store HIT`) |
| `stage4` SHA-256 | `c3ee21e946aedfb12469d5bb210bc942593ff98e915c6a04df65faba6e66e348` (45,679,059 B) |
| Sealed std-store manifest SHA-256 | `345972e6124c3c35dcfa9df5095890a7af920673349419a5362148a933efc83d` |
| Host | macOS arm64 (`Darwin/arm64`) |
| Built `xsh` | 1,266,400 B, SHA-256 `19abb891e2be09574120ebf0b1464cbdd84cd4015947a0f9c9866b4fec993e98` |
| Built `xsht` | 1,531,137 B, SHA-256 `931bfa4e70bf7439da5eec648b7fe59c26f13ec79328e50923101c2974ac7c2c` |
| Frontier baseline | `apps/bxsh/compat/frontier/baseline.json` (protected 486 on main `48edd20`) |
| Feature commits | `c63cda864a7eb0482c845925e5a7f4e5d1703124` `feat(bxsh): resolve standard methods, variants and module APIs`; `c3fc1a910f0a1080c53e316b737e4a31d60b6044` `fix(bxsh): narrow nullable bindings with checker facts` |

## Before distribution — full sweep (`.work/frontier/methods-before`)

Command:

```sh
python3 scripts/frontier.py run \
  --candidate .work/chain/out/xsht --candidate-xsh .work/chain/out/xsh \
  --source <MAIN>/.work/xsh-ref --reference-dir apps/bxsh/compat/reference/native \
  --jobs 2 --timeout 10 --memory-mb 512 \
  --baseline apps/bxsh/compat/frontier/baseline.json \
  --out-dir .work/frontier/methods-before
```

Result: elapsed 1,598.4 s, complete full scope (1,235 files / 17,829 tests);
counts matched 610 (579 passed + 31 failed), refused 11,394, differ 5,825;
protected 486/486 matched, `regressed: []`, problems `[]`.

Target first causes from `run.json` / `frontier.tsv` in that sweep:

| first cause | tests | files |
| --- | ---: | ---: |
| `refused/check.unknown-method` | 722 | 49 |
| `refused/check.unknown-module-api` | 900 | 61 |
| `refused/check.unknown-variant` | 481 | 31 |
| `refused/check.unknown-field` | 177 | 4 |
| `refused/check.not-callable` | 50 | 6 |
| `refused/check.require-target` | 12 | 2 |

Detail clusters (tests weighted by file test-body count; direct
`xsht check --format json` scan of all 1,235 reference files agrees on the
file-level first diagnostic for every target file):

- `check.unknown-method` (722): `clear_bits` on Int 283, `bit_and` on Int 68,
  `require` on Option[Any] 57, `require` on Path 45, `float` on Int 42,
  `trim` on Option[Str] 30, `require` on Record 27, `require` on List[Path] 25,
  `values` on Record 21, `get` on Int 18, `format_number` on Int 15,
  `first` on List[Str] 13, `require` on List[Any] 13, `bit_or` on Int 10,
  `require_exact` on ExactnessLeaf 10, `require` on Plain 9,
  `bit_and` on Option[Int] 8, `display` on RelPath 8, `format` on Int 6,
  `upper` on Option[Str] 5, `usage` on Status 5, `decode_lossy` on Str 2,
  `require` on Map[Str, Any] 2.
- `check.unknown-module-api` (900): 61 modules' record constructors, enum
  variants and callable top-level `let` members (`machine.Timing` 58,
  `util_linux.Runtime` 57, `target_policy.Aarch64` 47, `uu.Scene` 38,
  `metrics.Report` 38, `measurement.ProcessRow` 37, `machine.Lease` 32,
  `focused.Runtime` 31, `core_bench.Invocation` 29, `measure.Entry` 28, and
  51 more member names).
- `check.unknown-variant` (481): `Observed` 154, `Dns` 40, `Tar` 37,
  `Linux` 31, `Write` 31, `DuplicateOption` 24, `Pressed` 18,
  `Unsupported` 18, `NotSubmitted` 15, `Valid` 14, `Submitted` 14,
  `Complete` 10, `Warming` 9, `Xz` 8, `Message` 7, `Truncated` 7,
  `MessageQueues` 6, `Signaled` 6, `Crabc` 6, `Unavailable` 5, `Directory` 5,
  `Dev` 4, `Cpu` 4, `Pi` 3, `BoundLease` 3, `Ansi16` 2.
- `check.unknown-field` (177): `parent` on Path 158 (2 files), `size` on Str
  10, `items` on List[Int] 9.
- `check.not-callable` (50): 50 `expression is not callable` across 6 files
  (stage placeholder calls `.len()`/`.trim()`/`.starts_with()` and lowercase
  variant constructors `.invalid(...)`/`.refused(...)`).
- `check.require-target` (12): `tests/xsh/inferred-require.xsh` 11 tests,
  `core/tests/test-util-linux-race-boundaries.xsh` 1 test.

## What changed

`apps/bxsh/src/checker.blood` only (plus the new test file):

- Builtin standard family tables registered before name resolution: the 13
  payload-free enums from the pinned registry (`archive.Format/Compression/
  Collision/Links/Special/Modes/Ownership/EntryKind`, `ssh.Certainty`,
  `sqlite.OpenMode/TransactionMode`, `fs.Durability`, `net.Shutdown`) and the
  builtin error families (`ProcessError`, `NetError`, `CodecError`,
  `ArchiveError`, `SshError`, `SqliteError`) with their variants and fields
  (messages, optional status/format/path/line/column/offset/value_path/code,
  ssh certainty). `std_qualified_type` and named-type resolution return the
  real family type instead of `Any`/record shells.
- Variant resolution: `.Variant` uses the expected type first (family, option
  family, result ok family) and then a payload-free-preferring unique global
  variant lookup; qualified patterns resolve current-module, builtin,
  global/suffix family, used-module alias and expected-family variants; module
  member values resolve enum variants as well as consts, functions and
  top-level `let`s.
- Module API: module-qualified record constructors, variant constructors and
  callable exported top-level `let` values resolve in calls; module member
  values resolve record/variant/const/let/fn members. Local and builtin
  error-family constructors and patterns resolve without requiring `use`.
- Standard method surface: receiver dispatch uses the pinned API inventory for
  Int and Float (Int/Float methods overlap on the shared Int representation),
  Str, Bytes, Path, RelPath (RelPath methods plus Path methods; parent/normalize
  preserve RelPath), List/NonEmpty, Map, Regex, Result, Status, records named
  by inventory receivers (FsRoot, Digest, EnvPathList, ProcessHandle, NetJob,
  SqliteDb, TcpListener, TcpConnection, UdpSocket, Set, Stream, Record), and
  Option[T] method forwarding to its inner type. Dot field reads of a known
  zero-arg method (`Path.parent`, `RelPath.display`, status/record std members)
  resolve. `std_method_arg_type` supplies enum Path receivers for
  `shutdown(how: net.Shutdown)` and RelPath for `FsRoot.write`'s path;
  `ty_ctx_ok` accepts Path/Str literals for RelPath.
- Lexical null narrowing is tracked as checker facts keyed by local slot for
  `if` branches, `guard` continuations, `assert` continuations, `and`/`or`
  right operands, exiting `when` guards and the result of a diverging guarded
  statement, and consulted for member/field reads on narrowed receiver
  identifiers. Facts restore at scope ends and are invalidated by assignment.
  The runtime local slot and expression types stay at their declared Optional
  contract, so `??` and operator lowering keep the Option representation.
  Nullable field reads outside narrowing stay `check.unknown-field`; the
  seeded negative control and the protected nullable-field rejection test cover
  this. `for index, item in source` now types the first binding as Int index and
  the second as item in the checker (lower.blood still has the swapped binding
  order; reported as a gap).
- `require`/`require_exact`/`require_stripped` run on any receiver, infer their
  target from the expected type when omitted, and resolve multi-argument
  `Map[...]`/`Result[...]` type expressions. Expected types propagate through
  spread call arguments and record constructors, module-function parameters
  (`fs.executable` mode `Int`, `error.failure` message `Str`), and standard
  archive enum arguments (format/compression/collision/links/special/modes/
  ownership). Unanchored `.require()` still emits `check.require-target`
  outside unknown `Any`-receiver calls (documented gap below).
- Stage/placeholder checking: inline callable stages record the implicit item
  type and resolve callable placeholder forms (`.len()`, `.trim()`,
  `.starts_with()`) as methods on that item; lowercase leading-dot calls
  resolve local/expected variants otherwise. `count` with a callable returns a
  `Map[Any, Int]`; a record literal with computed `[key]: value` fields and no
  expected record types as `Map`; spread record fields are checked against
  target parameter/record fields; `run.capture --bytes` returns a builtin
  `RunOutputBytes` record with Bytes streams.

## After

- 1,235-file `xsht check --format json` first-file-diagnostic scan, weighted
  by reference test bodies, after the final build: `check.unknown-method`
  **0** (was 722), `check.unknown-module-api` **0** (was 900),
  `check.unknown-variant` **0** (was 481), `check.unknown-field` **9** (was
  177; all 9 are `items` on List[Int] in `tests/xsh/shared-list-values.xsh`,
  parser record-shorthand gap below), `check.not-callable` **0** (was 50),
  `check.require-target` **0** (was 12). No file that was check-clean before
  acquired a first diagnostic; 30 files (302 tests) became check-clean.
- 163-file scoped protected frontier check with `--baseline
  apps/bxsh/compat/frontier/baseline.json` (1,794 reference tests in scope,
  elapsed 156.6 s): matched **495** (478 passed + 17 failed), refused 0,
  differ 1,299, problems `[]`; protected **count 486, matched 486, regressed
  []**. The 9 extra matches are non-protected tests enabled by the std surface
  and narrowing fixes.
- Target slice rows now proceed past the checker and surface their next
  checker/runtime causes (for example `test-ifconfig`/`test-route` move from
  `check.unknown-method` to `check.type-mismatch` in `nettools.xsh`, and
  `run-accept.xsh`/`test-sys-ipc.xsh` move to runtime or later checker causes).
  The before table is a complete frozen frontier sweep; the after target
  counts use the complete 1,235-file check-diagnostic scan (identical
  file-level first-diagnostic attribution for check refusals) and the scoped
  protected frontier confirms the baseline.

## Gates

All commands run from `<WT>` with
`XDG_CACHE_HOME=TRANSFUSION_CACHE=<CACHE>`, `HOME=<WT>/.work/home`,
`TMPDIR=<WT>/.work/tmp`, `BLOOD_COLOR=never`.

```sh
sh scripts/bootstrap-chain.sh dev-apps-build   # dev-store HIT 6b2ddd24, ok, 81 s
ENTRY=$(awk '$1 == "dev-store" && $2 == "HIT" { print $3 }' \
  .work/chain/logs/dev-apps-build.log | tail -n 1)
STD_STORE="$PWD/.work/chain/dev-std-store"
(cd .work/chain/apps-ws && env BLOOD_NO_VERDICT_CACHE=1 BLOOD_STD_STORE="$STD_STORE" \
  BLOOD_OBJ_CACHE=0 "$ENTRY/stage4" --db <WT>/.work/chain/db-methods-check --json check)
(cd .work/chain/apps-ws && env BLOOD_NO_VERDICT_CACHE=1 BLOOD_STD_STORE="$STD_STORE" \
  BLOOD_OBJ_CACHE=0 "$ENTRY/stage4" --db <WT>/.work/chain/db-methods-test --json test bxsh)
python3 scripts/oracle.py verify \
  --reference-dir <MAIN>/.work/ref --candidate-dir .work/chain/out \
  --reference-record apps/bxsh/compat/reference/reference-set.json \
  --build-record receipts/oracle/build/reference-build.json \
  --receipt-dir .work/tmp/ov-methods --path-receipts-dir .work/tmp/ov-methods/path \
  --out .work/tmp/ov-methods.json
python3 scripts/oracle.py verify --selection apps/bxsh/parity/x12a-selection.tsv \
  --reference-dir <MAIN>/.work/ref --candidate-dir .work/chain/out \
  --reference-record receipts/TRF-23/reference-set.json \
  --build-record receipts/oracle/build/reference-build.json \
  --receipt-dir .work/tmp/ov-x12a --out .work/tmp/ov-x12a.json
```

- `dev-apps-build`: `dev-store HIT`, identity `6b2ddd24...`, both `bxsh.main`
  and `bxsht.main` build `ok:true`, 0 diagnostics, wrapper ok.
- `stage4 --json check`: `ok: true`, `diagnostics: []` (0 diagnostics).
- `stage4 --json test bxsh` uncached (`BLOOD_OBJ_CACHE=0`, fresh DB):
  **picked 72, executed 72, cached 0, passed 72, failed 0, skipped 0,
  refused 0**, exit 0. 72 = 67 pre-existing tests on `daf342f6` plus the 5 new
  `frontier_methods_*` tests. Final build re-run uncached with fresh DB
  `db-methods-test3`: same 72/72, exit 0.
- S1 oracle: `pass: true`, `problems: []`, verdicts `{"match": 7}`.
- x12a parity oracle: `pass: true`, `problems: []`, verdicts `{"match": 2}`.
- Protected baseline: scoped 163-file frontier with `--baseline` reports
  protected count 486, matched 486, `regressed: []`, problems `[]` (see After).
- Standards gate: `standards select --base daf342f6` selected
  `executable-contracts`, `security`, `typed-values`; `standards gate --base
  origin/main` ran on `c63cda86`; the final squash `c3fc1a91` was reviewed
  directly against the same selected standards. `executable-contracts`
  is met by the seeded positive/negative Blood tests and the frontier/oracle
  gates; `security` — the change touches only compiler type/name tables and
  adds no untrusted input, secret or execution path; `typed-values` — the
  added string comparisons are interned compiler source-name ids and the
  pinned standard-name tables, not decisions on user error text or data.
  No must-fix findings.

## Negative controls (seeded in `apps/bxsh/tests/frontier_methods_tests.blood`)

`frontier_methods_negative_controls_still_reject` asserts real diagnostics
for: unknown variant `.Bogus` with expected `archive.Format`; unknown method
`no_such` on `Option[Str]`; unknown stage placeholder method `.bogus()`;
unanchored `raw.require()` (`check.require-target`); unknown field `missing`
on a declared record; unknown builtin error variant `NetError.Bogus` in a
match pattern. `frontier_methods_unknown_module_api_stays_rejected` loads a
real module fixture and asserts `check.unknown-module-api` for `helper.NOPE`.
Positive tests cover std methods/enums/errors, placeholder and stage checks,
computed-key maps, spread/record inferred `require`, `run.capture --bytes`
fields and module record/variant/let members, and all pass in the uncached
`test bxsh` run above.

## Unsupported, deferred and gaps

- `tests/xsh/shared-list-values.xsh` 9 tests remain `check.unknown-field`
  `items` on List[Int]: the parser parses record shorthand `{items}` as a
  block expression, so `holder` is typed `List[Int]` before the checker sees
  it. `parser.blood` is outside this lane's owned files; this is a parser
  record-shorthand gap, not a std surface gap.
- Module contract types (`type X = module { ... }`) are parsed without member
  signatures, so module-contract values are `Any` and member calls on them do
  not propagate parameter types. To avoid spurious `check.require-target` for
  unanchored `.require()` passed to an unknown method on an `Any` receiver,
  the checker suppresses that diagnostic only inside `Any`-receiver call
  argument checking; top-level/anchored cases and the seeded negative control
  still reject.
- Option method calls and record fields on `Option[T]` still forward to the
  inner type (unguarded optional access is over-accepted, consistent with the
  existing `?`/`?.` approximation); checker-fact narrowing covers receiver
  identifiers in guards/asserts/conditionals, not arbitrary expressions.
- The checker now types `for index, item in source` with the first binding as
  the Int index and the second as the item, but `apps/bxsh/src/lower.blood`
  (outside this lane's owned files) still binds the parser's `ast_b` (second)
  pattern to the index register and `ast_a` (first) to the item register, so
  runtime values of two-variable `for` over non-Int item lists remain swapped;
  the affected reference tests are not protected. Reported for a lower lane.
- Pattern families for three-segment module-qualified variants
  (`module.Family.Variant`) lose the module segment in the parser; they resolve
  through the expected family, then the used module alias, then global
  family/variant-name lookup (payload-free variant preferred). Builtin enum
  suffix lookup picks the unique `.Name` match; a duplicate user family name
  would resolve to the first match.
- Standard module functions still mostly return `Any`; only the enum/error
  signatures needed for the targeted standard surfaces are typed. Lowering and
  evaluation of standard module calls are unchanged; rows that now pass the
  checker expose their next runtime or type cause instead of being refused.
- Remaining non-target first causes in the merged-tree full sweep include
  `check.type-mismatch` 7,833, `outcome/passed-to-failed` 6,331,
  `check.display-conversion` 2,140, `outcome/skipped-to-failed` 199,
  `check.unresolved-call` 145, `check.unresolved-name` 77,
  `check.unknown-type` 46, `check.slice-type` 27, `error/memory-limit` 21,
  `outcome/skipped-to-passed` 17, `check.named-arg` 14,
  `verify.invalid-ir` 11, `check.index-type` 9, `timeout/timeout` 6,
  `error/trap-integer_overflow` 2, `error/exit-101` 1,
  `outcome/timed_out-to-failed` 1 and `signaled/signal-*` 3.
- macOS arm64 only; Linux, musl and ELF were not run or qualified.
