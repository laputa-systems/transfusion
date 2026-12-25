#!/bin/sh
# Negative control: candidate xsh matches the reference except exit status 1 for --bogus.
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
cat "$out"
cat "$err" >&2
if [ "${1:-}" = "--bogus" ]; then
  exit 1
fi
exit "$status"
