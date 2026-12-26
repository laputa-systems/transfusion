# TRF-30 D10 qualification replay on Blood v0.0.22 (macOS arm64)

## Scope

- Host/target: macOS arm64 (`Darwin arm64`, macOS 27.3, kernel 27.3.0, Apple
  clang 21.0.0) only. Linux, musl and ELF are deferred and unqualified; no
  cross-build result is claimed.
- Additive replay of the complete TRF-30 D10/S2 qualification under current
  main `93e509571d0e41069d6feadac6bc26764996b55f` (Blood v0.0.22, dev-store
  identity `6b2ddd24…`). Lane `lane/d10-v22-repomod`.
- Operation, fixtures, sandbox and reference are unchanged from TRF-30: the
  Buildlib `ci_filter.xsh` `paths`/`aggregate` cases plus the pinned
  `aggregate` success case and the supplementary absolute-table `paths` case,
  compared byte for byte against the pinned Rust XSH reference.
- The TRF-30 receipt files under `receipts/D10/` were not modified. This
  directory is additive.

## Inputs and digests

### v0.0.22 candidate binaries (rebuilt in this lane)

Built in `<WT>` with the shared cache and the verified dev-store fast path:

```sh
export XDG_CACHE_HOME=<CACHE> TRANSFUSION_CACHE=<CACHE> \
  HOME="$PWD/.work/home" TMPDIR="$PWD/.work/tmp" BLOOD_COLOR=never
sh scripts/bootstrap-chain.sh dev-apps-build
```

Result: exit 0; `dev-store: verify-ok identity=6b2ddd248b46432b8963289ab38ba552fe9b0e332ca375b7b29b043523e1a7b5`
and `dev-store HIT` at
`<CACHE>/devbuild/entries/6b2ddd248b46432b8963289ab38ba552fe9b0e332ca375b7b29b043523e1a7b5`;
`bxsh.main` rc=0 elapsed=18s, `bxsht.main` rc=0 elapsed=26s, total elapsed
88s.

Committed compiler/dev-store identity (from the build log and
`dev-identity.tsv`):

- dev-store identity `6b2ddd248b46432b8963289ab38ba552fe9b0e332ca375b7b29b043523e1a7b5`
  (`verified store HIT`)
- `stage4` 45,679,059 B, sha256
  `c3ee21e946aedfb12469d5bb210bc942593ff98e915c6a04df65faba6e66e348`
- `stage3` 45,679,059 B, sha256
  `0436d9625a4d1892e2b7555a3d0708945e3a73ae3e566bdea2596e8be79ac5a9`
- std-store manifest sha256
  `345972e6124c3c35dcfa9df5095890a7af920673349419a5362148a933efc83d`
- std-store `sysroot.k2` 9,295 B, sha256
  `76653b87d6afc0ea716b385377d17257d6b012ccf1c10673d25b5f5ae229786a`

Staged in `<WT>/.work/bin` and digest-verified before the replay:

| Binary | Bytes | SHA-256 |
| --- | ---: | --- |
| `<candidate-xsh>` (`xsh` v0.0.22) | 1,233,280 | `bec7121f299646f9f7b4312efea891d1e82b481eb311ea3cd529408b3210ec8b` |
| `<candidate-xsht>` (`xsht` v0.0.22) | 1,481,505 | `ad3abfa0989ee3a62fdca1b47d58880cf37471ea7fbfa4cdcf6fa3f88e421a86` |
| `<reference-xsh>` (`ref-xsh`, unchanged) | 48,232,880 | `8e73634a55cc904b7373f4cebe94939064c84646c6436ae6e8dfac010259352c` |

`<candidate-xsh>` and `<candidate-xsht>` are identical to the rebuilt
`<WT>/.work/chain/out/{xsh,xsht}` and to the current main checkout's
`.work/chain/out` digests. Native artifact evidence (`file`, `shasum`, `lipo`,
`otool -L`, `otool -hv`, `scripts/macho-content.py`): both are
`Mach-O 64-bit executable arm64`, `MH_EXECUTE` PIE, `minos 15.0`, `sdk 27.2`,
`codesign_valid true`, linking only `/usr/lib/libSystem.B.dylib`; raw /
normalized / content digests are in [`native-artifacts.txt`](native-artifacts.txt)
(`xsh` normalized `2bc857ae…`, content `51587dfc…`; `xsht` normalized
`34a8b044…`, content `3835dbd6…`).

### v0.0.19 candidate binaries (TRF-30, unchanged comparison)

| Binary | Bytes | SHA-256 |
| --- | ---: | --- |
| `<candidate-xsh>` (`xsh` v0.0.19) | 1,297,888 | `9b570f948a30580a0015c6d676c5e9486b8d52aac3e93243e4deb0e6161dbb35` |
| `<candidate-xsht>` (`xsht` v0.0.19) | 1,529,361 | `a350d0125fc00e054e5e6dae002abc5847ee5d3ad0b1a2e1bf590141f5a1dfe3` |

Build provenance for the v0.0.19 binaries remains as recorded in
[`../README.md`](../README.md) (dev-store identity `c580e06d…`, stage4
`fc7812ca…`, std-store manifest `f644ab0b…`).

### Fixtures and reference (unchanged)

`fixtures/` was used directly from `receipts/D10/fixtures/` without edits:

| File | Bytes | SHA-256 |
| --- | ---: | --- |
| `ci_filter.xsh` | 23,184 | `c7491b854098a3c5048817510868be2e89329f9214d506f717a4e4f3ae277038` |
| `example-table.txt` | 1,128 | `121fe9d3e99f6d98022621a1cc634007a5118830d0a9d0ddcabb394fed35b54e` |
| `TODO.md` | 7,956 | `09d386ee113de5cc71145e603f40d36abc54e851a1670efd3686d198983e726c` |

The pinned Rust XSH reference (`<MAIN>/.work/ref/xsh`, RUST `6aa5a740`) is
unchanged: 48,232,880 B, sha256
`8e73634a55cc904b7373f4cebe94939064c84646c6436ae6e8dfac010259352c`.

## Commands run

From `<WT>`:

```sh
mkdir -p .work/bin .work/tmp
cp .work/chain/out/xsh .work/bin/xsh
cp .work/chain/out/xsht .work/bin/xsht
cp <MAIN>/.work/ref/xsh .work/bin/ref-xsh
shasum -a 256 .work/bin/xsh .work/bin/xsht .work/bin/ref-xsh

python3 receipts/D10/v0.0.22-replay/run_qualification.py \
  --candidate-xsh .work/bin/xsh --candidate-xsht .work/bin/xsht \
  --reference-xsh .work/bin/ref-xsh \
  --fixtures receipts/D10/fixtures \
  --out receipts/D10/v0.0.22-replay/runs \
  --summary receipts/D10/v0.0.22-replay/summary.json \
  --controls-out receipts/D10/v0.0.22-replay/negative-controls.json \
  --controls-evidence receipts/D10/v0.0.22-replay/negative-controls \
  --scratch .work/tmp/d10-v22-replay
```

`run_qualification.py` here is a copy of `../run_qualification.py`; the entire
difference is in [`runner.diff`](runner.diff): the four v0.0.22 candidate
digest/size pins (`CANDIDATE_XSH_SHA256/BYTES`, `CANDIDATE_XSHT_SHA256/BYTES`),
the ticket label `TRF-30-v0.0.22-replay` and the docstring first line. The
fixtures, reference pin, sandbox profile, cases, expected streams, negative
controls and verdict logic are byte-identical to TRF-30. The original
`../run_qualification.py` was not modified; it still verifies the v0.0.19
digests.

Runner exit status: `0`; verdict:

```json
{
  "controls_red_as_required": true,
  "failed_cases": [],
  "qualification_pass": true,
  "required_cases": ["paths", "aggregate", "aggregate-success"],
  "required_cases_pass": true,
  "supplementary_cases": ["paths-absolute-table"],
  "supplementary_cases_pass": true
}
```

Each run's exact command and env are in `runs/<case>/<role>/run.json`;
confinement is the same `macos-sandbox-exec` profile (sha256
`90d4367def13dc2f43822350ab8c0c3995f288efc00e737b7937616b6b935cdb`),
`PATH=<sandbox>/path` (empty sentinel directory), stdin `/dev/null`, 120 s
timeout, fresh cell per case/role.

## Results

All four cases match the pinned reference byte for byte, all expected streams
and all exit statuses. All 16 candidate/reference `stdout.bin`/`stderr.bin`
pairs are byte-identical to each other and to the TRF-30 v0.0.19 receipt
streams (`cmp -s` exit 0 for every replay-vs-TRF-30 stream pair). Values are
also in [`summary.json`](summary.json).

| Case | Role | Exit | stdout B / SHA-256 | stderr B / SHA-256 | cwd fs before -> after (changes) |
| --- | --- | ---: | --- | --- | --- |
| `paths` (`paths example-table.txt TODO.md`) | candidate | 0 | 33 / `91c372e27bed373d51ea6eb566a49349312e0acf46dc29a17d880ed92e6a2d52` | 0 / `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` | `c7ceb0de30a6546f42559930967c3ba0dc0b159337e29c2d8ccb988e23297cb2` -> same (0) |
| `paths` | reference | 0 | 33 / `91c372e2…a2d52` | 0 / `e3b0c442…7b855` | same -> same (0) |
| `aggregate` (`CI_NEEDS={"ci-filter":{"result":"failure"}}`) | candidate | 1 | 0 / `e3b0c442…7b855` | 26 / `c4ffc003d5e79816a5744d0bd289909e1159080003546fd677965e047e37927a` | `c7ceb0de…97cb2` -> same (0) |
| `aggregate` | reference | 1 | 0 / `e3b0c442…7b855` | 26 / `c4ffc003…7927a` | same -> same (0) |
| `aggregate-success` (`CI_NEEDS={"ci-filter":{"result":"success"}}`) | candidate | 0 | 0 / `e3b0c442…7b855` | 0 / `e3b0c442…7b855` | `c7ceb0de…97cb2` -> same (0) |
| `aggregate-success` | reference | 0 | 0 / `e3b0c442…7b855` | 0 / `e3b0c442…7b855` | same -> same (0) |
| `paths-absolute-table` (supplementary; table by absolute sandbox path, `TODO.md` relative) | candidate | 0 | 33 / `91c372e2…a2d52` | 0 / `e3b0c442…7b855` | `c7ceb0de…97cb2` -> same (0) |
| `paths-absolute-table` | reference | 0 | 33 / `91c372e2…a2d52` | 0 / `e3b0c442…7b855` | same -> same (0) |

Measured streams (exact bytes, unchanged from TRF-30):

- `paths`: stdout `code=false\ngroups={"code":false}\n` (33 B), stderr empty,
  exit 0.
- `aggregate` failure: stdout empty, stderr `not ok: ci-filter failure\n`
  (26 B, sha256
  `c4ffc003d5e79816a5744d0bd289909e1159080003546fd677965e047e37927a`),
  exit 1.
- `aggregate` success: no output, exit 0.

Filesystem-effect evidence (each `run.json` under `fs`):

- Operation cwd before == after in all 8 runs:
  `c7ceb0de30a6546f42559930967c3ba0dc0b159337e29c2d8ccb988e23297cb2`,
  zero changes for candidate and reference.
- Whole sandbox cell: candidate before == after
  `220ae96fd7f018ff47fcb6ad439276d9621d489f73db3be8f9a14bdf6a5eac21`,
  zero changes in all 4 cases. Reference starts at the same
  `220ae96f…` and creates 6 entries per run outside the cwd:
  `home/Library`, `home/Library/Caches`, `home/Library/Caches/xsh`,
  `home/Library/Caches/xsh/prepared` (dirs 0700) and two files under
  `home/Library/Caches/xsh/prepared` — `<id>.manifest.xshprep` (165 B, 0600)
  and `<id>.whole.xshprep` (111,878 B, 0600). This is the reference Rust
  XSH prepared-script cache; neither role touches the operation cwd or any
  production file.

## Negative controls

Full records and per-control evidence are in [`negative-controls.json`](negative-controls.json)
and [`negative-controls/`](negative-controls/); `all_controls_red_as_required:
true` and `qualification_pass: true`.

1. **Mutated fixture byte** (`mutated_table_byte`): one byte of
   `example-table.txt` changed at 0-based offset 1087 (line 20, `TODO.md -`
   -> `TODO.md *`; sha256 `121fe9d3…` -> `cbc2d793bef758c1a8d1ea5dca8e10a9cb70bc2d1e8e0dd38b3a775c4985eeb7`).
   Candidate and reference both exit 0, stdout 31 B
   `code=true\ngroups={"code":true}\n` (sha256
   `4a465f09f771312481a1d5df31b29ba7986d8b023633dd9945e291918da28116`,
   stderr empty) — changed from the baseline `91c372e2…`, identical to each
   other, zero cwd changes. Red.
2. **Argv misrouted** (`argv_misrouted`, five probes): no-mode, paths-missing-table,
   unknown-mode, missing-script, separator-omitted. Candidate outputs and
   digests are byte-identical to TRF-30: exits 3/3/3/2/0, candidate stderr
   52 B (`230082f1…`), 102 B (`0d26a137…`), 102 B (`0d26a137…`), 74 B
   (`f7c25d4d…`, identical to reference), separator-omitted stdout 33 B
   `91c372e2…` matching reference. All red as required (validation probes fail
   closed with non-zero exit, empty stdout, diagnostic stderr; separator-omitted
   is explicitly compatible and matches).
3. **Sentinel PATH probe**: `PATH=<sandbox>/path` (empty directory); `xsh`,
   `zxsh`, `rustc`, `cargo`, `blood` are all absent and bare `xsh ...` exits
   127 with `/bin/sh: line 3: xsh: command not found`. Red.
4. **Tripwire PATH probe**: logging stubs for 12 names; candidate `paths`
   output stays `91c372e2…` (33 B), exit 0, tripwire log `[]` (zero invocations).
   Red.
5. **Sandbox denial probes**: shell write outside the cell exits 1 with
   `Operation not permitted`, no file created; Python socket connect to
   `1.1.1.1:53` prints `network-denied 1` and never connects. Red.

## Differences from TRF-30 (v0.0.19 -> v0.0.22)

- **Binaries**: candidate `xsh`/`xsht` changed from 1,297,888 B
  `9b570f94…` / 1,529,361 B `a350d012…` to 1,233,280 B `bec7121f…` /
  1,481,505 B `ad3abfa0…`; compiler stage4 identity moved from
  `c580e06d…`/`fc7812ca…` to `6b2ddd24…`/`c3ee21e9…`. The reference binary is
  unchanged.
- **Qualified streams**: byte-identical across all four cases, both roles,
  and against TRF-30's v0.0.19 streams (33 B `91c372e2…`, 26 B `c4ffc003…`,
  empty aggregate-success).
- **Reference prepared-cache names/content**: the reference still creates 6
  cache entries outside the cwd per run, with the same sizes (165 B manifest,
  111,878 B whole) and modes (0600) and the same work-cwd/sandbox-before
  digests. The cache file names and content hashes differ from TRF-30 because
  the `XSHPREP1` manifest embeds absolute source/sandbox paths (the lane
  worktree and cell paths differ); e.g. `paths` reference now writes
  `1dbdcdb6…manifest.xshprep` (`963116c3…`) and
  `46bb20b4…whole.xshprep` (`3db6dba1…`) instead of TRF-30's
  `aeecf07c…`/`fe2b4f65…` pair for `paths`. Candidate still creates 0
  sandbox entries.
- **Reference raw validation diagnostics in controls**: candidate diagnostic
  bytes/digests are unchanged from TRF-30 (52 B, 102 B, 74 B). Reference
  `err: validation: ...` stderr grew by 7 raw bytes (244 -> 251 B for no-mode;
  294 -> 301 B for paths-missing-table/unknown-mode) and changed raw sha256
  only because the diagnostic embeds the absolute reference binary path,
  whose worktree name changed from `d10-qual` (8 chars) to `d10-v22-repomod`
  (15 chars). After the runner's path sanitizer (`<reference-xsh>`) the text
  is byte-identical to TRF-30; the candidate-vs-reference rendering difference
  itself is the known TRF-30 gap below.
- **Host and fixtures**: identical.

## Known differences, gaps and deferred work

- **Diagnostic rendering difference (outside the qualified streams)**:
  unchanged from TRF-30 — candidate prints only the failure message (52/102 B)
  while the reference prints `err: validation: <message>`, `executable: ...`,
  source location and call path (251/301 B raw here); both fail closed in exit
  status, empty stdout and zero cwd effects.
- **Reference cache side effect**: prepared-script cache under
  `$HOME/Library/Caches/xsh/prepared`; candidate writes nothing.
- **Not run / deferred**: Linux, musl and ELF; `ci_filter.xsh` modes outside
  the pinned BPOZ contract (`changes`, `release-since`, `action`); Buildlib
  task-runner lifecycle probes. Repomod workloads are recorded separately in
  [`../repomod/README.md`](../repomod/README.md).

## Files added

Only additive files under `receipts/D10/v0.0.22-replay/`:

- `run_qualification.py`, `runner.diff`
- `runs/{paths,aggregate,aggregate-success,paths-absolute-table}/{candidate,reference}/{stdout.bin,stderr.bin,run.json}`
- `summary.json`
- `negative-controls.json`, `negative-controls/**`
- `native-artifacts.txt`
- `README.md`

No `apps/`, `libs/`, `scripts/`, `locks/`, `provenance/`, `upstream/`,
`TODO.md`, `docs/` or existing TRF-30 receipt file was changed. Branch
`lane/d10-v22-repomod` on base main `93e50957`; no PR.

## Reproduction

From `<WT>` with `receipts/D10/fixtures/` present and the three binaries staged
and digest-verified as above:

```sh
python3 receipts/D10/v0.0.22-replay/run_qualification.py \
  --candidate-xsh <candidate-xsh> --candidate-xsht <candidate-xsht> \
  --reference-xsh <reference-xsh> \
  --fixtures receipts/D10/fixtures \
  --out <scratch>/runs --summary <scratch>/summary.json \
  --controls-out <scratch>/negative-controls.json \
  --controls-evidence <scratch>/negative-controls \
  --scratch <scratch>/cells
```

The runner exits 0 only when the candidate and reference pins match, every
required and supplementary case is byte-exact against both the expected
streams and the reference with zero operation-cwd changes, and all negative
controls are red as required. Running it against v0.0.19 binaries fails closed
at the candidate digest pin; running `../run_qualification.py` against v0.0.22
binaries fails closed at the v0.0.19 digest pin.
