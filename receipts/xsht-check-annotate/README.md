# Lane xsht-check-annotate — `xsht check --annotate` and `--compare-with/--candidate-root`

Branch: `lane/xsht-check-annotate` (worktree `.work/wt/xsht-check-annotate`, from main `fe8e7314`).
Toolchain identity: `23bbda29cabbb774133e1eae8dc5eb7200ef6efbce6c4a430de88f5794247ca0` (store HIT, `SDKROOT` per common.md).

## Root cause

`apps/bxsh/src/bxsht_runner.blood` parsed `--annotate[=POLICY]` and `--compare-with/--candidate-root` but deliberately emitted `xsht: bxsh.unsupported` and exited 2. The help text in `api_data.blood` already described both features. Two pinned bxsh tests (`xsht_tooling_gaps_tests.blood`) also expected the stubbed `bxsh.unsupported` string for compare-with with no explicit entry.

## What was implemented

In `apps/bxsh/src/bxsht_runner.blood`:
- `xsht check --annotate[=POLICY]`: policy parser (`default(s)`, `signature(s)`, `all`, `none`, `params`, `returns`, `exports`, `locals`, comma list; bare `--annotate` reads `[check] annotate` from `xsht-config.ini`). Inferred annotations are inserted in place after load/check/lower/verify succeed with zero diagnostics: exported bindings (all typed values), non-exported bindings only for nontrivial types (List/Map/Result/Option/Command/callables), defaulted parameters, and exported proc defaulted returns (`-> Result[Unit, Error]`). Applied edits are re-parsed, formatted (spacing + config line width with long parameter-list wrapping) and written back; no write on check/lower errors. The existing formatter is reused; blank-line normalization around top-level declarations/doc comments is done in the annotate path.
- `xsht check --compare-with ORIGINAL_ROOT --candidate-root CANDIDATE_ROOT PATH...`: candidate `.xsh` source walk (skipping symlinks, `.git`, `.work`, `target`, `node_modules`), extra/missing source checks, entry resolution and symlink-identity checks (canonical target relative path must match original), loaded-module mapping (candidate imports must resolve to the same relative source as the original), exported type-name sets, callable/CLI interface comparison (export visibility, pure/caps, parameter names/types/defaults/rest, generic-vs-concrete generalization with `[expected-private-generalization]` / `[interface-drift]`, CLI parsing contracts), checked-body fingerprints (calls, non-plain local annotations, used effects, parameter tail/access classification) with `[checked-body-drift]` / `[expected-private-generalization]`. Reports `xsht check interface qualification: N callable, M CLI` on stdout and `xsht: interface qualification failed: ...` on stderr with exit 2. Rejects `--compare-with` combined with `--annotate` or `--summary`.
- `apps/bxsh/src/xsht_tool.blood`: `XsToolCfg` gained `annotate_set` / `annotate_classes` parsing of `[check] annotate` (single and indented continuation lines).
- `apps/bxsh/tests/xsht_tooling_gaps_tests.blood`: updated the pinned stub assertion (`--compare-with orig --candidate-root cand` with no entries) from `xsht: bxsh.unsupported` to `xsht: interface qualification failed: ...`.

## Verification

Build: `sh bootstrap/buildlib-tasks build.xsh run apps/build` (env per common.md) → store HIT `23bbda29…`, rc 0, both `bxsh.main` and `bxsht.main` ok.

Targeted frontier (latest protected baseline 12,828 ids; five affected files; `--jobs 1 --timeout 300 --memory-mb 8192`):

Command:
```
python3 <MAIN>/scripts/frontier.py run --candidate "$PWD/.work/chain/out/xsht" --candidate-xsh "$PWD/.work/chain/out/xsh" \
  --source <MAIN>/.work/xsh-ref --baseline <MAIN>/apps/bxsh/compat/frontier/baseline.json \
  --file tests/xsh/check-compare.xsh --file tests/xsh/tooling-check.xsh --file tests/xsh/signature-cli.xsh \
  --file tests/xsh/tooling-check-session.xsh --file tests/xsh/error-families.xsh \
  --jobs 1 --timeout 300 --memory-mb 8192 --out-dir "$PWD/.work/tmp/after5b"
```
- Before (baseline binary): 129 tests in scope, matched 44, differ 85. Per file candidate matches: check-compare 1/16, tooling-check 32/58, signature-cli 4/18, tooling-check-session 0/11, error-families 7/26.
- After: 129 tests in scope, matched 66, differ 63; `protected`: in_scope 44, matched 44, `regressed: []`; `problems: []`. Per file: check-compare 16/16 (+15), tooling-check 39/58 (+7), signature-cli 4/18, tooling-check-session 0/11, error-families 7/26. Net +22 matched rows.
- All 16 `tests/xsh/check-compare.xsh` rows match (15 flipped).
- `tooling-check.xsh`: 6 annotate rows flipped (`rewrites_safe_annotations`, `locals_rewrites_local_shapes`, `uses_exact_configured_classes`, `skips_unsafe_or_unhelpful_types`, `rewrites_only_requested_script`, `uses_xsht_config_line_width`) plus `classifies_private_generalization_and_interface_drift` (7 total).
- Negative controls are covered by the check-compare rows (`rejects_*` mutations, retargeted symlinks, unpaired sources, external imports all pass and reject with status 2) and by the lane's wrong-diagnostic smoke checks.

Other checks:
- apps check: `stage4 --db <WT>/.work/chain/db-annotate-check --json check` from `.work/chain/apps-ws` → `ok: true`, 0 diagnostics, rc 0.
- `test bxsh`: 425 passed, 0 failed (425 executed), rc 0. (First run was 424/1: the one failure was the pinned `bxsh.unsupported` expectation in `xsht_tooling_gaps_tests.blood`, updated above.)
- Oracles: s1 7/7, x12a 2/2, argv 12/12, all `problems: []`.

## Gaps (rows still differing and why)

- `tooling-check.xsh`: 4 annotate rows and 2 compare rows remain candidate-failed for reasons outside this lane:
  - `test_check_annotate_does_not_write_on_dynamic_boundary_errors`: our annotate path correctly writes nothing on errors, but candidate `xsht check` currently exits 0 on the unchecked JSON boundary fixture (no `err[check.dynamic-boundary]`) — checker dynamic-boundary gap.
  - `test_check_annotate_keeps_generic_locals_in_distinct_modules`, `test_check_annotate_preserves_imported_generic_aliases`, `test_check_annotate_uses_call_result_types`, `test_check_compare_classifies_preserved_instance_body_generalization`, `test_check_compare_preserves_public_type_names`: the xsht assertions pass, then the test body itself fails with `fs-read`/`fs-write` relative path errors under `cd (root)` (`main.xsh` / `candidate/main.xsh` "No such file or directory") — candidate `xsh` evaluator gap for relative paths inside `cd` scopes, not injectable from this lane.
- `signature-cli.xsh` (4/18 matched), `tooling-check-session.xsh` (0/11), `error-families.xsh` (7/26) remaining rows are unrelated CLI/lint/checker features, not annotate/compare.
