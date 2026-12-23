# T03b — frozen macOS arm64 target inventory and reference outcomes (TRF-35)

Scope: **macOS arm64 only** (`aarch64-apple-darwin`, Darwin 27.3.0), native host
(`uname -m` = `arm64`). Linux targets (musl/ELF), Asterinas and Crabc are
deferred, unrun and unqualified in this pass. Production XSH is unchanged: the
only binaries executed are the pinned native Rust XSH/xsht reference build and
the pinned `xsh-test-helper` built from the same commit. BPOZ Linux outcomes
from the donor checkout are context only and are not inherited; no Linux parity
is claimed. BPOZ source was not copied (read-only contract reference at
`joshuarli/big-pile-of-zig@3e795e6a627c17e33281a61492c70d92f6bedb00`).

All recorded artifacts in this ticket are frozen baseline receipts for the
target commit. A recorded exit, failure, skip, timeout or host-blocked outcome
is a reference outcome to compare against, never a pass. No timeout, setup
error or host-blocked outcome was promoted to a pass.

## Pinned inputs and reference toolchain

| Input | Pin / digest |
| --- | --- |
| Foundation XSH | `laputa-systems/xsh@88c37ad65c5261e6b0ca11ace62347496119a425` |
| Frozen compatibility target | `laputa-systems/xsh@6aa5a740ab1fb218bad6ec161c96edbfda9d99c8` |
| BPOZ contract pin (read-only donor) | `joshuarli/big-pile-of-zig@3e795e6a627c17e33281a61492c70d92f6bedb00` (tree `cc962748d9ff761f44bec724cd6fba93ec0f4686`) |
| Pins file | `apps/bxsh/compat/pins.json` SHA-256 `d64bbb2d718d4ce4f6e00c1ad97946fc5cea13ad59d5a5e8cce7a18a2f5dd4a5` |
| Extracted target source | `.work/xsh-ref`, 11,964 paths, 3,630 `.xsh` files, tree record SHA-256 `638e87bf06e7dadd3f2a411c524c5f43db7cbb427128a4624e54e37cd9311548` (`source-tree.tsv` digest `d916a7af9cc346ae0b75f9b759f8435869340696e531a053751d08a4f222dff6`) |
| Reference `xsh` | 48,232,880 bytes, SHA-256 `8e73634a55cc904b7373f4cebe94939064c84646c6436ae6e8dfac010259352c` |
| Reference `xsht` | 57,352,688 bytes, SHA-256 `8e283d2be24ab41e2c4bc2ed97039bfe984a869a0e83be0e69e8179a3eaecce7` |
| `xsh-test-helper` (native test helper) | 517,872 bytes, SHA-256 `cfac5478257d511edf3b2989cf3940d8f1f5bed121700acda6716e73bbd39722` |

The reference `xsh`/`xsht` binaries come from the T03a pinned native build
(`nightly-2026-11-09-aarch64-apple-darwin`, `verification` profile, target
`aarch64-apple-darwin`). Native tests that spawn their own helper require
`xsh-test-helper` beside `xsh`; it was built from the same extracted target
tree with the pinned toolchain, offline and locked, and copied read-only into
`.work/ref/`:

```sh
# from the ignored scratch target tree; raw log helper-build.log in lane scratch
cd .work/xsh-ref
CARGO_TARGET_DIR=../t03b/helper-target \
  ~/.rustup/toolchains/nightly-2026-11-09-aarch64-apple-darwin/bin/cargo build \
  --locked --offline --profile verification --target aarch64-apple-darwin \
  -p xsh --bin xsh-test-helper
```

Source extraction (read-only on the XSH checkout; only ignored `.work/`
scratch is written):

```sh
git -C ~/repos/laputa-systems/xsh archive 6aa5a740ab1fb218bad6ec161c96edbfda9d99c8 \
  | tar -x -C .work/xsh-ref
```

Reference binaries and scratch live only in ignored `.work/`; receipts record
their SHA-256 values. All commands below run from the worktree root with
Python 3.9.6 (`/usr/bin/python3`).

## Layout

| Path | Purpose |
| --- | --- |
| `apps/bxsh/compat/inventory/` | Machine-readable frozen target inventory (`files.tsv`, `sweep.tsv`, `core-check.tsv`, `native-tests.tsv`, `excluded.tsv`, `source-tree.tsv`, `xsht.tsv`, `api-items.tsv`, `api-summary.jsonl`, `summary.json`, `README.md`) |
| `apps/bxsh/compat/reference/sweep/` | Frozen top-level sweep reference outcomes (one JSONL per sweep root, plus `summary.json`, `pending.tsv`) |
| `apps/bxsh/compat/reference/check/` | Frozen `xsht check` core check-only outcomes (`core__check.jsonl`, `summary.json`, `pending.tsv`) |
| `apps/bxsh/compat/reference/native/` | Frozen native test-body outcomes (one JSONL + one `.root.json` per test root, `summary.json`, `pending.tsv`) |
| `apps/bxsh/compat/reference/receipts.json` | Baseline manifest: denominators, class breakdown, closing/witness digests, pins, reference digests and every receipt file digest |
| `apps/bxsh/compat/reference/closing-set.tsv` | One row per inventory case or native test file: `denominator`, `case_id`, `root`, `path`, `class`, `closing`, `named_rule`, `receipt` |
| `apps/bxsh/compat/reference/witnesses.tsv` | Minimal witness subset: `denominator`, `case_id`, `root`, `path`, `why` |
| `scripts/target_contract.py` | Independently implemented inventory/sweep contract (BPOZ grammar, dispositions, named rules) |
| `scripts/target_runner.py` | Confinement (macOS `sandbox-exec`), bounded watchdog, output capture, effect snapshots, host-path normalization |
| `scripts/target_inventory.py` | Inventory `build`, `verify`, `self-test` |
| `scripts/target_sweep.py` | Sweep/check-only `record`, `verify`, `compare`, `self-test` |
| `scripts/target_native.py` | Native test-body `record`, `verify`, `compare`, `self-test` |
| `scripts/target_receipts.py` | Closing/witness sets and manifest `build`, `verify`, `self-test` |
| `receipts/T03b/self-test/` | Stored negative-control reports for all five self-tests (all `pass: true`) |

Schemas:

- `transfusion.compat.target-inventory/v1` (`inventory/summary.json`)
- `transfusion.compat.target-inventory-verify/v1` (`target_inventory.py verify` output)
- `transfusion.compat.target-inventory-negative-controls/v1`
- `transfusion.compat.reference-outcome/v1` (sweep/check JSONL records)
- `transfusion.compat.reference-sweep-summary/v1` (`sweep/summary.json`, `check/summary.json`)
- `transfusion.compat.reference-negative-controls/v1`
- `transfusion.compat.native-file-receipt/v1` (native JSONL file records)
- `transfusion.compat.native-root-receipt/v1` (native `.root.json` receipts)
- `transfusion.compat.native-summary/v1` (`native/summary.json`)
- `transfusion.compat.native-negative-controls/v1`
- `transfusion.compat.reference-baseline/v1` (`receipts.json`)
- `transfusion.compat.reference-baseline-verify/v1` (`target_receipts.py verify` output)
- `transfusion.compat.reference-baseline-negative-controls/v1`

## Commands

Inventory (build writes `apps/bxsh/compat/inventory/`; verify rebuilds into a
scratch directory and compares every byte; self-test runs negative controls):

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
```

Sweep and core check-only reference receipts (defaults are the paths above;
`record` is resumable/incremental, `verify` recomputes summary/pending and
checks record shape and inventory membership):

```sh
python3 scripts/target_sweep.py record --workers 6
python3 scripts/target_sweep.py verify --denominator sweep-scripts
python3 scripts/target_sweep.py verify --denominator core-check-only
python3 scripts/target_sweep.py self-test --denominator sweep-scripts \
  --workers 4 --report receipts/T03b/self-test/sweep-negative-controls.json
python3 scripts/target_sweep.py self-test --denominator core-check-only \
  --workers 4 --report receipts/T03b/self-test/check-negative-controls.json
```

Native test bodies (`xsht test --events-jsonl ... --exact-ids ...` per test
root, in a disposable copy of the target tree, per-test timeout 60s and
1200s watchdog):

```sh
python3 scripts/target_native.py record --jobs 16 --per-test-timeout 60 --watchdog 1200
python3 scripts/target_native.py verify
python3 scripts/target_native.py self-test --root tests/xsh \
  --report receipts/T03b/self-test/native-negative-controls.json
```

Closing set, witnesses and baseline manifest:

```sh
python3 scripts/target_receipts.py build
python3 scripts/target_receipts.py verify
python3 scripts/target_receipts.py self-test \
  --report receipts/T03b/self-test/receipts-negative-controls.json
```

Every `verify` exits 0 only when the on-disk frozen baseline matches its
recomputed inventory/receipts and has no problems; every `self-test` exits 0
only when the positive control stays green and every negative control turns
red.

## Denominators and counts

Denominators are kept separate; no count is reported across denominators.

| Denominator | Total | Recorded | Classified | Unsupported | Unrun | Closing (`closing=yes`) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `sweep-scripts` (top-level script runs) | 2105 | 2098 | 2105 | 7 (named unmeasured) | 0 | 2086 |
| `core-check-only` (`xsht check` only) | 388 | 388 | 388 | 0 | 0 | 388 |
| `native-test-body` (`xsht test` bodies, 1235 files) | 17829 | 17829 | 17829 | 0 | 0 | 1235 files (all) |

All three `pending.tsv` files contain only their header (0 pending cases /
0 pending tests). In `receipts.json`, the closing-set matrix is 3728 rows:
3709 `closing=yes`, 19 `closing=no` (the 12 sweep host-blocked and 7 sweep
unmeasured cases); `witnesses.tsv` has 51 rows.

Inventory file coverage: 3,630 target `.xsh` files, every one with an explicit
disposition (`every_xsh_file_has_disposition: true`): 2,105 sweep scripts
(995 `sweep-safe`, 1,103 `sweep-safe-native-top-level`, 7 `sweep-unmeasured`),
388 core check-only (252 `core-command`, 136 `core-lib`), 132
`native-test-only` (`native-test-body`: files with native test bodies that are
not sweep scripts), and 1,005 excluded `.xsh` files with explicit dispositions
(`excluded-bench` 477, `excluded-dev-tool` 247, `excluded-test-fixture` 83,
`excluded-formal-corpus` 50, `excluded-core-test-helper` 37,
`excluded-showcase` 36, `excluded-crate-fixture` 32,
`excluded-core-test-data-helper` 18, `excluded-example` 12,
`excluded-stdlib-embedded` 7, `excluded-tool` 6). `excluded.tsv` lists both
the 1,005 excluded files and the 132 native-test-only files (1,137 rows).
The remaining 8,334 target paths are non-`.xsh` and are listed in
`source-tree.tsv` and `summary.json` `omitted.non_xsh_by_root`.
`xsht.tsv` inventories 15 `xsht` subcommands; API inventory covers 1,117
`api-items.tsv` rows (45 standard modules, 240 methods, 532 module functions,
147 language-reference items, 111 standard records, 1,075 queryable items).

### Sweep scripts (2,105)

BPOZ sweep roots: `docs/snippets` (286), `tests/fixtures/{runtime,syntax,sema}`
(140), `bench/codemode/contexts/checks` (576), `tests/xsh` (558),
`core/tests` top-level `test-*.xsh` only (545; `core/tests/data/` excluded).
Exit distribution across all 2,105 cases (exact frozen reference outcomes):
exit 0 ×1621, exit 1 ×1, exit 2 ×377, exit 3 ×89, exit 4 ×10, unmeasured
×7. Per root:

| Root | Total | Recorded | Closing | Host-blocked | Unmeasured | Exits |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| `bench/codemode` | 576 | 576 | 576 | 0 | 0 | 0:241, 2:304, 3:21, 4:10 |
| `core/tests` | 545 | 545 | 545 | 0 | 0 | 0:545 |
| `docs/snippets` | 286 | 274 | 274 | 11 | 1 | 0:179, 1:1, 2:68, 3:37, unmeasured:1 |
| `tests/fixtures` | 140 | 133 | 133 | 1 | 6 | 0:98, 2:5, 3:31, unmeasured:6 |
| `tests/xsh` | 558 | 558 | 558 | 0 | 0 | 0:558 |

`pending.tsv` is empty; 0 sweep cases are unrun.

### Core check-only (388)

`core/**/*.xsh` excluding `core/tests/**`, checked with `xsht check` only and
never executed as a program: 252 `core-command` + 136 `core-lib`, all 388
recorded with exit 0, 0 host-blocked, 0 timeout, 0 pending, 0 unrun. All 388
are in the closing set.

### Native test bodies (17,829 across 1,235 files)

Discovered by pinned `xsht test --list-json` at the frozen target
(`native_list.stdout_sha256` `d6e5837bc90c1dceb5f3fba5688f4ec97bee89564b4919502a4341b786661d9d`,
count 17,829). Each test body has one recorded outcome and one disposition:

| Disposition | Count |
| --- | ---: |
| `passed` | 16,164 |
| `failed` | 77 |
| `host-blocked` | 299 |
| `skipped` | 1,278 |
| `timed_out` | 11 |
| `cancelled` | 0 |
| `not_executed` | 0 |
| **Total** | **17,829** |

Host-blocked reasons (not passes, recorded separately from the 77 ordinary
`failed` dispositions): `sandbox-denied` 243, `process-list-denied` 47,
`setid-mode-stripped` 5, `toolchain-xcrun-cache-denied` 4. The 299
host-blocked bodies are a subset of the 376 bodies whose raw runner outcome
was `failed` (77 failed dispositions + 299 host-blocked = 376). `skipped`
means the native test harness reported a skip; `timed_out` is the 60s
per-test watchdog outcome and is never promoted to a pass or to failed.

Per root:

| Root | IDs | Files | Passed | Failed (disposition) | Host-blocked | Skipped | Timed out | Runner exit |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `bench/codemode/harness_xsh/tests` | 74 | 12 | 74 | 0 | 0 | 0 | 0 | 0 |
| `core/tests` | 10,374 | 545 | 9,120 | 38 | 254 (sandbox 243, process-list 7, setid 4) | 962 | 0 | 1 |
| `dev/tests` | 1,216 | 82 | 1,106 | 24 | 3 (xcrun 3) | 72 | 11 | 1 |
| `formal/tests/scripts` | 45 | 2 | 33 | 9 | 1 (xcrun 1) | 2 | 0 | 1 |
| `showcase/tests` | 88 | 36 | 80 | 2 | 3 (process-list 3) | 3 | 0 | 1 |
| `tests/xsh` | 6,032 | 558 | 5,751 | 4 | 38 (process-list 37, setid 1) | 239 | 0 | 1 |

Raw runner outcome totals per root (failed = disposition failed +
host-blocked): bench 0 failed; core 292 failed; dev 27 failed; formal 10
failed; showcase 5 failed; tests/xsh 42 failed. `pending.tsv` is empty (0
pending tests, 0 unrun).

## Dispositions for unsupported, host-blocked, timed-out and unrun cases

No case is silently dropped or promoted; every case has one row in
`closing-set.tsv` and its disposition is recorded in the receipts.

- **Sweep unmeasured (`unsupported`, 7 cases, non-closing, no execution
  receipt):** named by the BPOZ contract and preserved in
  `inventory/sweep.tsv` and `witnesses.tsv`. Their sweep JSONL rows have
  `verdict: unmeasured` and null exit/stdout/stderr/effects (no program was
  run); they are never passes:
  - `docs/snippets/tour/14-top-cpu.xsh` — `snapshot()` samples live
    `/proc/PID/stat` twice and ranks CPU tick deltas; paired runs cannot share
    the same process and scheduling state.
  - `tests/fixtures/runtime/exported-effect-union.xsh` — imports a module its
    Rust test writes in memory.
  - `tests/fixtures/runtime/guarded-correspondence.xsh` and
    `guarded-requirements-{forwarding,local-forwarding,preload,render}.xsh` —
    their Rust test resolves imports in
    `tests/fixtures/modules/guarded-requirements`.
- **Sweep host-blocked (12 cases, recorded receipts, non-closing
  witnesses):** the confinement policy denied a host capability; the recorded
  receipt preserves the exact denied stderr/exit, and the case is marked
  `confinement_blocked` and never treated as a clean script outcome or pass.
  - `toolchain-xcrun-cache-denied` ×9:
    `docs/snippets/spec/{27-callable-alias,31-run-block,32-run-options,34-captured-pipelines,35-spawn-wait,49-union-types,63-env-path-list,67-non-empty}.xsh`,
    `tests/fixtures/syntax/valid/language.xsh` (exit 0 but recorded as
    host-blocked because its stderr shows the sandbox denied the toolchain
    xcrun DB cache write).
  - `process-list-denied` ×1: `docs/snippets/tour/12-host-state.xsh`.
  - `network-denied` ×1: `docs/snippets/tour/20-spawn-wait.xsh`.
  - `external-write-denied` ×1: `docs/snippets/tour/project/bin/harden.xsh`.
- **Sweep timeouts:** 0. **Sweep setup errors:** 0. **Sweep unrun:** 0.
- **Native timed-out (11, all in `dev/tests`):** recorded as `timed_out`
  against the 60s per-test watchdog; never passes. The enclosing root receipt
  still records the exact runner exit (1) and events JSONL digest.
- **Native skipped (1,278):** the reference `xsht test` harness reported a
  skip; recorded as `skipped`, never a pass.
- **Native failed (77 dispositions, plus 299 host-blocked dispositions):**
  recorded exact failing outcomes; not promoted, not hidden. Root exit 1 is
  the reference runner exit for a root containing failed/timed-out bodies.
- **Native unrun / cancelled / not_executed:** 0.

## Closing set and witnesses

`closing-set.tsv` has one row per inventory case (2,105 sweep + 388 check) and
per native test file (1,235), with its frozen `class` and `closing` flag.
`witnesses.tsv` (51 rows) is the minimal witness subset: for sweep, one case
per class and root, all 19 non-closing sweep cases (12 host-blocked + 7
unmeasured) and the named-rule cases; for check-only, the first/last
`core-command` and first/last `core-lib` cases; for native, per root one file
for each outcome shape plus smallest/host-blocked files. Exact selection and
counts are in `receipts.json` (`closing_set_counts`,
`closing_set_rule`, `witness_rows`, `denominators.*.by_shape`).

Pending-selection rule preserved verbatim in every summary and in
`receipts.json`:

> Roadmap closing-set rule: "If no open ticket and closing set incomplete,
> select file with fewest remaining gaps, ties by most case IDs then path."

Closing membership means the case/file has a frozen recorded reference
outcome (for sweep, a clean recorded outcome; for native, any recorded file
receipt including files with failed/skipped/timed-out/host-blocked bodies —
those outcomes are recorded as non-pass reference outcomes integrated into the
file's `class` string, never counted as passed).

## Normalization, comparison and observation

- Sweep/check records carry normalization id
  `transfusion-reference-normalize/v3`; native receipts carry
  `transfusion-native-normalize/v3`. Host paths (work dir, repo root, lane
  scratch, temp dirs, user home) are replaced with stable
  placeholders such as `<work>`, `<tool>`, `<case-root>`, `<wires>`,
  `<python3>`, `<openssl>`, `<host-tmp>`, `<rand>`. `verify` fails on any
  residual host-path leak (also checked with
  `grep -rlE '/Users/[j]osh|[.]work/[t]03b|/var/[f]olders|/private/[t]mp' apps/bxsh/compat receipts/T03b`,
  which is clean).
- Every captured stream carries raw bytes digested as `sha256` plus the
  normalized comparison view (`normalized_sha256`/`normalized_head`) produced
  by `transfusion-reference-normalize/v3`: host absolute paths (binary,
  workdir, wires, fixture tools, checkout, home, temp) become stable
  placeholders such as `<work>`, `<tool>` and `<host-tmp>`; macOS xcrun cache
  random suffixes become `xcrun_db-<rand>`; measured stage timing lines become
  `in <t> (thread time by stage: <t>)`. Raw bytes stay digested in every
  receipt. Three named rules are recorded per verdict row and in the
  closing set: `wall-clock-line` (one `docs/snippets` case whose output prints
  a wall-clock line; that line is normalized to `<wall clock>` for
  `stdout_normalized_sha256`), `concurrent-stderr` (one case comparing
  normalized stderr as a sorted byte multiset in
  `stderr_sorted_bytes_sha256`), and `backup-tar-stderr` (one `tar` case
  comparing the raw stderr record until qualified for macOS bsdtar).
  Named-rule counts: 1 each.
- Each sweep/check `transfusion.compat.reference-outcome/v1` row records
  `case_id`, `path`, `root`, `category`, `denominator`, `disposition`,
  `named_rule`, `verdict`, `exit`, `termination`, `stdout`/`stderr`
  (`bytes`, `sha256`, `normalized_sha256`/`normalized_head`, `truncated`),
  `effects` (count and changed entries from a pre/post tree snapshot),
  `confinement` (profile digest, network denied, write roots, watchdog,
  output limit), `env`, `path_wires`, `staged`, `runner`, `normalization`
  and `problems`.
- Each native `.jsonl` row holds `outcomes` (`test_id`, `outcome`, plus
  `reason_kind` when non-null and `blocked_reason`/`reason` evidence where
  present; `name` and `disposition` are derived at read from `test_id` and
  `outcome`/`blocked_reason`; counts in `by_outcome`/`by_disposition`), file
  SHA-256 and `outcomes_sha256`; the paired `.root.json` records the
  `xsht test --events-jsonl ... --exact-ids ...` argv/digest, tool digests
  (xsh, xsht, helper), termination/exit, stdout/stderr digests and normalized
  head, `events` counts and `attempts`, `effects` (no changes allowed outside
  disposable scratch), `host_blocked` by reason, and `verdict: recorded`.
- Confinement: every case runs in a fresh disposable workdir under `.work/`
  via `/usr/bin/sandbox-exec` with a profile that allows writes only under
  that workdir and the tty/null device nodes (`/dev/null`, `/dev/tty`,
  `/dev/dtracehelper`, `/dev/ptmx`, `/dev/ttysN`), and denies network except
  loopback bind/inbound/outbound so local socket fixtures work while external
  destinations stay denied; process listing is not granted. `HOME` and
  `TMPDIR` are inside the workdir; `XSH_PREPARED_CACHE=off`,
  `LANG=LC_ALL=C.UTF-8`; `GIT_CEILING_DIRECTORIES` and
  `GIT_CONFIG_NOSYSTEM` keep host git state out; `PATH` is
  `<wires>:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin` with
  `xsh-tripwire`/`zxsh-tripwire` sentinels and fixture tools `python3` and
  `openssl`. Sweep/check watchdog: 60s, 4 MiB per-stream capture limit;
  native: 60s per-test timeout, 1200s overall watchdog, 16 jobs in a
  disposable copy of the target tree. Sweep/check `effects` snapshot the
  disposable workdir; native root receipts snapshot the disposable target
  copy and list any change outside its `.work/` scratch as `outside_scratch`
  (none in the frozen baseline).

## Digests of frozen artifacts

| Artifact | SHA-256 |
| --- | --- |
| `apps/bxsh/compat/inventory/summary.json` | `982a1185e85996077fc661b49d7dc0387761acf0bc0b6ed251f835045016870b` |
| `inventory/files.tsv` | `5daf0e0f684d14eeaa9442cc9832ca9831f49dfbdf7fcb16bc224ddf4af7c8c8` |
| `inventory/sweep.tsv` | `3930739a9de528c5271e0ebca4205fba1b6a28d541d034626c6fae5003b09e4e` |
| `inventory/core-check.tsv` | `a209c34b0f99370e6d89b47c280473af10375e4edbf1106194460cd9ab516864` |
| `inventory/native-tests.tsv` | `6488f9296507dc923fe37adba20f1c86b9677e2e2796520e3592ebd8569a9eb8` |
| `inventory/excluded.tsv` | `96536d927181e1cc144ff8d6c78c0ce36d36f9fab659b2e83faafc0ea998d857` |
| `inventory/source-tree.tsv` | `d916a7af9cc346ae0b75f9b759f8435869340696e531a053751d08a4f222dff6` |
| `reference/sweep/summary.json` | `9f630957e0747557928c6d0571427252eb30d3391bf77697f618d3f9b4e10064` |
| `reference/sweep/bench__codemode.jsonl` | `5826bc1291d33c49e719155c3152cb77fceb85d4b3394186f137826440a7832c` |
| `reference/sweep/core__tests.jsonl` | `59090d60e553cd12ee0aa91d729873f2c56b17f15d37c5ff3d9b930abda8f473` |
| `reference/sweep/docs__snippets.jsonl` | `82c5aabdb549917e623cff4ad00aa1e5e553fcbaad21328a8e0309794c9a5c20` |
| `reference/sweep/tests__fixtures.jsonl` | `304946d71e9b24f4b1cc080d554d88221e8d5bca7f262b9b1d4c285520152842` |
| `reference/sweep/tests__xsh.jsonl` | `2270908daeda1bd9711eaa32c30a06d54fee23b290c0f80ee351c5d556eb8c53` |
| `reference/check/summary.json` | `6b4e6f9ae4d4621acfb622063c4e2896b1a9e1958d74d403263df74fe01a7abd` |
| `reference/check/core__check.jsonl` | `a0046383e1d38762c776beaa400ee62c0b0615ce845c4c629e79dc22f49f481f` |
| `reference/native/summary.json` | `aa95c6869e0712e04dff38cba6419137daf73162e9e447450bda9632b3dbb38b` |
| `reference/native/bench__codemode__harness_xsh__tests.jsonl` | `d8cabaf4f53bffa9e4f5507aa6c32144af14d3725d8d7ee4ffd3bbfc4eafca0a` |
| `reference/native/core__tests.jsonl` | `6e7315a5c49b4c8937c98b0bf650e4fbdea115c8dbd77b6d9b250893be8723d4` |
| `reference/native/dev__tests.jsonl` | `c1c465db2bae5e20161f95d0f82f960b42a4be3e3b52232f677a15e7c9dee9a8` |
| `reference/native/formal__tests__scripts.jsonl` | `cf3bb21cd6542f72478025cc8f0b1e39aa81f3354efc9c5e945036f0b30370f2` |
| `reference/native/showcase__tests.jsonl` | `47975f5c59d3fec8b0d22b7541ad44eabdd428f6c10cdaba08770276d841e163` |
| `reference/native/tests__xsh.jsonl` | `5a0de2fe5201a4955c8d11dbd8da8c727039fab5614c0dc6ad848892d3a2fa97` |
| `reference/receipts.json` | `d292a9b7da6bcce998eeccf1d00cf0d256b9795a25caa76e80960f58c7a468e7` |
| `reference/closing-set.tsv` | `1bf191d9cc33a62a2be70cc2e5390ab9e7725f4ce97ebe00c30055e15d97f14a` |
| `reference/witnesses.tsv` | `1534ad1c6613824132f1457bef4736c1d7096f2621b838cafc50a3038ca7d615` |
| `receipts/T03b/self-test/inventory-negative-controls.json` | `65f02c5523d7af2cc96ce21d3857b72542c394ecd0ee33f754036b0777d3d4b1` |
| `receipts/T03b/self-test/sweep-negative-controls.json` | `983c820605ba0a8efeee6456340be5f9dab4b6b2826f32d5f7819665c251c7b3` |
| `receipts/T03b/self-test/check-negative-controls.json` | `1fdf7debb2332dfc259990d2503de0aa135d0e4960baed70a9a506d9e89eb60c` |
| `receipts/T03b/self-test/native-negative-controls.json` | `3f04a5de9adf71649511cff3633f94f8f47dac1ba610f715d65608628a7f9290` |
| `receipts/T03b/self-test/receipts-negative-controls.json` | `4a98674373a8a7f464b898041f8fcbe7afb6cdc7e2a06e2d1528ea6b5cbc1ba9` |

Every receipt file digest is also recorded in `reference/receipts.json`
(`receipts` map, 24 files) and its `outputs` map carries the closing-set and
witnesses digests; `verify` checks all of them.

## Negative controls

All stored reports under `receipts/T03b/self-test/` have `pass: true` (42
controls total, 0 failed). Each control ran against a scratch copy and never
altered the frozen baseline:

| Report | Controls | Red/green cases |
| --- | ---: | --- |
| `inventory-negative-controls.json` | 7 | unmutated copy passes; dropped file row, flipped sweep disposition, tampered summary digest, dropped native test id, source file mutation and mutated reference `xsht` all make `verify` exit 1 |
| `sweep-negative-controls.json` | 8 | unmutated reference matches; mutated stdout, exit, effects and timeout all differ; tampered summary digest, tampered record exit and dropped record all make `verify` exit 1 |
| `check-negative-controls.json` | 8 | same eight controls for the `core-check-only` denominator (all pass) |
| `native-negative-controls.json` | 12 | unmutated reference matches; mutated exit (runner exit mismatch), mutated outcome (verdict `differ`), truncated events (missing `run_finished`) and mutated effect (outside-scratch change) are all reported as red problems; host-path normalizer redacts host paths; host-path leak, tampered file outcome, tampered root exit, dropped file receipt, promoted host-blocked and promoted timeout all make `verify` exit 1 |
| `receipts-negative-controls.json` | 7 | unmutated copy verifies; tampered sweep exit, dropped sweep record, tampered native outcome, promoted unmeasured→recorded, promoted host-blocked→passed and tampered manifest digest all make `verify` exit 1 |

## Open items and limits

- 7 sweep cases remain `unsupported`/unmeasured (no paired reference
  outcome); 12 sweep cases remain host-blocked and non-closing; 0 cases are
  unrun. Candidate comparisons must treat these as non-closing, never as
  passes.
- 11 native bodies timed out, 1,278 skipped, 77 failed and 299 host-blocked
  (4 host-blocking reasons) are recorded reference outcomes; they are not
  passes and their root runner exits are preserved. A candidate must match
  the recorded outcome or be judged `differ`; it never inherits a pass.
- Reference outcomes are valid for this pinned target commit on macOS arm64
  only. Linux/musl/ELF parity is not claimed and no Linux case was run; BPOZ
  Linux passes (context only) were not inherited.
- Native root runner exit 1 on roots with failing/timed-out bodies is
  expected for this baseline; `record` stores the actual exit and
  `verify` checks counts and digests rather than forcing exit 0.
- The `backup-tar-stderr` named rule is recorded and compared raw until
  qualified for macOS bsdtar; `wall-clock-line` and `concurrent-stderr` are
  the only normalized comparison projections and both keep raw bytes in every
  receipt.
- The extracted source tree has no `.git` metadata (it is a `git archive`
  extraction), so tests that read git HEAD fail as recorded reference
  outcomes; they are not promoted.
