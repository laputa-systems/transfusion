# Repomod execution lane — five unchanged workloads through check, lowering and execution

Scope: **macOS arm64 only** (`aarch64-apple-darwin`), dev build on the campaign host.
Production XSH is unchanged; reference authority is pinned Rust XSH at
`6aa5a740ab1fb218bad6ec161c96edbfda9d99c8` in `<MAIN>/.work/xsh-ref` with probes from
`<MAIN>/.work/ref/{xsh,xsht}`. No BPOZ source or harness was copied.

## Inputs / branch

| Input | Value |
| --- | --- |
| Base | `origin/main` `8349c5f129589e18e989fb32782bb1c245bcfc37` |
| Merged main | `origin/main` `92f62240c4955d00daa2b2130c4ea10f84bbcbc9` merged at `c46e27e1` |
| Branch | `lane/repomod-exec` |
| Dev-store entry | identity `5e9418e7aad93f581ccfa2e62e9f1ac3c62b936e1dc39af84679fa0d7eeedb1c` (HIT) |
| stage4 sha256 | `c3ee21e946aedfb12469d5bb210bc942593ff98e915c6a04df65faba6e66e348` |
| std-store manifest sha256 | `345972e6124c3c35dcfa9df5095890a7af920673349419a5362148a933efc83d` |
| store manifest.tsv sha256 | `7236e6d11d820ddc56d0ebd86547eae91bc05d21c0ad98357b74f7904e019274` |
| Candidate `xsh` | 2,492,128 B, SHA-256 `65d58fcc1108105d082c7ca7cf7cb6ee7856d9ba6057162199213c8a9c6a3243` |
| Candidate `xsht` | 2,922,321 B, SHA-256 `8b3edca18b9562b23ad2eb82948a5a86b2162c92ef5694128cfb6579fa0eb8ec` |
| Reference `xsh` | SHA-256 `8e73634a55cc904b7373f4cebe94939064c84646c6436ae6e8dfac010259352c` |
| Reference `xsht` | SHA-256 `8e283d2be24ab41e2c4bc2ed97039bfe984a869a0e83be0e69e8179a3eaecce7` |
| Host | macOS 27.3 arm64 (Darwin), dev build |

Commands ran from `<WT>` with the shared offline cache:

```sh
export XDG_CACHE_HOME=<MAIN>/.work/cache TRANSFUSION_CACHE=<MAIN>/.work/cache
export HOME="$PWD/.work/home" TMPDIR="$PWD/.work/tmp" BLOOD_COLOR=never
sh bootstrap/buildlib-tasks build.xsh run apps/build
```

Pinned inputs were staged offline from `<MAIN>` as specified in
`receipts/D10/repomod-rerun/README.md`: `stuff` at
`3bc0b34cddd332c4b0ceaaaa334e0fff2b743068`, `buildlib` at
`57aabfcf3b933e810193cf271f84a95f17e5ae0f`, extracted to
`<WT>/.work/tmp/repomod/source/{stuff,buildlib}`.

## Workload results (exact argv/stdin/env/cwd from `run_repomod.py`)

Driver: [`run_cases.py`](run_cases.py) reproduces
`receipts/D10/repomod-rerun/run_repomod.py`'s case table, sandbox profile, env, cwd and
stdin, and records exit code, raw byte counts and SHA-256 of stdout/stderr. Comparison is
byte equality against the recorded reference outputs in
`receipts/D10/repomod-rerun/<case>/reference/{stdout,stderr}.bin`. Sanitized result dumps:
[`workloads-before.json`](workloads-before.json) (base main candidate) and
[`workloads-after.json`](workloads-after.json) (final candidate).

| Workload | Base main `8349c5f1` | Final candidate | Reference match |
| --- | --- | --- | --- |
| `workflows` (`cli.xsh rule workflows`) | exit 4, 0 B stdout, 233 B stderr — `err[lower.unsupported]: unsupported construct NK_CALL: standard module call is not lowered` at `action_uses.xsh:170:19` (`yaml.source`) | exit 0, 314 B stdout, 0 B stderr | stdout+stderr byte-identical |
| `languages` (`cli.xsh rule check --rule language-tags --repository laputa-systems/buildlib --checkout <buildlib> --tag python`) | same exit 4 / `action_uses.xsh:170:19` | exit 0, 237 B stdout, 0 B stderr | stdout+stderr byte-identical |
| `substitute` (`cli.xsh tools substitute ninja --json`) | same exit 4 / `action_uses.xsh:170:19` | exit 0, 77 B stdout, 0 B stderr | stdout+stderr byte-identical |
| `missing` (`cli.xsh tools substitute no-such-fleet-tool --json`) | same exit 4 / `action_uses.xsh:170:19` | exit 1, 3 B stdout, 54 B stderr (`repomod: no owned substitute for 'no-such-fleet-tool'`) | stdout+stderr byte-identical |
| `titles` (`cli.xsh rule titles`, 64-row JSON on stdin) | same exit 4 / `action_uses.xsh:170:19` | exit 0, 11,339 B stdout, 0 B stderr | stdout+stderr byte-identical |

Blocker progression observed across builds (all five workloads share the `cli.xsh` module
graph): main `NK_CALL yaml.source` → `NK_WITH with/resource scopes` → `NK_IS type test
target` → `NK_BIN ?? operand` (`Float.format_number` typing) → `NK_CLAUSE comprehension
clause` → `NK_PIPE keyed/method callback` (module function reference) → `NK_DEFER errdefer` →
`NK_IDENT` unresolved `Object` alias/import → `NK_CALL standard module` (`regex.replace`) →
workflows executes; `languages` fails `value store not clean`; `substitute` fails option
branch on non-`Optional` (`json.declared_keys` + `??` typing); `missing` fails unsupported
method `replace` (regex replace runtime); `titles` fails `unterminated string` (stdin read) →
schema check `expected Str/Int` (JSON encode/schema) → step budget exceeded → all five match.

## Implementation

- `apps/bxsh/src/parser.blood`: mark safe postfix `?` (`ast_flags` bit 4) only when
  immediately followed by `.` or `[`; wrap expression-statement items with `Parser.maybe_guard`
  so `expr when condition` / `unless` parses to `NK_WHEN`; mark `NK_DOT` as a safe hop
  (`ast_flags` bit 8) when its receiver is a safe `?`.
- `apps/bxsh/src/checker.blood`: implicit `.` binding inside `?? { ... }` and
  `guard let ... else { |problem| ... }` blocks (checker and lowering bind the error payload
  to a block parameter or the placeholder register); `is`/type-hint resolution for named type
  patterns (`PK_IS` aux2 type, `type_hint_for`) and type-alias `Object = Map[Str, Any]`;
  safe optional chaining `?.` typing for field access and method calls (`is_safe_question_node`,
  `dot_body`, `method_call_typed`), including `?` on non-`Result` optional receivers; multi-filter
  list/record comprehension clause checking; module-function reference (`DOT_FN_REF`) typing;
  guarded index/slice hops (`?[`/`?[..]`) on `Option` receivers type as optional index/slice (`checker.index_target_type`/`slice_target_type`), while `Result` receivers propagate and index/slice the payload;
  `Float.format_number` returns `Result[Str, Error]` (reference signature);
  `json.declared_keys` typing; `Path.strip_prefix` returns `Result[Path, Error]`;
  `yaml`/`net`/`archive`/`random` modules route to runtime module calls (fail closed at
  runtime for unimplemented members instead of lowering refusal); `random.bytes` argument typing.
- `apps/bxsh/src/lower.blood`: `Lower.bind_block_param` binds `??`/`guard let` error-block
  parameters and placeholder `.` (`ph_active`/`ph_reg`); `recv_override_node`/`recv_override_reg`
  and `safe_skip_node` lower safe-hop method calls by evaluating the optional receiver once and
  branching on `OP_JMP_IF_OPTION_NONE`/`OP_OPTION_PAYLOAD`; `ty_override_node`/`ty_override_ty`
  keeps the checked non-`Optional` call type; `NK_QUESTION` skip propagation for safe optional
  hops; `NK_DEFER` trigger 1 (`errdefer`) and non-tempdir `NK_WITH` resource scopes lower to
  explicit `resource.errdefer` / `resource.release` module calls that fail closed at runtime;
  comprehension clauses loop over every `if` filter; `DOT_FN_REF` module functions become
  closure values and pipe callbacks; nested `??` error payload lowering (`OP_RESULT_ERR_PAYLOAD`).
- `apps/bxsh/src/evaluator.blood`: `json.declared_keys` runtime (with optional `path`
  segment list); `stdin_text` module runtime using `std.sys.Stdio.read_all_bytes`; `VK_REGEX`
  `replace` method runtime; `Path.strip_prefix` runtime (`Result[Path, Error]`, `"."` for an
  exact match, Err when not prefixed); `OP_MAKE_RESULT_OK`/`OP_OPTION`/`OP_QUESTION` option
  payload coercion (`Machine.coerce_to`) in both native and host interpreters; default step
  budget raised from 1,000,000 to 16,000,000 (documented in `docs/architecture.md`).
- `apps/bxsh/src/x12a_std.blood`: `Store.x12a_json_declared_keys` (object key order,
  path traversal, typed errors); `x12a_path_strip_prefix_str`; regex replace-all with capture
  expansion (`$0`-`$n`, `${n}`, `$$`) and search restart at UTF-8 codepoint offsets; TOML
  inline-table value release leak fix (`s.destroy(vh)`).
- `apps/bxsh/tests/repomod_exec_tests.blood`: 10 seeded tests covering implicit `.` and
  guard/`??` error bindings, placeholder negative controls, yaml runtime fail-closed,
  optional chaining + `is Object` with dynamic negatives, `json.declared_keys` +
  `Path.strip_prefix`, `Float.format_number` result typing, regex replace captures,
  multi-filter comprehensions, guarded index/slice hops, and resource-scope fail-closed release.
- `apps/bxsh/tests/fail_closed_tests.blood`, `apps/bxsh/tests/frontier_lower_b2_tests.blood`:
  errdefer and non-tempdir `with` lowering controls replaced by their runtime fail-closed
  checks (`EVAL_UNSUPPORTED`) and still-refused lowering controls (`yield` outside collect,
  `??` non-Option/Result, `atomically` scopes).
- `apps/bxsh/tests/frontier_methods_tests.blood`: `format_number` surface check updated to a
  reference-valid `Float` call with `??` (`Float.format_number` now returns
  `Result[Str, Error]`; Int no longer has the method per reference inventory).

## Reference evidence

- SPEC (`<MAIN>/.work/xsh-ref/docs/SPEC.md`): 4.6 Optional values, 6.5 Comprehensions,
  6.7 Optional chaining, 6.10 Patterns, 8.3 Propagation with `?`, 8.4 Fallback with `??`,
  8.7 `defer`, 10.4 `with` scopes.
- Reference implementation: `<MAIN>/.work/xsh-ref/src/runtime/eval/lower*`,
  `src/runtime/eval/lower/control.rs` (resource scope release), `crates/xsh-registry/src/signature/methods.rs`
  (`Float.format_number` Result signature, `Regex.replace`), `src/runtime/eval/lowered_ops.rs`
  (`RegexReplace` capture expansion), `src/syntax/parser/expr.rs` (safe postfix `?`).
- Probes against `<MAIN>/.work/ref/xsh` and candidate:
  - `?? { fail f"implicit: {.message}" }`, named `|problem|` block, `guard let ... else { |problem| ... }`
    all evaluate `implicit: bad` / `named: bad` / `guard: bad` on both binaries.
  - `?.` field hops, `?.trim()`, `type Object = Map[Str, Any]`, dynamic `v is Object` and
    `num is Int` succeed on both.
  - `json.declared_keys` paths `["a","b","c"]` and `["c"]`, missing-key `Err`, `Path.strip_prefix`
    `c` / `.` / `Err` match on both.
  - multi-filter list comprehension `[4, 6]` and single-filter record comprehension match on both.
  - regex replace captures `rx"([a-z])([0-9]+)".replace("a1b22", with: r"""$1:$2""")` → `a:1b:22`,
    `<$1><$2><$0>` → `<a><1><a1>`, `${1}` and `$$` match on both (`rx-ref-ok`).
  - `<MAIN>/.work/ref/xsh` exits 0 on the combined semantics probe and on the regex capture probe;
    candidate prints the same `semantics-ok` / `rx-ref-ok`.
- D10 recorded reference outputs (`receipts/D10/repomod-rerun/<case>/reference/*`, reference
  `xsh` SHA-256 above) are byte-identical to candidate stdout/stderr for all five workloads.

## Gates (merged tree `c46e27e1` + lane fixes, final binaries above)

- Build: `sh bootstrap/buildlib-tasks build.xsh run apps/build` with shared cache ->
  `dev-store HIT 5e9418e7…`, `ok` chain summary; `xsh`/`xsht` SHA-256 above.
- `stage4 --json check` (fresh DB, `BLOOD_OBJ_CACHE=0`): `ok: true`, `diagnostics: []`.
- `stage4 --json test bxsh` (fresh DB, uncached): `picked 222`, `executed 222`, `cached 0`,
  `passed 222`, `failed 0`, `skipped 0`, `refused 0`, `exit_code 0`, `ok: true`
  (fresh DB run includes merged main test-expect-parity tests and the 10 lane tests).
- S1 oracle (`scripts/oracle.py verify --reference-dir <MAIN>/.work/ref`):
  `pass: true`, `problems: []`, `verdicts: {"match": 7}`, `warnings: []`
  (`receipts/repomod-exec/verify-s1.json`).
- x12a parity (`apps/bxsh/parity/x12a-selection.tsv`, `receipts/TRF-23/reference-set.json`):
  `pass: true`, `problems: []`, `verdicts: {"match": 2}`, `warnings: []`
  (`receipts/repomod-exec/verify-x12a.json`).
- x10cli argv parity (`apps/bxsh/parity/x10cli-argv-selection.tsv`,
  `receipts/TRF-39/argv-reference-set.json`): `pass: true`, `problems: []`,
  `verdicts: {"match": 12}`, `warnings: []` (`receipts/repomod-exec/verify-argv.json`).
- Protected scoped strict-882 sweep (231 baseline files from
  `apps/bxsh/compat/frontier/baseline.json`, jobs 8, timeout 10, memory 512,
  `.work/frontier/repomod-exec-protected-final`): `problems: []`, `protected: count 882,
  matched 882, regressed []`; scope totals: reference 2561, matched 1007 (1006 passed +
  1 timed_out), refused 0, differ 1554 (elapsed 343.3 s).
- First protected sweep before the guarded index/slice fix (jobs 4, timeout 10,
  `.work/frontier/repomod-exec-protected`) caught 3 protected regressions in
  `tests/xsh/result-chaining.xsh` (`check.index-type: cannot index Option[List[Str]]`,
  879/882); fixed in `baebe115`; the final sweep above is 882/882.

## Negative controls / fail-closed

- `repomod_exec_placeholder_negative_controls`: leading `.foo` and implicit `.` in a
  `guard` else body still refuse lowering (`lower.unsupported: placeholder syntax is not lowered`).
- `repomod_exec_yaml_module_lowering_is_fail_closed_runtime`: `yaml.source` lowers and typing
  checks, evaluation fails closed with `EVAL_UNSUPPORTED` (`unsupported module call yaml.source`).
- `repomod_exec_resource_scope_lowering_fails_closed_at_release`: non-tempdir `with` lowers
  resource release to `resource.release` and evaluation fails closed (`EVAL_UNSUPPORTED`,
  exit 4); `fail_closed_tests` asserts the same for `errdefer` (`resource.errdefer`).
- `fail_closed_lowering_rejects_unsupported_constructs` retains `_`, multi-hole pipe, stream
  `yield`, `??` on non-Option/Result, `atomically`, spawn/run forms, etc. as `lower.unsupported`.
- `frontier_lower_b2_fail_closed_controls`: `atomically`, `??` non-Option/Result, stream
  `yield` outside collect still refuse lowering.
- `frontier_methods_std_surface_checks`: updated `Float.format_number(...) ?? fallback`
  remains a positive check; reference rejects `Int.format_number` (inventory-verified).

## Gaps / deferred (fail-closed or documented)

- `yaml.source`/`yaml.compose`/`yaml.decode`, `net.*`, `archive.*`, `random.bytes` lower and
  check (module call form) but have no runtime implementation; execution fails closed with
  `EVAL_UNSUPPORTED` (`unsupported module call <module>.<member>`). Broad yaml work remains with
  `std-module-more`.
- Resource `with` scopes and `errdefer` lower but their release/cleanup calls fail closed at
  runtime (`unsupported module call resource.release` / `resource.errdefer`); cleanup ordering
  across `?`/return/early-exit and `fs.unlock` release are not implemented.
- `Float.format_number` is typed as `Result[Str, Error]` (reference signature) but has no
  runtime implementation in `bxsh`; executing it fails closed (`unsupported method format_number`).
- Piped method stages (`|> rx"...".replace(...)`) still refuse lowering (`pipe method stage is
  not lowered`); direct method calls work.
- Record comprehension with multiple `if` filters is rejected by the parser, matching the
  reference parser error; list comprehensions support multiple filters.
- Default step budget was raised from 1,000,000 to 16,000,000 to let `titles` complete on the
  candidate interpreter; explicit `Limits` tests (`limits_new`) still verify budget cancellation.
- Single line regex capture bounds bug fixed in `x12a_regex_append_group` (`$n` capture ending at
  last character previously dropped); covered by `repomod_exec_regex_replace_captures`.
- Guarded optional index/slice lowering fixed after protected sweep caught 3 regressions in
  `tests/xsh/result-chaining.xsh` (`check.index-type: cannot index Option[List[Str]]`); the
  three protected tests now match and all five Repomod workloads still match byte-for-byte.
- Four non-protected `tests/xsh/result-chaining.xsh` cases still differ (`test.expect`
  diagnostics for invalid guarded hops on `Result[Entry?]`/`Result[List[Str]?]` and run-form
  guarded-hop cases); they are not in the 882 baseline and were not regressions.
- Remaining workloads outside this slice were not run; no Linux/musl/ELF qualification claimed.

## Standards

`standards select --base 8349c5f1` and `standards gate --base 8349c5f1` selected
`error-model`, `executable-contracts`, `typed-values`; the gate brief was reviewed directly
(no delegation available in this harness) against the diff (including final commit
`baebe115`) with no must-fix findings and the review worktrees were retired
(`worktree-retire --into d3ae0b3e…` and `--into baebe115…`). Executable contracts are the
seeded Blood tests and oracle/frontier gates; the error model keeps typed
`EVAL_UNSUPPORTED`/`lower.unsupported` diagnostic boundaries and existing exit codes; typed
values/unresolved names are handled by existing typed AST/IR and new typed `Result` contracts
(`Float.format_number`, `Path.strip_prefix`).
