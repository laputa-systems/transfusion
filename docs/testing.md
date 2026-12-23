# Oracle and parity testing

This document defines the executable oracle and parity harness for the
macOS arm64 campaign pass. Every claim, receipt and control here is scoped to
native macOS arm64 (`aarch64-apple-darwin`). Linux targets are deferred,
unrun and unqualified.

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
- `runtime`: run directory (relative/absolute), start timestamp, pid/pgid,
  duration, cleanup status, host summary

`reference-set.json` stores each case's `raw_sha256`, `stable_sha256`,
observation and receipt path. `stable_sha256` covers the comparison core
(`binary`, `path_selection`, `termination`, stdout comparison key, stderr
digest, `fs`, `effects`, `sentinel`); for `xsht-test` only, the stdout
comparison key is the time-normalized test report. Reference drift is
checked against `stable_sha256`, so the measured test-runner wall time does
not create false drift, while the exact raw bytes remain recorded.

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
  `xsht-test` report normalization is allowed.
- Respect macOS arm64 scope; do not report Linux qualification, and record
  unsupported/refused/host-blocked outcomes separately.
