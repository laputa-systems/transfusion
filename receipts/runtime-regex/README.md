# Runtime regex: Regex value methods `find`, `matches`, `captures`, `replace` (runtime-regex)

Scope: **macOS arm64 (`aarch64-apple-darwin`) only**; Linux, musl and ELF are
unqualified and deferred. Production XSH and the frozen reference source
`<MAIN>/.work/xsh-ref` (pinned target `6aa5a740ab1fb218bad6ec161c96edbfda9d99c8`)
were not modified. No BPOZ source or harness was copied. `<WT>` is this lane
worktree, `<MAIN>` the main checkout, `<CACHE>` the shared cache.

## Inputs

| Input | Value |
| --- | --- |
| Base main (lane start, unchanged through final gates) | `3883038d8e903b4b67c9e1bcddd61e762639229a` |
| Compiler identity | `5e9418e7aad93f581ccfa2e62e9f1ac3c62b936e1dc39af84679fa0d7eeedb1c` (`dev-store HIT`) |
| Shared dev-store entry | `<CACHE>/devbuild/entries/5e9418e7aad93f581ccfa2e62e9f1ac3c62b936e1dc39af84679fa0d7eeedb1c` |
| `stage4` SHA-256 | `c3ee21e946aedfb12469d5bb210bc942593ff98e915c6a04df65faba6e66e348` |
| `manifest.tsv` SHA-256 | `7236e6d11d820ddc56d0ebd86547eae91bc05d21c0ad98357b74f7904e019274` |
| Final candidate binaries (build4) | `xsh` 3,982,240 B, SHA-256 `fd9537264c3414112699a083a18e394b03b952328bc8f487502357d6a42bc302`; `xsht` 4,627,457 B, SHA-256 `ceacd55da90a7871a6f5df567a424d726889d67f9db8a9620e1b90184ab285ce` |
| Host | Darwin 27.3.0 arm64 (macOS 27.3, build 26C62) |
| Frontier baseline | `<MAIN>/apps/bxsh/compat/frontier/baseline.json` (strict-v2, **5,992** protected ids) |

Build recipe from `<WT>` (shared cache, no implicit downloads):

```sh
export XDG_CACHE_HOME=<MAIN>/.work/cache
export HOME="$PWD/.work/home" TMPDIR="$PWD/.work/tmp" BLOOD_COLOR=never
sh bootstrap/buildlib-tasks build.xsh run apps/build
```

## Contract from the pinned reference

`<MAIN>/.work/xsh-ref/crates/xsh-registry/src/signature/methods.rs` registers
exactly four methods for `MethodReceiver::Regex`, all `Value` (no effects):

| Method | Signature | Runtime op |
| --- | --- | --- |
| `matches(text)` | `(Str) -> Bool` | `RegexMatches` |
| `find(text)` | `(Str) -> List[RegexMatch]` (`RegexMatch {start: Int, end: Int, text: Str}`) | `RegexFind` |
| `captures(text)` | `(Str) -> List[Str]` | `RegexCaptures` |
| `replace(text, with: Str)` | `(Str, labeled with: Str) -> Str` | `RegexReplace` |

There is **no** `find_all`, `split`, `replace_all`, `is_empty`, `len` or `enumerate`
on `Regex`; the reference rejects them at check time (`check.unknown-method`, probed
`<MAIN>/.work/ref/xsh`). The candidate follows that: unknown methods on a statically
typed `Regex` are `check.unknown-method`, unknown members reached through `Any` are
`bxsh.unsupported: unsupported method NAME`, wrong argument types trap.

Reference behavior probed on `<MAIN>/.work/ref/xsh` and matched by the candidate:

- `find` returns byte-offset records `{start, end, text}` for every non-overlapping
  match; no match is `[]`; empty matches advance like `regex-lite` (e.g.
  `rx"a*".find("baab")` → `{0,0,""}`, `{1,3,"aa"}`, `{4,4,""}`).
- `captures` returns `[]` for no match, else `[full, group1, ...]` with absent
  groups as `""`; byte-accurate for non-ASCII (`^(é*)?(文)?$` on `éé文`).
- `matches` tests for any match (`rx"a".matches("ba")` is `true`).
- `replace` replaces all matches; replacement syntax follows `regex-lite`:
  `$0`, `$1`, `${1}`, `$$` → literal `$`; `$1a` is the longest `[0-9A-Za-z_]` ref so
  it is the unknown group/name `1a` → empty; `${name}` is empty (no named groups);
  an unclosed `${1` is literal; `$` at end or before a non-ref byte is literal.
- Engine flags: `(?i)` is ASCII-only case folding (affects classes too, both
  directions), `(?m)` anchors `^`/`$` at line breaks, `(?s)` dot-all, `(?x)` ignores
  whitespace and `#` comments, `(?u)` makes `\s` Unicode and `\w`/`\d` Unicode;
  scoped `(?flags:...)` and `(?flags-off)` work, `\x{...}`/`\u{...}` braced escapes,
  POSIX classes `[[:alpha:]]`… including `[[:^digit:]]`, `\b`/`\B` ASCII word boundary.

## Implementation

- `apps/bxsh/src/evaluator.blood` `Machine.call_method_core`: the `VK_REGEX` branch
  dispatches `replace`, `matches`, `find`, `captures` to `Store.x12a_regex_*` and
  traps non-`Str` argument values (`"find expects a Str argument"` etc.); any other
  member on a `VK_REGEX` receiver is `EVAL_UNSUPPORTED` `unsupported method NAME`.
- `apps/bxsh/src/x12a_std.blood`: `Store.x12a_regex_find` (byte-offset
  `RegexMatch` maps, `regex-lite` empty-match progress), `x12a_regex_match_map`,
  faithful `x12a_regex_expand_replacement` (longest reference, `${}`, `$1a`,
  trailing `$`), shared empty-match iteration in `x12a_regex_replace_all`, and the
  engine extensions the reference probes exercised: per-instruction `ci`/`dotall`/
  `multiline`/`unicode` flags, scoped and negated inline flags, `(?x)` whitespace/
  comment skipping, POSIX classes (including `[:^name:]`), `\b`/`\B` (`ROP_WBOUND`),
  `\x{..}`/`\u{..}` braced escapes, ASCII-only case folding with reverse mapping
  in classes, and non-ASCII-safe slicing for match/replacement text (slices use
  `str.push(view slice)` instead of byte-at-a-time `push_byte`).
- `apps/bxsh/src/checker.blood`: `check_regex_literal` emits `check.regex-literal`
  for invalid `rx` literals during checking (including unreachable bodies and
  `print` items), `check_regex_call_shape` enforces the reference call contract
  (`missing required parameter \`text\``, `unknown named parameter`,
  `too many positional arguments` as `check.arity`; positional or mislabeled
  `replace` second argument as `check.named-arg` `this argument is passed by
  position; it takes the label \`with\``), and `std_method_arg_type` types the
  `Str` arguments of `matches`/`find`/`captures`/`replace`.
- `apps/bxsh/tests/runtime_regex_tests.blood` (new, 3 tests, 181 lines):
  known-answer method tests (including non-ASCII and a 10-group `$10` case), engine
  flag/class tests, and negative controls (checker type/named-arg/arity/unknown
  method/regex-literal rejections, runtime `Any` unsupported and wrong-arg traps,
  `regex.compile` and byte-matcher error kinds).

## Reference probes

`receipts/runtime-regex/probes/{methods,flags,dollars,dollar_edges,unicode}.xsh`
are byte-identical in output between `<MAIN>/.work/ref/xsh` and the final candidate
`xsh` (42 + 14 + 9 + 6 + 1 lines):

- `methods.xsh`: find/captures/matches/replace values, unicode offsets, empty-match
  iteration, dynamic `regex.compile`, multiline/icase, many capture groups.
- `flags.xsh`: `(?m)`, `(?s)`, `(?i)` classes, `\b`, POSIX classes incl `[:^digit:]`,
  `\x{..}`/`\u{..}`, scoped flags, `(?x)` patterns, `(?-i)` negation.
- `dollars.xsh` / `dollar_edges.xsh`: `$1a`, `$10`, `$x`, unclosed `${1`, `$`,
  `${}`, `$${1}`, `$$$$`, `$$1`, `$-`.
- `unicode.xsh`: non-ASCII find/captures/replace round trips (this probe caught a
  `push_byte` non-ASCII trap in the first implementation; fixed).

## Negative controls

- Checker (`rrx_rejects`, `check.type-mismatch` / `check.named-arg` / `check.arity` /
  `check.unknown-method` / `check.regex-literal`): `rx"a".matches(1)`,
  `.find(null)`, `.captures(true)`, `.replace("a", with: 1)`, `.replace(1, with: "x")`,
  `.replace("a", "x")`, `.replace("a", replacement: "x")`, `.find("a", start: 0)`,
  `.find("a", "b")`, `.find()`, `.find_all("a")`, `.split("a")`,
  `.replace_all("a", with: "b")`, `.is_empty()`, unreachable `rx"("`, and the
  short-string literal `rx"""["""` in `if false`.
- Runtime through `Any`: `.find_all("a")` → `EVAL_UNSUPPORTED` `unsupported method
  find_all`; `.matches(1)`, `.find(1)`, `.captures(null)`,
  `.replace("a", with: 1)` → `EVAL_TRAP` with the per-method message.
- `regex.compile("(")`, `"["`, `"(?<=a+)b"`, `"(a\\1)"` → `regex-compile`;
  `captures_bytes` negative/out-of-range offsets, invalid pattern, NUL `find_bytes`
  → `regex-match`.
- Before this lane the same `find` call trapped with `find on incompatible value`
  on every `rx"..."` method call; tight repro `core/numfmt.xsh:1369`
  (`rx"[eE]".find(line)`) now returns `[{start:1,end:2,text:"e"}]` for `"hello"`.

## Files changed

- `apps/bxsh/src/x12a_std.blood`
- `apps/bxsh/src/evaluator.blood`
- `apps/bxsh/src/checker.blood`
- `apps/bxsh/tests/runtime_regex_tests.blood` (new)
- `receipts/runtime-regex/` (this file, probes, oracle verifies, gate JSON)

## Gates (state at wind-down, 2026-12-27T15:37Z)

Host-load wind-down was ordered by the captain while the final rebuild (build6) was in
the bxsh.main compile stage, so build6 was terminated and has no binary/output. The
validated evidence is on build4/build5 (`dev-store HIT 5e9418e7…`, same identity):

- Build4 (`xsh` 3,982,240 B `fd953726…`, `xsht` 4,627,457 B `ceacd55d…`), build5
  (`xsh` 3,982,240 B, `xsht` 4,627,441 B) both `dev-store HIT 5e9418e7…`, rc 0, 0
  diagnostics.
- `stage4 --json check` (fresh DB `db-check-4`, staged workspace, `BLOOD_OBJ_CACHE=0`):
  `ok: true`, `diagnostics: []`.
- `stage4 --json test bxsh` uncached (fresh DB `db-test-4`, `BLOOD_NO_VERDICT_CACHE=1`,
  `BLOOD_OBJ_CACHE=0`): picked **351**, executed 351, cached 0, passed **351**, failed 0,
  skipped 0, refused 0, omitted 0, exit 0.
- S1 oracle (`oracle.py verify --sanitize-receipts`): `pass: true`,
  verdicts `{"match": 7}`, problems `[]` (`verify-s1.json`).
- x12a oracle (`x12a-selection.tsv`): `pass: true`, verdicts `{"match": 2}`, problems
  `[]` (`verify-x12a.json`).
- x10cli argv oracle (`x10cli-argv-selection.tsv`): `pass: true`, verdicts
  `{"match": 12}`, problems `[]` (`verify-argv.json`).
- Probes (5 scripts): candidate == reference byte-identical on build4 (and build5
  binary `xsh` re-ran methods/flags/dollars/dollar_edges/unicode identical before the
  build6 wind-down).
- Targeted tiny sweeps on build4:
  - `tests/xsh/stdlib/regex.xsh`: 6/6 match (was 5 match, 1 differ).
  - `tests/xsh/regex-literals.xsh`: 3/3 match (was 0/3 match; file header says 3 tests).
  - `core/tests/test-uu-numfmt-2.xsh`: 80/90 match (was 7); remaining 10 differ are
    non-regex (format/field/argv/status gaps).
  - `core/tests/test-uu-numfmt-1.xsh`: 70/80 match (was 19); remaining 10 differ are
    non-regex plus 2 watchdog timeouts (also timed out on main).
  - `core/tests/test-syslog-render.xsh`: 0/14 match (find trap gone; all 14 blocked by
    the `bytes.from_text(value)` `Str?` narrowing gap noted above).
  - `tests/xsh/stdlib/regex_backtracking.xsh`: build5 `xsht check` accepts the file
    (build4 refused it with `check.regex-literal`; fixed by the `ref_unsupported` flag
    and `xsht check` was re-run on build5: exit 0). Behavior rows remain differ by the
    look-around/backreference gap.
- Not run before wind-down (deferred to a resumed lane):
  - Full 27-file targeted sweep (`receipts/runtime-regex/targeted-files.txt`).
  - Protected landing gate (`--protected-baseline`, `--timeout 30 --jobs 8
    --memory-mb 1024`): requires exactly `in_scope == count` (5,992), `regressed == []`,
    `problems == []`, and the 180 s timeout recheck.
  - Rebuild of the post-build5 additions (evaluator `bxsh.unsupported: unsupported regex
    construct in literal` gate and the extra tests in `runtime_regex_tests.blood`); the
    build6 checker stage had not reported before termination.

## Gaps / deferred

- `(?u)` Unicode `\w`/`\d` classes and `(?u)\b`: the candidate honors `(?u)` for `\s`
  (Unicode whitespace ranges) and for `\u{...}`/`\x{...}`, but `\w` and `\d` stay
  ASCII (`probe_regex2` shows `(?u)\w+` matching `héllo` false vs true in the
  reference; `(?u)\d+` ASCII only). Required Unicode general-category tables are not
  present in this lane; tracked as a gap.
- Look-around `(?=...)`, `(?!...)`, `(?<=...)`, `(?<!...)`, backreferences `\1` /
  `(?P=name)`, named groups `(?P<name>...)`/`(?<name>...)` and the `(?U)`/`(?R)`
  flags: the reference's backtracking engine is not ported. Invalid patterns
  (unclosed group/class, `(?<=a+)b`, `\2(a)`, `(a\1)`, `(?P=n)(?P<n>x)`) fail
  at check as `check.regex-literal` and at `regex.compile` as `regex-compile`.
  Literals using the reference-valid look-around/backreference/named-group
  forms are accepted at check (so protected
  `tests/xsh/stdlib/regex_backtracking.xsh::test_regex_rejects_variable_lookbehind_and_bad_group_references`
  stays passing) and fail closed at runtime with `bxsh.unsupported: unsupported
  regex construct in literal` when a Regex method is called on them.
  `tests/xsh/stdlib/regex_backtracking.xsh` behavior rows remain differ.
  Corpus compile-diff over 664 distinct `rx` literal patterns: the reference
  rejects 8; the candidate rejects those same 8 (no others).
- `bytes.from_text(value)` where `value: Str?` after `return … when value == null`
  (seen in `core/tests/test-syslog-render.xsh` after the regex fix) traps with
  `bytes.from_text expects Str`: optional narrowing across `when` guards is a
  checker gap outside this lane's regex scope.
- `regex.captures_bytes`/`find_bytes` keep the existing candidate behavior of
  ignoring `extended` and `ignore_case` (POSIX byte matcher flags); the lane's
  protected oracle rows are unchanged and no regression was introduced.
- `check.regex-literal` wording differs from the reference (`unclosed group` vs
  `found open group without closing ')'`); the code and span match.
- `standards select --base 3883038d` selected `executable-contracts` (satisfied by
  the new executable test) and `typed-values` (the candidate's Blood checker
  dispatches on `member == "..."` strings throughout; this lane follows the existing
  file convention rather than introducing enums for the whole checker).
