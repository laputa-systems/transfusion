# BXSH runtime architecture

BXSH is the Blood-native XSH implementation. This document describes the
shared contract used by the T04/T05 S1 slice: one program graph, one indexed
typed IR with an independent verifier, one evaluator, one refcounted value
store and one host-service registry. The pinned Rust XSH at
`laputa-systems/xsh@6aa5a740ab1fb218bad6ec161c96edbfda9d99c8` remains the
behavioral oracle; it is never invoked as a fallback.

Scope is macOS arm64 (`aarch64-apple-darwin`) only. Linux, musl and ELF are
unverified and not claimed.

## Pipeline

Source flows through a single direction; no stage reads the next stage's
output back:

```
source files -> lexer -> parser -> loader/module graph
             -> checker -> lowerer -> indexed typed IR
             -> verifier -> evaluator + value store + host registry
```

| Stage | File | Result |
| --- | --- | --- |
| Lexer | `apps/bxsh/src/lexer.blood` | `Program.tok_*` tables, spans into `file_texts` |
| Parser | `apps/bxsh/src/parser.blood` | `Program.ast_*` records with linked child lists |
| Loader | `apps/bxsh/src/loader.blood` | Entry module plus transitive `use` modules in `Program.mod_*` |
| Checker | `apps/bxsh/src/checker.blood` | Typed functions, error families, local slots, diagnostics |
| Lowerer | `apps/bxsh/src/lower.blood` | Dense typed IR per `FnId` |
| Verifier | `apps/bxsh/src/ir.blood` (`verify_program`) | `verify.invalid-ir` diagnostics, no execution on failure |
| Evaluator | `apps/bxsh/src/evaluator.blood` | `Outcome` over `Machine`, `Store` and `HostRegistry` |
| Value store | `apps/bxsh/src/value.blood` | Dense refcounted handles with explicit alias and destroy |
| CLIs | `apps/bxsh/src/main.blood`, `apps/bxsh/src/bxsht_runner.blood` | `xsh <file>` and `xsht` test declarations |
| Entry package | `apps/bxsht/` | Thin `bxsht.main` calling `bxsh.bxsht_run()` |

## Program arena

`Program` in `apps/bxsh/src/core.blood` owns every compile-time graph in flat
`Vec` arenas addressed by dense `u32` IDs: strings, files, tokens, spans, AST
nodes, children, diagnostics, modules, functions, error families, variants,
types, typed IR instructions, IR operands and local slot types.
`NONE = 4294967295` marks an absent ID. One arena holds the whole program, so
functions, types and IR cross-reference each other by index with no pointers
and no ownership cycle between stage structures.

The checked AST and IR are treated as immutable input to the evaluator.
`verify_program` appends diagnostics to the same arena when it rejects IR.
Runtime values never live in `Program`; they live in the evaluator's store.

## Indexed typed IR and verifier

`apps/bxsh/src/ir.blood` defines the opcodes and `verify_program`. Each
function owns a contiguous instruction range `fn_ir_off..fn_ir_off+fn_ir_len`.
An instruction is addressed by its dense instruction ID and produces at most
one typed value registered under that same ID, so an operand is simply a prior
instruction ID in the same function. Jumps store absolute target instruction
IDs in `ir_i`. Locals are per-function dense slots whose types sit at
`loc_ty[fn_loc_off + slot]`.

The verifier is independent of the lowerer and the evaluator. It checks that
every opcode is known, every operand register is defined earlier in the same
function, every jump target stays inside the function, and construct payloads
match their opcode. Failure produces `verify.invalid-ir` diagnostics and a
nonzero exit; no instruction runs. Both CLIs call `verify_program` before
evaluation, and `eval_program` and `eval_fn_entry` verify again so no caller
can execute unverified IR.

## Value store

`Store` in `apps/bxsh/src/value.blood` is the only owner of runtime values.
Every value is a dense `u32` handle into the store; handle `0` is the immortal
Unit value. Value kinds are `VK_UNIT`, `VK_INT`, `VK_BOOL`, `VK_STR`,
`VK_PATH`, `VK_RESULT`, `VK_OPTION`, `VK_VARIANT`, `VK_CELL` and `VK_CLOSURE`.

Ownership rules are explicit rather than implicit:

- Every constructor returns a handle with one owned reference.
- `alias` adds a reference and returns the same handle. Two handles that alias
  the same cell observe the same mutation (`cell_set`, `cell_get`).
- `destroy` releases one reference. When the count reaches zero the store
  releases child handles recursively: `Result` and `Option` payloads, error
  variant fields, cell contents and closure environments.
- Destroying an already-dead or out-of-range handle returns false and
  increments `double_frees` without corrupting other slots. Destroying handle
  `0` is a no-op.
- Slots are recycled through a free list, and variant and closure child
  regions through a first-fit free list, so arena length tracks peak live
  values instead of total allocations. The bounded-growth test asserts
  `arena_len() <= 8` and `elem_capacity() <= 4` across 2,500 allocations.
- The store is strictly acyclic. `cell_set` is the only mutating operation and
  rejects any value that already reaches the target cell, incrementing
  `cycles_rejected` and leaving existing payloads unchanged.
- `created`, `destroyed`, `live_count`, `max_live`, `aliases`, `double_frees`
  and `is_clean` expose the invariants tests assert.

## Evaluator

`Machine` in `apps/bxsh/src/evaluator.blood` owns one `Store`, one
`HostRegistry`, the step counter, call depth, live-value budget and pending
unwind handle.

Each `eval_fn` call builds a frame of local slots and one register slot per
instruction. The frame owns one store reference per non-unit register and
local. `OP_GET_LOCAL` and `OP_SET_LOCAL` alias their values, and a returned
handle is aliased before the frame releases its registers, so a value survives
its creator frame with exactly one owned reference. Every exit from a frame
runs the same release loop: normal return, trap, uncaught error and
cancellation all release the frame.

`Outcome` reports `status`, `exit_code`, `message`, `steps`, `created`,
`destroyed`, `peak_live`, `clean`, `double_frees` and `host_calls`. Status
codes are `EVAL_OK`, `EVAL_TRAP`, `EVAL_UNSUPPORTED`, `EVAL_CANCELLED` and
`EVAL_INVALID_IR`. `outcome_from` refuses to report success from a store that
is not clean or that observed a double free: it turns `EVAL_OK` into a trap.
A trap, unsupported operation or cancellation never returns exit 0.

Error propagation uses `OP_QUESTION`. On `Result` `Err`, the payload is aliased
into `Machine.unwind` and execution stops with a trap; `finish_error` extracts
the message from the unwind payload and releases it. The frame release and
unwind release keep the store clean on error paths.

Entry rules follow the pinned reference: `__script` runs first; if it finishes
normally, a zero-argument module function named `main` runs if present. A
`main` returning `Int` in `0..=255` sets the exit status. Runtime traps exit 3,
invalid or unsupported IR exits 4, and check or load diagnostics exit 2.

### Resource bounds and cancellation

`Limits` carries `max_steps` (default 16,000,000), `max_depth` (default 128)
and `max_live` (default 65,536). The evaluator checks the step budget and live
value count before every instruction and refuses calls beyond `max_depth` with
`call depth exceeded`. `Machine.cancel_after` cancels once a step count is
reached. Exceeding any bound sets `EVAL_CANCELLED` with exit 3 and unwinds the
frame cleanly; the tests assert `created == destroyed` and zero double frees
after cancellation, depth traps and error unwinds.

### Stable unsupported label

Constructs the evaluator does not implement produce `EVAL_UNSUPPORTED` with
the message prefixed by `UNSUPPORTED_LABEL = "bxsh.unsupported"` and exit 4.
`run_file` prints that message to stderr. Examples are displaying a value kind
outside the checked surface, an unknown IR opcode that passed verification, a
missing host service registration, and an unknown function or variant ID.
Refusal is explicit and never falls back to another interpreter.

## Host registry and services

`HostRegistry` registers four host services: `HOST_STDIO`, `HOST_FS_READ`,
`HOST_FS_WRITE` and `HOST_ENV_ARG`. The evaluator checks that the required
service is registered before dispatching a host opcode and records every call
in the registry (`calls_for`, `total_calls`), which tests assert.

| Service | IR opcode or API | Behavior |
| --- | --- | --- |
| Stdio | `OP_PRINT`, `OP_DISPLAY` | `print` writes its argument string plus newline to stdout |
| Fs read | `OP_CALL_HOST_PATH_READ` | `Path.read_text()` returns `Ok(Str)` or `Err(fs-read failed)` as a `Result` |
| Fs write | `OP_CALL_HOST_PATH_WRITE` | `Path.write(text, mode?)` truncates or creates the file, writes bytes, sets the mode; default mode `0644` (`420`), explicit mode such as `0o600` passed through `fchmod` |
| Env args | `host_env_args` | `std.os.args()` snapshot exposed to the CLI |

A host read failure builds a `Result` error with family `HOST_ERR_FAMILY` and
variant `0` whose payload is the string `fs-read failed`, so `?` turns it into
the same trap the reference reports. `host_fs_write` sets the requested mode
through `std.sys.set_file_mode` and accepts `ENOTSUP` from virtual filesystems
(`MemFs`) that do not implement POSIX permission bits.

The host boundary is the Blood capability seam (`needs { std.sys.Fs,
std.sys.Stdio, std.sys.Env }`) and `provide { ... }` service substitution in
tests. That seam is a Blood host capability, not a claim about XSH effect
semantics; the checker still rejects XSH programs that violate the reference
effect rules.

## Diagnostics

`Program.render_diag` formats diagnostics in the pinned reference shape:

```
err[check.type-mismatch]: type mismatch
  main.xsh:2:20
    let value: Int = "text"
                     ^^^^^^ expected Int, found Str
```

The code, message, file, line, column, source line, underline width and label
come from the arena. Both CLIs print rendered diagnostics to stderr and exit 2
without evaluating.

## Command line entry points

`xsh <file>` (`apps/bxsh/src/main.blood`, `run_file`) runs load, check, lower,
verify and evaluate in order, printing diagnostics or trap messages to stderr.
The module's `main` return value becomes the exit code.

`xsht` (`apps/bxsh/src/bxsht_runner.blood`, `bxsht_run`) discovers `test`
declarations, or selects one by `--exact-id <path>::<name>`, runs each through
`eval_fn_entry` with the shared evaluator, prints `<id> ... ok` or
`<id> ... FAILED`, and ends with
`test result: ok. N passed; 0 failed; 0 skipped` or the `FAILED.` form. A file
that fails load, check, lower or verify exits 2; a failed test exits 1; no
matching test exits 2. `apps/bxsht` only forwards to `bxsh.bxsht_run()` so both
binaries share one evaluator.

## Tests

`apps/bxsh/tests/ownership_tests.blood` holds the isolated T04 probes and is
run by the seed compiler's test runner:

```
cd .work/bxsh/ws
BLOOD_COLOR=never BLOOD_NO_VERDICT_CACHE=1 TMPDIR="$PWD/../tmp" \
  ../../seed-root/blood --db "$PWD/../store" test bxsh
```

The tests cover alias identity through a mutable cell, recursive release of
nested `Result` and `Option` payloads including error family identity, closure
environment retention after outer handles are released, cycle rejection,
bounded arena reuse, double-free reporting, host registry accounting and Env
arguments, re-entrant host calls through nested procedures against `MemFs`
and `Stdio.Capture`, clean reclamation after error unwinds, depth and step
budgets, cancellation, and IR verification before execution.

The S1 end-to-end witnesses and their receipts live under `receipts/S1/`.
Reference comparison runs `scripts/oracle.py verify`, which compares
termination, stdout, stderr, filesystem effects and nested-interpreter sentinel
evidence against the frozen reference record. Only the documented `xsht-test`
report normalization is applied; raw bytes stay in each receipt.

## Current limits

The S1 slice implements the checked subset exercised by the seven witnesses:
integers, booleans, strings, paths, pure functions, module imports, `Result`,
`Option`, error families, `if let`, `?`, `print`, `assert`, `trim`, file
read and write, and `test` declarations with `ctx`. Closures, cells, float
values and the wider standard library exist in the value store contract but
are not yet reachable from parsed source; constructs outside the slice are
rejected by the checker with diagnostics.
