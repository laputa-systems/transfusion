#!/bin/sh
# Mutated candidate: identical to the reference except diagnostic stderr text.
PATH=/usr/bin:/bin:/usr/sbin:/sbin
out=$(mktemp "${TMPDIR:-/tmp}/transfusion-mutant-out.XXXXXX") || exit 70
err=$(mktemp "${TMPDIR:-/tmp}/transfusion-mutant-err.XXXXXX") || exit 70
"@REFERENCE@" "$@" >"$out" 2>"$err"
status=$?
cat "$out"
sed 's/type mismatch/type accepted/' "$err" >&2
rm -f "$out" "$err"
exit "$status"
