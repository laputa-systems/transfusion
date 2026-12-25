# Candidate apps/libs refresh from main ce669e9 (current replay)

Supersedes the earlier `../apps-refreshed-edd3238/` snapshot. Main advanced from `edd3238`
through #26 x10cli, #27 exact-id fix, #28 formats, #29 checker prelude, #30 xsht options,
#31 baseline ratchet (protected 149), #32 frontier-parse and #33 protected checker fix, so the
`edd3238` replay's `refused/diagnostic` distribution was the PR #20 regression and is retained
only as history (`../oracle-edd3238/`, `../frontier-edd3238/`). The pre-TRF-27 stale replay
remains in `../oracle-stale-apps/` and `../frontier-stale-apps/`.

## Refresh

Source: main checkout `git -C <main> rev-parse HEAD` =
`ce669e9d85e79ebfc2dc0033254d86598f4873a7` (`fix(bxsh): restore protected checker outcomes (#33)`),
recorded in `main-head.txt`. Main working tree clean; `apps/bxsh`, `apps/bxsht`, `libs` exported
with `git -C <main> archive HEAD apps/bxsh apps/bxsht libs | tar -x -C .work/candidate/root`
and verified equal to main (`diff -rq` rc 0 for `apps` and `libs`).

- `previous-edd3238-apps-source-sha256.tsv` — 120 files from the previous `edd3238` refresh.
- `current-apps-source-sha256.tsv` — 170 files now in `.work/candidate/root/{apps/bxsh,apps/bxsht,libs}` with byte size and sha256 (includes `apps/bxsh/src/*`, `apps/bxsht/src/*`, `apps/bxsh/package.blood`, `apps/bxsht/package.blood`, `libs/*`).
- 62 paths differ vs `edd3238`. New app sources: `apps/bxsh/src/x10cli_args.blood` (8976 B, sha256 `97cddfdd...`); changed: `bxsht_runner.blood` 28614→39384 B (`2302ad5c...`), `checker.blood` 59202→92352 B (`969cbda1...`), `core.blood` 30418→36848 B (`71e1810a...`), `lexer.blood` 26712→30888 B (`831bc086...`), `loader.blood` 5015→9607 B (`e52c69ef...`), `lower.blood` 22971→27170 B (`a46621e1...`), `main.blood` 1879→3809 B (`abaa7ec5...`), `parser.blood` 84072→138207 B (`fb80e09b...`); new tests `frontier_check_contract_tests.blood`, `frontier_parse_tests.blood`, `x10cli_tests.blood`, `xsht_options_tests.blood`, `xsht_selection_tests.blood`; new `libs/formats/{ini,json,table}.blood`; parity cases and `x10cli-selection.tsv`; `apps/bxsh/compat/frontier/{baseline.json,frontier.tsv.gz,passing.txt,summary.json}` advanced to protected 149 (`baseline.json` sha256 `f0c60852cc82448c512d4ed0b7bcd7088daabdfc49509801a1a3881157ed0076`).

## Rebuild (candidate stage4, isolated)

```sh
TRANSFUSION_CHAIN=<WT>/.work/candidate/chain \
TRANSFUSION_CACHE=<WT>/.work/candidate/cache \
TRANSFUSION_TMP=<WT>/.work/candidate/tmp \
sh <WT>/.work/candidate/root/scripts/bootstrap-chain.sh apps-build
```

- Workspace `Workspace { members: ["libs/*", "bxsh", "bxsht"] }`, 9 lib packages.
- Compiler: candidate stage4 `c3ee21e946aedfb12469d5bb210bc942593ff98e915c6a04df65faba6e66e348`, `BLOOD_STD_STORE=<WT>/.work/candidate/chain/std-store-stage3`, `BLOOD_OBJ_CACHE=0`.
- Result rc=0; xsh build 7 s, xsht build 7 s (`apps-build.log`); candidate stage4 compiled current main apps without diagnostics.
- New binaries (`binary-digests.txt`, 2026-12-25T18:19:20Z):
  - `out/xsh` sha256 `de22ff6fd8a6a599fe37eead01b1e278868fa156e24b244627538791fd5d26e6`, 699936 B
  - `out/xsht` sha256 `b00f6fabcc1dd34838d8f51ed721bcc012e345c2cd33ed229bffe2f6851d131e`, 964785 B
- Both Mach-O arm64, only `/usr/lib/libSystem.B.dylib`, `pie true`, `minos 15.0`, `sdk 27.2`, `codesign_valid true`.

Oracle and frontier replays on these binaries are under `../oracle/` and `../frontier/`.
