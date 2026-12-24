# TRF-21 — cpu ambient module vertical slice (`cpu.count`)

Scope: **macOS arm64 only**. First vertical slice after X10 slice 1 that moves
the protected native compatibility ratchet above zero: the frozen native test
`tests/xsh/stdlib/cpu.xsh::test_cpu_count` now executes and passes through
`xsht` (`examples` probe in `frontier-cpu-probe.json`, `matched: 1`,
`passed: 1`).

`<WT>` denotes the verification worktree and `<CACHE>` the shared repo-level
`.work/cache`; both are outside the committed tree. Receipts under this
directory are sanitized (no absolute home paths).

## Inputs and pins

| Input | Value |
| --- | --- |
| Base `main` | `016a178` (X10 slice 1) plus `7b039b6` frontier baseline |
| `out/xsh` | 433904 bytes, SHA-256 `a4585237b82220e7557dc173320aea38f6544c5095b82fa23bcc00ee0a77ffd3` |
| `out/xsht` | 500321 bytes, SHA-256 `df42fa71cefdbd2bf219e1bed9814b45ee1fee7514a89e564886c0c67c11fa18` |
| Dev-store entry | identity `c580e06dc39b6550c04071477f3f0db493c24fd50b55a7bf7194e15fa868c770` (verified HIT) |
| `cpu-selection.tsv` | 4 pinned cases (1 positive, 3 reference diagnostics) |

## What the slice changes

- `checker.blood`: ambient `cpu` module resolution for `cpu.count()` only
  (zero-argument Int call), `check.unknown-module-api` for other `cpu` members,
  `check.module-member` for `cpu.count` used as a value, and `check.arity` for
  extra arguments.
- `ir.blood` / `lower.blood` / `evaluator.blood`: new
  `OP_CALL_HOST_CPU_COUNT` opcode lowered from the checked call and evaluated
  via `std.os.cpu_count()` (pure standard call, zero host-service calls).
- `package.blood`: `std.os.Libc` requires `ffi: Ffi {}` (documented in
  `blood guide ffi`); `bxsht` propagates `allow_ffi: true` to its `bxsh` dep
  and the evaluator entry points carry the `std.os.Libc` need.
- `apps/bxsh/parity/cpu-selection.tsv` and four `x10-cpu-*` cases.
- `ownership_tests.blood`: cpu unit test plus the pre-existing fsfail probe's
  bare `print t` updated to `print f"{t}"` so the seed-compiler test gate passes
  again on the bare-print diagnostics from X10 slice 1.

## Commands and results

Build in `<WT>` with `XDG_CACHE_HOME=<CACHE>`, `HOME=<WT>/.work/home`,
`TMPDIR=<WT>/.work/tmp`, `BLOOD_COLOR=never`:

```sh
sh bootstrap/buildlib-tasks build.xsh run apps/build
# dev-store HIT c580e06dc39b6550c04071477f3f0db493c24fd50b55a7bf7194e15fa868c770
# apps/build rc=0 (stage4 builds bxsh.main and bxsht.main)
sh bootstrap/buildlib-tasks build.xsh run check
# check rc=0
```

Seed-compiler ownership tests (staged workspace from
`upstream/blood/tools/stage-bootstrap-ws.sh` with `apps/bxsh` and `apps/bxsht`
copied in, `test bxsh`):

```
ok listed=0 picked=12 executed=12 passed=12 failed=0 skipped=0 refused=0
```

See `ownership-tests.log`.

Reference parity (pinned Rust XSH `.work/ref`):

```sh
python3 scripts/oracle.py record-reference --selection apps/bxsh/parity/cpu-selection.tsv \
  --reference-dir <main>/.work/ref --receipt-dir receipts/TRF-21/cpu/reference \
  --scratch .work/oracle-cpu-rec-scratch \
  --build-record receipts/oracle/build/reference-build.json \
  --out receipts/TRF-21/cpu/reference-set.json --sanitize-receipts
# {"out": "receipts/TRF-21/cpu/reference-set.json", "cases": 4}

python3 scripts/oracle.py verify --selection apps/bxsh/parity/cpu-selection.tsv \
  --reference-dir <main>/.work/ref --candidate-dir <WT>/.work/chain/out \
  --reference-record receipts/TRF-21/cpu/reference-set.json \
  --build-record receipts/oracle/build/reference-build.json \
  --receipt-dir receipts/TRF-21/cpu/verify --scratch .work/oracle-cpu-ver-scratch \
  --out receipts/TRF-21/cpu/verify.json --sanitize-receipts
# {"pass": true, "problems": [], "verdicts": {"match": 4}, "warnings": []}
```

Regression parity on the same candidate: S1 reference selection `match: 7`;
existing `x10-selection.tsv` `match: 9`.

Native frontier single-file probe:

```sh
python3 scripts/frontier.py run --candidate .work/chain/out/xsht \
  --candidate-xsh .work/chain/out/xsh --source <main>/.work/xsh-ref \
  --reference-dir apps/bxsh/compat/reference/native \
  --out-dir .work/frontier/cpu-probe --timeout 5 --jobs 1 \
  --file tests/xsh/stdlib/cpu.xsh
# counts: matched 1 (passed 1), refused 0, differ 0, problems []
```

See `frontier-cpu-probe.json`. This is a single-file probe, not a baseline;
the full sweep and ratchet update happen on merged `main`.

## Files changed

`apps/bxsh/package.blood`, `apps/bxsh/src/{bxsht_runner,checker,evaluator,ir,lower,main}.blood`,
`apps/bxsh/tests/ownership_tests.blood`, `apps/bxsht/package.blood`,
`apps/bxsht/src/main.blood`, `apps/bxsh/parity/cpu-selection.tsv`,
`apps/bxsh/parity/cases/x10-cpu-*/main.xsh`, `receipts/TRF-21/cpu/*`.

## Unsupported / deferred / gaps

- Only `cpu.count()` is registered; other standard modules and `check.standard-module-shadow`
  remain for later X10 vertical slices.
- No full frontier baseline change in this slice; D10 (TRF-30) still waits on
  TRF-23/TRF-27. No Linux/musl/ELF qualification.
