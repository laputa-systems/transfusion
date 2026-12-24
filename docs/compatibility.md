# Compatibility foundation and frozen target baseline (TRF-5 / T03a, TRF-35 / T03b)

Scope: **macOS arm64 only** (`aarch64-apple-darwin`). Every binary, receipt and
control in this work is native macOS arm64. Linux targets (x86-64 musl,
arm64 musl), Asterinas and Crabc are deferred and unqualified in this pass.
Production XSH remains Rust XSH at the pinned revision.

## Pinned inputs

`apps/bxsh/compat/pins.json` records:

| Input | Pin |
| --- | --- |
| Foundation XSH | `laputa-systems/xsh@88c37ad65c5261e6b0ca11ace62347496119a425` |
| First compatibility target | `laputa-systems/xsh@6aa5a740ab1fb218bad6ec161c96edbfda9d99c8` |
| BPOZ donor/reference harness | `joshuarli/big-pile-of-zig@3e795e6a627c17e33281a61492c70d92f6bedb00` (tree `cc962748d9ff761f44bec724cd6fba93ec0f4686`) |
| ZXSH semantic target | same as target; differential comparator only, never a majority vote |

Pins are immutable during feature work. A change to a source or semantic pin
is a coordinator decision, not a lane decision.

## Frozen target inventory and reference baseline (TRF-35 / T03b)

T03b freezes the full macOS arm64 target inventory and native reference
outcomes for the same pinned target
(`6aa5a740ab1fb218bad6ec161c96edbfda9d99c8`) without changing production XSH.
Artifacts:

- `apps/bxsh/compat/inventory/` - deterministic target inventory generated
  from the extracted frozen source and pinned `xsht`: 3,630 `.xsh` files
  (every one with an explicit disposition), 2,105 sweep scripts, 388
  core check-only cases, 17,829 native test bodies across 1,235 files, 15
  `xsht` subcommands, 1,117 API items and the full 11,964-path source tree.
- `apps/bxsh/compat/reference/sweep/` and `.../check/` - frozen top-level
  sweep and `xsht check` outcomes.
- `apps/bxsh/compat/reference/native/` - frozen `xsht test` body outcomes per
  test root (one JSONL plus one `.root.json` per root).
- `apps/bxsh/compat/reference/receipts.json`, `closing-set.tsv` and
  `witnesses.tsv` - baseline manifest, per-case closing matrix and minimal
  witness set.
- `scripts/target_{contract,runner,inventory,sweep,native,receipts}.py` -
  independently authored T03b contract, confined runner, recorder, verifier
  and negative controls (no BPOZ source copied).
- `receipts/T03b/README.md` and `receipts/T03b/self-test/` - exact commands,
  counts, digests and stored negative-control reports.

Denominators stay distinct (no count is reported across them):

| Denominator | Total | Recorded | Classified | Unsupported | Unrun | Closing |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `sweep-scripts` (top-level script runs) | 2,105 | 2,098 | 2,105 | 7 named unmeasured | 0 | 2,086 |
| `core-check-only` (`xsht check` only) | 388 | 388 | 388 | 0 | 0 | 388 |
| `native-test-body` (`xsht test` bodies, 1,235 files) | 17,829 | 17,829 | 17,829 | 0 | 0 | 1,235 files |

"Recorded" is not "passed": sweep outcomes include nonzero exits (1, 2, 3, 4)
and host-blocked cases; native dispositions are 16,164 passed, 77 failed, 299
host-blocked, 1,278 skipped and 11 timed_out. A timeout, setup error,
host-blocked outcome or skipped test is recorded as its own disposition and is
never promoted to a pass. The 7 unsupported sweep cases are named by the BPOZ
contract (`docs/snippets/tour/14-top-cpu.xsh`,
`tests/fixtures/runtime/exported-effect-union.xsh`,
`tests/fixtures/runtime/guarded-correspondence.xsh` and
`tests/fixtures/runtime/guarded-requirements-{forwarding,local-forwarding,preload,render}.xsh`)
and have null execution receipts. The 12 host-blocked sweep cases are recorded
with `confinement_blocked: true` and their exact denied stderr/exit (xcrun
cache denied, process-list denied, network denied, external write denied);
they are non-closing. The 299 host-blocked native bodies are classified by
reason (`sandbox-denied`, `process-list-denied`, `setid-mode-stripped`,
`toolchain-xcrun-cache-denied`) separately from the 77 ordinary failed bodies.
Native root runner exits (1 where a root has failing or timed-out bodies) are
preserved as recorded, not forced to 0.

Closing set membership uses the roadmap rule verbatim: "If no open ticket and
closing set incomplete, select file with fewest remaining gaps, ties by most
case IDs then path." `closing-set.tsv` has 3,728 rows (3,709 closing, 19
non-closing: 12 host-blocked + 7 unmeasured); `witnesses.tsv` has 51 rows.
All three `pending.tsv` files are empty (0 unrun cases/tests).

All T03b self-tests (`target_inventory.py`, `target_sweep.py` for both
denominators, `target_native.py`, `target_receipts.py`) store `pass: true`
reports under `receipts/T03b/self-test/` (42 controls). Negative controls
prove mutated candidate streams/exits/effects/timeouts differ; tampered
receipts, dropped records, promoted host-blocked/timeout/unmeasured outcomes,
host-path leaks and mutated reference/target inputs make `verify` fail red.

T03b is a macOS arm64 baseline only. Linux targets, Asterinas and Crabc are
deferred and unrun; BPOZ Linux outcomes are context only and not inherited. No
candidate comparison, frontier or release qualification is claimed here.

## T06 reference disposition of non-passing native outcomes

T06 re-examines only the 387 non-passing outcomes in the frozen T03b native
baseline (77 failed, 299 host-blocked, 11 timed_out) without editing
`apps/bxsh/compat/reference/` or `.../inventory/`. The T03b counts above stay
the historical record; this section is a later disposition over the same
pinned `xsh@6aa5a74` reference binaries (rebuilt from the pinned source and
digest-matched: `xsh` `8e73634a`…, `xsht` `8e283d2b`…, `xsh-test-helper`
`cfac5478`…).

`scripts/reference-recheck.py` selects the 387 IDs and re-runs them with the
same fixture wires in improved host environments outside `sandbox-exec`:
`unconfined` (HOME/TMPDIR in scratch), `git` (disposable pinned checkout with
one commit) and `qualified` (short scratch path). Full table and evidence:
`receipts/T06/classification/disposition.tsv` and `receipts/T06/README.md`.

| Disposition (387 rows) | Count |
| --- | ---: |
| environment-induced | 387 |
| genuine-reference-behavior | 0 |
| proposed `environment-resolved` (improved environment passes exact ID) | 251 |
| proposed `host-blocked` (confinement lifted, host still refuses fixture) | 136 |
| proposed `required-parity` | 0 |
| proposed `genuine-failure` | 0 |

Environment classes: `sandbox-denied` 243 (110 environment-resolved, 133
host-blocked: host filesystem refuses non-UTF-8 file names),
`process-list-denied` 49 (48 resolved, 1 host-blocked PID-namespace skip),
`confined-environment-divergence` 37, `git-environment` 17,
`git-checkout-missing` 11, `setid-mode-stripped` 11, `timeout-budget` 11,
`toolchain-xcrun-cache-denied` 4, `host-path-depth` 2 (environment-resolved
under a short scratch path), `host-filesystem-sensitive` 2 (host-blocked: the
host filesystem updates atime on read; cp fixtures
`test_cp_preserve_mode_and_nanosecond_times` and
`test_cp_preserves_timestamps_captured_before_source_reads`).

No row is a genuine reference language failure; sandbox-induced failures are
host-environment artifacts, not BXSH contracts. No compatibility ratchet was
promoted in T06; the historical T03b counts remain the frozen baseline.

## Primary oracle and reference build

The primary oracle is **pinned Rust XSH built natively at the target commit**,
not a released asset and not ZXSH. The reference tree was extracted from the
local XSH checkout with `git archive 6aa5a740ab1fb218bad6ec161c96edbfda9d99c8`
into the ignored `.work/oracle/reference/src`; `verify-source` proves the
extracted tree equals the archive (11964 files, 136 MB, tar SHA-256 recorded)
and that the source checkout has no tracked modifications.

Toolchain: the repository's `rust-toolchain.toml` channel
`nightly-2026-11-09` provisioned as
`nightly-2026-11-09-aarch64-apple-darwin` (`rustc 1.102.0-nightly (5b7b37aef
2026-11-08)`, LLVM 23.1.5, cargo 1.102.0-nightly (c07ac2c4d 2026-11-06)).
Build command:

```sh
cargo build --locked --profile verification \
  --target aarch64-apple-darwin -p xsh -p xsht --bin xsh --bin xsht
```

Host: native Apple Silicon (`sysctl.proc_translated = 0`, Mach-O CPU arm64),
macOS 27.3 build 26C62, Darwin 27.3.0. See
`receipts/oracle/build/reference-build.json` for the complete attestation:
Cargo.lock digest, rust-toolchain digest, command/header, compile and
acquisition line counts, raw log digest, Mach-O headers and binary digests.

Acquisition status is recorded truthfully: the pinned build log contains zero
`Downloading`/`Downloaded`/`Updating`/`Fetching` lines (no crate acquisition
observed), an incremental `--offline` rebuild succeeded against the existing
target directory, and a fresh-target-directory `--locked --offline` rebuild
log is recorded in `receipts/oracle/build/offline-clean-build.log` with its
binary hashes compared to the primary build in the receipt. No implicit
network fetch is permitted for ordinary builds or tests.

## Selected S1 reference slice

Seven small cases define the oracle slice. They cover the S1 properties
required by the roadmap: arithmetic, typed function, module import, one
Result error path, one diagnostic rejection, a tiny test declaration and one
host service with deterministic observation. Selection rows are in
`apps/bxsh/parity/selection.tsv`; authored cases are under
`apps/bxsh/parity/cases/{case-id}/`; recorded reference observations and
envelopes are under `apps/bxsh/compat/reference/reference-set.json` and
`receipts/oracle/cases/reference/`.

| Case / T05 witness ID | Property | Reference outcome |
| --- | --- | --- |
| `s1-arithmetic` | Integer precedence and pure helper (`2 + 3 * 4`, `add(40, 2)`) | exit 0, stdout `14\n42\n` |
| `s1-typed-function` | Annotated pure functions returning Int and Str | exit 0, stdout `42\ncount=42\n` |
| `s1-module-import` | `use helper` and `helper.double(21)` from helper.xsh | exit 0, stdout `42\n` |
| `s1-result-error` | `Result[Int, LookupError]` Ok/Err through `if let` | exit 0, stdout `ok:8080\nerr:bad input\n` |
| `s1-diagnostic-reject` | Checker rejects `Int = "text"` with `err[check.type-mismatch]` and caret at main.xsh:2:20 | exit 2, exact stderr recorded |
| `s1-test-declaration` | `test doubles_an_integer` selected by `xsht test --exact-id` | exit 0, `1 passed; 0 failed` report (wall time normalized only for comparison stability; exact raw bytes recorded) |
| `s1-host-service` | Filesystem write then read/trim, mode `0o600` output file | exit 0, stdout `read:payload\nwrote:output.txt\n`, effects `input.txt` and `output.txt` |

Each recorded reference observation captures exact termination, stdout,
stderr, filesystem tree snapshot/effects and sentinel log. T05 must rerun
these exact cases, through parse/check/lower/independent verify/eval, and
compare against `reference-set.json`. A candidate refusal or unsupported
construct is recorded separately with a stable reason; it is not a pass and
there is no fallback interpreter.

## Receipt contract

The exact schema and field descriptions are in
[docs/testing.md](testing.md#receipt-format). Summary of the artifacts:

- `receipts/oracle/build/source-tree-check.json` - extracted source equals
  pinned `git archive` (schema `transfusion.oracle.source-check/v1`).
- `receipts/oracle/build/donor-state.json` - BPOZ checkout clean at pinned
  commit/tree plus harness file digests (`transfusion.oracle.donor-state/v1`).
- `receipts/oracle/build/reference-build.json` - reference build provenance
  (`transfusion.oracle.reference-build/v1`), with raw build logs in the same
  directory.
- `receipts/oracle/cases/reference/<case>.json` - one exact reference
  observation envelope per case (`transfusion.oracle.receipt/v1`).
- `apps/bxsh/compat/reference/reference-set.json` - selected cases, pins,
  selection/links/build-record digests, per-case raw and stable observation
  hashes and the authoritative recorded outcomes.
- `receipts/oracle/verify.json` and
  `receipts/oracle/verify/cases/{reference,candidate}/<case>.json` -
  positive reference self-match verification summary and per-role receipts
  from `scripts/oracle.py verify`; a real candidate is verified the same way
  with `--candidate-dir`.
- `receipts/oracle/self-test/` - positive and negative control receipts,
  PATH selection receipts per role, and `self-test-summary.json`.
- `receipts/oracle/donor/` - external BPOZ bridge run evidence.

Receipts record digests of their inputs so drift is detectable: selection,
links file, pins, build record and recorded reference observations are
hash-checked. Reference drift is a red verdict (`reference-drift`), never a
pass. There is no arbitrary normalization: stdout/stderr bytes and
filesystem effects are compared exactly, except the documented BPOZ
`test_report` normalization of `xsht test` elapsed times and concurrent
result ordering used only for `xsht-test` stdout; exact raw bytes remain in
every receipt.

## Verdict and classification vocabulary

- `match` - candidate observation equals the recorded reference comparison
  key and `expected_exit` semantics hold.
- `mismatch` - exact comparison failed; labels identify termination, stdout,
  stderr or filesystem effect differences, and the receipt shows both sides.
- `invalid-reference` - the reference itself is unusable: timeout, crash
  (signal or panic), runtime/overflow error, setup error, drift, or nested
  interpreter invocation through `PATH`.
- Unsupported/refused/host-blocked candidate outcomes are recorded with
  their reason and never promoted to a match. Linux host-blocked cases are
  out of scope for this pass.
- Donor BPOZ receipts classify runs as `qualifying` or `exploratory`. A
  supplied (non-build) candidate makes a run `exploratory`; the bridge
  records that classification rather than upgrading it.

## Negative controls

The adapter self-test proves the gate fails red for the required fault
classes (details and expected labels in
[docs/testing.md](testing.md#negative-controls-and-self-test)):

- Mutated candidate binaries for wrong value, wrong exit status, extra
  stdout, changed diagnostic stderr, unexpected extra stderr and altered
  filesystem effect.
- Mutated reference binaries for timeout (watchdog expires), crash
  (`SIGSEGV`) and integer overflow (pinned XSH exits 3 with
  `err[runtime.error]: integer overflow`, recorded as `reference-overflow`).
- Nested interpreter attempt: the staged program invokes `xsh` through
  `PATH`; sentinel trampolines log the invocation and exit 97, and both
  reference and candidate roles are rejected with `nested-interpreter`.
  PATH selection receipts are saved separately per role.
- Positive self-match: pinned reference as both reference and candidate must
  produce all seven `match` verdicts.

Timeout must never be promoted to a match or treated as an ordinary nonzero
exit; it is enforced by process-group watchdog with cleanup verification.
Standard output, stderr and effects include no timestamps or temp paths
except the xsht test report wall time, which is normalized for comparison
only as documented above.

## BPOZ donor policy and bridge

BPOZ (`joshuarli/big-pile-of-zig@3e795e6a...`) is an external read-only
donor. Its `LICENSING.md` has no blanket root license; **no BPOZ source or
harness file is copied into Transfusion** before explicit redistribution
authorization. No file in the donor checkout is modified or created;
`donor-state.json` records the clean checkout, pinned commit/tree and digests
of the harness scripts used to define output semantics.

`scripts/oracle.py` is an independently authored Transfusion adapter with
Python 3.9-compatible stdlib only (the host system `python3` lacks
`tomllib`). It deliberately mirrors BPOZ's evidence contracts rather than
forking BPOZ code:

| BPOZ contract | Transfusion adapter |
| --- | --- |
| `selection.tsv` id/mode/metaline args | `selection.tsv` id/kind/entry/args/expected_exit/timeout_ms/witness |
| staged local case trees + root `links.tsv` | staged program tree + `links.tsv` (`path[TAB]target`) |
| sanitized env, fresh workdir, `XSH_PREPARED_CACHE=off` | same, with isolated `HOME`/`TMPDIR` and minimal PATH |
| PATH tripwires reject nested interpreters | sentinel `xsh`/`xsht` trampolines log invocations and exit 97; wrapped tools are also placed in wires for explicit tools |
| exact termination/stdout/stderr/fs effects | same, with fs snapshot digest and effects list |
| `test_report` normalization only for `xsht test` | same rule, used only for `xsht-test` stdout comparison key |
| receipt mode/target/reference/candidate/counts | JSON envelopes with raw/stable hashes and digests |

Per the roadmap, BPOZ's existing Python harness can be an explicitly pinned
temporary development-only bridge until ported to XSH with output
equivalence before the full fleet-compliance gate. `scripts/oracle.py
donor-bridge` runs the pinned BPOZ harness in place (`PYTHONDONTWRITEBYTECODE=1`,
scratch/run roots redirected under `.work/oracle/bpoz`, `APP` bound to this
checkout's `apps/bxsh`), verifies the donor remains clean, checks the BPOZ
receipt's mode/target/reference/candidate digests and counts, and stores the
raw BPOZ receipt in `receipts/oracle/donor/`. The bridge is read-only on the
donor and does not copy it. A passing verdict there is a cross-check of the
selected slice under BPOZ's own semantics, not a qualification of BPOZ or a
Linux claim.

## Readiness for downstream tickets

- **T05 (S1 paired language slice)**: ready to consume the seven witness IDs
  and `reference-set.json`, with exact expected termination/stdout/stderr/fs
  effects and negative diagnostics. T05 must route all cases through
  parse/check/lower/independent verify/eval and record refusals separately.
- **D10 (first unchanged Buildlib CI-filter operation)**: the oracle adapter,
  staged isolation, receipt layout and pinned macOS arm64 reference binaries
  are ready to wrap the native ci-filter invocation and compare its exact
  outcome. D10 still needs its own exact Buildlib consumer revision, fixture
  and locked inputs in its receipt; no Linux x86-64-v3 dist or shipped
  comparison is inherited or claimed here.
- **T03b (full frozen target inventory and reference outcomes)**: recorded
  in `apps/bxsh/compat/inventory/`,
  `apps/bxsh/compat/reference/{sweep,check,native}/`,
  `apps/bxsh/compat/reference/{receipts.json,closing-set.tsv,witnesses.tsv}`
  and `receipts/T03b/README.md`; see the T03b section above. Feature lanes
  consume these frozen outcomes; T05 still uses only the seven S1 witnesses.

## Deliberate non-claims

- No Linux qualification, no Asterinas/Crabc result, no cross-build claim.
- No production qualification; Rust XSH remains the production oracle.
- No candidate comparison, frontier or release ratchet yet; T03b freezes
  the inventory and reference outcomes only, and no Linux parity is claimed.
- No claim that BPOZ receipt classification is `qualifying` when the
  candidate is supplied; exploratory classification is recorded honestly.
- No redistributed BPOZ source or Blood snapshot in this ticket.
