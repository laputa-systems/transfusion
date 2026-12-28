# Memory-lifecycle investigation: range materialization and child-arena retention

## Scope

macOS arm64 (`aarch64-apple-darwin`) only; no Linux/musl/ELF claim. One narrow
memory-lifecycle investigation (owner steering 0a261106), not a performance
campaign. Base: `c89143cd` on `lane/mem-lifecycle`, worktree
`.work/wt/mem-lifecycle`.

Build used the shared verified dev store entry
`/Users/josh/repos/laputa-systems/transfusion/.work/cache/devbuild/entries/23bbda29cabbb774133e1eae8dc5eb7200ef6efbce6c4a430de88f5794247ca0`
(identity `23bbda29cabbb774133e1eae8dc5eb7200ef6efbce6c4a430de88f5794247ca0`,
store HIT) with `SDKROOT=/Applications/Xcode.app/Contents/Developer/Platforms/MacOSX.platform/Developer/SDKs/MacOSX.sdk`.

## Root causes

### 1. `range(...)` was eager and materialized every integer in the value store

`apps/bxsh/src/evaluator.blood` `OP_RANGE` built a `Vec<u32>` of
`Store.new_int(v)` for every `v` in `begin..end`, then wrapped it in a list.
The reference (`runtime/eval/lowered_run/indexed_run.rs:1027`,
`runtime/value.rs:1532`) returns a lazy `IntRangeStream` bounded only by the
`count * size_of::<Value>() <= isize::MAX` check, which fails with a
propagated `HostIo`/ENOMEM error.

Measured scaling on the base candidate (`apps/bxsh/src/evaluator.blood`
`OP_RANGE`): a bare `for i in range(n) {}` measured 19 MB / 77 MB / 154 MB peak
RSS for `n = 100000 / 500000 / 1000000` — linear in `n` before entering the
loop (~150 B per materialized item).

Consequences:
- `tests/xsh/statement-driver.xsh::test_frames_only_empty_iterations_stop_at_a_deadline`
  (`for i in range(4000000000) {}`) allocated until the 1024 MiB harness cap /
  16.6 GiB peak (`error/memory-limit`) instead of timing out at 50 ms.
- `core/tests/test-split.xsh::test_split_round_robin_allocation_failure_is_an_applet_error`
  reaches `for _ in range(MAX_COUNT)` with `MAX_COUNT = 9223372036854775807`;
  reference fails the range construction with ENOMEM (caught by `try` in
  `split.xsh` `round_robin`, reported as `split: memory exhausted`), while the
  candidate materialized ranges: 21.4 GiB peak and exit 1 after 90 s without
  the expected message.

### 2. Child-arena free ranges did not coalesce, so append-by-concat grew quadratically

List comprehension (`comp_clause_tail`), `collect { yield ... }` (`yield_stmt`)
and pipeline stages (`pipe_append`) accumulated a list by emitting
`OP_MAKE_LIST` (one-element list) + `OP_LIST_CONCAT` + `OP_SET_LOCAL` per item.
`Store.x12a_list_concat` copied every element into a fresh `len+1` child region
before the old `len`-region was released after the assignment. Two costs
followed: (a) `Store.elem_free` pushed each freed region without coalescing,
so the next `len+1` request could never reuse the `len`-sized region and
`Store.elems` grew by `sum(1..n)` slots (the memory blow-up); (b) every item
copied the whole list (quadratic CPU even once memory was bounded).

Measured with a probe replicating the test body and comprehension accumulators
on the base binary:
- `[char for char in output.byte_slice(2)]` with 6,600 / 20,000 chars: 226 MB
  / 1.88 GB peak RSS (quadratic in `n`).
- `unicode_bytes()` workload generator (1,100,000-byte fixture, 18,300
  `collect` chunks): 3.57 GiB peak RSS (110,000-byte limit: 35 MB).
- `numbers(1, 30000)` list comprehension used by `core/tests/test-tail.xsh`:
  3.69 GiB measured for the protected tail test.
- `core/tests/test-uu-seq-1.xsh` precision test body at 66,000 chars: 6.62 GiB
  and 52 s before the value budget stopped it.

This is retention amplification, not fixture size: the fixtures themselves are
~1.1 MB (unicode), ~250 KB (tail numbers text), and 66,003 B (seq output).

### 3. Default value budget (65,536 live handles) was below the protected seq fixture's live set

`DEFAULT_MAX_LIVE = 65536`; the seq test builds a `List[Str]` of 66,001
single-character values, so after fixing the arena growth the evaluation still
stopped with `value budget exceeded` at 65,536 live handles. Reference has no
such fixed live-value budget. The default was raised to `1048576` live values
(explicit `limits_new(..., max_live)` used by tests is unchanged; the ownership
budget test still exercises an explicit 0 budget).

## Changes

- `apps/bxsh/src/evaluator.blood`
  - `OP_RANGE` now constructs a lazy `deleg_mode = 5` stream frame
    (`Machine.new_range_stream`) with `range_next` / `range_remaining` /
    `range_descending` state, pulled in both `stream_pull_core` and
    `stream_pull_host`; descending ranges, one-argument `range(end)` as
    `range(0, end)`, and `MIN/MAX` boundary wrapping match the reference
    `IntRangeStream`.
  - `xa_range_distance` / `xa_range_fits` compute `abs_diff(start, end)`
    without signed overflow and reject ranges whose `count * sizeof(Value)`
    would exceed `isize::MAX` (matching reference `indexed_range_bounds`)
    with a catchable `HostIo` ENOMEM error (errno 12) via
    `Machine.host_io_error_action`; uncaught errors propagate with the range
    expression span, and non-Result frames let the raise cross to a caller's
    `try` (needed by `split.xsh`'s `try { round_robin(...) }`).
  - `DEFAULT_MAX_LIVE` raised from 65,536 to 1,048,576.
  - `Outcome` carries `elem_capacity` (child-arena slots) for bounded-memory
    regression tests.
- `apps/bxsh/src/checker.blood`: builtin `range(...)` is typed `Stream[Int]`
  (matching reference `sema/check/call.rs:2111`) instead of `List[Int]`;
  pipeline `.range` stage typing is unchanged.
- `apps/bxsh/src/value.blood`: `Store.elem_free` coalesces adjacent free
  ranges (both sides) before recording them, so repeated allocate-then-free of
  growing list regions reuses the freed prefix instead of growing `elems`
  quadratically. `VK_LIST` stores its child-region capacity in `f2`
  (`Store.new_list` sets it; destruction frees the capacity) and
  `Store.x12a_list_append_local` appends in place when the list is uniquely
  owned (doubling capacity, copying raw handles and freeing the old region),
  otherwise returns a copy with grown capacity for the caller to release the
  old handle.
- `apps/bxsh/src/ir.blood`, `apps/bxsh/src/evaluator.blood`,
  `apps/bxsh/src/lower.blood`: new `OP_LIST_APPEND_LOCAL` (a local slot + item
  register; IR verifier and both evaluator loops) replaces the
  make-one-list + concat + set-local sequence in comprehension projection,
  `collect`/`yield` and `pipe_append`, so accumulation is amortized O(1) and
  bounded by list length instead of quadratic arena growth.
- `apps/bxsh/tests/mem_lifecycle_tests.blood`: executable bounded-memory
  regression tests:
  - `mem_lifecycle_list_append_concat_reuses_child_arena` asserts 500
    append-by-concat steps keep `elem_capacity() <= 4096` (base grows toward
    125k slots) and the store returns clean.
  - `mem_lifecycle_range_stream_is_lazy_and_capacity_failure_is_catchable`
    evaluates descending/one-arg range, a partial `range(4000000000)` collect
    that breaks after 3 items, and `try { range(MAX).collect() }` returning
    `Err(is HostIo)` with errno 12; asserts `steps < 5000`,
    `peak_live < 500`, `elem_capacity < 4096`.
  - `mem_lifecycle_range_loop_stays_bounded_until_step_budget` runs
    `for i in range(4000000000)` under a 4000-step limit and asserts
    `peak_live < 512`, `elem_capacity < 512` instead of materializing.
  - `mem_lifecycle_comprehension_and_collect_keep_child_arena_linear`
    evaluates 8000-element comprehension plus 8000-element `collect` and
    asserts `elem_capacity < 200000`, `peak_live < 50000`.

## Before/after (solo peak RSS, `/usr/bin/time -l`, main binaries vs this branch)

Base numbers are from `receipts/frontier/performance-debt.md` (main `aedaeff4`
binaries, measured 2026-12-28 18:00–18:25Z); after numbers are solo runs of
the same id with `XSHT_PREPARED_CACHE=off` from `.work/xsh-ref` using this
branch's `.work/chain/out/{xsht,xsh}` (2026-12-28 22:13–22:15Z, host load
~10–20). `--jobs`/`--timeout` are not accepted by the candidate `xsht` test
driver; each run is a single exact id.

| test id | before (main) | after (branch) | outcome |
|---|---:|---:|---|
| `tests/xsh/statement-driver.xsh::test_frames_only_empty_iterations_stop_at_a_deadline` | 16,612,224 KiB RSS; `error/memory-limit` at 1024 MiB in 2.2 s | **6,209,536 B (5.92 MiB)** in 0.15 s | pass |
| `core/tests/test-split.xsh::test_split_round_robin_allocation_failure_is_an_applet_error` | 22,979,051,520 B (21.4 GiB); exit 1 after 90 s, wrong message | **10,158,080 B (9.69 MiB)** in 0.04 s | pass (`split: memory exhausted`, no `xaa`) |
| `core/tests/test-uu-seq-1.xsh::test_uu_seq_format_precision_above_formatter_limit` | 7,109,771,264 B (6.62 GiB); exit 1 after 52 s | **23,560,192 B (22.47 MiB)** in 5.47 s | pass |
| `core/tests/test-tail.xsh::test_tail_last_lines_of_a_large_file_seek_backward_across_chunks` (protected) | 3,966,337,024 B (3.69 GiB); 8.3 s | **16,760,832 B (15.98 MiB)** in 7.99 s | pass |
| `dev/tests/test-stdlib-port.xsh::test_the_unicode_workload_is_restored_when_its_bytes_change` (protected) | 3,581,919,232 B (3.34 GiB); 3.9 s | **19,857,408 B (18.94 MiB)** in 0.07 s | pass |
| `dev/tests/test-stdlib-port.xsh::test_the_committed_fixtures_are_identified_by_digest` (protected) | 3,581,313,024 B (3.34 GiB); 2.3 s | **18,284,544 B (17.44 MiB)** in 0.05 s | pass |

After the in-place append change, the remaining seq time (5.47 s wall, ~4.95 s
user) is the `x12a_iter_at` `VK_STR` path copying the whole string and
rescaining scalar offsets per character, not list accumulation; memory is
bounded (22.5 MiB).

## Verification

Final candidate binaries (built with the shared dev store HIT `23bbda29cabbb774133e1eae8dc5eb7200ef6efbce6c4a430de88f5794247ca0`):
`xsh` sha256 `d93ae88ad623a672df39b695664cab35a3aa9eebed5d643490d17d85da55ff2b`,
`xsht` sha256 `fbaf6b17557c01f8f325077a348a51bb0f42fbf4535aca983c19b019604b4a14`.

- `check`: 0 diagnostics (`stage4 --json check`, `ok: true`).
- `test bxsh`: 413 listed/executed/passed, 0 failed, 0 skipped
  (`stage4 --json test bxsh`), including the four new
  `apps/bxsh/tests/mem_lifecycle_tests.blood` tests.
- Oracles (from main with reference dir `/Users/josh/repos/laputa-systems/transfusion/.work/ref`):
  - S1 (`apps/bxsh/parity/selection.tsv`): **7/7 match**, `problems: []`
    (`ov-s1.json`). A first run hit a transient reference
    `setup-error` (`ProcessLookupError`) on `s1-module-import` while other work
    ran; the rerun matched all 7.
  - x12a (`apps/bxsh/parity/x12a-selection.tsv`, `receipts/TRF-23/reference-set.json`):
    **2/2 match**, `problems: []` (`ov-x12a.json`).
  - argv (`apps/bxsh/parity/x10cli-argv-selection.tsv`, `receipts/TRF-39/argv-reference-set.json`):
    **12/12 match**, `problems: []` (`ov-argv.json`).
- Targeted frontier re-runs (`--baseline apps/bxsh/compat/frontier/baseline.json
  --jobs 1 --timeout 300 --memory-mb 8192`, `--file` for
  `tests/xsh/statement-driver.xsh`, `core/tests/test-split.xsh`,
  `core/tests/test-uu-seq-1.xsh`, `core/tests/test-tail.xsh`,
  `dev/tests/test-stdlib-port.xsh`; `.work/tmp/frontier-targeted-final/run.json`):
  - `reference_tests_in_scope: 214`, `tests: 214`, `problems: []`,
    `timeouts_excluded: 0`, `refused: 0`.
  - `protected`: `count: 10893`, `in_scope: 127`, `matched: 127`,
    `out_of_scope: 10766`, **`regressed: []`**.
  - `counts.matched: 151` (`passed` 148, `skipped` 3), `differ: 63`
    (pre-existing classification: `outcome/passed-to-failed` 51,
    `host-blocked/failed` 5, `signaled/signal-15` 5, `failure-class-only` 2).
  - The six reported rows all now `candidate_outcome: passed`, `verdict: match`:
    `test_frames_only_empty_iterations_stop_at_a_deadline`,
    `test_split_round_robin_allocation_failure_is_an_applet_error`,
    `test_uu_seq_format_precision_above_formatter_limit`,
    `test_tail_last_lines_of_a_large_file_seek_backward_across_chunks`,
    `test_the_unicode_workload_is_restored_when_its_bytes_change`,
    `test_the_committed_fixtures_are_identified_by_digest`.
  - Improved vs the tracked performance-debt rows: the three candidate
    pass-to-fail rows (statement-driver frames, split, uu-seq) now match;
    the two protected tail/unicode rows stayed matched with 3.69 GiB / 3.34 GiB
    peak RSS reduced to 16.3 MiB / 19.6 MiB and 19.4 MiB.
  - Extra spot checks outside the targeted five files: exact-id
    `tests/xsh/collections.xsh::test_eager_range_capacity_failure_is_catchable`
    and `tests/xsh/collections.xsh::test_range_yields_each_item_once_in_either_direction`
    both pass (the builtin range now matches reference descending/bounds
    behavior). The remaining eager pipeline-stage test
    (`tests/xsh/collections.xsh::test_eager_pipeline_range_capacity_failure_is_catchable`)
    was observed to grow to ~7.8 GiB RSS in an exploratory run before being
    stopped; see gaps.

## Reproduce

```sh
# build with the shared store (from worktree)
env HOME="$PWD/.work/home" TMPDIR="$PWD/.work/tmp" \
  XDG_CACHE_HOME=/Users/josh/repos/laputa-systems/transfusion/.work/cache \
  TRANSFUSION_CACHE=/Users/josh/repos/laputa-systems/transfusion/.work/cache \
  TRANSFUSION_TMP="$PWD/.work/tmp" \
  TRANSFUSION_DEV_STORE=/Users/josh/repos/laputa-systems/transfusion/.work/cache/devbuild \
  BLOOD_COLOR=never \
  SDKROOT=/Applications/Xcode.app/Contents/Developer/Platforms/MacOSX.platform/Developer/SDKs/MacOSX.sdk \
  sh bootstrap/buildlib-tasks build.xsh run apps/build

# solo test (from the reference tree; candidate xsht takes only --exact-id)
WT=/Users/josh/repos/laputa-systems/transfusion/.work/wt/mem-lifecycle
cd /Users/josh/repos/laputa-systems/transfusion/.work/xsh-ref
env PATH="$WT/.work/chain/out:$PATH" HOME="$WT/.work/home" TMPDIR="$WT/.work/tmp" \
  XSH_PREPARED_CACHE=off /usr/bin/time -l "$WT/.work/chain/out/xsht" \
  test --exact-id <test-id>
```

Frontier targeted re-run command is in `.work/tmp/run-frontier-targeted.sh`
and the exact oracle commands are the `scripts/oracle.py verify` invocations
with `--reference-dir /Users/josh/repos/laputa-systems/transfusion/.work/ref`,
`--candidate-dir <WT>/.work/chain/out`, and receipts `ov-s1`, `ov-x12a`,
`ov-argv` under `<WT>/.work/tmp`.

## Diagnosed-only / gaps

- Pipeline `.range(...)` stage (`STAGE_RANGE` in `Machine.list_stage_op`,
  `apps/bxsh/src/evaluator.blood:19493`) is still eager and lacks the
  descending/overflow/ENOMEM bounds check; it was not one of the reported
  performance-debt rows. `tests/xsh/collections.xsh::test_eager_pipeline_range_capacity_failure_is_catchable`
  remains candidate-side work (observed ~7.8 GiB RSS in an exploratory extra
  run, stopped before the 8192 MiB runner cap; that exploratory run was not
  used for validation).
- Stream frame slots in `Machine.stream_frames` are retired, never compacted;
  repeated range construction in a hot loop still grows that vector by one
  small frame per constructed stream (not fixed here; no measured row showed
  it).
- O(n²) element copying remains in non-accumulator paths (for example
  `Store.x12a_list_concat` used by user `+`/spread); accumulation through
  comprehensions/`collect`/pipeline stages is now in-place.
  `x12a_iter_at` on `VK_STR` copies the whole string and rescans scalar
  offsets from the start on every index (`apps/bxsh/src/x12a_std.blood:1487`),
  so iterating a 66k-character string (the uu-seq test body) is still ~5 s of
  CPU time though memory is bounded; left as time debt, not a memory defect.
