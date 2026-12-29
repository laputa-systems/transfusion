# Lane cp-nanotime-flake — `test_cp_preserve_mode_and_nanosecond_times` is host EndpointSecurity scan noise, not bxsh

## Result

The flake is **not a bxsh defect** and cannot be removed in candidate code without
diverging from the reference algorithm or deliberately corrupting `fs.set_times`:
the host has active EndpointSecurity extensions (CrowdStrike Falcon 8.12 and
Kandji ESF 5.2.19, see `host-extensions.txt`) that asynchronously read a file
shortly after it is created/written by an ad-hoc developer binary. That read
updates the file's **atime** to the wall-clock scan time (mtime and ctime are
unchanged). The reference Rust `xsh` binary flakes on the exact same test and
host: **25 failed / 5 passed in 30 solo runs**, and the candidate Blood binary
measured **29 failed / 1 passed** in one 30-run batch and **25 failed / 5 passed**
in a second 30-run batch (`solo30-candidate.txt` / `solo30b-candidate.txt`):
both binaries have the same host-dependent pass rate, ~17% pass / ~83% fail
under current scanner load (candidate early batch 1/30). Candidate and reference
already implement the same algorithm (same frozen `core/cp.xsh`, same
`utimensat` request, same pre-read metadata capture).

No `apps/bxsh` source change is included. This branch adds only this receipt and
its evidence files (`solo30-candidate.txt`, `solo30b-candidate.txt`,
`solo30-reference.txt`,
`solo10-candidate.txt`, `sibling-flake.txt`, `control-c.txt`,
`control-python.txt`, `host-extensions.txt`, `probe-controls.txt`,
`targeted-frontier-{a,b}.{run.json,tsv}`).

## Root cause

Test body (`core/tests/test-cp.xsh:19`):

```xsh
source.write("contents", mode: 0o751)
fs.set_times(source, atime_ns: 1400000000123456789, mtime_ns: 1500000000987654321)
run.text ${ctx.xsh_bin} fp"{ctx.core_dir}/cp.xsh" -- -p $source $dest
let meta = fs.stat(dest)?
assert meta.mode.bit_and(0o7777) == 0o751
assert meta.atime_ns == 1400000000123456789
assert meta.mtime_ns == 1500000000987654321
```

`fs.set_times(source, T1, T2)` sets the exact values (verified immediately:
`post=1400000000123456789`, `mtime=1500000000987654321`, `set_times` returns
Ok). `cp.xsh` captures `source_meta` before reading the source and re-applies
`source_meta.atime_ns/mtime_ns` to the destination, so on a quiet host the
assertions pass. On this host, the endpoint sensor reads the newly created file
after the test's `set_times` and before `cp` stats/copies it (or reads the
destination before the test stats it), so the observed atime becomes the scan
wall-clock time (a value around `1798505…e18` ns, i.e. 2026-12-28) and the
assertion fails. Which side wins is pure host timing.

Probe evidence (candidate `xsht`, instrumented copies under disposable `.work/tmp`):

- `fs.stat` alone on pre-created files with T1: 0/500 changed.
- In-process loop `Path.write` → `fs.set_times(T1,T2)` → `fs.stat`: immediate
  stat saw T1 in 199/200 iterations, but later stats in the same run showed
  atime replaced by a wall-clock value in 184/200 (`post=T1`, `late=1798505…`).
  The same loop under reference `xsh`: 2/500 iterations bad (498 preserved T1),
  so reference `set_times` is equally correct and equally racy here.
- Instrumented 5-run `cp.xsh` probe: `copy_start`/`meta` atime was already the
  wall-clock scan time before `copy_file` in 4/5 runs (`meta_at=1798505…`,
  `meta_mt=1500000000987654321`), with `set_times_ok=1` and
  `target_after_at=1798505…`; the one passing run had `meta_at=T1` and
  `target_after_at=T1`.
- Instrumented test with before/after stats: `src_before=1400000000123456789`
  always, `src_after=<wall clock>`, and `dest=<same wall clock>` in the failing
  runs (`dest=T1` only in the rare passing runs).

Independent controls (not using xsh at all):

- A freshly compiled (`cc`, ad-hoc signed) C program doing
  `open(O_WRONLY|O_CREAT|O_TRUNC)` → `write` → `fchmod(0751)` → `close` →
  `utimensat(T1,T2)` → `stat` → `usleep(50–200ms)` → `stat` observed the atime
  replaced by a later wall-clock value in **every** run (3/3 and repeats;
  e.g. `post=1400000000123456789`, `t50=1798505594653479594`), mtime and ctime
  unchanged (ctime stays the utimensat timestamp).
- `/usr/bin/python3` (Apple-signed) doing the identical syscall sequence via
  `os.open`/`os.fchmod`/`os.utime`/`ctypes.utimensat` + `os.stat`:
  **0/1050 changed** (two loops of 50 and 1000) and 0/300 changed after a
  0.5 s wait.
- `systemextensionsctl list` (`host-extensions.txt`): Endpoint Security section
  lists `com.crowdstrike.falcon.Agent (8.12/215.05)` and
  `io.kandji.KandjiAgent.ESF-Extension (5.2.19/5412)`, both `[activated enabled]`.
  The reader identity is inferred from the signature-dependent behavior (C and
  both dev xsh binaries affected, Apple-signed python3 unaffected) plus these
  active on-access sensors; no sensor log was captured.

## Code path inspected (no defect found)

- `apps/bxsh/src/evaluator.blood` `fs.stat` (line 10555) → `xa_read_stat`
  (`std.os.stat_bytes`/`lstat`) → `xa_make_filestat` (line ~6001):
  `atime_ns = at.sec * 1_000_000_000 + at.nsec`, full i64 precision.
- `apps/bxsh/src/evaluator.blood` `fs.set_times` (line ~10566) →
  `xa_file_time_of` (line ~5969) → `std.sys.Fs.set_times{,_nofollow}` →
  `std.os.utimens` → `utimensat`; `std.sys.file_time_to_timespec`
  (`upstream/blood/std/sys/fs.blood` ~429) computes floor-divmod seconds/nsec
  and passes both explicit timestamps in one `utimensat` call.
- Candidate `cp.xsh` is the frozen target script (`<MAIN>/.work/xsh-ref/core/cp.xsh`):
  `copy_node` captures `source_stat` before `fs.copy_file`, and `preserve`
  re-applies `source_meta.atime_ns/mtime_ns` to the destination.
- No stat cache exists; probes show the requested T1 value survives when no
  external read lands in the window, and fails exactly with the scanner's
  wall-clock value when one does.

## Reference comparison and detail matching

Reference (`/Users/josh/repos/laputa-systems/transfusion/.work/ref/xsht`, Rust
XSH, 48,232,880 B) on the same test, same env, 30 solo runs:
`25 failed / 5 passed` (passes at runs 3, 6, 28, 29, 30); failing `left` values
are scan wall-clock ns (e.g. `1798505709959245586`), never T1
(`solo30-reference.txt`).

Candidate (`./.work/chain/out/xsht`, Blood, 5,456,881 B), 30 solo runs:
`29 failed / 1 passed` (pass at run 9); failing `left` spans
`1798504961929091040`–`1798504963749289061` (`solo30-candidate.txt`).

The frozen reference receipt for this row
(`apps/bxsh/compat/reference/native/core__tests.jsonl`) records:

```
AssertionError.Failed: assertion failed: meta.atime_ns == 1400000000123456789
left: 1798022502323502449
right: 1400000000123456789
```

`strict-v2` compares the candidate's first-line result detail against that full
normalized detail. The recorded `left: 1798022502323502449` is a wall-clock
value from the reference recording run; in frontier run 35 (a), 0 of 177
failed reference rows containing `left:`/`right:` matched the candidate. This
row is therefore structurally classification-only and never protectable,
regardless of candidate outcome.

## Why no candidate code change

- Forcing a deterministic failure would require making `fs.set_times` (or
  `cp -p` preservation) drop or overwrite explicit atime values — an
  intentional semantic regression that diverges from the reference API and
  games a host observer; it would also risk protected mtime/mode rows.
- Forcing a deterministic pass would require a settle/retry wait in
  `fs.set_times` until the endpoint scan lands (tens of ms, unbounded), which
  changes latency semantics, still races a post-return scan on the destination,
  and diverges from the reference algorithm.
- Literal detail matching against the frozen reference receipt is impossible
  because the stored detail embeds the recorder's wall-clock `left` value.

Same-class sibling: `core/tests/test-cp.xsh::test_cp_preserves_timestamps_captured_before_source_reads`
(copies a dir/file with `-p -R` and asserts exact atime on both) is flakier:
candidate solo 15 runs = 13 failed / 2 passed (passes clustered in the first
5-run batch, failing `left` 1798506133623201071, 1798506134002731231,
1798506134120396057); reference solo 10 runs = 8 failed / 2 passed. The
pass-rate variance follows host scanner load. It is also classification-only
(`failure-class-only`) in the current baseline. Note: in diag run c
(`receipts/frontier/diag-runs-35-36/run-c`) this sibling row was
`failed -> passed` and `differ outcome/failed-to-passed` while a/b had it as a
failed classification-only row, so it is a second live host-scanner flake
(the diag README's "everything else identical across a, b, c" misses it).

## Recommendation

Treat this row (and likely `test_cp_preserves_timestamps_captured_before_source_reads`,
which asserts the same atime preservation) as host-scanner-induced
classification-only failures:

1. Exclude sensor-affected host-filesystem rows from the pair's
   classification-only agreement check, or mark them host-blocked in the
   reference receipts/judge so a candidate failure is classified stably; or
2. Re-record the reference receipts on a host without an on-access endpoint
   scanner, where both reference and candidate pass the atime assertions.

Retry is a poor stopgap: observed candidate solo pass rates vary with scanner
activity (1/30, 1/10, then 5/30 for this row, and 2/15 for the sibling row), so
a pair can disagree on either row unpredictably.

## Verification on this branch (built identity `23bbda29…`, from `origin/main` `1ea05535`)

- Build: `store HIT` identity `23bbda29cabbb774133e1eae8dc5eb7200ef6efbce6c4a430de88f5794247ca0`;
  binaries `xsh 61eea092…` 4,828,160 B / `xsht 9a1e0e34…` 5,456,881 B (same
  artifacts as pair 35–36).
- `check`: `ok: true`, `diagnostics: []`.
- `test bxsh`: `ok: true`, 417 passed, 0 failed, 0 skipped, 0 refused.
- Oracles: s1 7/7 match, x12a 2/2 match, argv 12/12 match, `problems: []`.
- Targeted frontier `core/tests/test-cp.xsh` twice
  (`--baseline apps/bxsh/compat/frontier/baseline.json --jobs 1 --timeout 300 --memory-mb 8192`):
  - run a (`targeted-frontier-a.{run.json,tsv}`, 312.0 s): 62 tests, 53
    matched, 9 differ, 1 timeout excluded; `problems: []`; protected in-scope
    18/18 matched, `regressed: []`; target row `failed -> failed`, `differ
    failure-class-only`, detail `AssertionError.Failed: assertion failed:
    meta.atime_ns == 1400000000123456789`; sibling row `failed -> passed`
    (`differ outcome/failed-to-passed`); `test_cp_attributes_only_retains_
    contents_and_special_type` timed out (`watchdog expired`).
  - run b (`targeted-frontier-b.{run.json,tsv}`, 306.6 s): same counts
    (62 / 53 matched / 9 differ / 1 timeout), `problems: []`, protected
    in-scope 18/18 matched, `regressed: []`; target row `failed -> failed`,
    `differ failure-class-only`, same detail as run a; sibling row
    `failed -> failed`, `differ failure-class-only` (it flipped vs run a).
- Single test 10× solo: 9 failed / 1 passed (pass at run 10; failing `left` values 1798506057455439880–1798506058024997601; `solo10-candidate.txt`). This is the residual host race, not a bxsh defect; candidate is not deterministic for this row.

## Exact commands

Build (from worktree, with `<MAIN>` = `/Users/josh/repos/laputa-systems/transfusion`):

```sh
mkdir -p .work/home .work/tmp
env HOME="$PWD/.work/home" TMPDIR="$PWD/.work/tmp" XDG_CACHE_HOME=<MAIN>/.work/cache \
  TRANSFUSION_CACHE=<MAIN>/.work/cache TRANSFUSION_TMP="$PWD/.work/tmp" \
  TRANSFUSION_DEV_STORE=<MAIN>/.work/cache/devbuild BLOOD_COLOR=never \
  SDKROOT=/Applications/Xcode.app/Contents/Developer/Platforms/MacOSX.platform/Developer/SDKs/MacOSX.sdk \
  sh bootstrap/buildlib-tasks build.xsh run apps/build
```

Check, bxsh tests and oracles (from the worktree, `<ENTRY>` = the
`23bbda29…` store entry):

```sh
ENTRY=<MAIN>/.work/cache/devbuild/entries/23bbda29cabbb774133e1eae8dc5eb7200ef6efbce6c4a430de88f5794247ca0
mkdir -p "$PWD/.work/chain/tmp"
(cd .work/chain/apps-ws && env BLOOD_STD_STORE="$PWD/../dev-std-store" BLOOD_OBJ_CACHE=0 \
  BLOOD_NO_VERDICT_CACHE=1 BLOOD_COLOR=never HOME="$PWD/../home" TMPDIR="$PWD/../tmp" \
  "$ENTRY/stage4" --db "$PWD/../db-cpnan-check" --json check)
(cd .work/chain/apps-ws && env BLOOD_STD_STORE="$PWD/../dev-std-store" BLOOD_OBJ_CACHE=0 \
  BLOOD_NO_VERDICT_CACHE=1 BLOOD_COLOR=never HOME="$PWD/../home" TMPDIR="$PWD/../tmp" \
  "$ENTRY/stage4" --db "$PWD/../db-cpnan-test" --json test bxsh)
# oracles, from <MAIN>:
python3 scripts/oracle.py verify --reference-dir <MAIN>/.work/ref --candidate-dir <WT>/.work/chain/out \
  --selection apps/bxsh/parity/selection.tsv --reference-record apps/bxsh/compat/reference/reference-set.json \
  --build-record receipts/oracle/build/reference-build.json --receipt-dir <WT>/.work/tmp/ov-s1 \
  --path-receipts-dir <WT>/.work/tmp/ov-s1/path --out <WT>/.work/tmp/ov-s1.json --sanitize-receipts
# x12a: --selection apps/bxsh/parity/x12a-selection.tsv --reference-record receipts/TRF-23/reference-set.json
# argv: --selection apps/bxsh/parity/x10cli-argv-selection.tsv --reference-record receipts/TRF-39/argv-reference-set.json
```

Solo reproduction (candidate; substitute `<MAIN>/.work/ref` for reference):

```sh
WT=$PWD
tmp=$WT/.work/tmp/solo
mkdir -p $tmp/case $tmp/home $tmp/tmp
for e in <MAIN>/.work/xsh-ref/*; do n=$(basename $e); [ "$n" = .work ] && continue; ln -s $e $tmp/case/$n; done
mkdir -p $tmp/case/.work
for i in $(seq 1 30); do
  (cd $tmp/case && env PATH="$WT/.work/chain/out:/usr/bin:/bin:/usr/sbin:/sbin" \
     HOME=$tmp/home TMPDIR=$tmp/tmp LANG=C.UTF-8 LC_ALL=C.UTF-8 XSH_PREPARED_CACHE=off \
     $WT/.work/chain/out/xsht test --exact-id core/tests/test-cp.xsh::test_cp_preserve_mode_and_nanosecond_times)
done
```

Targeted frontier (per run, output dirs `.work/tmp/cp-target-a`, `.work/tmp/cp-target-b`):

```sh
env HOME="$PWD/.work/home" TMPDIR="$PWD/.work/tmp" BLOOD_COLOR=never \
  python3 <MAIN>/scripts/frontier.py run \
  --candidate "$PWD/.work/chain/out/xsht" --candidate-xsh "$PWD/.work/chain/out/xsh" \
  --source <MAIN>/.work/xsh-ref --baseline <MAIN>/apps/bxsh/compat/frontier/baseline.json \
  --file core/tests/test-cp.xsh --jobs 1 --timeout 300 --memory-mb 8192 \
  --out-dir "$PWD/.work/tmp/cp-target-a"
```

## Gaps

- Each targeted `--file core/tests/test-cp.xsh` run spends ~300 s (the
  `--timeout 300` watchdog) on the pre-existing, non-protected
  `core/tests/test-cp.xsh::test_cp_attributes_only_retains_contents_and_special_type`
  timeout: candidate `fs.xattr_list` shells out to `/usr/bin/xattr -s <fifo>`,
  whose `open` blocks on the FIFO. That row timed out in runs a/b/c as well and
  is unrelated to this lane.
- Candidate is not deterministic for this row: solo pass rates 1/30, 5/30 and
  1/10 across three batches (7 passes / 70 runs; residual host race). Fixing that requires a campaign-level disposition (judge/receipts
  or a scanner-free recording host), outside this lane's allowed files.
- The reference itself is flaky on this host (5/30 pass), so “reference
  reliably fails” in the brief does not hold; the reference receipt's stored
  detail cannot be matched byte-for-byte by any candidate.
