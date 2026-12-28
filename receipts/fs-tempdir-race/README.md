# Lane fs-tempdir-race — `fs.tempdir` EEXIST retry + test-gates timing

Branch `lane/fs-tempdir-race` from `origin/main` `c89143cd` (shared store identity `23bbda29cabbb774133e1eae8dc5eb7200ef6efbce6c4a430de88f5794247ca0`).
Base binaries (pre-fix): main `.work/chain/out/{xsh 4,828,128 B, xsht 5,456,849 B}` built 2026-12-28 11:54–11:55.

## Root cause

`apps/bxsh/src/evaluator.blood::Machine.xa_fs_temp_root` named each root
`<base>/xsh-fsroot-<pid>-<m.tmp_counter>`, where `m.tmp_counter` is per-`Machine` and starts at 0.
Two `Machine`s in one process (e.g. an outer script holding a `fs.tempdir()` root live while a
nested `test.expect` evaluates another script in the same process) both ask for counter 1, so the
second `create_dir_mode(path, 0o700)` gets `EEXIST` and returns
`fs-tempdir: <base>/xsh-fsroot-<pid>-1: File exists (os error 17)`. The same failure occurs when a
killed/reused-pid process leaves a stale root directory at that name. Pair 33–34
(`receipts/frontier/diag-runs-33-34/README.md`) caught it on two non-protected
`tests/xsh/system-report.xsh` rows.

Reference contract (`.work/xsh-ref/src/modules/fs.rs`): `fs.tempdir` adopts
`tempfile::TempDir::new()` (random suffix); the rooted helper `TempRoot::create_in` also retries
`ErrorKind::AlreadyExists` (up to 64 attempts) with a per-attempt suffix. The candidate keeps its
existing externally visible `xsh-fsroot-<pid>-<n>` shape and adds the same retry shape.

## Fix

`apps/bxsh/src/evaluator.blood` (`xa_fs_temp_root`, helper `xa_fs_temp_root_kind_exists`):

- retry the `create_dir_mode(path, 0o700)` loop up to 4096 attempts, incrementing `m.tmp_counter`
  before each attempt so `m.tmp_counter` reflects the created root;
- retry only on `std.sys.IoKind.Exists` or `IoKind.Other { code }` with `code == EEXIST` (17);
- every other `IoError` keeps the previous `fs-tempdir` + `x12a_io_err_message` + `xa_io_errno`
  mapping (e.g. EACCES/ENOTDIR unchanged);
- a collision-exhausted loop returns `fs-tempdir` with errno -1 (unreachable in practice).

Regression tests in `apps/bxsh/tests/fs_tempdir_tests.blood` (4 tests):

- `fs_tempdir_retries_when_first_name_is_taken`: pre-creates the first expected name as a
  directory, asserts `tempdir_in` succeeds at `-2`, mode 0700, next call gets `-3`, both distinct,
  and `close()` removes both roots while the pre-existing collision directory remains;
- `fs_tempdir_two_machines_in_one_process_get_distinct_roots`: two fresh `Machine`s in one
  process create roots in one base (first gets `-1`, second retries to `-2`);
- `fs_tempdir_nested_test_expect_machine_gets_distinct_root`: outer root stays live while a nested
  `test.expect` script creates its own root (outer `-1`, inner `-2`);
- `fs_tempdir_default_base_twice_is_distinct_and_closes`: two sequential `fs.tempdir()` calls
  under the default base are distinct and close removes both.

Before/after negative control (same nested-`test.expect` script, explicit base dir; pre-fix binary
= main `.work/chain/out/xsh`, post-fix = lane `.work/chain/out/xsh`):

```
outer script: let outer = fs.tempdir_in(base)?; print (outer.host_path()?.display());
              let got = test.expect(0, inner_src, status: 0)?; outer.close()
inner script: let inner = fs.tempdir_in(base)?
before: err: fs-tempdir: <base>/xsh-fsroot-16685-1: File exists (os error 17)   (rc=3)
after:  outer -1, inner -2, both succeed                                        (rc=0)
```

## Verification

All commands ran on the lane worktree binaries (`.work/chain/out/{xsh,xsht}`) with the shared
store/entry `23bbda29…`; `check`/`test bxsh` were uncached
(`BLOOD_OBJ_CACHE=0 BLOOD_NO_VERDICT_CACHE=1`, `BLOOD_STD_STORE=.work/chain/dev-std-store`,
`HOME=.work/chain/home`, `TMPDIR=.work/tmp`).

| check | result |
|---|---|
| `stage4 --json check` (fresh db `db-fs-tempdir-check2`) | `ok: true`, `diagnostics: []` |
| `stage4 --json test bxsh` (fresh db `db-fs-tempdir-test2`) | picked 413, executed 413, passed 413, failed 0, skipped 0, refused 0, `ok: true`, `exit_code: 0` |
| oracle s1 (`selection.tsv`, `reference-set.json`) | 7 match, `pass: true`, `problems: []` |
| oracle x12a (`x12a-selection.tsv`, TRF-23 record) | 2 match, `pass: true`, `problems: []` |
| oracle argv (`x10cli-argv-selection.tsv`, TRF-39 record) | 12 match, `pass: true`, `problems: []` |

### Targeted frontier (candidate lane `xsht`/`xsh`, `--source <MAIN>/.work/xsh-ref`,
`--baseline <MAIN>/apps/bxsh/compat/frontier/baseline.json`, `--jobs 4 --timeout 300 --memory-mb 4096`)

| file | elapsed s | reference | matched | differ | protected in_scope/matched | protected.regressed | problems |
|---|---:|---:|---:|---:|---:|---|---|
| `tests/xsh/system-report.xsh` run 1 (`frontier-sr-1`) | 9.402 | 140 | 136 | 4 | 3 / 3 | `[]` | `[]` |
| `tests/xsh/system-report.xsh` run 2 (`frontier-sr-2`) | 8.277 | 140 | 136 | 4 | 3 / 3 | `[]` | `[]` |
| `dev/tests/test-gates.xsh` run once (`frontier-tg-1`) | killed at 22 min | | | | | | |

The `dev/tests/test-gates.xsh` file-wide frontier run was started once at `--jobs 4 --timeout 300
--memory-mb 4096` but killed after 22 min on the captain's time-box instruction; the file is
CPU-bound (each exact-id `xsht test` takes minutes, see timing below), so the file run is not a
useful lane gate. Main gating stays with the captain.

No `fs-tempdir` row appears in either system-report run (grep count 0 in both
`frontier.tsv`). Both runs produced the same 4 non-protected differ rows, all pre-existing
unrelated surfaces:

- `test_system_report_checker_rejects_live_collection_in_pure_code` — `test.expect` did not behave as expected;
- `test_system_report_command_usage_retains_invalid_section_cause` — `"err: SystemReportCliError.Usage:" in outcome.stderr`;
- `test_system_report_storage_parses_mountinfo_escapes_and_stacked_mounts` — `bxsh.unsupported: unsupported root method filesystem_stats`;
- `test_system_report_storage_usage_skips_shadowed_and_automount_descendants` — `bxsh.unsupported: unsupported root method filesystem_stats`.

### `dev/tests/test-gates.xsh::test_frontend_scenario_and_owner_are_explicit` solo timing

Measured 2026-12-28T21:49:38Z from `.work/xsh-ref` with
`/usr/bin/time -l .work/chain/out/xsht test --exact-id dev/tests/test-gates.xsh::test_frontend_scenario_and_owner_are_explicit`
(`HOME`/`TMPDIR` under the lane `.work`, `PATH` with lane out):

```
1 passed; 0 failed; 0 skipped
353.91 real   331.06 user   3.18 sys   63504384 maximum resident set size
rc=0
```

The test passes but is CPU-bound far above 60 s solo (explaining pair 33 `timeout/candidate` at
300 s; pair 34 matched). Added a row to `receipts/frontier/performance-debt.md` section B (CPU/wall
debt) as requested. No code change made for it.

## Gaps

- Full 10,893 protected landing gate not run in this lane (captain gates main); only the
  `tests/xsh/system-report.xsh` targeted runs were completed with `--baseline`.
- `dev/tests/test-gates.xsh` file frontier run was killed after 22 min (CPU-bound file), so no
  file-level numbers for it; only the solo timing of `test_frontend_scenario_and_owner_are_explicit`.
- `receipts/frontier/performance-debt.md` is a shared file; the edit is one appended table row in
  section B.
- Earlier in the lane's first full `test bxsh` attempt (before final test-file fixes, while other
  lane stage4 builds were running), the pre-existing `runtime_fs_prims_mounts_statvfs_data_ranges`
  test failed once; it passed in isolation and in the final full 413/413 run. Not caused by this
  change (no tempdir involvement), recorded as an observed load flake.
