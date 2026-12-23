#!/bin/sh
# Mutated candidate: identical to the reference except one computed stdout value.
PATH=/usr/bin:/bin:/usr/sbin:/sbin
out=$(mktemp "${TMPDIR:-/tmp}/transfusion-mutant-out.XXXXXX") || exit 70
err=$(mktemp "${TMPDIR:-/tmp}/transfusion-mutant-err.XXXXXX") || exit 70
"@REFERENCE@" "$@" >"$out" 2>"$err"
status=$?
sed 's/^14$/15/' "$out"
cat "$err" >&2
rm -f "$out" "$err"
exit "$status"
