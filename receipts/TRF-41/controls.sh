#!/bin/sh
# TRF-41 R10 refresh-verify negative controls (macOS arm64).
# Each control mutates a disposable copy and must fail closed (refresh-verify rc=1).
set -eu
LC_ALL=C
export LC_ALL

ROOT=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
cd "$ROOT"
NEG=.work/tmp/refresh-neg
OUT=receipts/TRF-41/negative
rm -rf "$NEG"
mkdir -p "$NEG" "$OUT"
log=$OUT/controls.log
: > "$log"
failures=0

python3 receipts/TRF-41/control-mutations.py plans "$NEG"

record() {
    name=$1
    rc=$2
    expected=$3
    printf 'control\t%s\trc=%s\texpected_rc=%s\n' "$name" "$rc" "$expected" >> "$log"
    if [ "$rc" -ne "$expected" ]; then
        printf 'control: UNEXPECTED rc for %s: %s != %s\n' "$name" "$rc" "$expected" >&2
        failures=$((failures + 1))
    fi
}

verify_negative() {
    name=$1
    plan=$2
    set +e
    python3 scripts/refresh.py verify --plan "$plan" --out "$NEG/$name.verify.json" \
        > "$NEG/$name.log" 2>&1
    rc=$?
    set -e
    record "$name" "$rc" 1
    cat "$NEG/$name.log" >> "$log"
    cp "$NEG/$name.verify.json" "$OUT/$name.verify.json"
    cp "$NEG/$name.log" "$OUT/$name.log"
}

verify_negative tampered-plan-input "$NEG/plan-tampered-input.json"
verify_negative tampered-plan-gate "$NEG/plan-tampered-gate.json"
verify_negative tampered-plan-frontier "$NEG/plan-tampered-frontier.json"
verify_negative tampered-plan-current-baseline "$NEG/plan-tampered-current-baseline.json"
verify_negative tampered-plan-current-tree "$NEG/plan-tampered-current-tree.json"
verify_negative tampered-plan-identity "$NEG/plan-tampered-identity.json"
verify_negative missing-rollback-entry "$NEG/plan-missing-rollback.json"

mkdir -p "$NEG/empty-store"
set +e
python3 scripts/refresh.py verify --plan receipts/TRF-41/plan-v0.0.22.json \
    --dev-store "$NEG/empty-store" --out "$NEG/missing-store-entry.verify.json" \
    > "$NEG/missing-store-entry.log" 2>&1
rc=$?
set -e
record missing-store-entry "$rc" 1
cat "$NEG/missing-store-entry.log" >> "$log"
cp "$NEG/missing-store-entry.verify.json" "$OUT/missing-store-entry.verify.json"
cp "$NEG/missing-store-entry.log" "$OUT/missing-store-entry.log"

TREE=$NEG/tamper-root
python3 receipts/TRF-41/control-mutations.py tree "$TREE"
printf '\n' >> "$TREE/locks/blood.json"
set +e
python3 scripts/refresh.py verify --root "$TREE" --plan receipts/TRF-41/plan-v0.0.22.json \
    --out .work/tmp/verify-tree-tampered-locks.json > "$NEG/tampered-tree-locks.log" 2>&1
rc=$?
set -e
record tampered-tree-locks "$rc" 1
cat "$NEG/tampered-tree-locks.log" >> "$log"
cp "$TREE/.work/tmp/verify-tree-tampered-locks.json" "$OUT/tampered-tree-locks.verify.json"
cp "$NEG/tampered-tree-locks.log" "$OUT/tampered-tree-locks.log"

cp locks/blood.json "$TREE/locks/blood.json"
python3 receipts/TRF-41/control-mutations.py flip-oracle \
    "$TREE/receipts/TRF-33/promotion/verify-s1.json"
set +e
python3 scripts/refresh.py verify --root "$TREE" --plan receipts/TRF-41/plan-v0.0.22.json \
    --out .work/tmp/verify-tree-tampered-gate.json > "$NEG/tampered-tree-gate.log" 2>&1
rc=$?
set -e
record tampered-tree-gate "$rc" 1
cat "$NEG/tampered-tree-gate.log" >> "$log"
cp "$TREE/.work/tmp/verify-tree-tampered-gate.json" "$OUT/tampered-tree-gate.verify.json"
cp "$NEG/tampered-tree-gate.log" "$OUT/tampered-tree-gate.log"

if [ "$failures" -eq 0 ]; then
    printf 'refresh-controls: OK (10 negative controls rejected)\n' >> "$log"
    printf 'refresh-controls: OK\n'
    exit 0
fi
printf 'refresh-controls: %s unexpected result(s)\n' "$failures" >&2
exit 1
