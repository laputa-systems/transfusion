#!/bin/sh
# TRF-41 repeated warm-build and tamper-control validation (macOS arm64).
set -u
ROOT=$(cd "$(dirname "$0")/../.." && pwd) || exit 1
cd "$ROOT" || exit 1
R=receipts/TRF-41
mkdir -p "$R/runs"
ID=c580e06dc39b6550c04071477f3f0db493c24fd50b55a7bf7194e15fa868c770
ENTRY=$PWD/.work/cache/devbuild/entries/$ID
S=$R/runs/summary.tsv
CTL=$PWD/.work/tmp/trf41-controls
LOG=.work/chain/logs/dev-apps-build.log
VLOG=.work/chain/logs/dev-store-check.log

printf 'run\trc\telapsed_s\txsh_sha256\txsht_sha256\tentry_verify\twritable_files\tstd_copy_writable_packs\thit\tstd_copy\tpost_verify\n' > "$S"

for n in 1 2 3 4 5; do
    log="$R/runs/warm-$n.log"
    t0=$(date +%s)
    XDG_CACHE_HOME=$PWD/.work/cache HOME=$PWD/.work/home TMPDIR=$PWD/.work/tmp \
        BLOOD_COLOR=never sh scripts/bootstrap-chain.sh dev-apps-build > "$log" 2>&1
    rc=$?
    t1=$(date +%s)
    el=$((t1 - t0))
    xsh=$(shasum -a 256 .work/chain/out/xsh | awk '{print $1}')
    xsht=$(shasum -a 256 .work/chain/out/xsht | awk '{print $1}')
    vout=$(sh scripts/bootstrap-chain.sh dev-store-check 2>&1)
    vrc=$?
    verify=FAIL
    [ "$vrc" -eq 0 ] && verify=OK
    wf=$(find "$ENTRY" \( -perm -0200 -o -perm -0020 -o -perm -0002 \) | wc -l | tr -d ' ')
    cw=$(find .work/chain/dev-std-store -name '*.pack' -perm -0200 | wc -l | tr -d ' ')
    hit=no; grep -Eq '^dev-store[[:space:]]+HIT' "$LOG" && hit=yes
    sc=no; grep -Eq '^dev-store[[:space:]]+std-copy' "$LOG" && sc=yes
    pv=no; grep -Eq '^dev-store[[:space:]]+post-build-verify[[:space:]]+OK' "$LOG" && pv=yes
    printf '%d\t%d\t%d\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\n' \
        "$n" "$rc" "$el" "$xsh" "$xsht" "$verify" "$wf" "$cw" "$hit" "$sc" "$pv" >> "$S"
    grep -E 'dev-store|dev-identity|identity-input	devbuild|post-build-verify|total_elapsed' "$LOG" \
        > "$R/runs/warm-$n.chain.log" 2>/dev/null
    # identity-input lines were written to the chain log by the run itself; keep
    # only the short dev-store summary lines plus identity.
    grep -Ev '^identity-input' "$R/runs/warm-$n.chain.log" > "$R/runs/warm-$n.chain.tmp" \
        && mv "$R/runs/warm-$n.chain.tmp" "$R/runs/warm-$n.chain.log"
done

# Sanitize host paths in all run logs.
for f in "$R"/runs/*.log "$R"/*.log; do
    [ -f "$f" ] || continue
    sed "s|$PWD|<WT>|g; s|/Users/[^/]*|<HOME>|g" "$f" > "$f.san" && mv "$f.san" "$f"
done
echo "warm-build validation complete"
