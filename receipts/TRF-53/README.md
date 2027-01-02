# TRF-53: owned code that can be deleted

Read-only audit, 2027-01-01, against Blood v0.0.30 in `upstream/blood` and the working tree as the
lead was editing it (base `89d07813`). Nothing was built or run. Every line count is measured; every
"lines removed" for a replacement or merge is an estimate of what is left after a short adapter.
Line numbers move, so look symbols up by name.

Starting point: `receipts/consolidation-inventory/` (2026-12-28). Its dead libraries (`bytes`,
`collections`, `hash`, `numeric`, `proc`, `time`, `fsroot`, JSON/regex/table formats,
`x12a_proc.blood`) are already gone. This audit covers what remains: 4 library directories and
`apps/`.

## Files

| File | Contents |
| --- | --- |
| `findings.tsv` | 83 findings, one per row, ordered by lines removed per unit of risk |
| `dead.tsv` | every unreachable item and every unreachable `if` arm, with its line (output of `reach.py . arms`) |
| `reach.py` | reachability, duplicate-function and who-calls queries over `apps/` and `libs/` |
| `blocks.py` | repeated runs of identical lines |
| `idioms.py` | counts of two repeated handle-destroying idioms |

Run them as `python3 -I receipts/TRF-53/reach.py . arms` from the repository root.

## Landed

2027-01-02, Linux x86-64, owned sources net of the parity fixes in the same change:

- every item in `dead.tsv`, and `libs/unicode` (F02);
- F01 and F05: `Machine.eval_fn` and its eleven `_core` twins, so one interpreter runs every
  function. Scripts that pull a stream by hand or load a module at run time now reach processes and
  the environment like any other code. The owned test that asserted the old refusal
  (`host service env is not available`) now asserts that `env.get` works.

Checked with the 477 owned tests, IR for macOS arm64, and the strict-v2 judge over all 7,129
`tests/xsh` bodies: 3,499 matched before, 3,777 after, one lost in the sweep
(`fs_prims.xsh::test_copy_file_cancels_an_idle_connected_fifo_source`, a signal-timing test that
passes 3 of 3 alone with both the old and the new binary). `core/tests` was not compared.

## Totals

| Category | Risk | Lines |
| --- | --- | ---: |
| Dead: no path from any `main`, no test names it | low | 1,969 |
| Replace with Blood std: `libs/unicode` (406 code and manifest, 345 inline tests) | low | 751 |
| Replace with Blood std: hand-written helpers | low | 810 |
| Merge identical or near-identical helpers in this repository | low | 703 |
| Interpreter: reuse `eval_std_method`, one `eval_program_run_host` | low | 346 |
| Unused INI accessors (tests adjusted) | low | 22 |
| **Low risk, together** | | **4,601** |
| Interpreter: delete the "core" copy | medium | 3,346 |
| Diff engine, pattern field loop, escape decoder | medium | 205 |

The rows overlap by about 25 lines (a few destroy loops sit inside code that other rows delete).

## The main findings

**1. There are two interpreters (F01, 3,346 lines, medium risk).** `Machine.eval_fn` (2,724 lines) and
`Machine.eval_fn_host` (3,266) are the same loop: only 34 lines of `eval_fn` are not in the other.
Eleven helpers are doubled with it (`stream_pull_core`/`_host`, `cancel_error_*`, `call_spread_*`,
`x12a_run_nested_plain`/`_traced` and so on). The core copy exists because its `needs` row has no
process or environment capability, so `run`, `spawn` and `wait` there end with
`host service process is not available`.

It is not test-only. `module.load`, and pulling a stream by hand through `call_method_core` or
`call_module_core`, reach it from ordinary scripts. By reading, a script that runs a process inside such
a stream or inside a dynamically loaded module is refused, although the same code works elsewhere. So
deleting the copy should also gain behaviour, but nobody has run that case. The cost is in signatures
and tests: five functions need a wider `needs` row once F03 is in, and 74 `eval_program` calls in 26 test files
need an `Env` and `Process` provider. `x12a_tests.blood` asserts the refusal for `env` and must change.

**2. Half of that can start today (F05, 270 lines, low risk).** `eval_fn_host` has an inline copy of
`eval_std_method`, which `eval_fn` already calls. A diff shows two differences: one `XH_ENV_*` branch in front,
and control flow that `XaStdOut` already carries. No signature changes.

**3. `libs/unicode` can go (F02, 751 lines).** Its one caller is `ini_scalar_at`, which discards the
error detail that was the reason for writing it. `std.bytes.decode_utf8_at` does the same there.

**4. Selector arms nothing can reach (F03, 436 lines).** `Machine.x12a_std_extra` handles 29 selectors
(`XM_PATH_NAME`, `XM_LIST_SORT`, `XH_TOML_DECODE`, ...) that the checker and the lowering never emit.
They were replaced by the string dispatch in `call_method_core` and `call_module_core`. A plain
reference count misses them, because the constants are still compared.

**5. The old process runner (F04, 388 lines).** `run_capture_cfg`, `run_stream_cfg`, `run_inherit_cfg`
and their `_env` forms only call each other. `xa_exec_pipeline` replaced them. The December inventory
still listed them as in use.

**6. Smaller clusters.** Dead: the old contract comparison (F08), three fsroot helpers (F11), old lexer
paths (F14), five debug dumpers (F07), three opcode arms (F13). Repeated: 77 loops that destroy a vector
of handles (F06) and 144 `new_result_ok` + `destroy` pairs (F09), each worth one `Store` method. The long
`k1..k5` record-building chains were not turned into a finding: record construction differs site by site.

## Bugs seen on the way

Read from the code, not reproduced.

- `std.text.push_byte` has the contract `requires b < 128`. These push every input byte through it, so a
  non-ASCII character should trap: `tmpl_ascii_case` (template `upper`/`lower`), `xa_shell_escape_word`
  (message for a failed command), `xa_http_lower_text`, `xacli_ascii_lower`, `xacli_ascii_upper`,
  `cli_upper_name`, `cli_kebab`, `xacli_kebab`, `xacli_norm_name`. Replacing them (F24, F28, F32) fixes it.
- `arch_parse_u64_str` multiplies without an overflow check, so a pax header with a 20-digit number should
  trap instead of reporting a corrupt archive.
- `Store.x12a_json_encode_into` has no float case and would write `null`; `codec.encode` uses it.

## Kept, with the reason

| Area | Lines | Reason |
| --- | ---: | --- |
| Regex engine in `x12a_std.blood` | 1,210 | `pkg/regex` now has ordered Pike search and captures, and a separate PCRE engine. The most valuable replacement left, but error text, byte offsets and replacement rules need differential runs first. Own ticket |
| TOML decoder | 411 | `pkg/toml` keeps document order, but accepts floats and dates that the owned decoder refuses. Own ticket |
| JSON decoder | 283 | refuses duplicate keys, own messages and offsets |
| Terminal width | 220 | deliberately narrower tables than upstream's Unicode clusters |
| Calendar formatting | 618 | flags that `std.time.format_civil` lacks; the arithmetic already uses `std.time` |
| HTTP and sockets | 1,496 | `pkg/http` brings its own reactor and TLS |
| Archive engine | 2,189 | the collision and containment policy is XSH's; only the tar and zip codecs are candidates |
| bzip2, LZMA-alone, INI | 2,547 | upstream has no equivalent |
| Value cells in `value.blood` | 106 | only `ownership_tests.blood` and `docs/architecture.md` use them: the lead's decision |

## Suggested order

1. All `dead` rows in one commit. The compiler proves the absence of callers.
2. F02, then F05.
3. Helper replacements and merges, one file at a time.
4. F01 as its own ticket, after F05, with a new test for a process run inside a loaded module.

## Method and limits

`reach.py` tokenizes the sources, drops strings and comments, and walks names from `fn main`. Calls
resolve by spelling, so an item that shares its name with a local or a field counts as alive: the dead
list can miss code but each entry was also checked by a plain text search. For arms, a constant counts as
emitted unless it only ever appears next to `==`, `!=` or `=>`; all emitters of `OP_STD_METHOD` were
then read by hand.

Not verified: that any change compiles (in particular `std.Vec.contains` on `Vec<str>` with a `view str`
needle), that output is unchanged, and that the tests named per row really exercise the helper. Tests
were matched by feature name, and several rows say that none was found. String-dispatched members that the
checker always rejects may hide more dead arms; that was not searched. Struct fields and unused
parameters were only sampled. No upstream package was qualified.
