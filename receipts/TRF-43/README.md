# TRF-43: corpus intake, P0 donor evaluation and receipts

Scope: Blood ecosystem corpus intake for the P0 BXSH donors (`kaumnen/uq`, `vedantdadhich21/bjsonpath`, `Hebilicious/jsonschema-blood`, `infinitytmbots/bson.blood`, `maria-rcks/bproc`) plus the P1 pins recorded in [corpus/blood/sources.json](../../corpus/blood/sources.json). Corpus results are separate from the XSH semantic frontier. Target is macOS arm64 only; no Linux/musl qualification is claimed.

Toolchain: qualified dev build `blood 0.0.19 (#a70d5e36, store vintage #1a6fb9cf)`, dev-store identity `c580e06dc39b6550c04071477f3f0db493c24fd50b55a7bf7194e15fa868c770`, stage4 sha256 `fc7812caebd233a66e066c2f31e897b6e431e97f6e432f02fb8704d0f7a75435`, entry manifest sha256 `d9f72b2f606afc5028947c869bd5aff580a354d3db711b2035a5e91d2b405383`, std-store copy digest `1a31e8af916bc78d91c5e832eadb96f29263b21c268033bc6877a6c31f850269`. Paths in this receipt are sanitized: `<WT>` is the worktree root, `<CACHE>` the dev-store cache, and `<SCRATCH>` the isolated temporary scratch directory.

Everything below was run offline in isolated scratch with the corpus sandbox profile (writes confined to scratch, network denied). No third-party scripts, installers, package installs, process/mount actions, real user data or credentials were executed.

## Receipt map

- `receipts/TRF-43/discovery/` — read-only discovery scans.
- `receipts/TRF-43/manifests/<owner>__<repo>.{tsv,json}` — verified pinned tree manifests (sha256 + Git blob oid).
- `receipts/TRF-43/license-audit/<owner>__<repo>.json` — component license audits and vendoring status.
- `receipts/TRF-43/checks/<owner>__<repo>.{json,stdout.log,stderr.log}` — offline `check` receipts on the pinned trees.
- `receipts/TRF-43/tests/<owner>__<repo>.{json,stdout.log,stderr.log}` — offline `test` receipts on the pinned trees.
- `receipts/TRF-43/workloads/` — P1 workload classifications (`bgpu`, `marrow`, `btorrent`).
- `receipts/TRF-43/progress.json` — regenerated progress summary; 31 projects, 8 acquired/manifest-verified, 6 vendored slices, totals consistent.
- `receipts/TRF-43/selftest.json` — negative controls; all 12 passed (`license-unconfirmed`, `license-review-needed`, archive traversal/symlink/hardlink refusals, tree digest known answer/tamper, unverified-store refusal, sandbox write/network denial, unknown-project refusal, archive checksum tamper).
- `corpus/blood/vendor/<owner>/<repo>/` — vendored P0 source slices; manifests at `corpus/blood/<name>.manifest.json`.

## P0 results

| Project | Pin | License audit | Disposition | Vendored slice | Full-tree check / test | Slice probe |
| --- | --- | --- | --- | --- | --- | --- |
| `kaumnen/uq` | `05da296bfd0ae97148f01a310287ea034b12281317b84c1a6e3d1ecb66f4a204` | cleared-with-exclusions | test-passed | 21 files, 163,859 bytes, [manifest](../../corpus/blood/uq.manifest.json) | pass / 148 passed | pass / 20 passed |
| `vedantdadhich21/bjsonpath` | `14fac08c87dc1493474574ee34c7d53a1ff6ef7b` | cleared-with-exclusions | test-passed | 7 files, 335,163 bytes, [manifest](../../corpus/blood/bjsonpath.manifest.json) | pass / 4 passed | pass / 4 passed |
| `infinitytmbots/bson.blood` | `0c0683715795316240ef5f19a512920bb4ef19e2` | cleared | test-passed | 28 files, 149,736 bytes, [manifest](../../corpus/blood/bson.blood.manifest.json) | pass / 86 passed | pass / 86 passed |
| `maria-rcks/bproc` | `fc973fd225f70669037434c4344efc7ddc884870` | cleared-with-exclusions | test-failed (check pass, test refused no matching tests) | 36 files, 450,570 bytes, [manifest](../../corpus/blood/bproc.manifest.json) | pass / refused no matching tests | pass / refused no matching tests |
| `Hebilicious/jsonschema-blood` | `26eb463591aff227c80235b3fd091bc41b5459dc` | cleared-with-exclusions | compiler-incompatible | 155 files, 722,169 bytes, [manifest](../../corpus/blood/jsonschema-blood.manifest.json) | refused workspace_refused / refused workspace_refused | refused workspace_refused / refused workspace_refused |

Total vendored: 247 files, 1,821,497 bytes (all below the 5 MiB per-donor default). Every vendored file was verified against its `receipts/TRF-43/manifests/<owner>__<repo>.tsv` row by sha256 and Git blob oid (sha256 object format for `uq`, sha1 for the others) and against its vendor manifest by sha256 and size; file counts and totals match the manifests.

Promotion boundary: these slices are source donors for BXSH only. None changes the XSH semantic frontier, the D10 Buildlib CI-filter operation or the compiler pin; promoting any algorithm into `libs/` requires separately reviewed provenance and an actual XSH contract gap, and none is proposed in this pass.

## Vendored slices, exclusions and BXSH donor value

### kaumnen/uq

Vendored: `corpus/blood/vendor/kaumnen/uq` — `src/yaml/*` (16 files), `src/fault.blood`, `package.blood`, `README.md`, `LICENSE`, `src/LICENSE-yq`, `src/yaml/LICENSE-go-yaml`.

Audit exclusions honored: MPL-2.0 `src/query/hcl_print.blood` and `src/query/LICENSE-hcl` are absent; release/, .github/ and docs/ assets are absent. The slice is restricted to the YAML codec because query/CLI drivers and the JSON/TOML/XML/INI/color codecs depend on excluded core/query modules (`uq.Eval`, `uq.World`, `uq.CharSet`, `uq.go_parse_float`, `uq.trim`, `uq.is_glob`, `uq.re_number`, `uq.NEW_INDEX`) or the MPL-2.0 HCL edge: the full slice failed check at `src/query/codec.blood:44:24` (`no method .write_hcl on uq.Eval`), and a multi-codec candidate failed load with 55 unbound-name diagnostics.

Notices retained: root `LICENSE` (MIT), `src/LICENSE-yq` (yq MIT), `src/yaml/LICENSE-go-yaml` (go-yaml MIT AND Apache-2.0).

BXSH donor value: complete pure-Blood YAML scanner, parser, resolver, tree and emitter pipeline with explicit `fault` and `needs`/`fails` contracts (20 slice tests). Useful for BXSH YAML and structured-data surfaces, scalar resolution and error/effect modeling.

### vedantdadhich21/bjsonpath

Vendored: `corpus/blood/vendor/vedantdadhich21/bjsonpath` — `main.blood`, `main_tests.blood`, `package.blood`, `README.md`, `LICENSE`, `cts/cts.json`, `cts/LICENSE`.

Audit exclusions honored: `assets/` (OFL fonts and images/HTML), `bench/` harnesses/results, `cts_harness.py`, repository metadata and AGENTS.md are absent.

Notices retained: root `LICENSE` (MIT), `cts/LICENSE` (BSD-2-Clause for the upstream compliance suite).

BXSH donor value: RFC 9535 JSONPath evaluation (selectors, filters, recursive descent) plus the 246 KB `cts/cts.json` compliance fixture suite for normative fixture-driven query/membership parity (4 slice tests). The Python harness is excluded, so compliance fixture execution beyond `main_tests.blood` is deferred.

### Hebilicious/jsonschema-blood

Vendored: `corpus/blood/vendor/Hebilicious/jsonschema-blood` — `src/*.blood` (11 files), `package.blood`, `README.md`, `CHANGELOG.md`, `LICENSE`, and the MIT `testdata/JSON-Schema-Test-Suite` fixtures with `testdata/JSON-Schema-Test-Suite/LICENSE`.

Audit exclusions honored: `.agents/`, `scripts/`, `.github/`, `.moon/`, `proto/`, `kazix.pkl`, `hk.pkl`, `moon.yml`, `package.lock`, `.prototools`, `.editorconfig`, `.gitattributes`, `.gitignore`, `AGENTS.md` and `CLAUDE.md` are absent; the `regex` dependency was not fetched or vendored.

Notices retained: root `LICENSE` (MIT), `testdata/JSON-Schema-Test-Suite/LICENSE` (MIT).

Compiler incompatibility: the pinned tree check and test were refused `workspace_refused` with the exact diagnostic ``package.lock: `regex` exceeds its package.blood edge: the ref pin (expected refs/tags/v0.0.19 for toolchain 0.0.19; run blood pkg update)``; with `package.lock` excluded per audit, the vendored slice is refused `package.lock: external dependency needs blood pkg lock` (check exit 1, test exit 2). No test ran.

BXSH donor value: Draft 2020-12 JSON Schema compiler/validator with meta-schema, number semantics, URI resolution and format handling plus testdata fixtures; offline study reference for BXSH structured-output/schema validation until the regex dependency edge matches the qualified toolchain.

### infinitytmbots/bson.blood

Vendored: `corpus/blood/vendor/infinitytmbots/bson.blood` — complete root BSON and Extended JSON codec source and tests (`binary.blood`, `codec.blood`, `convert.blood`, `date_time.blood`, `decimal128.blood`, `document.blood`, `error.blood`, `internal/model.blood`, `json.blood`, `lib.blood`, `model.blood`, `object_id.blood`, `raw.blood`, `value.blood` and their tests), `package.blood`, `README.md`, `LICENSE`.

Audit exclusions honored: cleared without exclusions; docs/ site, .github/, .gitattributes, .gitignore, CHANGELOG.md and blood-lint.json are outside the slice.

Notices retained: root `LICENSE` (MIT).

BXSH donor value: complete pure-Blood BSON and Extended JSON codec (binary framing, Decimal128, ObjectId, date/time, model, struct mapping) with no FFI, passing 86 slice tests. `package.blood` declares toolchain 0.0.21; check and tests passed on the qualified 0.0.19 toolchain without changing any pin.

### maria-rcks/bproc

Vendored: `corpus/blood/vendor/maria-rcks/bproc` — `src/*.blood` (26 files), `package.blood`, `workspace.blood`, `LICENSE`, `README.md`, `ORIGINS.md`, `THIRD-PARTY.md`, `licenses/bkit.txt`, `licenses/blood.txt`, `licenses/musl.txt`, `licenses/blood-third-party.md`.

Audit exclusions honored: `build.sh`, `build/*.c`, `bench/`, `test/`, docs/ assets, `logo/`, `package.lock` and `.gitignore` are absent. `licenses/blood-third-party.md` is retained as notice only; its component list (including FDLIBM `LicenseRef-FDLIBM`) requires separate review before any binary/runtime redistribution.

BXSH donor value: process/socket/memory inspection utilities with portable table, width, pattern and parsing slices (`ps`, `lsof`, `mounts`, `pgrep`, `wide`, `pattern`, `text`) over a large Linux-oriented FFI surface (`netlink`, `sys`, `getauxval`, `getxattr`, `bproc_syscall`). Useful for BXSH command surfaces and table formatting; check passes, no slice tests match (upstream test/ excluded), and Linux FFI/host process actions were not exercised on macOS.

## Commands and evidence

Acquisition and manifests (verified store under `<WT>/.work/cache/corpus/store`, receipts under `receipts/TRF-43/`):

```
cd <WT>
python3 scripts/corpus/corpus.py acquire --project kaumnen/uq --project vedantdadhich21/bjsonpath --project Hebilicious/jsonschema-blood --project infinitytmbots/bson.blood --project maria-rcks/bproc
```

Pinned-tree check and test (recorded in `receipts/TRF-43/checks/` and `receipts/TRF-43/tests/` on 2026-12-24; example argv `["<CACHE>/devbuild/entries/c580e06dc39b6550c04071477f3f0db493c24fd50b55a7bf7194e15fa868c770/stage4", "--db", "<SCRATCH>/db/check.db", "--json", "check"]`, cwd `<SCRATCH>/src`):

```
python3 scripts/corpus/corpus.py check --project <owner/repo>
python3 scripts/corpus/corpus.py test --project <owner/repo>
```

Progress and negative controls (re-run 2026-12-25):

```
python3 scripts/corpus/corpus.py progress --out receipts/TRF-43/progress.json
python3 scripts/corpus/corpus.py selftest --out receipts/TRF-43/selftest.json
```

`progress` reported 31 projects, 8 acquired/manifest-verified, 6 vendored slices, totals consistent; P0 dispositions reconcile (`disposition_reconciled: true` for all five). `selftest` reported `all_passed: true` for all 12 controls.

Slice verification (2026-12-25): each vendored slice was copied into isolated scratch under `<WT>/.work/tmp`, the dev std-store copied beside it, and the same stage4 entry run under the corpus sandbox profile with `BLOOD_OFFLINE=1`, `BLOOD_TOOLCHAIN=local`, `BLOOD_TOOLCHAIN_AUTO=0`, `BLOOD_STD_STORE=<SCRATCH>/std-store`, `BLOOD_PKG_CACHE=<SCRATCH>/cache/pkg`, `XDG_CACHE_HOME=<SCRATCH>/cache/xdg`, `CLANG_MODULE_CACHE_PATH=<SCRATCH>/cache/clang`, `HOME=<SCRATCH>/home`, `TMPDIR=<SCRATCH>/tmp`, cwd `<SCRATCH>/src`, argv `stage4 --db <SCRATCH>/db/{check,test}.db --json {check,test}`. Results: `uq` check rc=0 / test rc=0 20/20; `bjsonpath` check rc=0 / test rc=0 4/4; `bson.blood` check rc=0 / test rc=0 86/86; `bproc` check rc=0 / test rc=2 refused `no matching tests`; `jsonschema-blood` check rc=1 / test rc=2 refused `package.lock: external dependency needs blood pkg lock`.

## Gaps and deferred work

- `jsonschema-blood` cannot execute on the qualified 0.0.19 toolchain: `package.lock` pins `regex` at `refs/tags/v0.0.21` while the toolchain expects `refs/tags/v0.0.19`, and the lock is audit-excluded from the slice. Keep as offline study reference; revisit when the compiler pin or a reviewed dependency edge is compatible. No compiler pin changed.
- `uq` remains YAML-only: MPL-2.0 HCL files must stay excluded, and JSON/TOML/XML/INI/color/query require a reviewed core slice that builds without HCL. No unlicensed code copied.
- `bproc` has no tests in the allowed slice (upstream `test/` excluded); Linux-oriented FFI, C build files and `licenses/blood-third-party.md` components (FDLIBM) need separate review before any runtime/binary work.
- `bjsonpath` CTS compliance harness is excluded; only `main_tests.blood` (4 tests) ran.
- `bson.blood` declares toolchain 0.0.21 in `package.blood` while check/tests pass on qualified 0.0.19; recorded as an observation, no pin change.
- P1 slices are not vendored in this pass (`bgpu`, `btorrent` license-pending; `marrow` cleared-with-exclusions but unvendored; `blood-pdf` is under C10). `subplanehq/normadb` remains unconfirmed/ineligible; `spinualexandru/libwayland-blood` remains review-needed.
- TRF-44 (recurring discovery + differential tracking) remains blocked/open behind TRF-43 and was not implemented in this pass. `TODO.md` and `docs/roadmap.md` were not edited by this lane; the captain owns their updates.
