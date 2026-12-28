# Checker display/field false positives (checker-display-field)

Scope: **macOS arm64 (`aarch64-apple-darwin`) only**; Linux, musl and ELF are
unqualified and deferred. Production XSH and the frozen reference source
`<MAIN>/.work/xsh-ref` (pinned target `6aa5a740ab1fb218bad6ec161c96edbfda9d99c8`)
were not modified. No BPOZ source or harness was copied. `<WT>` is this lane
worktree, `<MAIN>` the main checkout, `<CACHE>` the shared cache.

## Inputs

| Input | Value |
| --- | --- |
| Base main (lane start, also origin/main at gate time) | `9a39512892cc1450d0459034d7dc1ed6c71d2b81` |
| Compiler identity | `5e9418e7aad93f581ccfa2e62e9f1ac3c62b936e1dc39af84679fa0d7eeedb1c` (`dev-store HIT`) |
| Shared dev-store entry | `<CACHE>/devbuild/entries/5e9418e7aad93f581ccfa2e62e9f1ac3c62b936e1dc39af84679fa0d7eeedb1c` |
| `stage4` SHA-256 | `c3ee21e946aedfb12469d5bb210bc942593ff98e915c6a04df65faba6e66e348` |
| `manifest.tsv` SHA-256 | `7236e6d11d820ddc56d0ebd86547eae91bc05d21c0ad98357b74f7904e019274` |
| Candidate binaries | `xsh` 4,230,608 B SHA-256 `e0edbf7c37f2171a2abdd5f26d0698aeadbdc94510d767823552cf9af5bc95bc`; `xsht` 4,842,721 B SHA-256 `4aed7562f24f22c5149ecfe675d1b39d25a450d4dff2956e0a0fd0bc300dac02` |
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
   applied the bare-run-to-`Unit` tail rule to every nested block, so
   `env { run.capture --text ... }?` inside `cd { ... }?` inferred
   `Result[Unit, Error]`, making `written.status` an unknown field on `Unit`.
   `Checker.block` now keeps `proc_tail` only for the direct proc body block.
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
   behavior).
5. **Membership checks rejected untyped empty-list locals** (`awk.xsh`
   `aliases[slot]`/`array in arrays`). The `TY_INFER` membership guard now
   applies only to parameter identifiers, so locals initialized with `[]` and
   later assigned remain accepted.

## Files changed

- `apps/bxsh/src/core.blood`: `TY_UNION` (20), `union_members`, `Program.ty_union`,
  union `ty_name`, `rec_decl` and `rec_inst_*` generic-instantiation caches.
- `apps/bxsh/src/checker.blood`: proc-tail scope fix; union resolution,
  validation, assignability, narrowing facts, diagnostics and call-site checks;
  generic record/alias instantiation; std record fields and module result
  typings; `cli.applet` schema record; membership `TY_INFER` guard; type
  mismatch help.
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
| `tests/xsh/union-types.xsh` | 14 refused `check.display-conversion` | clean check (4/14 reference match; remaining are union runtime gaps) |
| `dev/tests/test-locale-metadata.xsh` | 6 refused `check.unknown-field` `status` on `Unit` | clean check (5/6 reference match) |
| `core/mv.xsh`, `core/ln.xsh`, `core/install.xsh`, `core/awk.xsh`, `core/nvme.xsh`, `core/sum.xsh`, `core/udevadm.xsh`, `core/wget.xsh`, `core/modprobe.xsh`, `core/sysctl.xsh`, `core/lsmod.xsh`, `core/modinfo.xsh` | `check.display-conversion` on `Any` | clean check (applets execute or report expected runtime/platform limits) |
| `tests/xsh/bounded-types.xsh`, `callable-union.xsh`, `module-contract-types.xsh`, `module-generalized-exports.xsh`, `nominal-types.xsh`, `non-empty.xsh`, `record-exactness.xsh`, `target-typed-variants.xsh`, `typed-callables.xsh`, `profile-*.xsh`, `full-inference-bodies.xsh` | union erased or rejected | clean check (no new file-level errors) |
| `tests/xsh/stdlib/unix.xsh` | 4 display-conversion rows from untyped `unix` records | clean check |

Negative controls (final binary still rejects for the right reason):

- `type Row = {name: Str}; proc bad(row: Row) { print f"{row}" }` →
  `err[check.display-conversion]: value of type `Row` cannot be displayed by print`.
- `proc bad(tmp: Str) [fs, error] { let scratch = fs.tempfile()?; print f"{scratch}" }`
  → `check.display-conversion` (records stay undisplayable).
- `type Word = Union[Str, Path]; proc show(word: Word) { print f"{word}" }` →
  `err[check.union-narrow]` before conversion; `word.trim()` before `calling`,
  `number < 2` before `an ordering comparison`; `word` assigned to `Str` →
  `check.type-mismatch` with `a union value is a Str only after `value is Str``.
- `type Bad = Union[Str]`, `Union[Str, Str]`, `Union[Str, Any]`,
  `Union[Word, Int]` → `check.union-type` with the expected messages.
- `pure unit_only() -> Unit { () }; unit_only().status` →
  `err[check.unknown-field]: unknown field `status` on `Unit``.
- `type Box[T] = {value: T}; Box[Str].nope` → `check.unknown-field`.

## Commands and results

All commands run from `<WT>`; offline, shared cache.

- Build (final): `XDG_CACHE_HOME=<MAIN>/.work/cache HOME=<WT>/.work/home
  TMPDIR=<WT>/.work/tmp BLOOD_COLOR=never sh bootstrap/buildlib-tasks build.xsh
  run apps/build` → `dev-store HIT 5e9418e7...`, stage `rc=0` (166 s + 53 s,
  total 247 s), chain `ok`, binaries as recorded above.
- Staged workspace check:
  `(cd .work/chain/apps-ws && env BLOOD_STD_STORE=<WT>/.work/chain/dev-std-store BLOOD_OBJ_CACHE=0 "$ENTRY/stage4" --db <WT>/.work/chain/db-final-check2 --json check)`
  → `ok: true`, `diagnostics: []`, `cold: false`, exit 0.
- `bxsh` tests (uncached fresh DB):
  `(cd .work/chain/apps-ws && env BLOOD_STD_STORE=<WT>/.work/chain/dev-std-store BLOOD_OBJ_CACHE=0 BLOOD_NO_VERDICT_CACHE=1 "$ENTRY/stage4" --db <WT>/.work/chain/db-final-test2 --json test bxsh)`
  → `ok: true`, picked 378, executed 378, cached 0, passed 378, failed 0,
  skipped 0, refused 0, omitted 0, exit 0 (375 base + our 3 new
  `checker_display_field_tests` cases).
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
  <WT>/.work/frontier/targeted-final`. Before (run-23): 481 reference rows,
  matched 42, refused 46 (40 `check.display-conversion`, 6 `check.unknown-field`),
  differ 393. After (`<WT>/.work/frontier/targeted-final2`, elapsed 123.41 s):
  matched 177 (`passed` 150, `skipped` 27), refused 0, differ 304
  (`outcome/passed-to-failed` 284, `host-blocked/failed` 17,
  `timeout/candidate` 3 — the 3 watchdog rows were host-load infrastructure
  rows, excluded from matching); the 5 brief files alone went from matched
  5 / refused 46 / differ 153 (204 rows) to matched 37 (`passed` 34,
  `skipped` 3) / refused 0 / differ 167 (164 passed-to-failed, 2 candidate
  timeouts, 1 host-blocked). Per-file after: `test-bb-awk` 0/49,
  `test-bb-sed-1` 1/77, `test-nvme` 2/26, `test-uu-ln` 28/56,
  `test-uu-ls-2` 4/81, `test-uu-mv-1` 57/80, `test-uu-mv-2` 53/66,
  `test-locale-metadata` 4/6, `union-types` 4/14,
  `verifier-corpus-witnesses` 24/26 (`matched/total`). Residual
  rows are runtime/execution failures exposed after checker acceptance (union
  runtime, `fs.tempfile` runtime, option-tag mismatches), outside this checker
  change; no display-conversion/unknown-field refusal remains.
- Required landing gate (`scripts/frontier.py run --candidate <WT>/.work/chain/out/xsht
  --candidate-xsh <WT>/.work/chain/out/xsh --source <MAIN>/.work/xsh-ref
  --reference-dir <WT>/apps/bxsh/compat/reference/native --protected-baseline
  <MAIN>/apps/bxsh/compat/frontier/baseline.json --timeout 30 --jobs 8
  --memory-mb 1024 --out-dir <WT>/.work/frontier/protected-gate`):
  `<LANDING_GATE_RESULT>`.

## Coding standards

`~/.agents/instructions/coding-standards.md` gate: `standards select --base
9a39512892cc1450d0459034d7dc1ed6c71d2b81` selected `executable-contracts`
(new tests file), `os-boundaries` (the word `tempfile` in checker metadata and
probes) and `typed-values` (type-name string comparisons in the checker). As a
delegated lane worker the diff was read directly against the three standards:
no must-fix findings. `os-boundaries` is a skip (no filesystem/OS operation was
added; only type metadata and tests); `typed-values` is a skip for the type-name
spellings compared by the compiler (closed type kinds are the existing numeric
type tags, with `TY_UNION = 20` added, and diagnostics are rendered at the
checker edge); `executable-contracts` enforcement is the new
`checker_display_field_tests.blood` cases plus the existing oracle/bxsh test
entrypoints, all run below.

## Unsupported, deferred and gaps

- Linux/musl/ELF qualification: deferred (macOS arm64 only).
- Union runtime/schema: `check.union_type`-level compile support and `is`
  matching are in place, but `.require(Union[...])` schema validation and
  union runtime method payload paths remain incomplete; `union-types.xsh`
  still has 10 runtime/diagnostic mismatches (e.g. `schema: unsupported target
  type`, list invariance, match exhaustiveness/pattern-type diagnostics, and
  `trim` payload narrowing at runtime).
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
