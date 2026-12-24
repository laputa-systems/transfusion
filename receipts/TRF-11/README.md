# TRF-11 — Transfusion-owned rooted filesystem substrate (`libs/fsroot`)

Scope: **macOS arm64 only** (`aarch64-apple-darwin`, Darwin 27.3.0, macOS 27.3
build 26C62). One new Blood library package under `libs/fsroot`: a `Root` bound
to a canonical absolute directory with confined relative resolution, typed
metadata, deterministic walking, transfer and explicit-mode atomic publication.
Production XSH (`apps/bxsh`, `apps/bxsht`, `apps/bxsh/compat`) is unchanged; no
BPOZ source was copied; no lock, pin, provenance, upstream, bootstrap, script,
`build.xsh`, `TODO.md` or `docs/roadmap.md` file was edited. Donors under
`upstream/blood/std/` were read only.

`<WT>` denotes the lane worktree directory and `<CACHE>` the shared repo-level
`.work/cache` holding the verified devbuild seed; both are outside the committed
tree. All receipts under `receipts/TRF-11/` are sanitized.

## Inputs and pins

| Input | Value |
| --- | --- |
| Branch / base | `lane/l11` from `main` at `38318f33abc88ba248673fed806d9895d47b58d3` |
| Spin-up commits | `ff2e88b1d25f01a8967c6f3b46c9441b7d678bc1`, `d14500ca5ad470c977933f89a3e2e04a2e6c1c71` |
| Buildlib launcher | `bootstrap/buildlib-tasks`, SHA-256 `414f5b44ba6c546fa7b5490f00bda1b2198b6ea308f6e2005bf01531ba4fd3ad` |
| Buildlib lock | `bootstrap/buildlib-tasks.lock`, SHA-256 `8ac4c5801165e46c56bce9bf444c9766c7e57cafd14c6550edfbcd1b5cc0d345` |
| Donor Blood source | `upstream/blood` pinned by `locks/blood.json` at commit `06a10fe07f89afd88bc2e7619cfab16b74f80ce7`, tree `daf01859ab6254bdf7c78f3d1af015a462da1a2e` |
| Dev-store entry | identity `c580e06dc39b6550c04071477f3f0db493c24fd50b55a7bf7194e15fa868c770` (verified HIT) |
| `stage4` compiler | SHA-256 `fc7812caebd233a66e066c2f31e897b6e431e97f6e432f02fb8704d0f7a75435` |
| Staged std store | `<WT>/.work/chain/dev-std-store` copy staged by `apps/build`; `sysroot.k2` SHA-256 `406c1d601230325576353580fb6dfc27002513f1512ac60c38565b01275b1d2a` |
| Compiler hash (receipts) | `e79b4cc9469bb062605ee22cbce55df405d7e09394634c02497a9562cbbcac73` |
| `out/xsh` | 384192 bytes, SHA-256 `9eac94fbcdc142d810e1fa30167bacb184410570d85be2e22a1453992bfe31de` |
| `out/xsht` | 450577 bytes, SHA-256 `8fbf4a7560568bb7d3101de6af82ba07d2d143b9c44425eb87c6070a7f5f96e1` |

The two app binaries are byte-identical to the T06 pinned outputs: adding
`libs/fsroot` did not change the built `xsh`/`xsht` artifacts. The existing
(unmodified) `scripts/bootstrap-chain.sh` stages every directory under `libs/`
that has a regular `package.blood` and writes `workspace.blood` with
`members: ["libs/*", "bxsh", "bxsht"]`; no script or workspace edit was needed.

## Package delivered

| File | SHA-256 | Lines |
| --- | --- | ---: |
| `libs/fsroot/package.blood` | `10ba9d94698c83ded652ed6a6939af9dd4b1fbd79ba2ea8999d145ba061f6518` | 7 |
| `libs/fsroot/fsroot.blood` | `a3739fcba58b38f3fdfe24ff63ca3a5226f9851c34c1dd3e9186db0d1d2ac2f6` | 2052 |

Manifest: `Package { name: "fsroot", src: ".", caps: [.Fs, .Env] }` (Fs for host
operations, Env for the test fixtures' temp-directory selection). No live clock
and no implicit fallback.

Public surface (all operations return `Result<_, Error>` with typed `ErrorKind`,
except the infallible `Root.path`):

- Root construction and resolution: `Root.open(path)` (absolute, NUL-free,
  realpath-resolved, must be a directory), `Root.path`, `Root.join(rel)`.
- Metadata: `Root.stat(rel)` (follows links inside the root), `Root.lstat(rel)`,
  `Root.exists(rel)`, `Root.list(rel)` (sorted immediate entries),
  `Root.walk()` (depth-bounded sorted recursive entries, symlinks reported not
  followed), `Root.tree_digest()` (FNV-1a 64-bit over walk order, path bytes,
  kind tag, file size + bytes; modes and directory sizes excluded).
- Reading: `Root.read_bytes(rel)`, `Root.read_text(rel)` (strict UTF-8,
  `InvalidUtf8` otherwise).
- Writing and transfer: `Root.create_dir(rel, mode)` (explicit mode, umask
  applies), `Root.write_atomic(rel, bytes, mode)`,
  `Root.write_text_atomic(rel, text, mode)` (same-directory temp file,
  `CreateNew`, explicit `set_file_mode`, flush/sync, rename, temp cleanup on
  failure, no leftover on error), `Root.copy_file`, `Root.copy_file_to` (cross
  root, symlink/special sources refused, mode preserved, byte-for-byte
  read-back verified), `Root.copy_tree`, `Root.copy_tree_to`,
  `Root.copy_tree_between` (partial-failure cleanup of created entries).
- Confinement rules (every relative path): non-empty, NUL-free, not absolute,
  each `/` component non-empty and neither `.` nor `..` -> `InvalidPath`;
  realpath of the joined path must stay under the root -> `Escapes`; missing
  targets map donor `IoKind.NotFound` to `ErrorKind.NotFound`; mode wider than
  `0o777` -> `InvalidMode`; depth beyond `MAX_DEPTH = 64` -> `TooDeep`.

## Tests (10 inline, 10 passed, 0 failed, 0 refused, 0 skipped)

Test names in [`test-fsroot.json`](test-fsroot.json):

1. `root rejects lexical escapes absolute paths and malformed components`
2. `root rejects symlink escapes and missing typed errors`
3. `root metadata reports kinds sizes and permission modes`
4. `root directory creation enforces modes and typed conflicts`
5. `root publishes atomically with explicit modes and no temp leftovers`
6. `root copy file preserves mode bytes and refuses conflicts`
7. `root walk is deterministic bounded and reports links without following`
8. `root fixture tree digest is stable across a verified tree copy`
9. `root tree copy cleans up created entries on partial failure`
10. `root reports typed denied errors for unreadable entries`

## Commands run

Environment (isolated stores; `<CACHE>` = the verified shared devbuild cache):

```sh
export XDG_CACHE_HOME=<CACHE> \
       HOME="$PWD/.work/home" TMPDIR="$PWD/.work/tmp" BLOOD_COLOR=never
sh bootstrap/buildlib-tasks build.xsh run apps/build
ENTRY=$(awk '$1 == "dev-store" && $2 == "HIT" { print $3 }' \
        .work/chain/logs/dev-apps-build.log | tail -n 1)
DB="$PWD/.work/chain/db-libs-check"
WT="$PWD"
(cd .work/chain/apps-ws && env BLOOD_STD_STORE="$WT/.work/chain/dev-std-store" \
  BLOOD_OBJ_CACHE=0 "$ENTRY/stage4" --db "$DB" --json check)
(cd .work/chain/apps-ws && env BLOOD_STD_STORE="$WT/.work/chain/dev-std-store" \
  BLOOD_OBJ_CACHE=0 "$ENTRY/stage4" --db "$DB" --json test fsroot)
```

`stage4` runs against the workspace staged by `apps/build`
(`<WT>/.work/chain/apps-ws`), with `BLOOD_STD_STORE` pointing at the writable
staged copy `<WT>/.work/chain/dev-std-store` created by `apps/build` (never the
sealed entry's own `std-store` path) and `BLOOD_OBJ_CACHE=0`.

## Results

- `apps/build`: exit 0 in 19 s, dev-store **HIT**
  (`<CACHE>/devbuild/entries/c580e06d…`), `out/xsh` and `out/xsht` digests
  unchanged (see [`apps-build.log`](apps-build.log)).
- `stage4 --json check`: `ok: true`, packages
  `["bxsh","bxsht","bytes","collections","fsroot","hash","numeric","time","unicode"]`,
  0 diagnostics; raw receipt in [`check.json`](check.json).
- `stage4 --json test fsroot`: `ok: true`, exit 0, `picked: 10`, `executed: 10`,
  `passed: 10`, `failed: 0`, `refused: 0`; raw receipt in
  [`test-fsroot.json`](test-fsroot.json).

## Negative controls

1. **In-suite negative assertions** (executed by the passing tests):
   - Lexical refusals: empty, absolute, trailing/duplicate slash, `.`, `..`,
     embedded NUL; NUL/relative `Root::open` inputs.
   - Confinement: symlink inside root accepted, symlink to outside refused with
     `Escapes`; missing entry surfaces typed `NotFound`; unreadable (mode 0)
     entry surfaces typed `Denied`; escaping `create_dir`/write/copy refused.
   - Publication: requested modes applied exactly (`0o600` = 384, `0o644` = 420),
     oversize mode refused `InvalidMode`, existing target overwritten, no temp
     name left behind after success or failed stage, failed publication leaves
     the previous target intact.
   - Transfer: symlink/special sources refused, source and destination same
     entry refused `SameFile`, existing destination refused `Exists`, copied
     bytes and mode verified, partial tree-copy failure cleans created entries.
   - Walk: deterministic sorted order, depth bound `TooDeep`, loop symlink
     reported as `Symlink` without following, fixture digest pinned and stable
     across a verified tree copy.
2. **Independent mutation controls** ([`negative-controls.log`](negative-controls.log)):
   three mutants were written only into the staged scratch copy
   `<WT>/.work/chain/apps-ws/libs/fsroot/fsroot.blood`, run with the verified
   `stage4`, and reverted (staged copy byte-identical afterwards; sha256
   `a3739fcb…`). Each mutant failed the expected tests:
   - disable `in_root` confinement -> 7 passed / 3 failed
     (atomic publication, symlink escapes, walk);
   - stop rejecting `..` components in `check_rel` -> 7 passed / 3 failed
     (lexical escapes, directory creation, copy);
   - force publication mode to `0o644` (420) -> 7 passed / 3 failed
     (copy mode check, fixture digest, publication mode).
3. **Selector refusal controls** ([`negative-controls.log`](negative-controls.log)):
   `stage4 --json test fsroot.nonexistent` and
   `stage4 --json test not_a_package` both exit 2 with refusal `unknown test
   target`, confirming the package selector is not empty or silently ignored.

## Donor provenance (read-only `upstream/blood/std/`)

No donor files were modified and no BPOZ source was used. The `fsroot.blood`
header records the split:

- `std.sys.Fs` (`resolve`, `lstat`, `stat`, `list`, `open`, `read`, `write`,
  `sync`, `rename`, `remove`, `set_file_mode`, `symlink` in tests),
  `std.sys.Stat`, `std.sys.FileKind`, `std.sys.IoKind` supply the capability
  layer and host metadata.
- `std.path.is_under_in`, `is_abs_in`, `join_in`, `host_flavor` supply host path
  checks.
- `std.os.temp_name`, `OpenHow.CreateNew`, `open_mode_os`,
  `std.sys.set_file_mode`, `std.sys.Fs.sync` supply the same-directory temp
  staging, explicit-mode forcing and durable flush primitives for publication.
- `std.text.from_utf8_slice`, `std.bytes.eq` supply strict UTF-8 decoding and
  byte compare.
- Confinement rules, typed errors, metadata mapping, deterministic walk order,
  staged tree copy and explicit-mode publication are new Transfusion code.

## Gaps and limitations

- `libs/fsroot` is a workspace library member only; it is not wired into
  `apps/bxsh`/`apps/bxsht`, so production XSH behavior is unchanged and no XSH
  compat/oracle claims are made here.
- D10 `ci_filter.xsh` itself was not executed in this lane; the fs closure it
  needs (`read_text`/`read_bytes`, writes, path ops, existence/stat checks) is
  covered by the surface above, but porting/executing D10 belongs to the
  integration step.
- No removal/rename or symlink-creation API is exposed (`remove`/`rename` are
  used internally for temp publication; tests create symlinks via
  `std.sys.Fs.symlink`). No directory fsync on parent after rename.
- `tree_digest` is FNV-1a 64-bit (not cryptographic); it is a deterministic
  fixture digest, not an integrity hash.
- `copy_file_to`/tree copy refuse symlink and special-file sources rather than
  preserving links.
- Only macOS arm64 was built, checked and tested; Linux x86-64 musl is not
  qualified here.
- `.work/` scratch state (staged workspace, DBs, logs) is uncommitted; only
  `libs/fsroot/` and `receipts/TRF-11/` are added.
