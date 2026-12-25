# TRF-30 — D10/S2 first unchanged Buildlib CI-filter operation (macOS arm64)

## Scope

- Host/target: macOS arm64 (`Darwin arm64`, macOS 27.3, kernel 27.3.0, Apple
  clang 21.0.0) only. Linux, musl and ELF are deferred and unqualified; no
  cross-build result is claimed.
- Ticket: TRF-30 (D10/S2). Lane: `lane/d10-qual`, base main
  `d8acad959c838aae5eb6b0e8d2fae68e2b501ecd`.
- Operation: the unchanged Buildlib `ci_filter.xsh` from BPOZ's pinned
  `zxsh-fleet.py` contract (`workload()` cases `paths` and `aggregate`; plus the
  pinned `aggregate` success case), run on the native candidate `xsh` and on the
  pinned Rust XSH reference, compared byte for byte.
- Statements:
  - **No production writes**: every run executes in a disposable sandbox cell
    under `<WT>/.work/tmp` with writes confined by `sandbox-exec` to that cell;
    the operation cwd's filesystem tree digest is unchanged before/after in
    every run.
  - **No modified XSH source**: `fixtures/ci_filter.xsh` is byte-identical to
    Buildlib `d144c814`/`57aabfcf` (`c7491b85…`); the fixture was copied, never
    edited or special-cased. No file outside `receipts/D10/` was changed.
  - **No interpreter fallback**: the candidate Mach-O binary is executed
    directly by absolute path; `PATH` is an empty sentinel directory, the
    interpreters are absent and refused (`xsh` -> exit 127), and a tripwire
    `PATH` records zero invocations.

## Inputs and digests

### Fixtures — unchanged Buildlib sources (`fixtures/`)

| File | Bytes | SHA-256 |
| --- | ---: | --- |
| `ci_filter.xsh` | 23,184 | `c7491b854098a3c5048817510868be2e89329f9214d506f717a4e4f3ae277038` |
| `example-table.txt` | 1,128 | `121fe9d3e99f6d98022621a1cc634007a5118830d0a9d0ddcabb394fed35b54e` |
| `TODO.md` | 7,956 | `09d386ee113de5cc71145e603f40d36abc54e851a1670efd3686d198983e726c` |

Origins, Buildlib commit `d144c814190ae21bed6c5e24176218b451284cbd`,
BPOZ pins `STUFF = 3bc0b34cddd332c4b0ceaaaa334e0fff2b743068`,
`BUILDLIB = 57aabfcf3b933e810193cf271f84a95f17e5ae0f`,
`RUST = 6aa5a740ab1fb218bad6ec161c96edbfda9d99c8`, the `TODO.md` pin
difference and paths-mode argument resolution are recorded in
[`fixtures/README.md`](fixtures/README.md).

### Candidate binaries

Copied from the main checkout and digest-verified against the brief's pins:

| Binary | Bytes | SHA-256 |
| --- | ---: | --- |
| `<candidate-xsh>` (`xsh`) | 1,297,888 | `9b570f948a30580a0015c6d676c5e9486b8d52aac3e93243e4deb0e6161dbb35` |
| `<candidate-xsht>` (`xsht`) | 1,529,361 | `a350d0125fc00e054e5e6dae002abc5847ee5d3ad0b1a2e1bf590141f5a1dfe3` |

Build provenance: main checkout `<MAIN>`, built at main tree
`d8acad9` (`dev-apps-build` log written 2026-12-25 12:12-12:13 local time,
before the docs/receipts-only main commits `083608bc` at 12:15 and
`6d534458` at 12:23). `git diff --stat d8acad95..6d534458 -- apps libs
build.xsh locks provenance scripts bootstrap` is empty, and
`<MAIN>/.work/chain/out/{xsh,xsht}` still hold these digests.

Compiler/dev-store identity (from `<MAIN>/.work/chain/logs/dev-identity.tsv` and
`dev-apps-build.log`):

- dev-store identity `c580e06dc39b6550c04071477f3f0db493c24fd50b55a7bf7194e15fa868c770`
  (`dev-store HIT`, `post-build-verify OK`)
- compiler `stage4` 41,742,035 B, sha256
  `fc7812caebd233a66e066c2f31e897b6e431e97f6e432f02fb8704d0f7a75435`
- `stage3` 41,742,035 B, sha256
  `dc15d7b97f9bcb880e17801fffe954809796992ae91091d446ae8307f6413ce4`
- std-store manifest sha256
  `f644ab0b46cd11626f363c01de581f6512504cd9b3078c02d183e18acd6c28bb`,
  `sysroot.k2` 9,049 B sha256
  `406c1d601230325576353580fb6dfc27002513f1512ac60c38565b01275b1d2a`

Native artifact evidence (`file`, `shasum -a 256`, `lipo -archs`, `otool -L`,
`otool -hv`, `scripts/macho-content.py`, `scripts/bootstrap-macho.sh`, and the
sanitized `dev-apps-build.log` excerpt) is in
[`native-artifacts.txt`](native-artifacts.txt): both candidate binaries are
`Mach-O 64-bit executable arm64`, `MH_EXECUTE` PIE, `minos 15.0`, `sdk 27.2`,
`codesign_valid true`, and link only `/usr/lib/libSystem.B.dylib`.
`macho-content.py` digests: `xsh` raw `9b570f94…`, normalized
`fe1942054cc901b9f3c065147f3be16fa3c4a154d546ebe53bbc1bbf1227ea01`, content
`1a587092e1f5bd48f672c058259ba64beacb06112026cb281437759b51f29215`; `xsht`
raw `a350d012…`, normalized
`f844db4e17819cb385eaa9fe20a11f80af32ebe43e96f555d1cd9426b51bb496`, content
`52024764bb89e171cc76ccde16f5011e14ab477116428ebf3463668c38f610fe`.

### Pinned reference binary

`<reference-xsh>` from `<MAIN>/.work/ref/xsh`: 48,232,880 B, sha256
`8e73634a55cc904b7373f4cebe94939064c84646c6436ae6e8dfac010259352c`, built from
Rust XSH `6aa5a740ab1fb218bad6ec161c96edbfda9d99c8`; used for differential
comparison only. It is also a native arm64 Mach-O; unlike the candidate it
links Security, CoreFoundation and libiconv in addition to libSystem.

## Commands run

All commands run from `<WT>` (the lane worktree); `<MAIN>` is the main checkout
and `<CACHE>` the shared cache. No rebuild was required for the qualification:
the candidate binaries were copied from `<MAIN>`. A warm rebuild in `<WT>` was
run as an independent check (see "Warm rebuild check" below).

```sh
# stage the three binaries in disposable .work/bin and verify digests
cp <MAIN>/.work/chain/out/xsh .work/bin/xsh
cp <MAIN>/.work/chain/out/xsht .work/bin/xsht
cp <MAIN>/.work/ref/xsh .work/bin/ref-xsh
shasum -a 256 .work/bin/xsh .work/bin/xsht .work/bin/ref-xsh

# qualification: 4 cases x 2 roles in fresh sandbox cells, negative controls,
# summary.json, negative-controls.json, negative-controls/
python3 receipts/D10/run_qualification.py \
  --candidate-xsh .work/bin/xsh --candidate-xsht .work/bin/xsht \
  --reference-xsh .work/bin/ref-xsh \
  --fixtures receipts/D10/fixtures \
  --out receipts/D10/runs --summary receipts/D10/summary.json \
  --controls-out receipts/D10/negative-controls.json \
  --controls-evidence receipts/D10/negative-controls \
  --scratch .work/tmp/d10-qual-run

# native artifact evidence (outputs recorded in native-artifacts.txt)
file .work/bin/xsh .work/bin/xsht .work/bin/ref-xsh
shasum -a 256 .work/bin/xsh .work/bin/xsht .work/bin/ref-xsh
lipo -archs .work/bin/xsh
otool -L .work/bin/xsh
otool -hv .work/bin/xsh
```

Runner exit status: `0`; verdict `qualification_pass: true`,
`required_cases_pass: true`, `supplementary_cases_pass: true`,
`controls_red_as_required: true`.

Each run's exact command and env are in
[`runs/<case>/<role>/run.json`](runs/>), for example:

```
/usr/bin/sandbox-exec -f <case-dir>/sandbox.sb <candidate-xsh> ci_filter.xsh -- paths example-table.txt TODO.md
env: PATH=<sandbox>/path HOME=<sandbox>/home TMPDIR=<sandbox>/tmp LC_ALL=C.UTF-8
cwd: <sandbox>/work
```

Confinement: `macos-sandbox-exec` profile sha256
`90d4367def13dc2f43822350ab8c0c3995f288efc00e737b7937616b6b935cdb`
(`(allow default)`, `(deny network*)`, `(deny file-write*)`,
`(allow file-write* (subpath "<sandbox>"))` plus `/dev/null`, `/dev/tty`,
`/dev/dtracehelper`, `/dev/ptmx`, `/dev/ttys*`), stdin `/dev/null`, 120 s
timeout, fresh cell per case/role with fixture copies. `HOME` and `TMPDIR`
are separate directories inside the cell so the cwd tree observation is
meaningful for both binaries; the reference Rust xsh writes its prepared
script cache under `$HOME` (outside the cwd).

### Warm rebuild check

A warm rebuild in `<WT>` confirmed the dev-store hit and reproduced the candidate
digests from the lane tree:

```sh
export XDG_CACHE_HOME=<CACHE> TRANSFUSION_CACHE=<CACHE> \
  HOME="$PWD/.work/home" TMPDIR="$PWD/.work/tmp" BLOOD_COLOR=never
sh scripts/bootstrap-chain.sh dev-apps-build
```

Result: exit 0; `dev-apps-build: store <CACHE>/devbuild identity
c580e06dc39b6550c04071477f3f0db493c24fd50b55a7bf7194e15fa868c770`,
`verified store HIT`; `bxsh.main` build `rc=0 elapsed=16s`, `bxsht.main`
`rc=0 elapsed=8s`, total elapsed 40s; `<WT>/.work/chain/out/xsh` sha256
`9b570f948a30580a0015c6d676c5e9486b8d52aac3e93243e4deb0e6161dbb35` (1,297,888 B)
and `<WT>/.work/chain/out/xsht` sha256
`a350d0125fc00e054e5e6dae002abc5847ee5d3ad0b1a2e1bf590141f5a1dfe3`
(1,529,361 B) — identical to the main outputs and to the brief's pins. The
qualification runs used the digest-verified copies in `<WT>/.work/bin`.
Re-running the runner against the lane rebuild (`.work/chain/out/{xsh,xsht}`)
reproduced every exit status, stream digest and cwd filesystem digest of the
committed `summary.json` (`verdicts equal: true`).

## Results

All four cases match the pinned reference byte for byte and match the expected
values; `cmp -s` exits 0 on every stdout/stderr pair. `runs/` holds the raw
`stdout.bin`/`stderr.bin` bytes and per-run JSON; all values are also in
[`summary.json`](summary.json).

| Case | Role | Exit | stdout B / SHA-256 | stderr B / SHA-256 | cwd fs tree before -> after (changes) |
| --- | --- | ---: | --- | --- | --- |
| `paths` (`paths example-table.txt TODO.md`) | candidate | 0 | 33 / `91c372e27bed373d51ea6eb566a49349312e0acf46dc29a17d880ed92e6a2d52` | 0 / `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` | `c7ceb0de30a6546f42559930967c3ba0dc0b159337e29c2d8ccb988e23297cb2` -> same (0) |
| `paths` | reference | 0 | 33 / `91c372e2…a2d52` | 0 / `e3b0c442…7b855` | same -> same (0) |
| `aggregate` (`CI_NEEDS={"ci-filter":{"result":"failure"}}`) | candidate | 1 | 0 / `e3b0c442…7b855` | 26 / `c4ffc003d5e79816a5744d0bd289909e1159080003546fd677965e047e37927a` | `c7ceb0de…97cb2` -> same (0) |
| `aggregate` | reference | 1 | 0 / `e3b0c442…7b855` | 26 / `c4ffc003…7927a` | same -> same (0) |
| `aggregate-success` (`CI_NEEDS={"ci-filter":{"result":"success"}}`) | candidate | 0 | 0 / `e3b0c442…7b855` | 0 / `e3b0c442…7b855` | `c7ceb0de…97cb2` -> same (0) |
| `aggregate-success` | reference | 0 | 0 / `e3b0c442…7b855` | 0 / `e3b0c442…7b855` | same -> same (0) |
| `paths-absolute-table` (supplementary; table passed by absolute sandbox path, `TODO.md` relative) | candidate | 0 | 33 / `91c372e2…a2d52` | 0 / `e3b0c442…7b855` | `c7ceb0de…97cb2` -> same (0) |
| `paths-absolute-table` | reference | 0 | 33 / `91c372e2…a2d52` | 0 / `e3b0c442…7b855` | same -> same (0) |

Measured streams (exact bytes):

- `paths`: stdout `code=false\ngroups={"code":false}\n` (33 B), stderr empty,
  exit 0.
- `aggregate` failure: stdout empty, stderr `not ok: ci-filter failure\n`
  (**26 B**, SHA-256 `c4ffc003d5e79816a5744d0bd289909e1159080003546fd677965e047e37927a`;
  the earlier captain note of 22 B in `.work/d10/reference-observations.md` is
  a miscount, corrected here), exit 1.
- `aggregate` success: no output, exit 0 (the mode is defined in the pinned
  contract and the reference agrees).

Filesystem-effect evidence (in each `run.json` under `fs`):

- **Operation cwd**: work-tree digest before == after
  (`c7ceb0de30a6546f42559930967c3ba0dc0b159337e29c2d8ccb988e23297cb2`), zero
  created/modified/removed entries for both candidate and reference in every
  case.
- **Whole sandbox cell**: candidate before == after
  (`220ae96fd7f018ff47fcb6ad439276d9621d489f73db3be8f9a14bdf6a5eac21`), zero
  changes in every case. Reference before `220ae96f…` -> after differs in every
  case with 6 created entries: `home/Library`, `home/Library/Caches`,
  `home/Library/Caches/xsh`, `home/Library/Caches/xsh/prepared` directories and
  two `*.manifest.xshprep`/`*.whole.xshprep` files under
  `home/Library/Caches/xsh/prepared` (its prepared-script cache; neither the
  operation cwd nor any production file). This is the only sandbox-level
  difference and is outside the operation.

## Negative controls

Full records, sanitized outputs and per-control evidence files are in
[`negative-controls.json`](negative-controls.json) and
[`negative-controls/`](negative-controls/); `all_controls_red_as_required:
true`.

1. **Mutated fixture byte (table rule changes output identically)**
   (`mutated_table_byte`): changed one byte of `example-table.txt` — 0-based
   offset 1087, line 20, the rule `TODO.md -` becomes `TODO.md *`
   (`0x2d` -> `0x2a`; table sha256 `121fe9d3…` ->
   `cbc2d793bef758c1a8d1ea5dca8e10a9cb70bc2d1e8e0dd38b3a775c4985eeb7`,
   1,128 B; copy in
   [`negative-controls/mutated_table/mutated-example-table.txt`](negative-controls/mutated_table/mutated-example-table.txt)).
   Candidate and reference both exit 0, both print
   `code=true\ngroups={"code":true}\n` (31 B, SHA-256
   `4a465f09f771312481a1d5df31b29ba7986d8b023633dd9945e291918da28116`,
   stderr empty) — changed from the baseline `91c372e2…`, identical to each
   other, zero cwd changes. Red: the fixture drives the output and the
   candidate tracks the reference.
2. **Argv dropped / misrouted** (`argv_misrouted`, five probes):
   - `ci_filter.xsh --` (mode dropped): candidate exit 3, stderr 52 B
     `expected changes, release-since, aggregate or paths\n` (sha
     `230082f136f0abbe…`); reference exit 3, stderr 244 B with the full
     `err: validation: ...` rendering. Both stdout empty, zero cwd changes.
   - `ci_filter.xsh -- paths` (table missing): both exit 3, stdout empty;
     candidate stderr 102 B (sha `0d26a137faf0075e…`), reference 294 B.
   - `ci_filter.xsh -- bogus` (unknown mode): same as above, candidate 102 B
     `0d26a137…`, reference 294 B `8149dc07…`, both exit 3.
   - `missing.xsh -- paths example-table.txt TODO.md` (script missing): both
     exit 2, stderr 74 B identical
     `xsh: failed to read 'missing.xsh': No such file or directory (os error 2)\n`
     (`f7c25d4dfc796594…`).
   - `ci_filter.xsh paths example-table.txt TODO.md` (separator `--` omitted):
     both exit 0, stdout `91c372e2…` (33 B), stderr empty — compatible.
   Red: every misrouted argv fails closed with a non-zero exit, empty stdout
   and a diagnostic on stderr.
3. **Sentinel PATH probe** (`sentinel_path_probe`): with `PATH=<sandbox>/path`
   (empty directory), `command -v` is false for `xsh`, `zxsh`, `rustc`,
   `cargo` and `blood`; bare `xsh ...` exits 127 with
   `/bin/sh: line 3: xsh: command not found`. Red: no interpreter fallback is
   reachable by name.
4. **Tripwire PATH probe** (`tripwire_path_probe`): run the candidate `paths`
   case with a `PATH` populated by logging stubs for `xsh`, `zxsh`, `rustc`,
   `cargo`, `blood`, `python3`, `python`, `sh`, `bash`, `zsh`, `git`, `gh`;
   output stays `91c372e2…` (33 B), exit 0, tripwire log absent (zero
   invocations). Red: the native Mach-O binary was executed directly and
   launched nothing through `PATH`.
5. **Sandbox denial probes** (`sandbox_denial_probe`): a shell write to
   `<scratch>/denied-write-probe.txt` outside the cell exits 1 with
   `Operation not permitted` and creates no file; a Python socket connect to
   `1.1.1.1:53` prints `network-denied 1` (EPERM) and never connects. Red:
   the profile really denies writes outside the cell and network access.

## Known differences, gaps and deferred work

- **Diagnostic rendering difference (not in the qualified streams)**: for
  validation failures in `command(...)` (`--` with no mode, `-- paths` with no
  table, unknown mode) both binaries fail closed identically in exit status
  (3), empty stdout and zero filesystem effects, but the candidate prints only
  the failure message while the reference prints `err: validation: <message>`,
  `executable: <reference-xsh>`, a source location and a call path
  (52 B vs 244 B; 102 B vs 294 B). This is outside the pinned `paths` and
  `aggregate` operation outputs, which are byte-exact; recorded for the
  diagnostic-formatting parity work rather than worked around.
- **Reference cache side effect**: the Rust reference writes a prepared-script
  cache under `$HOME/Library/Caches/xsh/prepared`; the candidate writes
  nothing. Neither touches the operation cwd; not a production write.
- **Not run / deferred**: Linux, musl and ELF qualification; the Repomod
  workflow/language operations and Buildlib task-runner lifecycle probes (only
  inventoried in [`repomod-inventory.md`](repomod-inventory.md), never run);
  `ci_filter.xsh` modes not in the pinned BPOZ contract (`changes`,
  `release-since`, `action`); full Buildlib parity.
- **No `apps/bxsh/tests/d10_qualification_tests.blood` added**: the fixture
  lives under `receipts/D10/fixtures/`, which is not part of the `stage4`
  staged `apps-ws` workspace, and embedding the 23 KB fixture in a Blood test
  was not warranted; the committed runner
  [`run_qualification.py`](run_qualification.py) plus the committed fixtures,
  `summary.json` and `negative-controls.json` are the executable known-answer
  check (it fails closed on any digest, stream, exit, filesystem-effect or
  control mismatch). Main's `bxsh` test count is unchanged at 61.
- **Host-reported macOS version** (`27.3`, kernel `27.3.0`) is quoted as
  reported by the host; the campaign scope remains macOS arm64.

## Files changed

Only `receipts/D10/`:

- `receipts/D10/fixtures/{ci_filter.xsh,example-table.txt,TODO.md,README.md}`
- `receipts/D10/runs/{paths,aggregate,aggregate-success,paths-absolute-table}/{candidate,reference}/{stdout.bin,stderr.bin,run.json}`
- `receipts/D10/summary.json`
- `receipts/D10/negative-controls.json`, `receipts/D10/negative-controls/**`
- `receipts/D10/native-artifacts.txt`
- `receipts/D10/repomod-inventory.md`
- `receipts/D10/run_qualification.py`
- `receipts/D10/README.md`

No changes to `apps/`, `libs/`, `scripts/`, `locks/`, `provenance/`,
`bootstrap/`, `build.xsh`, `TODO.md`, `docs/roadmap.md`, `apps/bxsh/parity/` or
`apps/bxsh/compat/`. Branch `lane/d10-qual` on base main `d8acad9`; this receipt
is committed on that branch (see `git log lane/d10-qual`).

## Reproduction

From `<WT>` with `receipts/D10/fixtures/` present and the three binaries
present (see "Inputs and digests"):

```sh
python3 receipts/D10/run_qualification.py \
  --candidate-xsh <candidate-xsh> --candidate-xsht <candidate-xsht> \
  --reference-xsh <reference-xsh> \
  --fixtures receipts/D10/fixtures \
  --out <scratch>/runs --summary <scratch>/summary.json \
  --controls-out <scratch>/negative-controls.json \
  --controls-evidence <scratch>/negative-controls \
  --scratch <scratch>/cells
```

The runner exits 0 only when all digests match the pinned constants, all
required and supplementary cases are byte-exact against the expected streams
and the reference with zero cwd filesystem effects, and all negative controls
are red as required. `<scratch>` must be a disposable directory (the runner
deletes and recreates it).
