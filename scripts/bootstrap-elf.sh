#!/bin/sh
# Run scripts/bootstrap-elf.xsh with the pinned Buildlib XSH runtime and modules that
# bootstrap/buildlib-tasks already acquired into the isolated cache (Linux x86-64).
#
# usage: scripts/bootstrap-elf.sh inspect|static PATH...
set -eu
LC_ALL=C
export LC_ALL

die() { printf 'bootstrap-elf: %s\n' "$*" >&2; exit 2; }

root=$(CDPATH='' cd -- "$(dirname -- "$0")/.." && pwd)
cache=${XDG_CACHE_HOME:-$HOME/.cache}/buildlib-xsh
lock=$root/bootstrap/buildlib-tasks.lock
[ -f "$lock" ] || die "missing lock: $lock"
runtime=$cache/$(awk '$1 == "x86_64-unknown-linux-musl" { print $4; exit }' "$lock")
library=$cache/buildlib-$(awk '$1 == "archive" { print $4; exit }' "$lock")
[ -f "$runtime" ] && [ -x "$runtime" ] && [ ! -L "$runtime" ] && [ -d "$library" ] && [ ! -L "$library" ] ||
    die 'cached runtime or modules missing; run sh bootstrap/buildlib-tasks build.xsh tasks --json first'
XSH_MODULE_PATH=$library
export XSH_MODULE_PATH
exec "$runtime" "$root/scripts/bootstrap-elf.xsh" -- "$@"
