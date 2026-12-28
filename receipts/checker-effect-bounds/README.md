# Checker effect bounds: value bindings named `time` (checker-effect-bounds)

Scope: **macOS arm64 (`aarch64-apple-darwin`) only**; Linux, musl and ELF are
unqualified and deferred. Production XSH and the frozen reference source
`<MAIN>/.work/xsh-ref` (pinned target `6aa5a740ab1fb218bad6ec161c96edbfda9d99c8`)
were not modified. No BPOZ source or harness was copied. `<WT>` is this lane
worktree, `<MAIN>` the main checkout, `<CACHE>` the shared cache.

## Inputs

| Input | Value |
| --- | --- |
| Base main (lane start; unchanged at fetch) | `9a39512892cc1450d0459034d7dc1ed6c71d2b81` |
| Compiler identity | `5e9418e7aad93f581ccfa2e62e9f1ac3c62b936e1dc39af84679fa0d7eeedb1c` (`dev-store HIT`) |
| Shared dev-store entry | `<CACHE>/devbuild/entries/5e9418e7aad93f581ccfa2e62e9f1ac3c62b936e1dc39af84679fa0d7eeedb1c` |
| `stage4` SHA-256 | `c3ee21e946aedfb12469d5bb210bc942593ff98e915c6a04df65faba6e66e348` |
| `manifest.tsv` SHA-256 | `7236e6d11d820ddc56d0ebd86547eae91bc05d21c0ad98357b74f7904e019274` |
| std-store manifest SHA-256 | `345972e6124c3c35dcfa9df5095890a7af920673349419a5362148a933efc83d` |
| Candidate binaries | `xsh` 4,197,520 B SHA-256 `6097cfdcbefcbd00948ad2733e20da455841b8da553cba4cba2f6a388de2fe51`; `xsht` 4,809,665 B SHA-256 `a4a36b858a76d02b219f50c383e925186f371043a04463ee09a35a16e49b461d` |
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

## Problem measurement and fix

Run-23 strict-v2 baseline (`<MAIN>/apps/bxsh/compat/frontier/frontier.tsv.gz`):
**102 `refused/check.effect-violation`** rows, all `declared effect bound does
not cover used effects`, all in five Tier-A dev test files whose reference
outcomes are 92 `passed` and 10 `skipped`:

| File | Refused rows |
| --- | --- |
| `dev/tests/test-targets.xsh` | 47 |
| `dev/tests/test-ci-shards.xsh` | 20 |
| `dev/tests/test-cargo-steps.xsh` | 16 |
| `dev/tests/test-native-workflows.xsh` | 10 |
| `dev/tests/test-docs.xsh` | 9 |

All five files transitively import `dev/ci_shards.xsh`. Candidate
`xsht check dev/ci_shards.xsh` refused that module with `err[check.effect-violation]:
declared effect bound does not cover used effects` at `ci_shards.xsh:374:87`,
on:

```xsh
export proc recorded_times(records: List[Path]) [fs, error] -> Result[Timings, Error] {
  ...
  for time in json.read(fp"{directory}/rust-units.json")?.require(List[UnitTime])? {
    rust[time.unit] = time.ms
  }
```

Root cause: `scan_effect_node` attributed the `time` effect (bit 32) to any
`NK_DOT` whose receiver identifier was spelled `time`, regardless of what the
name resolved to. In `recorded_times`, `time` is a local binding of record type
`UnitTime` (`{unit: Str, ms: Int}`), so `time.unit` and `time.ms` are field
reads, not standard-module calls. The reference resolves the receiver name and
accepts the file; the candidate rejected the whole module, refusing every test
that imports it.

Fix (`apps/bxsh/src/checker.blood`):

- `effect_receiver_is_module` / `effect_dot_module_bit` decide whether a
  `recv.member` node is a standard module access from checker resolution
  metadata instead of spelling: the identifier's `ast_aux2` (`IDENT_STD_MODULE`
  for a standard module; locals, parameters, top-level lets and `use` modules
  are values, `0` is an identifier never evaluated as a value), the enclosing
  call's `ast_aux` (`CK_CALL_MODULE` for a resolved standard module call), and
  the member's `ast_aux2` for bare `use`-module references. A standard module
  call receiver is left unmarked by the checker, so the call kind is the
  authority; unchecked nodes stay fail-closed.
- `scan_effect_node` classifies a dot callee at its `NK_CALL` node and scans
  only the receiver subtree for that child, so a resolved call is not re-read
  as a bare member expression.
- Signal-hook effect bounds moved from `Checker.stmt` (which ran before the hook
  body was checked and so saw unresolved names) to the post-check
  `check_effect_bounds`, which now also covers the synthetic `__signal_hook_*`
  functions. Hook bodies therefore resolve local bindings the same way procs do.
- `expr` marks a bare standard-module name with the new `IDENT_STD_MODULE`
  constant instead of the shared `5u32` value also used for bare record/alias
  type names.

What was mis-flagged: a local, parameter, loop or comprehension binding named
`time` (a record `{ms, unit, ...}`) whose fields were read inside a procedure
or signal hook with an explicit effect bound.

## Files changed

- `apps/bxsh/src/checker.blood`: effect-bound module resolution
  (`IDENT_STD_MODULE`, `effect_receiver_is_module`, `effect_dot_module_bit`,
  `scan_effect_node`), signal-hook bound check moved to `check_effect_bounds`.
- `apps/bxsh/tests/checker_effect_bounds_tests.blood` (new, 2 tests): local/
  loop/comprehension/parameter `time` record fields and a signal-hook local
  `time` accepted; genuine `time.now`/`time.monotonic`/`run --timeout=time.now`
  bounds, local helper contract propagation, pure `time.now` (`check.pure-effect`)
  and signal-hook `time.sleep` refused; pure time constructors allowed.
- `receipts/checker-effect-bounds/{README.md,verify-s1.json,verify-x12a.json,verify-argv.json}`:
  sanitized receipt and oracle verification records.

## Probes and negative controls

Direct `xsht check` / `xsh` probes against reference and candidate binaries.
Probe sources are in `<WT>/.work/tmp/ceb` and `<WT>/.work/tmp/probe` (scratch).

| Probe | Reference | Base `9a395128` | Final |
| --- | --- | --- | --- |
| `dev/ci_shards.xsh` | clean | `check.effect-violation` at `374:87` | clean |
| five target files (`xsht check`) | clean | 5 files refused | clean |
| `d_time_local_field.xsh` (`for time in rows { time.ms; time.unit }`, `[fs, error]`) | clean | `check.effect-violation` | clean |
| `j_method_on_local_time.xsh` (`let time = t; time.ms`, `[fs]`) | clean | `check.effect-violation` | clean |
| `p1`..`p3` (Map index, comprehension, let local `time` fields) | clean | refused | clean |
| `param_ms.xsh` (pure/param/loop `time.ms/.unit/.label/.count`) | clean | refused | clean |
| `hook_local_ms.xsh` (`on SIGINT []` with local `time` record field) | clean | `check.effect-violation` | clean |
| `a_time_bad.xsh` (`proc f() [fs] { time.now() }`) | `check.effect-violation` | refused | refused (`check.effect-violation`) |
| `g_callee.xsh` (`proc helper() [time]` called from `[fs]`) | `check.effect-violation` | refused | refused (`check.effect-violation`) |
| `n4` (`run --timeout=time.now() true` in `[process]`) | `check.effect-violation` | refused | refused (`check.effect-violation`) |
| `n5` (`pure bad() -> Int { time.now() }`) | `check.pure-effect` | refused | refused (`check.pure-effect`) |
| `n6` (`proc stamp() [time]` called from `[fs]`) | `check.effect-violation` | refused | refused (`check.effect-violation`) |
| `n7` (`on SIGINT [] { time.sleep(1ms)? }`) | `check.effect-violation` | refused | refused (`check.effect-violation`) |
| `ok8` (`time.millis(5)`, `time.seconds(3)`, `time.duration_compact(3)` in `[fs, error]`) | clean | clean | clean |
| `e_fnref.xsh` (`let t = time.now` in `[fs]`) | `check.module-member` | `check.effect-violation` | `check.effect-violation` |

Negative controls in `apps/bxsh/tests/checker_effect_bounds_tests.blood`
(`checker_effect_bounds_genuine_time_effects_stay_refused`): `[process]` and
`[fs]` bounds with `time.now()`, `time.monotonic()`, `run --timeout=time.now()`,
a `[time]` helper called from `[fs]`, `pure` with `time.now()`
(`check.pure-effect`), and `on SIGINT []` with `time.sleep(1ms)?` all still
refuse with the expected diagnostic codes.

## Commands and results

All commands run from `<WT>`; offline, shared cache.

- Build (final): `XDG_CACHE_HOME=<MAIN>/.work/cache HOME=<WT>/.work/home
  TMPDIR=<WT>/.work/tmp BLOOD_COLOR=never sh bootstrap/buildlib-tasks build.xsh run
  apps/build` → `dev-store HIT 5e9418e7...`, `total elapsed 124s` (`bxsh.main`
  53s, `bxsht.main` 51s), rc 0; both app builds `ok: true` with `diagnostics: []`.
- Staged workspace check: `(cd <WT>/.work/chain/apps-ws && env
  BLOOD_STD_STORE=<WT>/.work/chain/dev-std-store BLOOD_OBJ_CACHE=0
  "$ENTRY/stage4" --db <WT>/.work/chain/db-final-check2 --json check)` →
  `ok: true`, `diagnostics: []` (0 diagnostics), exit 0, 11 packages.
- `bxsh` tests (uncached fresh DB): `(cd <WT>/.work/chain/apps-ws && env
  BLOOD_STD_STORE=<WT>/.work/chain/dev-std-store BLOOD_OBJ_CACHE=0
  BLOOD_NO_VERDICT_CACHE=1 "$ENTRY/stage4" --db
  <WT>/.work/chain/db-final-test --json test bxsh)` → `ok: true`, picked 377,
  executed 377, cached 0, passed 377, failed 0, skipped 0, refused 0, omitted 0,
  exit 0 (includes the 2 new `checker_effect_bounds_*` tests).
- S1 oracle (`scripts/oracle.py verify --sanitize-receipts`, `receipts/checker-effect-bounds/verify-s1.json`):
  `pass: true`, verdicts `{"match": 7}`, `problems: []`, `warnings: []`.
- x12a oracle (`x12a-selection.tsv`, `verify-x12a.json`): `pass: true`, verdicts
  `{"match": 2}`, `problems: []` (an earlier concurrent attempt hit the known
  transient harness `ProcessLookupError` setup error on one case; the clean
  rerun matches both).
- x10cli argv oracle (`x10cli-argv-selection.tsv`, `verify-argv.json`): `pass:
  true`, verdicts `{"match": 12}`, `problems: []`.
- Targeted strict-v2 sweep (`<MAIN>/scripts/frontier.py run --candidate
  <WT>/.work/chain/out/xsht --candidate-xsh <WT>/.work/chain/out/xsh --source
  <MAIN>/.work/xsh-ref --reference-dir apps/bxsh/compat/reference/native --file
  dev/tests/test-targets.xsh --file dev/tests/test-ci-shards.xsh --file
  dev/tests/test-cargo-steps.xsh --file dev/tests/test-native-workflows.xsh
  --file dev/tests/test-docs.xsh --jobs 8 --timeout 30 --memory-mb 1024
  --out-dir <WT>/.work/frontier/targeted-*`):
  - Before (base candidate binaries from `<MAIN>/.work/chain/out`, `xsht`
    `ce4cce0d...`, `xsh` `58652587...`): elapsed 0.201s, matched 0, refused 102
    (`refused/check.effect-violation` 102), differ 0, `timeouts_excluded` 0,
    `problems` []; per file refused 47/20/16/10/9.
  - After (final candidate binaries): elapsed 2.957s, matched 73 (`passed` 63,
    `skipped` 10), differ 29 (`outcome/passed-to-failed` 29), refused 0,
    `timeouts_excluded` 0, `problems` []; per file matched/differ:
    `test-targets.xsh` 31/16, `test-ci-shards.xsh` 19/1, `test-cargo-steps.xsh`
    10/6, `test-native-workflows.xsh` 10/0, `test-docs.xsh` 3/6.
- Required landing gate (`scripts/frontier.py run --protected-baseline
  <MAIN>/apps/bxsh/compat/frontier/baseline.json --timeout 30 --jobs 8
  --memory-mb 1024 --out-dir <WT>/.work/frontier/protected-gate`): elapsed
  948.492s, `protected.count` 8,637, `protected.in_scope` 8,637, matched 8,605
  (`passed` 7,411, `skipped` 1,181, `failed` 13), refused 0, differ 32,
  `timeouts_excluded` 9, `problems` [], `protected.regressed` 32; exit 1
  because those 32 protected ids failed under the 30s/1024MB gate limits while
  other lanes loaded the host. All 32 were re-run with longer limits on the
  same final binaries:
  - Rerun 1 (`--timeout 180 --jobs 4 --memory-mb 2048`, filtered baseline of
    the 32 ids): elapsed 358.321s, matched 30, differ 2, refused 0,
    `timeouts_excluded` 1, `problems` [], `regressed` 2;
  - Rerun 2 (`--timeout 600 --jobs 1 --memory-mb 8192`, filtered baseline of
    the remaining 2 ids `core/tests/test-syslog-limit.xsh::test_a_busy_sender_survives_churn_by_others`
    and `dev/tests/test-stdlib-port.xsh::test_the_unicode_workload_is_restored_when_its_bytes_change`):
    elapsed 68.797s, matched 2, differ 0, refused 0, `timeouts_excluded` 0,
    `problems` [], `regressed` [];
  - Union: all 8,637 protected ids matched across the gate and reruns (0
    refused, 0 genuine regressions; the 32 gate failures were 9 watchdogs, 10
    inner 30s timeouts, 10 memory-cap errors and 3 runner errors, all
    infrastructure under host load). Candidate digests in all three runs:
    `xsh` `6097cfdc...` 4,197,520 B, `xsht` `a4a36b85...` 4,809,665 B.

## Unsupported, deferred and gaps

- Linux/musl/ELF qualification: deferred (macOS arm64 only).
- 29 rows in the five target files are now accepted by the checker but differ
  at runtime from the reference (`outcome/passed-to-failed`): 16 in
  `test-targets.xsh`, 6 in `test-cargo-steps.xsh`, 6 in `test-docs.xsh`, 1 in
  `test-ci-shards.xsh` (73 matched: 63 passed, 10 skipped). Observed causes
  include unsupported module calls (`fs.install`, `archive.create`), `field
  access on non-record value`, `missing field`, `docker` spawn redirection
  failure, docs snippet `xsht desugar` unsupported, and test expectation
  failures. These are runtime/execution gaps exposed after acceptance, outside
  this checker-bound change. The 29 rows:

  ```
  dev/tests/test-cargo-steps.xsh::test_a_glibc_host_selects_the_musl_c_compiler_for_a_musl_target :: test.expect mismatch
  dev/tests/test-cargo-steps.xsh::test_a_test_step_builds_under_the_preload_and_runs_without_it :: standard method failed
  dev/tests/test-cargo-steps.xsh::test_build_steps_run_cargo_under_the_preload_and_test_runs_do_not :: test.expect mismatch
  dev/tests/test-cargo-steps.xsh::test_cargo_steps_forward_aliases_for_the_mold_driver_only :: test.expect mismatch
  dev/tests/test-cargo-steps.xsh::test_mold_driver_preserves_other_command_environment :: map missing XSH_OS_STRESS_REPEAT
  dev/tests/test-cargo-steps.xsh::test_native_dist_forwards_linker_args_to_both_cargo_builds :: test.expect mismatch
  dev/tests/test-ci-shards.xsh::test_native_receipts_must_match_the_weighted_shard_plan :: assertion failed
  dev/tests/test-docs.xsh::test_docs_check_names_stale_output_until_generate_rewrites_it :: assertion failed
  dev/tests/test-docs.xsh::test_docs_check_requires_exactly_the_annotated_diagnostics :: fs-read failed
  dev/tests/test-docs.xsh::test_docs_render_guide_snippets_and_their_output :: fs-read failed
  dev/tests/test-docs.xsh::test_docs_render_the_tour_page_beside_its_markdown :: fs-read failed
  dev/tests/test-docs.xsh::test_docs_show_a_snippet_as_xsht_desugar_prints_it :: xsht desugar bxsh.unsupported
  dev/tests/test-docs.xsh::test_docs_show_dedented_example_regions_and_run_the_whole_snippet :: fs-read failed
  dev/tests/test-targets.xsh::test_a_validated_target_subset_treats_other_targets_as_unexpected :: field access on non-record value
  dev/tests/test-targets.xsh::test_applet_manifest_lists_applets_aliases_and_libraries :: assertion failed
  dev/tests/test-targets.xsh::test_container_forge_for_dist_requires_explicit_linux_forge :: field access on non-record value
  dev/tests/test-targets.xsh::test_context_target_and_docker_platform_overrides :: assertion failed
  dev/tests/test-targets.xsh::test_core_archive_commands_preserve_arguments_and_resolve_adjacent_libraries :: unsupported module call fs.install
  dev/tests/test-targets.xsh::test_core_archive_contains_current_system_report :: unsupported module call fs.install
  dev/tests/test-targets.xsh::test_core_archive_rejects_conflicting_artifact_before_writing :: missing field
  dev/tests/test-targets.xsh::test_core_archive_stages_command_and_library_paths :: unsupported module call archive.create
  dev/tests/test-targets.xsh::test_dev_main_target_override_reaches_context :: parse.signal-hook failure in child
  dev/tests/test-targets.xsh::test_gate_docker_builds_with_forge_in_place_of_kache :: field access on non-record value
  dev/tests/test-targets.xsh::test_gate_docker_mounts_mold_and_kache_with_the_pinned_abi_flags :: field access on non-record value
  dev/tests/test-targets.xsh::test_linux_ci_maps_requested_architecture_and_isolates_host_products :: docker spawn redirection failed
  dev/tests/test-targets.xsh::test_linux_docker_workflows_prepare_host_writable_scratch :: fs-read failed
  dev/tests/test-targets.xsh::test_release_checksum_sidecars_keep_a_sibling_artifact_name :: field access on non-record value
  dev/tests/test-targets.xsh::test_release_validation_requires_exactly_the_nine_expected_products :: field access on non-record value
  dev/tests/test-targets.xsh::test_subprocess_wrong_directory_has_a_named_failure :: assertion failed
  ```
- Candidate does not implement the reference's `check.standard-module-shadow`
  diagnostic: `use support.helpers as time`, and a local binding named `time`
  whose member name is also a standard `time` module function (for example
  `let time = view; time.now`), are accepted by the candidate where the
  reference refuses with `check.standard-module-shadow`. Before this fix the
  bounded-proc forms were refused with the wrong code (`check.effect-violation`);
  the effect attribution is no longer wrong, but the missing shadow diagnostic
  remains a candidate gap (no TODO/roadmap edit per lane rules).
- `effect_module_bit` still only models `time` module calls; other standard
  module effects are outside this bound scan (pre-existing behaviour; `without`
  scopes and pure checks keep their own diagnostics).
