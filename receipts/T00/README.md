# T00 — fleet bootstrap and task wiring (macOS arm64)

Host: macOS 27.3 (26C62), Apple M5 Max arm64, aarch64-apple-darwin.
Worktree: `.work/wt/bootstrap` on branch `lane/bootstrap` (base `campaign/macos-arm64` @ 04b7711).
Scope note: Linux x86-64 musl and Linux arm64 are deferred this pass; nothing here claims Linux.

## Deliverables

| Path | Purpose |
| --- | --- |
| `bootstrap/buildlib-tasks`, `bootstrap/buildlib-tasks.lock` | Vendored approved Buildlib bootstrap (unmodified) |
| `buildlib.toml` | Buildlib project config |
| `build.xsh` | Task catalog runnable through `bootstrap/buildlib-tasks` |
| `Makefile` | Thin local wrapper over `sh bootstrap/buildlib-tasks build.xsh run <task>` |
| `scripts/acquire-seed.sh` | Explicit seed acquisition + size/sha256 verification into isolated cache |
| `scripts/bootstrap-check.sh` | Layout/pin/lock/manifest verification (`check` task) |
| `scripts/bootstrap-unimplemented.sh` | Visible nonzero refusal for unimplemented tasks (exit 78) |
| `locks/blood.json` | Blood source/seed pins and seed digest |
| `docs/buildlib-adoption.md` | Fleet enrollment / catalog change needed in Stuff |
| `.github/workflows/ci.yml` | Ordinary CI on `ubuntu-26.04-arm`: same single task path, never waits for `xcode-27` |
| `.github/workflows/macos-bootstrap.yml` | Opt-in `workflow_dispatch` macOS arm64 checks on `xcode-27` |

Vendored pins verified (sha256):
- `bootstrap/buildlib-tasks` = `414f5b44ba6c546fa7b5490f00bda1b2198b6ea308f6e2005bf01531ba4fd3ad`
- `bootstrap/buildlib-tasks.lock` = `8ac4c5801165e46c56bce9bf444c9766c7e57cafd14c6550edfbcd1b5cc0d345`

Approved inputs (never Buildlib HEAD; unchanged from roadmap pin):
- Buildlib bootstrap setup action `c15befa75a744f5b6f6e3b48de2b0691a8894096` (v0.16.1)
- Buildlib XSH archive `release-ae5fd61a0425ddd345f3145f86882a5a5496db67` (252057 bytes, sha256 `8d13add50dd03f00334c9830f4a6b30641ebfb82aa6c59693b7cbad0878764d0`)
- Bootstrap XSH `release-88bad0d59cdda37b04ee8ba4f6c0cccbb165cc59` (aarch64-apple-darwin runtime 23018960 bytes, sha256 `1fecd069bede57f300da0ce26d420f99d585a4b3609beaa82bafad41c0987cdb`)

## Task catalog

Single task path: `sh bootstrap/buildlib-tasks build.xsh <subcommand>` (or `make <task>`).
Exposed tasks (roadmap list): `bootstrap/acquire`, `check`, `lint`, `test-unit`, `graph`,
`export-check`, `parity`, `progress`, `frontier`, `qualify`, `bench`,
`refresh-plan`, `refresh-verify`, `dist`.

Implemented now: `bootstrap/acquire` (verify or explicitly acquire pinned seed into isolated
`.work/cache/seed/`), `check` (vendored pins, locks, source manifest, isolated cache).
Every other task runs `scripts/bootstrap-unimplemented.sh` and exits 78 with a clear message;
none fakes a pass.

The catalog uses the shipped Buildlib XSH `task_runner` module (from the approved archive):
`task_runner.Catalog/Step/Task`, `task_runner.execute`, `task_runner.run_cli`,
`task_runner.reraise`.

## Evidence (commands and exit codes)

All commands run from `.work/wt/bootstrap` with `XDG_CACHE_HOME="$PWD/.work/cache"`
and `TMPDIR="$PWD/.work/tmp"` so stores are isolated per worktree.

1. Cold catalog run (one-time explicit acquisition of the approved XSH runtime + archive):
   `sh bootstrap/buildlib-tasks build.xsh tasks --json` → exit 0.
   Evidence: `receipts/T00/cold-acquire-xsh.log`, raw curl stderr in
   `receipts/T00/cold-acquire-xsh.stderr.log`.
   Cached runtime sha256/size match the lock; 29 extracted modules match the 29
   `module` records in `bootstrap/buildlib-tasks.lock`.
2. Warm offline runs (network denied by `sandbox-exec -p '(version 1)(allow default)(deny network*)'`):
   - `run check` → exit 0, `receipts/T00/run-check.log` (all PASS lines for pins/locks/manifest/cache)
   - `run bootstrap/acquire` → exit 0, `receipts/T00/run-acquire.log` (seed verified, no fetch because cache populated)
   - `tasks --json` + `plan check --json` → exit 0, `receipts/T00/warm-offline.log`
3. Negative controls (`receipts/T00/negative-controls.log`):
   - sandboxed `curl https://api.github.com/` → exit 6 (network actually denied)
   - `run lint`, `run test-unit` → exit 78 (visible refusal)
   - `run bogus` → exit 2 (unknown task)

Catalog listings: `receipts/T00/tasks.json`, `receipts/T00/plan-check.json`.

## Open items / notes

- Stuff enrollment/catalog change is recorded in `docs/buildlib-adoption.md`; Stuff was not edited.
- `docs/buildlib-adoption.md` also records the fleet CI expectation.
