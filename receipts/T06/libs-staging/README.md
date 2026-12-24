# Transfusion-owned library staging for `apps/build`

Scope: **macOS arm64 only** (`aarch64-apple-darwin`), base `main` `767f139`, branch
`lane/libs-wiring`. `scripts/bootstrap-chain.sh` `apps_build_with` now stages every
Transfusion-owned library package under `libs/<name>/` (a real directory containing a
regular `package.blood`) into `.work/chain/apps-ws/libs/<name>` and writes
`Workspace { members: ["libs/*", "bxsh", "bxsht"] }`. Loose files and symlinks under
`libs/` are skipped; a real directory without `package.blood` fails the step. Library
packages are app-side sources, never inputs to the verified dev-build identity
(TRF-38), and `bootstrap/build` (`chain-reproduce` and `chain-*`) is unchanged.

`<WT>` is the per-worktree lane directory and `<COMMON>` is the common checkout root;
raw logs stay in the ignored `.work/`, sanitized copies are committed here. The staging
fixture is [`fixture/`](fixture/) (`package.blood` `3b763f460ae58d6960880c18e508f090b1d83ba0379eece82dc59900c54662e6`,
`src/smoke.blood` `51453af5964952c9c06e5af6ada942fbd576bae0e52714449a931e10aac72c28`).

## Evidence

| Case | Setup | Result | Files |
| --- | --- | --- | --- |
| Positive | `libs/smoke` fixture plus loose `libs/loose.txt`, symlinked dir `libs/linked-dir` and symlinked file `libs/linked-file` | `dev-apps-build` rc 0; workspace `Workspace { members: ["libs/*", "bxsh", "bxsht"] }`; `apps-ws` contains only `bxsh`, `bxsht`, `libs/smoke`, `workspace.blood`; `out/xsh` `9eac94fb…31de`, `out/xsht` `8fbf4a75…f96e1` (canonical) | `positive-workspace.blood` `7b44da70…0e9c`, `positive-apps-ws.txt` `15834b39…fea`, `positive-out-digests.txt` `9ab6e0db…a884`, `positive-build.log` `8f1bbaf6…d5d7` |
| Unsigned / library check + test | Verified store HIT `bc3c0269…c1c7` (identity unchanged by `libs/`); `stage4 --json check` / `--json test smoke` from `apps-ws` | check rc 0, `ok: true`, `packages: ["bxsh", "bxsht", "smoke"]`; test rc 0, `passed: 1`, `failed: 0` | `check.json` `b2a9eb74…14cb`, `test.json` `3d621d56…21db`, `store-entry.txt` `3da1832f…bbe9` |
| Loose-only | `libs/` contains only `loose.txt`, `linked-dir` and `linked-file` | rc 0; workspace stays `Workspace { members: ["bxsh", "bxsht"] }`; `apps-ws` has no `libs/`; outputs canonical `9eac94fb…31de` / `8fbf4a75…f96e1` | `loose-workspace.blood` `efafe9f6…a8717`, `loose-apps-ws.txt` `4e3950e2…5ca`, `loose-out-digests.txt` `9ab6e0db…a884`, `loose-build.log` `8abc4146…de84` |
| Negative | real `libs/broken/` without `package.blood` | rc 1, stderr `chain: libs/broken has no regular package.blood`; no build output | `neg-missing-manifest.err` `59b8f78f…4a8a`, `neg-missing-manifest-rc.txt` `91d957f8…b1d`, `neg-missing-manifest.log` `8a8740db…b416` |

The build and check/test logs contain no host paths. Full canonical chain replay was
not rerun by this change (`bootstrap/build` inputs unchanged); `scripts/bootstrap-chain.sh`
syntax was checked with `sh -n`. ShellCheck reports only pre-existing SC2129 style
advisories in unchanged lines. `libs/` is currently absent from `main`; lanes add
`libs/<name>/package.blood` packages.
