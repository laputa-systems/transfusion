#!/bin/sh
# Negative control: candidate xsh matches the reference except extra stdout on help.
set -eu
PATH=/usr/bin:/bin:/usr/sbin:/sbin
tmp="${TMPDIR:?TMPDIR must point to a scratch directory}"
out=$(mktemp "$tmp/x10cli-control-out.XXXXXX") || exit 70
err=$(mktemp "$tmp/x10cli-control-err.XXXXXX") || exit 70
trap 'rm -f "$out" "$err"' EXIT
trap 'rm -f "$out" "$err"; exit 129' HUP
trap 'rm -f "$out" "$err"; exit 130' INT
trap 'rm -f "$out" "$err"; exit 143' TERM
status=0
"@CANDIDATE@" "$@" >"$out" 2>"$err" || status=$?
if [ "$#" -eq 0 ] || [ "${1:-}" = "--help" ] || [ "${1:-}" = "-h" ]; then
  printf 'extra\n' >> "$out"
fi
cat "$out"
cat "$err" >&2
exit "$status"
