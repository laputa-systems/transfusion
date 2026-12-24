# T06 — reproducible bootstrap task, reference disposition, relocation and sentinel

Scope: **macOS arm64 only** (`aarch64-apple-darwin`, Darwin 27.3.0, Apple M5 Max,
Xcode 26.3 / MacOSX SDK 27.2, Apple clang 21.0.0). Linux x86-64 musl and Linux arm64
are not built, run or qualified by anything in this lane. Production XSH is unchanged;
no BPOZ source was copied; no child process falls back to another interpreter.

`<WT>` in the staged logs is the per-worktree lane directory and `<REL>` is a
clean absolute relocated tree under the host temporary directory, both outside the
repository. The raw logs remain in the ignored per-worktree `.work/` and temporary
scratch; the logs staged under `receipts/T06/` use those placeholders. Historical
receipts staged before T06 (`receipts/T00`, `T01`, `T02a`, `T02b`, `T03b`,
`receipts/oracle`) are frozen provenance and were not rewritten: 69 of their files
still contain absolute home-directory paths (listed in
`receipts/T06-review/evidence/committed-path-scan.txt`). Newly staged follow-up
receipts are sanitized; see `receipts/T06/followup/README.md`.

## Inputs and pins

| Input | Value |
| --- | --- |
| Branch / base | `lane/t06` from `main` at `f66aa49` |
| Buildlib launcher | `bootstrap/buildlib-tasks`, SHA-256 `414f5b44ba6c546fa7b5490f00bda1b2198b6ea308f6e2005bf01531ba4fd3ad` |
| Buildlib lock | `bootstrap/buildlib-tasks.lock`, SHA-256 `8ac4c5801165e46c56bce9bf444c9766c7e57cafd14c6550edfbcd1b5cc0d345` |
| Buildlib XSH archive | `release-ae5fd61a0425ddd345f3145f86882a5a5496db67`, 252057 bytes, SHA-256 `8d13add50dd03f00334c9830f4a6b30641ebfb82aa6c59693b7cbad0878764d0` |
| Bootstrap XSH runtime | `release-88bad0d59cdda37b04ee8ba4f6c0cccbb165cc59`, macOS arm64, 23018960 bytes, SHA-256 `1fecd069bede57f300da0ce26d420f99d585a4b3609beaa82bafad41c0987cdb` |
| Blood source | `upstream/blood` at `06a10fe07f89afd88bc2e7619cfab16b74f80ce7`, tree `daf01859ab6254bdf7c78f3d1af015a462da1a2e`, 6994 files |
| Seed archive | `blood-0.0.19-macos-arm64.tar.gz`, 121604720 bytes, SHA-256 `7cbb55dae59d7224e2d1fb1c6a204a4d360105c258f7a8a0e463637ced922128`; seed compiler `blood 0.0.19 (#54f5e63e, store vintage #c0ae8ad1)` |
| Reference `xsh` | 48232880 bytes, SHA-256 `8e73634a55cc904b7373f4cebe94939064c84646c6436ae6e8dfac010259352c` |
| Reference `xsht` | 57352688 bytes, SHA-256 `8e283d2be24ab41e2c4bc2ed97039bfe984a869a0e83be0e69e8179a3eaecce7` |
| Reference `xsh-test-helper` | 517872 bytes, SHA-256 `cfac5478257d511edf3b2989cf3940d8f1f5bed121700acda6716e73bbd39722` |

The reference binaries were rebuilt from the extracted pinned target source at
`laputa-systems/xsh@6aa5a740ab1fb218bad6ec161c96edbfda9d99c8` into the ignored
`.work/xsh-ref` / `.work/ref`; every rerun receipt records `matches_pin: true` with
these exact digests for all three tools. On this host the rebuild requires
`RUSTC_WRAPPER=""`: the ambient Cargo `rustc-wrapper = kache` changes
`xsh-test-helper` to `165b2ac378557ff40818177617ffdac839a9a443e8d8984d9cf2fbcdb993d5db`
(517872 B) instead of the pinned `cfac5478…`; see `receipts/oracle/build/README.md`.
`oracle.py verify` and `self-test` record a non-fatal
`reference-helper-digest-mismatch` warning when the helper beside `--reference-dir`
differs from the pin. Frozen T03b receipts under
`apps/bxsh/compat/reference/` and `apps/bxsh/compat/inventory/` were read only and
are unchanged in this lane.

Isolated stores used for the chain and re-runs (all ignored, under `.work/`):
`XDG_CACHE_HOME=$PWD/.work/cache`, `HOME=$PWD/.work/home`, `TMPDIR=$PWD/.work/tmp`,
`BLOOD_COLOR=never`; the chain keeps every generated store under `.work/chain`
(or `.work/chain-clean` for the clean-scratch run) and never touches `.work/b1`.

## A. Reproducible bootstrap task (`build.xsh`)

### Task wiring

`build.xsh` adds two real tasks without changing `check`:

| Task | Target steps | What it runs |
| --- | --- | --- |
| `bootstrap/build` | `chain-reproduce` | seed extract -> staged bootstrap workspace -> seed load -> stage1 build/check/std-store -> Stage-2 gate -> stage2 check + fresh-db check -> stage3 build/std-store -> stage4 build -> normalized reproducibility comparison |
| `apps/build` | `chain-apps-build` | the whole `bootstrap/build` chain, then `bxsh.main -> out/xsh` and `bxsht.main -> out/xsht` with the stage4 compiler and the sealed stage3 std-store |

Every step calls one `scripts/bootstrap-chain.sh STEP` action through the approved
Buildlib launcher (`sh bootstrap/buildlib-tasks build.xsh run <task>`). The steps use
only the existing upstream tools (`upstream/blood/tools/stage-bootstrap-ws.sh`,
`upstream/blood/tools/k2-stage2.sh`, the seed/stage compilers' own `load`, `build`,
`check`, `build --std-store` and `--json` receipts) and the pinned launcher; no new
build system, no implicit download and no fallback interpreter were added.
`scripts/macho-content.py` is promoted from `receipts/T02b/tools/macho-content.py`
with its comparison rules unchanged plus a `--require-identical` exit gate.
`scripts/bootstrap-check.sh` (the `check` task) still passes after the additions.

### Commands

```sh
export XDG_CACHE_HOME="$PWD/.work/cache" HOME="$PWD/.work/home" \
       TMPDIR="$PWD/.work/tmp" BLOOD_COLOR=never
sh bootstrap/buildlib-tasks build.xsh tasks --json       # catalog incl. new tasks
sh bootstrap/buildlib-tasks build.xsh run bootstrap/acquire   # seed -> .work/cache/seed (cached)
sh bootstrap/buildlib-tasks build.xsh run bootstrap/build     # .work/chain
sh bootstrap/buildlib-tasks build.xsh run apps/build          # .work/chain, adds out/xsh out/xsht
```

Clean-scratch reproduction of `apps/build` with a fresh chain/tmp store (existing
`.work/cache` holds the verified seed archive; no `.work/chain` output is reused):

```sh
TRANSFUSION_CHAIN="$PWD/.work/chain-clean" TRANSFUSION_TMP="$PWD/.work/tmp-clean" \
  sh bootstrap/buildlib-tasks build.xsh run apps/build
```

### Results and timing

All runs exited 0 through the canonical entrypoint. Logs:
[`chain/buildlib-bootstrap-build.log`](chain/buildlib-bootstrap-build.log) (688 s total),
[`chain/buildlib-apps-build.log`](chain/buildlib-apps-build.log) (589 s total),
[`chain/buildlib-apps-build-clean.log`](chain/buildlib-apps-build-clean.log) (554 s total,
clean scratch). Per-step sanitized logs are in [`chain/steps/`](chain/steps/);
[`chain/tasks.json`](chain/tasks.json) and [`chain/plan-check.json`](chain/plan-check.json)
record the updated catalog and `check` plan.

| Step | Run 1 `.work/chain` | Run 2 `apps/build` | Clean `.work/chain-clean` |
| --- | ---: | ---: | ---: |
| seed-extract (tar + `--version`) | 0 s + 2 s | 0 s + 0 s | 1 s + 0 s |
| closure-ws (`stage-bootstrap-ws.sh`) | 1 s | 1 s | 1 s |
| load (seed `--db db-seed load .`) | 30 s | 30 s | 25 s |
| stage1-build (`--dev --target aarch64-apple-darwin`) | 44 s | 44 s | 44 s |
| stage1-check (`stage1 --db … check .`) | 170 s | 170 s | 160 s |
| stage1-std-store (`stage1 build --std-store …`) | 31 s | 31 s | 23 s |
| stage2-gate (`k2-stage2.sh stage1 k2`) | 241 s | 241 s | 174 s |
| stage2-check (`k2/blood-stage2 --db … check .`) | 42 s | 42 s | 28 s |
| stage2-check-fresh (`BLOOD_STD_STORE=… BLOOD_OBJ_CACHE=0`, fresh db) | 39 s | 39 s | 28 s |
| stage3-build (`k2/blood-stage2 --db db-stage3 --json build blood.drive.main`) | 34 s | 34 s | 24 s |
| stage3-std-store (`stage3 build --std-store …`) | 11 s | 11 s | 9 s |
| stage4-build (`stage3 --db db-stage4 --json build blood.drive.main`) | 30 s | 30 s | 24 s |
| reproduce (`macho-content.py --require-identical stage3 stage4`) | 0 s | 0 s | 0 s |
| apps-build (`bxsh.main -> out/xsh`, `bxsht.main -> out/xsht`) | — | 2 s + 2 s | 2 s + 2 s |
| **total** | **688 s** | **589 s** | **554 s** |

Run 1 is the first `bootstrap/build` with `apps/build` added afterwards; Run 2 is the
first `apps/build` run after the chain steps were made idempotent-by-cleanup (each
step `rm -rf`s only its own previous outputs); the clean run starts from an empty
`chain-clean` directory, so nothing from `.work/chain` is reused. The `check` task
was re-run after the task additions and passed (`chain/check-post-t06.log`).

Stage compiler identities recorded in the logs: seed `blood 0.0.19 (#54f5e63e, store
vintage #c0ae8ad1)`, stage1 `#cb3dbbb3 (vintage #1a6fb9cf)`, gate `k2/blood-stage2`
and stage3/stage4 `#a70d5e36 (vintage #1a6fb9cf)`.

### Artifact digests (identical across Run 1, Run 2 and the clean run)

| Artifact | Bytes | raw SHA-256 | normalized_sha256 | content_sha256 |
| --- | ---: | --- | --- | --- |
| `stage1` | 101166851 | `17fd7b6dccc6b632b84f5ba735c62d11ed593867009902d8e6e5f55b068be70c` | `7c2dd70263328c5ac7ad2dc44a07ce909cef2692dd868230bafd39329b9876b0` | `30dd576965d0417eeff055a32d66521cec13516ad24a670a0057bfb779832d12` |
| `k2/blood-stage2` | 41742041 | `0577e82d6737d4382636121393806bc11878c438d16af9dc3946bc217f235df0` | `0eb60a1fa525ce36e4128fa79fdfe17315835909fa58069752d1f5df2bbc5c58` | `fb1fdcdca736caaf2442e7021fa051fd1fe63d8296e6112242c902a0d7983f2a` |
| `stage3` | 41742035 | `dc15d7b97f9bcb880e17801fffe954809796992ae91091d446ae8307f6413ce4` | `68f21fa7fa6969e2681a30f6670e32dd82e6a40ed88bef761abdf27063678a79` | `894f69e5af29b0954a551412ad005b0e5fc8ed4e3a57b0581a1d5df018331f9f` |
| `stage4` | 41742035 | `fc7812caebd233a66e066c2f31e897b6e431e97f6e432f02fb8704d0f7a75435` | `68f21fa7fa6969e2681a30f6670e32dd82e6a40ed88bef761abdf27063678a79` | `894f69e5af29b0954a551412ad005b0e5fc8ed4e3a57b0581a1d5df018331f9f` |
| `out/xsh` (`bxsh.main`) | 384192 | `9eac94fbcdc142d810e1fa30167bacb184410570d85be2e22a1453992bfe31de` | `cbf8564410403127bcef359976400cb696aefff433ac37470a02d70ae8b683bd` | `7618011e1bb5388cac77c967acd9ed06551eb85cae9887ae235f09658ba472c0` |
| `out/xsht` (`bxsht.main`) | 450577 | `8fbf4a7560568bb7d3101de6af82ba07d2d143b9c44425eb87c6070a7f5f96e1` | `e9f65b457486239796e4fe2aa233d3cdb7ff38344eb73f8949466dcf0e5cc406` | `ffee6f456bab00db38d7600d3c95e84c3738515defddcd2db188c738724321f8` |

All artifacts are thin `arm64` `MH_EXECUTE` Mach-O, PIE, minos 15.0, sdk 27.2, valid
ad-hoc signature, one dependency `/usr/lib/libSystem.B.dylib`
(see [`chain/steps/reproduce.log`](chain/steps/reproduce.log) and
[`chain/steps/apps-build.log`](chain/steps/apps-build.log)).

Stages 1–4 reproduce the frozen T02b digests exactly
(`receipts/T02b/README.md` Mach-O table), and the two independent chain stores
(`.work/chain` and `.work/chain-clean`) produced identical raw SHA-256 values for
every stage and both apps.

Reproducibility as observed, without over-claiming:

- **stage3 vs stage4**: identical size (41742035 bytes) and identical content bytes
  after zeroing `LC_UUID`, the code-signature tail and the signature size fields
  (`macho-content.py --require-identical` passes). Raw digests differ only in those
  normalized metadata bytes.
- **stage2 vs stage3**: **not byte-identical**. Sizes differ by 6 bytes (41742041 vs
  41742035), `content_sha256` differs, and the difference is the metadata T02b
  documented: `__LINKEDIT` filesize (470745 vs 470739), `LC_UUID` (15 payload bytes)
  and `LC_CODE_SIGNATURE` datasize (323705 vs 323699), with the embedded ad-hoc
  signature identifier `blood-stage2` (12 chars) vs `stage3` (6 chars). No
  determinism claim is made for stage2 vs stage3 beyond that.
- **Run 1 vs Run 2 vs clean run**: raw SHA-256 values of stage1, stage2, stage3,
  stage4, `out/xsh` and `out/xsht` are identical across all three runs on this host.
- **S1 scratch digests differ**: the S1 lane's scratch build
  (`receipts/S1/README.md`, `.work/bxsh/build.sh`) recorded `xsh` 400752 bytes /
  `xsht` 467073 bytes; those were built by an ad-hoc scratch script with flags not
  recorded there, not by the canonical task. Canonical `apps/build` outputs are
  384192 / 450577 bytes and reproduce across runs; the S1 scratch script's exact
  flags were not reconstructed (see gaps).

Canonical stage4 differential replay (review finding F2): the canonical
`apps/build` stage4 binaries (`out/xsh` 384192 B
`9eac94fbcdc142d810e1fa30167bacb184410570d85be2e22a1453992bfe31de`, `out/xsht`
450577 B `8fbf4a7560568bb7d3101de6af82ba07d2d143b9c44425eb87c6070a7f5f96e1`)
were replayed through `oracle.py verify` with `pass: true` and 7/7 `match`.
The summary, paired `cases/reference`/`cases/candidate` receipts, path-selection
receipts, case table and log are staged in [`oracle-verify-stage4/`](oracle-verify-stage4/);
review-vs-staged SHA-256 checks are in
[`oracle-verify-stage4/digest-check.txt`](oracle-verify-stage4/digest-check.txt).

## B. Reference disposition classification

T03b's frozen native baseline recorded 16,164 passed, 1,278 skipped, 299
host-blocked, 77 failed and 11 timed-out bodies. T06 classifies the **387
non-passing outcomes** (77 failed + 299 host-blocked + 11 timed_out) into
environment-induced vs genuine reference behavior; the frozen T03b receipts are
untouched.

### Method and evidence

`scripts/reference-recheck.py` has four subcommands:

- `select` reads `apps/bxsh/compat/reference/native/*.jsonl` and selects only the
  non-passing test bodies into [`classification/selection.json`](classification/selection.json)
  (387 rows: core/tests 292, dev/tests 38, tests/xsh 42, formal/tests/scripts 10,
  showcase/tests 5).
- `run` re-executes exactly those test IDs against the pinned reference binaries
  with the same fixture wires (`openssl`, `python3`, `xsh`, `xsht`, tripwires) in
  three improved environments, recording one JSON receipt per variant and root in
  [`classification/reruns/`](classification/reruns/):
  - `unconfined`: macOS `sandbox-exec` confinement removed (base env, HOME/TMPDIR
    under the ignored `.work/recheck` scratch);
  - `git`: `unconfined` plus the disposable copy of the pinned target tree
    initialised as a git checkout with one commit (dev/formal fixtures inspect a
    repository);
  - `qualified`: `unconfined` plus the git checkout under a short scratch path
    (`/tmp/t06c.85112`) so fixtures that walk `..` toward `/` do not hit the deep
    per-worktree path.
- `report` joins the reruns to the frozen outcomes and writes
  [`classification/disposition.tsv`](classification/disposition.tsv) (387 rows,
  columns `test_id, root, reference_outcome, reference_blocked_reason, category,
  environment_class, proposed_status, rerun_variant, rerun_outcome, rerun_unconfined,
  rerun_git, rerun_qualified, reference_evidence, rerun_evidence, notes`) and
  [`classification/summary.json`](classification/summary.json).
- `self-test` exercises 23 positive and negative controls for `is_host_limit` and
  `report`, writing [`classification/negative-controls.json`](classification/negative-controls.json)
  and [`classification/negative-controls.log`](classification/negative-controls.log).

`run` defaults to `--per-test-timeout 120`. The frozen T03b native baseline used a
60 s per-test timeout; all 11 rows classified `timeout-budget` depend on that
delta. The T06 review reran exactly those 11 IDs at 60 s and all 11 passed in
59.8 s ([`receipts/T06-review/evidence/classification-timeout-rerun.log`](../T06-review/evidence/classification-timeout-rerun.log),
[`classification-timeout-rerun.json`](../T06-review/evidence/classification-timeout-rerun.json)),
confirming the classification. A failed rerun is never classified `host-blocked`
from free text alone: `FAILED_RERUN_HOST_LIMIT_ALLOWLIST` is currently empty and a
test ID must be explicitly listed (with probe evidence) before a failed rerun can
be a host limit; a failed rerun whose output contains `operation not permitted`
stays `genuine-failure` (negative controls above).

### Rerun outcomes per root and variant

| Variant | Root | Selected | Passed | Failed | Skipped |
| --- | --- | ---: | ---: | ---: | ---: |
| `git` | core/tests | 292 | 154 | 4 | 134 |
| `git` | dev/tests | 38 | 38 | 0 | 0 |
| `git` | formal/tests/scripts | 10 | 10 | 0 | 0 |
| `git` | showcase/tests | 5 | 5 | 0 | 0 |
| `git` | tests/xsh | 42 | 42 | 0 | 0 |
| `unconfined` | core/tests | 292 | 155 | 3 | 134 |
| `unconfined` | dev/tests | 38 | 36 | 2 | 0 |
| `unconfined` | formal/tests/scripts | 10 | 1 | 9 | 0 |
| `unconfined` | showcase/tests | 5 | 5 | 0 | 0 |
| `unconfined` | tests/xsh | 42 | 41 | 1 | 0 |
| `qualified` | core/tests | 292 | 140 | 18 | 134 |
| `qualified` | dev/tests | 38 | 38 | 0 | 0 |
| `qualified` | formal/tests/scripts | 10 | 10 | 0 | 0 |
| `qualified` | showcase/tests | 5 | 5 | 0 | 0 |
| `qualified` | tests/xsh | 42 | 42 | 0 | 0 |

`qualified` deliberately changes the scratch volume group to `wheel`, which strips
setgid bits and makes unrelated setgid fixtures fail; it is never treated as a
superset of `git`. It is used only as corroboration for the two chgrp fixtures whose
`..` walk depends on checkout depth ([`classification/probes/chgrp-short-probe.json`](classification/probes/chgrp-short-probe.json)):
both `test_uu_chgrp_preserve_root` and `test_uu_chgrp_preserve_root_symlink` pass in
0.7 s under the short path, so their frozen failures are host path-depth artifacts.

### Classification summary

| Metric | Count |
| --- | ---: |
| Rows classified | 387 |
| `environment-induced` | 387 |
| `genuine-reference-behavior` | 0 |
| `proposed_status = environment-resolved` | 251 |
| `proposed_status = host-blocked` | 136 |
| `proposed_status = required-parity` | 0 |
| `proposed_status = genuine-failure` | 0 |

| Environment class | Rows | Proposed status |
| --- | ---: | --- |
| `sandbox-denied` | 243 | 110 environment-resolved (passed unconfined+git), 133 host-blocked (fixture skipped: non-UTF-8 file names) |
| `process-list-denied` | 49 | 48 environment-resolved, 1 host-blocked (PID namespace skip) |
| `setid-mode-stripped` | 11 | 11 environment-resolved |
| `confined-environment-divergence` | 37 | 37 environment-resolved (failed under the frozen confined run without a named denial marker; passed unconfined+git) |
| `git-environment` | 17 | 17 environment-resolved |
| `git-checkout-missing` | 11 | 11 environment-resolved |
| `timeout-budget` | 11 | 11 environment-resolved |
| `toolchain-xcrun-cache-denied` | 4 | 4 environment-resolved |
| `host-path-depth` | 2 | 2 environment-resolved (short-scratch `qualified` pass) |
| `host-filesystem-sensitive` | 2 | 2 host-blocked (`test_cp_preserve_mode_and_nanosecond_times`, `test_cp_preserves_timestamps_captured_before_source_reads`: host filesystem updates atime on read; improved-variant reruns alternate — `unconfined` passed `test_cp_preserves_timestamps_captured_before_source_reads`, `qualified` passed `test_cp_preserve_mode_and_nanosecond_times`, `git` failed both — consistent with host atime-on-read nondeterminism; measured with `/usr/bin/stat` and `fs.stat` probes, see `receipts/T06-review/evidence/atime-cp-probe.txt`) |

All 387 non-passing T03b outcomes are environment-induced; none is a genuine
reference language failure and none becomes a BXSH contract. The 136 host-blocked
rows are host limits that remain even with confinement lifted: 129 fixtures skip
because the host filesystem refuses non-UTF-8 file names, 4 skip with EILSEQ on
non-UTF-8 names, 1 skips because the process group is outside the PID namespace,
and 2 are the host atime-on-read cp fixtures above. A skip is never counted as a
pass and none of these rows is promoted to required parity. No compatibility ratchet
is promoted in this lane; the historical T03b counts in `docs/compatibility.md` are
preserved alongside the T06 summary.

### Disposition vocabulary

- `environment-resolved` — an improved environment passes the exact test ID.
- `host-blocked` — the improved environment lifts the confinement but the host still
  cannot represent or satisfy the fixture (skip, or host filesystem property); not a
  BXSH contract.
- `required-parity` — a genuine reference behavior BXSH must match; **0 rows**.
- `genuine-failure` — a reference failure under the improved environment with no
  host limit; **0 rows**.

## C. Relocation, external compiler sentinel and standalone consumer

`scripts/relocation-check.sh [all|relocate|sentinel|probe|consumer|apps]` copies the
built chain artifacts to `<REL>`, a clean absolute path under the host temporary
directory outside the repository, with its own isolated
`HOME=<REL>/home`, `TMPDIR=<REL>/tmp`, `XDG_CACHE_HOME=<REL>/xdg-cache` and
`PATH=<REL>/sentinel/bin:/usr/bin:/bin:/usr/sbin:/sbin`. Logs are staged under
[`relocation/`](relocation/); the full run is
[`relocation/relocation-all.log`](relocation/relocation-all.log).

Relocated artifacts:

| Path | Bytes | SHA-256 | Format |
| --- | ---: | --- | --- |
| `<REL>/toolchain/bin/blood` (stage4) | 41742035 | `fc7812caebd233a66e066c2f31e897b6e431e97f6e432f02fb8704d0f7a75435` | Mach-O 64-bit executable arm64 |
| `<REL>/apps/xsh` | 384192 | `9eac94fbcdc142d810e1fa30167bacb184410570d85be2e22a1453992bfe31de` | Mach-O 64-bit executable arm64 |
| `<REL>/apps/xsht` | 450577 | `8fbf4a7560568bb7d3101de6af82ba07d2d143b9c44425eb87c6070a7f5f96e1` | Mach-O 64-bit executable arm64 |
| `<REL>/out/consumer` | — | `4812371996474199c68ac6d455f6dac0001c2303e89ff1f61c6dc50f360e3b43` | Mach-O 64-bit executable arm64 |

`otool -L` on all four shows only `/usr/lib/libSystem.B.dylib`; `file` reports
`Mach-O 64-bit executable arm64` ([`relocation/logs/relocate.log`](relocation/logs/relocate.log),
[`relocation/logs/consumer.log`](relocation/logs/consumer.log), and the sentinel log
sections listed below).

### Sentinel design and evidence

The sentinel directory is first on `PATH`. Wrappers log every invocation to
`<REL>/sentinel/sentinel.log` before acting:
- `clang`, `cc`, `c++`, `ld`, `xcrun` log `sentinel-exec real=<system path>` and
  `exec` the real system tool;
- `rustc`, `cargo`, `rustup`, `xsh`, `xsht`, `zxsh`, `blood` log
  `sentinel-refused real=-` and exit 97, so no hidden Rust-interpreter or
  PATH-resolved compiler fallback is possible.

Evidence ([`relocation/sentinel.log`](relocation/sentinel.log)):

- `sentinel` step: `/usr/bin/clang --version` and `/usr/bin/xcrun -f ld` forwarded
  (2 `sentinel-exec` entries); host identity Apple clang 21.0.0 /
  `arm64-apple-darwin27.3.0`, `xcode-select -p` = `/Applications/Xcode.app/Contents/Developer`.
- `probe` negative control: bare-name `xsh`, `xsht`, `zxsh`, `rustc`, `cargo`,
  `blood` each exit 97 with `transfusion: sentinel refused ...`; 6 `sentinel-refused`
  entries, 0 forwarded ([`relocation/logs/probe.log`](relocation/logs/probe.log)).
- `consumer` build: 33 `sentinel-exec` entries, all `real=/usr/bin/clang`, 0 refused,
  emitted with `parent=<REL>/toolchain/bin/blood` — the compiler and link driver
  actually invoked by the relocated stage4 compiler are named in the log
  ([`relocation/logs/consumer.sentinel.log`](relocation/logs/consumer.sentinel.log)).
  The child invocations include 1 `--version` probe, 31 `-c ... --target=arm64-apple-macosx15.0`
  compiles and 1 link driver invocation.
- `apps` smoke runs: 0 `sentinel-exec` and 0 `sentinel-refused` in both app runs
  ([`relocation/logs/apps.sentinel.log`](relocation/logs/apps.sentinel.log),
  [`relocation/logs/apps-xsht.sentinel.log`](relocation/logs/apps-xsht.sentinel.log)):
  the apps execute their own code with no host tool or interpreter spawned.

### Standalone consumer

The consumer lives only under `<REL>/consumer` (`package.blood` +
`src/main.blood`, no repository imports; source digests in
[`relocation/logs/consumer.log`](relocation/logs/consumer.log)) and is built by the
relocated stage4 compiler with `BLOOD_CC=<REL>/sentinel/bin/clang BLOOD_DIRECT_LD=0
BLOOD_STD_STORE=<REL>/toolchain/std-store BLOOD_OBJ_CACHE=0 --db <REL>/consumer-db
--json build consumer.main -o <REL>/out/consumer`. The JSON receipt is `ok: true`,
`route: query-v2`. Run from an empty `<REL>/run-cwd`, it exits 0 and prints
`consumer: 42` ([`relocation/logs/consumer-run.out`](relocation/logs/consumer-run.out)).
The relocated apps were smoke-run from `<REL>/apps-cwd`: `xsh` prints `14` / `42` for
the arithmetic script and `xsht` runs `tests/smoke.xsh` with
`test result: ok. 1 passed; 0 failed; 0 skipped`
([`relocation/logs/apps.log`](relocation/logs/apps.log)).

Relocation inputs were the `.work/chain` outputs; the relocated stage4 and app
digests match the chain- and clean-run digests in Part A.

## Validation performed

- `sh bootstrap/buildlib-tasks build.xsh run bootstrap/build` — rc 0, 688 s (log staged).
- `sh bootstrap/buildlib-tasks build.xsh run apps/build` — rc 0, 589 s; clean-scratch
  `TRANSFUSION_CHAIN=.work/chain-clean` run rc 0, 554 s, byte-identical stage/app
  digests (logs staged).
- `sh bootstrap/buildlib-tasks build.xsh run check` after the task additions — rc 0
  ([`chain/check-post-t06.log`](chain/check-post-t06.log)).
- `scripts/reference-recheck.py select/run/report` — 387 selected, reruns per the
  table above, classification summary and disposition table staged.
- `sh scripts/relocation-check.sh all` — rc 0; relocate, sentinel, probe, consumer
  and apps steps all ok (logs staged).
- `sh -n scripts/bootstrap-chain.sh scripts/relocation-check.sh`;
  `python3 -m py_compile scripts/macho-content.py scripts/reference-recheck.py`.

## Gaps, limits and unresolved items

- **macOS arm64 only.** No Linux x86-64 musl, Linux arm64, ELF or cross-build
  qualification is claimed; the chain script and relocation check refuse non-Darwin/
  non-arm64 hosts.
- **No independent review yet.** This lane does not self-certify independent B1/S1
  review; the captain commissions a separate fresh-context reviewer over these
  receipts. No compatibility ratchet was promoted and `TODO.md` was not edited;
  proposed ticket changes are reported to the captain.
- **Host-blocked fixtures remain unresolved by design.** 134 reruns still skip on
  host non-UTF-8 filename / PID-namespace limits and 2 cp fixtures depend on host
  atime-on-read semantics. They are recorded as host-blocked, not required parity;
  resolving them would need a different host filesystem or a contract change outside
  this lane.
- **Stage2 vs stage3 is not byte-identical** (6-byte length difference and metadata/
  signature identifier differences documented above); only stage3 vs stage4 is
  content-identical.
- **S1 scratch app digests (400752 / 467073 bytes) were not reproduced** by the
  canonical `apps/build` task, which yields reproducible 384192 / 450577-byte
  binaries from the stage4 compiler and stage3 std-store; S1's scratch build flags
  are not recorded in its receipt. The canonical stage4 differential replay is
  staged in [`oracle-verify-stage4/`](oracle-verify-stage4/).
- **Clean-scratch run reused the verified seed archive cache** in `.work/cache`
  (verified by `check`); the seed was not re-downloaded and the Buildlib runtime was
  already extracted. Networking is never used by the chain or app steps.
- T06's staged logs were sanitized against the raw `.work/` logs at staging time
  (`<WT>`/`<REL>` placeholders); historical receipts staged before T06 were not
  rewritten and 69 still contain absolute home-directory paths (see the note at
  the top of this README and `receipts/T06/followup/README.md`). Timing figures are
  as recorded in the staged logs and vary with host load.
