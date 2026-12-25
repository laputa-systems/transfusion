# Refreshed relocation check notes

Rerun on the current-apps candidate toolchain (`stage4` `c3ee21e9...`, `apps/xsh` `5cec3645...`,
`apps/xsht` `9a020d08...`, `std-store-stage3` `76653b87...`) using `scripts/relocation-check.sh all`
with `TRANSFUSION_CHAIN=<WT>/.work/candidate/chain`, `TRANSFUSION_RELOC=<REL>` outside the repo.
Logs here are sanitized (`<REL>`, `<WT>`); `logs/relocation-attempt/` retains the earlier pre-refresh
run.

Results:
- `relocate` OK: relocated toolchain/apps binaries match digests; `blood --version` = `blood 0.0.22 (#cb4d6d9f, store vintage #7efeac89)`.
- `sentinel` OK: forwarding `clang cc c++ ld xcrun`, refusing `rustc cargo rustup xsh xsht zxsh blood`.
- `probe` OK: all six bare-name forbidden interpreters/PATH compilers refused with exit 97 (`probe.log`).
- `consumer` OK: standalone consumer built with relocated `blood` + relocated std-store + sentinel clang (27 forwarded, 0 refused) and ran `consumer: 42` (`consumer.log`, `consumer-build.json`, `consumer-run.out`).
- `apps` xsh smoke OK: `arith.xsh` printed `14` and `42` (`apps-xsh.out`).
- `apps` xsht smoke: the shared script's bare `xsht` invocation now prints current main xsht's help (`xsht 0.0.1`, TRF-27 CLI; `apps-xsht.out`) because main's xsht expects an explicit subcommand. The script asserts the old bare-run `1 passed` line and stops there; `scripts/relocation-check.sh` was not edited in this lane (shared scripts are untouched). Manual `xsht test` in the relocated `apps-cwd` with the same isolated environment passed: `running 1 tests / tests/smoke.xsh::smoke_adds ... ok / test result: ok. 1 passed; 0 failed; 0 skipped` (`apps-xsht-test.out`, rc 0). No forbidden interpreter ran; `sentinel/sentinel.log` has 6 refusals, all from the intentional `probe` negative controls.
