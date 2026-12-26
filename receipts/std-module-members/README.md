# Standard module members lane — Path.parse_bytes, hash, user/group, applet, bytes

Scope: macOS arm64 (`aarch64-apple-darwin`) only. This receipt covers the
compatibility-frontier lower/evaluation slice for checked-but-unlowered
standard module members; it is not platform qualification and makes no Linux,
musl or ELF claim. Production XSH and the frozen reference source
`<MAIN>/.work/xsh-ref` were not modified.

`<WT>` is the lane worktree, `<MAIN>` the main checkout and `<CACHE>` the
shared cache.

## Inputs

| Input | Value |
| --- | --- |
| Base main | `ee4b1446` (`ee4b14461f4180fc42ebc7f610d5439fb44727a0`) |
| Lane branch | `lane/std-module-members` |
| Compiler identity | `5e9418e7aad93f581ccfa2e62e9f1ac3c62b936e1dc39af84679fa0d7eeedb1c` (`dev-store HIT`) |
| Shared dev store entry | `<CACHE>/devbuild/entries/5e9418e7aad93f581ccfa2e62e9f1ac3c62b936e1dc39af84679fa0d7eeedb1c` |
| `stage4` SHA-256 | `c3ee21e946aedfb12469d5bb210bc942593ff98e915c6a04df65faba6e66e348` (45,679,059 B) |
| Entry manifest SHA-256 | `7236e6d11d820ddc56d0ebd86547eae91bc05d21c0ad98357b74f7904e019274` |
| Sealed std-store manifest SHA-256 | `345972e6124c3c35dcfa9df5095890a7af920673349419a5362148a933efc83d` |
| Built `xsh` | 2,276,720 B, raw SHA-256 `2472d95974c013460bc82d25dba2bb6e15d2720b501c7482379d5a5afac94a66` (normalized `c896fd22ec19fc0deca1162ee641d52d14434f45a94636dd68ab4f06effd740f`, content `32a47e065223f180122f8974079f1829bccd9e195099560764b7524ad0f87dc1`) |
| Built `xsht` | 2,524,913 B, raw SHA-256 `73ff35a929db7febaa81a6016cc4cc10f7e11a7fdca499087c47f15a1b34d55b` (normalized `89827881ef1eed30783758e5b300deab6806dfba66d0a2b33cd2becdb9d6c28b`, content `68e01acb7168daeb16505ca0e90670e077dc76e9aeade4131c4a36afc02fd7de`) |
| Host | macOS arm64 (Darwin/arm64) |
| Frontier baseline | `apps/bxsh/compat/frontier/baseline.json` (strict-v1, protected **882** over **231** files) |

## Combined tree (origin/main `86447160` + origin/lane/std-unix-module `29ea3494`)

`origin/main` advanced to `86447160` (`docs(receipts): record merged-tree
check-display verification`, including `d8b2e8e1` spawn-postfix + strict
ratchet 882 + `repomod-check-display`) and was merged in `09575e9b`.
`origin/lane/std-unix-module` (`29ea3494`, base `d42c4fca`, implementing
`path.absolute` and `unix.*` fd/pty/id/cpu_features in checker/evaluator) was
merged in `2d5d666b`.

Conflict resolution summary (keeping both sides):

- `apps/bxsh/src/checker.blood` `std_module_has_runtime`: union of this lane's
  `user`, `group`, `hash`, `applet` entries with their `path`, `unix` entries.
- `apps/bxsh/src/evaluator.blood`: kept this lane's `call_module_core` body
  (`Path.parse_bytes`, `applet`, `hash`, `user`, `group`, `bytes` additions)
  and merged their unix/path constants, helper functions and `path.absolute`
  / `unix.*` dispatch into the same function; the function signature carries
  `std.os.Libc` needed by their fd/pty helpers. `VK_DIGEST` in `value.blood`
  and `x12a_std.blood` was untouched by their side.
- `apps/bxsh/tests/frontier_lower_b_tests.blood`: their fail-closed control
  used `hash.sha256("x")` (unimplemented on their base); with `hash`
  registered in the combined tree it now checks/type-mismatches, so the
  control was changed to the still-unregistered `linux.net_constants()` and
  still asserts `lower.unsupported: standard module call is not lowered`.

Combined-tree inputs:

| Input | Value |
| --- | --- |
| Merged main | `86447160` (merge commit `09575e9b`) + `lane/std-unix-module` `29ea3494` (merge commit `2d5d666b`) |
| Compiler identity | `5e9418e7aad93f581ccfa2e62e9f1ac3c62b936e1dc39af84679fa0d7eeedb1c` (`dev-store HIT`) |
| Built `xsh` | 2,326,432 B, raw SHA-256 `8fe1c433d63cad302ca53b6737eba9faf4c0a1ddb3721d5a1d116179ea3f3d3a` (normalized `a812b28733c6ecfac1c45025e7da669db98a4ed845ff7f97d2e857f3a39d0d1f`, content `f091f03ecc0cd91f218ff29a65016066af20ef88a190ed4e6d3ab15d2990b6b5`) |
| Built `xsht` | 2,574,641 B, raw SHA-256 `9fd4f62f2316fe3bce501f4a6c422a987aec4e304731a9128342796a760cea09` (normalized `a950cd502990d6ed6993dfcf6ce01404668925c5038e21eca5adc4423c3ef83f`, content `22e3cf63498f81701cfca21f9f0b3b049705f947a9886090c29d2db85d37cd96`) |
| Frontier baseline | `apps/bxsh/compat/frontier/baseline.json` (strict-v1, protected **882** over **231** files) |

Combined-tree gates (fresh DBs `db-stdmod-merged-check` /
`db-stdmod-merged-test`, `BLOOD_NO_VERDICT_CACHE=1 BLOOD_OBJ_CACHE=0`):

| Gate | Result |
| --- | --- |
| `dev-apps-build` | `dev-store HIT 5e9418e7...`, `bxsh.main` and `bxsht.main` `ok:true`, 0 diagnostics, wrapper ok (80 s) |
| `stage4 --json check` | `ok: true`, `diagnostics: []` (0 diagnostics), rc 0 |
| `stage4 --json test bxsh` uncached | picked **184**, executed 184, cached 0, passed **184**, failed 0, skipped 0, refused 0, exit 0 (177 main + 3 `frontier_unix_path_*` + 4 `frontier_std_module_members_*`) |
| S1 oracle | `pass: true`, `problems: []`, verdicts `{"match": 7}` |
| x12a parity oracle | `pass: true`, `problems: []`, verdicts `{"match": 2}` |
| x10cli argv oracle | `pass: true`, `problems: []`, verdicts `{"match": 12}` |
| Protected strict-882 sweep | 231 files / 2,561 tests, elapsed 709.7 s (jobs 4, timeout 10 s, memory 512 MiB), `--baseline apps/bxsh/compat/frontier/baseline.json`: matched **889** (882 protected + 7 extra), refused 0, differ 1,672, protected **count 882, matched 882, regressed `[]`, problems `[]`** |

Combined-tree first diagnostics on the previously blocked uu files:
`core/tests/support/uu.xsh`, `core/tests/test-uu-cp-2.xsh` and
`core/tests/test-csplit.xsh` now check/lower with no diagnostics (no
`lower.unsupported`); `core/tests/test-uu-ls-2.xsh` stops first at
`linux.net_constants()` (`core/tests/test-uu-ls-2.xsh:931`, linux module not
registered in this slice). The earlier `Path.parse_bytes`, `unix.open_fd` and
`unix.id` first blockers are gone on the combined tree.

Combined-tree targeted frontier (same files plus unix/path stdlib, 139 tests,
`--out-dir .work/frontier/stdmod-merged-targeted`):

| File | Baseline (73-file set) | Combined tree |
| --- | --- | --- |
| `core/tests/test-uu-cp-2.xsh` | 80 refused (`Path.parse_bytes`) | 80 differ (0 refused; first causes are runtime `unsupported method keys` 63, `chmod` 6, `fs.set_times` 6, `fs.link`/`fs.mkfifo` and `NK_CALL` in applets) |
| `core/tests/test-csplit.xsh` | 12 refused | 12 differ (9 passed-to-failed, 2 `/dev/full` skipped, 1 host-blocked) |
| `tests/xsh/stdlib/hash.xsh` | 12 refused | **9 matched**, 3 differ (extended algorithms) |
| `tests/xsh/stdlib/path.xsh` | 13 refused | 13 refused (`NK_RUN` run form lowering, other lane) |
| `tests/xsh/stdlib/unix.xsh` | 22 refused | 22 refused (`NK_PAT` pattern lowering, other lane) |

Totals for the 5-file combined targeted sweep: 139 tests, matched 9, refused
35, differ 95 (`passed-to-failed` 92, `skipped-to-failed` 2,
`host-blocked/failed` 1).

## Members lowered and evaluated

- `Path.parse_bytes`: the checker already typed `Result[Path, Error]` and tagged
  `CK_CALL_STD`; `lower.blood` now lowers the one-argument `Path.parse_bytes`
  call (positional or named `bytes`) to `OP_CALL_MODULE`, and
  `evaluator.blood` validates NUL bytes and returns `Ok Path` or
  `Err` with message `paths cannot contain NUL bytes` and kind `nul-path`.
  `Path.bytes()` and `Path.display()` methods are implemented too.
- `bytes` module members implemented in the evaluator:
  `human`, `squeeze`, `repeat_prefix_count`, `pack_le`, `pack_be`,
  `unpack_le`, `unpack_be` (joining the existing `from_text`, `concat`,
  `zero`, `from_ints`, `lines`); invalid `from_ints` values use kind
  `bytes-from-ints`, and pack/unpack widths are 1, 2, 4, or 8 with the
  reference messages.
- `hash` module enabled in the checker runtime table (`std_module_has_runtime`)
  and implemented: `md5`/`sha1`/`sha256`/`sha512` (Bytes -> Digest and
  Path -> `Result[Digest, Error]` overload typed in `Checker.std_call`),
  `crc32`/`crc32c`, `digest_file` (md5/sha1/sha256/sha512), `verify_file`
  (md5/sha1/sha256/sha512 named checksum with `checksum-format` and
  `checksum-mismatch` errors), and `parse_check_line` (typed `HashCheckLine`
  record with `hex`, `path`, `binary`). `Digest` is a distinct `VK_DIGEST`
  value storing its hex text with `.hex()` and `.base64()` methods; `Bytes`
  exposes `.hex()`, `.base64()`, `.base32()`, `.md5()`, `.sha1()`,
  `.sha256()`, `.sha512()`.
- `user` module enabled and implemented: `current`, `lookup`, `by_uid` via the
  host passwd query `/usr/bin/id -P` with `user-not-found` and `user-name`
  error kinds.
- `group` module enabled and implemented: `current`, `lookup`, `by_gid` via
  `/usr/bin/id -g` and `/usr/bin/dscacheutil -q group` with `group-not-found`,
  `group-name`, and `gid-range` error kinds.
- `applet` module enabled and implemented: `current_euid`.
- `process.current_pid` now returns `Result[Int, Error]` to match the checker,
  and `process.kill` is implemented with numeric, `EXIT`, and `SIG*` signal
  names plus `pid-range` / `invalid-signal` errors.

Unimplemented members remain fail-closed (`EVAL_UNSUPPORTED` at runtime or
`lower.unsupported` / `check.unknown-module-api` at check/lower):
`user.add`/`remove`/`groups`, `group.add`/`remove`, the remaining `applet`
members, extended `hash` algorithms and streaming/checksum APIs,
`bytes.unpack_float` and file-backed `bytes` members.

## Reference probes

Reference commands ran from `<MAIN>/.work/xsh-ref` with
`<MAIN>/.work/ref/xsh` / `<MAIN>/.work/ref/xsht` versus
`<WT>/.work/chain/out/xsh` / `<WT>/.work/chain/out/xsht`.

- `Path.parse_bytes(b"byte/path")?` printed `byte/path` in both;
  `Path.parse_bytes(bytes.from_ints([97, 0, 98])?)` returned `Err` with
  message `paths cannot contain NUL bytes` in both.
- Hash probe: `sha256(b"abc")` hex
  `ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad`,
  base64 `ungWv48Bz+pBQUDeXa4iI7ADYaOWF3qctBD/YfIAFa0=`,
  md5 `900150983cd24fb0d6963f7d28e17f72`, sha1
  `a9993e364706816aba3e25717850c26c9cd0d89d`, sha512
  `ddaf35a193617abacc417349ae20413112e6fa4e89a97ea20a9eeee64b55d39a2192992a274fc1a836ba3c23a3feebbd454d4423643ce80e2a9ac94fa54ca49f`,
  crc32 `3421780262`, crc32c `3808858755`; path digest and
  `verify_file` pass/mismatch/format kinds match.
  `parse_check_line` fields and separator handling match.
- Bytes probe: `human(-1/0/9/1023/1024/1536/10240/1048576/5368709120)` ->
  `-/0/9/1023/1.0K/1.5K/10K/1.0M/5.0G`; pack/unpack round trips
  (`3412`, `01020304`, `4660`, `16909060`); squeeze/repeat prefix values and
  error messages (`byte must be between 0 and 255`, `pattern must not be
  empty`, `width must be 1, 2, 4, or 8`) match.
- Host probe: `user.current`/`by_uid`/`lookup`, `group.current`/`by_gid`/
  `lookup`, `applet.current_euid`, `process.current_pid`, and `process.kill`
  invalid pid/signal errors match; missing user/group return
  `user was not found` / `group was not found` error records with kinds
  `user-not-found` / `group-not-found`.
- Probe scripts `pm.xsh`, `pb.xsh`, `ph.xsh`, `pe.xsh` produced byte-identical
  stdout and exit status 0 under reference and candidate.

First-diagnostic shifts after lowering `Path.parse_bytes`:

| File | Before first diagnostic | After first diagnostic |
| --- | --- | --- |
| `core/tests/support/uu.xsh` | `Path.parse_bytes` at line 202 (`lower.unsupported`) | `unix.open_fd` at line 280 (`lower.unsupported`, `unix.*` lane) |
| `core/tests/test-uu-cp-2.xsh` | `Path.parse_bytes` (via `uu.xsh`) | `unix.id()` at line 765 (`lower.unsupported`, `unix.*` lane) |
| `core/tests/test-csplit.xsh` | `Path.parse_bytes` at line 238 (`lower.unsupported`) | clean check/lower |

## Seeded tests

`apps/bxsh/tests/frontier_std_module_members_tests.blood` adds four native
Blood tests:

- `frontier_std_module_members_path_parse_bytes`: positive parse/display/bytes
  path and NUL error message; negative `Path.parse_bytes(1)` is
  `check.type-mismatch`.
- `frontier_std_module_members_hash_vectors_and_files`: digest vectors,
  base64/hex methods, path overload, `verify_file` pass/format/mismatch,
  `parse_check_line` fields and error, bytes `human`/pack/unpack/squeeze/
  repeat-prefix values and errors; negative unknown module API
  (`check.unknown-module-api`).
- `frontier_std_module_members_user_group_applet_process`: host account/group
  lookup round trips and error kinds, euid, current pid and kill error kinds.
- `frontier_std_module_members_unimplemented_members_fail_closed`: `user.add`,
  `group.remove`, `applet.current_exe`, and `bytes.unpack_float` remain
  `EVAL_UNSUPPORTED`.

## Gates

All commands ran from `<WT>` with
`XDG_CACHE_HOME=<CACHE> TRANSFUSION_CACHE=<CACHE> HOME=<WT>/.work/home
TMPDIR=<WT>/.work/tmp BLOOD_COLOR=never`.

- Build: `sh bootstrap/buildlib-tasks build.xsh run apps/build` ->
  `dev-store HIT 5e9418e7...`, `bxsh.main` and `bxsht.main` `ok:true`,
  wrapper/post-build verify OK, total 145 s. (Log
  `<WT>/.work/chain/logs/dev-apps-build.log`.)
- Workspace check:
  `(cd <WT>/.work/chain/apps-ws && env BLOOD_NO_VERDICT_CACHE=1 BLOOD_STD_STORE=<WT>/.work/chain/dev-std-store BLOOD_OBJ_CACHE=0 "$ENTRY/stage4" --db <WT>/.work/chain/db-stdmod-check2 --json check)`
  -> `ok: true`, `diagnostics: []` (0 diagnostics), rc 0.
- bxsh tests:
  `(cd <WT>/.work/chain/apps-ws && env BLOOD_NO_VERDICT_CACHE=1 BLOOD_STD_STORE=<WT>/.work/chain/dev-std-store BLOOD_OBJ_CACHE=0 "$ENTRY/stage4" --db <WT>/.work/chain/db-stdmod-test2 --json test bxsh)`
  -> picked 171, executed 171, cached 0, passed 171, failed 0, skipped 0,
  refused 0, exit 0 (167 base + 4 new
  `frontier_std_module_members_*`).
- S1 oracle: `pass: true`, `problems: []`, verdicts `{"match": 7}`.
- x12a parity oracle: `pass: true`, `problems: []`, verdicts `{"match": 2}`.
- x10cli argv oracle: `pass: true`, `problems: []`, verdicts `{"match": 12}`.
- Protected strict-882 sweep: 231 files / 2,561 tests, elapsed 1,239.3 s
  under heavy host load (load average ~70, jobs 4, timeout 10 s, memory 512
  MiB), `--baseline apps/bxsh/compat/frontier/baseline.json`: matched **883**
  (882 protected + 1 extra), refused 0, differ 1,678, protected **count 882,
  matched 882, regressed `[]`, problems `[]`**.

## Targeted frontier measurement

Command:
`python3 scripts/frontier.py run --candidate <WT>/.work/chain/out/xsht --candidate-xsh <WT>/.work/chain/out/xsh --source <MAIN>/.work/xsh-ref --file tests/xsh/stdlib/hash.xsh --file tests/xsh/stdlib/hash_stream.xsh --file tests/xsh/stdlib/user.xsh --file tests/xsh/stdlib/group.xsh --file core/tests/test-join.xsh --file dev/tests/test-bench.xsh --file core/tests/test-csplit.xsh --jobs 4 --timeout 20 --memory-mb 768 --out-dir <WT>/.work/frontier/stdmod-final-targeted`.

Before (frozen frontier baseline `frontier.tsv.gz`, same 7 files, 73 tests):
`refused 73` (all `refused/lower.unsupported`).

After: 73 tests: **matched 9**, **refused 38**, **differ 26**
(`outcome/passed-to-failed` 22, `host-blocked/failed` 2,
`outcome/skipped-to-failed` 2).

| File | Before (73 refused) | After |
| --- | --- | --- |
| `tests/xsh/stdlib/hash.xsh` | 12 refused | **9 matched**, 3 differ (`unsupported digest algorithm` for sha3/shake/sm3/blake2b/blake3 vectors) |
| `tests/xsh/stdlib/hash_stream.xsh` | 6 refused | 6 refused (`NK_YIELD: yield outside collect is not lowered`) |
| `tests/xsh/stdlib/user.xsh` | 9 refused | 9 refused (`unix.id()` standard module call) |
| `tests/xsh/stdlib/group.xsh` | 3 refused | 3 refused (`NK_RUN: unknown run form is not lowered`) |
| `core/tests/test-join.xsh` | 11 refused | 11 differ (child applet runtime gaps: unsupported method `bytes`, other constructs) |
| `dev/tests/test-bench.xsh` | 20 refused | 20 refused (`unix.id()` in performance bench module) |
| `core/tests/test-csplit.xsh` | 12 refused | 12 differ (9 passed-to-failed, 2 skipped-to-failed `/dev/full`, 1 host-blocked `unsupported method bytes`) |

## Files changed

- `apps/bxsh/src/lower.blood`: lower `Path.parse_bytes` `CK_CALL_STD` to
  `OP_CALL_MODULE`.
- `apps/bxsh/src/checker.blood`: enable `user`, `group`, `hash`, `applet`
  runtime modules; `HashCheckLine` record fields; `hash` Path overload result
  typing.
- `apps/bxsh/src/evaluator.blood`: `Path.parse_bytes` (plus `Path.bytes`/
  `display`), hash/user/group/applet handlers, `process.current_pid` result and
  `process.kill`, bytes pure members, digest value and Bytes/Digest methods.
- `apps/bxsh/src/value.blood`: `VK_DIGEST` and `Store.new_digest`.
- `apps/bxsh/src/x12a_std.blood`: include `VK_DIGEST` in value ordering.
- `apps/bxsh/tests/frontier_std_module_members_tests.blood`: four seeded tests.
- `receipts/std-module-members/README.md`: this receipt.

## Standards review

`standards select --base ee4b1446` selected `executable-contracts` and
`typed-values`. `standards gate --base ee4b1446` prepared the review of commit
`8ad53ce4` (reviewer brief under `<MAIN>/.work/wt`, evidence below).

- `executable-contracts`: the behavior is exercised by the four seeded Blood
tests (positive and negative controls) and the reference probes; no prose
contract was deleted or weakened. **must-fix:** none.
- `typed-values`: the new evaluator handlers dispatch module member, digest
algorithm and signal names using the existing string-keyed module dispatch
tables (matching `std_module_result`/`std_module_arg_type` and the reference's
`Str` API parameter types); no decision branches on error text or stderr.
Host account/group text from `/usr/bin/id -P` and
`/usr/bin/dscacheutil -q group` is parsed in one boundary pair
(`xa_id_lookup`/`xa_group_query`), and the probe values are pinned by the
host test plus the recorded reference transcript. **must-fix:** none;
**consider:** a synthetic fixture test of those two text parsers alone is not
committed (host tests exercise them against this macOS host).

## Gaps / deferred

- `unix.*` and `path.*` module members remain the concurrent
  `std-unix-module` lane's scope. After this slice, the 178 uu-helper files
  blocked by `Path.parse_bytes` now stop first at `unix.open_fd` in
  `core/tests/support/uu.xsh:280` or `unix.id()` in test bodies; the large
  `Path.parse_bytes` lowering bucket is removed but those tests remain
  refused until that lane lands.
- Raw non-UTF-8 byte values and XSH bytes-literal escape decoding remain a
  pre-existing candidate value-representation gap: `b"\xff"`-style literals
  and bytes >= 128 are not faithfully representable in the candidate `str`
  store, so non-UTF-8 path/byte tests and bytes methods producing bytes >= 128
  still differ or fail closed. `bytes.pack_*` and `bytes.from_ints` follow the
  existing UTF-8 encoding path for >= 128 and are only exact for bytes < 128.
- `hash`: `sha224`, `sha384`, `sha3`, `shake*`, `sm3`, `blake2b`, `blake3`,
  `checksum`, `checksum_stdin`, `digest_stdin`, and `digest_stream` are not
  implemented (fail-closed).
- `user.groups`, `user.add`, `user.remove`, `group.add`, `group.remove` are
  not implemented (fail-closed); `user.xsh`/`group.xsh` also wait on `unix.id`
  and `NK_RUN` lowering from other lanes.
- `linux.*` (including `net_constants`/`privileges`), `fs.*` missing members,
  `mime.*`, `diff.*`, `yaml.*`, `toml.*`/`ini.*`/`csv.*`/`codec.*` remaining
  members and other standard module families remain fail-closed / not lowered
  in this bounded slice.
- `bytes.unpack_float`, `bytes.read_at`, `bytes.write_at`, `bytes.zero_at`,
  `bytes.resize`, `bytes.copy`, `bytes.copy_file` remain `EVAL_UNSUPPORTED`.
- `process.kill` maps only pid-range/invalid-signal errors explicitly; other
  kill failures use kind `process-kill` rather than distinguishing
  `process-missing`/`permission-denied`. Other `process` members
  (`parent_pid`, `group_id`, `which`, `script_path`, limits, scheduling) remain
  fail-closed where not already implemented.
- Full-scope strict frontier sweep (1,235 files / 17,829 tests) was not run in
  this lane; measurements are the targeted 7-file sweep and the protected
  231-file strict-882 sweep.
