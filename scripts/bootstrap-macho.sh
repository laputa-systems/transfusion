#!/bin/sh
# Run scripts/bootstrap-macho.xsh with the pinned Buildlib XSH runtime and modules that
# bootstrap/buildlib-tasks already acquired into the isolated cache.
#
# usage: scripts/bootstrap-macho.sh PATH...
# macOS arm64 (aarch64-apple-darwin) only for this campaign pass.
set -eu
LC_ALL=C
export LC_ALL

root=$(CDPATH='' cd -- "$(dirname -- "$0")/.." && pwd)
cache=${XDG_CACHE_HOME:-$HOME/.cache}/buildlib-xsh
lock=$root/bootstrap/buildlib-tasks.lock
[ -f "$lock" ] || { printf 'bootstrap-macho: missing lock: %s\n' "$lock" >&2; exit 2; }

runtime_sha=$(awk '$1 == "aarch64-apple-darwin" { print $4; exit }' "$lock")
archive_sha=$(awk '$1 == "archive" { print $4; exit }' "$lock")
[ -n "$runtime_sha" ] && [ -n "$archive_sha" ] || {
    printf 'bootstrap-macho: lock lacks the macOS arm64 runtime or archive pin\n' >&2
    exit 2
}
runtime=$cache/$runtime_sha
library=$cache/buildlib-$archive_sha
[ -f "$runtime" ] && [ -x "$runtime" ] && [ ! -L "$runtime" ] || {
    printf 'bootstrap-macho: cached runtime missing: %s\n' "$runtime" >&2
    printf 'bootstrap-macho: run sh bootstrap/buildlib-tasks build.xsh tasks --json first\n' >&2
    exit 2
}
[ -d "$library" ] && [ ! -L "$library" ] || {
    printf 'bootstrap-macho: cached modules missing: %s\n' "$library" >&2
    exit 2
}
XSH_MODULE_PATH=$library
export XSH_MODULE_PATH
exec "$runtime" "$root/scripts/bootstrap-macho.xsh" -- "$@"
