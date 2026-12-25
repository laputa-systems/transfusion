# SUPERSEDED: candidate apps/libs refresh from main edd3238 (retained for history)

The first candidate stage4 replay used `.work/candidate/root` with an apps/libs snapshot copied
from before `origin/main` `349420c` (TRF-27). That was stale: `apps/bxsh/src/bxsht_runner.blood`
was 5,492 B vs 28,614 B on main; `apps/bxsh/src/api_data.blood`, `libs/formats/` and `libs/proc/`
were missing. The stale replay receipts are retained under `../oracle-stale-apps/` and
`../frontier-stale-apps/`.

## Refresh

Source: main checkout `git -C <main> rev-parse HEAD` =
`edd3238b26a076a353a463d41df2b535c0707299` (`docs(todo): close TRF-43 after corpus P0 intake and unblock TRF-44`).
The main working tree was clean; `apps/bxsh`, `apps/bxsht`, `libs` were exported with
`git -C <main> archive HEAD apps/bxsh apps/bxsht libs | tar -x -C .work/candidate/root` and
verified equal to the main checkout (`diff -rq` rc 0 for `apps` and `libs`).

- `main-head.txt` — main HEAD commit.
- `stale-apps-source-sha256.tsv` — 115 files previously under `.work/candidate/root/{apps/bxsh,apps/bxsht,libs}` with byte size and sha256.
- `current-apps-source-sha256.tsv` — 120 refreshed files with byte size and sha256 (includes `apps/bxsh/src/*`, `apps/bxsht/src/*`, `apps/bxsh/package.blood`, `apps/bxsht/package.blood`, and `libs/*`).
- Changed paths vs stale: added `apps/bxsh/src/api_data.blood` (189203 B, sha256 `a42d74d1...`), `libs/formats/{package.blood,regex.blood}`, `libs/proc/{package.blood,proc.blood}`; changed `apps/bxsh/src/bxsht_runner.blood` 5492 B → 28614 B (sha256 `6104d74e...` → `355bb386...`).

## Rebuild (candidate stage4, isolated)

```sh
TRANSFUSION_CHAIN=<WT>/.work/candidate/chain \
TRANSFUSION_CACHE=<WT>/.work/candidate/cache \
TRANSFUSION_TMP=<WT>/.work/candidate/tmp \
sh <WT>/.work/candidate/root/scripts/bootstrap-chain.sh apps-build
```

- Workspace staged by the chain: `Workspace { members: ["libs/*", "bxsh", "bxsht"] }` with 9 lib packages (bytes, collections, formats, fsroot, hash, numeric, proc, time, unicode).
- Compiler: candidate stage4 `c3ee21e946aedfb12469d5bb210bc942593ff98e915c6a04df65faba6e66e348`, `BLOOD_STD_STORE=<WT>/.work/candidate/chain/std-store-stage3`, `BLOOD_OBJ_CACHE=0`.
- Result: rc=0; xsh build 6 s, xsht build 11 s (log `apps-build.log`).
- New binaries (`binary-digests.txt`, 2026-12-25T16:27:40Z):
  - `out/xsh` sha256 `5cec3645e43eab8ba1fbbd0bc193476e897d964c5fb519023d975b01d1049bce`, 517952 B (byte-identical to the pre-refresh build; xsh sources did not change)
  - `out/xsht` sha256 `9a020d08ab37ed1f29edcc03a7f9b3c9fd51e8e3310b9d386cf962c658c76ef1`, 832241 B (was `8c67e4d4...`, 584369 B)
- Both Mach-O arm64, only `/usr/lib/libSystem.B.dylib`, `pie true`, `minos 15.0`, `sdk 27.2`, `codesign_valid true`.

The candidate compiler built current main apps without errors; oracle and frontier replays on these binaries are under `../oracle/` and `../frontier/`.
