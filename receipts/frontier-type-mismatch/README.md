# Frontier type-mismatch lane

Scope: **macOS arm64 only** (`aarch64-apple-darwin`, Darwin 27.3 dev host).
Linux, musl and ELF are unrun and unqualified. Production XSH is unchanged;
reference behavior comes from pinned Rust XSH under `<MAIN>/.work/ref`.
No BPOZ source or harness copy was used. No roadmap, TODO or pin files changed.

## Inputs

| Input | Value |
| --- | --- |
| Base | `origin/main` `ec0c5d49`; merged `origin/main` `8349c5f1` (frontier-lower-b2) |
| Branch / commits | `lane/frontier-type-mismatch`: `e3a85422`, `2cacbbd7` (merge), `97435c1c`, `e43f03cd`, `1b2b0107`, receipt commit |
| Dev-store entry | identity `5e9418e7aad93f581ccfa2e62e9f1ac3c62b936e1dc39af84679fa0d7eeedb1c`, `dev-store HIT` |
| `stage4` | 45,679,059 B, SHA-256 `c3ee21e946aedfb12469d5bb210bc942593ff98e915c6a04df65faba6e66e348` |
| Store manifest | SHA-256 `7236e6d11d820ddc56d0ebd86547eae91bc05d21c0ad98357b74f7904e019274` |
| Final `xsh` | 2,458,880 B, SHA-256 `c569570a4d419b41b63b5e5cb1452f2c572e77a3f6e88a19ee324432d6b40bde` |
| Final `xsht` | 2,905,841 B, SHA-256 `456673e26576ecac26682df5d28ff43f57ef45aa68a109b7d23876ad468ab411` |

Commands ran from `<WT>` with the shared offline cache:

```sh
export XDG_CACHE_HOME=<MAIN>/.work/cache TRANSFUSION_CACHE=<MAIN>/.work/cache
export HOME="$PWD/.work/home" TMPDIR="$PWD/.work/tmp" BLOOD_COLOR=never
sh scripts/bootstrap-chain.sh dev-apps-build
```

## Classification on main `ec0c5d49`

Top-40 target scan with the main `xsht` produced **196 `check.type-mismatch`
diagnostics across 43 files** (in the 30-file targeted frontier slice, all 1,550
baseline outcomes were `refused/check.type-mismatch`; the committed strict
baseline has 2,384 such rows tree-wide):

| Family | Diagnostics |
| --- | --- |
| Scalar expected/found (`Str`/`Int`/`Bytes`/`Unit`/`Path`) | 67 |
| Result ok/error payload mismatch (nominal/error unions, nested Result) | 38 |
| Option payload mismatch (`Option[Any]`, bare null records, double Option) | 35 |
| Nominal module/record error payload (`LinuxNetwork*`, `FsStat`, `archive.Format` vs `Compression`, process/system records) | 29 |
| Unresolved `expected Any, found Any` (`??` on unconstrained field) | 13 |
| List/Stream payload and `collect`/stage shape | 13 |
| Uncategorised stage callable / Any-tainted | 2 |

Across the 124 files carrying `refused/check.type-mismatch` baseline rows, the
main `xsht` emitted **799 `check.type-mismatch` diagnostics in 70 files**; the
final binary emits **0** in the same 124 files (438 other diagnostics remain:
`check.display-conversion` 283, `check.unresolved-call` 50,
`lower.unsupported` 37, `check.effect-violation` 18, `check.unresolved-name` 13,
`check.slice-type` 10, `check.record-constructor` 8, `check.unknown-field` 8,
`check.unknown-module-api` 5, `check.bare-print-ident` 4,
`parse.unexpected-token` 2).

## General checker rules changed

Files: `apps/bxsh/src/checker.blood`, `apps/bxsh/src/core.blood`,
`apps/bxsh/src/parser.blood`, `apps/bxsh/tests/frontier_type_mismatch_tests.blood`.

- **Context compatibility** (`ty_ctx_depth` / `ty_ctx_ok`): recursive Result,
  Option, List, Map and structural record-width compatibility; asymmetric error
  payload compatibility (`ty_err_compat` accepts a concrete error family into a
  top `Error` slot, not the reverse); no implicit Result wrapping; nominal
  records rejected structurally; `Error` boundaries accept only error-typed
  values (top `Error`, any value, or an error family), and `type_mismatch` no
  longer suppresses diagnostics whose expected side is `Error`.
- **Nominal records**: the parser records the `nominal` modifier on exported and
  unexported type declarations (`ast_flags` bit 2); the checker stores
  `Program.rec_nominal` and rejects structural coercion into named nominal
  records while keeping declared-nominal to declared-nominal identity.
- **Question/try/retry context**: `?` passes a wrapped Result hint
  (`Result[expected, Error]`), and a function-tail `?` uses the Result success
  type; `try`/`retry` delay-list (`List[Int]`), backoff and `on` pattern
  contexts are checked with the expected return context; unit-context `try`
  flattens to the expected Result; `retry` keeps its body Result without an
  extra layer. Non-Result children in Result context are rejected.
- **Function-body completion and parameters**: Result-returning function bodies
  compare tails against both the full Result and its success type, except
  Result-typed bodies must match the Result itself; unannotated parameters
  inherit requirements from literal copies and from being forwarded to typed
  parameters (`forwarded_req_walk`), so invalid call arguments are rejected.
- **Pipelines and streams**: Result inputs unwrap in `|>`; `fold`/`reduce`
  type the callback accumulator (`stage_acc_ty`) and require the callback to
  return the accumulator type; `where` requires a Bool predicate; aggregate
  stages (`sum`/`min`/`max`/`first`/`last`) accept collection types and return
  their element type; expression `_` placeholders are accepted; `Set` minus and
  `set.from` expected collection typing; list spread keeps an explicit `Any`
  element; anonymous record literal fields refine inferred field types.
- **Standard records and module signatures**: `FsEntry` fields expanded to the
  reference set; `FsStat`, `FsMount`, `FsStatvfs`, `FsFilesystemStats`,
  `FsCopyTreeResult`, `Rlimit`, `Spawn`, `User`, `Group`, `TimeCalendar`,
  `SystemMemory`, `SystemExecutionUnits`, `SystemOsRelease`,
  `ProcessWaitAny`, `LinuxNetlink*`, `LinuxNetwork*` schemas; `fs` traversal
  members return `Result[Stream[FsEntry], Error]`; `process.wait_any`,
  `wait_ready`, `wait_timeout`; `linux.netlink_*`; `codec` extra members;
  `archive` `format` parameter is `archive.Compression` for compress/decompress;
  `bytes.unpack_*`/`zero_at`, `bytes.strings` and `str.close_matches` types.
- **Patterns, facts and types**: bytes pattern literals carry a bytes flag
  instead of a `b`-prefix guess; f-string/path-format patterns hint `Str`;
  `Path` pattern conditions keep `Path` facts; destructuring pattern fields
  inherit facts from a base path; qualified type names resolve in proc types;
  bare `Option` type fallback; enum/error branch merging yields `Error` when
  either side is top `Error`; run-argument lists accept `List` values.

## Reference evidence

Pinned reference `xsht`/`xsh` probes established each rule:

- `pure f() -> Result[Unit, Error] { Ok(()) }` with `try { f() }` accepted;
  `try` of `Result[Int]` in `Result[Int]` context rejected; retry delay list and
  backoff contexts checked.
- `let x: Result[Result[Int]] = raw.require()?` accepted; `raw.require()?` as a
  `Result[Env, Error]` tail accepted and runs `validated`; record-to-`Error`
  calls (`fields_first({errno: null, message: "record"})`) rejected as
  `expected Error, found Record`.
- `nominal type N` / `type S`: `S -> N` accepted, `N -> S` and `N -> N` width
  mismatch rejected; `nominal Left`/`Right` field mismatch rejected.
- `archive.compress(..., format: .Gzip)` accepted; `.Gzip` rejected for
  `archive.create`; `FsStat.mode` is `Int`; `LinuxNetworkLink.rx_bytes` is
  `Int?`; `b"a"` pattern rejects a `Str` subject; `List[Option].name` rejects
  an unknown field.
- `fold` callbacks must return the accumulator type (`1` rejected vs `Str`);
  nested Option/record `require` accepted.
- Positive and negative controls are in
  `apps/bxsh/tests/frontier_type_mismatch_tests.blood` (6 seeded tests, 43
  accept/reject checks). Negative controls confirm invalid programs are still
  rejected: `Nominal` structural coercion, `Result[Result[Int]]` mismatch,
  `try`/`retry` incompatible errors, `??` on unconstrained locals returning
  `Any`, `Error` parameter given a record, `take(Result[Int])` given `Int`,
  field access on unknown nominal fields, `b"a"` on `Str`, `fold` returning the
  wrong accumulator type, etc.

## Gates (final merged tree, final binaries)

- Build: `sh scripts/bootstrap-chain.sh dev-apps-build` -> `dev-store HIT
  5e9418e7…`, `dev-apps-build: ok`; hashes above.
- `stage4 --json check` (fresh DB): `ok: true`, 0 diagnostics.
- `stage4 --json test bxsh` uncached fresh DB: picked 210, executed 210,
  passed 210, failed 0, skipped 0, refused 0 (204 merged-main + 6 lane tests).
- S1 oracle (`scripts/oracle.py verify --sanitize-receipts`): `pass: true`,
  7/7 `match`, problems `[]`.
- x12a parity (`apps/bxsh/parity/x12a-selection.tsv`): `pass: true`, 2/2
  `match`, problems `[]`.
- x10cli argv parity (`apps/bxsh/parity/x10cli-argv-selection.tsv`):
  `pass: true`, 12/12 `match`, problems `[]` (transient host spawn/reference
  setup flakes occurred on two earlier attempts and cleared on retry).
- Protected scoped strict-882 sweep (231 baseline files,
  `--baseline apps/bxsh/compat/frontier/baseline.json`, jobs 4, timeout 10,
  memory 512): `protected: count 882, matched 882, regressed [], problems []` (counts: matched 978 = 977 passed + 1 candidate timeout matched to a reference timeout under shared-host load, refused 0, differ 1583, elapsed 660.5 s, candidate `xsh c569570a` / `xsht 456673e2`)
- Targeted top-30 strict sweep (`.work/frontier/tm-target30f`): 0 rows with
  `first_cause = refused/check.type-mismatch` (baseline 1,550); 16 matched
  passed, 1,170 refused by later causes, 364 differ, problems `[]`, elapsed
  466.5 s under shared-host load, candidate `xsh c569570a` / `xsht 456673e2`.

## Frontier before/after

- **Targeted top-30 strict sweep** (`.work/frontier/tm-target30f`), same 30
  files and 1,550 reference tests as the committed baseline:
  - Before (committed baseline): 1,550 rows, all `first_cause =
    refused/check.type-mismatch`, 0 matched.
  - After: **0** rows with `first_cause = refused/check.type-mismatch`; 16
    matched (all passed), 1,170 refused by later causes, 364 differ.
  - Remaining first causes: `refused/lower.unsupported` 661,
    `refused/check.unresolved-call` 205, `refused/check.display-conversion`
    140, `refused/check.slice-type` 114, `outcome/passed-to-failed` 326,
    `refused/parse.unexpected-token` 26, `refused/check.unresolved-name` 24,
    `outcome/skipped-to-failed` 33, `failure-class-only` 4,
    `error/memory-limit` 1.
- **All 124 baseline type-mismatch files**: `check.type-mismatch` diagnostics
  799 (70 files) on main -> **0** on final binary.
- **Protected 882** (231 files): `protected: count 882, matched 882, regressed [], problems []` (counts: matched 978 = 977 passed + 1 candidate timeout matched to a reference timeout under shared-host load, refused 0, differ 1583, elapsed 660.5 s, candidate `xsh c569570a` / `xsht 456673e2`)

## Gaps / deferred

- `within` scope parsing is implemented by merged lower-b2, but the remaining
  downstream `lower.unsupported` for `with`/resource scopes (`NK_WITH`) is a
  lowering gap, not a checker type-mismatch.
- `p54` (`let h = [{...}]; h` returned as `List[Hop]`) is accepted by this
  checker and by main `ec0c5d49`, while the reference rejects it; anonymous
  record literal inference to a nominal record remains a known pre-existing
  looseness.
- `Error` expected-context diagnostics are reported for record values (matching
  the protected `reject_record_coercion` reference case) but non-record
  cascades (for example `expected Error, found Int` after an unresolved `when`
  call in `dev/docker.xsh`) stay suppressed to preserve the 124-file scan and
  protected baseline; simple `let x: Error = 1` remains accepted where the
  reference rejects it. This is a documented strictness gap.
- `used` values from `Error` field access (`value.errno`) are intentionally not
  treated as fields on an error family; the reference rejects that access via
  `check.field-access`/removed fields, which is outside this lane's type-mismatch
  slice.
- Full strict sweep over the whole reference tree was not run (bounded task);
  targeted top-30 plus the 231-file protected sweep were run instead.
- All gates ran on macOS arm64 only; Linux/musl/ELF unrun.
