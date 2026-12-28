# Lane applet-awk — `awk` applet semantic parity (GNU awk case table)

Scope: **macOS arm64 (`aarch64-apple-darwin`) only**; Linux/musl/ELF are not built or qualified.
No source or semantic pin changed; no PR; no roadmap/TODO edits.

## Inputs

- Worktree: `<WT>` (`.work/wt/applet-awk`), branch `lane/applet-awk`.
- Base main: `9a395128` (`docs(p2f): classify passed-to-failed rows on the 8,637 ratchet`).
- Merged `origin/main` at `5915af5c` before final gates (fast-forward parents; `checker.blood`
  auto-merged cleanly): merge commit `bc41de6d`.
- Lane commit: `a0e8702d` `fix(awk): match GNU awk semantics for regex and options`.
- Verified dev-store entry (reused offline, `dev-store HIT`):
  `<MAIN>/.work/cache/devbuild/entries/5e9418e7aad93f581ccfa2e62e9f1ac3c62b936e1dc39af84679fa0d7eeedb1c`
  - identity: `5e9418e7aad93f581ccfa2e62e9f1ac3c62b936e1dc39af84679fa0d7eeedb1c`
  - `stage4` sha256 `c3ee21e946aedfb12469d5bb210bc942593ff98e915c6a04df65faba6e66e348`
  - `manifest.tsv` sha256 `7236e6d11d820ddc56d0ebd86547eae91bc05d21c0ad98357b74f7904e019274`
  - per-worktree std-store copy: `<WT>/.work/chain/dev-std-store`
- Host: Darwin arm64, macOS 27.3 (build 26C62).
- Candidate binaries (final, merged tree, post-merge rebuild):
  - `xsh` 4214064 bytes, sha256 `2ba8d540ebeeabb14e503cd8552a2c33c7daeab18c5b43e9176e79f407254bc4`
  - `xsht` 4826209 bytes, sha256 `863ca738f58c4365c75b49f994bde6efa819881be9bb26f90652ac85ffc29c93`

## Fixed semantics (what changed and why)

All of the GNU case-table failures ran the reference XSH awk applet
(`<MAIN>/.work/xsh-ref/core/awk.xsh` + `core/lib/awk.xsh`) on candidate `xsh`; they were
candidate language/runtime/checker divergences triggered by that applet, not edits to the
applet (which is a frozen oracle input).

- `apps/bxsh/src/x12a_std.blood`
  - POSIX ERE parsing for the `regex.*` module (`x12a_regex_parse_pattern_bytes`): a `posix`
    parser flag fixes backslash handling inside classes, stacked quantifiers, `\A`/`\z`
    anchors, POSIX error text (`Unknown character class name`, `Invalid character range`),
    dotall and `ignore_case` propagation.
  - Leftmost-longest alternation: `r_exec` explores every branch and records the longest
    end (`RState.best_end`/`best_caps`); `ROP_SPLIT`/`ROP_SAVE` keep searching. Fixes
    `gsub(/a|ab|abc/, ...)` (`2 XX`) and `FPAT = "([^,]*)|(\"[^\"]*\")"` field splitting
    (`2:["x,y"][z]`).
  - `Bytes` iteration: `x12a_iter_len`/`Store.x12a_iter_at` accept `VK_BYTES`
    (`for byte in bytes.from_text(...)` used by the awk hash table).
  - Correctly rounded `x12a_parse_float_exact` via `std.num.parse_f64` (fixes
    `"999999999999999879136483328" as Float` / `%.6g` output), exponent-preserving
    `x12a_trim_decimal_zeros`, and parser-message regex errors
    (`x12a_regex_error_text`).
- `apps/bxsh/src/evaluator.blood`
  - Variant constructor fields are coerced to their declared field type with
    `Machine.coerce_to` (bare value into `Option.Some` / `Result.Ok`, already-wrapped values
    preserved), destroying temporaries. Fixes generic/enum construction such as
    `P(value: 5)` into an `Int?` field and `For(a.value, null, null, 1)`.
  - `OP_COERCE` execution in both `eval_fn` and `eval_fn_host` (runtime dynamic
    Option/Result coercion).
  - `OP_CAST` float flag: `Str as Float` goes through `x12a_parse_float_exact` (trap
    `parse-float: invalid float \`abc\`` on bad text); `Float as Float` aliases; integer
    cast path unchanged.
  - `SM_ITER_LEN`/`SM_ITER_AT` accept `VK_BYTES`.
  - In-process capture (`cap_active`, used by `test.run_script`/`test.expect`):
    `unix.read_fd(0)` serves the nested run's stdin buffer (`take_stdin_count`), and
    `unix.write_fd(1/2)` appends to `m.cap_out`/`m.cap_err`. Fixes awk tests that read stdin
    with `getline` or write `/dev/stderr` inside in-process test runs.
  - `DEFAULT_MAX_STEPS` 16,000,000 -> 64,000,000 so large awk loops
    (`num_large_loop`, `lex_long_line_field_count`) complete like the reference, which has
    no step budget.
- `apps/bxsh/src/lower.blood`
  - Or-pattern binding slots are unified across alternatives (`collect_alt_slots` /
    `apply_alt_slots`) before lowering `PK_ALT`; without it the awk lexer's char-classifier
    or-patterns bound garbage payloads.
  - `coerce_reg`: dynamic types (`TY_ANY`/`TY_INFER`) targeting `Option`/`Result` emit
    `OP_COERCE` (runtime `coerce_to`) instead of unconditional `OP_MAKE_OPTION_SOME`
    (which double-wrapped `None` into `Some(None)`).
  - Assignments (`assign_stmt`, `assign_target_stmt`) run `coerce_reg` on `SYM_EQ`.
  - `NK_CAST` sets the `OP_CAST` float flag for `Float` targets.
- `apps/bxsh/src/checker.blood`
  - Generic type parameters resolve to `TY_INFER` (inferred) instead of explicit `TY_ANY`
    in `resolve_type_ref` and `resolve_type_expr_node`, so instantiated generic fields are
    not treated as unchecked `Any` (printing `P[Str].value` works; explicit `Any` stays
    refused). This is the narrow fix for the awk `err[check.display-conversion]` rows
    (overlap noted with `checker-display-field`; the final version keeps the explicit-`Any`
    negative controls intact).
  - `type_mismatch` tolerates unresolved `TY_INFER` found types (consistent with `ty_eq`
    treating `Any` as compatible; explicit `Any` mismatch is not widened).
  - Narrowing facts on top-level script lets set the narrowed type and the `16u8` payload
    flag, matching the local-variable branch (fixes `if n != null { n + 1 }` at top level).
- `apps/bxsh/src/ir.blood`: `OP_COERCE` = `161` (`op_known`, `verify_program` type-id
  check, `op_name`).
- `apps/bxsh/tests/applet_awk_tests.blood` (new): five tests and negative controls.

## Probes (candidate `<WT>/.work/chain/out/xsh` vs reference `<MAIN>/.work/ref/xsh`)

| Probe | Before | After |
| --- | --- | --- |
| `xsh core/awk.xsh -- 'BEGIN { print 1 + 1 }'` | check refused (syntax/display errors) | `2`, rc 0 |
| `BEGIN { s="abcabc"; print gsub(/a|ab|abc/, "X", s), s }` | `2 XbcXbc` | `2 XX` |
| `BEGIN { FPAT = "([^,]*)|(\\"[^\\"]*\\")" } { ... }` on `"x,y",z` | `3:["x"][y"][z]` | `2:["x,y"][z]` |
| `regex.captures_bytes("a|ab|abc", "abcabc", ...)` | cap `0-1` | cap `0-3` |
| `genopt.xsh` (`P(value: 5)`/`For(a.value, ...)`, `Int?` narrowing) | `iv=5` / `bad` | `iv=5` / `iv2null` |
| `toplevopt.xsh` (`let n: Int? = 3; if n != null { let x = n + 1; assert x == 4 }`) | `integer arithmetic on non-integer value` | passes |
| `("1.5" as Float) == 1.5`, `("7" as Float) == 7.0` | cast trap / wrong parse | passes (`"abc" as Float` traps `parse-float`) |
| `print f"{[1, 2]}"` (negative control) | `check.display-conversion` refusal | still refused |
| `print f"{xs}"` where `P[Str]` field `value` | refused as `Any` | displays `hi` |

## Tests

- `stage4 --json check` (fresh DB `<WT>/.work/chain/db-check-final`): `ok: true`, 0
  diagnostics, rc 0.
- `stage4 --json test bxsh` (fresh DB, `BLOOD_NO_VERDICT_CACHE=1`, merged tree
  `<WT>/.work/chain/db-test-final5`): picked/executed 382, cached 0, passed **382**, failed
  0, skipped 0, refused 0, rc 0 (includes the 5 new `applet_awk_tests.blood` tests).
- Oracles (merged build): S1 `pass: true` verdicts `{"match": 7}`; x12a `pass: true`
  `{"match": 2}`; x10cli argv `pass: true` `{"match": 12}`; problems `[]` for all three.
- GNU case matrix (`core/tests/data/awk/matrix/*.json`, 2,112 cases, candidate `xsh`
  against recorded GNU awk 5.3.2 output, `timeout 30s`): **2,087/2,112 matched**, 25
  mismatched. The 25 are two runtime primitives outside this lane's semantic scope:
  - 15 cases fail with `awk: ... stdin path is not a regular file`: `print ... | "cmd"`
    opens a FIFO and spawns `sh -c cmd < fifo`; bxsh's spawn reads the stdin redirection
    path as a regular file only (`xa_spawn_child`).
  - 10 cases time out (`"cmd" | getline`): Darwin `poll`/`kqueue` report neither readable
    nor hangup on a FIFO whose writer closed (reference works around it with `select` and
    20 ms slices); bxsh's `unix.poll_fd` has no FIFO workaround yet.

## Target sweep — `core/tests/test-awk.xsh` (318 reference tests)

Command:

```sh
python3 <MAIN>/scripts/frontier.py run \
  --candidate <WT>/.work/chain/out/xsht --candidate-xsh <WT>/.work/chain/out/xsh \
  --source <MAIN>/.work/xsh-ref --reference-dir <WT>/apps/bxsh/compat/reference/native \
  --file core/tests/test-awk.xsh --timeout 30 --jobs 8 --memory-mb 1024 \
  --out-dir <WT>/.work/frontier/targeted-after
```

| Run | Candidate | Tests | matched | differ | refused | timeouts_excluded | elapsed |
| --- | --- | --- | --- | --- | --- | --- | --- |
| before | `<WT>/.work/bin-baseline/{xsht,xsh}` (base main `9a395128`) | 318 | 0 | 318 | 0 | 0 | 70.2 s |
| after | `<WT>/.work/chain/out/{xsht,xsh}` (merged build) | 318 | 306 | 12 | 0 | 6 | 130.4 s |

After `first_cause`: `match` 306, `outcome/passed-to-failed` 6, `timeout/candidate` 6;
`problems: []`. The 12 remaining tests are the same two runtime-primitive gaps:
- 6 timeout tests (`test_awk_command_getline_reads_shared_stream`,
  `test_awk_matrix_getline_shard_002/003`, `test_awk_matrix_grammar_shard_009`,
  `test_awk_matrix_lexical_forms_shard_006`,
  `test_awk_matrix_streams_and_processes_shard_004`) — Darwin FIFO readiness in
  `unix.poll_fd`.
- 6 failed tests (`test_awk_matrix_arrays_and_functions_shard_001`,
  `test_awk_matrix_streams_and_processes_shard_002/003/006/007`,
  `test_awk_redirection_writes_files_and_commands`) — `spawn ... < fifo` stdin regular-file
  refusal (15 matrix cases across the shards).
The re-run of `timeouts_excluded` ids with a longer timeout still hangs (they are FIFO
poll waits, not slow tests); they are listed here as infra/runtime gaps, not matches.

## Landing gate (8,637 protected ids)

```sh
python3 <MAIN>/scripts/frontier.py run \
  --candidate <WT>/.work/chain/out/xsht --candidate-xsh <WT>/.work/chain/out/xsh \
  --source <MAIN>/.work/xsh-ref --reference-dir <WT>/apps/bxsh/compat/reference/native \
  --protected-baseline <MAIN>/apps/bxsh/compat/frontier/baseline.json \
  --timeout 30 --jobs 8 --memory-mb 1024 --out-dir <WT>/.work/frontier/protected-gate
```

**NOT COMPLETED.** The gate was launched against the 8,637-id baseline, was terminated by
the tool command timeout at ~9.5 min (no `run.json` written), was relaunched detached, and
was then stopped on the captain's WIND DOWN instruction (host restarting; no further gates).
No protected-gate numbers exist for this lane: `protected.in_scope == protected.count`,
`protected.regressed == []` and `problems == []` are **unverified**. Remaining work for the
continuation: run the command above to completion (it needs more than ~10 min wall time on
the contended host) against the merged binaries listed under Inputs.

## Files changed

- `apps/bxsh/src/checker.blood`
- `apps/bxsh/src/evaluator.blood`
- `apps/bxsh/src/ir.blood`
- `apps/bxsh/src/lower.blood`
- `apps/bxsh/src/x12a_std.blood`
- `apps/bxsh/tests/applet_awk_tests.blood` (new)
- `receipts/applet-awk/README.md` (new)

## Unsupported / deferred / gaps (honest list)

- `unix.poll_fd` on Darwin FIFOs: no `select` fallback / short poll slices; a FIFO reader
  whose last writer closed never wakes (10 awk tests time out). Adding an FFI `select`
  binding (`XaFsSys` + `ffi.symbols`) needs capability wiring through `eval_fn_host` /
  `eval_program` / all bxsh tests; deferred (attempted and reverted).
- `spawn ... < fifo` stdin redirection: `std.sys.StdinMode` has only `Inherit`/`Null`/`Pipe`,
  and the runtime pre-reads the path as a regular file; FIFO stdin is refused (15 awk
  matrix cases). Deferred to the spawn/process runtime lane.
- `unix.poll_fd` returns a flat event list (no `{fd, events}` record list); not changed.
- Generic record type arguments are not monomorphised in the checker; generic fields are
  now inferred (`TY_INFER`) rather than explicit `Any`. This fixes the display-conversion
  false positives for instantiated generic fields but still does not substitute concrete
  field types (overlaps the `checker-display-field` lane, whose negative-control tests for
  explicit `Any` remain green here).
- `3 as Float` (Int to Float) is not a check-time `check.conversion` error in candidate
  (runtime `cast on incompatible value`); reference refuses at check time. Out of scope.
- Top-level script narrowing now sets the payload flag, but other script-mode inference
  gaps (e.g. `var aliases = []` inferred `List[Infer]`) remain; `type_mismatch` tolerates
  the unresolved inferred element type rather than resolving it.
- `bootstrap-macho.sh` note step fails on the worktree-local missing
  `.work/cache/buildlib-xsh` runtime when invoked through `apps/build` with the shared
  `XDG_CACHE_HOME`; the binaries and their `ok: true` JSON receipts were produced
  (`build` rc 0 per `stage4`; the note step is the only failure). No gate depends on it.
