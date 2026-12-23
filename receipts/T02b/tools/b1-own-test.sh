#!/bin/sh
# Bounded B1 compiler own-test run with one stage compiler on the staged bootstrap workspace.
# usage: helpers/b1-own-test.sh STAGE LABEL BINARY DB TEST_FILE...
set -u
root=$(CDPATH='' cd -- "$(dirname "$0")/.." && pwd)
stage=$1; label=$2; bin=$3; db=$4
shift 4
cd "$root/ws" || exit 90
log="$root/logs/own-$label.log"
: > "$log"
rc=0
start=$(date +%s)
env -u BLOOD_STD_STORE BLOOD_OBJ_CACHE=0 "$bin" --db "$db" --json test "$@" >"$root/logs/own-$label.json" 2>"$root/logs/own-$label.err" || rc=$?
end=$(date +%s)
echo "stage=$stage label=$label rc=$rc elapsed=$((end-start))" >> "$log"
wc -c "$root/logs/own-$label.json" "$root/logs/own-$label.err" >> "$log"
exit 0
