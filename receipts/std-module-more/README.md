# Standard modules lane — linux/mime/tui/diff/ini, fs roots, env, argv_words

Scope: macOS arm64 (`aarch64-apple-darwin`) only. This receipt covers the
remaining registered standard modules and members on the compatibility
frontier; it is not platform qualification and makes no Linux, musl or ELF
claim. Production XSH and the frozen reference source `<MAIN>/.work/xsh-ref`
were not modified, and none of `locks/`, `provenance/`, `upstream/`,
`bootstrap/`, `scripts/`, `build.xsh`, `apps/bxsh/compat/`, or the roadmap/TODO
pins were touched.

`<WT>` is the lane worktree, `<MAIN>` the main checkout and `<CACHE>` the
shared cache.

## Inputs

| Input | Value |
| --- | --- |
| Base main | `ec0c5d49` (`ec0c5d4947a6f87608d882816811ea366a1b4e1e`) |
| Lane branch | `lane/std-module-more` |
| Compiler identity | `5e9418e7aad93f581ccfa2e62e9f1ac3c62b936e1dc39af84679fa0d7eeedb1c` (`dev-store HIT`) |
| Shared dev store entry | `<CACHE>/devbuild/entries/5e9418e7aad93f581ccfa2e62e9f1ac3c62b936e1dc39af84679fa0d7eeedb1c` |
| `stage4` SHA-256 | `c3ee21e946aedfb12469d5bb210bc942593ff98e915c6a04df65faba6e66e348` (45,679,059 B) |
| Entry manifest SHA-256 | `7236e6d11d820ddc56d0ebd86547eae91bc05d21c0ad98357b74f7904e019274` |
| Sealed std-store manifest SHA-256 | `345972e6124c3c35dcfa9df5095890a7af920673349419a5362148a933efc83d` |
| Built `xsh` | 2,575,168 B, raw SHA-256 `591fbdecc4bcd5a9f24df837a9a6abafa405d9c22d99a02117a2c92f937f00f6` (normalized `9d403bd5bcc3cbf9807dffa395b9728e05bdc61d1281d2c710c392dd8c9879e4`, content `de756e65b82a7a7d511e60d46aa26daf75bb5dc0682eda2906ecf680a721fa35`) |
| Built `xsht` | 3,022,081 B, raw SHA-256 `c5a65d271740e1b3588ef19bbfb42350f57481187f0587393a102a6d6af07adc` (normalized `2fbaddd02926e2dc23b395ab8bbf0a9f30fdb936dc90f528a4e8ec736aee2c30`, content `cecffc0af7654e6e1bd6645e7b7d76d5551d13ee3b1e1fbc824043256505475b`) |
| Host | macOS arm64 (Darwin/arm64) |
| Frontier baseline | `apps/bxsh/compat/frontier/baseline.json` (strict-v1, protected **882** over **231** files) |

## Merged tree 3 (origin/main `052413b3` + lane `eb659e47`)

`origin/main` advanced to `052413b3`
(`052413b32291f3335650ed22838dbfd2af6a60ea`, merge of
`frontier-type-mismatch` on top of `ea240a5e`, changing general checker
rules in `checker.blood` plus `core.blood`/`parser.blood` and adding
`frontier_type_mismatch_tests.blood`) and was merged into
`lane/std-module-more` in merge commit `eb659e47`
(`eb659e470ae32a17acb2270755775b11c27aa90f`; its parent is the `ea240a5e`
merge `af0591d5`, test-control fix `c51293a7`, and the `ea240a5e` receipt commit
`f99db14f`).

Conflict resolution summary (keeping both sides):

- `apps/bxsh/src/checker.blood` `std_module_result` `modname == "linux"`
  block was the only conflict: this lane's fuller member table (all
  `linux` net/capability/mount/block members added in `9120e463`, including
  `socket`, `netlink_open`, `netlink_request`, `netlink_route_request`,
  `getsockopt_int`/`bytes`, `ioctl`, `privileges`, `namespaces`,
  `run_in_namespaces`/`run_confined`, and the `Result[Unit, Error]` ops)
  already contains every member and type returned by main's side
  (`socket`/`netlink_open` -> `Result[Int, Error]`,
  `netlink_route_request` -> `Result[LinuxNetlinkAck, Error]`,
  `netlink_request` -> `Result[List[LinuxNetlinkMessage], Error]`,
  `bind`/`listen`/`connect`/`close`/`shutdown` -> `Result[Unit, Error]`);
  member-name set diff of theirs minus ours was empty, so the merged block
  takes this lane's superset. All other `052413b3` checker changes
  (nominal records, Error boundaries, std record schemas, pipeline/fold/
  where typing, try/retry contexts, and this lane's `std_module_result`/
  `std_module_arg_type`/`std_module_has_runtime`/record fields/`tui`/`mime`/
  `diff`/`ini`/`env`/`linux` typing) auto-merged or were retained; verified
  no missing functions and no duplicate function definitions in
  `checker.blood`, `evaluator.blood`, `lower.blood`, `x12a_std.blood`,
  `parser.blood`, `core.blood`, `ir.blood`, `lexer.blood`.
- `apps/bxsh/src/evaluator.blood`, `lower.blood`, `parser.blood`,
  `core.blood`, `x12a_std.blood` auto-merged with both sides intact.

Merged-tree inputs and binaries:

| Input | Value |
| --- | --- |
| Merged main | `052413b32291f3335650ed22838dbfd2af6a60ea` |
| Merge commit | `eb659e470ae32a17acb2270755775b11c27aa90f` |
| Compiler identity | `5e9418e7aad93f581ccfa2e62e9f1ac3c62b936e1dc39af84679fa0d7eeedb1c` (`dev-store HIT`) |
| Built `xsh` | 2,707,536 B, raw SHA-256 `f354d53e52f3ec93765fc9c24fb549d284ba950c8302fd28a7f18186342271a3` (normalized `7dbc1879f0e1cfffc8e9dbf48bad922e2a91b49551900329ece7e6e9fbfe4731`, content `d786d60a2aad157586f3f130c0f7eff1b3956d2dec24cd5754f602fa83fe32e5`) |
| Built `xsht` | 3,154,449 B, raw SHA-256 `f7ca44d2229da58cccf3b85cd45828ee201bef2572864d0a48edbe8191ed50da` (normalized `95b7bd78f15967c2fc13f77ca28724f0095c5e1fa39b5ae5103cac72530f5f25`, content `695d04282ddbcf04f861ebbb83375693b9b4fe6ddaffdc0b964e644865c39beb`) |

Merged-tree gates (fresh DBs `db-0524-check` / `db-0524-test`,
`BLOOD_NO_VERDICT_CACHE=1 BLOOD_OBJ_CACHE=0`):

| Gate | Result |
| --- | --- |
| `dev-apps-build` | `dev-store HIT 5e9418e7...`, `bxsh.main` and `bxsht.main` `ok:true`, 0 diagnostics, `dev-apps-build: ok` (70 s) |
| `stage4 --json check` | `ok: true`, `diagnostics: []` (0 diagnostics) |
| `stage4 --json test bxsh` uncached | picked **231**, executed 231, cached 0, passed **231**, failed 0, skipped 0, refused 0, exit 0 (main `052413b3`'s 228 + this lane's 3 `frontier_std_module_more_*` tests) |
| S1 oracle | `pass: true`, `problems: []`, `verdict_counts: {"match": 7}` |
| x12a parity oracle | first attempt hit the known transient reference-setup flake (`invalid-reference: 1, match: 1`); retry `pass: true`, `problems: []`, `verdict_counts: {"match": 2}` |
| x10cli argv oracle | `pass: true`, `problems: []`, `verdict_counts: {"match": 12}` |
| Protected strict-882 sweep (231 files / 2,561 tests, `--baseline apps/bxsh/compat/frontier/baseline.json --jobs 8 --timeout 10 --memory-mb 512`, elapsed 210.7 s) | matched **1,038** (882 protected + 156 extra), refused 0, differ 1,523; protected count **882**, matched **882**, regressed `[]`, problems `[]` |

Reference probes were re-run on the `ea240a5e` merged binary and all nine
remain byte-identical to the reference output; the `052413b3` merge changed
only checker typing, not probe behavior.

## Merged tree 2 (origin/main `ea240a5e` + lane `c51293a7`)

`origin/main` advanced to `ea240a5e`
(`ea240a5ec30506de71ad2275088669969447be8f`, `docs(receipts): record
repomod-exec workload results and gates`, adding the repomod-exec fixes and
registering `yaml`, `net`, `archive`, `random` in `std_module_has_runtime`,
plus checker/evaluator/lower/parser/x12a_std/tests changes) and was merged
into `lane/std-module-more` in merge commit `af0591d5`
(`af0591d5` + test-control commit `c51293a7d065bf89876195f4dc0d51cd6b70778b`).

Conflict resolution summary (keeping both sides):

- `apps/bxsh/src/checker.blood` `std_module_has_runtime`: union of this
  lane's `linux`, `tui`, `mime`, `diff`, `ini` entries with main's new
  `yaml`, `net`, `archive`, `random` entries; no duplicate function
  definitions.
- `apps/bxsh/src/evaluator.blood` `call_method_core` head: kept this lane's
  `FsRoot` dispatch (`__x12a_fsroot_path`) and `base64_decode` branch, and
  appended main's new `VK_REGEX && member == "replace"` branch
  (`x12a_regex_replace_all`) after them; no duplicate functions.
- `apps/bxsh/src/lower.blood`, `parser.blood`, `x12a_std.blood` auto-merged;
  verified no missing functions from either side and no duplicates in
  `checker.blood`/`evaluator.blood`/`lower.blood`/`x12a_std.blood`/
  `parser.blood`/`ir.blood`/`lexer.blood`/`core.blood`.
- `apps/bxsh/tests/frontier_lower_b_tests.blood` fail-closed control (this
  lane's edit): main registered `yaml`, so the control moved from
  `yaml.decode("a")` to still-unregistered `csv.decode("a")`; it still
  asserts `lower.unsupported: standard module call is not lowered`.

Merged-tree inputs and binaries:

| Input | Value |
| --- | --- |
| Merged main | `ea240a5ec30506de71ad2275088669969447be8f` |
| Merge commit | `af0591d5`; test-control fix `c51293a7d065bf89876195f4dc0d51cd6b70778b` |
| Compiler identity | `5e9418e7aad93f581ccfa2e62e9f1ac3c62b936e1dc39af84679fa0d7eeedb1c` (`dev-store HIT`) |
| Built `xsh` | 2,691,024 B, raw SHA-256 `049cff9e1e79494a926934b345059eea833548a868e59d520f7be94df4e10ff5` (normalized `e42ed800fee99cca39edc183a8a49c9dee8ebdc5180c19183e7dd55e757ac62b`, content `aabd8eb2c8f48452652656869ca585cd7a0322078afdf107ddff9285a212c83f`) |
| Built `xsht` | 3,137,857 B, raw SHA-256 `756114c9dfc9373e7a2eb89472a3b29ffa5e29e3a0ecc1c1acf2015d50676fbe` (normalized `be4238983d038c49c170bdeb5fcea188e33aefe88ec46198b57a7829409c2b79`, content `3118eb0c1417ca60f31910076bc47455b229f3322fe51f9b8c1fb6c01f3bd3f8`) |

Merged-tree gates (fresh DBs `db-ea24-check` / `db-ea24-test2`,
`BLOOD_NO_VERDICT_CACHE=1 BLOOD_OBJ_CACHE=0`):

| Gate | Result |
| --- | --- |
| `dev-apps-build` | `dev-store HIT 5e9418e7...`, `bxsh.main` and `bxsht.main` `ok:true`, 0 diagnostics, `dev-apps-build: ok` (74 s) |
| `stage4 --json check` | `ok: true`, `diagnostics: []` (0 diagnostics) |
| `stage4 --json test bxsh` uncached | picked **225**, executed 225, cached 0, passed **225**, failed 0, skipped 0, refused 0, exit 0 (main `ea240a5e`'s 222 + this lane's 3 `frontier_std_module_more_*` tests) |
| S1/x12a/x10cli argv oracles | passed 7/7, 2/2, 12/12 on the previous merged tree (`6b68c15f`); not re-run for this merge (binary/test changes only from main's repomod-exec, which reports them passing) |
| Protected strict-882 sweep (231 files / 2,561 tests, `--baseline apps/bxsh/compat/frontier/baseline.json --jobs 8 --timeout 10 --memory-mb 512`, elapsed 161.0 s) | matched **1,033** (882 protected + 151 extra), refused 0, differ 1,528; protected count **882**, matched **882**, regressed `[]`, problems `[]` |

Modules registered by main in this merge: `yaml`, `net`, `archive`,
`random` (join `time`, `bytes`, `text`, `fs`, `io`, `error`, `regex`, `test`,
`env`, `process`, `system`, `shlex`, `codec`, `toml`, `set`, `json`, `user`,
`group`, `hash`, `applet`, `path`, `unix`, and this lane's `linux`, `tui`,
`mime`, `diff`, `ini`). Still unregistered and fail-closed at lowering:
`csv`, `compression`, `cli`, `dns`, `sqlite`, `patch`, `elf`, `locale`,
`crypto`, `ssh`/`tls`, `template`, `syntax`, `utils`, `module`.

## Merged tree (origin/main `92f62240` + lane `9120e463`, merge commit `6b68c15f`)

`origin/main` advanced to `92f62240` (`docs(receipts): refresh
test-expect-parity merged-tree results`, containing `frontier-lower-b2`
spread/run forms/where-stage/is/pat/yield/retry/within/tempdir/wait-until and
`test-expect-parity` evaluator/checker/lexer/x12a_std changes) and was merged
into `lane/std-module-more` (`9120e463`) in merge commit `6b68c15f`.

Conflict resolution summary (keeping both sides):

- `apps/bxsh/src/evaluator.blood` `call_method_core` head: kept this lane's
  `FsRoot` dispatch (`__x12a_fsroot_path`) and `base64_decode` method, and
  appended main's new `Str.replace` (`x12a_str_replace`) branch after them.
  One duplicate function name appeared from the merge: main's
  `xa_opt_int(m: Machine, vh: u32, flen: u32) -> i64` helper collided with
  this lane's `xa_opt_int(m: Machine, h: u32) -> XaOptInt`; main's helper and
  its single caller were renamed to `xa_facet_opt_int` (no behavior change).
  All other functions from both parents are present (checked by name set
  diff: missing from main `[]`, missing from ours `[]`), including main's
  `OP_MAP_HAS`/`OP_IS_FACET`/`OP_SLEEP`/`OP_NOW_MS`/`OP_WITHIN_*`/
  `OP_TEMPDIR_OPEN`/`OP_PATH_REMOVE_TREE`, `run_inherit_env`, `is_facet`,
  `variant_matches`, `xa_debug_quote`, and this lane's
  `linux`/`mime`/`tui`/`diff`/`ini`/`env`/`fsroot`/`argv_words` handlers.
- `apps/bxsh/src/lower.blood` `CK_CALL_FN`: adopted main's new function-call
  lowering wholesale (it binds positional and named arguments by parameter
  name, fills omitted defaults, and lowers spread/rest lists) which
  supersedes this lane's named-argument-only block; the merged block is
  byte-identical to `origin/main`'s. Main's other lower-b2 lowering
  (placeholders, `is`, `retry`, `within`, `tempdir`, wait-until, run codes,
  spawn/wait) is untouched, and no function from either side is missing.
- `apps/bxsh/src/checker.blood`, `x12a_std.blood`, `ir.blood`, `lexer.blood`,
  `parser.blood` auto-merged; verified both sides survived (this lane's
  `linux`/`tui`/`mime`/`diff`/`ini` registration and `X12A_LINUX_NET_CONSTANTS`/
  `X12A_MIME_BUILTINS`, plus main's `CK_CALL_TEST_EXPECT` and related).

Merged-tree inputs and binaries:

| Input | Value |
| --- | --- |
| Merged main | `92f62240c4955d00daa2b2130c4ea10f84bbcbc9` |
| Merge commit | `6b68c15fb9e126bf0e372d46e0ad09ddb867b76d` |
| Compiler identity | `5e9418e7aad93f581ccfa2e62e9f1ac3c62b936e1dc39af84679fa0d7eeedb1c` (`dev-store HIT`) |
| Built `xsh` | 2,658,016 B, raw SHA-256 `d302dca8fee63f7a662157fe214ae020f32252752aca566652bab9a1afffa63c` (normalized `e476bef421ca89978632aa46ff2f9c9c7982c6178071557831eb012b336a2e64`, content `e103bb8f9a213f1ec90d3b205e1c6e84f1dabe144e18de4f58a772605403a7cb`) |
| Built `xsht` | 3,104,817 B, raw SHA-256 `b9b857de72b0125fcc6a3edb9550d52719ea3d9cb5bb2a7254d74e9db758202d` (normalized `9e19ddd2abf0472fe1a38f3c9d9026fe2628bb59cb308ac8a7b7468da99a5872`, content `6b91fb1c6f60193c100d3f6266b965734126b557eb80fa3151b2a7e041e99fd4`) |

Merged-tree gates (fresh DBs `db-merge-check` / `db-merge-test`,
`BLOOD_NO_VERDICT_CACHE=1 BLOOD_OBJ_CACHE=0`):

| Gate | Result |
| --- | --- |
| `dev-apps-build` | `dev-store HIT 5e9418e7...`, `bxsh.main` and `bxsht.main` `ok:true`, 0 diagnostics, `dev-apps-build: ok` (65 s) |
| `stage4 --json check` | `ok: true`, `diagnostics: []` (0 diagnostics) |
| `stage4 --json test bxsh` uncached | picked **215**, executed 215, cached 0, passed **215**, failed 0, skipped 0, refused 0, exit 0 (main `92f62240`'s 212 + this lane's 3 `frontier_std_module_more_*` tests) |
| S1 oracle | `pass: true`, `problems: []`, `verdict_counts: {"match": 7}` |
| x12a parity oracle | `pass: true`, `problems: []`, `verdict_counts: {"match": 2}` |
| x10cli argv oracle | `pass: true`, `problems: []`, `verdict_counts: {"match": 12}` |
| Protected strict-882 sweep (231 files / 2,561 tests, `--baseline apps/bxsh/compat/frontier/baseline.json --jobs 8 --timeout 10 --memory-mb 512`, elapsed 340.2 s) | matched **1,003** (882 protected + 121 extra), refused 0, differ 1,558; protected count **882**, matched **882**, regressed `[]`, problems `[]` |

All nine reference probes were re-run on the merged binaries and remain
byte-identical to the reference output. At the `92f62240` merge, modules
`yaml`, `csv`, `archive`, `compression`, `cli`, `net`, `dns`, `sqlite`,
`patch`, `elf`, `locale`, `crypto`, `ssh`/`tls`, `template`, `syntax`,
`utils`, `random`, `module` remained unregistered and failed closed at
lowering; the later `ea240a5e` merge registered `yaml`, `net`, `archive`,
`random` (see "Merged tree 2").

## Gates (pre-merge lane tree: base `ec0c5d49`, lane `9120e463`)

The gate and frontier numbers in this section and the later "Frontier measurement" section were measured before merging `origin/main`; the merged-tree (`6b68c15f`) numbers are in the "Merged tree" section above and in the merged protected sweep entry below.

All commands ran in `<WT>` with
`XDG_CACHE_HOME=<CACHE> TRANSFUSION_CACHE=<CACHE> HOME=<WT>/.work/home
TMPDIR=<WT>/.work/tmp BLOOD_COLOR=never`, and the staged workspace
`.work/chain/apps-ws` with per-worktree `BLOOD_STD_STORE=<WT>/.work/chain/dev-std-store`
and `BLOOD_OBJ_CACHE=0`.

```sh
sh bootstrap/buildlib-tasks build.xsh run apps/build
ENTRY=$(awk '$1 == "dev-store" && $2 == "HIT" { print $3 }' .work/chain/logs/dev-apps-build.log | tail -n 1)
STD_STORE="$PWD/.work/chain/dev-std-store"
(cd .work/chain/apps-ws && env BLOOD_NO_VERDICT_CACHE=1 BLOOD_STD_STORE="$STD_STORE" \
  BLOOD_OBJ_CACHE=0 "$ENTRY/stage4" --db "$PWD/../db-final-check4" --json check)
(cd .work/chain/apps-ws && env BLOOD_NO_VERDICT_CACHE=1 BLOOD_STD_STORE="$STD_STORE" \
  BLOOD_OBJ_CACHE=0 "$ENTRY/stage4" --db "$PWD/../db-final-test4" --json test bxsh)
```

| Gate | Result |
| --- | --- |
| `dev-apps-build` | `dev-store HIT 5e9418e7...`, `bxsh.main` and `bxsht.main` `ok:true`, 0 diagnostics, `dev-apps-build: ok` (82 s) |
| `stage4 --json check` fresh DB | `ok: true`, `diagnostics: []` (0 diagnostics), rc 0 |
| `stage4 --json test bxsh` uncached fresh DB | picked **199**, executed 199, cached 0, passed **199**, failed 0, skipped 0, refused 0, exit 0 (196 base + 3 new `frontier_std_module_more_*` tests) |
| S1 oracle (`scripts/oracle.py verify --reference-dir <MAIN>/.work/ref --candidate-dir .work/chain/out --reference-record apps/bxsh/compat/reference/reference-set.json --build-record receipts/oracle/build/reference-build.json --sanitize-receipts`) | `pass: true`, `problems: []`, `verdict_counts: {"match": 7}` |
| x12a parity oracle (`--selection apps/bxsh/parity/x12a-selection.tsv`, `receipts/TRF-23/reference-set.json`) | `pass: true`, `problems: []`, `verdict_counts: {"match": 2}` |
| x10cli argv oracle (`--selection apps/bxsh/parity/x10cli-argv-selection.tsv`, `receipts/TRF-39/argv-reference-set.json`) | `pass: true`, `problems: []`, `verdict_counts: {"match": 12}` |
| Protected strict-882 sweep (231 files / 2,561 tests, `--baseline apps/bxsh/compat/frontier/baseline.json --jobs 8 --timeout 10 --memory-mb 512`, elapsed 575.8 s) | matched **961** (882 protected + 79 extra), refused 0, differ 1,600; protected count **882**, matched **882**, regressed `[]`, problems `[]` |

## Reference evidence (probes)

`receipts/std-module-more/probes/` holds nine standalone XSH probes run
against the pinned reference `<MAIN>/.work/ref/xsh` and the candidate
`.work/chain/out/xsh`; every `*.reference.txt` is byte-identical to its
`*.candidate.txt` (diff rc 0).

| Probe | Covers |
| --- | --- |
| `linux_probe.xsh` | `linux.net_constants` (selected constants), `linux.socket`/`bind` error messages/kinds, `linux.privileges`, `linux.umount` fail-closed errors |
| `mime_probe.xsh` | `mime.lookup_ext` (case/leading dot), `mime.lookup_path` (compound `.tar.gz`), `mime.parse` (params, quoted values, malformed rejection) |
| `tui_probe.xsh` | ANSI style helpers, `left_pad`/`right_pad`, `cell_width`, `cell_clip`, `cell_slice`, `cell_left_pad`, `cell_right_pad`, `safe_single_line` |
| `diff_probe.xsh` | `diff.unified` hunks, context, same-file/no-newline/error cases |
| `fs_probe.xsh` | `Path.read_lines`/`chmod`/`truncate`, `fs.stat` follow flags, `fs.link`, `fs.set_times`, `Int.bit_and`/`bit_or`/`clear_bits`, `Str.base64_decode`, `Record.keys`/`Map.keys`/`values` ordering |
| `fsroot_probe.xsh` | `fs.open_root`/`tempdir`/`tempdir_in` roots, confinement, `mkdir`, `read_result`, `children`, `close`, symlink escape |
| `ini_probe.xsh` | `ini.decode`/`encode`/`write`/`read`, duplicate key and overwrite=false errors |
| `env_probe.xsh` | `env.get_or`/`get`/`bool`/`int` baseline spellings and error messages/kinds (run with `XSM_X=abc XSM_EMPTY= XSM_BOOL=true XSM_INT=42 XSM_SPACED_INT=' -42 ' XSM_BADINT=1_000 XSM_BADBOOL=maybe XSM_BOOLMIX=' TRUE '`) |
| `argv_probe.xsh` | `process.argv_words` quoting/escaping/empty words and rejection messages |

Reference semantics came from the pinned Rust source
`<MAIN>/.work/xsh-ref/src/modules/*.rs`, `src/runtime/eval/lowered_run/*`,
`crates/xsh-registry/src/{signature,records}`, and the reference XSH stdlib
(`stdlib/process.xsh` for `argv_words`, tests under `tests/xsh/stdlib/`).

## Modules and members added

- `checker.blood`: registered `linux`, `tui`, `mime`, `diff`, `ini` in
  `std_module_has_runtime`; added builtin record fields for
  `LinuxNetConstants` (all 323 constants from the reference), `LinuxPrivileges`,
  `MimeInfo`, `MimeParse`, `DiffResult`; typed `std_module_result` and
  `std_module_arg_type` for those modules (including `linux.net_constants`,
  `linux.socket`/net primitives, `linux.privileges`, `linux.namespaces`,
  `linux.run_in_namespaces`/`run_confined`, `linux.mount`/block ops,
  `mime.lookup_ext`/`lookup_path`/`parse`, `diff.unified`,
  `ini.decode`/`encode`/`read`/`write`, and `tui` arg/receiver types);
  `test.timeout` now returns `Unit` (reference void) instead of
  `Result[Unit, Error]`.
- `value.blood`: `Store.new_map_str_ints` for O(n) constant maps.
- `x12a_std.blood`: `X12A_LINUX_NET_CONSTANTS` (323 `NAME=VALUE` rows) and
  `Store.x12a_linux_net_constants`; `X12A_MIME_BUILTINS` table.
- `lower.blood`: function calls with named arguments (`f(a:, b:)`) are lowered
  by parameter name (`CK_CALL_FN` now maps named arguments to parameter slots
  and fills omitted defaults by parameter position). Previously named
  arguments were bound positionally, so e.g. `invoke(..., stdin: b"",
  timeout: 30s)` bound the timeout value to the `vars: Record` parameter; this
  blocked all `uu.invoke`-based applet tests at `unsupported method keys`.
- `evaluator.blood`, `call_module_core`/`call_module_host`:
  - `linux`: `net_constants` returns the full constant map. On macOS the net
    primitives (`socket`/`bind`/`listen`/`connect`/`accept`/`sendto`/
    `recvfrom`/`shutdown`/`getsockname`/`getpeername`/`setsockopt_*`/
    `getsockopt_*`/`set_socket_timeout`/`netlink_*`/`genl_family_id`/`ioctl`)
    fail closed with the reference kinds/messages (`<op> requires Linux`,
    kind `unsupported`); capability operations fail closed with kind
    `linux-privileges` (`ENOSYS`); remaining `linux.*` members fail closed
    with kind `linux-unsupported`.
  - `mime`: `lookup_ext`, `lookup_path`, `parse`.
  - `tui`: `reset`/`bold`/`dim`/colour helpers/`clear`/`home`/`erase_line`/
    `hide_cursor`/`show_cursor`, `left_pad`/`right_pad`, `cell_width`,
    `cell_clip`, `cell_slice`, `cell_left_pad`/`cell_right_pad`,
    `safe_single_line`, `read_secret`.
  - `diff`: `unified` (LCS line diff, context hunks, file names, no-newline
    markers, error kinds `diff`/`diff-read`).
  - `ini`: `decode`/`encode`/`read`/`write` (via `libs/formats/ini.blood`;
    kinds `CodecError.DuplicateKey`, `CodecError.UnsupportedValue`, `ini-write`).
  - `fs` module: `tempdir`, `tempdir_in`, `open_root`, `stat` (with
    `follow_symlinks`), `set_times` (`atime_ns`/`mtime_ns`/`*_now`/`*_sec`/
    `*_nsec`/`follow_symlinks`), `link` (symlink copy when not following);
    `fs.read_text`/`read_bytes`/`write`/`mkdir`/`remove`/`symlink` error
    messages/kinds now report OS errors (`fs-read`, `fs-write`, `fs-mkdir`,
    `fs-remove`, `fs-symlink`).
  - `FsRoot` methods (in `fsroot_call`): `host_path`/`host_path_result`,
    `close`, `exists`, `stat`/`metadata`, `read_text`/`read_bytes`, `readlink`/
    `readlink_result`, `read_result`, `children`, `open_root`, `write`/
    `write_atomic`/`write_new`, `mkdir` (`parents`, `mode`, inherited setgid),
    `chmod`, `remove`, `symlink`, `rename`, `fsync`, `read_regular`; root
    confinement rejects escaping paths and symlink escapes, temp roots are
    0700 and removed on `close`.
  - `Path` methods: `read_lines`, `chmod`, `truncate`; error kinds for
    `read_text`/`read_bytes`/`readlink`/`metadata`/`resolve`/`remove`/`write`/
    `mkdir` normalized (`fs-read`, `fs-readlink`, `fs-metadata`, `path-resolve`,
    etc.).
  - scalar/value methods: `Int.bit_and`, `Int.bit_or`, `Int.clear_bits`,
    `Int.float`; `Str`/`Bytes` `base64_decode` (kind `invalid-base64`);
    `Map.keys`/`Map.values` sorted by key; `Record.keys` sorted.
  - `env`: `get`, `get_or`, `bool` (trim+lowercase, only `1|true|yes|on` true,
    other present values false), `int` (trim, optional sign, checked i64,
    kind `env-int` message `environment value is not an integer`), `path`,
    `path_list`/`path_entries`, `list`/`entries` (sorted by name; `list`
    `Str` fields, `entries` `Bytes` fields); key validation rejects empty,
    NUL or `=` with kind `env-name` message `environment names cannot be empty
    or contain NUL or `=`; unset names return kind `env-missing` message
    `environment value is unset`; `path_entries` maps empty raw entries to
    `Path(".")`.
  - `process.argv_words`: strict shell-word parser matching
    `stdlib/process.xsh` (single/double quotes, escapes, quote concatenation,
    explicit empty words, rejects shell syntax characters and unterminated
    quotes with kind `argv-words` and reference messages).
  - `test.timeout`: returns `Unit` (no-op).
  - `unix.exec_env`: launches the command plan with an explicit environment
    map replacing the process environment (used by `uu-launch.xsh`).
- Unimplemented members stay fail closed: unknown members of registered
  modules return `EVAL_UNSUPPORTED` `unsupported module call <module>.<member>`.
  Unregistered modules (`yaml`, `csv`, `archive`, `compression`, `cli`, `net`,
  `dns`, `sqlite`, `patch`, `elf`, `locale`, `crypto`, `ssh`, `tls`,
  `template`, `syntax`, `utils`, `random`, `module`) still refuse lowering
  with `lower.unsupported: standard module call is not lowered`. Registered
  modules `toml`, `codec`, `shlex`, `json` retain only previously landed
  members. `test.mock`/`test.calls`/`test.linux_fake`/`test.unix_fake` and
  `fs.xattr_*`/`fs.lock`/`fs.mkfifo`/`fs.mknod`/`fs.copy_tree` etc. return
  `EVAL_UNSUPPORTED` at runtime.

## Files changed

- `apps/bxsh/src/checker.blood`
- `apps/bxsh/src/evaluator.blood`
- `apps/bxsh/src/lower.blood` (named-argument function-call lowering)
- `apps/bxsh/src/value.blood`
- `apps/bxsh/src/x12a_std.blood`
- `apps/bxsh/tests/frontier_lower_b_tests.blood` (fail-closed control moved
  from now-registered `linux.net_constants()` to still-unregistered
  `yaml.decode("a")`)
- `apps/bxsh/tests/frontier_std_module_more_tests.blood` (new: 3 seeded tests,
  covered below)
- `receipts/std-module-more/README.md` and
  `receipts/std-module-more/probes/*` (sanitized)

## Tests

`apps/bxsh/tests/frontier_std_module_more_tests.blood`:

1. `frontier_std_module_more_linux_mime_tui_diff_ini` — `linux.net_constants`
   constants, fail-closed `linux.socket` message/kind and `linux.privileges` /
   `linux.umount` kinds; `mime.lookup_ext`/`lookup_path`/`parse` values and
   `mime.lookup_ext("") == null` / missing returns null; `tui` styles, padding,
   width/clip/slice, `safe_single_line`; `diff.unified` exact output, no-change
   empty output, negative context and missing file errors; `ini.decode`/
   `encode`/`write`/`read` round trips and duplicate-key/unsupported-value/
   overwrite=false negative controls. Runs under `provide { Stdio.Capture,
   MemFs, Env.Test, SystemProcess, Libc }`.
2. `frontier_std_module_more_fs_methods_and_roots` — `Path.read_lines`/
   `chmod`/`truncate`/`read_text`/`read_bytes`/`readlink`/`metadata`/`resolve`,
   `fs.stat` (kinds, modes, mtime after `fs.set_times`, follow flag), `fs.link`
   (including error), error kinds for missing paths, `fs.symlink` error,
   `Str.base64_decode` positive and `%` invalid negative, `Int.bit_and`/
   `bit_or`/`clear_bits`, sorted `Record.keys`/`Map.keys`/`Map.values`,
   `fs.open_root` reads/writes/mkdir/stat/children/read_result/open_root child,
   close invalidates parent (`fs-root`), `fs.tempdir_in` 0700 mode and cleanup
   on close, `fs.tempdir` symlink escape rejection (`fs-root-read` and
   `fs-root-path`).
3. `frontier_std_module_more_negative_controls` — `fs.xattr_list` remains
   `EVAL_UNSUPPORTED` with `unsupported module call fs.xattr_list`, and
   `tui.left_pad("x", "not-int")` is rejected at check time with
   `check.type-mismatch`.

## Frontier measurement

### Targeted strict sweep (45 highest-row files, 1,292 tests)

Command:
`python3 scripts/frontier.py run --candidate <WT>/.work/chain/out/xsht --candidate-xsh <WT>/.work/chain/out/xsh --source <MAIN>/.work/xsh-ref --file <45 files from the main 0d112410 std-module-call rows> --jobs 8 --timeout 20 --memory-mb 768 --out-dir <WT>/.work/tmp/frontier-final2`.

Before: the same 45 files and 1,292 tests measured in this lane on the current
main binaries (`<WT>/.work/tmp/frontier-pre`, candidate `xsh` raw SHA-256
`bb93307a...`, `xsht` `1b07b92a...`). After: this lane's binaries above.

| Measure | Before (main) | After (this lane) |
| --- | ---: | ---: |
| matched | 0 | **11** |
| refused | 115 | 103 |
| differ | 1,177 | 1,178 |
| first cause `match` | 0 | 11 |
| first cause `outcome/passed-to-failed` | 1,104 | 1,093 |
| first cause `outcome/skipped-to-failed` | 49 | 61 |
| first cause `host-blocked/failed` | 19 | 19 |
| first cause `failure-class-only` | 4 | 4 |
| first cause `refused/lower.unsupported` | 115 | 103 |
| first cause `timeout/timeout` | 1 | 1 |

The 548 first-detail rows reporting `bxsh.unsupported: unsupported method keys`
(548 before) are eliminated (0 after); 12 `test-dhcp-integration` rows that
were `refused/lower.unsupported` before now pass check and fail only on the
test's expected namespace-skip path (`the kernel refuses user, mount and
network namespaces`, candidate `test.skip` outcome still unsupported by the
candidate xsht runner). New matched tests (11) are in
`core/tests/test-bb-tsort.xsh` (3), `test-bb-tar.xsh` (2),
`test-bb-cp.xsh`, `test-bb-cut.xsh`, `test-bb-sed-1.xsh`, `test-bb-seq.xsh`,
`test-bb-uniq.xsh`, `test-gnu-ls.xsh` (1 each). `unsupported module call`
details drop from 52 to 11 (remaining examples: `fs.umask`, `fs.xattr_list`,
`fs.xattr_set`). The remaining first detail buckets are deeper blockers:
254 awk applet output assertions, 70 `failed to spawn ${ctx.xsh_bin}`, 55/103
standard-module-call lowering in child scripts, 23 `NK_IS`, 16 value budget,
14 invalid UTF-8, 14 status assertions, 14 `NK_SPREAD`, `NK_PAT`, etc.

### Protected strict-882 sweep (231 files, 2,561 tests)

Command:
`python3 scripts/frontier.py run --candidate <WT>/.work/chain/out/xsht --candidate-xsh <WT>/.work/chain/out/xsh --source <MAIN>/.work/xsh-ref --file <each of the 231 protected files from apps/bxsh/compat/frontier/baseline.json> --baseline apps/bxsh/compat/frontier/baseline.json --jobs 8 --timeout 10 --memory-mb 512 --out-dir <WT>/.work/tmp/frontier-protected`.

Result: elapsed 575.8 s, 2,561 tests; **matched 961** (882 protected + 79 extra non-protected matches), refused 0, differ 1,600; `problems: []`; `protected: {count: 882, matched: 882, regressed: []}`. Candidate hashes in run.json match the built binaries above. First causes across all 2,561 rows: `match` 961, `outcome/passed-to-failed` 1,556, `outcome/skipped-to-failed` 20, `timeout/timeout` 13, `error/trap-integer_overflow` 4, `error/trap-requires_violation` 3, `error/memory-limit` 2, `error/exit-1` 1, `signaled/signal-11` 1.

### Supplementary module stdlib sweep (18 files, 285 tests)

Command:
`python3 scripts/frontier.py run --candidate <WT>/.work/chain/out/xsht --candidate-xsh <WT>/.work/chain/out/xsh --source <MAIN>/.work/xsh-ref --file tests/xsh/stdlib/{mime,tui,diff,ini,config-codecs,env,env_path_list,process,shlex,fs,fs_children,fs_prims,fs_root_methods,fs_root_lifetime,fs_root_children,fs_root_readlink_result,linux,linux_net}.xsh --jobs 4 --timeout 20 --memory-mb 768 --out-dir <WT>/.work/tmp/frontier-supp`.

Before: the frozen main `0d112410` complete sweep
(`<MAIN>/.work/frontier/main-0d1-run-b/frontier.tsv`) rows for these 18 files:
matched 8 (7 `shlex` + 1 `fs_children`), refused 264, differ 13 (total 285).
After: matched **44**, refused 231, differ 10 (elapsed 58 s).

| File | Before (main 0d1) | After |
| --- | --- | --- |
| `tests/xsh/stdlib/mime.xsh` | 11 refused | **11 matched** |
| `tests/xsh/stdlib/tui.xsh` | 15 refused | **13 matched**, 2 differ |
| `tests/xsh/stdlib/diff.xsh` | 1 refused | **1 matched** |
| `tests/xsh/stdlib/ini.xsh` | 6 refused | **6 matched** |
| `tests/xsh/stdlib/shlex.xsh` | 7 matched, 1 differ | **8 matched** |
| `tests/xsh/stdlib/fs_root_lifetime.xsh` | 8 differ | **3 matched**, 5 differ |
| `tests/xsh/stdlib/fs_root_children.xsh` | 3 differ | **1 matched**, 2 differ |
| `tests/xsh/stdlib/fs_children.xsh` | 1 matched | **1 matched** |
| `tests/xsh/stdlib/env.xsh` | 20 refused | 20 refused (`XSH_ESTR_WORD` resolution) |
| `tests/xsh/stdlib/env_path_list.xsh` | 6 refused | 6 refused |
| `tests/xsh/stdlib/process.xsh` | 43 refused | 43 refused (check/lower gaps) |
| `tests/xsh/stdlib/fs.xsh` | 34 refused | 34 refused (checker gaps: `check.slice-type`, type-mismatch, `NK_PIPE`) |
| `tests/xsh/stdlib/fs_prims.xsh` | 50 refused | 50 refused (same) |
| `tests/xsh/stdlib/fs_root_methods.xsh` | 27 refused | 27 refused (same) |
| `tests/xsh/stdlib/config-codecs.xsh` | 11 refused | 11 refused |
| `tests/xsh/stdlib/linux.xsh` | 14 refused | 14 refused |
| `tests/xsh/stdlib/linux_net.xsh` | 26 refused | 26 refused |
| `tests/xsh/stdlib/fs_root_readlink_result.xsh` | 1 differ | 1 differ |

Remaining supplementary first causes: `refused/lower.unsupported` 95,
`refused/check.type-mismatch` 66, `refused/check.slice-type` 50,
`refused/check.unresolved-name` 20, `outcome/passed-to-failed` 10; detail
highlights are `NK_PIPE predicate stage requires a callable` 57,
`cannot slice Any` 50, `standard module call is not lowered` 38, and
`unresolved name XSH_ESTR_WORD` 20 (the `e"..."` error-string form in
`env.xsh`).


### Merged-tree protected strict-882 sweep (231 files, 2,561 tests)

Command:
`python3 scripts/frontier.py run --candidate <WT>/.work/chain/out/xsht --candidate-xsh <WT>/.work/chain/out/xsh --source <MAIN>/.work/xsh-ref --file <each of the 231 protected files from apps/bxsh/compat/frontier/baseline.json> --baseline apps/bxsh/compat/frontier/baseline.json --jobs 8 --timeout 10 --memory-mb 512 --out-dir <WT>/.work/tmp/frontier-protected-merge`.

Result on merged tree (`6b68c15f`, binaries `xsh` raw `d302dca8...` / `xsht` raw `b9b857de...`): elapsed 340.2 s, 2,561 tests; **matched 1,003** (882 protected + 121 extra non-protected matches), refused 0, differ 1,558; `problems: []`; `protected: {count: 882, matched: 882, regressed: []}`. First causes across all 2,561 rows: `match` 1,003, `outcome/passed-to-failed` 1,513, `outcome/skipped-to-failed` 20, `timeout/timeout` 12, `error/trap-integer_overflow` 4, `error/exit-1` 3, `error/trap-requires_violation` 3, `error/memory-limit` 2, `signaled/signal-11` 1.

## Gaps and deferred items

- Reference modules still unregistered (fail closed at checker/lower) at
  this lane's tip: `csv`, `compression`, `cli`, `dns`, `sqlite`, `patch`,
  `elf`, `locale`, `crypto`, `ssh`/`tls`, `template`, `syntax`, `utils`,
  `module` (`yaml`, `net`, `archive`, `random` were registered by main's
  `ea240a5e` repomod-exec merge; before that they were unregistered);
  `toml`/`codec`/`json`/`shlex` retain only their previously landed members.
- `hash` extended algorithms (`sha224/384`, `sha3`, `shake`, `blake2b`,
  `blake3`, `sm3`) are not added; `hash.checksum`/`checksum_stdin` remain as
  previously typed/any-typed and unimplemented at runtime if reached.
- `fs.lock`/`lock_identity`/`unlock`, `fs.xattr_*`, `fs.mkfifo`/`mknod`,
  `fs.copy_tree`/`copy_file`, `fs.statvfs`/`filesystem_stats`, `fs.walk`/`files`/
  `dirs`, `fs.project_root`/`user_root`/`gitroot`, `fs.tempfile` and
  `fs.install*`/`chown`/`set_owner`/`fsync`(module-level) remain fail-closed or
  unimplemented; `FsRoot` `walk`/`files`/`dirs`/`extract`/`mount_for`/`mounts`/
  `tempdir`(root method)/`command`/`filesystem_stats`/`syncfs`/`read_chunks`
  also fail closed.
- `linux` non-net runtime is macOS fail-closed only; no Linux qualification is
  claimed. `linux.run_in_namespaces`/`run_confined` return generic `Error`
  rather than the reference `ProcessError` result type because the current
  checker does not widen `Result[T, Family]` into `Result[T, Error]` (the
  existing `core/tests/test-dhcp-integration.xsh` record expects
  `Result[Status, Error]`); this is a checker inference gap outside this
  slice (tracked by the frontier-type-mismatch lane).
- `test.mock`/`test.calls`/`test.linux_fake`/`test.unix_fake` are typed (from
  the existing checker table) but fail closed at runtime with
  `unsupported module call`; `test.timeout` is a no-op.
- `process.argv_words` treats non-ASCII bytes as ordinary word bytes rather
  than applying Unicode whitespace classification; ASCII traversal, quoting,
  escaping, and rejection cases match the reference probes.
- Named-argument lowering fix is limited to function calls (`CK_CALL_FN`);
  named arguments to imported std modules and methods already flowed through
  `CK_CALL_MODULE`/`CK_CALL_METHOD_NATIVE`. Variadic functions with named
  arguments are handled by appending named rest arguments after positional
  rest arguments; no reference test exercised that combination.
- Environment values containing invalid UTF-8 replace/report as unsupported
  paths per current string model; `env.list`/`env.entries` use the host
  environment snapshot (test overlays honored in core evaluator).
- `fs` binary reads still use the existing String/UTF-8 bytes model; binary
  files with invalid UTF-8 in text reads report `invalid utf-8 in file` as
  before.
- Linux/musl/ELF qualification is deferred; only macOS arm64 was run.
