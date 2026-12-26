# check-ignored-display receipt

## Scope and inputs

- Host: Apple M5 Max arm64, macOS 27.3 (build 26C62), `Darwin arm64`. macOS arm64
  qualification only; Linux/musl/ELF targets deferred and unrun.
- Base: `origin/main` `84c2208bc63ab797f93dc65c0fc13089dbbbcb6a`, lane branch
  `lane/check-ignored-display`, worktree `<WT>`, main checkout `<MAIN>`. Main moved
  to `6ec4f0380d0c447b06fa389946b029540a930ba9` (docs/compat fleet-audit receipt
  files only; no source, script or build inputs) and was merged before push.
- Shared cache: `<MAIN>/.work/cache`, worktree scratch under `<WT>/.work`.
- Frozen reference source/tree: `<MAIN>/.work/xsh-ref`; frozen reference binary:
  `<MAIN>/.work/ref/xsht` (`xsht 0.0.1`).
- Dev store entry: `<CACHE>/devbuild/entries/5e9418e7aad93f581ccfa2e62e9f1ac3c62b936e1dc39af84679fa0d7eeedb1c`
  (`dev-store HIT`, identity `5e9418e7aad93f581ccfa2e62e9f1ac3c62b936e1dc39af84679fa0d7eeedb1c`).
- Store digests from the pinned dev-chain inputs and log:
  `stage4` SHA-256 `c3ee21e946aedfb12469d5bb210bc942593ff98e915c6a04df65faba6e66e348`
  (45,679,059 bytes), std-store manifest SHA-256
  `345972e6124c3c35dcfa9df5095890a7af920673349419a5362148a933efc83d`, stage3 std-store
  `sysroot.k2` SHA-256 `76653b87d6afc0ea716b385377d17257d6b012ccf1c10673d25b5f5ae229786a`.

## Files changed

- `apps/bxsh/src/checker.blood`
- `apps/bxsh/src/core.blood`
- `apps/bxsh/src/parser.blood`
- `apps/bxsh/tests/check_ignored_display_tests.blood` (new, 6 tests)
- `receipts/check-ignored-display/README.md`

Pins, `scripts/`, `locks/`, `provenance/`, `bootstrap/`, `build.xsh`, `TODO.md`,
`docs/roadmap.md`, `evaluator.blood`, `value.blood`, and `lower.blood` are untouched.

## Rules changed

### `check.ignored-result` (reference statement positions)

- Reference probes (`.work/ref/xsht check --format json`):
  - bare `run true`, `run true | run false`, `run.status false`, `run.text true`,
    `run.capture --text true`, `run.capture --bytes true` statements and proc tails are
    accepted; unannotated proc tails infer `Result[Unit, Error]` (also for
    `run.text`/`run.capture`).
  - parenthesized `(run true)` and `(run true | run false)` are rejected with
    `check.ignored-result` (`ignored Status value`), matching reference statements
    that only command statements auto-propagate.
  - `Result[Unit, Error]` dropped from a statement is accepted; ignored `Result[Int]`,
    `Result[Result[Unit, Error], Error]` and proc-returned `Status` remain rejected;
    Bool expression statements remain `check.bool-statement`.
  - Reference sources checked: `src/sema/check/stmt.rs` (`reject_discarded_value`,
    `check_unit_statement_value_tail`), `src/sema/check/command.rs`
    (`check_command_stmt_arena`, `check_run_arena`), `formal/corpora/StatementPositionCases.txt`
    (`plain-run`, `status-run`, `result-unit`, `dropped-result`), and
    `tests/xsh/statement-value-contracts.xsh`.
- Implementation: `parser.blood` marks parenthesized run and pipeline (`NK_RUN`/`NK_BIN`)
  expressions with `PAREN_FLAG`; `checker.blood` treats only unparenthesized bare run
  forms (and `-` pipelines composed of them) as inert/Unit statements and proc tails,
  while parenthesized run forms stay expression values and report
  `check.ignored-result`.
  Unannotated proc completion normalizes nested `Result[Result[Unit, Error], Error]`
  to `Result[Unit, Error]`, and `with` honors expected `Result[...]` contexts like
  `env`/`cd` scopes.

### `check.display-conversion` (wire enums and Any inference)

- Reference probes and source:
  - `src/sema/types.rs` `can_display` accepts Str/Int/UInt/Bool/Path/Duration/Float;
    `src/sema/check/command.rs` `require_value_conversion` additionally accepts
    `Type::Tag(name)` present in `wire_enums.mappings`; `src/sema/wire_enums.rs`
    constructs a mapping only when every variant has a bounded constant Str wire
    string, no payload fields, and unique wire strings.
  - `tests/xsh/display-strings.xsh` accepts `enum DisplayLevel: Str { Low = "low", High = "" }`
    in print/f-string/path format and rejects `enum Plain { Quiet, Loud }`; builtin
    `ssh.Certainty` has `not-submitted`/`submitted` wire strings in
    `crates/xsh-registry/src/enums.rs`.
  - Records (`type Row = {name: Str}`) and `Any` remain rejected; negative controls
    keep `check.display-conversion` for both.
- Implementation: `core.blood` adds `err_wire_enum`/`var_wire` metadata and
  `mark_wire_enum`/`set_variant_wire`/`variant_wire_enum`; `checker.blood` registers
  user Str-backed enums only when every variant has a literal Str wire and no payload
  field, registers builtin `ssh.Certainty` wires, and admits wire-enum values in
  `is_displayable_type`. Any inference fixes are listed below.

### Underlying Any inference fixes

- `checker.blood` result/type tables:
  - `Bytes.dump` -> Str; `Bytes.trim`/`lower`/`upper`/`slice`/`clone` -> Bytes;
    `Path.metadata`/`stat` -> `Result[FsEntry, Error]`; `Path.du` -> `Result[Int, Error]`;
    `List.to_queue` -> `Stream[T]`; `List.to_set` -> `Set[T]`; `Stream.collect` ->
    `List[T]`; `Stream.push` preserves the stream; `enumerate` stage returns a
    `{index: Int, value: T}` record list; `range` stage returns `List[Int]`; `tee` is a
    callable stage preserving list/stream element types.
  - `net.listen`/`connect`/`udp_bind`/`start`/`validate_root_bundle` result types;
    `TcpListener` fields `port`/`host`; `ssh.certainty` -> `ssh.Certainty`;
    `linux.open_files` -> `Result[Stream[LinuxOpenFile], Error]` with `LinuxOpenFile`
    fields; `linux.partition_table` -> `LinuxPartitionTable` with label/id/sector_size
    and partition fields; listed linux mutators (`sysctl_set`, `chroot`, `mknod`,
    `insmod`, `rmmod`, `pivot_root`, `switch_root`, `rfkill_block`, `rfkill_unblock`,
    `loop_detach`, `mkswap`, `modprobe`, `depmod`, `write_partition_table`,
    `sysctl_load_dirs`, `kill_all`, `halt`, `poweroff`, `reboot`) -> `Result[Unit, Error]`.
  - `cli.parse`/`cli.parse_full` infer a record type from a literal record schema
    (`kind`/`type`, `default`, `repeated`, `required`, `flag`, positional/named schema
    argument), matching reference `src/modules/cli.rs` option-type derivation; unknown
    or non-literal schemas stay Any.
  - `match` arms that diverge (`return`/`fail`/etc.) type as unreachable error rather
    than forcing Unit, so a later typed arm wins instead of poisoning the result with
    `Unit` (fixes `dev/util_linux.xsh` cleanup match).

## Commands and results

All commands run from `<WT>`; offline, shared cache HIT.

- Build:
  `XDG_CACHE_HOME=<MAIN>/.work/cache HOME=<WT>/.work/home TMPDIR=<WT>/.work/tmp BLOOD_COLOR=never sh bootstrap/buildlib-tasks build.xsh run apps/build`
  Result: `dev-store HIT 5e9418e7...`; `bxsh.main` and `bxsht.main` `ok:true` with
  `diagnostics:[]`; wrapper rc 0, 84 s total (32 s + 27 s compiler checks/builds).
  Per-worktree scratch cache `<WT>/.work/cache/buildlib-xsh` was symlinked to the
  shared `<MAIN>/.work/cache/buildlib-xsh` to satisfy the post-build `bootstrap-macho`
  runtime lookup note; no repo inputs changed.
- Workspace check:
  `(cd <WT>/.work/chain/apps-ws && env BLOOD_STD_STORE=<WT>/.work/chain/dev-std-store BLOOD_OBJ_CACHE=0 "$ENTRY/stage4" --db <WT>/.work/chain/db-final-check --json check)`
  Result: `ok: true`, `diagnostics: []`, 0 diagnostics, rc 0.
- bxsh tests (uncached fresh DB):
  `(cd <WT>/.work/chain/apps-ws && env BLOOD_STD_STORE=<WT>/.work/chain/dev-std-store BLOOD_OBJ_CACHE=0 BLOOD_NO_VERDICT_CACHE=1 "$ENTRY/stage4" --db <WT>/.work/chain/db-final-test --json test bxsh)`
  Result: `ok: true`, picked 246, executed 246, cached 0, passed 246, failed 0,
  skipped 0, refused 0, exit 0 (240 base + 6 new `cid_*` tests in
  `check_ignored_display_tests.blood`).
- S1 oracle:
  `python3 scripts/oracle.py verify --reference-dir <MAIN>/.work/ref --candidate-dir <WT>/.work/chain/out --reference-record apps/bxsh/compat/reference/reference-set.json --build-record receipts/oracle/build/reference-build.json --receipt-dir <WT>/.work/tmp/ov-s1 --path-receipts-dir <WT>/.work/tmp/ov-s1/path --out <WT>/.work/tmp/ov-s1.json`
  Result: `pass: true`, verdicts `{"match": 7}`, `problems: []`.
- x12a oracle: same with `--selection apps/bxsh/parity/x12a-selection.tsv --reference-record receipts/TRF-23/reference-set.json`
  Result: `pass: true`, verdicts `{"match": 2}`, `problems: []`.
- argv oracle: same with `--selection apps/bxsh/parity/x10cli-argv-selection.tsv --reference-record receipts/TRF-39/argv-reference-set.json`
  Result: `pass: true`, verdicts `{"match": 12}`, `problems: []`.

## Negative controls

`cid_ignored_result_rejects_parenthesized_run_and_real_ignored_values` asserts:
- `(run true)` and `(run true | run false)` statements are rejected with
  `check.ignored-result` (`ignored Status value`);
- ignored `Result[Int, Error]`, ignored proc-returned `Status`, and Bool statement
  remain rejected with `check.ignored-result`/`check.bool-statement`.

`cid_display_wire_enum_allowed_and_non_wire_rejected` asserts:
- non-wire enum, partially wired enum, payload-field wire enum, record, and `Any`
  in print/f-string are rejected with `check.display-conversion` (Any keeps
  `value of type Any cannot be displayed by print`).

`cid_display_cli_schema_inference_and_negative_control` asserts an inferred
`Str?` schema field assigned to `Int` is rejected with `check.type-mismatch`.

Additional ad-hoc probes (`xsht check --format json`) against reference:
- `run` statements/tails accepted vs `(run true)` rejected;
- wire enum vs non-wire/record/Any display;
- metadata/du/collect/to_queue/enumerate/range/tee/dump/linux/net/cli inference accepted.

## Frontier before/after

- Targeted strict-v2 sweep over the top 30 affected files (from
  `<MAIN>/.work/frontier/main-84c-run-b/frontier.tsv`), `--jobs 4 --timeout 10 --memory-mb 512`:
  - Before (main `84c2208b` run B, 1038 rows): matched 0, refused 1030
    (`check.display-conversion` 601, `check.ignored-result` 429), differ 8
    (`timeout/reference`).
  - After (`<WT>/.work/tmp/frontier-top30-final/frontier.tsv`, 1038 rows): matched 13,
    refused 625, differ 400; target-rule rows reduced from 1030 to 26
    (`check.ignored-result` 429 -> 0, `check.display-conversion` 601 -> 26, all 26 in
    `tests/xsh/verifier-corpus-witnesses.xsh` union narrowing). First-cause shifts:
    `refused/lower.unsupported` 359, `outcome/passed-to-failed` 305,
    `refused/check.unresolved-call` 128, `outcome/skipped-to-failed` 64,
    `refused/check.type-mismatch` 52, `refused/check.unresolved-name` 44,
    `check.display-conversion` 26, `failure-class-only` 20, `check.effect-violation` 16,
    `match` 13, plus 8 unchanged `timeout/reference`. The non-match results are
    follow-on lower/runtime causes now exposed because the check refusal no longer
    blocks them (e.g. `lower.unsupported NK_BIN` for byte pipelines, unsupported
    module calls at runtime, and pre-existing later checker diagnostics such as
    `http_fixture.xsh` `read_head` and `net_state.xsh` comprehension binding).
- Protected strict-v2 sweep over the 231 baseline files, `--baseline
  apps/bxsh/compat/frontier/baseline.json --jobs 4 --timeout 10 --memory-mb 512`
  (`<WT>/.work/tmp/frontier-protected-final/run.json`): 231 files / 2,561 tests,
  matched **1058**, refused **0**, differ **1503** (6 reference timeouts excluded),
  elapsed 715.6 s; protected count **882**, matched **882**, regressed `[]`,
  problems `[]`.

## Unsupported / deferred / gaps

- macOS arm64 only; Linux/musl/ELF qualification is deferred and unrun.
- Union types are not modeled in the candidate checker: `Union[...]` still resolves to
  `Any`, so 4 unique `check.display-conversion` false positives remain in
  `tests/xsh/union-types.xsh` (lines 46, 101, 115) and
  `tests/xsh/verifier-corpus-witnesses.xsh` line 32 (40 frontier rows on main
  `84c2208b`: 14 + 26); reference narrows unions via `is` and rejects unnarrowed union
  methods/display with `check.union-narrow`.
- Wire-enum display is accepted at check time per reference, but runtime display of
  `VK_VARIANT` wire enums is still empty in `evaluator.blood` `display_value`
  (`value.blood`/`evaluator.blood` are owned by the frontier-lower-c lane and were not
  edited), so execution-time display tests (e.g. `tests/xsh/display-strings.xsh`,
  `tests/xsh/ssh-connect.xsh`) still differ at runtime until that lane adds the wire
  mapping to runtime values.
- `check.enum-wire-mapping` diagnostics for invalid Str-backed enum declarations
  (non-constant wire, duplicate wires, payload fields) are not emitted; such enums
  simply lose wire displayability (display-conversion rejected). Constant-name wire
  expressions (`const spelling = "same"; enum E: Str { A = spelling }`) are not
  resolved by the checker's literal-str mapping and therefore stay non-displayable.
