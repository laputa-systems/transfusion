# sdk-identity: selected host SDK in the dev-build identity

Owner steering 9fdbf31c item 1 (record the selected host SDK's version and verified content
identity in the dev-build identity/cache key). No app source, pin, lock or shared-file change.

| Field | Value |
| --- | --- |
| Host | macOS 27.3.1 (build 26C91), Darwin 27.3.0 arm64, Apple clang 21.0.0 (`clang-2100.4.1.1`) |
| Selected SDK (`SDKROOT`) | `/Applications/Xcode.app/Contents/Developer/Platforms/MacOSX.platform/Developer/SDKs/MacOSX.sdk` (SDK 27.2, Xcode 27.2) |
| Default SDK (unset `SDKROOT`) | `/Library/Developer/CommandLineTools/SDKs/MacOSX27.3.sdk` (SDK 27.3, host CLT default) |
| New dev-build identity (SDK 27.2, sealed) | `23bbda29cabbb774133e1eae8dc5eb7200ef6efbce6c4a430de88f5794247ca0` |
| Sealed entry | `<store>/entries/23bbda29cabbb774133e1eae8dc5eb7200ef6efbce6c4a430de88f5794247ca0` |
| Sealed identity record | `<store>/identities/23bbda29cabbb774133e1eae8dc5eb7200ef6efbce6c4a430de88f5794247ca0.tsv` (copy: [`dev-identity.tsv`](dev-identity.tsv), sha256 `23bbda29…`) |
| Default SDK 27.3 identity (not sealed) | `dd5c0ab1ba84e23943ae3323edfe9991658a4e2bc33ff580f9c5d4e5b4c4a3b5` |
| Previous identity (SDK-agnostic, left intact) | `4213651914397fbafd55f0d02f652ca55d59029e227f71330567ecbed132b0cc` |

`<store>` is the shared verified dev store `/Users/josh/repos/laputa-systems/transfusion/.work/cache/devbuild`.

## What changed

- `scripts/bootstrap-chain.sh`: `dev_identity_compute` emits a `host_sdk` line right after
  `host_cc` (schema stays `devbuild-identity-schema\t1`; older records simply lack the line).
  `dev_host_sdk_path` resolves the selected SDK: `SDKROOT` when set (must be a directory), else
  the SDK `/usr/bin/clang` itself links with (`clang -### -c -x c /dev/null`, parsed `-isysroot`).
  `dev_host_sdk_compute` canonicalizes it with `pwd -P`, reads `SDKSettings.plist` with
  `python3 plistlib` (JSON on stdout), hashes the plist and a path-sorted manifest of every
  regular `*.tbd` under `$sdk/usr/lib`, and dies (fail closed) if `SDKROOT` is not a directory,
  the SDK path, `SDKSettings.plist` or `usr/lib` cannot be read, or no `*.tbd` files exist.
- `scripts/refresh.py`: `host_sdk_line` mirrors the same string format and selection offline with
  `plistlib`, `hashlib`, `os.path.realpath` and an `os.walk` of `usr/lib`; `compute_dev_identity`
  inserts the line after `host_cc` and before `input\tupstream/blood-tree`; `parse_identity_record`
  accepts the `host_sdk` line; `_fake_identity_record` carries a fixture `host_sdk` line.
- `docs/toolchain.md`: dev-store input list, `SDKROOT` variable row and the "Host SDK pin
  (`SDKROOT`)" section now document `host_sdk` and recommend Buildlib own it fleet-wide.
- `receipts/TRF-41/negative/*` are recorded receipts/logs, not live fixtures, so no hardcoded
  identity text needed updating; the `scripts/refresh.py` selftest fixture `_fake_identity_record`
  now includes a `host_sdk` line (fixture identities remain computed dynamically).

### Selection note (`xcrun` vs `/usr/bin/clang`)

The lane brief suggested falling back to `xcrun --sdk macosx --show-sdk-path`. On this host
`xcode-select -p` points at Xcode, so `xcrun` returns the Xcode 27.2 SDK (`MacOSX.sdk`) even when
`SDKROOT` is unset, while `/usr/bin/clang` links the default CommandLineTools 27.3 SDK
(`otool -l` of a control object: `sdk 27.3` unset, `sdk 27.2` with `SDKROOT`). Using `xcrun`
would have made the default-SDK identity collide with the `SDKROOT` 27.2 identity, defeating the
owner requirement. The fallback therefore asks `/usr/bin/clang` itself
(`-###` → `-isysroot`), which tracks the SDK clang actually links with.

## Identity line format

```text
host_sdk	version=<SDKSettings Version>;build=<ProductBuildVersion, or Version when absent>;plist=<sha256 of SDKSettings.plist>;tbd=<count>:<sha256 of sorted "<sha256>  <relative-path>" manifest of usr/lib/**/*.tbd>;path=<realpath of selected SDK>
```

One tab-free, single-line value. `build` falls back to `Version` because neither installed
`SDKSettings.plist` carries `ProductBuildVersion`.

Selected SDK 27.2 line:

```text
host_sdk	version=27.2;build=27.2;plist=b6e59c06888f5778bb28c0c3856b057c1639670ce5076fb9ed1b60e34d997f99;tbd=446:f7004c5f9c188da300db7fc4b618fecab7f07fc1d28ed642fe317b473450be71;path=/Applications/Xcode.app/Contents/Developer/Platforms/MacOSX.platform/Developer/SDKs/MacOSX.sdk
```

Selected SDK 27.3 line (unset `SDKROOT`, recorded but never sealed):

```text
host_sdk	version=27.3;build=27.3;plist=ad9982a24f222cdbb9ec94ec3cf6f15cd56615d3412b40ac7fbfbdc29db974a3;tbd=447:e4558a4ba15d206ecbca1c1280b66ff69f02f91344a34f23a8666466f55f3abc;path=/Library/Developer/CommandLineTools/SDKs/MacOSX27.3.sdk
```

## Old vs new identity text diff (SDK 27.2, schema 1)

```diff
--- old (SDK 27.2, identity 42136519…)
+++ new (SDK 27.2, identity 23bbda29…)
@@
 devbuild-identity-schema	1
 host	Darwin/arm64
 host_cc	Apple clang version 21.0.0 (clang-2100.4.1.1)
+host_sdk	version=27.2;build=27.2;plist=b6e59c06888f5778bb28c0c3856b057c1639670ce5076fb9ed1b60e34d997f99;tbd=446:f7004c5f9c188da300db7fc4b618fecab7f07fc1d28ed642fe317b473450be71;path=/Applications/Xcode.app/Contents/Developer/Platforms/MacOSX.platform/Developer/SDKs/MacOSX.sdk
 input	upstream/blood-tree	9940cd5e48bd95e758165fcf57c1f5c5a324b547339c053a105df522815cbc2d
...
-input	scripts/bootstrap-chain.sh	d48138e5e23d7eb6bae157a6daf4b5e982fbbddfe8621a036b4000e7243e8af1
+input	scripts/bootstrap-chain.sh	c70627d5b7b57cfe0c6ba3ce168e40bd46f021ef912681d346e6fea9f2f37eb4
```

Before this lane, both `SDKROOT=…/MacOSX.sdk` (27.2) and unset `SDKROOT` (clang default 27.3)
produced the same old identity `42136519…`; `dev-store-check` reported `OK` for both (baseline
captured before edits). The new identity differs between the two SDKs:

```diff
-host_sdk	version=27.2;build=27.2;plist=b6e59c06…;tbd=446:f7004c5f…;path=/Applications/Xcode.app/.../SDKs/MacOSX.sdk
+host_sdk	version=27.3;build=27.3;plist=ad9982a2…;tbd=447:e4558a4b…;path=/Library/Developer/CommandLineTools/SDKs/MacOSX27.3.sdk
```

Only `host_sdk` differs between the two identity texts; hashes `23bbda29…` vs `dd5c0ab1…`.
`scripts/bootstrap-chain.sh` and `scripts/refresh.py` compute byte-identical identity texts
(verified with `cmp` for both SDKs).

## Commands and results

Environment used for every command below (`<MAIN>` = `/Users/josh/repos/laputa-systems/transfusion`,
`<WT>` = this worktree):

```sh
env HOME="$WT/.work/home" TMPDIR="$WT/.work/tmp" XDG_CACHE_HOME="<MAIN>/.work/cache" \
    TRANSFUSION_CACHE="<MAIN>/.work/cache" TRANSFUSION_TMP="$WT/.work/tmp" \
    TRANSFUSION_DEV_STORE="<MAIN>/.work/cache/devbuild" BLOOD_COLOR=never \
    SDKROOT=/Applications/Xcode.app/Contents/Developer/Platforms/MacOSX.platform/Developer/SDKs/MacOSX.sdk \
    <command>
```

| Step | Result |
| --- | --- |
| Cold `sh bootstrap/buildlib-tasks build.xsh run apps/build` (SDK 27.2) | store MISS (new identity `23bbda29…`) → full chain replay **948 s** (13 steps) → seal **9 s** → apps build 51 s + 13 s; total **1046 s** (`dev-apps-build` `total_elapsed=1046s`, `post-build-verify OK`) |
| Warm `apps/build` (same env) | verified store **HIT** **84 s** (`dev-apps-build` `total_elapsed=84s`), `post-build-verify OK` |
| Binaries vs main | `xsh` 4,811,568 B `45b12b6cb69cd865a38abc30348eef84228b9e5f4b2445b0c53c64dc3741c97f`; `xsht` 5,440,289 B `3e2f07601c592395792478b54b4a82fc71d8a14f8822bc6e219c4dbff49541da` — byte-identical |
| `dev-store-check` (SDK 27.2) | rc=0 `dev-store-check: OK identity=23bbda29… entry=<store>/entries/23bbda29…` |
| `dev-store-check` (unset `SDKROOT`) | rc=1 `dev-store-check: REJECTED identity=dd5c0ab1… entry=<store>/entries/dd5c0ab1…` (no 27.3 entry sealed) |
| Old entries `42136519`, `4146322f`, `6b2ddd24`, `c580e06d` | intact after seal (see digests below) |
| `stage4 --json check` | `ok: true`, `diagnostics: []` (0), `route: query-v2`, packages `bxsh, bxsht, compress, formats, unicode, xz` |
| `stage4 --json test bxsh` | `ok: true`, picked 403, executed 403, cached 0, **passed 403**, failed 0, skipped 0, refused 0 |
| Oracles (`scripts/oracle.py verify`) | s1 **7/7** (`pass: true`, 7 `match`, `problems: []`), x12a **2/2** (`pass: true`, `problems: []`), argv **12/12** (`pass: true`, `problems: []`) |
| `refresh.py plan --identity-record receipts/sdk-identity/dev-identity.tsv --no-gates` (SDK 27.2) | rc=0, `kind: noop`, `dev_store.current_tree_identity == 23bbda29…`, `rollback dev_identity == 23bbda29…` |
| `python3 scripts/refresh.py selftest --out .work/tmp/selftest.json` | rc=1 in 76 s, pre-existing failure: `plan` on the real root aborts the selftest at line 3406 (`first_bytes` empty) because `plan` (without `--no-gates`) fails `promotion identity record expected digests do not match scripts/bootstrap-chain.sh`; no JSON written. Unmodified main `scripts/refresh.py plan` fails identically. |
| Fail-closed negative controls | all `rc=1` (see below) |

Commands (with the env block above; `ENTRY=<store>/entries/23bbda29…`):

```sh
sh bootstrap/buildlib-tasks build.xsh run apps/build
sh scripts/bootstrap-chain.sh dev-store-check
(cd .work/chain/apps-ws && env BLOOD_STD_STORE="$PWD/../dev-std-store" BLOOD_OBJ_CACHE=0 \
    BLOOD_NO_VERDICT_CACHE=1 BLOOD_COLOR=never HOME="$PWD/../home" TMPDIR="$PWD/../tmp" \
    "$ENTRY/stage4" --db "$PWD/../db-sdk-identity-check" --json check)
(cd .work/chain/apps-ws && env BLOOD_STD_STORE="$PWD/../dev-std-store" BLOOD_OBJ_CACHE=0 \
    BLOOD_NO_VERDICT_CACHE=1 BLOOD_COLOR=never HOME="$PWD/../home" TMPDIR="$PWD/../tmp" \
    "$ENTRY/stage4" --db "$PWD/../db-sdk-identity-test" --json test bxsh)
# oracles, run from <MAIN> with candidate-dir <WT>/.work/chain/out:
python3 scripts/oracle.py verify --reference-dir <MAIN>/.work/ref --candidate-dir <WT>/.work/chain/out \
    --selection apps/bxsh/parity/selection.tsv \
    --reference-record apps/bxsh/compat/reference/reference-set.json \
    --build-record receipts/oracle/build/reference-build.json \
    --receipt-dir <WT>/.work/tmp/ov-s1 --path-receipts-dir <WT>/.work/tmp/ov-s1/path \
    --out <WT>/.work/tmp/ov-s1.json --sanitize-receipts
# x12a: --selection apps/bxsh/parity/x12a-selection.tsv --reference-record receipts/TRF-23/reference-set.json
# argv: --selection apps/bxsh/parity/x10cli-argv-selection.tsv --reference-record receipts/TRF-39/argv-reference-set.json
python3 scripts/refresh.py selftest --out .work/tmp/selftest.json
```

Old entry digests (also unchanged after the seal):

| Entry | stage4 sha256 | manifest.tsv sha256 | identity record sha256 |
| --- | --- | --- | --- |
| `42136519…` | `ab9059cb3614d3b8d735ef48814c7b4c8a365dece59193b570322916046bb798` | `e07f3bfb9cb01d39522cf9536050d645423cea59e56cd651ff48618f169cb994` | `42136519…` |
| `4146322f…` | `ab9059cb3614d3b8d735ef48814c7b4c8a365dece59193b570322916046bb798` | `9777f7d596d0ed935c3bcf88c2ec0f9a4e5291288fa1a7307536bfb106c91f36` | `4146322f…` |
| `6b2ddd24…` | `c3ee21e946aedfb12469d5bb210bc942593ff98e915c6a04df65faba6e66e348` | `8a23f0e4bc45754e974691e627579e1c3c400917edb55e647762f4e1a741b86f` | `6b2ddd24…` |
| `c580e06d…` | `fc7812caebd233a66e066c2f31e897b6e431e97f6e432f02fb8704d0f7a75435` | `d9f72b2f606afc5028947c869bd5aff580a354d3db711b2035a5e91d2b405383` | `c580e06d…` |

After the seal, recomputing each old entry's `std-store` tree manifest with the
`scripts/bootstrap-chain.sh` algorithm matched its identity record's
`expected std_store_manifest_sha256` for all four (`f7e86653…` for `42136519`/`4146322f`,
`345972e6…` for `6b2ddd24`, `f644ab0b…` for `c580e06d`); the recomputed `stage4` SHA-256 above
also matches. All four remain present and read-only with unchanged `manifest.tsv` and identity
record digests.

Fail-closed negative controls (each `dev-store-check` with an isolated chain dir, `rc=1`):

```text
SDKROOT=/nonexistent/sdk
chain: host_sdk: SDKROOT is not a directory: /nonexistent/sdk

SDKROOT=<WT>/.work/tmp/empty-sdk
chain: host_sdk: missing SDKSettings.plist under <WT>/.work/tmp/empty-sdk

SDKROOT=<WT>/.work/tmp/bad-plist-sdk  (corrupt SDKSettings.plist)
host_sdk: cannot read <WT>/.work/tmp/bad-plist-sdk/SDKSettings.plist: Invalid file
chain: host_sdk: cannot read <WT>/.work/tmp/bad-plist-sdk/SDKSettings.plist

SDKROOT=<WT>/.work/tmp/no-lib-sdk  (valid plist, no usr/lib)
chain: host_sdk: missing usr/lib under <WT>/.work/tmp/no-lib-sdk

SDKROOT=<WT>/.work/tmp/no-version-sdk  (plist without Version)
host_sdk: SDKSettings.plist lacks Version
chain: host_sdk: cannot read <WT>/.work/tmp/no-version-sdk/SDKSettings.plist
```

The `scripts/refresh.py` mirror raises `RefreshError` for the same cases (invalid `SDKROOT`, missing
plist, corrupt plist, missing `usr/lib`).

### Chain step timings

Cold full-chain replay under host load ~33–138 (other lanes active):

| Step | elapsed |
| --- | --- |
| `seed-extract` | 5 s |
| `closure-ws` | 3 s |
| `load` | 10 s |
| `stage1-build` | 62 s |
| `stage1-check` | 259 s |
| `stage1-std-store` | 58 s |
| `stage2-gate` | 254 s |
| `stage2-check` | 71 s |
| `stage2-check-fresh` | 73 s |
| `stage3-build` | 60 s |
| `stage3-std-store` | 22 s |
| `stage4-build` | 65 s |
| `reproduce` | 6 s |
| chain total | 948 s |
| seal | 9 s |
| apps build (`bxsh.main`, `bxsht.main`) | 51 s + 13 s |
| `dev-apps-build` total | 1046 s |

No full 10,893 protected-id gate was run: no app source changed and the rebuilt `xsh`/`xsht` are
byte-identical to the gated main binaries.

## Docs changes

`docs/toolchain.md`: dev-store identity input list mentions `host_sdk`; variable table gains
`SDKROOT`; "Host SDK pin (`SDKROOT`)" documents the `host_sdk` format, selection (`SDKROOT` else
clang default), fail-closed behavior, refresh.py mirror, the Buildlib fleet-wide ownership
recommendation and the unchanged removal condition.

## Gaps and recommendations

- **Buildlib ownership**: the selected host SDK version + content digest belongs in Buildlib's
  toolchain identity and cache key fleet-wide. This lane only records it locally and does not fork
  or edit buildlib; raise the recommendation to Buildlib/the owner list.
- **`xcrun` discrepancy**: `xcrun --sdk macosx --show-sdk-path` follows `xcode-select` (Xcode 27.2
  here) while `/usr/bin/clang` links the CLT 27.3 default; Buildlib's fleet identity should use the
  SDK clang actually selects, not `xcrun`'s default.
- **Refresh selftest pre-existing failure**: `plan` on the real root (default identity record
  `receipts/TRF-33/promotion/dev-identity.tsv`, v0.0.22 expected digests) fails with
  `promotion identity record expected digests do not match scripts/bootstrap-chain.sh` against the
  current v0.0.25 script constants, so the selftest aborts before writing JSON. That is
  the separate TRF-33/v0.0.25 record lane; left untouched here.
- **SDK 27.3 not sealed/qualified**: the std-store/stage3/stage4 pins remain SDK 27.2; the default
  SDK 27.3 identity is recorded only to show it no longer collides. The `SDKROOT` workaround and its
  removal condition stay.
- Identity includes the canonical SDK `path`, so relocating an SDK changes the identity by design.
