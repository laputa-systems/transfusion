# Frontier lane: `outcome/skipped-to-failed` host-prerequisite skip parity

Scope: macOS arm64 (`Darwin 27.3.0 arm64`) only. This is compatibility-frontier
work, not platform qualification; no Linux/musl/ELF qualification is claimed.
Production XSH and the frozen reference source `<MAIN>/.work/xsh-ref` were not
modified. Pins, locks, provenance, scripts, compatibility baselines and other
lanes' files were not modified. Paths are sanitized: `<WT>` is the lane
worktree, `<MAIN>` the main checkout, `<CACHE>` the shared cache.

## Inputs

| Input | Value |
| --- | --- |
| Base main | `84c2208b`; lane fast-forward merged `origin/main` `6ec4f038` before final build (no conflicts; unrelated fleet-audit files) |
| Host | `Darwin 27.3.0 arm64` |
| Compiler dev-store identity | `5e9418e7aad93f581ccfa2e62e9f1ac3c62b936e1dc39af84679fa0d7eeedb1c` (`HIT`, entry `<CACHE>/devbuild/entries/5e9418e7...`) |
| Sealed stage4 | SHA-256 `c3ee21e946aedfb12469d5bb210bc942593ff98e915c6a04df65faba6e66e348` |
| Sealed std-store sysroot.k2 | SHA-256 `76653b87d6afc0ea716b385377d17257d6b012ccf1c10673d25b5f5ae229786a` |
| Expected std-store manifest | SHA-256 `345972e6124c3c35dcfa9df5095890a7af920673349419a5362148a933efc83d` |
| Base binary snapshot (before) | `xsh` SHA-256 `821ec04c3ed1b429ac9039c2a846edc0ab567ebb9d243290d413be77820d87ee` (2,757,248 B), `xsht` SHA-256 `c5592500d8a8ef70ab196d1772922985a135334521cd0cae53ef7d1853bf2a87` (3,237,217 B) |
| Final binaries (after) | `xsh` SHA-256 `a5947bf96a35df5af555b11217879bf51b3da7ddcdfa4380465f357bc24ea49e` (2,773,776 B), `xsht` SHA-256 `e9755aa54c9a37a45fec71bc90dabf6ec55ef25f93585b5e482054b5f38a04c6` (3,237,217 B) |

## Root-cause classification of the 729 `outcome/skipped-to-failed` rows

Source: `<MAIN>/.work/frontier/main-84c-run-b/frontier.tsv` (17,829 rows, 729
rows with `first_cause = outcome/skipped-to-failed`, all candidate `failed`,
`candidate_reason_kind = test_failure`). The 729 span 199 files
(`core/tests` 569, `tests/xsh` 141, `dev/tests` 16, `showcase/tests` 3).

| Class | Rows | Evidence |
| --- | --- | --- |
| `test.skip` outcome not propagated (candidate failure detail is the reference `test.skip` message) | 697 | e.g. `the host has no /dev/full device` 51, `utmp record decoding is only available on Linux` 28, `syslogd needs Linux kernel sender credentials` 24, `requires Linux` 23, `the kernel refuses unprivileged user namespaces` 22, `cross-filesystem fixture requires /dev/shm` 21, `linux.privileges requires Linux` 18; top files `core/tests/test-mountpoint.xsh` 25, `core/tests/test-syslog-service.xsh` 24, `core/tests/test-uu-mv-1.xsh` 22, `core/tests/test-iw.xsh` 19, `tests/xsh/stdlib/linux_capabilities.xsh` 18, `tests/xsh/stdlib/linux_storage.xsh` 18 |
| Missing runtime/lowering primitive before the skip condition | 18 | `test-ethtool.xsh` 9 rows fail inside a nested helper with `err[lower.unsupported]: unsupported construct NK_CALL: standard module call is not lowered`; `fs.statvfs`, `process.signals` (2), `fs.xattr_set`, `fs.path_limits` (2), `fs` method `copy`, nested `tee`/`head` unsupported calls (3) |
| Checker refusal inside a helper before the skip | 3 | `core/tests/test-dd.xsh` `check.type-mismatch`, `core/tests/test-gnu-cat.xsh` `check.unresolved-name`, `core/tests/test-traceroute.xsh` `check.type-mismatch` |
| Host behavior assertion before the reference skip path | 10 | `test-chrt`, `test-cpio`, `test-env`, `test-printf`, `test-prlimit`, `test-sync`, `test-taskset`, `test-tee`, `test-uptime`, `test-who` fail an assertion / host tool status check before reaching their skip guard |
| Unrelated pre-existing runtime failure (`missing field`) | 1 | `core/tests/test-mkdir.xsh::test_mkdir_parent_inherits_setgid` (`missing field`) |

The fix targets the general rule for the 697-row class: reference tests mark
`skipped` when their body propagates `test.skip(...)` (directly, via `return`,
tail position, branch, or helper proc), while candidate tests previously turned
the propagated error into a failure, dropped it, or falsely passed it.

## Reference semantics and probes

Reference implementation evidence in `<MAIN>/.work/xsh-ref`:

- `crates/xsht/src/xsht/test.rs:2567` `classify_native_test_result`: returns
  `Skipped(message)` for a test result `Err` whose error kind is `test-skip`;
  other `Err` values are `Failed("{kind}: {message}")`; non-`Result[Unit]`
  returns fail.
- `src/runtime/eval/lowered_run.rs:7533` `RuntimeOp::TestSkip`: returns
  `Err` kind `test-skip`, default message `test skipped`.
- `src/syntax/arena.rs:3437` `push_test_declaration`: test declarations return
  `Result[Unit, Error]`.
- `crates/xsh-registry/src/signature/docs.rs:218,1783`: a test whose body
  propagates an `Err` of kind `test-skip` is reported as skipped.
- `crates/xsh-registry/src/errors.rs:395`: `CodecError` fields and variants;
  `tests/xsh/stdlib/json.xsh:572` requires `CodecError.Encoding` with
  `format`/`input_path`/`offset` and `CodecError.Syntax` with `input_path` on
  invalid `json.read` inputs.

Direct probes against pinned reference `<MAIN>/.work/ref/xsht` and candidate:

| Probe test body | Reference | Candidate before | Candidate after |
| --- | --- | --- | --- |
| `test.skip("..."); return` | `skipped: ...` | `FAILED` (`...`) | `skipped: ...` |
| `let _ = test.skip("...")?` | `skipped: ...` | `FAILED` (`...`) | `skipped: ...` |
| `return test.skip("...")` | `skipped: ...` | `ok` (skip dropped) | `skipped: ...` |
| tail `test.skip("...")` | `skipped: ...` | `FAILED` (`...`) | `skipped: ...` |
| `if true { test.skip("...") }` / branch with `return` | `skipped: ...` | `FAILED` | `skipped: ...` |
| helper `test.skip` then caller `?` or tail | `skipped: ...` | `FAILED` | `skipped: ...` |
| `let _ = test.skip("ignored"); assert true` | `ok` | `ok` | `ok` |
| helper returning skip whose `Result` is discarded | `ok` | `ok` | `ok` |
| `assert false, "real failure"` | `FAILED` `AssertionError.Failed: assertion failed: false: real failure` | `FAILED` | `FAILED` same class |
| `test.fail("explicit")?` | `FAILED` `AssertionError.Failed: explicit` | `FAILED` | `FAILED` `AssertionError.Failed: explicit` |

The reference was run only for these observation probes in disposable scratch
directories; no reference source was modified.

## Changes

- `apps/bxsh/src/checker.blood`: test declarations are registered with return
  type `Result[Unit, Error]` (reference behavior) instead of `Any`, so Result
  expression statements/tails in tests lower to real propagation (`?`) rather
  than a trap or ignored value. A discardable `test.expect(...)?` tail is
  accepted as a statement (no type mismatch); a non-Result non-Unit tail is
  rejected with reference wording `expected Unit, found ...`.
- `apps/bxsh/src/lower.blood`: a test body's non-Result tail value is discarded
  to Unit before return, while a Result tail still propagates Err (so
  `test.skip` in tail position skips and `test.expect(...)?` tail passes).
- `apps/bxsh/src/evaluator.blood`:
  - `EVAL_SKIP = 5u8` outcome status.
  - `test.skip` default message `test skipped`; `test.fail` default message
    `test failed` (matching reference error messages).
  - `XaTestErrorInfo`/`xa_test_error_info` extracts an error variant's kind and
    message; `XaTestErrorClass` is a typed enum (`Skipped`/`Failed`) classified
    with `std.text.cmp` and `Ordering`, no free-form string comparison decision.
  - `eval_fn_entry_clock` converts a propagated `Err` of class `Skipped` to
    `EVAL_SKIP` with exit 2 and its message; other `Err` values to `EVAL_TRAP`
    exit 3 with `"{kind}: {message}"`; non-`Unit` success or non-`Result` return
    fails with the reference diagnostic wording.
  - `json.read` reports nominal `CodecError.Encoding`/`CodecError.Syntax`
    variants with the declared fields (`format`, `input_path`, `line`, `column`,
    `offset`, `value_path`) instead of generic `json.read failed`, so the previously masked protected `json.xsh` test
    asserts real reference behavior after test-body failure propagation.
- `apps/bxsh/src/bxsht_runner.blood` (small surgical change outside the listed
  `evaluator/checker/x12a_std/value` src paths, required for the skipped
  outcome): counts skipped tests, prints `ID ... skipped[: message]`, includes
  `N skipped` in the summary, reports `INCOMPLETE.` and exits 2 when exact-id
  selection contains a skip, `FAILED.`/1 on failures, `ok.`/0 otherwise.
  Filter-selection skips exit 0, matching reference help text.
- `apps/bxsh/tests/skip_parity_tests.blood`: 4 tests covering skip propagation
  forms and exact messages (8 cases), discarded skip/pass negative controls,
  real failures staying failures (`assert`, `test.fail`, `test.ok`, helper
  `test.fail`), and runner output/exit for exact-id skip, failed test, filter
  skip.
- No changes to `x12a_std.blood`, `value.blood`, `ir.blood`, pins, locks,
  scripts, roadmap or TODO.

## Measurement on the 729 rows

Re-ran the 729 selected IDs with the final binaries through the strict-v2
runner capture/judge (`scripts/frontier.py` `invoke_candidate` /
`parse_candidate` / `judge`, 4 jobs, 10 s watchdog, 512 MB cap, reference
receipts `apps/bxsh/compat/reference/native`; 175.4 s):

| Result | Rows |
| --- | --- |
| Matched skipped (`candidate_outcome = skipped`, `first_cause = match`) | **697** |
| Still `outcome/skipped-to-failed` | 32 (the non-propagation classes above: 18 primitive/lower, 3 checker-in-helper, 10 behavior assertion, 1 missing field) |

## Gates (final binaries)

All commands run from `<WT>` with `XDG_CACHE_HOME=<CACHE>`,
`TRANSFUSION_CACHE=<CACHE>`, `HOME=<WT>/.work/home`, `TMPDIR=<WT>/.work/tmp`,
`BLOOD_COLOR=never`, and no overlapping dev-apps-build.

| Gate | Command | Result |
| --- | --- | --- |
| Build | `sh bootstrap/buildlib-tasks build.xsh run apps/build` | rc 0; `dev-store HIT 5e9418e7...`; `bxsh.main` and `bxsht.main` `ok:true` 0 diagnostics; final hashes above; 73 s |
| stage4 check | `cd .work/chain/apps-ws && env BLOOD_STD_STORE=<WT>/.work/chain/dev-std-store BLOOD_OBJ_CACHE=0 <ENTRY>/stage4 --db <WT>/.work/chain/db-sp-f4-check --json check` | rc 0, `ok: true`, 0 diagnostics |
| stage4 test bxsh (uncached fresh DB) | same with `BLOOD_NO_VERDICT_CACHE=1 ... --db <WT>/.work/chain/db-sp-f4-test --json test bxsh` | rc 0, `ok: true`, picked 244, executed 244, cached 0, passed **244**, failed 0, skipped 0, refused 0 (240 base + 4 new) |
| S1 oracle | `python3 scripts/oracle.py verify --selection apps/bxsh/parity/selection.tsv ... --reference-dir <MAIN>/.work/ref --candidate-dir .work/chain/out --reference-record apps/bxsh/compat/reference/reference-set.json --build-record receipts/oracle/build/reference-build.json --sanitize-receipts --out receipts/skip-parity/verify-s1.json` | rc 0, `pass: true`, verdicts `{"match": 7}`, problems `[]`, warnings `[]` |
| x12a oracle | same with `--selection apps/bxsh/parity/x12a-selection.tsv --reference-record receipts/TRF-23/reference-set.json --out receipts/skip-parity/verify-x12a.json` | rc 0, `pass: true`, verdicts `{"match": 2}`, problems `[]`, warnings `[]` |
| x10cli argv oracle | same with `--selection apps/bxsh/parity/x10cli-argv-selection.tsv --reference-record receipts/TRF-39/argv-reference-set.json --out receipts/skip-parity/verify-argv.json` | rc 0, `pass: true`, verdicts `{"match": 12}`, problems `[]`, warnings `[]` |
| Protected strict-v2 sweep | `python3 scripts/frontier.py run --candidate .work/chain/out/xsht --candidate-xsh .work/chain/out/xsh --source <MAIN>/.work/xsh-ref --file <231 baseline files> --baseline apps/bxsh/compat/frontier/baseline.json --jobs 4 --timeout 10 --memory-mb 512 --out-dir .work/frontier/skip-protected` | 231 files / 2,561 tests, elapsed 703.3 s; matched 1,067 (1,057 passed + 10 skipped), refused 0, differ 1,494, problems `[]`; **protected count 882, matched 882, regressed `[]`**; first causes: match 1,067, `outcome/passed-to-failed` 1,465, `outcome/skipped-to-failed` 10, `timeout/candidate` 5, `error/trap-integer_overflow` 4, `error/trap-requires_violation` 3, `error/exit-1` 3, `error/memory-limit` 2, `signaled/signal-11` 1, `timeout/reference` 1 |
| Targeted top-10 strict-v2 sweep (before) | base binaries `<MAIN>/.work/chain/out/{xsh,xsht}` `821ec04c...`/`c5592500...`, same 10 files, jobs 4, timeout 10, memory 512 | 259 tests; matched 2 (passed), refused 0, differ 257; first cause `outcome/skipped-to-failed` **187**, `outcome/passed-to-failed` 69, `host-blocked/failed` 1; elapsed 82.0 s |
| Targeted top-10 strict-v2 sweep (after) | final binaries `a5947bf9...`/`e9755aa5...`, same 10 files/options | 259 tests; matched **188** (186 skipped + 2 passed), refused 0, differ 71; first cause `outcome/skipped-to-failed` **1**, `outcome/passed-to-failed` 69, `host-blocked/failed` 1; **186 of 187** top-10 skip rows fixed, 0 regressions; elapsed 57.6 s |

Top-10 targeted files: `core/tests/test-mountpoint.xsh`,
`core/tests/test-syslog-service.xsh`, `core/tests/test-uu-mv-1.xsh`,
`core/tests/test-iw.xsh`, `tests/xsh/stdlib/linux_capabilities.xsh`,
`tests/xsh/stdlib/linux_storage.xsh`, `core/tests/test-setpriv.xsh`,
`core/tests/test-mdev.xsh`, `core/tests/test-unshare.xsh`,
`core/tests/test-who.xsh` (the top 187 of the 729 rows by file).

Remaining skipped-to-failed in the targeted set:
`core/tests/test-who.xsh::test_who_invalid_options_use_getopt_wording`
(`assertion failed: short.status == 1`, a host-behavior assertion before the
skip guard).

## Gaps / deferred

- 32 of the 729 rows are not skip-propagation defects and remain in their
  existing pre-skip failure classes (18 missing runtime/lowering primitives,
  3 checker refusals in helpers, 10 host-behavior assertions before skip, 1
  `missing field` runtime failure). They must not be converted to skips.
- The complete 17,829-test strict sweep was not rerun for this lane; the
  729-row measurement, 231-file protected sweep, top-10 targeted before/after
  sweeps, three oracles and 244-test bxsh suite are the measured evidence.
- The 697 skip-propagation rows span 199 files and were measured directly with
  the strict-v2 capture/judge on the final binaries (697 matched skipped, 32
  remaining failures).
- No Linux stdlib surfaces (utmp, syslog, namespaces, `/dev/full`, `/dev/shm`)
  were implemented; the reference skips them on this host and candidate now
  matches those skips.
- `json.read` now returns nominal `CodecError.Encoding`/`CodecError.Syntax`
  variants for invalid UTF-8 and malformed JSON. Its I/O failure message remains
  the existing generic `json.read failed` fallback.
