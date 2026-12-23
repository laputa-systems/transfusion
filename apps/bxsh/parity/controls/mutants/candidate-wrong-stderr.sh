#!/bin/sh
# Mutated candidate: identical to the reference except an extra stderr line.
PATH=/usr/bin:/bin:/usr/sbin:/sbin
out=$(mktemp "${TMPDIR:-/tmp}/transfusion-mutant-out.XXXXXX") || exit 70
err=$(mktemp "${TMPDIR:-/tmp}/transfusion-mutant-err.XXXXXX") || exit 70
"@REFERENCE@" "$@" >"$out" 2>"$err"
status=$?
cat "$out"
cat "$err" >&2
printf 'unexpected stderr\n' >&2
rm -f "$out" "$err"
exit "$status"
