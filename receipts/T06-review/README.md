# T06 independent review (TRF-9)

**Verdict: PASS WITH FINDINGS**

**Reviewed revision:** `main` at `f8c09fa` (`feat(t06): reproducible bootstrap/apps tasks,
reference disposition and relocation evidence (#3)`), worktree `review`, branch `lane/review`.
**Host:** macOS arm64 (Darwin 27.3.0, product version 27.3), Apple M5 Max, locked toolchain
`nightly-2026-11-09-aarch64-apple-darwin`.
**Pins:** Blood `v0.0.19` seed `121604720` bytes
`7cbb55dae59d7224e2d1fb1c6a204a4d360105c258f7a8a0e463637ced922128`; XSH reference
`6aa5a740ab1fb218bad6ec161c96edbfda9d99c8`; foundation `88c37ad65c5261e6b0ca11ace62347496119a425`.

This review was performed fresh from the receipts and the checked-out chains only. No
product source, production XSH source, pin, lock, `upstream/blood` file, `build.xsh` task,
`apps/bxsh` source or `TODO.md` was modified. No BPOZ source was read or copied. No
compatibility ratchet was promoted. The only repository additions are the files under
`receipts/T06-review/`.

The verdict is **PASS WITH FINDINGS**: every checkable T06 acceptance claim reproduced,
including the full B1 chain and apps digests, the T04 ownership probes, the relocation /
sentinel / consumer checks, the reference disposition classification, and a full 7-case
S1 differential replay against the canonical stage4-built binaries. No product-integrity
defect was found. The findings are verification-tooling robustness (F1), evidence handoff
completeness (F2), and receipt/documentation hygiene (F3–F6), plus one P1 steering note
(F7). None is a T06 gate blocker.

All paths below are sanitized: `<WT>` is the review worktree, `<REL>` the relocated scratch
tree under the host temporary directory, `<RUN>` an oracle run directory, `<TMP>` the host
temporary directory.

## Reproduced checks

### A1. Seed acquisition and B1 bootstrap chain

| Command | Exit | Result |
| --- | ---: | --- |
| `sh bootstrap/buildlib-tasks build.xsh run bootstrap/acquire` | 0 | verified cached seed `121604720` B, sha256 `7cbb55dae59d7224e2d1fb1c6a204a4d360105c258f7a8a0e463637ced922128` (matches `locks/blood.json` `archive_size` / `archive_sha256`); evidence `evidence/bootstrap-acquire.log` |
| `sh bootstrap/buildlib-tasks build.xsh run bootstrap/build` | 0 | 19 `rc=0` step lines, sum of recorded `elapsed=` fields 670 s (13 unique steps; T06 README recorded 688 s, load-dependent); output digests below match T06 README `receipts/T06/README.md:122-127` exactly; evidence `evidence/bootstrap-build.log`, `evidence/chain-digests.txt` |

Every stage binary is `Mach-O 64-bit executable arm64` linking only
`/usr/lib/libSystem.B.dylib (compatibility version 1.0.0, current version 1359.40.3)`
(`evidence/chain-file-otool.txt`).

| Artifact | Bytes | Raw SHA-256 | Normalized SHA-256 | Content SHA-256 |
| --- | ---: | --- | --- | --- |
| `stage1` | 101166851 | `17fd7b6dccc6b632b84f5ba735c62d11ed593867009902d8e6e5f55b068be70c` | `7c2dd70263328c5ac7ad2dc44a07ce909cef2692dd868230bafd39329b9876b0` | `30dd576965d0417eeff055a32d66521cec13516ad24a670a0057bfb779832d12` |
| `k2/blood-stage2` | 41742041 | `0577e82d6737d4382636121393806bc11878c438d16af9dc3946bc217f235df0` | `0eb60a1fa525ce36e4128fa79fdfe17315835909fa58069752d1f5df2bbc5c58` | `fb1fdcdca736caaf2442e7021fa051fd1fe63d8296e6112242c902a0d7983f2a` |
| `stage3` | 41742035 | `dc15d7b97f9bcb880e17801fffe954809796992ae91091d446ae8307f6413ce4` | `68f21fa7fa6969e2681a30f6670e32dd82e6a40ed88bef761abdf27063678a79` | `894f69e5af29b0954a551412ad005b0e5fc8ed4e3a57b0581a1d5df018331f9f` |
| `stage4` | 41742035 | `fc7812caebd233a66e066c2f31e897b6e431e97f6e432f02fb8704d0f7a75435` | `68f21fa7fa6969e2681a30f6670e32dd82e6a40ed88bef761abdf27063678a79` | `894f69e5af29b0954a551412ad005b0e5fc8ed4e3a57b0581a1d5df018331f9f` |
| `out/xsh` (`bxsh.main`) | 384192 | `9eac94fbcdc142d810e1fa30167bacb184410570d85be2e22a1453992bfe31de` | `cbf8564410403127bcef359976400cb696aefff433ac37470a02d70ae8b683bd` | `7618011e1bb5388cac77c967acd9ed06551eb85cae9887ae235f09658ba472c0` |
| `out/xsht` (`bxsht.main`) | 450577 | `8fbf4a7560568bb7d3101de6af82ba07d2d143b9c44425eb87c6070a7f5f96e1` | `e9f65b457486239796e4fe2aa233d3cdb7ff38344eb73f8949466dcf0e5cc406` | `ffee6f456bab00db38d7600d3c95e84c3738515defddcd2db188c738724321f8` |

`python3 scripts/macho-content.py --require-identical stage3 stage4` → exit 0,
`PASS identical content bytes (41742035 bytes)` (`evidence/macho-stage3-vs-stage4.txt`).
Raw bytes still differ in 49 positions (LC_UUID, timestamps, signature metadata);
`evidence/macho-byte-diff.txt`.

**Stage2 vs stage3 disclosure is accurate.** Sizes are `41742041` vs `41742035` (6-byte
difference), normalized and content digests differ, and 322,316 bytes differ inside the
common prefix (`evidence/macho-stage2-vs-stage3-detail.txt`, `evidence/macho-byte-diff.txt`).
The embedded code-signature identifier is `blood-stage2` (12 chars) in stage2 and `stage3`
(6 chars) in stage3, both at offset `41418444`; stage4 has 6-char `stage4` at the same
offset (`evidence/macho-identifier-check.txt`). This corroborates T06's explanation for
the 6-byte length delta. T06 makes no determinism claim for stage2 vs stage3
(`receipts/T06/README.md:145-150`), and this review does not either.

### A2. Canonical apps build

`sh bootstrap/buildlib-tasks build.xsh run apps/build` → exit 0; 21 `rc=0` lines, sum of
recorded `elapsed=` fields 515 s (13 chain steps plus the 2 s `apps-build` step; T06 README
recorded 589 s). `out/xsh` and `out/xsht` equal the table above; the `apps-build` JSON
receipts report `ok: true`, `route: query-v2` (`evidence/apps-build.log`,
`evidence/apps-build.rc`).

### A3. Repository check task and bootstrap check

| Command | Exit | Result |
| --- | ---: | --- |
| `sh bootstrap/buildlib-tasks build.xsh run check` | 0 | `check: OK`, real 4.30 s (`evidence/check-task.log`, `evidence/check.log`) |
| `sh scripts/bootstrap-check.sh` | 0 | `CHECK_RC=0`, real 3.25 s; launcher sha256 `414f5b44ba6c546fa7b5490f00bda1b2198b6ea308f6e2005bf01531ba4fd3ad`, lock sha256 `8ac4c5801165e46c56bce9bf444c9766c7e57cafd14c6550edfbcd1b5cc0d345`, upstream/blood 6994 files |

### A4. Pinned reference rebuild

Source `git archive 6aa5a740ab1fb218bad6ec161c96edbfda9d99c8` extracted read-only under
`<WT>/.work/xsh-ref`; three subcommands in `scripts/oracle.py` build-receipt / verify text.
Raw build (`RUSTC_WRAPPER="" cargo build --locked --offline --profile verification
--target aarch64-apple-darwin -p xsh -p xsht --bin xsh --bin xsht`):

| Binary | Bytes | SHA-256 | Matches pin |
| --- | ---: | --- | --- |
| `xsh` | 48232880 | `8e73634a55cc904b7373f4cebe94939064c84646c6436ae6e8dfac010259352c` | `receipts/oracle/build/reference-build.json`, T06, T03b |
| `xsht` | 57352688 | `8e283d2be24ab41e2c4bc2ed97039bfe984a869a0e83be0e69e8179a3eaecce7` | same |
| `xsh-test-helper` | 517872 | `cfac5478257d511edf3b2989cf3940d8f1f5bed121700acda6716e73bbd39722` | same |

The helper was rebuilt separately: with the ambient Cargo wrapper (kache) it hashed
`165b2ac378557ff40818177617ffdac839a9a443e8d8984d9cf2fbcdb993d5db` (wrong, see F4); with
`RUSTC_WRAPPER=""` it took 3m10.752 s and matched `cfac5478…`. Evidence
`evidence/reference-build.md`, `evidence/reference-binaries.txt`.

### A5. Full 7-case S1 differential suite against the canonical stage4 binaries

Command (absolute scratch):

```sh
python3 scripts/oracle.py verify \
  --reference-dir <WT>/.work/review/refbin \
  --candidate-dir <WT>/.work/chain/out \
  --reference-record apps/bxsh/compat/reference/reference-set.json \
  --build-record receipts/oracle/build/reference-build.json \
  --receipt-dir receipts/T06-review/evidence/oracle-verify-stage4 \
  --path-receipts-dir receipts/T06-review/evidence/oracle-verify-stage4/path \
  --scratch <WT>/.work/review/verify-stage4-final \
  --out receipts/T06-review/evidence/oracle-verify-stage4.json
```

Host paths in the written receipts were then sanitized in place to the `<WT>`, `<RUN>` and
`<TMP>` placeholders (case receipts' `runtime.run_dir` values read
`<WT>/.work/review/verify-stage4-final/...`). Result: exit 0,
`pass: true`, `problems: []`, `verdict_counts {"match": 7}`.
Pins in the receipt: target `6aa5a740ab1fb218bad6ec161c96edbfda9d99c8`, foundation
`88c37ad65c5261e6b0ca11ace62347496119a425`; `selection_sha256`
`e8f0d19990897e65fc36269cbd0348c7f2b495c49fea3955ee03e286d878f0da`;
`reference_build_sha256` `c359af5a1b74401121dfb24447846c2f87b1f6c5ecf431bdb7c13a318cbcab39`;
`reference_record_sha256` `fbc1c24e19f0301a1f32eb55a02e326ce74085b3f1b8c54832d69dc2d6f683e2`.
Candidate binaries are exactly the canonical `apps/build` outputs (`xsh`
`9eac94fb…e31de`, 384,192 B; `xsht` `8fbf4a75…f96e1`, 450,577 B), confirmed in each
candidate receipt's `path_selection` and `binary` fields. Paired receipts are under
`evidence/oracle-verify-stage4/cases/{reference,candidate}/` (14 files) and summarized in
`evidence/oracle-verify-stage4-case-table.txt`.

Every comparison field (`termination`, `stdout`, `stderr`, `fs`, `effects`, `sentinel`) is
`true` for all 7 cases; all receipts have `cleanup_ok: true` and 0 sentinel invocations.
Candidate stderr is empty except `s1-diagnostic-reject` (136 bytes, sha256
`8185757d798337ed8a10f33fb03cddbf6c40ff32ded57add26c6c75fa0713707`); `s1-host-service`
records 2 effects.

| Case | Exit | Candidate stdout B / sha256 | Candidate fs sha256 | Candidate raw sha256 | Reference raw sha256 | Verdict |
| --- | ---: | --- | --- | --- | --- | --- |
| `s1-arithmetic` | 0 | 6 / `fcf25fa4b97c954a2fa9511e38bb1e4888d35ef6852d9e1009d76daf6fce3593` | `71b3b5e0f845119bf6346b9d475a2876f1e88d15430c82e396762c71b429e157` | `2aa0964976842f65471c2aefc4399e71b112865ccd3547cdbfec2264a352fe02` | `189c0eb1bb94ec9a4570282ce8ca59093dd91d134d29adbd7556841a375bc10c` | match |
| `s1-typed-function` | 0 | 12 / `1a83c28ded74891b212819458d68394931874fb61a3edc77a5d1cfc0c63165a1` | `66c18f35eec6069844c55da50b80cd22ad6c5a755ee8e8f2b4107e3745031f7b` | `32fbb75f5bdbf0a7c1bf5bad0d885e394c2780186f9998a4f37ac693e2520e05` | `8165a1075ffc4c4cb77e7b0460e4145b878f25dbe7034c958c9aca9e0622c4ab` | match |
| `s1-module-import` | 0 | 3 / `084c799cd551dd1d8d5c5f9a5d593b2e931f5e36122ee5c793c1d08a19839cc0` | `b65345d5a7dbcbf9c7ca7ef240d5f9adb59dea0c219e0072b39160d2e4a86bf5` | `94bb47a59306b5ce69a5da479e2d1951263254404cf2c58903a99eed6f1d4e80` | `65536479b04598f377a11f893b8349ae471bfe21f5973ff2abd5f807949e2cd9` | match |
| `s1-result-error` | 0 | 22 / `8b9d98f09f7d942ac7a2021ffbe609873aaa5a25c416d497e924f3a2d7084bff` | `f8d258ac99ef14cd447efd56dafc44f1045708a2cd0b14cd15b7db5d2eab9640` | `648b52a4145f9e142f233ea3e3077901bcb656427b45528b002934be0a046b83` | `05a6b952c39ecdeedd4a68627ce4b43e009682495361cae2482e8f3ea1b8c95e` | match |
| `s1-diagnostic-reject` | 2 | 0 / `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` | `03c27a4a4cb28968d15fc015ba2deb2636d9e5102184107b37b061463c17ac68` | `59ce41dbdbc1393c61a1ac91abe709d0ba1a8d3f10227d58803c04824d6db74c` | `8deee5fe12eee8e44a704e60de3e546454ff0590bdebed88f8c3d1815452cb8f` | match |
| `s1-test-declaration` | 0 | 97 / `db2e40663d362b426320637f618bce5cffd86477792333f33c23034d010d9bf8` | `596a03266ca63efb0854eff365324c2a8ad1e7348cfff123ab2119817611b1e4` | `a600f150839f99342bc96a32ae0d5d6a3d065c55116fc79d4dcca2fb6d046fdc` | `5a86361dfb82e63d9aa94c3eb48b943d9c85eee2a7af04a3568351f4f3f0069a` | match |
| `s1-host-service` | 0 | 30 / `4f1b82f89bc415e3b90abcfa9cfa05226b2d5830567e64201255759ec3930f98` | `91b00b744f060974e045293d41d4648add6e042e68f388bd333626a6dccd3c90` | `adc16856ce836b5ba08feb714cd290e94b21bdff46596ad3af8f2274f0e64ab7` | `692d61463508a0680d31900efb4ade09fbca7198bf188576450fac8f95bef167` | match |

Cross-check against the committed S1 receipts (`evidence/s1-stage4-vs-committed-candidate.txt`):
for all 7 cases the candidate behavioural fields (`termination`, `stdout`, `stderr`, `fs`,
`effects`, `sentinel`) are identical to the committed S1 candidate observations even though
the committed receipts came from S1's scratch binaries (`xsh` binary sha `3932ff2b…`,
`xsht` `af81d0cd…`). Six of seven fresh reference observations are byte-identical to the
committed reference receipts; `s1-test-declaration` differs only in raw stdout (`... ok 3ms`
committed vs `... ok 1ms` fresh) and raw hash, while normalized stdout sha
`db2e40663d362b426320637f618bce5cffd86477792333f33c23034d010d9bf8` and stable reference
hash `499632c393333d2456380c482361d0c111402287507f70a93331fb9d98262251` match the
committed values (see F3).

### A6. Oracle self-test

`python3 scripts/oracle.py self-test --reference-dir <WT>/.work/review/refbin
--reference-record apps/bxsh/compat/reference/reference-set.json --build-record
receipts/oracle/build/reference-build.json --out-dir <WT>/.work/review/selftest2/out
--scratch <WT>/.work/review/selftest2/scratch` → `all_expected: true` (positive self-match
`verdict_counts {"match":7}`, 6 negative candidate controls and 3 negative reference
controls all expected; `evidence/oracle-selftest-absolute-summary.json`,
`evidence/oracle-selftest-absolute.log`). With a relative scratch (`--out-dir
.work/review/selftest/out --scratch .work/review/selftest/scratch`) → `all_expected: false`
(`evidence/oracle-selftest-relative-summary.json`; see F1).

### A7. T04 ownership probes and evaluator inspection

Built a staged bootstrap workspace from `upstream/blood/tools/stage-bootstrap-ws.sh`
(`std`, `compiler`, `pkg/*`, copied `apps/bxsh` and `apps/bxsht`), then:

- `BLOOD_COLOR=never BLOOD_NO_VERDICT_CACHE=1 TMPDIR=<abs> ../blood --db ../store test bxsh`
  → exit 0, `ok listed=0 picked=11 executed=11 passed=11 failed=0 skipped=0 refused=0`,
  real 15.031 s (`evidence/ownership-test.log`). All 11 ownership tests
  (`apps/bxsh/tests/ownership_tests.blood`) were discovered and passed
  (`evidence/ownership-list.log`), covering alias/share/release, nested results/options,
  closure captures, cycle rejection, arena reuse, double-free reporting, host registry and
  nested host calls with memory FS, unwind/trap reclamation, cancellation/resource budgets,
  and `ownership_ir_is_verified_before_execution`.
- `../blood --db ../store-bxsh build bxsh.main -o ../bxsh-bin` → exit 0, real 4.931 s;
  `400725` bytes, sha256
  `626509e5ae50c90b718c24feae57c433393d11658ccb64c1b1bcca61d3a12f3f`, Mach-O arm64
  linking only libSystem (`evidence/ownership-bxsh-build.log`,
  `evidence/ownership-bxsh-file.txt`).
- Source inspection: `apps/bxsh/src/main.blood` implements `load -> check -> lower ->
  verify_program` (line 48) `-> eval_program` (line 51) and exits 2 (load/check/lower
  rejection at `main.blood:31-46`), 4 (IR verification failure at `main.blood:48-49`, or
  `EVAL_UNSUPPORTED` mapped at `evaluator.blood:1009-1010`), 3 (runtime trap or other
  evaluation failure at `evaluator.blood:998-1009`); `eval_program` re-verifies IR before
  execution (`evaluator.blood:934-935`); host
  callbacks are confined to the registry (`evaluator.blood:32-130`). A grep for
  `Process|spawn|exec|execve|system|popen|fork|Command|command` over `apps/bxsh/src` and
  `apps/bxsht/src` matched only a comment (`apps/bxsh/src/main.blood:4`). No host process
  spawn API is reachable. This is source/test review, not a formal proof.

### A8. T06 relocation, sentinel and consumer

`TRANSFUSION_RELOC=/private/tmp/transfusion-t06-review-relocated sh scripts/relocation-check.sh all`
→ exit 0, real 8.897 s (`evidence/relocation-all.log`). Relocated artifacts:
`<REL>/toolchain/bin/blood` 41,742,035 B sha `fc7812ca…75435`, `<REL>/apps/xsh` 384,192 B
sha `9eac94fb…e31de`, `<REL>/apps/xsht` 450,577 B sha `8fbf4a75…f96e1`, all Mach-O arm64
linking only libSystem (`evidence/relocate.log`). Relocated `blood --version`:
`blood 0.0.19 (#a70d5e36, store vintage #1a6fb9cf)`.

Sentinel log (42 lines, `evidence/sentinel-raw.log`): 35 `sentinel-exec` (34
`/usr/bin/clang`, 1 `/usr/bin/xcrun`; 2 setup probes with `parent=sh` plus 33
consumer-build compiles/link with `parent=<REL>/toolchain/bin/blood`), 6
`sentinel-refused` (all from the bare-name probe); consumer build forwarded 33/refused 0,
probe refused 6/6 bare-name `xsh xsht zxsh rustc cargo blood` with exit 97, apps runs
forwarded 0/refused 0 (`evidence/sentinel-counts.txt`, `evidence/consumer.log`,
`evidence/consumer.sentinel.log`, `evidence/probe.log`, `evidence/apps.log`). Standalone consumer built with `ok: true` and printed
`consumer: 42` (`evidence/consumer-run.out`, `evidence/consumer-build.json`);
`<REL>/out/consumer` sha256
`4812371996474199c68ac6d455f6dac0001c2303e89ff1f61c6dc50f360e3b43`. Relocated apps:
`xsh` printed `14` / `42`, `xsht` printed `1 passed; 0 failed; 0 skipped`. These counts
match `receipts/T06/README.md:300-333`. The relocation directory was deleted after the run
(verified absent).

### A9. Reference disposition classification

Reproduced with the committed inputs (`apps/bxsh/compat/reference/native` and
`receipts/T06/classification/reruns`):

- `scripts/reference-recheck.py select` → 387 non-passing outcomes across 5 roots, exit 0;
  `selection.json` sha256 `0b275308e9a95588625969f54d5a8a506727beeec74f5da6d2b5f790318d96e2`
  identical to committed.
- `scripts/reference-recheck.py report` → exit 0; `disposition.tsv` sha256
  `82fa00c23eeead4105575c1f9d345dc0f01a612abd628c1373619afda8f48b04` and `summary.json`
  sha256 `666dc0997a2aea12cb36d129f0cc26bd0cac502fbccf94d1c3903d241bf884ee` identical to
  committed (`evidence/classification-reproduce.txt`,
  `evidence/classification-recheck-summary.json`,
  `evidence/classification-recheck-disposition.tsv`).

Re-derived numbers from the frozen native outcomes and the reproduced summary:
total frozen native outcomes `17829` = 16,164 passed + 1,278 skipped + 299 failed with a
blocked reason + 77 failed + 11 timed_out. Non-passing rows `387`:
`by_reference_disposition` = 77 failed + 299 host-blocked + 11 timed_out;
`by_category` = 387 environment-induced, 0 genuine-reference-behavior;
`proposed_status` = 251 environment-resolved (all rerun `passed`), 136 host-blocked
(134 `skipped` + 2 `failed`), 0 required-parity, 0 genuine-failure. Rerun variant totals:
`git` 249 passed / 4 failed / 134 skipped; `unconfined` 238 / 15 / 134; `qualified`
235 / 18 / 134. Environment classes: sandbox-denied 243, process-list-denied 49,
setid-mode-stripped 11, confined-environment-divergence 37, git-environment 17,
git-checkout-missing 11, timeout-budget 11, toolchain-xcrun-cache-denied 4,
host-path-depth 2, host-filesystem-sensitive 2. Spot-checked rows for each class
(`evidence/classification-spotcheck.txt`); rerun/disposition consistency 0 mismatches;
frozen-only/disposition-only IDs 0.

Environment probes (`evidence/host-probes.txt`, `evidence/atime-cp-probe.txt`):
both `<WT>/.work/tmp` and `<TMP>` refuse non-UTF-8 file names with `OSError errno=92
Illegal byte sequence` (supports the 129+4 host-blocked skips); `chmod 2755` leaves mode
`0o2755 gid=20` on `.work/tmp` but `0o755 gid=0` on `<TMP>` (confirms the qualified-variant
setgid caveat); setting atime `1400000000123456789` then reading updates it to
`1798…` on both volumes (confirms host atime-on-read for the 2 host-blocked cp fixtures,
which also alternate pass/fail on repeat runs).

Older frozen native timeout budget was 60 s (`receipts/T03b/README.md:126-130,371`);
T06 reruns used `--timeout 120s -j 4` (committed `git-dev__tests.json` argv). An
independent 60 s rerun of just the 11 `timeout-budget` rows (all `dev/tests`) under `git`
passed 11/11 in 59.8 s, exit 0 (`evidence/classification-timeout-rerun.log`,
`evidence/classification-timeout-rerun.json`, `evidence/classification-timeout-rerun-ids.json`),
confirming these were budget artifacts. See F5 for the documentation gap.

### A10. T02b / T03b spot checks and frozen receipts

- `evidence/t02b-t03b-spotcheck.txt`: T02b's README digest claims for `stage1`,
  `k2/blood-stage2`, `stage3`, `stage4` are present in the reproduced chain for all four;
  T03b's five negative-control receipt digests match the hashes named in
  `receipts/T03b/README.md`.
- Negative controls remain green: `check` 8, `inventory` 7, `native` 12, `receipts` 7,
  `sweep` 8 — total 42 controls, all `pass: true`, `all_controls_passed: true`
  (`evidence/t03b-negative-controls.txt`).
- Frozen compatibility inputs are untouched by T06: `git diff e18ca2a..HEAD --stat --
  apps/bxsh/compat/reference apps/bxsh/compat/inventory` and `git status --short` on those
  paths are both empty (`evidence/frozen-receipts-diff.txt`). No compatibility ratchet was
  promoted; `TODO.md` is unchanged.
- A scan of committed `receipts/` in HEAD found 69 files containing absolute host
  home-directory paths (`evidence/committed-path-scan.txt`; see F6). The evidence directory
  in this review is path-sanitized (0 host-path/user-name matches).

## Unreproduced claims and things not re-run

- **Full T03b native sweep (17,829 bodies) not re-run** — it is the frozen input to T06;
  only the aggregate counts, hashes, negative-control receipts and sampled rows were
  checked.
- **All 387 classification reruns not re-executed from scratch** — `select` and `report`
  were reproduced byte-identically from the committed frozen native outcomes and rerun
  receipts; the 11 `timeout-budget` rows were independently rerun at 60 s, and host probes
  were repeated for the non-UTF-8, atime, setgid and path-depth classes.
- **T06's clean-scratch chain run (`TRANSFUSION_CHAIN=.work/chain-clean`, claimed 554 s)
  not re-run** — one full canonical `bootstrap/build` + `apps/build` run was performed and
  its digests equal the committed receipts.
- **Timing figures are host-load dependent** — T06 README's 688 s / 589 s vs this review's
  670 s / 515 s; digests and step structure match. Timing claims are not reproducible
  numbers.
- **Linux x86-64 musl / Linux arm64 / ELF / cross-build not run** — T06 scope is macOS
  arm64 only, and the chain/relocation scripts refuse non-Darwin/arm64 hosts.
- **T04 evaluator review is source/test based**, not a formal verification or fuzzing.

## Findings (ordered by severity)

### F1 — Medium: `oracle.py` accepts a relative `--scratch` and pollutes the observed filesystem, producing false `invalid-reference`

- **Where:** `scripts/oracle.py:338-340` (`observe` does `scratch_root = Path(scratch_root)`
  without `.resolve()` and `mkdtemp(dir=str(scratch_root))`), `:382` (`TMPDIR` set to
  `str(tmp_dir)`), `:400` (child runs with `cwd=str(program)`), `:1077-1078`
  (`cmd_verify` passes `Path(args.scratch)` unresolved), `:1152` and `:1213-1214`
  (`cmd_self_test` likewise). Argparse defaults are absolute (`DEFAULT_SCRATCH` at `:42`,
  used by `record-reference` `:1683` and `verify` `:1698`; `self-test` `:1711`), but an
  explicit relative `--scratch` is accepted and silently creates its scratch directory
  relative to the staged program cwd, inside the observed `program` tree.
- **Reproduced:** `oracle.py verify --scratch .work/review/relonly/scratch` → exit 1,
  `pass: false`, `verdicts {"invalid-reference": 1, "match": 6}`; `s1-test-declaration`
  labels `["reference-drift"]`, live reference stable hash `77c73317…` vs recorded
  `499632c3…` because its `fs` snapshot gained the relative scratch directory tree
  (`.work/review/relonly/...`; the observed `fs` has 8 entries instead of 2)
  (`evidence/oracle-verify-relative-scratch-only.json`,
  `evidence/oracle-verify-relative-scratch-only.log`). `oracle.py self-test --out-dir
  .work/review/selftest/out --scratch .work/review/selftest/scratch` →
  `all_expected: false` (`evidence/oracle-selftest-relative-summary.json`). With an
  absolute scratch the same runs give `pass: true, match 7` and `all_expected: true`
  (`evidence/oracle-verify-stage4.json`,
  `evidence/oracle-selftest-absolute-summary.json`).
- **Impact:** verification tooling false negative; no product defect and no impact on
  committed receipts (all repo defaults are absolute). Reviewers and CI that pass a
  repo-relative scratch can wrongly reject a valid reference.
- **Fix:** normalize at the single entry point — `scratch_root = Path(scratch_root).resolve()`
  at the top of `observe()` (and/or `args.scratch = Path(args.scratch).resolve()` in
  `cmd_verify`/`cmd_self_test`) so `TMPDIR` is always absolute; add a regression test that
  runs `verify` or `self-test` with a relative scratch and asserts `pass`/`all_expected`.
- **Evidence:** `evidence/oracle-verify-relative-scratch-only.json`,
  `evidence/oracle-selftest-relative-summary.json`.

### F2 — Medium: committed T06/S1 receipts contain no differential replay against the canonical stage4-built binaries

- **Where:** `receipts/T06/README.md:153-160` and `:370-373` disclose that S1's oracle
  verify used scratch-built binaries (400,752 / 467,073 B) rather than the canonical
  `apps/build` outputs (384,192 / 450,577 B), and S1's receipts do not record the scratch
  build flags. Nothing committed under `receipts/S1/` or `receipts/T06/` shows a
  differential `oracle.py verify` receipt for the canonical binaries.
- **Reproduced:** this review's A5 run fills exactly that gap: 7/7 match with paired
  receipts under `evidence/oracle-verify-stage4/` and summary
  `evidence/oracle-verify-stage4.json`. Candidate behavioural fields also equal the
  committed S1 candidate observations for all 7 cases
  (`evidence/s1-stage4-vs-committed-candidate.txt`).
- **Impact:** traceability gap for the T06 qualification gate — the product behaviour is
  correct (proven here), but the committed chain of evidence does not itself tie the S1
  parity proof to the canonical stage4 binaries.
- **Fix:** commit the canonical replay (summary plus per-case reference/candidate
  receipts, sanitized) under `receipts/S1/` or `receipts/T06/` (for example as
  `receipts/T06/oracle-verify-stage4/`) and reference it from both READMEs.

### F3 — Low: `s1-test-declaration` raw reference hash drift and a stale S1 README timing note

- **Where:** committed `receipts/oracle/cases/reference/s1-test-declaration.json`
  (`raw_sha256 2cbe4f7d3ab1e2e85301a0f43df6055fc4895c396aff1916e098d71a407ea890`,
  stdout `... ok 3ms`, sha256 `9eebbf7f…`);
  `apps/bxsh/compat/reference/reference-set.json:624` (raw hash) and `:626` (stable hash
  `499632c393333d2456380c482361d0c111402287507f70a93331fb9d98262251`);
  `receipts/S1/README.md:130-134` (note claims `2ms` committed and `5ms` rerun);
  `scripts/oracle.py:1081-1083` (drift check uses `stable_sha256` when recorded),
  `:593-615` (`judge` compares normalized stdout, not raw).
- **Reproduced:** fresh pinned rebuild at `6aa5a740…` produced raw stdout `... ok 1ms`
  (117 bytes, sha256 `cb9c5fba77f8ba01a19dfccb010ccf699905aa75e3d6b96c6f183b4530947a1a`),
  raw hash `5a86361dfb82e63d9aa94c3eb48b943d9c85eee2a7af04a3568351f4f3f0069a`; normalized
  stdout sha `db2e4066…` and stable hash `499632c3…` equal the committed values. The
  differential verdict is **unaffected**: `oracle.py verify` gives `match` with all
  comparison fields true, and `reference-set.json` stores the stable hash for drift.
  The candidate's own raw stdout has no timing token or `running 1 tests` header, so its
  raw hash (`a600f150…`) is stable.
- **Impact:** none on verdict; documentation accuracy issue. A reader following the S1
  README note would look for `2ms`/`5ms` and not find them. The raw hash in
  `reference-set.json:624` is inherently non-reproducible.
- **Fix:** correct `receipts/S1/README.md:130-134` to state that raw stdout includes a
  per-run elapsed token (observed `3ms` in the committed receipt, `1ms` in this replay),
  that drift is gated on `stable_sha256` (`499632c3…`), and that normalized stdout
  (`db2e4066…`) is the comparison key. Add a one-line comment near
  `reference-set.json:624` (or the oracle README) that `raw_sha256` is informational for
  `xsht-test` cases.
- **Evidence:** `evidence/oracle-verify-stage4.json`,
  `evidence/oracle-verify-stage4/cases/{reference,candidate}/s1-test-declaration.json`,
  `evidence/s1-stage4-vs-committed-candidate.txt`.

### F4 — Low: ambient Cargo wrapper changes the pinned `xsh-test-helper` reference digest

- **Where:** host Cargo configuration (`rustc-wrapper = ".cargo/bin/kache"`) affects
  building `xsh-test-helper` from the pinned XSH source; no repo instruction or receipt
  records that `RUSTC_WRAPPER=""` is required for a byte-exact helper rebuild.
- **Reproduced:** with ambient config the helper hashed
  `165b2ac378557ff40818177617ffdac839a9a443e8d8984d9cf2fbcdb993d5db` (517,872 B), not
  the pinned `cfac5478257d511edf3b2989cf3940d8f1f5bed121700acda6716e73bbd39722`
  (`receipts/oracle/build/reference-build.json`). With `RUSTC_WRAPPER=""` the rebuild took
  3m10.752 s and produced the pinned digest; `xsh` and `xsht` also matched their pins
  (`8e73634a…`, `8e283d2b…`).
- **Impact:** a future reviewer on a host with a compiler wrapper can silently rebuild a
  non-pinned reference helper and get spurious oracle failures. Not a repository defect.
- **Fix:** document `RUSTC_WRAPPER=""` (and the expected helper digest) in
  `receipts/oracle/build/` and the S1/T06 reproduction notes; optionally add a preflight
  check to `oracle.py` that warns when the helper digest differs from the pin.
- **Evidence:** `evidence/reference-build.md`, `evidence/reference-binaries.txt`.

### F5 — Low: classification heuristics are hard-coded and one branch can mask failed reruns; 60 s→120 s timeout delta is undocumented

- **Where:** `scripts/reference-recheck.py:68-71` (`PATH_DEPTH_FIXTURES`, two fixed
  test IDs), `:73-78` and `:457-458` (atime note text), `:79-82`
  (`HOST_FILESYSTEM_FIXTURES`, two fixed test IDs), `:377-391` (`is_host_limit` returns
  true for any failed rerun whose text matches `process-list-denied` or
  `toolchain-xcrun-cache-denied`), `:454`/`:462` (fallback `genuine-failure`), `:567`
  (`--per-test-timeout` default 120).
- **Observed:** the hard-coded classifications are independently corroborated on this host
  (chgrp path-depth probe and atime probe; see A9), and the failed host-limit branch is
  not exercised by the current 387 rows (`host-blocked|failed` = 2, both the atime cp
  rows via `HOST_FILESYSTEM_FIXTURES`). The hard-coded note text (`:73-78`, `:457-458`)
  says the atime failure "reproduces under every improved variant", but the recorded
  reruns show one improved variant passing each fixture (`qualified` passed
  `test_cp_preserve_mode_and_nanosecond_times`; `unconfined` passed
  `test_cp_preserves_timestamps_captured_before_source_reads`), consistent with host
  atime-on-read nondeterminism; the wording overstates the evidence. The frozen T03b
  native run used a 60 s per-test timeout while T06's reruns used 120 s; the T06 README
  does not call out that delta even though all 11 `timeout-budget` rows depend on it. My
  60 s rerun of just those 11 tests passed 11/11 in 59.8 s, so the classification is
  confirmed, but the delta should be explicit.
- **Impact:** maintenance fragility. If a future baseline introduces another host-sensitive
  fixture, it falls to `genuine-failure`/`host-limit` until the lists are edited; a failed
  test whose text happens to contain a confinement phrase could be classified host-blocked
  instead of genuine-failure.
- **Fix:** record why each fixture is listed (probe receipt path) or drive the decision
  from probe receipts; correct the atime note wording to the observed alternating
  outcomes; make the failed-rerun host-limit branch require an explicit `skipped` outcome
  or allow-list, and add a negative control where a failed rerun with `operation not
  permitted` in its output must remain `genuine-failure`; note the 60 s→120 s timeout
  change in the T06 README method section.
- **Evidence:** `evidence/classification-spotcheck.txt`,
  `evidence/host-probes.txt`, `evidence/atime-cp-probe.txt`,
  `evidence/classification-timeout-rerun.log`.

### F6 — Low: committed receipts are not path-sanitized; 69 files contain absolute home-directory paths

- **Where:** `receipts/T06/README.md:377-378` states a "final `git diff --stat`-level audit
  of staged receipts ... was done by path sanitization only"; oracle receipts embed
  `runtime.run_dir` with an absolute home-directory path (for example
  `receipts/oracle/cases/reference/s1-test-declaration.json`). Scan count: 69 files under
  `receipts/` in HEAD (`evidence/committed-path-scan.txt`, which lists repo-relative paths
  only).
- **Impact:** low (local absolute paths in committed receipts; not a functional defect,
  but inconsistent with the intent of path sanitization and with this review's sanitized
  evidence).
- **Fix:** sanitize oracle receipt `runtime.run_dir` to `<run>` when staging receipts (or
  post-process staged receipts with the same placeholder scheme used in
  `observation.environment`), and correct the T06 README wording to say exactly what was
  sanitized.

### F7 — Info (P1 steering): dev builds still replay the full compiler chain; no verified immutable compiler+std-store reuse

- **Where:** `build.xsh` `bootstrap/build` task runs the whole seed→stage4 chain each time;
  `apps/build` reruns `bootstrap/build` then builds the apps; no task or doc describes a
  content-addressed reuse of a verified immutable stage4 compiler and std-store keyed by
  Blood input digests.
- **Observed cost:** `bootstrap/build` sums 670 s of step elapsed in this review (T06
  recorded 688 s); `apps/build` sums 515 s (T06 recorded 589 s). Every dev build pays the
  full chain even when Blood inputs are unchanged.
- **Impact:** developer loop latency and energy; not a T06 correctness issue and outside
  this lane's scope.
- **Recommendation:** file a follow-up ticket (after T06 acceptance) to make a verified
  stage4 compiler + std-store reusable while Blood inputs are unchanged, pinned by
  digests, with a clean-checkout fallback when inputs or the store change. This is the P1
  steering note requested by the coordinator; no implementation was attempted in this
  review.

## Gaps and limits of this review

- **Host scope:** macOS arm64 only. No Linux/musl, ELF, cross-build, or container
  qualification was attempted.
- **Not re-run:** the 17,829-body T03b native sweep, the 387 classification reruns (all of
  them), T06's clean-scratch chain run, and T04 fuzzing/formal verification. See
  "Unreproduced claims" above for what was checked instead.
- **Host-dependent rows:** the 136 host-blocked rows (129 non-UTF-8 filename skips, 4
  EILSEQ skips, 1 PID-namespace skip, 2 atime cp failures) are host limits on this
  machine, not bits of a cross-host guarantee. The 2 chgrp path-depth passes rely on the
  short-scratch `qualified` variant and on `/tmp` stripping setgid.
- **Stage2 vs stage3:** not content-identical and not claimed to be; only stage3 vs stage4
  is content-identical after metadata normalization. Raw stage3/stage4 digests still
  differ in 49 metadata bytes.
- **Reference rebuild:** requires `RUSTC_WRAPPER=""` on this host because of the ambient
  kache wrapper (F4).
- **Oracle tooling:** the relative-scratch defect (F1) was found during this review; all
  positive evidence here was produced with an absolute scratch path.
- **Timing numbers** vary with host load and are reported as observed, not as guarantees.
- **Source review of T04** was by reading `apps/bxsh/src/{main,evaluator,value,ir,lower}.blood`
  and the ownership tests plus grep; it is not a proof of absence of host-escape paths.

## Evidence index

All paths are under `receipts/T06-review/evidence/` unless noted:

- Chain/build: `bootstrap-acquire.log`, `bootstrap-build.log`, `chain-digests.txt`,
  `chain-file-otool.txt`, `apps-build.log`, `apps-build.rc`, `macho-stage3-vs-stage4.txt`,
  `macho-stage2-vs-stage3-detail.txt`, `macho-byte-diff.txt`, `macho-identifier-check.txt`,
  `check.log`, `check-task.log`.
- Reference rebuild: `reference-build.md`, `reference-binaries.txt`.
- Oracle: `oracle-verify-stage4.json`, `oracle-verify-stage4.log`,
  `oracle-verify-stage4-case-table.txt`, `oracle-verify-stage4/cases/` (14 receipts),
  `oracle-verify-relative-scratch-only.json`, `oracle-verify-relative-scratch-only.log`,
  `oracle-selftest-absolute-summary.json`, `oracle-selftest-absolute.log`,
  `oracle-selftest-relative-summary.json`, `oracle-selftest-relative.log`,
  `s1-stage4-vs-committed-candidate.txt`.
- T04: `ownership-test.log`, `ownership-list.log`, `ownership-bxsh-build.log`,
  `ownership-bxsh-file.txt`, `ownership-source-grep.txt`.
- Relocation: `relocation-all.log`, `relocate.log`, `sentinel.log`, `sentinel-raw.log`,
  `sentinel-counts.txt`, `probe.log`, `consumer-build.json`, `consumer-run.out`,
  `consumer.log`, `consumer.sentinel.log`, `apps.log`, `apps-xsh.out`, `apps-xsht.out`.
- Classification: `classification-reproduce.txt`,
  `classification-recheck-summary.json`, `classification-recheck-disposition.tsv`,
  `classification-recheck.log`, `classification-spotcheck.txt`,
  `classification-spotcheck-git-core.json`, `classification-spotcheck-qualified-core.json`,
  `classification-timeout-rerun.log`, `classification-timeout-rerun.json`,
  `classification-timeout-rerun-ids.json`, `host-probes.txt`, `atime-cp-probe.txt`.
- T02b/T03b/frozen: `t02b-t03b-spotcheck.txt`, `t03b-negative-controls.txt`,
  `frozen-receipts-diff.txt`, `committed-path-scan.txt`.
