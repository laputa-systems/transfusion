#!/bin/sh
# Run the TRF-39 candidate-mutation negative controls against the recorded reference set.
set -eu
CDPATH=''
root=$(cd -- "$(dirname -- "$0")/../.." && pwd)
candidate=${1:-"$root/.work/chain/out/xsh"}
oracle="$root/scripts/oracle.py"
selection="$root/apps/bxsh/parity/x10cli-selection.tsv"
cases="$root/apps/bxsh/parity/cases"
reference="$root/.work/ref"
record="$root/receipts/TRF-39/reference-set.json"
build="$root/receipts/oracle/build/reference-build.json"
scratch="$root/.work/tmp/x10cli-controls"
TMPDIR="${TMPDIR:-$root/.work/tmp}"
export TMPDIR
mkdir -p -- "$scratch" "$TMPDIR" "$root/receipts/TRF-39/negative-controls"
if [ ! -x "$candidate" ]; then
  printf 'candidate xsh missing: %s\n' "$candidate" >&2
  exit 2
fi
if [ ! -d "$reference" ]; then
  printf 'pinned reference dir missing: %s\n' "$reference" >&2
  exit 2
fi
for mutant in candidate-help-extra candidate-unknown-exit candidate-missing-stderr; do
  dir="$scratch/$mutant"
  rm -rf -- "$dir"
  mkdir -p -- "$dir"
  sed "s|@CANDIDATE@|$candidate|g" "$root/receipts/TRF-39/controls/$mutant.sh" > "$dir/xsh"
  chmod +x "$dir/xsh"
  out="$root/receipts/TRF-39/negative-controls/$mutant.json"
  status=0
  python3 "$oracle" verify \
    --selection "$selection" \
    --cases-root "$cases" \
    --reference-dir "$reference" \
    --candidate-dir "$dir" \
    --reference-record "$record" \
    --build-record "$build" \
    --receipt-dir "$scratch/$mutant/receipts" \
    --scratch "$scratch/$mutant/scratch" \
    --out "$out" \
    --sanitize-receipts > "$scratch/$mutant.stdout" 2>&1 || status=$?
  if [ "$status" -ne 1 ]; then
    printf '%s: expected oracle mismatch exit 1, got %s\n' "$mutant" "$status" >&2
    cat "$scratch/$mutant.stdout" >&2
    exit 1
  fi
  printf '%s: ' "$mutant"
  cat "$scratch/$mutant.stdout"
done
