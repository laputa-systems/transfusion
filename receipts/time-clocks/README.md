# Time-clocks lane — real `time.now`, `time.monotonic`, `time.boottime`

## Scope

- Host/target: macOS arm64 (`aarch64-apple-darwin`) only. Linux, musl and ELF are
  unrun and unqualified.
- Branch: `lane/time-clocks`, started from `origin/main` `f0ff3609`; merged
  `origin/main` `8391ecde` (#54 `frontier-mismatch`, #56/#58 parser/typing,
  #57 `frontier-lower-b`, #59 `repomod-check-pipeline`, frontier-ident,
  receipts) into merge commit `b0fd6cac` before the final gates and push.
- Task: replace the temp-file stat probe in `apps/bxsh/src/evaluator.blood`
  (`time.now`, `time.monotonic`, `time.boottime` all returned wall-clock ms via
  a `.xsh-clock-probe` / `.xsh-clock-probe-host` file created in the script
  directory, so strict protected
  `core/tests/test-boot-clock.xsh::test_the_live_boot_clock_is_ahead_of_the_process_monotonic_origin`
  failed whenever both reads landed in the same millisecond) with real clocks
  matching the pinned reference `<REF>/xsh-ref/src/modules/time.rs`, keeping
  unimplemented members failing closed.

## Inputs

| Input | Pin / digest |
| --- | --- |
| Base `origin/main` | `f0ff3609fc8b867b24331cc6cbd5ee80b9a19299` |
| Merged `origin/main` before push | `8391ecde1c873b08a8a06b91fa9955a33019fe43` (merge commit `b0fd6cac994f204e571100140e1c625736ff3ade`) |
| Verified dev-store entry | identity `5e9418e7aad93f581ccfa2e62e9f1ac3c62b936e1dc39af84679fa0d7eeedb1c`, HIT |
| `stage4` compiler | entry above, sha256 `c3ee21e946aedfb12469d5bb210bc942593ff98e915c6a04df65faba6e66e348` |
| Sealed std-store manifest | sha256 `345972e6124c3c35dcfa9df5095890a7af920673349419a5362148a933efc83d` (copied to `<WT>/.work/chain/dev-std-store`) |
| Host | Darwin 27.3.0 arm64, macOS 27.3 (26C62), Apple clang 21.0.0 |
| Reference `xsh` | sha256 `8e73634a55cc904b7373f4cebe94939064c84646c6436ae6e8dfac010259352c` (`<REF>/xsh`) |
| Reference `xsht` | sha256 `8e283d2be24ab41e2c4bc2ed97039bfe984a869a0e83be0e69e8179a3eaecce7` (`<REF>/xsht`) |
| Candidate `xsh` (final) | sha256 `2d52c753ac5a10985236ab0c000455c741b07252f339a97462d41e81efeea6b3` |
| Candidate `xsht` (final) | sha256 `b6339ba2cd919025526228d506d302b3d988d69867177781ce7a6e16958aebbe` |

## Changes

Owned files:

- `apps/bxsh/src/evaluator.blood`
  - Removed both temp-file probes (`xa_wall_ms`, the `.xsh-clock-probe` and
    `.xsh-clock-probe-host` branches in `call_module_core` /
    `call_module_host`); clock reads no longer create, stat or remove any file.
  - `time.monotonic()` → `Result[Int, Error]`: process-origin elapsed
    nanoseconds from `std.perf.now_ns()` (no-need Blood intrinsic:
    `CLOCK_UPTIME_RAW` via `clock_gettime_nsec_np` on macOS, `CLOCK_MONOTONIC` on
    Linux), origin captured on the first `time.monotonic()` call per evaluator
    `Machine`; elapsed past `i64` max returns the reference's
    `monotonic clock exceeds the signed nanosecond range` error.
  - `time.boottime()` → `Result[Int, Error]`: absolute `std.perf.now_ns()`
    reading, overflow past `i64` max returns
    `boot clock exceeds the signed nanosecond range`.
  - `time.now()` → `Int`: wall epoch milliseconds computed from a wall offset
    captured at the program roots (`wall_ns - perf_now_ns`) plus the current
    `std.perf.now_ns()`; truncating division matches the reference's
    `duration.as_millis()` (checked-add overflow falls back to 0).
  - `Machine` carries `mono_origin_ns`/`mono_origin_set` and
    `wall_offset_ns`/`wall_set`; nested `test.expect`/`test.run_script` runs
    inherit the wall offset.
  - New entry points `eval_program_args_clock` and `eval_fn_entry_clock` take
    the root wall offset as plain data; existing `eval_program_args` /
    `eval_fn_entry` keep their signatures and leave the offset unset.
  - Seeded pure helpers `xa_clock_ns_from_u64`, `xa_monotonic_ns_from`,
    `xa_wall_ns_to_ms`, `xa_timespec_ns`, `xa_wall_offset_ns`.
- `apps/bxsh/tests/time_clocks_tests.blood` (new, 6 tests): seeded conversion /
  overflow controls (0, 7123456789, `i64` max, `i64` max + 1, `u64` max) and
  wall-ns→ms truncation; live wall/monotonic/boottime units and ordering
  (`boot > later >= stamp`, `boot2 >= boot`, wall near `std.time.wall_ns`);
  sleep advances monotonic by ≥10 ms; clock reads leave no
  `.xsh-clock-probe*` path; negative controls (`let x: Int = time.monotonic()`
  and `= time.boottime()` rejected with `check.type-mismatch`; `time.now()`
  accepted as `Int`; `time.clock_resolution()` fails closed
  `EVAL_UNSUPPORTED` with `unsupported module call time.clock_resolution`).
- `receipts/time-clocks/` (this receipt, probes, gate JSONs, logs).

Authorized capability/root edits outside the original own-file list (captain
decision "A, tight variant" in thread `bbec609f-5996-4ba0-8d79-6340db48d5c4`,
message `936f93ae-6dba-4e39-8b05-efc0d725b435`):

- `apps/bxsh/src/main.blood`: `run_file` and new `x10cli_run_clock` take
  `wall_offset_ns`/`wall_set` as plain data; `main` adds `std.sys.Clock` to
  `needs` and calls `x10cli_run_clock(raw_args, xa_wall_offset_ns(), true)`;
  `x10cli_run` keeps its 1-arg signature.
- `apps/bxsh/src/bxsht_runner.blood`: `xsht_test_wall`/`xsht_test_clock`,
  `bxsht_run_wall`/`bxsht_run_clock` thread the offset into
  `eval_fn_entry_clock`; `xsht_test`/`bxsht_run` signatures unchanged.
- `apps/bxsht/src/main.blood`: `main` adds `std.sys.Clock` to `needs` and calls
  `bxsh.bxsht_run_clock(bxsh.xa_wall_offset_ns())`.
- `apps/bxsh/package.blood`: `caps` adds `.Clock` (used only by the root
  `main`); `ffi: Ffi {}` unchanged.
- `apps/bxsht/package.blood`: `caps` and the `bxsh` dependency `caps` add
  `.Clock` (the existing `allow_ffi: true` dependency grant is unchanged).
- `apps/bxsh/tests/frontier_eval_tests.blood` (one minimal unowned-test grant):
  `frontier_eval_host_run_forms_and_process_modules` adds `std.sys.Clock.Live`
  to its `provide` block and calls
  `eval_program_args_clock(mut p, default_limits(), Vec.new(), xa_wall_offset_ns(), true)`
  so its existing `assert time.now() > 1000000000` keeps a real wall clock.

`apps/bxsh/src/checker.blood` and `apps/bxsh/src/x12a_std.blood` were **not**
modified: their `time` return types already matched the reference (`now` Int;
`monotonic`/`boottime` `Result[Int, Error]`; `sleep`
`Result[Unit, Error]`) and needed no change.

## Reference vs candidate probes (`<REF>/xsh` vs `<WT>/.work/chain/out/xsh`)

Full outputs: [`probes.txt`](probes.txt).

| Probe | Reference | Candidate |
| --- | --- | --- |
| `time.now()` | wall epoch ms, e.g. `1798259724287` | wall epoch ms, e.g. `1798259724402` (same millisecond scale, within a few ms) |
| `time.monotonic()?` | process-origin ns, small (`42` on first read) | process-origin ns, small (`0` on first read) |
| `time.boottime()?` | absolute host-clock ns, e.g. `125906440620000` | absolute host-clock ns, e.g. `125914377040208` |
| ordering | `boot_gt_mono=true`, `mono_ge=true`, `boot_ge=true` | `boot_gt_mono=true`, `mono_ge=true`, `boot_ge=true` |
| `time.sleep(time.millis(20))` | advances monotonic ≥10 ms: `true` | advances monotonic ≥10 ms: `true` |
| duration constructors | `1500ms 2s 0h 0h` (nominal `Duration`) | `1500 2000 -5 -1000` (plain `Int` ms; pre-existing gap) |
| `time.clock_resolution()` | `1000` (ns) | `bxsh.unsupported: unsupported module call time.clock_resolution`, exit 4 (fails closed) |
| negative type control | `let x: Int = time.monotonic()` → `check.type-mismatch`, expected Int, found `Result[Int, Error]`, exit 2 | identical diagnostic/exit 2 |
| `reveal_type` via `xsht check` | `now: Int`; `monotonic`/`boottime`/`clock_resolution`: `Result[Int, Error]`; `sleep`: `Result[Unit, Error]`; `millis`/`seconds`: `Duration` | `reveal_type` is not implemented in candidate checker (`check.unresolved-call`), existing gap; runtime/checker signatures of the implemented members match the reference as shown by the negative and live probes |

## Gates (all on merged base `8391ecde` via merge commit `b0fd6cac`)

Commands run from `<WT>` with the shared cache env
(`XDG_CACHE_HOME`/`TRANSFUSION_CACHE=<MAIN>/.work/cache`,
`HOME=$PWD/.work/home`, `TMPDIR=$PWD/.work/tmp`, `BLOOD_COLOR=never`,
`BLOOD_STD_STORE=$PWD/.work/chain/dev-std-store`, `BLOOD_OBJ_CACHE=0`):

```sh
sh bootstrap/buildlib-tasks build.xsh run apps/build
ENTRY=$(awk '$1 == "dev-store" && $2 == "HIT" { print $3 }' .work/chain/logs/dev-apps-build.log | tail -n 1)
(cd .work/chain/apps-ws && env BLOOD_STD_STORE="$PWD/.work/chain/dev-std-store" BLOOD_OBJ_CACHE=0 \
  "$ENTRY/stage4" --db "$PWD/.work/chain/db-libs-check" --json check)
(cd .work/chain/apps-ws && env BLOOD_STD_STORE="$PWD/.work/chain/dev-std-store" BLOOD_OBJ_CACHE=0 \
  "$ENTRY/stage4" --db "$PWD/.work/chain/db-libs-check" --json test bxsh)
```

- Build: `dev-store HIT 5e9418e7aad93f581ccfa2e62e9f1ac3c62b936e1dc39af84679fa0d7eeedb1c`,
  `dev-apps-build: ok`, 36 s total (9 s `bxsh`, 11 s `xsht`; log
  `.work/chain/logs/dev-apps-build.log`).
- `stage4 --json check`: `ok: true`, 0 diagnostics
  ([`check.json`](check.json)).
- `stage4 --json test bxsh` uncached: `ok: true`, 147 passed / 0 failed /
  0 skipped / 0 refused (99 before this lane + 13 `frontier_mismatch_tests`
  (#54) + 7 `frontier_lower_b_tests` (#57) + 22 parser/typing/ident tests
  (#56/#58) + 6 new `time_clocks_tests`; [`test-bxsh.json`](test-bxsh.json)).
- S1 oracle: `pass: true`, 7 cases, `match` 7
  ([`verify-s1.json`](verify-s1.json)).
- x12a: `pass: true`, 2 cases, `match` 2
  ([`verify-x12a.json`](verify-x12a.json)).
- x10cli argv: `pass: true`, 12 cases, `match` 12
  ([`verify-argv.json`](verify-argv.json)). On the busy shared host, S1 and argv
  each hit one transient `invalid-reference`/runner setup error on one case in
  a first invocation and matched 7/7 and 12/12 cleanly on retry; x12a matched
  2/2 on the first run.

Protected strict-v1 baseline (340 ids in 100 files):

- Exact-id flake check from a case dir symlinking `<MAIN>/.work/xsh-ref` entries
  (`PATH=<WT>/.work/chain/out:…`, `XSH_PREPARED_CACHE=off`, 10 runs):
  **10/10 pass** ([`boot-clock-exact-10.txt`](boot-clock-exact-10.txt)).
- Scoped strict-340 sweeps on the 100 sorted baseline files
  (`python3 scripts/frontier.py run --candidate .work/chain/out/xsht
  --candidate-xsh .work/chain/out/xsh --source <MAIN>/.work/xsh-ref
  --reference-dir apps/bxsh/compat/reference/native
  --baseline apps/bxsh/compat/frontier/baseline.json --jobs 8 --timeout 10
  --memory-mb 512 --file <each of 100 files>`), run twice:
  - run 1: `count 340, matched 340, regressed [], problems []`; in-filter
    1024 reference tests: 382 matched (`passed` 382), 0 refused, 642 differ,
    elapsed 12.0 s ([`protected-summary-1.json`](protected-summary-1.json)).
  - run 2: `count 340, matched 340, regressed [], problems []`; 382 matched,
    0 refused, 642 differ, elapsed 11.6 s
    ([`protected-summary-2.json`](protected-summary-2.json)).
- Full strict sweep without `--baseline` (all reference native tests, 1,235
  files / 17,829 tests, `--jobs 8`, 201.3 s):
  `counts: matched 687, refused 14350, differ 2792, reference 17829,
  unmatched 17142, problems []`; all 687 matches are `passed` (0 failed).
  First causes: `refused/lower.unsupported` 9235, `outcome/passed-to-failed` 2740, `refused/check.type-mismatch` 2314, `refused/check.unknown-method` 1427, `match` 687, `refused/check.display-conversion` 595, `refused/check.unknown-field` 350, `refused/check.unresolved-call` 145, `refused/check.unresolved-name` 92, `refused/check.slice-type` 69, `outcome/skipped-to-failed` 46, `refused/check.unknown-type` 46, `refused/check.effect-violation` 26, `refused/check.try-success-type` 16, `refused/check.named-arg` 14, `refused/check.wait-target` 13, `refused/check.unknown-variant` 6, `error/memory-limit` 5, `refused/check.bare-print-ident` 2, `signaled/signal-11` 1
  ([`full-summary.json`](full-summary.json)).

## Gaps / unsupported / deferred

- `time.boottime()` uses `std.perf.now_ns()`: macOS `CLOCK_UPTIME_RAW`
  (pauses while the system is asleep), whereas the pinned reference uses
  `clock_gettime(CLOCK_MONOTONIC)` on macOS (sleep-inclusive) and
  `CLOCK_BOOTTIME` on Linux. While the host is awake both are the host uptime
  clock in nanoseconds; Linux is unqualified in this campaign.
- `time.monotonic()` origin is per evaluator `Machine` (captured on the first
  `time.monotonic()` call of each script/nested run), not the reference's
  process-wide `OnceLock<Instant>`; the first read is `0` (reference ~tens of
  ns), and a nested `test.expect`/`test.run_script` run restarts near zero.
- `time.now()` is sampled once at the program root as
  `wall_ns - perf_now_ns` and advanced from `std.perf.now_ns()`, not a fresh
  `SystemTime::now()` per call: it tracks the monotonic clock (so system clock
  steps are not picked up mid-run), and long system sleep on macOS is not
  reflected in the elapsed portion. Scripts run through the `xsh`/`xsht`
  binaries get the root offset; direct evaluator calls in tests without a clock
  grant (`eval_program`/`eval_program_args`/`eval_fn_entry`) leave `wall_set`
  false and `time.now()` returns 0.
- `time.clock_resolution()` is not implemented (fails closed with
  `bxsh.unsupported: unsupported module call time.clock_resolution`, exit 4).
- `time.millis`/`time.seconds` stay plain `Int` milliseconds (reference returns
  nominal `Duration` values that display as `1500ms`, `2s`); `time.sleep`
  keeps spawning `/bin/sleep` with a decimal-seconds argument (observable sleep
  duration and monotonic advance match; a real std sleep would need `Clock`
  capability propagation or a host extern).
- `reveal_type` is not implemented in the candidate checker, so the
  `xsht check` reveal-type probe fails with `check.unresolved-call` (existing
  gap, not introduced here).
- Linux/musl deferred and unqualified; no cross-build or Linux qualification is
  claimed.
