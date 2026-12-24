# Buildlib adoption (macOS arm64 bootstrap pass)

## Base revision and entrypoints

| Item | Value |
| --- | --- |
| Base branch / commit | `campaign/macos-arm64` at `04b7711` (after `70b0f75` vendored the approved launcher) |
| Task entrypoint | `sh bootstrap/buildlib-tasks build.xsh TASK-ARGS...` |
| Compatible wrapper | `make TASK` → the same launcher |
| Bootstrap files | `bootstrap/buildlib-tasks` and `bootstrap/buildlib-tasks.lock`, copied verbatim from Stuff `fleet/policy/buildlib-bootstrap/` at `cbd0cfa3fd747afae1bcfc112287d5aa7a86f4e4` |
| Approved Buildlib setup action | `c15befa75a744f5b6f6e3b48de2b0691a8894096` (v0.16.1) |

The repository previously had no task runner at all; this adoption adds the single local/CI task
path rather than replacing a bespoke implementation. `build.xsh` is the only entrypoint that uses
Buildlib; `Makefile` and the shell scripts under `scripts/` are plain wrappers/checks so `check`
still works if the launcher itself is being audited.

## Buildlib APIs used

- `task_runner` (entry script): `Catalog`, `Step`, `Task`, `Action.Argv`, `execute`, `run_cli`,
  `reraise` and the signal-hook pattern from Buildlib's own `scripts/tasks.xsh`. `task_runner`
  pulls in `check_graph` for readiness/scheduling: steps declare `needs`, exclusive `resources`
  and `effects` (`network`, `write`, `delete`), and a failed step blocks its dependents.
- The approved `bootstrap/buildlib-tasks` launcher resolves the pinned Buildlib XSH archive
  `release-ae5fd61a0425ddd345f3145f86882a5a5496db67` and its pinned modules — `task_runner`,
  `check_graph`, `readiness`, `safe_extract`, `tool_cache`/`tool_install`/`tool_lock`, `macho_file`,
  and the rest of the 29 module lock rows — under
  `${XDG_CACHE_HOME:-$HOME/.cache}/buildlib-xsh`, verifying every size and SHA-256.
- `scripts/bootstrap-macho.xsh` (T02a evidence) imports the shipped `macho_file` module through
  `XSH_MODULE_PATH` set to the verified extracted library directory; it is run by the pinned
  runtime, never a system interpreter.

No Buildlib HEAD code is used and no module is vendored into the repository.

## Catalog

`build.xsh` exposes the roadmap task names:

| Task | Status in this pass |
| --- | --- |
| `bootstrap/acquire` | Implemented: verifies or explicitly fetches the pinned macOS arm64 Blood seed into the isolated cache (effect `network`, `write`) |
| `bootstrap/build` | Implemented: explicit full-chain qualification from the locked seed through the Stage-2 gate to stage4 with isolated stores under `.work/chain`; never reads the dev store (`scripts/bootstrap-chain.sh`) |
| `apps/build` | Implemented: verified shared dev-store fast path for `bxsh.main -> out/xsh` and `bxsht.main -> out/xsht`; on cold/miss/tamper/changed identity it runs the full chain, verifies and seals the stage4 compiler + sealed stage3 std-store, then builds from the sealed entry |
| `apps/dev-store` | Implemented: verify the shared dev-store entry for the current input identity without building; exits nonzero when missing or not matching the pinned digests |
| `check` | Implemented: vendored bootstrap pins, lock contents, pristine source manifest and cached seed size/SHA-256 (`scripts/bootstrap-check.sh`) |
| `lint`, `test-unit`, `graph`, `export-check`, `parity`, `progress`, `frontier`, `qualify`, `bench`, `refresh-plan`, `refresh-verify`, `dist` | Visible nonzero failure: each runs `scripts/bootstrap-unimplemented.sh TASK` and exits 78. None reports a pass. |

## Migration proof (macOS arm64)

1. **Cold acquisition (once, explicit).** With an empty `.work/cache` and
   `XDG_CACHE_HOME=$PWD/.work/cache`, the first launcher run downloaded the pinned runtime
   (23018960 bytes) and XSH archive (252057 bytes) after verifying their locks, extracted the 29
   modules with the pinned runtime, and verified every module digest. Recorded output:
   `receipts/T00/cold-acquire-xsh.log` (raw launcher stderr in `receipts/T00/cold-acquire-xsh.stderr.log`). The runtime published in the cache hashes to
   `1fecd069bede57f300da0ce26d420f99d585a4b3609beaa82bafad41c0987cdb`, the archive digest is
   `8d13add50dd03f00334c9830f4a6b30641ebfb82aa6c59693b7cbad0878764d0`, and the extracted module
   directory is `.work/cache/buildlib-xsh/buildlib-8d13add5…/`.
2. **Warm offline run.** With the same cache and network denied by
   `/usr/bin/sandbox-exec -p '(version 1)(allow default)(deny network*)'`, `tasks --json`,
   `plan check --json`, `run check`, `run bootstrap/acquire` and the unimplemented-task refusal all
   run from the verified cache with no network access. Recorded output:
   `receipts/T00/warm-offline.log` and `receipts/T00/tasks.json`/`plan-check.json`.
3. **Failure propagation.** `run lint` (and the other unimplemented tasks) exits 78 through
   `task_runner`, proving a task cannot fake a pass. Recorded output:
   `receipts/T00/negative-controls.log`.
4. **Checksum rejection.** `bootstrap/acquire` verifies the cached seed by byte count and SHA-256
   and refuses a missing or altered archive (`scripts/acquire-seed.sh`); `check` re-verifies the
   same values and the pristine source manifest.
5. **No fallback interpreter.** The launcher uses only the verified native
   `aarch64-apple-darwin` XSH runtime; `build.xsh` runs under that runtime. Python 3.9.6 exists on
   the host but is not called by the launcher, the catalog or the receipts path.

## Stuff enrollment / catalog change needed (not applied here)

Stuff is read-only for this lane. After this branch lands on the default branch, the fleet
enrollment change needed in `laputa-systems/stuff` is:

1. `fleet/policy/buildlib.toml`: enroll the repository with the vendored bootstrap and the XSH
   task catalog entrypoint:
   ```toml
   [enrolled."laputa-systems/transfusion"]
   entrypoints = ["build.xsh"]
   tasks = true
   ```
2. `fleet/catalog.toml`: admit the repository to the catalog with a `[policy]` row and a
   `[repos."laputa-systems"]` tag row, e.g.
   ```toml
   [policy."laputa-systems/transfusion"]
   tier = 2
   standing = "campaign-led"
   ```
   and under `[repos."laputa-systems"]`:
   ```toml
   transfusion = ["build", "xsh", "macos"]
   ```
   (adjust tags/tier to the owner's admission decision).
3. No `fleet/policy/buildlib-bootstrap/` change is needed: this repository copies the approved
   `buildlib-tasks` and `buildlib-tasks.lock` verbatim. If the owner instead wants the Python
   wheel/shim path, that is a later adoption and needs `pyproject.toml`/`uv.lock` pins, which this
   pass deliberately does not add.

## CI

Ordinary pull-request and push CI (`.github/workflows/ci.yml`) runs on the fleet's
`ubuntu-26.04-arm` runner and never waits for `xcode-27`. The approved launcher selects the
pinned `aarch64-unknown-linux-musl` Buildlib XSH runtime from `bootstrap/buildlib-tasks.lock`
(`RUNNER_TEMP/buildlib-xsh` isolates the cache per job), and the job runs the same single task
path: cold `tasks --json`, `run bootstrap/acquire` (verifies or explicitly acquires the pinned
macOS arm64 seed archive bytes; platform-independent download and SHA-256 check) and
`run check` (vendored pins, locks, pristine source manifest, no tracked store). These are
repository bootstrap checks, not Linux Blood execution or qualification: Linux x86-64 musl and
Linux arm64 compiler qualification remain deferred by the roadmap scope decision.

macOS arm64 checks are opt-in before release (fleet contract): `.github/workflows/macos-bootstrap.yml`
is `workflow_dispatch`-only and runs the same task path, including the isolated seed cache, on
the `xcode-27` runner. Both workflows pin `actions/checkout` to the approved commit SHA.
