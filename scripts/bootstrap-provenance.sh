#!/bin/sh
# Regenerate the pristine Blood source provenance records from upstream/blood.
#
#   scripts/bootstrap-provenance.sh            regenerate provenance/blood-*
#   scripts/bootstrap-provenance.sh --verify   verify upstream/blood against the committed records
#
# The snapshot is the tracked tree of the pinned Blood commit; no seed archive, tool binary or
# generated store is part of it. macOS arm64 (aarch64-apple-darwin) campaign pass.
set -eu
LC_ALL=C
export LC_ALL

die() { printf 'provenance: %s\n' "$*" >&2; exit 1; }

mode=write
case "${1:-}" in
    '') ;;
    --verify) mode=verify ;;
    *) die "unknown argument: $1" ;;
esac

root=$(CDPATH='' cd -- "$(dirname -- "$0")/.." && pwd)
up=$root/upstream/blood
out=$root/provenance
lock=$root/locks/blood.json
[ -d "$up" ] || die "missing snapshot: $up"
[ -f "$lock" ] || die "missing lock: $lock"

field() {
    sed -n "s/^[[:space:]]*\"$1\"[[:space:]]*:[[:space:]]*\"\([^\"]*\)\".*$/\1/p" "$lock" | head -n 1
}
commit=$(field commit)
tree=$(sed -n 's/^[[:space:]]*"tree"[[:space:]]*:[[:space:]]*"\([^"]*\)".*$/\1/p' "$lock" | head -n 1)
[ -n "$commit" ] && [ -n "$tree" ] || die "locks/blood.json lacks source commit/tree"

sha256_file() {
    if command -v shasum >/dev/null 2>&1; then
        shasum -a 256 -- "$1" | awk '{print $1}'
    else
        sha256sum -- "$1" | awk '{print $1}'
    fi
}

if [ "$mode" = verify ]; then
    [ -d "$out" ] || die "missing provenance directory: $out"
    for file in blood-source.manifest.tsv blood-source.sha256 blood-source.executable.txt \
                blood-source.json blood-notices.md; do
        [ -f "$out/$file" ] || die "missing provenance/$file"
    done
    (cd "$up" && shasum -a 256 --status -c "$out/blood-source.sha256") ||
        die "upstream/blood digests differ from provenance/blood-source.sha256"
    files=$(find "$up" -type f | wc -l | tr -d ' ')
    manifest_rows=$(grep -vc '^#' "$out/blood-source.manifest.tsv")
    [ "$files" = "$manifest_rows" ] || die "upstream/blood has $files files, manifest lists $manifest_rows"
    if find "$up" -type l | grep -q .; then
        die "upstream/blood contains a symlink"
    fi
    printf 'provenance: verified %s files in upstream/blood\n' "$files"
    exit 0
fi

work=$(mktemp -d "${TMPDIR:-/tmp}/transfusion-provenance.XXXXXXXX") || die 'cannot create temporary directory'
trap 'rm -rf -- "$work"' 0 HUP INT QUIT TERM

mkdir -p "$out"

# Sorted snapshot inventory, relative paths without the leading "./".
find "$up" -type f | sed "s|^$up/||" | LC_ALL=C sort > "$work/paths"
if find "$up" -type l | grep -q .; then
    die "upstream/blood contains a symlink; the pinned snapshot is regular files only"
fi
if find "$up" ! -type f ! -type d | grep -q .; then
    die "upstream/blood contains a special file"
fi

# SHA-256 in the same sorted order, for `shasum -a 256 -c` from upstream/blood.
(cd "$up" && find . -type f | LC_ALL=C sort | while IFS= read -r path; do printf '%s\n' "$path"; done | \
    xargs -n 100 shasum -a 256) > "$out/blood-source.sha256"

# Executable-bit inventory, sorted, relative without "./".
(cd "$up" && find . -type f -perm +111 -print | sed 's|^\./||' | LC_ALL=C sort) > "$out/blood-source.executable.txt"

# Git blob SHA-1 for every file, if Git is available; proves the snapshot equals the pinned tree.
have_git=0
if command -v git >/dev/null 2>&1; then
    have_git=1
    sed "s|^|$up/|" "$work/paths" | git hash-object --stdin-paths > "$work/blobs"
    if [ "$(wc -l < "$work/blobs" | tr -d ' ')" != "$(wc -l < "$work/paths" | tr -d ' ')" ]; then
        die "git hash-object returned an unexpected line count"
    fi
fi

# File sizes and permission strings in the same sorted order, without spawning one stat per file.
(cd "$up" && find . -type f | LC_ALL=C sort | xargs -n 100 stat -f '%z %Sp' | awk '{ print $1 "\t" $2 }') > "$work/stats"

{
    printf '#path\tmode\tsize\tsha256\tgit_blob_sha1\n'
    awk -v blobs_file="$work/blobs" -v have_blobs="$have_git" '
        BEGIN {
            n = 0
            if (have_blobs == 1) {
                while ((getline line < blobs_file) > 0) {
                    blob[++n] = line
                }
                close(blobs_file)
            }
        }
        FILENAME == ARGV[1] {
            # lines are "<sha256>  ./<path>"
            sha[substr($0, 67)] = substr($0, 1, 64)
            next
        }
        FILENAME == ARGV[2] {
            # lines are "<size>\t<perm-string>"
            stat_line[++line_count] = $0
            next
        }
        {
            path = $0
            key = "./" path
            if (!(key in sha)) {
                print "provenance: no sha256 record for " path > "/dev/stderr"
                exit 1
            }
            split(stat_line[FNR], parts, "\t")
            size = parts[1]
            mode = (substr(parts[2], 4, 1) == "x") ? "100755" : "100644"
            blob_hash = (have_blobs == 1) ? blob[FNR] : ""
            print path "\t" mode "\t" size "\t" sha[key] "\t" blob_hash
        }
    ' "$out/blood-source.sha256" "$work/stats" "$work/paths"
} > "$work/manifest.tmp"
mv -f "$work/manifest.tmp" "$out/blood-source.manifest.tsv"

# Verify the snapshot against the pinned Git tree when the fetched object store is at hand.
gitdir=$root/.work/blood-git
git_verified=false
if [ "$have_git" = 1 ] && [ -d "$gitdir/.git" ]; then
    if git -C "$gitdir" cat-file -e "$commit^{commit}" 2>/dev/null; then
        git -C "$gitdir" ls-tree -r "$commit" | awk '{ print $1 "\t" $3 "\t" $4 }' | LC_ALL=C sort -t "$(printf '\t')" -k3 > "$work/tree"
        awk -F '\t' 'NR > 1 { print $2 "\t" $5 "\t" $1 }' "$out/blood-source.manifest.tsv" | LC_ALL=C sort -t "$(printf '\t')" -k3 > "$work/snapshot"
        if cmp -s "$work/tree" "$work/snapshot"; then
            git_verified=true
        else
            die "upstream/blood differs from the pinned Git tree $tree"
        fi
        if [ "$(git -C "$gitdir" rev-parse "$commit^{tree}")" != "$tree" ]; then
            die "fetched commit tree does not equal locked tree $tree"
        fi
    fi
fi

counts=$(awk -F '\t' '
    NR > 1 { files += 1; bytes += $3; modes[$2] += 1 }
    END { printf "%d %d %d %d", files, bytes, modes["100644"], modes["100755"] }' "$out/blood-source.manifest.tsv")
set -- $counts
file_count=$1
total_bytes=$2
regular_count=$3
exec_count=$4

{
    printf '{\n'
    printf '  "schema": 1,\n'
    printf '  "target": "aarch64-apple-darwin",\n'
    printf '  "source": {\n'
    printf '    "repository": "anomalyco/blood",\n'
    printf '    "url": "https://github.com/anomalyco/blood",\n'
    printf '    "commit": "%s",\n' "$commit"
    printf '    "tree": "%s",\n' "$tree"
    printf '    "snapshot": "upstream/blood"\n'
    printf '  },\n'
    printf '  "inventory": {\n'
    printf '    "files": %d,\n' "$file_count"
    printf '    "total_bytes": %d,\n' "$total_bytes"
    printf '    "modes": {"100644": %d, "100755": %d},\n' "$regular_count" "$exec_count"
    printf '    "symlinks": 0,\n'
    printf '    "submodules": 0,\n'
    printf '    "matched_pinned_tree": %s\n' "$git_verified"
    printf '  },\n'
    printf '  "exclusions": [\n'
    printf '    {"path": ".git", "kind": "vcs metadata", "reason": "not part of the tracked tree; the pinned commit/tree SHA-1 is recorded instead"},\n'
    printf '    {"path": ".work", "kind": "generated stores", "reason": "disposable per-worktree compiler/tool store, caches and scratch; never committed"},\n'
    printf '    {"path": "blood-0.0.22-macos-arm64.tar.gz", "kind": "release seed archive", "reason": "acquired into the isolated .work/cache/seed store and verified by size and SHA-256; never committed"},\n'
    printf '    {"path": "blood-0.0.22-*.tar.gz, seed XSH runtime/tool binaries", "kind": "tool binaries", "reason": "packaged executables and seed payloads are release artifacts; only source and notices are committed"}\n'
    printf '  ],\n'
    printf '  "generated_by": "scripts/bootstrap-provenance.sh",\n'
    printf '  "generator_sha256": "%s",\n' "$(sha256_file "$root/scripts/bootstrap-provenance.sh")"
    printf '  "records": {\n'
    printf '    "manifest": {"path": "provenance/blood-source.manifest.tsv", "sha256": "%s"},\n' "$(sha256_file "$out/blood-source.manifest.tsv")"
    printf '    "sha256": {"path": "provenance/blood-source.sha256", "sha256": "%s"},\n' "$(sha256_file "$out/blood-source.sha256")"
    printf '    "executables": {"path": "provenance/blood-source.executable.txt", "sha256": "%s"},\n' "$(sha256_file "$out/blood-source.executable.txt")"
    printf '    "notices": {"path": "provenance/blood-notices.md"}\n'
    printf '  },\n'
    printf '  "notice_files": [\n'
    printf '    {"path": "LICENSE", "sha256": "%s"},\n' "$(sha256_file "$up/LICENSE")"
    printf '    {"path": "THIRD-PARTY-NOTICES.md", "sha256": "%s"},\n' "$(sha256_file "$up/THIRD-PARTY-NOTICES.md")"
    printf '    {"path": "UNICODE-LICENSE.txt", "sha256": "%s"},\n' "$(sha256_file "$up/UNICODE-LICENSE.txt")"
    printf '    {"path": "editors/textmate/LICENSE", "sha256": "%s"}\n' "$(sha256_file "$up/editors/textmate/LICENSE")"
    printf '  ]\n'
    printf '}\n'
} > "$out/blood-source.json"

printf 'provenance: wrote provenance/blood-source.{json,manifest.tsv,sha256,executable.txt} (%s files, %s bytes, matched_pinned_tree=%s)\n' \
    "$file_count" "$total_bytes" "$git_verified"
