# struct-invariance — nested module identity, structural records, linux storage types

Lane `lane/struct-invariance`, from `origin/main` `51fcf321` (strict-v2 baseline
12,116). Build: store HIT identity
`23bbda29cabbb774133e1eae8dc5eb7200ef6efbce6c4a430de88f5794247ca0`
(`SDKROOT` pin per `docs/toolchain.md`).

## Root cause

### `test-smartctl.xsh` — duplicate module loads across import spellings

`core/smartctl.xsh` imports `lib.smart_json as j` while `core/lib/smart_ata.xsh`
and `core/lib/smart_scsi.xsh` import `smart_json as j`. Under
`test.run_script`, the nested module loader (`xa_nested_load_use_items` in
`apps/bxsh/src/evaluator.blood`) deduplicated imports only by the spelled
`use` path (`xa_find_loaded_module` compares `mod_name`). Both spellings
resolve to the same file (`core/lib/smart_json.xsh`) but were loaded as two
`Program` modules with two file records and two `Member` record declarations.

The checker's `canonical_module` deduplicates by `mod_file` (the distinct file
ids), so both module-owned `Member` records stayed distinct. List storage
checks (`members += ata.info_json(...)`) call `ty_eq`; candidate `ty_eq`'s
record branch only fell back to structural comparison when one side had
`rec_module == NONE` (a builtin/anonymous record). Two module-declared
`{key: Str, value: Any}` records therefore compared unequal and the compound
assignment reported `check.type-mismatch` (`expected List[Member], found
List[Member]`, `a List is invariant in its element type`). The reference
resolves the same file to one canonical module (`module_key`,
`src/loader.rs`, and reference `Type::Record` carries no declaration
identity), so both `Member` spellings are the same structural record; it
accepts the generated script.

### `test-storage.xsh` — missing linux storage result types

`std_module_result` in `apps/bxsh/src/checker.blood` returned `Unit` or `Any`
for the linux storage primitives used by `core/lib/storage.xsh`:
`linux.block_signatures` → `Result[Unit]` (`for item in probed` became
`check.for-source: cannot iterate over Unit`, storage.xsh:746),
`linux.block_devices` → `Result[Any]` (display errors at storage.xsh:889),
`linux.blkid`/`linux.blockdev_info`/`linux.loop_list`/`linux.loop_attach`/
`linux.fstrim` likewise unresolved or `Unit` (`unknown field` on
`blockdev_info` fields, `display-conversion` on `Any`/`Unit`). The whole
`storage` module failed checking and all 44 `test-storage.xsh` rows were
`refused/check.for-source`.

## Changes

- `apps/bxsh/src/evaluator.blood`: `xa_nested_load_use_items` now resolves
  each import through `xa_nested_canonical` (`std.sys.Fs.resolve`) and shares
  an existing module via `find_module_canon` (adding an alias module with the
  same root/file/canon), matching the CLI loader's canonical module dedupe in
  `apps/bxsh/src/loader.blood`.
- `apps/bxsh/src/checker.blood`:
  - `ty_eq` / `ty_eq_shallow` collapsed into recursive `ty_eq_depth` (depth
    cap 32). Plain record equality is structural for any non-nominal records
    (same field count, names, recursively equal field types), regardless of
    declaring module; nominal records keep declaration identity
    (`rec_nominal`), collection records only match themselves, and builtin
    `Record`/`Status`/`RunResp` special cases are preserved.
  - Added `LinuxBlockDevice`, `LinuxBlockSignature`, `LinuxBlkid`,
    `LinuxBlockdevInfo`, `LinuxLoopDevice` builtin record shapes and concrete
    `std_module_result` return types for `block_devices`,
    `block_signatures`, `blkid`, `blockdev_info`, `loop_list`, `loop_attach`,
    `fstrim`, matching the reference registry
    (`crates/xsh-registry/src/signature/modules.rs`, `records.rs`).
- `apps/bxsh/tests/frontier_type_mismatch_tests.blood`: regression cases for
  structurally identical plain records across declarations in list `+=`,
  rejected mismatched-field plain records, and rejected plain-record list
  where a nominal type is expected.

## Verification commands

- Build: `SDKROOT=… TRANSFUSION_DEV_STORE=<MAIN>/.work/cache/devbuild sh bootstrap/buildlib-tasks build.xsh run apps/build` (expect store HIT `23bbda29…`).
- Single-file check: `cd <MAIN>/.work/xsh-ref && PATH=<WT>/.work/chain/out:$PATH <WT>/.work/chain/out/xsht check core/lib/storage.xsh` (also `core/smartctl.xsh`).
- Exact test: `PATH=<WT>/.work/chain/out:$PATH <WT>/.work/chain/out/xsht test --exact-id core/tests/test-smartctl.xsh::test_abort_sends_the_abort_subcommand`.
- Targeted frontier:
  ```sh
  env HOME="$PWD/.work/home" TMPDIR="$PWD/.work/tmp" BLOOD_COLOR=never python3 <MAIN>/scripts/frontier.py run \
    --candidate "$PWD/.work/chain/out/xsht" --candidate-xsh "$PWD/.work/chain/out/xsh" \
    --source <MAIN>/.work/xsh-ref --baseline <MAIN>/apps/bxsh/compat/frontier/baseline.json \
    --file core/tests/test-smartctl.xsh --file core/tests/test-storage.xsh \
    $(for f in core/tests/test-nvme.xsh tests/xsh/checker-records.xsh tests/xsh/checker-modules.xsh \
      tests/xsh/checker-commands.xsh tests/xsh/checker-boundaries.xsh tests/xsh/checker-results.xsh \
      tests/xsh/dynamic-module-imports.xsh tests/xsh/parametric-records.xsh tests/xsh/local-inference.xsh \
      tests/xsh/full-inference-record-constructors.xsh tests/xsh/generic-record-field-guards.xsh \
      tests/xsh/union-types.xsh; do printf -- "--file %s " "$f"; done) \
    --jobs 4 --timeout 300 --memory-mb 8192 --out-dir "$PWD/.work/tmp/gate-targeted"
  ```
  (the earlier per-file smartctl/storage before/after gates used `--jobs 1` and separate
  out dirs under `.work/tmp`).
- Apps check: `(cd .work/chain/apps-ws && env BLOOD_STD_STORE="$PWD/../dev-std-store" BLOOD_OBJ_CACHE=0 BLOOD_NO_VERDICT_CACHE=1 BLOOD_COLOR=never HOME="$PWD/../home" TMPDIR="$PWD/../tmp" "$ENTRY/stage4" --db "$PWD/../db-struct-check" --json check)`.
- `test bxsh`: same with `--db "$PWD/../db-struct-test" --json test bxsh`.
- Oracles: `python3 scripts/oracle.py verify …` with `apps/bxsh/parity/selection.tsv`, `apps/bxsh/parity/x12a-selection.tsv` (`receipts/TRF-23/reference-set.json`), and `apps/bxsh/parity/x10cli-argv-selection.tsv` (`receipts/TRF-39/argv-reference-set.json`).

## Numbers

Build:

- `apps/build`: store HIT `23bbda29…`, `xsh` + `xsht` built, rc=0.

Frontier targeted runs (`frontier.py run --baseline
<MAIN>/apps/bxsh/compat/frontier/baseline.json --jobs 1 --timeout 300
--memory-mb 8192`, candidate `.work/chain/out`):

- `core/tests/test-smartctl.xsh` (55 tests; 8 protected in scope):
  - before: 8 match, 47 differ (`outcome/passed-to-failed`, all detail
    `check.type-mismatch`)
  - after: 19 match, 36 differ; 11 rows flipped to match
    (`protected.in_scope == protected.matched == 8`, `regressed []`,
    `problems []`)
- `core/tests/test-storage.xsh` (44 tests; 0 protected):
  - before: 0 match, 44 differ (`refused/check.for-source`)
  - after: 39 match (26 reference-skipped via `requires.linux_kernel` on
    macOS + 13 passed), 5 differ (`protected.in_scope 0`, `regressed []`,
    `problems []`)

Reference-vs-candidate probes (`.work/tmp/probe2`, small scripts run with `.work/ref/xsh`
and candidate `xsh`):

- two modules each declaring `{x: Int}`: reference prints `2` for `List[a.A] +=
  List[b.B]`; candidate before the fix rejected `expected List[A], found
  List[B]`.
- two records `type A = {x: Int}` / `type B = {x: Int}` in one module:
  reference prints `1`; candidate before the fix rejected.
- nested `{inner: InnerA}` vs `{inner: InnerB}`: reference prints `1`.
- differing field names `{x, y}` vs `{x, z}`, differing field type `y: Str`
  vs `y: Str?`, and distinct nominal types `N` vs `M`: reference rejects;
  these are the negative controls the `ty_eq_depth` fix must keep rejecting.

Final build (with `ty_eq_depth` and regression cases), `apps check`:

- `apps/build`: store HIT `23bbda29…`, rc=0 elapsed 49s.
- `stage4 --json check`: `ok: true`, `diagnostics: []`, head
  `c983599bff5f46bd1257572fd4818ea4da621a74c02ed405ae00b858f6ba46c1`.
- `stage4 --json test bxsh` (fresh `db-struct-test`):
  `ok: true`, picked 423, executed 423, passed 423, failed 0, skipped 0,
  refused 0.
- `xsht check core/lib/storage.xsh` and `xsht check core/smartctl.xsh`:
  1 file, no diagnostics.
- Oracles after final build: s1 `pass: true`, `match: 7`; x12a
  `pass: true`, `match: 2`; argv `pass: true`, `match: 12`; all `problems: []`.
- Targeted frontier (14 files, `--jobs 4 --timeout 300 --memory-mb 8192`):
  307 tests, 162 matched (136 passed + 26 skipped), 145 differ;
  `protected.in_scope == protected.matched == 112`, `protected.regressed []`,
  `problems []`. Per-file: smartctl 19/55, storage 39/44, nvme 4/26;
  `tests/xsh/checker-records` 12/24, `checker-modules` 12/29,
  `checker-commands` 4/9, `checker-boundaries` 12/18,
  `checker-results` 12/19, `dynamic-module-imports` 1/11,
  `parametric-records` 8/11, `local-inference` 24/34,
  `full-inference-record-constructors` 5/8,
  `generic-record-field-guards` 4/5, `union-types` 6/14 — all matched counts
  equal their baseline values (zero protected regressions).
- Candidate probe results after final build: `main` (cross-module `List[a.A]
  += List[b.B]`) prints `2`, `same` prints `1`, `nested` prints `1`;
  `diffname`, `difftype`, `nomnom`, `nom2`, `nom4` reject with
  `check.type-mismatch`; `nom` accepts. Reference results for these probes are
  identical except `nom3` (reference accepts `List[Package]` into
  `List[Listing]`, candidate rejects; recorded below).
- Exact `xsht test --exact-id
  core/tests/test-smartctl.xsh::test_abort_sends_the_abort_subcommand`:
  the generated `smartctl-2` now checks clean (no `err[check.type-mismatch]`;
  stderr empty), and the script fails at runtime with status 2
  (`Read Device Identity failed: real linux.* primitives are only available
  on Linux` in stdout), the storage-fixture gap below.
- Standards: `~/.local/bin/standards select --base 51fcf321` selected
  `executable-contracts` and `typed-values`; self-reviewed (no subagents per
  lane brief). New behavior is covered by executable regression cases in
  `frontier_type_mismatch_tests.blood`; the checker/loader changes add no new
  stringly-typed closed sets or free-form-text decisions.

## Gaps

- smartctl 36 remaining differ: runtime `test.linux_fake` storage fixture is
  not implemented/propagated in the candidate evaluator (`real linux.*
  primitives are only available on Linux`). The nested runner creates a fresh
  `Machine` (`x12a_run_nested_plain`/`x12a_run_nested`) without carrying the
  parent's `linux_fake_active`/keys/values, and the fake dispatch only covers
  `meminfo`, `modules`, `disk_usage`, `is_mountpoint`, `sysctl_*`, `file_*`,
  `kill_all`, `mknod`; smartctl needs fake `sg_io`, `ata_*`, `nvme_*`,
  `block_devices`, `storage_candidates` and storage's `blkid`.
- storage 5 remaining differ: `blkid`, `mount`, `umount_all` (`linux-unsupported`),
  `blockdev` on regular files (candidate succeeds where the reference rejects),
  and the `sfdisk` write path.
- Candidate still does not allow reference's nominal-to-base stored widening
  inside lists (`List[Package]` into `List[Listing]` is accepted by reference,
  rejected by candidate); left unchanged to avoid touching nominal checks
  beyond this lane's structural-record fix.
