# Checker display/field false positives (checker-display-field)

Scope: **macOS arm64 (`aarch64-apple-darwin`) only**; Linux, musl and ELF are
unqualified and deferred. Production XSH and the frozen reference source
`<MAIN>/.work/xsh-ref` (pinned target `6aa5a740ab1fb218bad6ec161c96edbfda9d99c8`)
were not modified. No BPOZ source or harness was copied. `<WT>` is this lane
worktree, `<MAIN>` the main checkout, `<CACHE>` the shared cache.

## Inputs

| Input | Value |
| --- | --- |
| Lane base | `9a39512892cc1450d0459034d7dc1ed6c71d2b81` |
| Lane commits | `428f8513` display/field fixes, `3cec62f6` value tails/generic anchoring/type tests, `35b73999` merge of `origin/main` `b9b11a1f`, `b5f2b7af` value run tails in nested blocks, `86201bc7` merge of `origin/main` `5915af5c`, followed by the receipt commit |
| Merged origin/main before final gates | `b9b11a1f91f8fb572b2fb1727709212981379fc8` (including `f83554ba fix(checker): resolve effect-bound module access by name resolution`) and later `5915af5c docs(consolidation): add libs consolidation inventory` (docs-only) |
| Compiler identity | `5e9418e7aad93f581ccfa2e62e9f1ac3c62b936e1dc39af84679fa0d7eeedb1c` (`dev-store HIT`) |
| Shared dev-store entry | `<CACHE>/devbuild/entries/5e9418e7aad93f581ccfa2e62e9f1ac3c62b936e1dc39af84679fa0d7eeedb1c` |
| `stage4` SHA-256 | `c3ee21e946aedfb12469d5bb210bc942593ff98e915c6a04df65faba6e66e348` |
| `manifest.tsv` SHA-256 | `7236e6d11d820ddc56d0ebd86547eae91bc05d21c0ad98357b74f7904e019274` |
| Candidate binaries | `xsh` 4,230,608 B SHA-256 `dcdae9bf404ab1a2cd756af9abcdca6fdd783905d7e51449362bd7e793c74f6c`; `xsht` 4,842,721 B SHA-256 `65e2c9f1f78d5d13ec42f33e0544d738450933a5c2a4ddefb155cc2588f6b49c` |
| Host | Darwin 27.3.0 arm64 (macOS 27.3, build 26C62) |
| Frontier baseline | `<MAIN>/apps/bxsh/compat/frontier/baseline.json` (strict-v2, **8,637** protected ids, SHA-256 `da5fe72dadeef50a17f65e8c96cbbb383addf1ddd52a61c41324303454a6e0db`) |

Build recipe from `<WT>` (shared cache, offline, no implicit downloads):

```sh
export XDG_CACHE_HOME=<MAIN>/.work/cache
export HOME="$PWD/.work/home" TMPDIR="$PWD/.work/tmp" BLOOD_COLOR=never
sh bootstrap/buildlib-tasks build.xsh run apps/build
```

`<WT>/.work/cache/buildlib-xsh` was symlinked to the shared
`<MAIN>/.work/cache/buildlib-xsh` so the post-build `bootstrap-macho` runtime
note resolves; no tracked input changed.

## Problem measurement and fixes

Run-23 strict-v2 (`<MAIN>/.work/frontier` / `receipts/frontier/run-23`) had
**40 `refused/check.display-conversion`** rows (`tests/xsh/union-types.xsh` 14,
`tests/xsh/verifier-corpus-witnesses.xsh` 26) and **6
`refused/check.unknown-field`** rows (`dev/tests/test-locale-metadata.xsh`).
The p2f classification (`receipts/p2f-classification/run-23-data`) had 375
`check.display-conversion` diagnostic-mismatch rows in 48 files, led by
`test-uu-mv-1/2`, `test-bb-awk`, `test-uu-ln`, `test-uu-install-1/2`,
`test-nvme`, `test-gnu-mv`, `test-bb-mv`, `test-uu-sum`, `test-udevadm` and
`test-wget`.

Root causes and fixes:

1. **Nested run-capture tail inferred as `Unit`**
   (`check.unknown-field` on `Unit`, `test-locale-metadata.xsh`).
   `Checker.infer_one_fn` sets `proc_tail` for an unannotated proc; `block`
   propagated `proc_tail` into every nested block and collapsed every run form
   to `Unit` at block tails, so `env ({}) { run.capture --text ... }?` inside
   `cd { ... }?` inferred `Result[Unit, Error]`, making `written.status` an
   unknown field on `Unit`. `Checker.block` now captures `proc_tail` at entry
   and clears it for nested blocks: a run statement collapses to `Unit` only
   in the direct proc-body tail or a `Unit`/`Result[Unit]` expected position
   (so `proc f() -> Result[Unit, Error] { run.text true }` stays accepted), a
   plain `run` tail always has no value, and value run forms
   (`run.capture`, `run.text`, `run.status`) keep their value in nested
   scopes (matching the reference's `Result[Str, Error]` for
   `proc w() { cd { run.text true } }`).
2. **`fs.tempfile()` and other std return records typed `Any`**
   (`print` of `Any` inside applets, e.g. `file_publish.xsh:117`,
   `mv.xsh:148/282`, `install.xsh:130`). Added the reference records and
   concrete module results: `FsTempFile {root: FsRoot, path: Path}` for
   `fs.tempfile`; `HashChecksum {checksum, size}` for
   `hash.checksum`/`checksum_stdin`; `DnsHost`/`DnsLookup` and `dns.*`;
   `LinuxNvmeCommand` and nvme results; `LinuxUevent`/`EnvEntry` and
   `linux.uevent_stream`; `LinuxFileAttrs` for `linux.file_attrs` and
   `file_project`/`file_version`; `LinuxModule`/`LinuxModuleParam`/
   `LinuxModinfo`/`LinuxModulePlan` for `linux.modules`/`modinfo`/
   `module_plan`; `UnixLoadAverage`, `UnixSpawnedChild`, `UnixPid1Event`,
   `UnixPid1Shutdown`, `UnixChildEvent` for the `unix` pid1/spawn/fake APIs;
   `cli.applet` schema records like `cli.parse`. `linux.modules` and
   `unix.reap_child_events` are typed `List[...]` to match the bxsh fake
   runtime value (list), keeping the existing `?.collect()` scripts and
   `runtime_std3_fake_linux_unix_slices` passing; streams remain unqualified
   for other APIs.
3. **Union types were erased to `Any`**
   (`check.display-conversion` for `Any` in union-narrowed code, and wrong
   diagnostics/assignability). Added `TY_UNION` to the type arena
   (`union_members`, `ty_union`, `ty_name`) with resolution and validation
   (`check.union-type`: arity, `Any`, optional/`Null`, nested union, stream,
   callable, duplicate `Str`, collapsed `Int`/`UInt`); union assignability
   (member fits union, union-to-wider-union, list invariance diagnostic help);
   equality compatibility; narrowing facts for `is`/`if`/`guard`/`when`/`if let`
   (true and false branches, type alternatives deduplicated), type-test
   narrowing in `if let` continuation after a returning branch; display of an
   un-narrowed union now emits `check.union-narrow` (with member-match help)
   instead of `check.display-conversion`; un-narrowed union method calls,
   field reads, indexing, ordering comparisons, iteration and command words emit
   `check.union-narrow`; union command arguments whose members all convert as
   argv items remain accepted (e.g. `Union[Str, Path]` in `run.capture`);
   runtime `OP_IS_TYPE` matches any union member via one shared helper.
4. **Generic record and alias declarations lost their type arguments**
   (`Parsed[T].value` etc typed `Any`, causing display-conversion errors in
   `core/lib/awk.xsh` and parameterized records). `resolve_type_ref` now
   instantiates generic records from their declaration AST with a
   `Point`-style cache (`rec_inst_*`) and fresh type bindings, and resolves
   generic aliases per call (`resolve_alias_inst`); both cap recursion depth.
   Type parameters remain `Any` when unbound (existing generic function
   behavior). `record_instance_origin` lets `record_ctor_expr` anchor a
   phantom generic record (`Marker(name: ...)`) against an instantiated
   expected type (`Marker[Int]`) and return that instantiated record, so
   `generic-constructors.xsh` and `constructor-application-boundaries.xsh`
   keep passing.
5. **`module.Type` patterns in type tests rejected as unknown variants**
   (`dev/tests/test-performance-resources.xsh`: `snapshot.identity is
   resources.Unavailable`). `pattern` now resolves a zero-field
   `Family.Variant` pattern whose family names a used module and whose member
   is a module type (`find_module_type`: family, record or alias) as a
   `PK_IS` type test with `ast_aux2`, instead of emitting
   `check.unknown-variant`; the union field-read `check.union-narrow` message
   now names the field with a leading dot (`.name`) to match the reference.

## Files changed

- `apps/bxsh/src/core.blood`: `TY_UNION` (20), `union_members`, `Program.ty_union`,
  union `ty_name`, `rec_decl` and `rec_inst_*` generic-instantiation caches.
- `apps/bxsh/src/checker.blood`: proc-tail and plain-run tail rules;
  `record_instance_origin` generic constructor anchoring; qualified
  `module.Type` type-test patterns in `pattern`; union resolution, validation,
  assignability, narrowing facts, diagnostics and call-site checks; generic
  record/alias instantiation; std record fields and module result typings;
  `cli.applet` schema record; type mismatch help.
- `apps/bxsh/src/evaluator.blood`: shared `eval_value_type_match` including
  `TY_UNION` member matching (replaces two duplicate `OP_IS_TYPE` chains).
- `apps/bxsh/tests/checker_display_field_tests.blood` (new, 3 tests):
  union narrowing positives and negative controls (conversion, method, ordering,
  union-to-member, invalid union forms); nested capture record inference and
  `Unit` field negative; `fs.tempfile`/std record/generic record positives and
  display/unknown-field negatives.
- `receipts/checker-display-field/{README.md,verify-s1.json,verify-x12a.json,verify-argv.json}`:
  sanitized receipt and oracle verification records.

## Probes and negative controls

Direct `xsht check` / `xsh` probes against the final binaries (from
`<MAIN>/.work/xsh-ref` for reference source files; scratch reproducers in
`<WT>/.work/tmp/probe`):

| Probe | Base/rules before | Final |
| --- | --- | --- |
| `tests/xsh/verifier-corpus-witnesses.xsh` | 26 refused `check.display-conversion` | clean check (24/26 reference match in targeted run) |
| `tests/xsh/union-types.xsh` | 14 refused `check.display-conversion` | clean check (5/14 reference match; remaining are union runtime gaps) |
| `dev/tests/test-locale-metadata.xsh` | 6 refused `check.unknown-field` `status` on `Unit` | clean check (5/6 reference match) |
| `dev/tests/test-performance-resources.xsh` | 2 protected ids matched before; a mid-lane regression rejected `is resources.Unavailable` as `check.unknown-variant` | clean check, 2/2 reference match after qualified type tests |
| `tests/xsh/generic-constructors.xsh`, `tests/xsh/constructor-application-boundaries.xsh`, `tests/xsh/full-inference-membership.xsh`, `tests/xsh/stdlib/archive.xsh` | protected ids matched before; mid-lane generic-anchoring and membership changes regressed them | pass (archive test skips on macOS because the case requires Linux, as in the reference) |
| `core/mv.xsh`, `core/ln.xsh`, `core/install.xsh`, `core/awk.xsh`, `core/nvme.xsh`, `core/sum.xsh`, `core/udevadm.xsh`, `core/wget.xsh`, `core/modprobe.xsh`, `core/sysctl.xsh`, `core/lsmod.xsh`, `core/modinfo.xsh` | `check.display-conversion` on `Any` | clean check (applets execute or report expected runtime/platform limits) |
| `tests/xsh/bounded-types.xsh`, `callable-union.xsh`, `module-contract-types.xsh`, `module-generalized-exports.xsh`, `nominal-types.xsh`, `non-empty.xsh`, `record-exactness.xsh`, `target-typed-variants.xsh`, `typed-callables.xsh`, `profile-*.xsh`, `full-inference-bodies.xsh` | union erased or rejected | clean check (no new file-level errors) |
| `tests/xsh/stdlib/unix.xsh` | 4 display-conversion rows from untyped `unix` records | clean check |

Negative controls (final binary still rejects for the right reason):

- `type Row = {name: Str}; proc bad(row: Row) { print f"{row}" }` →
  `err[check.display-conversion]: value of type `Row` cannot be displayed by print`.
- `proc bad(tmp: Str) [fs, error] { let scratch = fs.tempfile()?; print f"{scratch}" }`
  → `check.display-conversion` (records stay undisplayable).
- `type Word = Union[Str, Path]; proc show(word: Word) { print f"{word}" }` →
  `err[check.union-narrow]` before conversion; `word.trim()` emits
  `check.union-narrow` before calling `trim`; `number < 2` emits it before an
  ordering comparison; assigning `word` to `Str` emits `check.type-mismatch`
  explaining that a union value is a `Str` only after `value is Str`.
- `type Bad = Union[Str]`, `Union[Str, Str]`, `Union[Str, Any]`,
  `Union[Word, Int]` → `check.union-type` with the expected messages.
- `pure unit_only() -> Unit { () }; unit_only().status` →
  `err[check.unknown-field]: unknown field `status` on `Unit``.
- `type Box[T] = {value: T}; Box[Str].nope` → `check.unknown-field`.

## Commands and results

All commands run from `<WT>`; offline, shared cache.

- Build (final, after merging `origin/main`): `XDG_CACHE_HOME=<MAIN>/.work/cache HOME=<WT>/.work/home
  TMPDIR=<WT>/.work/tmp BLOOD_COLOR=never sh bootstrap/buildlib-tasks build.xsh
  run apps/build` → `dev-store HIT 5e9418e7...`, `rc=0`, total 110 s, chain
  `ok`, binaries as recorded above.
- Staged workspace check:
  `(cd .work/chain/apps-ws && env BLOOD_STD_STORE=<WT>/.work/chain/dev-std-store BLOOD_OBJ_CACHE=0 "$ENTRY/stage4" --db <WT>/.work/chain/db-final-gate-check --json check)`
  → `ok: true`, `diagnostics: []`, `cold: false`, exit 0.
- `bxsh` tests (uncached fresh DB):
  `(cd .work/chain/apps-ws && env BLOOD_STD_STORE=<WT>/.work/chain/dev-std-store BLOOD_OBJ_CACHE=0 BLOOD_NO_VERDICT_CACHE=1 "$ENTRY/stage4" --db <WT>/.work/chain/db-final-test --json test bxsh)`
  → `ok: true`, picked 380, executed 380, cached 0, passed 380, failed 0,
  skipped 0, refused 0, omitted 0, exit 0 (375 base + our 3 new
  `checker_display_field_tests` cases + 2 `checker_effect_bounds_tests` cases
  from the merged `origin/main`).
- S1 oracle (`scripts/oracle.py verify --sanitize-receipts`, `receipts/checker-display-field/verify-s1.json`):
  `pass: true`, verdicts `{"match": 7}`, `problems: []`, `warnings: []`.
- x12a oracle (`x12a-selection.tsv`, `verify-x12a.json`): `pass: true`, verdicts
  `{"match": 2}`, `problems: []`.
- x10cli argv oracle (`x10cli-argv-selection.tsv`, `verify-argv.json`):
  `pass: true`, verdicts `{"match": 12}`, `problems: []`.
- Targeted strict-v2 sweep: `<MAIN>/scripts/frontier.py run --candidate
  <WT>/.work/chain/out/xsht --candidate-xsh <WT>/.work/chain/out/xsh --source
  <MAIN>/.work/xsh-ref --reference-dir <WT>/apps/bxsh/compat/reference/native
  --timeout 30 --jobs 8 --memory-mb 1024 --file <10 affected files> --out-dir
  <WT>/.work/frontier/targeted-final3`. Before (run-23 baseline): 481 reference
  rows, matched 42, refused 46 (40 `check.display-conversion`, 6
  `check.unknown-field`), differ 393. After
  (`<WT>/.work/frontier/targeted-final3`, elapsed 44.9 s): matched 179
  (`passed` 152, `skipped` 27), refused 0, differ 302
  (`outcome/passed-to-failed` 283, `host-blocked/failed` 17,
  `timeout/candidate` 2 — `test-uu-ln.xsh::test_uu_ln_force_replace_never_leaves_the_destination_name_free`
  and `test-uu-ls-2.xsh::test_uu_ls_ls_dired_terminal_keeps_default_quoting`,
  watchdog rows excluded from matching and re-run separately). The 5 brief
  files alone went from matched 5 / refused 46 / differ 153 (204 rows) to
  matched 39 (`passed` 36, `skipped` 3) / refused 0 / differ 165 (163
  passed-to-failed, 1 watchdog, 1 host-blocked). Per-file after:
  `test-bb-awk` 0/49, `test-bb-sed-1` 1/77, `test-nvme` 2/26,
  `test-uu-ln` 28/56, `test-uu-ls-2` 4/81, `test-uu-mv-1` 57/80,
  `test-uu-mv-2` 53/66, `test-locale-metadata` 5/6, `union-types` 5/14,
  `verifier-corpus-witnesses` 24/26 (`matched/total`). Residual rows are
  runtime/execution failures exposed after checker acceptance (union runtime,
  `fs.tempfile` runtime, bb-sed parse, option-tag mismatches), outside this
  checker change; no display-conversion/unknown-field refusal remains.
  The two watchdog ids were re-run separately with `timeout 240` (`xsht test
  --exact-id`): `test_uu_ln_force_replace_never_leaves_the_destination_name_free`
  fails with `assertion failed: failure.errno == 17` (`left: null`) — the
  racer's `Path.symlink` error carries no `errno`, a runtime error-detail gap
  outside the checker; `test_uu_ls_ls_dired_terminal_keeps_default_quoting`
  exits 124 (still running after 240 s) — a terminal-mode runtime hang, also
  outside the checker. Neither is a match or a checker refusal.
- Required landing gate (`scripts/frontier.py run --candidate <WT>/.work/chain/out/xsht
  --candidate-xsh <WT>/.work/chain/out/xsh --source <MAIN>/.work/xsh-ref
  --reference-dir <WT>/apps/bxsh/compat/reference/native --protected-baseline
  <MAIN>/apps/bxsh/compat/frontier/baseline.json --timeout 30 --jobs 8
  --memory-mb 1024 --out-dir <WT>/.work/frontier/protected-gate`): exit 1
  only because of infrastructure rows; `protected.in_scope == protected.count ==
  8637`, `problems: []`, `elapsed_seconds: 1313.69`, `counts`: reference 8,637,
  matched 8,602 (`passed` 7,408, `skipped` 1,181, `failed` 13), `refused` 0,
  `differ` 35, `timeouts_excluded` 25. The 35 unmatched rows are all
  infrastructure (`timeout/candidate` 25 watchdog expirations, 6
  `error/memory-limit` at the 1024 MiB cap, 4 `error/unknown`), run while other
  lanes' frontier sweeps were competing for CPU; they were re-run against
  subset baselines from the same `baseline.json`. First rerun (`--timeout
  120 --jobs 4 --memory-mb 2048`, 35 ids, `<WT>/.work/frontier/gate-rerun`,
  elapsed 337.3 s): matched 32, refused 0, differ 3 (1 watchdog `timeout/candidate`
  `test-sender-table-stays-bounded-under-churn-and-evicts-the-least-recently-used`,
  2 `error/memory-limit` `dev/tests/test-stdlib-port.xsh::test_the_committed_fixtures_are_identified_by_digest`
  and `::test_the_unicode_workload_is_restored_when_its_bytes_change`). Second
  rerun (`--timeout 300 --jobs 2 --memory-mb 6144`, 3 ids,
  `<WT>/.work/frontier/gate-rerun3`, elapsed 160.94 s): matched 3, refused 0,
  differ 0, regressed []. Combined, all 8,637 protected ids match their baseline
  outcome (8,602 initial + 32 + 3); the 35 unmatched rows in the single initial
  gate run were CPU/memory contention infrastructure, not behaviour regressions.
  No `check.display-conversion`, `check.unknown-field`, `check.union-type` or
  other refused row appears in the gate, and no non-infrastructure protected
  row regressed.

## Coding standards

`~/.agents/instructions/coding-standards.md` gate: `standards select --base
9a39512892cc1450d0459034d7dc1ed6c71d2b81` selected `executable-contracts`
(new tests file), `os-boundaries` (the word `tempfile` in checker metadata and
probes), `typed-values` (type-name string comparisons in the checker), and
`cli-interrupt`/`lifecycle-concurrency` from the merged `origin/main`
`checker_effect_bounds_tests.blood` (not authored or changed by this lane). As
a delegated lane worker the lane diff was read directly against the standards:
no must-fix findings. `os-boundaries` is a skip (no filesystem/OS operation was
added; only type metadata and tests); `typed-values` is a skip for the type-name
spellings compared by the compiler (closed type kinds are the existing numeric
type tags, with `TY_UNION = 20` added, and diagnostics are rendered at the
checker edge); `executable-contracts` enforcement is the new
`checker_display_field_tests.blood` cases plus the existing oracle/bxsh test
entrypoints, all run below; `cli-interrupt` and `lifecycle-concurrency` are
skips for lane code (nothing installed signal hooks or handled interrupts).

## Unsupported, deferred and gaps

- Linux/musl/ELF qualification: deferred (macOS arm64 only).
- Union runtime/schema: `check.union_type`-level compile support and `is`
  matching are in place, but `.require(Union[...])` schema validation and
  union runtime method payload paths remain incomplete; `union-types.xsh`
  is 5/14 matched (9 residual rows: two `schema: unsupported target type`,
  runtime narrowing/type-test/`trim` payload paths, wider-union comparison,
  earlier-exit exclusion, `bxsh.unsupported` lint path, member naming /
  exhaustiveness, and list-invariance diagnostic detail).
- `tests/xsh/verifier-corpus-witnesses.xsh` is 24/26 matched; its two residual
  rows are union runtime cases (`test_earlier_exits_exclude_union_members`,
  `test_validated_union_member_is_narrowed_by_a_type_test`
  `bxsh.unsupported: unsupported method first`), not display conversion or
  field lookups.
- `dev/tests/test-locale-metadata.xsh` is 5/6 matched; its residual row
  (`test_the_image_is_asked_five_times_in_a_fixed_order`) is a runtime
  option-tag ordering gap, not `check.unknown-field`.
- `tests/xsh/stdlib/archive.xsh` skips its set-group-ID case on macOS (Linux
  only, same as the reference); this is host platform behavior, not a refusal.
- Generic records are instantiated by structural copying; nested defaults for
  specialized constructors and generic parameters in module-qualified types
  remain partial.
- `linux.modules` and `unix.reap_child_events` are typed as lists to match the
  bxsh fake runtime's current list representation; real Linux stream behavior
  is not qualified on macOS arm64.
- `fs.tempfile` and several newly typed `linux`/`unix` APIs remain
  runtime-unsupported in applets (`bxsh.unsupported`), so applet tests that
  reach those calls stay differ after checker acceptance.
- No silent fallback, no unsupported-as-pass; outcomes above distinguish
  checker acceptance from runtime qualification.
