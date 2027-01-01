#!/bin/sh
# Verify, or explicitly acquire, this host's pinned Blood seed into an isolated
# per-worktree cache under .work/cache/seed. The archive is never committed.
#
# usage: scripts/acquire-seed.sh [--fetch|--verify] [--cache DIR]
#
# The seed archive identity (size and SHA-256) is fixed in locks/blood.json (macOS arm64,
# and the default for hosts that only check the archive) or locks/blood-linux-x86_64.json.
set -eu
LC_ALL=C
export LC_ALL

die() { printf 'acquire-seed: %s\n' "$*" >&2; exit 1; }

mode=fetch
cache=
while [ "$#" -gt 0 ]; do
    case "$1" in
        --fetch) mode=fetch ;;
        --verify) mode=verify ;;
        --cache)
            [ "$#" -ge 2 ] || die '--cache needs a directory'
            cache=$2
            shift
            ;;
        *) die "unknown argument: $1" ;;
    esac
    shift
done

root=$(CDPATH='' cd -- "$(dirname -- "$0")/.." && pwd)
[ -n "$cache" ] || cache=${TRANSFUSION_CACHE:-$root/.work/cache}
case "$cache" in /*) ;; *) die "cache must be an absolute path: $cache" ;; esac

case "$(uname -s)/$(uname -m)" in
    Linux/x86_64)
        lock=$root/locks/blood-linux-x86_64.json
        want_target=x86_64-unknown-linux-gnu want_size=136750597
        want_sha256=9b79537d6096747979ea1d63d92a14aacd4a041ab8e1b4c6e8e74329ab421083
        ;;
    *)
        lock=$root/locks/blood.json
        want_target=aarch64-apple-darwin want_size=131539117
        want_sha256=f9d08c66232ecf20ac9b57653e9556fd1f21e956e72cae2ba7cf829e303e7e86
        ;;
esac
[ -f "$lock" ] || die "missing lock: $lock"
[ ! -L "$lock" ] || die "lock must not be a symlink: $lock"

# Tiny field reader for the flat strings in locks/blood.json; avoids a JSON runtime.
field() {
    sed -n "s/^[[:space:]]*\"$1\"[[:space:]]*:[[:space:]]*\"\([^\"]*\)\".*$/\1/p" "$lock" | head -n 1
}
number() {
    sed -n "s/^[[:space:]]*\"$1\"[[:space:]]*:[[:space:]]*\([0-9][0-9]*\).*$/\1/p" "$lock" | head -n 1
}

target=$(field target)
archive_name=$(field archive_name)
archive_url=$(field archive_url)
archive_size=$(number archive_size)
archive_sha256=$(field archive_sha256)
tag=$(field tag)
[ "$target" = "$want_target" ] || die "lock target is '$target', expected $want_target"
[ -n "$archive_name" ] && [ -n "$archive_url" ] && [ -n "$archive_size" ] && [ -n "$archive_sha256" ] ||
    die "$lock is missing seed fields"
case "$archive_size" in ''|0*|*[!0-9]*) die "invalid archive size: $archive_size" ;; esac
[ "${#archive_sha256}" -eq 64 ] || die "invalid archive SHA-256"
case "$archive_sha256" in *[!0-9a-f]*) die "invalid archive SHA-256" ;; esac
[ "$archive_size" = "$want_size" ] || die "unexpected archive size $archive_size"
[ "$archive_sha256" = "$want_sha256" ] ||
    die "unexpected archive SHA-256 $archive_sha256"
[ "$tag" = "v0.0.29" ] || die "unexpected seed tag $tag"

sha256_file() {
    if command -v shasum >/dev/null 2>&1; then
        shasum -a 256 -- "$1" | awk '{print $1}'
    elif command -v sha256sum >/dev/null 2>&1; then
        sha256sum -- "$1" | awk '{print $1}'
    else
        die 'need shasum or sha256sum'
    fi
}

verify() {
    file=$1
    [ -f "$file" ] && [ ! -L "$file" ] || die "seed archive is missing or not a regular file: $file"
    actual_size=$(wc -c < "$file" | tr -d ' ')
    [ "$actual_size" = "$archive_size" ] ||
        die "seed archive size $actual_size does not match pinned $archive_size: $file"
    actual_sha=$(sha256_file "$file")
    [ "$actual_sha" = "$archive_sha256" ] ||
        die "seed archive SHA-256 $actual_sha does not match pinned $archive_sha256: $file"
    printf 'acquire-seed: verified %s (%s bytes, sha256 %s)\n' "$file" "$actual_size" "$actual_sha"
}

mkdir -p "$cache/seed"
archive=$cache/seed/$archive_name

if [ -f "$archive" ] && [ ! -L "$archive" ]; then
    verify "$archive"
    exit 0
fi
[ ! -L "$archive" ] || die "refusing symlinked cache entry: $archive"
if [ "$mode" = verify ]; then
    die "seed archive is not cached at $archive (run bootstrap/acquire)"
fi
command -v curl >/dev/null 2>&1 || die 'need curl for explicit acquisition'
[ ! -L "$cache/seed" ] || die "refusing symlinked cache directory: $cache/seed"
stage=$(mktemp -d "$cache/seed/.acquire.XXXXXXXX") || die 'cannot create staging directory'
trap 'rm -rf -- "$stage"' 0 HUP INT QUIT TERM
candidate=$stage/$archive_name
printf 'acquire-seed: fetching %s\n' "$archive_url"
curl --fail --location --max-time 900 --proto '=https' --proto-redir '=https' \
    --max-filesize "$archive_size" --output "$candidate" "$archive_url" ||
    die "download failed: $archive_url"
verify "$candidate"
mv -- "$candidate" "$archive"
rm -rf -- "$stage"
trap - 0 HUP INT QUIT TERM
printf 'acquire-seed: published %s\n' "$archive"
