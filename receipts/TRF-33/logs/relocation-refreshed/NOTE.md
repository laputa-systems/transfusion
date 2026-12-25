# Refreshed relocation check notes (ce669e9 apps)

Rerun on the ce669e9-apps candidate toolchain (`stage4` `c3ee21e9...`, `apps/xsh` `de22ff6f...`,
`apps/xsht` `b00f6fab...`, `std-store-stage3` `76653b87...`) using `scripts/relocation-check.sh all`
with `TRANSFUSION_CHAIN=<WT>/.work/candidate/chain`, `TRANSFUSION_RELOC=<REL>` outside the repo.
Logs here are sanitized (`<REL>`, `<WT>`); `logs/relocation-edd3238/` and
`logs/relocation-attempt/` retain earlier runs.

Results:
- `relocate` OK: relocated toolchain/apps binaries match digests (`blood` `c3ee21e9...`, `xsh` `de22ff6f...`, `xsht` `b00f6fab...`); `blood --version` = `blood 0.0.22 (#cb4d6d9f, store vintage #7efeac89)`.
- `sentinel` OK: forwarding `clang cc c++ ld xcrun`, refusing `rustc cargo rustup xsh xsht zxsh blood`.
- `probe` OK: all six bare-name forbidden interpreters/PATH compilers refused with exit 97 (`probe.log`); sentinel log has 6 refusals, all from these intentional controls.
- `consumer` OK: standalone consumer built with relocated `blood` + relocated std-store + sentinel clang (27 forwarded, 0 refused) and ran `consumer: 42` (`consumer.log`, `consumer-build.json`, `consumer-run.out`).
- `apps` xsh smoke OK: `arith.xsh` printed `14` and `42` (`apps-xsh.out`).
- `apps` xsht smoke: the shared script's bare `xsht` invocation prints current main xsht help (`xsht 0.0.1`, TRF-27 CLI; `apps-xsht.out`) because main's xsht expects an explicit subcommand. The script asserts the old bare-run `1 passed` line and stops there (`relocation_rc=1`); `scripts/relocation-check.sh` was not edited in this lane (shared scripts are untouched). Manual `xsht test` in the relocated `apps-cwd` with the same isolated environment passed: `running 1 tests / tests/smoke.xsh::smoke_adds ... ok / test result: ok. 1 passed; 0 failed; 0 skipped` (`apps-xsht-test.out`, rc 0).
