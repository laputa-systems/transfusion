#!/bin/sh
# Regression check for T06 review finding F1: the oracle resolves a relative
# --scratch to an absolute path at its entry point, so scratch never lands
# inside the observed staged program tree and verify/self-test stay green.
#
# Runs `oracle.py verify` and `oracle.py self-test` with relative --scratch
# paths against the pinned reference binaries and the canonical candidate
# directory when present (otherwise the reference self-matches). Asserts
# verify pass=true with {"match": 7} and self-test all_expected=true, and
# that receipts staged with --sanitize-receipts contain no host paths.
#
# Usage: sh scripts/oracle-relative-scratch-check.sh [REF_DIR] [CAND_DIR]
set -eu

REPO=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
cd "$REPO"

if [ "$#" -ge 1 ]; then
  REF_DIR=$1
else
  REF_DIR=
  for candidate in \
    .work/oracle/reference/src/target/aarch64-apple-darwin/verification \
    .work/xsh-ref/target/aarch64-apple-darwin/verification; do
    if [ -x "$candidate/xsh" ] && [ -x "$candidate/xsht" ]; then
      REF_DIR=$candidate
      break
    fi
  done
fi
CAND_DIR=${2:-.work/chain/out}
[ -n "$REF_DIR" ] && [ -d "$REF_DIR" ] || { echo "error: reference dir not found: ${REF_DIR:-<none>}" >&2; exit 2; }
[ -d "$CAND_DIR" ] || CAND_DIR=$REF_DIR

OUT_ROOT=${ORACLE_RELSCRATCH_OUT:-.work/oracle-relscratch}
REL_SCRATCH=${ORACLE_RELSCRATCH_SCRATCH:-.work/oracle-relscratch/scratch}
case "$REL_SCRATCH" in
  /*) echo "error: ORACLE_RELSCRATCH_SCRATCH must be relative, got: $REL_SCRATCH" >&2; exit 2 ;;
esac

rm -rf "$OUT_ROOT"
mkdir -p "$OUT_ROOT"

echo "== reference binaries =="
shasum -a 256 "$REF_DIR/xsh" "$REF_DIR/xsht" "$REF_DIR/xsh-test-helper"
echo "== candidate binaries =="
shasum -a 256 "$CAND_DIR/xsh" "$CAND_DIR/xsht"

echo "== verify with relative --scratch ($REL_SCRATCH) =="
python3 scripts/oracle.py verify \
  --reference-dir "$REF_DIR" \
  --candidate-dir "$CAND_DIR" \
  --reference-record apps/bxsh/compat/reference/reference-set.json \
  --build-record receipts/oracle/build/reference-build.json \
  --receipt-dir "$OUT_ROOT" \
  --path-receipts-dir "$OUT_ROOT/path" \
  --scratch "$REL_SCRATCH" \
  --sanitize-receipts \
  --out "$OUT_ROOT/verify.json" | tee "$OUT_ROOT/verify.log"

python3 - "$OUT_ROOT/verify.json" "$OUT_ROOT/cases/reference/s1-test-declaration.json" <<'PY'
import json, sys
verify = json.load(open(sys.argv[1]))
receipt = json.load(open(sys.argv[2]))
assert verify["pass"] is True, verify
assert verify["verdict_counts"] == {"match": 7}, verify["verdict_counts"]
assert verify["problems"] == [], verify["problems"]
assert receipt["runtime"]["run_dir"] == "<run>", receipt["runtime"]["run_dir"]
paths = [entry["path"] for entry in receipt["observation"]["fs"]["entries"]]
assert paths == ["tests", "tests/s1_test_decl.xsh"], paths
print(json.dumps({
    "verify_pass": verify["pass"],
    "verdicts": verify["verdict_counts"],
    "run_dir_placeholder": receipt["runtime"]["run_dir"],
    "fs_entries": paths,
}, sort_keys=True))
PY

echo "== self-test with relative --scratch ($OUT_ROOT/selftest/scratch) =="
python3 scripts/oracle.py self-test \
  --reference-dir "$REF_DIR" \
  --reference-record apps/bxsh/compat/reference/reference-set.json \
  --build-record receipts/oracle/build/reference-build.json \
  --out-dir "$OUT_ROOT/selftest/out" \
  --scratch "$OUT_ROOT/selftest/scratch" \
  --sanitize-receipts | tee "$OUT_ROOT/selftest.log"

python3 - "$OUT_ROOT/selftest/out/self-test-summary.json" <<'PY'
import json, sys
summary = json.load(open(sys.argv[1]))
assert summary["all_expected"] is True, summary
assert summary["positive"]["pass"] is True, summary["positive"]
assert summary["positive"]["verdict_counts"] == {"match": 7}, summary["positive"]
print(json.dumps({"all_expected": summary["all_expected"], "positive": summary["positive"]}, sort_keys=True))
PY

# Receipts only: rendered control wrappers under scratch/bin necessarily embed
# the absolute reference path, and scratch is ignored build output.
for path in "$OUT_ROOT/verify.json" "$OUT_ROOT/verify.log" "$OUT_ROOT/cases" \
            "$OUT_ROOT/path" "$OUT_ROOT/selftest/out" "$OUT_ROOT/selftest.log"; do
  if [ -e "$path" ] && grep -r -q '/Users/' "$path"; then
    echo "error: staged receipts contain absolute host paths: $path" >&2
    exit 1
  fi
done
echo "ok: relative-scratch verify and self-test pass; staged receipts are path-sanitized"
