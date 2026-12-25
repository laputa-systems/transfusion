# Blood source provenance

Scope: macOS arm64 (`aarch64-apple-darwin`) campaign pass. The imported snapshot is pristine,
separate from integration patches, and preserves every upstream notice. Pins are fixed for this
work and are not changed by feature lanes.

## Source pin and snapshot

| Property | Value |
| --- | --- |
| Upstream repository | `anomalyco/blood` (`https://github.com/anomalyco/blood`) |
| Commit | `8b39d92952b9cbf980d6fa9e0684d8e3df0d76fe` |
| Git tree | `e433279a5724ed89b2e9dec4590b3aa63919412c` |
| Snapshot path | `upstream/blood/` |
| Files | 7441 regular files, 226720957 bytes |
| Modes | 7337 `100644`, 104 `100755` |
| Symlinks / submodules / special files | 0 / 0 / 0 |
| Matched pinned Git tree | yes (mode, blob SHA-1 and content re-derived from the fetched commit) |

The snapshot was materialized from the fetched pinned commit with
`git -C .work/blood-git archive FETCH_HEAD | tar -x -C upstream/blood` and audited by
`scripts/bootstrap-provenance.sh`; `--verify` re-checks digests and the file set without network
access.

## Provenance records

| Record | Contents |
| --- | --- |
| `provenance/blood-source.manifest.tsv` | Header `#path\tmode\tsize\tsha256\tgit_blob_sha1`; one sorted row per tracked file (path relative to `upstream/blood`, no leading `./`) |
| `provenance/blood-source.sha256` | `shasum -a 256` lines for every file, checkable from `upstream/blood` with `shasum -a 256 --status -c ../../provenance/blood-source.sha256` |
| `provenance/blood-source.executable.txt` | Sorted list of the 96 executable paths relative to `upstream/blood` |
| `provenance/blood-source.json` | Machine-readable summary: commit, tree, inventory, exclusions, generator digest, record digests, notice file digests |
| `provenance/blood-notices.md` | Notice and license inventory, including third-party components named in `THIRD-PARTY-NOTICES.md` |
| `provenance/blood-package-graph.tsv` | Workspace package graph: one row per direct `deps` / `test_deps` edge and one row per isolated package |
| `provenance/blood-bootstrap-edges.tsv` | The four dependency edges inside the compiler bootstrap closure |
| `provenance/blood-bootstrap-closure.json` | Derived closure vs `tools/bootstrap-members.txt`, edge list and class definitions |
| `provenance/blood-package-classification.tsv` | Class and reason for each of the 148 workspace package manifests |

Records are regenerated, never hand-edited:

```sh
sh scripts/bootstrap-provenance.sh            # regenerate provenance/blood-source.*
sh scripts/bootstrap-provenance.sh --verify   # verify the snapshot against the records
sh scripts/bootstrap-closure.sh               # regenerate graph, closure and classification
sh scripts/bootstrap-closure.sh --verify      # verify closure against tools/bootstrap-members.txt
```

## Exclusions and justification

The pristine snapshot contains the tracked tree only. Nothing else is committed under
`upstream/blood/`:

| Excluded | Kind | Justification |
| --- | --- | --- |
| `.git` | VCS metadata | Not part of the tracked tree; the pinned commit and tree SHA-1 are recorded instead |
| `.work/` | generated stores, caches, scratch | Disposable per-worktree build state; never committed |
| `blood-0.0.22-macos-arm64.tar.gz` (and the deferred Linux seed) | release seed archives | Acquired into the isolated `.work/cache/seed` store and verified by byte size and SHA-256; never committed |
| seed XSH runtime, compiler binaries and other tool binaries | tool binaries | Packaged release artifacts, verified by digest at acquisition; only source and notices are committed |

No patch is applied to `upstream/blood/`; integration patches, when they appear, live separately
under `patches/blood/`.

## Bootstrap closure

`tools/kaizen-check` verifies `tools/bootstrap-members.txt` matches the transitive workspace
`deps` closure of `compiler/package.blood` plus `std`, ordered `std`, `compiler`, then sorted
`pkg/*`. `scripts/bootstrap-closure.sh` re-derives the same closure from the package manifests and
reports `matches_manifest: true`:

| Package | Directory | Package name | Direct deps |
| --- | --- | --- | --- |
| `std` | `std/` | (std) | — |
| `blood` | `compiler/` | `blood` | `verify`, `diff`, `binfmt`, `blood_core` |
| `binfmt` | `pkg/binfmt/` | `binfmt` | — |
| `blood_core` | `pkg/core/` | `blood_core` | — |
| `diff` | `pkg/diff/` | `diff` | — |
| `verify` | `pkg/verify/` | `verify` | — |

Closure edges derived from `compiler/package.blood`:

- `compiler` → `pkg/verify`
- `compiler` → `pkg/diff`
- `compiler` → `pkg/binfmt`
- `compiler` → `pkg/core`

No workspace manifest declares a non-workspace `Dep { source: ... }`.

## Package classification (all 148 workspace manifests)

| Class | Count | Meaning |
| --- | ---: | --- |
| bootstrap closure | 6 | `std`, `compiler`, `pkg/binfmt`, `pkg/core`, `pkg/diff`, `pkg/verify`; the B0/B1 qualification scope |
| required XSH closure | 0 | Nothing promoted yet; frozen by the later XSH contract gate from native reference outcomes |
| optional donor | 60 | Packages and apps named in the roadmap donor map and their workspace dependency closure; retained unmodified, not compiled or qualified in this pass |
| unrelated retained source | 82 | Remaining workspace members; retained pristine and never a blocking admission gate |

The classification is a retained-source policy record, not a claim that a package builds. Every
package promoted to a required closure must pass its own relevant tests later. A broken unrelated
UI, ML or service package never blocks the bootstrap closure or BXSH.

## Notices

Preserved in place and inventoried in `provenance/blood-notices.md`: root `LICENSE` (MIT,
Anomaly), `THIRD-PARTY-NOTICES.md`, `UNICODE-LICENSE.txt` and `editors/textmate/LICENSE`, plus the
third-party components (Unicode V3, notcurses, Wycheproof, Zstandard, libdeflate, Ghostty,
musl/FDLIBM, Brotli dictionary, image-rs, tree-sitter-javascript, jsdiff, OpenCode, OpenTUI, Żmij,
Dragonbox, 1BRC, Zoekt, wayland-protocols) named there. No notice text is edited, stripped or
relocated.
