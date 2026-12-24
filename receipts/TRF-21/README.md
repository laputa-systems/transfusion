# TRF-21 — X10 slice 1: UTF-8-safe lexing, literal prefixes, const, checker diagnostics

Scope: **macOS arm64 only** (`aarch64-apple-darwin`, Darwin 27.3.0, macOS 27.3).
Slice of `lane/x10` commits `f48fe0f`, `0c8d4a5`, `16245b1`, `a0c9bfb` merged as
one reviewable slice; the later `579d1d2` (record/enum/list/match/run parser
families) and `b98518d` (receipt refresh) stay on `lane/x10` for a later slice.
Production XSH (`apps/bxsh/compat`), scripts, pins, provenance, upstream, locks
and build inputs are unchanged. No BPOZ source was copied. TRF-21 stays open:
this is the first vertical semantic slice, not the completed language surface.

`<WT>` denotes the verification worktree and `<CACHE>` the shared repo-level
`.work/cache` holding the verified devbuild seed; both are outside the committed
tree. All receipts under `receipts/TRF-21/` are sanitized (`<run>`, `<WT>`,
`<HOME>` placeholders).

## Inputs and pins

| Input | Value |
| --- | --- |
| Base `main` | `5a64d1b5c6b7123a8fe84ef5ea202aa9d1d8a429` |
| Slice commits | `f48fe0f26b9ba633382abb8f7e70cf9763129ed2`, `0c8d4a537d3e2ea47733ba016d6ee19ef5573bb3`, `16245b1`, `a0c9bfb249d3369827b0a7cd0a428e0c7ada212b` |
| Rust XSH target pin | `6aa5a740ab1fb218bad6ec161c96edbfda9d99c8` |
| Foundation pin | `88c37ad65c5261e6b0ca11ace62347496119a425` |
| Dev-store entry | identity `c580e06dc39b6550c04071477f3f0db493c24fd50b55a7bf7194e15fa868c770` (verified HIT) |
| `stage4` compiler | SHA-256 `fc7812caebd233a66e066c2f31e897b6e431e97f6e432f02fb8704d0f7a75435` |
| `out/xsh` | 433856 bytes, SHA-256 `0280c1a26d7f0849280ed456693a71b06b9ea342ebd89bcc7d7507218e4065c9` |
| `out/xsht` | 483745 bytes, SHA-256 `aa1baf402efbc281853eb84458d146534e961723762cc2774a522e9b404550df` |
| `x10-selection.tsv` | SHA-256 `a3547e41bd98bd51ea4c180c0a23eeedbd455a86fff9b44d1596cbf5319fcb85` |
| `reference-set.json` | SHA-256 `463df68286d3c2d0aa8b92f7a9795f99ee8a99b146b8549512f5b0f776673d20` |

## What the slice changes

- Lexer (`lexer.blood`): UTF-8-safe source scanning; multi-byte source text
  copied as whole scalars instead of feeding bytes >= 128 to
  `std.text.push_byte` (which `requires b < 128`). That trap was the first
  blocker for 5,299 native XSH test bodies. `0o` octal literals with explicit
  `lex.invalid-octal` diagnostics; `0x…` lexes as `0` followed by an identifier
  as in XSH; decimal integers flag overflow past the 64-bit signed range for
  `check.int-literal`. Quoted literal prefixes `rx`, `fp`, `b`, `r`, `p`, `g`,
  `e` lex as their own token kinds.
- Parser (`parser.blood`): prefixed literal primaries (regex, bytes, glob, env,
  path-format f-strings), `const` declarations with optional type annotation,
  `proc`/`pure`/`export` item prefixes; escape decoding for `\n \r \t \0 \\ \"
  \$ \xHH \u{…}` with `lex.invalid-escape` and `lex.invalid-string` diagnostics
  (no hang on a backslash before a multi-byte scalar).
- Checker (`checker.blood`): unresolved name and call, unknown module API and
  unknown method with labels/help, bare `print <identifier>` with help,
  duplicate names, display-conversion rejection; `help`/`note` diagnostics.
- Lowering/IR/evaluator/value: `OP_DISPLAY`, display conversion for path,
  regex and bytes values, const units.
- `apps/bxsh/parity/x10-selection.tsv` and nine `x10-*` cases (four positive,
  five reference-matched negative diagnostics).

## Commands and results

Run in `<WT>` (detached at `a0c9bfb`), with `XDG_CACHE_HOME=<CACHE>`,
`HOME=<WT>/.work/home`, `TMPDIR=<WT>/.work/tmp`, `BLOOD_COLOR=never`:

```sh
sh bootstrap/buildlib-tasks build.xsh run apps/build
# dev-store HIT c580e06dc39b6550c04071477f3f0db493c24fd50b55a7bf7194e15fa868c770
# stage4 build bxsh.main / bxsht.main rc=0
```

Oracle verification against the pinned Rust XSH reference (`.work/ref` in the main checkout),
regenerating sanitized receipts:

```sh
python3 scripts/oracle.py record-reference --selection apps/bxsh/parity/x10-selection.tsv \
  --reference-dir .work/ref --receipt-dir receipts/TRF-21/reference \
  --scratch .work/oracle-x10-rec-scratch \
  --build-record receipts/oracle/build/reference-build.json \
  --out receipts/TRF-21/reference-set.json --sanitize-receipts
# {"out": "receipts/TRF-21/reference-set.json", "cases": 9}

python3 scripts/oracle.py verify --selection apps/bxsh/parity/x10-selection.tsv \
  --reference-dir .work/ref --candidate-dir <WT>/.work/chain/out \
  --reference-record receipts/TRF-21/reference-set.json \
  --build-record receipts/oracle/build/reference-build.json \
  --receipt-dir receipts/TRF-21/verify --scratch .work/oracle-x10-ver-scratch \
  --out receipts/TRF-21/verify.json --sanitize-receipts
# {"pass": true, "problems": [], "verdicts": {"match": 9}, "warnings": []}

python3 scripts/oracle.py verify --reference-dir .work/ref \
  --candidate-dir <WT>/.work/chain/out \
  --reference-record apps/bxsh/compat/reference/reference-set.json \
  --build-record receipts/oracle/build/reference-build.json \
  --receipt-dir .work/oracle-s1-a0 --scratch .work/oracle-s1-a0-scratch \
  --out .work/oracle-s1-a0.json
# {"pass": true, "problems": [], "verdicts": {"match": 7}, "warnings": []}
```

Negative controls (all reject on the candidate with exit 2 and match the
pinned reference, no hang, no silent pass): `x10-escape-reject` and
`x10-escape-reject-fstring` (`lex.invalid-escape` before a multi-byte scalar);
`x10-const-duplicate-reject` (`check.duplicate-name`); `x10-unresolved-name-reject`
(`check.unresolved-name`); `x10-bare-print-ident-reject` (`check.bare-print-ident`
with help); `x10-unknown-method-reject` (`check.unknown-method` with label);
`x10-literal-display-reject` (`check.display-conversion`).

## Frontier evidence

Full native compatibility sweep on this candidate (`scripts/frontier.py run`,
`--timeout 10 --jobs 12`, frozen source `.work/xsh-ref`, 17,829 native test
bodies) measured the updated first-cause distribution; see the captain's
campaign record for the summary. A 24-file / 510-test probe showed zero
regressions against `apps/bxsh/compat/frontier/baseline.json` on the same
tests: the 359 tests whose verdict changed were previously
`error/trap-requires_violation` at `std.text.push_byte` during lexing (they
never reached the parser on `main`) and now reach the parser, exposing missing
parser features (inline record types, two-argument `assert`, default
parameters, leading-`+` continuation lines). Those are the next vertical
targets, not regressions.

## Files changed

`apps/bxsh/src/{lexer,parser,checker,core,lower,ir,evaluator,value}.blood`,
`apps/bxsh/parity/x10-selection.tsv`, `apps/bxsh/parity/cases/x10-*/main.xsh`,
`receipts/TRF-21/*`.

## Unsupported / deferred / gaps

- Not in this slice: record/enum declarations, lists/comprehensions, `match`,
  `run.*` and the rest of the D10 parser families (`579d1d2`, held on
  `lane/x10` pending an `NK_SLICE` child-list trap fix).
- Stdlib method backing (`split`, `lines`, `fields`, regex, json, env, fs,
  process) is refused/unsupported until X12a (TRF-23) as steered.
- D10 (TRF-30) is not yet run: it waits on TRF-23 and TRF-27.
- No Linux/musl/ELF qualification; macOS arm64 only.
