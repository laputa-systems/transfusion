# First consolidation slice — `libs/bytes` → `std.bytes`

Status: **proposal only** (read-only discovery lane; no code changed). Execute after the Blood pin decision lands, as a separate implementation commit. Scope macOS arm64; no behavior change expected.

## Why this slice first

- `libs/bytes` has **zero callers** in `apps/bxsh/src`, `apps/bxsht/src`, `apps/bxsh/tests` and `libs` (grep probes in `inventory.tsv`). Deleting it has no production call-site migration.
- Every public symbol maps to a donor in **both** v0.0.22 (current pin) and v0.0.25 candidate. The file header says `compare` and `index_of` are new because the donor has no equivalent, but `upstream/blood/std/bytes.ops` now exposes `std.bytes.cmp` and `std.bytes.find_byte_opt` in both snapshots. Only `byte_at` lacks a direct donor `Option` accessor.
- Smallest clean package: source 4,692 B / 139 LOC (production 2,904 B / 87 LOC; four inline tests 1,788 B / 52 LOC) plus `package.blood` 196 B / 7 LOC = **4,888 B / 146 LOC** total. It avoids `libs/hash`'s unaudited-crypto caveat (4,339 B / 101 LOC) and is smaller than `libs/numeric` (13,336 B / 290 LOC) and `libs/time` (12,021 B / 312 LOC).
- No capability, I/O, clock, FFI or allocation surface; pure `[u8]` functions.

## Symbol mapping

| Current `libs/bytes` symbol | Donor equivalent (v0.0.22 and v0.0.25) | Adapter |
| --- | --- | --- |
| `Order` (`Less`, `Equal`, `Greater`) | `std.Ordering` (`std/num.blood:136`) | rename; or match `.Less`/`.Greater`/`.Equal` expressions with donor type |
| `compare(a, b) -> Order` | `std.bytes.cmp(a, b) -> Ordering` (`std/bytes/ops.blood:532`) | none |
| `eq(a, b) -> bool` | `std.bytes.eq(a, b)` (`std/bytes.blood`) | none; current impl already delegates |
| `starts_with(d, prefix) -> bool` | `std.bytes.starts_with(d, prefix)` (`std/bytes.blood`) | none; already delegates |
| `ends_with(d, suffix) -> bool` | `std.bytes.ends_with(d, suffix)` (`std/bytes.blood`) | none; already delegates |
| `is_ascii(d) -> bool` | `std.bytes.is_ascii(d)` (`std/bytes.blood`) | none; already delegates |
| `trim_ascii(d) -> [u8] from { d }` | `std.bytes.trim_ascii(d)` (`std/bytes.blood`) | none; already delegates |
| `index_of(d, needle) -> Option<u64>` | `std.bytes.find_byte_opt(d, needle)` (`std/bytes/ops.blood:434`) | none |
| `last_index_of(d, needle) -> Option<u64>` | `std.bytes.rfind_byte(d, needle)` (`std/bytes.blood:2493`) | none; already delegates |
| `byte_at(d, i) -> Option<u8>` | no donor `Option` accessor (`std.bytes.Bytes.byte` / indexing trap) | keep a 3-line inline helper only if a future caller needs it: `if i < d.len { Option.Some { value: d[i] } } else { Option.None }` |

No namespace/package shim is needed. `std.bytes` and `std.bytes.ops` are built-in stdlib in both pins; no new dependency, capability or source-bytes cost.

## Caller migration and wiring

- Callers: **none** (no references in `apps/bxsh/src`, `apps/bxsht/src`, `apps/bxsh/tests`, `libs`). No source edits outside deleting the package.
- Wiring: `apps/bxsh/package.blood` keeps `deps: [Dep { name: "formats", caps: [] }]` unchanged; `scripts/bootstrap-chain.sh:517-551` globs real directories under `libs/` with regular `package.blood` and writes `Workspace { members: ["libs/*", "bxsh", "bxsht"] }` automatically. Removing `libs/bytes/` (both `bytes.blood` and `package.blood`) needs no script, lock or workspace edit.
- Note: `libs/bytes` is app-side source and is not part of the compiler/std-store identity; no pin/store change is expected.

## Before / after

| Metric | Before | After | Delta |
| --- | ---: | ---: | ---: |
| Package files | 2 (`bytes.blood`, `package.blood`) | 0 (directory removed) | −2 |
| Repository source bytes (incl manifest) | 4,888 B | 0 B | **−4,888 B** |
| Lines (incl manifest) | 146 LOC | 0 LOC | **−146 LOC** |
| Production bytes / LOC | 2,904 B / 87 LOC | 0 | −2,904 B / −87 LOC |
| Inline test bytes / LOC | 1,788 B / 52 LOC | 0 (tests ported/retired, see below) | −1,788 B / −52 LOC |
| Workspace members | `libs/bytes` staged as `bytes` | removed | −1 package |
| Dependency closure | none (`caps: []`) | none (`std.bytes` is stdlib) | unchanged |

Numbers measured on base `b9b11a1f` (`libs/bytes/bytes.blood` 4,692 B / 139 lines, `package.blood` 196 B / 7 lines; first `test` at line 88).

## Tests to keep and negative controls

The four inline tests (lines 88-139) are the contract to preserve:
1. `compare is unsigned lexicographic` — empty/equal/prefix ordering; `\xff > \x00`, `\x7f < \x80` (sign-boundary negative control). Port to `std.bytes.cmp`.
2. `eq and prefix suffix` — equality, empty prefix/suffix match, non-prefix/suffix negatives. Port to `std.bytes.eq`/`starts_with`/`ends_with`.
3. `ascii and trim` — non-ASCII `caf\xc3\xa9` is not ASCII; `" \t\nhi \r\n"` trims to `hi`; all-space trims to empty; `"\xa0x\xa0"` keeps non-ASCII bytes untrimmed (negative control). Port to `std.bytes.is_ascii`/`trim_ascii`.
4. `byte index lookups` — first/last byte positions and absent needles (`None`), out-of-range/empty `byte_at` (`None`), non-char-boundary byte `\xc3\xa9` index 1 = `169`. Port to `std.bytes.find_byte_opt`/`rfind_byte` and the inline `byte_at` helper.

Keep them as an app-side or donor-conformance regression test (or record their retirement against donor coverage); donor tests `upstream/blood/std/bytes_tests.blood` and `upstream/blood/std/bytes/ops_tests.blood` exist in both snapshots and cover eq/prefix/suffix/ascii/trim/rfind/cmp/find_byte_opt. Do not weaken the negative assertions.

## Validation plan for the implementation lane (macOS arm64, offline)

1. Delete `libs/bytes/bytes.blood` and `libs/bytes/package.blood` (commit with ported/retained test evidence).
2. Build/check with the verified shared store (from `<WT>`, `<CACHE>` = shared cache, no implicit downloads):
   ```sh
   export XDG_CACHE_HOME=<CACHE> TRANSFUSION_CACHE=<CACHE>
   export HOME="$PWD/.work/home" TMPDIR="$PWD/.work/tmp" BLOOD_COLOR=never
   mkdir -p .work/home .work/tmp
   sh bootstrap/buildlib-tasks build.xsh run apps/build
   ```
   Expect `dev-store HIT` (if it says `store miss or verification failure`, stop and report; do not rebuild the chain).
3. Staged workspace check/test with the verified compiler and per-worktree std-store copy:
   ```sh
   ENTRY=$(awk '$1 == "dev-store" && $2 == "HIT" { print $3 }' .work/chain/logs/dev-apps-build.log | tail -n 1)
   STD_STORE="$PWD/.work/chain/dev-std-store"
   DB="$PWD/.work/chain/db-libs-check"
   (cd .work/chain/apps-ws && env BLOOD_STD_STORE="$STD_STORE" BLOOD_OBJ_CACHE=0 "$ENTRY/stage4" --db "$DB" --json check)
   (cd .work/chain/apps-ws && env BLOOD_STD_STORE="$STD_STORE" BLOOD_OBJ_CACHE=0 "$ENTRY/stage4" --db "$DB" --json test formats)
   ```
   Acceptance: check `ok:true` with `bytes` absent from `packages` and 0 diagnostics; formats/other libs tests unchanged (formats 26/26); `stage4 --json test bytes` reports no such package (negative control that package removal is effective). `out/xsh` and `out/xsht` are expected to remain byte-identical because no staged code depends on `bytes`; record digests to confirm.
4. Donor surface proof: run upstream std bytes tests with the pinned/candidate compiler in an isolated scratch workspace (or cite the already-qualified donor package test evidence for `std` at the pin); keep the four ported assertions as regression tests.
5. Landing gate if the change lands independently: run the protected-only gate against `<MAIN>/apps/bxsh/compat/frontier/baseline.json` (read the current count from `baseline.json`; 8,637 at base) and record `protected.in_scope == protected.count`, `protected.regressed == []`, `problems == []` (a no-op for XSH behavior, but required by the landing contract).
6. Record before/after bytes/LOC and closure in the implementation receipt; no libs other than `bytes` change.

## Effort, risk, rollback

- Effort: **S** (~1 commit; delete two files, port four tests, one apps/build check + formats tests + protected-only gate).
- Risk: **low** — zero callers, no capability/IO, donor symbols exist in both v0.0.22 and v0.0.25, and `std.bytes` names/orderings were verified in both snapshots.
- Rollback: revert the single commit; `libs/bytes` is a workspace member again and no pins/locks/scripts were touched.
- Follow-ons after this slice: `libs/collections` (10,169 B / 293 LOC), `libs/hash` (4,339 B / 101 LOC; crypto unaudited), `libs/numeric` (13,336 B / 290 LOC), `libs/time` (12,021 B / 312 LOC) — all zero callers and each an independent commit; then `libs/unicode` + `libs/formats/json` + `libs/formats/regex` adapters (larger, differential tests required); retain `formats/ini`, `fsroot` (until `libs/fsroot` vs evaluator FsRoot decision), and decide `formats/table`/`libs/proc`/`x12a_proc.blood` per the ranked recommendations in `README.md`.
