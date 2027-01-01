# Oracle and parity testing

This document defines the executable oracle and parity harness. Every claim,
receipt and control here was made on native macOS arm64
(`aarch64-apple-darwin`) unless it names Linux. The native record and frontier
runners also work on Linux x86-64, where `scripts/confine-linux.sh` takes the
place of the seatbelt profile; each host keeps its own records, and counts are
never compared across hosts.

## Layout

| Path | Purpose |
| --- | --- |
| `apps/bxsh/compat/pins.json` | Immutable foundation/target/donor pins and scope |
| `apps/bxsh/compat/reference/reference-set.json` | Recorded pinned-reference outcomes for the selected S1 slice |
| `apps/bxsh/parity/selection.tsv` | Selected reference cases (7 columns, see below) |
| `apps/bxsh/parity/cases/` | Authored S1 case trees staged per run |
| `apps/bxsh/parity/controls/` | Negative-control inputs: `overflow/`, `nested-interpreter/`, `mutants/` |
| `apps/bxsh/parity/links.tsv` | Optional staged symlinks (`path<TAB>target`, target relative to link directory); currently empty |
| `scripts/oracle.py` | Independently authored Transfusion oracle adapter (Python 3.9+ stdlib only) |
| `receipts/oracle/build/` | Reference build receipt, source-tree check, donor state, build logs |
| `receipts/oracle/cases/reference/` | One exact reference envelope per selected case |
| `receipts/oracle/self-test/` | Positive/negative controls, PATH selection and self-test summary |
| `receipts/oracle/donor/` | External BPOZ bridge run receipts (read-only donor checkout) |
| `apps/bxsh/compat/inventory/` | T03b frozen target inventory: `files.tsv`, `sweep.tsv`, `core-check.tsv`, `native-tests.tsv`, `excluded.tsv`, `source-tree.tsv`, `xsht.tsv`, `api-items.tsv`, `api-summary.jsonl`, `summary.json` |
| `apps/bxsh/compat/reference/{sweep,check,native}/` | T03b frozen top-level sweep, `xsht check` and native test-body outcomes |
| `apps/bxsh/compat/reference/{receipts.json,closing-set.tsv,witnesses.tsv}` | T03b baseline manifest, closing matrix and minimal witness set |
| `scripts/target_{contract,runner,inventory,sweep,native,receipts}.py` | T03b independently authored contract, confined runner, record/verify/compare and negative controls |
| `receipts/T03b/` | T03b README with commands/counts/digests and stored negative-control reports |

## Selection format

`apps/bxsh/parity/selection.tsv` is tab-separated with `#` comments. Its
seven columns are:

1. `id` - case identifier, also the witness ID handed to T05 and the staged
   directory name under `cases/`.
2. `kind` - `xsh-file` (run `xsh <args...>`) or `xsht-test` (run
   `xsht <args...>`).
3. `entry` - directory under `apps/bxsh/parity/cases/`, copied into the run
   root.
4. `args` - JSON string array passed after the tool name.
5. `expected_exit` - exit status the pinned reference must produce.
6. `timeout_ms` - hard wall-clock watchdog for the whole process group.
7. `witness` - plain description of the S1 property.

`links.tsv` uses the BPOZ contract: each non-empty line is
`path<TAB>target`, where `path` is relative to the staged program root and
`target` is relative to the link's directory. Empty lines/comments are
ignored by the adapter; the file is currently empty because all S1 cases are
self-contained.

## Running the oracle

All commands are run from the Transfusion worktree root. Reference binaries
live in the ignored reference build directory:

```sh
REF=.work/oracle/reference/src/target/aarch64-apple-darwin/verification
```

Reference rebuilds must use `RUSTC_WRAPPER=""` on this host so
`xsh-test-helper` matches the pinned digest (`cfac5478…`, 517872 B); the ambient
Cargo `rustc-wrapper = kache` produced a non-pinned helper (`165b2ac3…`) in the
T06 review. See `receipts/oracle/build/README.md`. `verify` and `self-test`
record a non-fatal `reference-helper-digest-mismatch` warning in the receipt
when the helper beside `--reference-dir` differs from the pin.

`--scratch` is resolved to an absolute path at entry (`observe`, `verify`,
`record-reference`, `self-test`), so a relative path never creates scratch
inside a staged program tree. When staging new receipts, pass
`--sanitize-receipts` to `record-reference`, `verify`, `verify-source` or
`self-test`: `runtime.run_dir` becomes `<run>` (the placeholder already used by
`observation.environment`), worktree/home/scratch paths become
`<WT>`/`<HOME>`/`<scratch>`, and observation hashes are unchanged.

Pins and provenance checks:

```sh
python3 scripts/oracle.py pins
python3 scripts/oracle.py verify-source \
  --xsh-repo /Users/josh/repos/laputa-systems/xsh \
  --extracted .work/oracle/reference/src \
  --out receipts/oracle/build/source-tree-check.json
python3 scripts/oracle.py donor-state \
  --donor-repo /Users/josh/repos/big-pile-of-zig \
  --out receipts/oracle/build/donor-state.json
```

(The donor repository path is the local read-only checkout of
`joshuarli/big-pile-of-zig`; see `docs/compatibility.md` for the pin and
clean-state check.)

Record the pinned reference build receipt and the reference case set:

```sh
python3 scripts/oracle.py build-receipt \
  --reference-root .work/oracle/reference \
  --reference-bin "$REF" \
  --build-log receipts/oracle/build/reference-build.log \
  --offline-log receipts/oracle/build/offline-rebuild.log \
  --offline-clean-log receipts/oracle/build/offline-clean-build.log \
  --offline-clean-bin-dir .work/oracle/reference/offline-target/aarch64-apple-darwin/verification \
  --out receipts/oracle/build/reference-build.json

python3 scripts/oracle.py record-reference \
  --reference-dir "$REF" \
  --receipt-dir receipts/oracle \
  --build-record receipts/oracle/build/reference-build.json \
  --out apps/bxsh/compat/reference/reference-set.json
```

Verify a candidate against the recorded reference set:

```sh
python3 scripts/oracle.py verify \
  --reference-dir "$REF" \
  --candidate-dir "$CANDIDATE_DIR" \
  --reference-record apps/bxsh/compat/reference/reference-set.json \
  --build-record receipts/oracle/build/reference-build.json \
  --receipt-dir receipts/oracle/verify \
  --path-receipts-dir receipts/oracle/verify/path \
  --out receipts/oracle/verify.json
```

`verify` writes per-role case receipts under
`<receipt-dir>/cases/{reference,candidate}/<case>.json`, separate PATH
selection receipts under `<path-receipts-dir>/`, and a summary at `--out`.
Passing the pinned reference as both `--reference-dir` and `--candidate-dir`
is the positive self-match equivalent and must exit 0 with seven `match`
verdicts; a real candidate is verified the same way with `--candidate-dir`
pointing at the candidate binary directory.

Run the positive and negative self-test controls:

```sh
python3 scripts/oracle.py self-test \
  --reference-dir "$REF" \
  --reference-record apps/bxsh/compat/reference/reference-set.json \
  --build-record receipts/oracle/build/reference-build.json \
  --out-dir receipts/oracle/self-test
```

Run the externally pinned BPOZ harness in place (no source copy; requires
Python 3.11+ for the donor script, found automatically by the adapter):

```sh
python3 scripts/oracle.py donor-bridge \
  --donor-repo /Users/josh/repos/big-pile-of-zig \
  --reference-dir "$REF" \
  --build-record receipts/oracle/build/reference-build.json \
  --out-dir receipts/oracle/donor
```

Exit status is 0 only when every selected case matches (or, for self-test,
every expected positive/negative outcome holds). Any drift, mismatch,
invalid reference, setup error or missing receipt makes the command exit
non-zero. Do not promote an unsupported, skipped, timed-out or setup-error
case to a pass.

## Frozen target baseline (T03b)

T03b records the full frozen target inventory and native reference outcomes
for `laputa-systems/xsh@6aa5a740ab1fb218bad6ec161c96edbfda9d99c8` on macOS
arm64. It is a baseline only: no candidate has been compared against it here,
and production XSH is unchanged. Exact counts, digests, per-root tables,
dispositions and the command transcript are in `receipts/T03b/README.md`.

Inputs are the extracted frozen target source at `.work/xsh-ref` (git
archive of the pinned commit) and the pinned native reference binaries at
`.work/ref/`: `xsh` (SHA-256 `8e73634a55cc904b7373f4cebe94939064c84646c6436ae6e8dfac010259352c`),
`xsht` (SHA-256 `8e283d2be24ab41e2c4bc2ed97039bfe984a869a0e83be0e69e8179a3eaecce7`)
and `xsh-test-helper` (SHA-256
`cfac5478257d511edf3b2989cf3940d8f1f5bed121700acda6716e73bbd39722`), built
from the same target commit with the pinned toolchain. Reference binaries
and scratch live only in ignored `.work/`; receipts record their digests.

Commands (defaults resolve to the paths below; every `verify` exits 0 only
when the on-disk baseline matches its recomputed inventory/receipts with no
problems, and every `self-test` exits 0 only when the positive control stays
green and every negative control turns red and never alters the baseline):

```sh
python3 scripts/target_inventory.py build \
  --source .work/xsh-ref --reference-dir .work/ref \
  --out-dir apps/bxsh/compat/inventory
python3 scripts/target_inventory.py verify \
  --source .work/xsh-ref --reference-dir .work/ref \
  --inventory-dir apps/bxsh/compat/inventory
python3 scripts/target_inventory.py self-test \
  --source .work/xsh-ref --reference-dir .work/ref \
  --inventory-dir apps/bxsh/compat/inventory \
  --report receipts/T03b/self-test/inventory-negative-controls.json

python3 scripts/target_sweep.py record --workers 6
python3 scripts/target_sweep.py verify --denominator sweep-scripts
python3 scripts/target_sweep.py verify --denominator core-check-only
python3 scripts/target_sweep.py self-test --denominator sweep-scripts \
  --workers 4 --report receipts/T03b/self-test/sweep-negative-controls.json
python3 scripts/target_sweep.py self-test --denominator core-check-only \
  --workers 4 --report receipts/T03b/self-test/check-negative-controls.json

python3 scripts/target_native.py record \
  --jobs 16 --per-test-timeout 60 --watchdog 1200
python3 scripts/target_native.py verify
python3 scripts/target_native.py self-test --root tests/xsh \
  --report receipts/T03b/self-test/native-negative-controls.json

python3 scripts/target_receipts.py build
python3 scripts/target_receipts.py verify
python3 scripts/target_receipts.py self-test \
  --report receipts/T03b/self-test/receipts-negative-controls.json
```

`record` is resumable/incremental (`--resume`); `verify` recomputes
summaries/pending and checks receipt shape, digests and inventory membership,
failing on any host-path leak or mismatch. `target_sweep.py compare
--candidate <bin>` and `target_native.py compare --candidate <bin> --root
<root>` judge a candidate against the frozen records (`match`, `differ`,
`missing`, `extra`, or `unmeasured`) without inheriting any pass.

Denominators are kept separate and never merged:

| Denominator | Total | Recorded | Classified | Unsupported | Unrun | Closing |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `sweep-scripts` (top-level script runs) | 2,105 | 2,098 | 2,105 | 7 named unmeasured | 0 | 2,086 |
| `core-check-only` (`xsht check` only) | 388 | 388 | 388 | 0 | 0 | 388 |
| `native-test-body` (`xsht test` bodies, 1,235 files) | 17,829 | 17,829 | 17,829 | 0 | 0 | 1,235 files |

- **Sweep scripts (2,105).** Sweep roots follow the BPOZ contract:
  `docs/snippets`, `tests/fixtures/{runtime,syntax,sema}`,
  `bench/codemode/contexts/checks`, `tests/xsh`, and top-level
  `core/tests/test-*.xsh` only (`core/tests/data/` and non-`test-*` files are
  excluded). Case IDs are `xsh/<path-without-.xsh>`. A case is staged with
  its transitive `use` closure resolved beside the importer then the target
  `module_path` roots (`.`, `dev`, `core`), includes `xsht-config.ini` when
  the closure is non-empty, and runs `xsh <operand>` as a top-level script
  only (never native test bodies). 1,103 `sweep-safe-native-top-level` files
  are native-test roots whose top level is still a sweep case; 995 are
  `sweep-safe`; 7 are `sweep-unmeasured` and kept as `unsupported`
  non-closing cases with null execution receipts and documented reasons.
- **Core check-only (388).** `core/**/*.xsh` outside `core/tests/**` are
  checked with `xsht check <operand>` only and never executed as programs
  (252 `core-command`, 136 `core-lib`; all recorded exit 0).
- **Native test bodies (17,829 across 1,235 files).** Discovered with the
  pinned `xsht test --list-json` at the frozen target; recorded per root
  with `xsht test --events-jsonl ... --exact-ids ...` in a disposable copy
  of the target tree with `xsh-test-helper` beside `xsht`. Roots:
  `bench/codemode/harness_xsh/tests` 74, `core/tests` 10,374, `dev/tests`
  1,216, `formal/tests/scripts` 45, `showcase/tests` 88, `tests/xsh` 6,032.
  Each test body has one outcome and one disposition: 16,164 `passed`, 77
  `failed`, 299 `host-blocked` (`sandbox-denied` 243,
  `process-list-denied` 47, `setid-mode-stripped` 5,
  `toolchain-xcrun-cache-denied` 4), 1,278 `skipped`, 11 `timed_out`;
  `cancelled` and `not_executed` are 0. Host-blocked bodies are recorded
  separately from ordinary failed bodies even though both have raw runner
  outcome `failed`. Root runner exit (1 where a root has failing or
  timed-out bodies) is recorded as-is; `verify` checks counts and digests
  rather than forcing exit 0.

Disposition rules:

- Every target `.xsh` file has one explicit disposition in `files.tsv`
  (2,105 sweep scripts, 388 check-only, 132 native-test-only, 1,005 excluded
  with named reasons; `excluded.tsv` lists the 1,137 files outside sweep and
  check sets). No case is silently dropped.
- A recorded outcome is a frozen reference outcome, never a pass. `timeout`,
  `skipped`, `host-blocked` and `setup-error`/`invalid` are never promoted to
  a pass. `pending.tsv` lists unrun cases/tests; all three are header-only
  (0 unrun) in this baseline.
- Sweep records carry the inventory disposition (`sweep-safe`,
  `sweep-safe-native-top-level`, `sweep-unmeasured`) plus outcome
  `verdict`/`termination`/`exit`; a sandbox-denied outcome keeps its exact
  stderr/exit and adds `confinement_blocked: true` (12 sweep cases: xcrun
  cache denied 9 including one exit-0 case with denied stderr, process-list
  denied 1, network denied 1, external-write denied 1). Its closing-set
  class becomes `host-blocked` and it is non-closing; the 7 `sweep-unmeasured`
  cases are class `unmeasured` and non-closing.
- Native file receipts store per-test `outcome` (plus `reason_kind` when
  non-null and `blocked_reason`/`reason` evidence where present; `name` and
  `disposition` are derived at read from `test_id` and `outcome`/
  `blocked_reason`) with reason kinds for `host-blocked`; the file's closing
  class is the outcome shape string (e.g. `passed=3`,
  `passed=2,failed=1,host-blocked=1`). All
  1,235 file receipts are closing because their outcomes are recorded,
  including files with failed/skipped/timed-out/host-blocked bodies.
- `closing-set.tsv` has one row per inventory case or native test file
  (3,728 rows: 3,709 closing, 19 non-closing). `witnesses.tsv` is the minimal
  51-row witness subset. The pending-selection rule is preserved verbatim in
  every summary and in `receipts.json`: "If no open ticket and closing set
  incomplete, select file with fewest remaining gaps, ties by most case IDs
  then path."

Normalization: sweep/check records carry normalization id
`transfusion-reference-normalize/v3`; native receipts carry
`transfusion-native-normalize/v3`. Host paths (binary, workdir, wires,
fixture tools, checkout, home, temp) become stable placeholders, macOS xcrun
cache random suffixes become `xcrun_db-<rand>`, and measured stage timings
become `in <t> (thread time by stage: <t>)`; raw bytes remain digested in
every receipt and `verify` fails on residual host-path leaks. Named
comparison rules (count 1 each, recorded in the record and closing set):
`wall-clock-line` compares a normalized `<wall clock>` stdout digest,
`concurrent-stderr` compares normalized stderr as a sorted byte multiset,
and `backup-tar-stderr` compares the raw stderr record until qualified for
macOS bsdtar. Effects are never normalized and compare as exact paths,
changes and metadata digests.

T03b schemas:

- `transfusion.compat.target-inventory/v1` (`inventory/summary.json`),
  `transfusion.compat.target-inventory-verify/v1`,
  `transfusion.compat.target-inventory-negative-controls/v1`
- `transfusion.compat.reference-outcome/v1` (sweep/check JSONL records),
  `transfusion.compat.reference-sweep-summary/v1`,
  `transfusion.compat.reference-sweep-verify/v1`,
  `transfusion.compat.reference-compare/v1`,
  `transfusion.compat.reference-negative-controls/v1`
- `transfusion.compat.native-file-receipt/v1`,
  `transfusion.compat.native-root-receipt/v1`,
  `transfusion.compat.native-summary/v1`,
  `transfusion.compat.native-verify/v1`,
  `transfusion.compat.native-compare/v1`,
  `transfusion.compat.native-negative-controls/v1`
- `transfusion.compat.reference-baseline/v1` (`receipts.json`),
  `transfusion.compat.reference-baseline-verify/v1`,
  `transfusion.compat.reference-baseline-negative-controls/v1`

## Isolation and observation rules

Each observation runs in a fresh disposable directory under
`.work/oracle/runs/`. The case entry is copied to `program/` (mode and
symlinks preserved), and the process runs with:

- `cwd` set to the staged `program/` directory;
- `PATH` set to `<sentinel>/xsh` directory followed by a `<wires>/` directory
  only;
- `HOME` and `TMPDIR` inside the disposable run directory;
- `LANG=LC_ALL=C.UTF-8` and `XSH_PREPARED_CACHE=off`;
- stdin connected to `/dev/null`;
- a new session/process group with a hard `timeout_ms` watchdog, followed by
  process-group cleanup verification (`cleanup_ok`).

The sentinel directory contains `xsh` and `xsht` shell trampolines. They
append their invocation to `sentinel.log` and exit 97. The real binaries are
invoked by absolute path and are also wired into `wires/` for nested tools,
but the sentinel precedes the wires on `PATH`. Any nested interpreter call
through `PATH` is therefore recorded in `sentinel.invocations` and makes the
observation invalid, never a silent fallback.

Effects are measured by snapshotting the staged program tree before and
after execution: every entry records type, mode, size and SHA-256 (or
symlink target), and `effects` lists created/deleted/modified entries. There
is no arbitrary normalization of effects, stdout or stderr.

## Receipt format

All receipts are JSON with a `schema` field. The canonical schemas are:

### `transfusion.oracle.observation/v1`

One execution observation, nested in an envelope. Fields:

- `case`, `role` (`reference` or `candidate`), `kind`, `tool`
- `argv`: tool name followed by case args
- `timeout_ms`, `expected_exit`
- `binary`: `{tool, sha256, size}` of the executable actually run
- `path_selection`: `PATH` layout, per-tool wired target/digest/size,
  sentinel digests and behavior
- `environment`: the sanitized environment layout
- `termination`: `{kind: "exit", code}` or `{kind: "signal", signal, name}`
  or `{kind: "timeout", timeout_ms}` or `{kind: "setup-error", detail}`
- `stdout`, `stderr`: `{bytes, sha256, base64}` exact bytes
- `fs`: `{entries, sha256}` post-run tree snapshot
- `effects`: ordered list of created/deleted/modified tree entries
- `sentinel`: `{invocations, sha256}` of nested PATH interpreter calls
- `stdout_normalized`: only for `kind == "xsht-test"`; exact bytes after
  the test-report normalizer plus `normalizer: "bpoz-test-report-v1"`

### `transfusion.oracle.receipt/v1`

Envelope around an observation:

- `schema`, `case`, `role`, `kind`
- `observation`: the above object
- `raw_sha256`: SHA-256 of the canonical JSON of `observation` (exact)
- `runtime`: run directory, start timestamp, pid/pgid, duration, cleanup status,
  host summary. With `--sanitize-receipts`, `runtime.run_dir` is staged as
  `<run>` (the same placeholder `observation.environment` uses); historical
  receipts staged before that option remain unchanged

`reference-set.json` stores each case's `raw_sha256`, `stable_sha256`,
observation and receipt path. `stable_sha256` covers the comparison core
(`binary`, `path_selection`, `termination`, stdout comparison key, stderr
digest, `fs`, `effects`, `sentinel`); for `xsht-test` only, the stdout
comparison key is the time-normalized test report. Reference drift is
checked against `stable_sha256`, so the measured test-runner wall time does
not create false drift, while the exact raw bytes remain recorded. For
`xsht-test`, `raw_sha256` in `reference-set.json` is informational: raw stdout
includes the per-run elapsed token (observed `3ms` committed and `1ms` on
replay), while stdout comparison uses the normalized hash (`db2e4066…`) and
drift is gated on `stable_sha256` (`499632c3…`).

### `transfusion.oracle.reference-build/v1`

Reference build provenance: pins, source commit/tree, archive extraction
provenance, `Cargo.lock` and `rust-toolchain.toml` digests, toolchain
(`rustc`, `cargo`, sysroot, LLVM), exact build command/flags, build log
digest/finished/exit/compile count/acquisition lines, acquisition status
(including `--offline` checks), binaries with Mach-O header attestation and
digests, host attestation (`sw_vers`, `uname`, CPU, `sysctl.proc_translated`)
and native scope statement.

### Other schemas

- `transfusion.oracle.source-check/v1` (`source-tree-check.json`): proves the
  extracted source equals `git archive` of the pinned commit, file counts,
  archive digest, tracked-clean state of the XSH checkout.
- `transfusion.oracle.donor-state/v1` (`donor-state.json`): BPOZ checkout
  head/tree/clean/pin_match and harness script digests.
- `transfusion.oracle.verify/v1` (`verify.json`,
  `positive-self-match.json`): per-case verdicts, labels, comparisons,
  problems, verdict counts and `pass`.
- `transfusion.oracle.negative-candidates/v1`: mutated candidate controls
  with template/rendered digests, observations and expected-red results.
- `transfusion.oracle.negative-references/v1`: invalid reference controls
  (timeout, signal crash, integer overflow) and expected labels.
- `transfusion.oracle.nested-sentinel/v1`: nested-interpreter controls for
  both roles with sentinel invocations and PATH selection evidence.
- `transfusion.oracle.path-selection/v1`: separate PATH selection receipts
  for candidate and reference: PATH layout, first-match sentinel,
  wired-target digests/sizes, behavioral description and host.
- `transfusion.oracle.self-test/v1` (`self-test-summary.json`): positive
  summary plus all negative control summaries, `all_expected` and digests of
  the reference record/build inputs.
- `transfusion.oracle.donor-bridge/v1`: BPOZ bridge wrapper recording donor
  clean-before/after, selection digests, reference/candidate digests, BPOZ
  receipt summary, logs and checks.

## Verdicts, labels and normalization

Selected-case verdicts are `match`, `mismatch`, or `invalid-reference`.
Comparison labels include `termination-mismatch`, `stdout-mismatch`,
`stderr-mismatch`, `fs-mismatch` (plus comparison booleans).

Candidate invalid labels: `candidate-timeout`, `candidate-crashed`,
`candidate-setup-error`, `nested-interpreter` plus comparison labels.

Reference invalid labels: `reference-timeout`, `reference-crashed`
(signal or panic exit 101), `reference-setup-error`, `reference-overflow`,
`reference-runtime-error`, `nested-interpreter`; drift additionally yields
`reference-drift`. A nonzero exit that matches `expected_exit` (for example
the diagnostic rejection exit 2) is a valid reference outcome, not invalid.

The only stdout normalization is the BPOZ `test_report` rule for
`xsht-test`: drop the leading `running N tests` header, drop each result
line's elapsed wall time, and sort concurrent result lines within each run;
if the header count disagrees, leave stdout unchanged. Exact raw stdout and
stderr bytes are always recorded in every receipt.

## S1 witness IDs for T05

T05 must rerun these exact IDs and arguments through parse/check/lower/
independent verify/eval, comparing termination, stdout, stderr, filesystem
effects and cleanup against the recorded reference outcomes:

| Witness ID | Kind | Witness property | Expected exit |
| --- | --- | --- | --- |
| `s1-arithmetic` | xsh-file | Integer precedence and a pure helper value (`14`, `42`) | 0 |
| `s1-typed-function` | xsh-file | Typed pure function parameters/return (`42`, `count=42`) | 0 |
| `s1-module-import` | xsh-file | Module namespace call of an exported pure function (`42`) | 0 |
| `s1-result-error` | xsh-file | `Result` Ok/Err error family through `if let` (`ok:8080`, `err:bad input`) | 0 |
| `s1-diagnostic-reject` | xsh-file | Checker rejects type mismatch with exit 2 and exact diagnostic | 2 |
| `s1-test-declaration` | xsht-test | Native `test` declaration selected by `--exact-id` | 0 |
| `s1-host-service` | xsh-file | Filesystem write/read, mode 0600 output, deterministic stdout | 0 |

A candidate that refuses a case must be recorded as unsupported/refused with
its reason; it is never silently skipped or promoted to a pass. No case may
fall back to another interpreter.

## Negative controls and self-test

`self-test` proves the gate turns red when it must:

| Control | Input | Case | Required red label |
| --- | --- | --- | --- |
| wrong-value candidate | `controls/mutants/candidate-wrong-value.sh` | `s1-arithmetic` | `stdout-mismatch` |
| wrong-exit candidate | `controls/mutants/candidate-wrong-exit.sh` | `s1-arithmetic` | `termination-mismatch` |
| wrong-stdout candidate | `controls/mutants/candidate-wrong-stdout.sh` | `s1-arithmetic` | `stdout-mismatch` |
| wrong-diagnostic candidate | `controls/mutants/candidate-wrong-diagnostic.sh` | `s1-diagnostic-reject` | `stderr-mismatch` |
| wrong-stderr candidate | `controls/mutants/candidate-wrong-stderr.sh` | `s1-arithmetic` | `stderr-mismatch` |
| wrong-fs candidate | `controls/mutants/candidate-wrong-fs.sh` | `s1-host-service` | `fs-mismatch` |
| timeout reference | `controls/mutants/reference-timeout.sh` (300 ms watchdog) | `s1-arithmetic` | `reference-timeout` |
| crash reference | `controls/mutants/reference-crash.sh` (`SIGSEGV`) | `s1-arithmetic` | `reference-crashed` |
| overflow reference | `controls/overflow/main.xsh` (expected exit 0, real pinned XSH exits 3 with integer overflow) | `control-reference-overflow` | `reference-overflow` |
| nested interpreter sentinel | `controls/nested-interpreter/main.xsh` (`run.capture ... xsh --version?`) | `control-nested-interpreter` | `nested-interpreter` for both reference and candidate roles |

The nested-interpreter control runs against the reference binary and against
a distinct transparent candidate delegate directory (`delegate.sh` rendered
for both `xsh` and `xsht`) so the two roles have separate PATH selection
receipts (`path-selection-reference.json`, `path-selection-candidate.json`);
the wrong-value mutant directory is also recorded
(`path-selection-candidate-mutant.json`). Every sentinel invocation is
logged and nonzero, and both roles are rejected as `invalid-reference` with
`nested-interpreter`. Positive self-match runs the pinned reference as both
roles and requires all seven cases to be `match`.

Self-test writes `receipts/oracle/self-test/self-test-summary.json`; its
`all_expected` field is true only when positive passed and every negative
control produced its required red label, including PATH selection and nested
sentinel evidence.

`sh scripts/oracle-relative-scratch-check.sh` is the regression check for
delivery finding F1: it runs `verify` and `self-test` with relative `--scratch`
paths, asserts `pass: true` / `{"match": 7}` and `all_expected: true`, checks
`runtime.run_dir == "<run>"` and that the observed `fs` snapshot is unpolluted,
and scans the staged receipts (`verify.json`, case/path receipts and
`self-test` outputs, not generated scratch wrappers) for absolute host paths.
It takes an optional reference and candidate directory (defaults probe
`.work/oracle/reference/...` then `.work/xsh-ref/...`; candidate defaults to
`.work/chain/out` and falls back to the reference directory for self-match).

## Donor bridge and policy

`donor-bridge` generates a BPOZ-format selection and reference provenance in
`receipts/oracle/donor/`, then executes the pinned
`joshuarli/big-pile-of-zig@3e795e6a.../scripts/zxsh-parity.py` in place with
`PYTHONDONTWRITEBYTECODE=1`, scratch and run roots redirected under
`.work/oracle/bpoz`, and `APP` pointed at this checkout's `apps/bxsh`. It
asserts the donor checkout is clean at its pinned commit/tree before and
after, checks BPOZ receipt mode/target/digests/counts, and saves the raw BPOZ
receipt plus wrapper/log. No BPOZ source or harness file is copied into
Transfusion before redistribution authorization. A supplied candidate makes
the donor run `exploratory`; that classification is recorded truthfully and
is not a qualification claim.

## Rules for changes

- Keep pins immutable during feature work; never silently fall back to
  another interpreter.
- New S1 cases need a unique witness ID, a selection row, reference receipts
  via `record-reference`, and rerun of `self-test`; baseline receipts are
  frozen before new tests are added.
- Do not normalize effects, stderr or ordinary stdout. Only the documented
  `xsht-test` report normalization and the T03b host-path/timing normalizers
  with their three named rules are allowed; raw bytes stay in every receipt.
- T03b baseline receipts under `apps/bxsh/compat/inventory/`,
  `apps/bxsh/compat/reference/{sweep,check,native}/`,
  `receipts.json`, `closing-set.tsv` and `witnesses.tsv` are frozen before
  new tests are added. Do not hand-edit them: regenerate with the
  `scripts/target_*.py` commands only after an authorized pin/target change,
  and rerun every `verify` and `self-test`.
- Never promote a timeout, skipped, host-blocked, invalid/setup-error or
  unmeasured outcome to a pass; do not report passing counts over an
  incomplete denominator.
- Name the host of every result; never carry a result from one host to
  another, and record unsupported/refused/host-blocked outcomes separately.
