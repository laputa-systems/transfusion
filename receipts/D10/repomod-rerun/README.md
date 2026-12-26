# D10 Repomod workloads rerun on main f0ff3609 (macOS arm64)

## Scope

- Host and target: macOS arm64 (`Darwin arm64`, macOS 27.3, kernel 27.3.0, Apple
  clang 21.0.0) only. Linux, musl and ELF are unrun and unqualified.
- Lane `lane/repomod-rerun` on base `origin/main`
  `f0ff3609fc8b867b24331cc6cbd5ee80b9a19299` (PR #49 CLI grammar, PR #53 Repomod
  runtime). Receipts-only: no `apps/`, `libs/`, `scripts/`, `locks/`,
  `provenance/`, `upstream/`, `TODO.md`, `docs/` or existing `receipts/D10/`
  file changed.
- Re-ran the five unchanged Repomod workloads (`workflows`, `languages`,
  `substitute`, `missing`, `titles`) from the pinned BPOZ `fleet-pinned.py`
  contract with current main's `xsh` in isolated `sandbox-exec` cells and
  compared byte for byte against the recorded reference outputs in
  [`../repomod/`](../repomod/README.md).
- Also re-ran the D10 `ci_filter` qualification with current main binaries;
  results are in [`d10/`](d10/README.md).

**Result: 0 of 5 Repomod workloads pass.** All five still fail identically at
the checker stage before lowering or execution: exit 2, empty stdout,
323,718 B stderr with 1,333 `err[check.*]` diagnostics, first at
`cli.xsh:760:30`. The fresh reference runs match the recorded reference
outputs byte for byte. The D10 `ci_filter` qualification remains PASS.

## Inputs and digests

Pinned sources were exported offline with `git archive` into disposable
`<WT>/.work/tmp/repomod/source/{stuff,buildlib}` and matched the baseline
receipt digests:

| Input | Commit / tree | Verified digest |
| --- | --- | --- |
| Stuff (`3bc0b34c`) | commit `3bc0b34cddd332c4b0ceaaaa334e0fff2b743068`, tree `0fa09940374ba0ecc2d2bf91df28c196f617f378` | tar sha256 `0edcfdf576c2a78d36c29b2c5449997f54ae106b65ba2ccb2a41d7b1b59d50a5`; staged manifest sha256 `37800bc91a22b68d9038a0f52798743827497cd09070eea7c620f06d91df56b2` |
| Buildlib (`57aabfcf`) | commit `57aabfcf3b933e810193cf271f84a95f17e5ae0f`, tree `3a477b02c2089cb18ddf8ab7a2ff73fa7a7896a3` | tar sha256 `3318e3f8bbfff0dc153d3b7c443db5d6f0b7eda9058569150d1a91214f6b622e`; staged manifest sha256 `20a6986945a266ee81c8a9f6747223f760d132fc6f49d7b5d7658b6ae86d5a8d` |
| `xsh/repomod/cli.xsh` | Stuff pin | 36,169 B, sha256 `34a725990c23b372c76b9eb5dc49ddc87c286b169f39e254138392ddedff0bb4` |
| `fleet/catalog.toml` | Stuff pin | 46,748 B, sha256 `2daf0d2344b2fd1185a981cd8968cf31390d8a87c7627a0c3283ff63f4ea00b6` |
| `fleet/policy/owned-substitutes.toml` | Stuff pin | 33,023 B, sha256 `8f4ef7f32c4c4a142a75198918eb957c8007434ce5ba02bce777dd8e7ffb252e` |

Subtree file counts match the baseline: `xsh/repomod` 412, `xsh/fleet` 25,
`xsh/ci` 10. All 11 Buildlib action files are present in the staged export.

| Role | Bytes | SHA-256 |
| --- | ---: | --- |
| Reference Rust XSH (`<reference-xsh>`) | 48,232,880 | `8e73634a55cc904b7373f4cebe94939064c84646c6436ae6e8dfac010259352c` |
| Candidate `xsh` (`<candidate-xsh>`) | 1,763,616 | `12d8193fc770f0c87ada9fc7e169cd1650494abd93f0e8955683ecc6c3a1951f` |
| Candidate `xsht` (`<candidate-xsht>`) | 2,028,449 | `ea0d30054b09306d80f33e4e34dca2d8829af6e486a05fce2b0b82f5fcf08f0d` |

Build inputs and store entry: dev-store identity
`5e9418e7aad93f581ccfa2e62e9f1ac3c62b936e1dc39af84679fa0d7eeedb1c` (HIT),
`stage4` 45,679,059 B sha256
`c3ee21e946aedfb12469d5bb210bc942593ff98e915c6a04df65faba6e66e348`, sealed
std-store manifest sha256
`345972e6124c3c35dcfa9df5095890a7af920673349419a5362148a933efc83d`,
`sysroot.k2` 9,295 B sha256
`76653b87d6afc0ea716b385377d17257d6b012ccf1c10673d25b5f5ae229786a`.

## Commands run

Build and staging from `<WT>`:

```sh
export XDG_CACHE_HOME=<CACHE> TRANSFUSION_CACHE=<CACHE> \
  HOME="$PWD/.work/home" TMPDIR="$PWD/.work/tmp" BLOOD_COLOR=never
mkdir -p .work/home .work/tmp
sh bootstrap/buildlib-tasks build.xsh run apps/build

git -C <STUFF-REPO> archive --format=tar 3bc0b34cddd332c4b0ceaaaa334e0fff2b743068 \
  > .work/tmp/repomod/stuff.tar
mkdir -p .work/tmp/repomod/source/stuff
tar -xf .work/tmp/repomod/stuff.tar -C .work/tmp/repomod/source/stuff
git -C <BUILDLIB-REPO> archive --format=tar 57aabfcf3b933e810193cf271f84a95f17e5ae0f \
  > .work/tmp/repomod/buildlib.tar
mkdir -p .work/tmp/repomod/source/buildlib
tar -xf .work/tmp/repomod/buildlib.tar -C .work/tmp/repomod/source/buildlib
mkdir -p .work/bin
cp .work/chain/out/xsh .work/bin/xsh
cp .work/chain/out/xsht .work/bin/xsht
cp <MAIN>/.work/ref/xsh .work/bin/ref-xsh
```

Repomod workload rerun:

```sh
python3 receipts/D10/repomod-rerun/run_repomod.py \
  --reference-xsh .work/bin/ref-xsh --candidate-xsh .work/bin/xsh \
  --stuff .work/tmp/repomod/source/stuff \
  --buildlib .work/tmp/repomod/source/buildlib \
  --out receipts/D10/repomod-rerun \
  --summary receipts/D10/repomod-rerun/summary.json \
  --scratch .work/tmp/repomod-rerun/scratch
```

`run_repomod.py` differs from [`../repomod/run_repomod.py`](../repomod/run_repomod.py)
by the candidate `xsh` digest pin, rerun ticket/commit metadata, recorded
reference comparison, per-case pass/fail, first differing line, and diagnostic
breakdown. The full diff is [`run_repomod.diff`](run_repomod.diff). Inputs,
sandbox profile, argv, stdin and environment for the five cases are unchanged
from the baseline.

D10 `ci_filter` qualification:

```sh
python3 receipts/D10/repomod-rerun/d10/run_qualification.py \
  --candidate-xsh .work/bin/xsh --candidate-xsht .work/bin/xsht \
  --reference-xsh .work/bin/ref-xsh \
  --fixtures receipts/D10/fixtures \
  --out receipts/D10/repomod-rerun/d10/runs \
  --summary receipts/D10/repomod-rerun/d10/summary.json \
  --controls-out receipts/D10/repomod-rerun/d10/negative-controls.json \
  --controls-evidence receipts/D10/repomod-rerun/d10/negative-controls \
  --scratch .work/tmp/d10-repomod-rerun
```

## Per-case results

All candidate runs are identical because every invocation loads and checks the
same `cli.xsh` module graph before dispatch:

- candidate: exit 2, stdout 0 B (`e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`), stderr 323,718 B (`b2db929a12c9f45967749cf811454b5af7f23e80d3f148e691b5713837251d0a`), 1,333 check diagnostics.
- reference: all five fresh outputs match the recorded
  `receipts/D10/repomod/<case>/reference/{stdout,stderr}.bin` and exit status
  byte for byte (`recorded_reference_all_match: true`).

| Case | Candidate exit | Candidate stdout B / SHA-256 | Candidate stderr B / SHA-256 | Reference exit | Reference stdout B / SHA-256 | Reference stderr B / SHA-256 | Pass | First differing line |
| --- | ---: | --- | --- | ---: | --- | --- | --- | --- |
| `workflows` | 2 | 0 / `e3b0c442…7b855` | 323,718 / `b2db929a…51d0a` | 0 | 314 / `b1176c72f0fb3dc9f653e64501a25ff1ce139773843d4fc9992fb55a5025c49b` | 0 / `e3b0c442…7b855` | fail | stdout line 1: candidate empty, reference `{"paths":[…],"problems":[]}`; stderr line 1: `err[check.display-conversion]` at `cli.xsh:760:30` |
| `languages` | 2 | 0 / `e3b0c442…7b855` | 323,718 / `b2db929a…51d0a` | 0 | 237 / `47dd1e87aa970f36d5f8e2ef778c64588ebbfcb4f5b78cc38efe186138f0576d` | 0 / `e3b0c442…7b855` | fail | stdout line 1: candidate empty, reference one `language-tags` finding; stderr line 1: same `cli.xsh:760:30` diagnostic |
| `substitute` | 2 | 0 / `e3b0c442…7b855` | 323,718 / `b2db929a…51d0a` | 0 | 77 / `869d4100abcc4a0385cfe4dae254d90685c98ca6da5d4166bdbe9008e6880411` | 0 / `e3b0c442…7b855` | fail | stdout line 1: candidate empty, reference `apk`/`ninja` match; stderr line 1: same diagnostic |
| `missing` | 2 | 0 / `e3b0c442…7b855` | 323,718 / `b2db929a…51d0a` | 1 | 3 / `37517e5f3dc66819f61f5a7bb8ace1921282415f10551d2defa5c3eb0985b570` (`[]\n`) | 54 / `48232cd8db89cba0cd39d4e8d1044a5bfb25dbad3124f9cbda7a08f97b0889a9` | fail | stdout line 1: candidate empty, reference `[]`; stderr line 1: candidate diagnostic, reference `repomod: no owned substitute for 'no-such-fleet-tool'` |
| `titles` | 2 | 0 / `e3b0c442…7b855` | 323,718 / `b2db929a…51d0a` | 0 | 11,339 / `82f2214000f9a2ac8c59c3285ec93d9da15b90593e67efb35fbac5a81f283d14` | 0 / `e3b0c442…7b855` | fail | stdout line 1: candidate empty, reference 32 `acme/demo` findings; stderr line 1: same diagnostic |

Exact candidate and reference bytes and run records are under
`<case>/{candidate,reference}/{stdout.bin,stderr.bin,run.json}`. Sanitized
summary: [`summary.json`](summary.json).

### Diagnostic inventory (identical in all five candidate runs)

| Code | Count |
| --- | ---: |
| `check.type-mismatch` | 790 |
| `check.display-conversion` | 376 |
| `check.slice-type` | 51 |
| `check.unknown-field` | 51 |
| `check.unknown-method` | 35 |
| `check.membership-type` | 14 |
| `check.for-source` | 10 |
| `check.unresolved-call` | 3 |
| `check.index-type`, `check.require-target`, `check.unknown-variant` | 1 each |
| **Total** | **1,333** |

First diagnostic block:

```
err[check.display-conversion]: value of type `Any` cannot be displayed by print
  cli.xsh:760:30
    for row in rows { print f"{row.repository}: {row.action}: {row.message}" }
                               ^^^^^^^^^^^^^^ this value is `Any`
```

The workloads still do not reach lowering or execution, so runtime gaps for
these five operations remain unobserved. Since #53, parse errors are zero and
the check diagnostic count dropped from 4,616 (after the CLI lane) to 1,333.

## Ordered next-gap list

Structured entries and probe evidence are in [`summary.json`](summary.json)
(`next_gaps`) and [`gap-probes.json`](gap-probes.json). The probes ran the
pinned reference and candidate `xsh` on scratch scripts: all 17 positive probes
pass with the reference and fail check with the candidate; the negative
control (`Result[Bool, Error]` in a Bool value context) fails in both.

1. **`try`/`spawn`/`wait` expressions are typed `Any`.** Candidate:
   `checker.blood:3554-3559`. First diagnostic is `cli.xsh:760:30` after
   `let result = try { gc.collect(...)? }` (`cli.xsh:753-760`); also
   `cli.xsh:910-924`, `cli.xsh:999-1014` (`.Complete` unknown variant at 1012),
   and `language_sources.xsh:57-60`. Drives a large part of the 376 display
   and 51 slice diagnostics. Probe `try_any` passes reference, fails candidate.
2. **Unit literal `()` parses as `NK_NULL`/`Option[Any]`; procs ending in
   `Ok()`/`Ok(())` are inferred `Unit`.** Candidate: `parser.blood:2333-2340`,
   `checker.blood:3620-3628`, `5906-5935`, `5979-5987`, `6301-6304`. Pinned:
   `audit_cache.xsh:134-146`, `audit_sandbox.xsh:102-110,113-117,120-130`,
   `python_lock.xsh:86-89`, `workflow_plan.xsh:13-36`, `action_fix.xsh:16-77`.
   40 diagnostics (`Result[Option[Any], Error]` 17, `Option[Any]` 13,
   `Result[Unit, Error]` 10). Probe `unit_ok`.
3. **Pipeline stages erase element types to `Any`; `collect` rejects `Set`.**
   Candidate: `checker.blood:408-409` returns `List[Any]` for callable stages;
   `checker.blood:353-361` accepts only `List` for `collect`. Pinned:
   `action_graph.xsh:90-104` (`sort-by |> collect` -> `expected Str, found Int`
   at 99, 104; slice at 102), `workflows.xsh:60-63`, and
   `apply.xsh:42`, `ci.xsh:116`, `dependency_world.xsh:232,268,286`
   (`set.from(...) |> collect()` -> 5 `collect requires a list or stream
   input`). Probe `collect_set`.
4. **Computed default parameters are typed `Any`; `Path / Str` on `Any` falls
   into integer division.** Candidate: `checker.blood:6275-6294`,
   `6315-6319`, `4015-4031`. Pinned: `cli.xsh:1245-1250`
   (`catalog = catalog_file()`), `cli.xsh:1003`
   (`catalog.parent() / "loc" / "v1"` -> `expected Int, found Str` twice, then
   `expected Path, found Int`), `cli.xsh:914-921`. Family totals: 79
   `expected Int, found Str`, 13 `expected Path, found Int`, 22 unknown
   methods on `Int` (for example `python_lock.xsh:111-120`,
   `handoff_cargo.xsh:384-391`, `alpine_fill.xsh:319-364`). Probe
   `default_param`.
5. **Host and standard library signature gaps: `path.absolute`,
   `process.script_path`, `regex.compile` and `Regex.find`, `.require()`
   expected-target propagation.** Candidate: `std_module_result` has no `path`
   module case (`checker.blood:4281-4451`); `process.script_path` returns
   `Result[Str, Error]` at `4320-4322`; `regex.compile` returns
   `Result[Regex, Error]` at `4381-4383`, while `TY_REGEX` method typing at
   `4819-4829` has only `matches`/`captures` and no `find`/`Match` result; the
   require check at `4609-4625` only reads an explicit argument or expected
   type. Pinned: `cli.xsh:915,920-921`, `fix.xsh:54` (unknown method `resolve`
   on `Str`), `dynamic_musl.xsh:115` (unknown method `matches` on
   `Result[Regex, Error]`), `pyscan.xsh:201-203,220-223` and
   `binary_static.xsh:373-380` (`find(...).text` typed `Any` -> 5 + 3 slice
   diagnostics), and `rust_collections.xsh:124` (`check.require-target`).
   Probes `path_absolute`, `script_path`, `regex_compile_matches`.
6. **Condition and boolean contexts reject `Result[Bool, Error]`.** Reference
   accepts and propagates it in `if`, `when`, `unless`, `and`, `or`, while a
   Bool value still requires `?` or `??`. Candidate: `checker.blood:5714-5721`
   and the other condition sites `2454`, `2589`, `2927`, `3066`, `3936-3946`.
   Pinned: `sync_git.xsh:86,103,119,182`, `audit_collection.xsh:109-272`,
   `audit_policy.xsh:150,171,210`, `mirror_locks.xsh:269`,
   `audit_upgrades.xsh:188,253`, `which.xsh:221`. 83 `expected Bool, found
   Result[Bool, Error]`. Probes `condition_result_bool` and control
   `value_result_bool_control`.
7. **Option narrowing is partial, and optional field access, iteration and
   indexing stay optional.** Candidate: `NK_IDENT` reads raw `c.loc_ty` at
   `checker.blood:3645-3653`; `narrowed_slot_ty` is used only for dot receivers
   at `2762-2770`; field lookup handles only `Record` and `Any` at `2774-2800`;
   `narrow_condition` records only simple ident targets at `3853-3889`;
   `if_expr` type-checks the condition before narrowing at `5717-5725`.
   Pinned examples: `actions_pins.xsh:125` (trailing `when`),
   `alpine_repository.xsh:465-466` (dotted optional field),
   `github.xsh:380-390` (after `break`), `intent.xsh:110-112` (alias),
   `checkout.xsh:63,74`, `action_uses.xsh:245-246`, `remote_status.xsh:862,1013-1028`,
   `ci.xsh:745-773,822`, `network_isolation.xsh:830-853`,
   `python_project_edit.xsh:59,71`, `facts.xsh:109-112`, `audit_cache.xsh:163`,
   `dependency_cmake.xsh:257,290,329,362`, `dependency_containers.xsh:291`,
   `typescript_stack.xsh:555`, `alpine_repository.xsh:436-438`. Totals: 414
   `expected non-Option, found Option`, 50 `unknown-field` on `Option` types,
   11 unknown methods on `Option`, 10 `for-source` over `Option[List]`, 14
   `membership-type`, 1 `index-type`. Probes `option_field`, `when_narrow`,
   `and_narrow`, `let_alias_narrow`, `option_assign`.
8. **`T -> Option[T]` coercion is missing in Result constructors and return
   contexts.** Candidate: `Ok` compares payload with exact `ty_eq(ok_want)` at
   `checker.blood:5276-5282`; `Err`/`Some` likewise at `5293-5316`. Pinned:
   `github.xsh:418-419` (`Ok(f"GitHub GraphQL: {redacted}")` in
   `Result[Str?, Error]`), `sync_git.xsh:197,218,224`. 103 `expected Option[T],
   found T` diagnostics (41 `Option[Str]`). Probe `ok_option_coercion`.
9. **Unannotated empty list locals stay `List[Any]`.** Candidate:
   `checker.blood:2892-2935` types `[]` as `List[Any]` without later element
   inference. Pinned: `owned_command_selection.xsh:309-346` (`var chunks = []`
   then slices on `chunks[i]` -> 7 slice diagnostics and 1 type mismatch).
10. **Calling a proc-typed parameter (callback) is unresolved.** Candidate:
    `checker.blood:5350-5364` accepts only local `TY_FN`; proc type aliases fall
    through to `5398-5405` `check.unresolved-call`. Pinned:
    `action_plan.xsh:9,132-137,155` (`prepare(scratch, context)` where
    `prepare: Prepare`). Probe `callback_proc_param`.
11. **Parser forms `fail (expr)` and `return {record} when (...)` are
    rejected.** Candidate: `parser.blood:2244-2247` excludes `(` from
    `parse_fail`; `parser.blood:721-746` loses the trailing `when` after a
    record-literal return. Pinned: `dependency_apks.xsh:257`,
    `rust_profiles.xsh:50`. Probes `fail_paren`, `return_record_when`.
12. **Enum variant resolution loses expected return type after an earlier
    return.** Candidate: `checker.blood:3771-3772`, `4056-4058`. Pinned:
    `dependency_loc_view.xsh:97-120` (`kind_of` returns `.DataKind`, `.Docs`,
    `.Code`; candidate reports `unknown field Code on Unit` at 118:3).

## D10 ci_filter sanity

The current-main binaries (`xsh 12d8193f…`, `xsht ea0d3005…`) still pass the
unchanged TRF-30 D10 qualification: all three required cases, the supplementary
absolute-table case, and all negative controls (mutated fixture byte, five argv
probes, sentinel PATH, tripwire PATH, sandbox write/network denial). See
[`d10/summary.json`](d10/summary.json), [`d10/negative-controls.json`](d10/negative-controls.json)
and [`d10/README.md`](d10/README.md).

## Files added

Under `receipts/D10/repomod-rerun/` only:

- `run_repomod.py`, `run_repomod.diff`
- `summary.json`, `gap-probes.json`, `README.md`
- `{workflows,languages,substitute,missing,titles}/{candidate,reference}/{stdout.bin,stderr.bin,run.json}`
- `d10/run_qualification.py`, `d10/runner.diff`, `d10/summary.json`,
  `d10/negative-controls.json`, `d10/negative-controls/**`,
  `d10/runs/**`, `d10/README.md`

No `apps/`, `libs/`, `scripts/`, `locks/`, `provenance/`, `upstream/`,
`TODO.md`, `docs/` or existing `receipts/D10/` file changed. Branch
`lane/repomod-rerun`; no PR.

## Reproduction

From `<WT>` with the staged sources and binaries above:

```sh
python3 receipts/D10/repomod-rerun/run_repomod.py \
  --reference-xsh .work/bin/ref-xsh --candidate-xsh .work/bin/xsh \
  --stuff .work/tmp/repomod/source/stuff \
  --buildlib .work/tmp/repomod/source/buildlib \
  --out receipts/D10/repomod-rerun \
  --summary receipts/D10/repomod-rerun/summary.json \
  --scratch .work/tmp/repomod-rerun/scratch
```

The runner exits 0 when the reference runs match the recorded expectations; the
candidate verdict is in `summary.json`. Re-running it regenerates the
mechanical case records and summary fields; `next_gaps` and
`candidate_observation` are derived analysis in the committed summary.

Deferred and unqualified: Linux, musl and ELF; Repomod workload runtime
behavior (unreachable until the checker gaps above are fixed).
