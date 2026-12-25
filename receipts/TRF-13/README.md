# TRF-13 — L13a JSON/INI/table subset for `libs/formats`

Scope: **macOS arm64 only** (`aarch64-apple-darwin`, Darwin 27.3.0, macOS 27.3
build 26C62). Three new pure-Blood library files under `libs/formats`:
`json.blood` (value model, parser, encoder, typed CI-filter decoders),
`table.blood` (CI-filter table parser, glob, group selection, touched groups,
report lines) and `ini.blood` (bounded reference `ini.decode`/`ini.encode`
subset). Existing `libs/formats/regex.blood` and `package.blood` are unchanged;
no capability was added (`Package { name: "formats", src: ".", caps: [] }`).
Production XSH (`apps/bxsh`, `apps/bxsht`, `apps/bxsh/compat`), `scripts/`,
`build.xsh`, `locks/`, `provenance/`, `bootstrap/`, `TODO.md` and
`docs/roadmap.md` are unchanged. No BPOZ or Buildlib source was copied. Donors
under `upstream/blood/` and reference probe inputs were read only.

`<WT>` denotes the lane worktree and `<CACHE>` the shared common-checkout
`.work/cache`; both are outside the committed tree. All receipts are sanitized.

## Inputs and pins

| Input | Value |
| --- | --- |
| Branch / base | `lane/l13a-json` from `main` at `bfa789fe5657ad8d44e60cd8cbba15059fe1c490` |
| Buildlib launcher | `bootstrap/buildlib-tasks`, SHA-256 `414f5b44ba6c546fa7b5490f00bda1b2198b6ea308f6e2005bf01531ba4fd3ad` |
| Buildlib lock | `bootstrap/buildlib-tasks.lock`, SHA-256 `8ac4c5801165e46c56bce9bf444c9766c7e57cafd14c6550edfbcd1b5cc0d345` |
| Donor Blood source | `upstream/blood` pinned by `locks/blood.json` at commit `06a10fe07f89afd88bc2e7619cfab16b74f80ce7`, tree `daf01859ab6254bdf7c78f3d1af015a462da1a2e` (`v0.0.19`) |
| Reference oracle | XSH binary SHA-256 `8e73634a55cc904b7373f4cebe94939064c84646c6436ae6e8dfac010259352c` |
| CI-filter fixture | `.work/d10/ci_filter.xsh` (Buildlib `d144c814190ae21bed6c5e24176218b451284cbd`), SHA-256 `c7491b854098a3c5048817510868be2e89329f9214d506f717a4e4f3ae277038` |
| Fixture tests | `.work/d10/ci_filter_test.xsh`, SHA-256 `3bf8dd490b274ae84bc5ae02fe3b085715bd03b6d04b4186e7311406aafae8dd` |
| Example table | `.work/d10/example-table.txt`, SHA-256 `121fe9d3e99f6d98022621a1cc634007a5118830d0a9d0ddcabb394fed35b54e` |
| Dev-store entry | identity `c580e06dc39b6550c04071477f3f0db493c24fd50b55a7bf7194e15fa868c770` (verified HIT) |
| `stage4` compiler | 41742035 bytes, SHA-256 `fc7812caebd233a66e066c2f31e897b6e431e97f6e432f02fb8704d0f7a75435` |
| Expected std-store manifest | SHA-256 `f644ab0b46cd11626f363c01de581f6512504cd9b3078c02d183e18acd6c28bb` (identity input) |
| Staged dev std-store | `<WT>/.work/chain/dev-std-store`; `sysroot.k2` 9049 bytes, SHA-256 `406c1d601230325576353580fb6dfc27002513f1512ac60c38565b01275b1d2a` |
| Compiler hash (receipts) | `e79b4cc9469bb062605ee22cbce55df405d7e09394634c02497a9562cbbcac73` |
| `out/xsh` | 516832 bytes, SHA-256 `7e45f1c27772dec258d0f3f199bf41c62ddfa1416b4d9b6a0e13d0f5a8274cca` |
| `out/xsht` | 831201 bytes, SHA-256 `73868373c7041af1dfa671712b82c8c469804e823347432c11b2b97432263044` |

`out/xsh` and `out/xsht` are byte-identical to the base build outputs: the new
library files are app-side sources and do not change the sealed dev-build
identity or the built binaries (docs/toolchain.md).

## Files delivered

| File | SHA-256 | Lines | Tests |
| --- | --- | --- | ---: |
| `libs/formats/json.blood` | `1c243aecb3caf8db82d0ef21c518b4861e8b2ebeb881d161a5703c1be0878b11` | 1338 | 7 |
| `libs/formats/table.blood` | `15f2862c3a3463a2757ff4c1e14408af66ad37d8016f66df0642faef9688c3ba` | 552 | 6 |
| `libs/formats/ini.blood` | `ccb23903ece92e4c249b036695898fe29f13f152dd0bfb7a12f295133ca2b1cc` | 1322 | 6 |
| `libs/formats/regex.blood` (unchanged) | `022b3c10cc5cdcb4ef969f7ab106c9a493e57a0fa055f83fd408dcd5079eadfd` | 1236 | 7 |
| `libs/formats/package.blood` (unchanged) | `ef302b38aa8aee52ffb11cc63e6686e977b45eb4eb0c9350b0c6f1cf4fbc2863` | 8 | 0 |
| `receipts/TRF-13/README.md` | this file | — | — |

Public surface:

- `formats`: `Json`, `JsonField`, `JsonError`, `JsonErrorKind`; `decode`,
  `encode`, `parse`, `get`, `as_str`, `as_int`, `as_bool`, `as_array`,
  `as_object`, `kind_name`; `RunRow`, `RunPage`, `ReleaseRow`, `Need`,
  `NeedEntry`; `decode_run_page`, `decode_release_rows`, `decode_needs`.
- `formats`: `TableError`, `Effect`, `Rule`, `Table`; `parse_table`,
  `glob_matches`, `groups_of`, `touched`, `report`.
- `formats`: `IniError`, `IniErrorKind`, `IniDocument`, `IniEntry`,
  `IniValue`; `ini_decode`, `ini_encode`, `IniDocument.get`,
  `IniValue.as_str`, `IniValue.section_entries` (the Blood spelling of the
  bounded reference `ini.decode`/`ini.encode`; `decode`/`encode` are already
  taken by the JSON subset in one namespace).

## Commands run

Environment (linked worktree: both `XDG_CACHE_HOME` and `TRANSFUSION_CACHE` point
at the common-checkout cache; `scripts/bootstrap-chain.sh` defaults its cache —
and the `XDG_CACHE_HOME` it exports to `bootstrap-macho.sh` — to the
per-worktree `.work/cache`, while the dev store is resolved from the Git common
directory):

```sh
export XDG_CACHE_HOME=<CACHE>
export TRANSFUSION_CACHE=<CACHE>
export HOME="$PWD/.work/home" TMPDIR="$PWD/.work/tmp" BLOOD_COLOR=never
mkdir -p .work/home .work/tmp
sh bootstrap/buildlib-tasks build.xsh run apps/build
ENTRY=$(awk '$1 == "dev-store" && $2 == "HIT" { print $3 }' \
        .work/chain/logs/dev-apps-build.log | tail -n 1)
STD_STORE="$PWD/.work/chain/dev-std-store"
DB="$PWD/.work/chain/db-libs-check"
(cd .work/chain/apps-ws && env BLOOD_STD_STORE="$STD_STORE" BLOOD_OBJ_CACHE=0 \
    "$ENTRY/stage4" --db "$DB" --json check)
(cd .work/chain/apps-ws && env BLOOD_STD_STORE="$STD_STORE" BLOOD_OBJ_CACHE=0 \
    "$ENTRY/stage4" --db "$DB" --json test formats)
```

Reference probes were short `.xsh` scripts run by the pinned reference binary
`<REF>/xsh` (`xsh 0.0.1`); candidate outputs are tested only by the Blood
tests. Iterative edit loop copied `libs/formats/*.blood` into
`<WT>/.work/chain/apps-ws/libs/formats/` and ran the same `stage4` commands.

## Results

- `apps/build`: exit 0, dev-store **HIT** identity `c580e06d…`; `stage4`
  `bxsh.main` and `bxsht.main` builds both `ok:true`; post-build
  `macho-content.py` and `bootstrap-macho.sh` notes succeeded (rc 0; final
  `chain: dev-apps-build: ok`; stage4 app builds 8 s and 17 s, host was shared).
  First attempt without `TRANSFUSION_CACHE` still hit the dev store and built
  both binaries but failed the trailing `bootstrap-macho.sh` note looking for
  the Buildlib runtime under the per-worktree cache; setting
  `TRANSFUSION_CACHE=<CACHE>` per docs/toolchain.md fixed the linked-worktree
  cache path without changing any chain input.
- `stage4 --json check`: `{"ok":true,"stage":"check","packages":["bxsh",
  "bxsht","bytes","collections","formats","fsroot","hash","numeric","proc",
  "time","unicode"],"diagnostics":[],"generation":6}` (exit 0).
- `stage4 --json test formats`: `ok:true`, picked **26**, passed **26**,
  failed **0**, skipped **0**, exit 0 (executed 15, cached 11; 7 cached regex
  tests from the unchanged baseline). Per file: json 7, table 6, ini 6,
  regex 7 — all 26 tests pass.

## Reference behaviour recorded and covered

Probes used the pinned reference XSH binary; values below are the observed
oracle results and the corresponding Blood seeded tests assert them.

### JSON (`formats.decode` / `encode` / typed decoders)

- Malformed syntax coordinates are byte columns and offsets, e.g. `{` ->
  `Syntax: unexpected end of file | line=1 col=2 off=1`; `[1,` -> off=3
  col=4; `"abc` -> `unexpected end of string` off=4 col=5; `"\q"` ->
  `invalid escape in string` off=3 col=4; `"\uD800"` -> `lone surrogate in
  unicode escape in string` off=8 col=9; `"\uD834\uDD1E"` -> `𝄞`; raw control
  byte in a string (`"a\nb"`, `"a\tb"`) -> `unexpected character in string`
  off=2; `01` -> `only a single leading 0 is allowed` off=1 col=2; `1.` ->
  `expected a digit` off=2; `1e` -> `expected digit after exponent` off=2;
  `12x` -> `garbage after input` off=2 col=3; empty input -> `unexpected end
  of file` line=1 col=1 off=0.
- Integer overflow: `9223372036854775807` and `-9223372036854775808` decode;
  `9223372036854775808` and `-9223372036854775809` -> `Overflow: integer
  exceeds i64` line=1 col=1 off=0. Float overflow `1e400` -> `Overflow:
  number out of range` off=5 col=6.
- Depth limit 128: 128 nested arrays/objects decode; the 129th fails
  `Limit: recursion limit exceeded` (arrays at off=128 col=129; objects at
  key offset 640).
- Duplicate keys: `{"a":1,"a":2}` -> `DuplicateKey: duplicate key a` (backtick-quoted in the message)
  line=1 col=13 off=12; `{"a":1,"a":2,"a":3}` -> col=14 off=13; nested
  `{"a":1,"b":{"c":1,"c":2}}` -> duplicate `c` off=23. A syntax error later in
  the same object wins before the duplicate check (`{"a":1,"a":2,}` ->
  `expected map key` off=13; `{"a":1,"a":2` -> `unexpected end of file`
  off=12).
- Typed decoders match `json.decode(text)?.require(Type)?` schema errors:
  `RunPage`/`RunRow` required fields (`total_count`, `workflow_runs`, `path`,
  `status`, `conclusion`, `run_number`, `run_attempt`), optional `Str?` fields
  accept `null` but are still required keys (absent `conclusion` ->
  `schema check failed at workflow_runs[0]: missing required field
  conclusion`; absent `publishedAt` -> `$[0]` missing), explicit `null` on a
  non-optional field errors with `expected Str/Int/Bool, found Null`, wrong
  types error with `expected X, found Y` and value path (`$`,
  `run_attempt` path `workflow_runs[0].run_attempt`, needs map
  `$["build"].result`), extra fields are ignored, `RunPage` root List/Null ->
  `expected Record, found List/Null`, needs root List -> `expected Map, found
  List`, release root Record -> `expected List, found Record`.
- Encoding: escapes `\b\f\n\r\t`, `\"`, `\\`, lowercase `\u00xx` for other
  bytes `< 0x20`, raw UTF-8 and raw `/`; integers render decimal; floats use
  Blood `std.json.put_f64` shortest round-trip forms (matches reference probes
  for `1.25`, `1e2` -> `100.0`, `1e-5` -> `0.00001`, `1e16` -> `1e+16`,
  `-0.0`, `5e-324`, `1.7976931348623157e308`).
- **Recorded divergence (explicit gap):** the lane brief requires ordered
  objects preserving input/insertion order (`decode("{\"b\":1,\"a\":2,\"c\":3}")`
  encodes in input order and `decode_needs` iterates input order). The XSH
  oracle's `RecordMap` sorts keys in encoding and `Map` iteration (probes:
  encode `{"b":1,"a":2,"c":3}` -> `{"a":2,"b":1,"c":3}`; `require(Map[Int])`
  iteration `a=3,m=2,z=1`). This ordering mismatch is intentional per brief
  and must be reconciled if byte parity of multi-key JSON output or multi-job
  `problems` ordering is required. Also `Json.Float` non-finite values (not
  constructible from JSON input; decoder rejects them) encode as `null` in
  this draft while the reference encoder returns `UnsupportedValue: non-finite
  Float values are not JSON-compatible`; deferred to L13b/JSON completion.
- Typed decoders are exposed as `formats.decode_run_page`,
  `formats.decode_release_rows` and `formats.decode_needs` rather than a
  generic runtime `.require(Type)` method (Blood has no runtime type values);
  the schema checks and messages are the same.

### Table / glob (`formats.parse_table` / `glob_matches` / `groups_of` / `touched` / `report`)

- Fixture `TableError` declares **six** constructors, all reproduced as typed
  variants: `NoGroups`, `GroupsAfterRules(line)`, `BadGroups(line)`,
  `BadRule(line, text)`, `UnsupportedGlob(line, pattern)`,
  `UndeclaredGroup(line, group)`. (The lane brief says "7 variants" but
  enumerates and the fixture contains these six; no seventh name exists in the
  fixture. `NoGroups` is a unit variant here; the reference error sugar
  supplies its default message `the table declares no @groups`.)
- Reference parse probes: `""` and comment-only -> `NoGroups`; rule before
  groups -> `GroupsAfterRules(1)` (also line 3 after blank/comment lines);
  `@groups` with no names, repeated `@groups`, reserved `groups`, invalid
  names (`@groups` self, `=`, `.`, non-ASCII) -> `BadGroups(line)`; one-word or
  three-word rule and `rule#with#hash a` -> `BadRule(line, "rule"...)` (comment
  cut before fields, words joined by single space); `src/? *` and
  `src/[ab] *` -> `UnsupportedGlob(line, pattern)`; undeclared single/list/comma
  entries and `-,-` -> `UndeclaredGroup(line, group)` (empty group from `a,`
  included).
- Whitespace uses XSH `fields()` (Unicode whitespace: NBSP U+00A0, U+3000,
  U+2003, U+0085, U+2028 all split); `#` starts a comment anywhere; CRLF and a
  missing final newline work; a last-line `-` with or without trailing newline
  parses as `NoGroup`; `@groups a-b_1 X` is valid.
- `glob_matches`: only `*` is special, it crosses `/`, byte-exact elsewhere;
  probes and tests cover `*` matching empty/`a/b`, `?` and `[` literal (not
  special in matching; refused only by `parse_table`), `a*b*c` cases, `ab*ba`
  vs `aba`, `.github/**`, `*/Cargo.toml`, empty pattern only matching empty,
  `**`, `a**b`, trailing `*`.
- `groups_of`: first matching rule wins (`EveryGroup` -> all declared,
  `NoGroup` -> `[]`, `NamedGroups` -> list as written); unmatched path -> every
  group in declared order. `touched`: accumulates unique groups then returns
  them in table order. `report`: one `GROUP=true|false` line per declared group
  in declared order, then `groups={"g":true|false,...}` with no spaces (fixture
  expected lines verified).

### INI (`formats.ini_decode` / `ini_encode`)

Bounded to the reference default dialect probed from `<REF>/xsh` (not Python
or git dialects): globals and one section level, `=` and `:` delimiters,
leading/trailing space/tab whitespace, `;`/`#` full-line comments, inline `;`
after whitespace or `#` after whitespace once text precedes, quoted `"..."` /
`'...'` values with only `\"`/`\\` escaping in double quotes, indented
continuation lines, section merging, duplicate-key rejection.

- Decode probes covered: empty `{}`; `a = 1`; whitespace trimming; `a=b=c` ->
  `b=c`; `:` delimiter; case-preserving keys; BOM skipped; CRLF and lone `\r`
  lines; `;` and `#` leading comments; `a=1 ; trailing` -> `1`; `a=1;comment` ->
  `1;comment`; `a = #ff0000` -> `#ff0000`; `a = ; comment` -> `""`; `a = # comment`
  -> `# comment`; sections merge on repeat, `[ sec ]` keeps inner spaces, `[]`
  empty name accepted, `[sec] # comment`/`[sec];comment` accepted, `[[sec]]`
  name `[sec]`, `[sec] ]` name `sec] `; `sec=root\n[sec]` ->
  `DuplicateKey: sec is a key and a section` (name backtick-quoted) at line 2 col 1 off 9;
  `sec=root\n  [sec]` is a continuation value `root\n[sec]` (not a section).
- Quoted values and continuations: paired escapes only in double quotes
  (`"a\"b"` -> `a"b`, `"a\\b"` -> `a\b`), non-special backslash preserved
  (`"a\q"` -> `a\q`) unless the string is flagged as escaped and then all
  backslashes are removed (`"a\q\"b"` -> `aq"b`); single quotes do not escape
  (`'a\'b'` stays literal); quoted whole-value with trailing `; #` comment
  accepted, trailing garbage falls back to plain; indented continuations indent
  strictly greater than the key line, blank lines become `\n` and comment lines
  do not, an empty initial value starts without a leading newline, an indented
  `[s]` after a pending key is a continuation.
- Syntax errors and coordinates: missing delimiter `expected `=` or `:` after
  the key` at content start (`a` off 0, `  a` off 2, `\ta` off 1); missing key
  `missing key before the delimiter`; missing `]` `missing `]` of the section
  header`; `unexpected text after the section header`.
- Duplicate key coordinates match the reference decoder's delayed flush: root
  duplicates report at the next root child's start (or end of input if none):
  `a=1\na=2\n` line 3 col 1 off 8; `a=1\na=2` line 2 col 4 off 7;
  `a=1\nb=2\na=3\n` line 2 col 1 off 4; `a=1\nb=2\nb=3\n` line 4 col 1 off 12;
  section duplicates report at the section header start (`[sec]\nk=1\nk=2` ->
  line 1 col 1 off 0; `x=0\n[sec]\nk=1\nk=2` -> line 2 col 1 off 4; merged
  repeated section keeps the first header start); BOM/CRLF/lone-CR offsets
  covered by tests.
- Encode probes covered: sorted globals then sorted sections with blank lines
  (`a = 1\nb = 2\n`, `a = 1\n\n[sec]\nk = v\n`,
  `[a]\nm = 3\n\n[b]\na = 2\nz = 1\n`), empty document `""`, empty section
  `[sec]\n`, empty value `a =\n`, values needing quotes (leading/trailing
  spaces/tabs, `a #b`, leading `"`/`'`) quoted with `\"`/`\\` escaping,
  `#x` written `a = #x\n`, `;x` written `a =;x\n`, multiline continuation
  lines with 4-space indentation and preserved blank lines, decode->encode
  round trips matching the probes. Encode errors are typed
  `UnsupportedValue` with the reference messages: `INI supports globals and
  one level of sections`, `key "..." cannot be written` (empty, `=`, `:`,
  leading space, `[`, `;`, `#`, BOM, newline), `section "..." cannot be
  written` (`]` followed by a comment, newline), `value "..." cannot be written
  as continuation lines` (leading/trailing newline, CR, quoted/comment/space
  lines), plus deterministic `duplicate key k` (key backtick-quoted) and `a key and a section have
  the same name` for constructed documents (the reference map cannot contain
  duplicate keys). The encode subset has no sequence or null representation;
  reference messages `INI cannot represent sequences` / `INI fields must be
  strings` are unreachable by this typed model.

## Negative-control evidence

All 26 tests pass and every negative assertion is a typed rejection check: an
unexpected `Ok` or success path hits `assert false`, never a silent skip.
Seeded negative controls include:

- JSON: malformed inputs (`{`, `[1,`, `"abc`, `"\q"`, lone high/low
  surrogates, valid surrogate pair, raw newline/tab in strings, empty input,
  whitespace-only input, `01`, `1.`, `-`, `+1`, `1e`, `1e+`, `1e400`,
  `9223372036854775808`, `-9223372036854775809`, `1 2`, `[1,]`, `{"a":1,}`,
  `{"a"}`, missing comma, invalid hex escape, bad surrogate pair); duplicate
  keys including nested and syntax-before-duplicate precedence; 129-level
  nesting; typed wrong-type/missing/absent/null/root-type schema errors for
  `RunPage`, `RunRow`, needs map and release rows.
- Table: all six typed error variants with exact line/text/pattern/group
  payloads; 30+ glob positives and negatives from the fixture test and probes;
  first-match precedence, table-order unique accumulation, report boolean
  lines, Unicode whitespace and last-line `-`.
- INI: duplicate keys in root/sections/merged sections with exact
  line/column/offset; key-vs-section conflict; malformed lines, empty key,
  unterminated section header, trailing section text; quote/continuation edge
  cases; encode rejections for nested sections, bad keys, bad section names,
  bad multiline values, duplicate constructed keys and key/section conflicts.

## Donor provenance and references

- Blood donor reads (read-only `upstream/blood` at the pin above):
  `skills/blood/references/language.md` for syntax/ownership idioms;
  `std/text.blood`, `std/text/ops.blood`, `std/text/split.blood`,
  `std/text/case.blood`, `std/text/utf8.blood` and `std/text/f64.blood` for
  string/UTF-8/whitespace/shortest-float semantics; `std/json/emit.blood`
  (`std.json.put_f64` shortest formatting) and `std/json/encode.blood` for
  encoder semantics. `libs/unicode` (`decode_scalar`,
  `is_whitespace_scalar`) is reused from the existing Transfusion package.
- Reference behaviour was established with probes run by the pinned reference
  XSH binary and read-only inspection of `.work/xsh-ref/src/modules/codec/`
  (`config.rs`) and the external `laputa-deser-ini-0.10.3` / `-core` crate
  sources for exact comment/quote/continuation/duplicate-coordinate rules.
- All implementation code in `json.blood`, `table.blood` and `ini.blood` is
  Transfusion-owned pure Blood written for this lane; no Rust/Buildlib/BPOZ
  source was copied or vendored and no upstream file was edited.
- `libs/formats/regex.blood` was not modified.

## Unsupported / deferred / gaps

- Evaluator/checker builtin wiring for guest XSH scripts (`json.decode`,
  `json.encode`, `rx`, `ini.decode`/`ini.encode` or host bindings) belongs to
  the **X12a** lane; this lane delivers only library contracts and tests under
  `libs/formats`.
- JSON key ordering diverges from the XSH oracle: ordered input preservation is
  required by this lane's brief, while reference `RecordMap`/`Map` sort keys in
  encoding and iteration (see above). Byte-parity work in D10/X12a should decide
  whether JSON output and typed-map iteration must be sorted.
- JSON non-finite `Float` encoding emits `null` (draft behaviour) instead of
  the reference `UnsupportedValue` rejection; non-finite floats cannot enter
  through `decode` (overflow is rejected) and the CI-filter surface does not
  use them. Deferred to L13b JSON completion.
- The generic runtime `.require(Type)` API is represented by three typed
  decoders (`decode_run_page`, `decode_release_rows`, `decode_needs`) because
  Blood has no runtime type values; all schema error paths/messages are
  recorded above.
- INI is intentionally bounded to the default INI dialect subset probed from
  the reference: no Python/git dialect options, no git subsections, no
  backslash continuations, no sequence/null encode model, no `allow_no_value`
  (xsh config sets `allow_no_value(false)`), no non-string scalars. Reference
  errors for those unreachable constructs are listed for completeness.
- `TableError` has the six constructors the fixture declares; the brief's
  "7 variants" wording is recorded as a discrepancy rather than inventing a
  seventh variant.
- Scope is macOS arm64 only; Linux/musl/ELF and non-arm64 hosts were not built
  or qualified.
