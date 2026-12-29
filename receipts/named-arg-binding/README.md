# Named-argument binding — mixed positional/named call arguments

Branch `lane/named-arg-binding` from `origin/main` `51fcf321`.

## Root cause

The candidate argument binders advanced their positional slot cursor by one
for every positional argument without regard to slots already bound by a named
argument. For `format_text(civil, "%F", utc: civil_utc, style)` (four
parameters: `instant`, `format`, `utc`, `style`):

- positional `civil` bound slot 0, positional `"%F"` bound slot 1;
- named `utc:` bound slot 2;
- the trailing positional `style` looked at slot 2 (`pos_idx = 2`), found it
  occupied, and emitted `check.named-arg: parameter supplied more than once`
  (and `lower` emitted the same `fail`), leaving slot 3 unbound so the arity
  check also reported `function expects 4 arguments, found 4`.

The reference binder (`bind_parameter_layout` in
`.work/xsh-ref/src/sema/arguments.rs`) resolves a positional argument to the
next **unoccupied** non-rest parameter slot (`while next < len &&
occupied[next] && !rest { next += 1 }`), and named arguments bind by name;
duplicate diagnostics apply only to actually duplicated names. The candidate
had no skip loop, so any named argument followed by a positional argument
mis-bound.

## Fix

Four binding sites updated to skip already-bound parameter slots before
placing a positional argument (matching the reference occupancy rule):

- `apps/bxsh/src/checker.blood` `Checker.check_call_bind_args` (callable
  signature calls, used by method/callable values) — skip bound slots,
  variadic rest handling unchanged, `pos_idx` increments only after binding.
- `apps/bxsh/src/checker.blood` `Checker.check_call_fn` (named function and
  module calls) — same skip loop; duplicate detection remains for repeated
  named arguments only.
- `apps/bxsh/src/lower.blood` `Lower.call_expr` `CK_CALL_FN` — same slot skip
  before assigning `regs[pos_idx]`; rest arguments collect once fixed slots
  are full.
- `apps/bxsh/src/lower.blood` `Lower.call_expr` `CK_CALL_FNVAL` (callable
  values) — same skip loop over `sig_param_*` slots.

Removed the now-unreachable "parameter supplied more than once" branches on
the positional paths (named duplicates are still rejected by the named
branches in checker and lower).

Added `frontier_names_mixed_positional_and_named_arguments_fill_remaining_in_order`
to `apps/bxsh/tests/frontier_names_tests.blood`: positive cases
(`combine(1, 2, third: 3, 4)`, `combine(third: 3, 1, 2, 4)`,
`combine(1, third: 3, 2, 4)`, `combine(first: 1, 2, 3, 4)`) check clean, and
a negative control `combine(1, third: 3, 2, 4, 5)` still fails with
`check.arity-mismatch`.

## Before/after

`core/date.xsh` has six mixed call sites (`format_text(..., utc: ..., style)`
at lines 444, 445, 469, 471, 475, 605). Before the fix, `xsht check
core/date.xsh` rejected each site with a pair of diagnostics
(`err[check.named-arg]: parameter supplied more than once` +
`err[check.arity-mismatch]: function expects 4 arguments, found 4`), causing
the `date` command tests to exit status 2 at startup. After the fix:

```
(cd .work/xsh-ref && <WT>/.work/chain/out/xsht check core/date.xsh)
xsht check: 1 file in 0.00s (...)   # 0 diagnostics, exit 0
```

Direct runtime spot check against the reference binary (candidate vs
`.work/ref/xsh` on `core/date.xsh`, `TZ=UTC`):

| invocation | reference | candidate |
| --- | --- | --- |
| `+%F` | `2026-12-29` | `2026-12-29` |
| `+%#z` | `+0000` | `+0000` |
| `-u +%F %T` (format split as two shell args) | `date: extra operand '%T'` | same |
| `-R` | matching RFC-email line | same |
| `-d 2020-01-02 +%F` | `2020-01-02` | `2020-01-02` |
| `--iso-8601=seconds -d @0` | `1970-01-01T00:00:00+00:00` | same |

Mixed-binding runtime check (candidate `xsh`):

```
pure combine(a: Int, b: Int, c: Int, d: Int) -> Int { a * 1000 + b * 100 + c * 10 + d }
print combine(1, 2, c: 3, 4)
print combine(c: 3, 1, 2, 4)
print combine(1, c: 3, 2, 4)
```

prints `1234` three times (exit 0).

Negative controls (`xsht check`, exit 2):

- `combine(1, 2, c: 3, c: 4)` → `err[check.named-arg]: parameter \`c\` supplied
  more than once` + `err[check.arity-mismatch]`.
- `combine(1, c: 3, 4)` → `err[check.arity-mismatch]: function expects 4
  arguments, found 3`.
- `combine(1, c: 3, 2, 4, 5)` → `err[check.arity-mismatch]: function expects 4
  arguments, found 4`.

### Targeted frontier (baseline `apps/bxsh/compat/frontier/baseline.json`, 12,116 protected)

Command per file (run from the worktree):

```
env HOME="$PWD/.work/home" TMPDIR="$PWD/.work/tmp" BLOOD_COLOR=never \
  python3 /Users/josh/repos/laputa-systems/transfusion/scripts/frontier.py run \
  --candidate "$PWD/.work/chain/out/xsht" --candidate-xsh "$PWD/.work/chain/out/xsh" \
  --source /Users/josh/repos/laputa-systems/transfusion/.work/xsh-ref \
  --baseline /Users/josh/repos/laputa-systems/transfusion/apps/bxsh/compat/frontier/baseline.json \
  --jobs 1 --timeout 300 --memory-mb 8192 \
  --out-dir "$PWD/.work/tmp/frontier-<name>" --file <file>
```

| file | rows | before differ/match | after differ/match | differ→match | match→differ | protected in scope / matched / regressed |
| --- | --- | --- | --- | --- | --- | --- |
| `core/tests/test-uu-date-1.xsh` | 79 | 75 / 4 | 2 / 77 | 73 | 0 | 4 / 4 / [] |
| `core/tests/test-uu-date-2.xsh` | 77 | 73 / 4 | 7 / 70 | 66 | 0 | 4 / 4 / [] |
| `core/tests/test-date.xsh` | 36 | 31 / 5 | 7 / 29 | 24 | 0 | 5 / 5 / [] |
| **total** | **192** | **179 / 13** | **16 / 176** | **163** | **0** | **13 / 13 / []** |

All runs report `problems: []`; `protected.regressed: []`.

Remaining 16 differ rows are unrelated to argument binding:

- 3 `host-blocked/failed` non-UTF-8 path cases (same as baseline).
- 4 `spawn: raw byte argv does not support stdin redirection` (spawn gap).
- 9 date behavior/tooling rows: `env` exit 127, format modifiers/width bounds
  (status 4), two timezone/DST calendar assertions, and one
  `--resolution` exit status 4.

Not run in this lane (targeted frontier only): `core/tests/test-bb-date.xsh`,
`core/tests/test-gnu-date.xsh`, `core/tests/test-uu-date-3.xsh`; a full
landing gate and strict-v2 sweep are the captain's job.

## Verification numbers

- Build (`apps/build`, SDKROOT per `common.md`): `store HIT` identity
  `23bbda29cabbb774133e1eae8dc5eb7200ef6efbce6c4a430de88f5794247ca0`; rc 0,
  `dev-apps-build: ok`.
- Apps stage4 `--json check`: `ok: true`, `diagnostics: []`.
- Stage4 `--json test bxsh`: `picked 424`, `executed 424`, `passed 424`, `failed 0`, `skipped 0`, `refused 0`, `ok: true`, exit 0 (includes the new
  mixed-argument test).
- Oracles: s1 7/7 match, x12a 2/2 match, argv 12/12 match, `problems: []`.
  (The first argv run hit one transient `setup-error` / `ProcessLookupError`
  on `x10cli-argv-ab`; immediate re-run in a fresh receipt dir was 12/12 match.)

## Gaps

- `check.arity-mismatch` count for extra positional arguments still reports
  `found (got - extra_pos)` (e.g. 5 arguments reports `found 4`); pre-existing
  candidate behavior, unchanged here.
- The four remaining date `passed-to-failed` groups above (raw byte argv
  stdin redirection, timezone/DST formatting, `--resolution`, format
  modifiers) are separate defects.
- Full protected-set landing gate not run by this lane.
