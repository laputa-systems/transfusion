#!/bin/sh
# TRF-41 tamper controls on a disposable copy of the sealed shared dev store.
set -u
ROOT=$(cd "$(dirname "$0")/../.." && pwd) || exit 1
cd "$ROOT" || exit 1
R=receipts/TRF-41
ID=c580e06dc39b6550c04071477f3f0db493c24fd50b55a7bf7194e15fa868c770
ENTRY=$PWD/.work/cache/devbuild/entries/$ID
CTL=$PWD/.work/tmp/trf41-controls
VLOG=.work/chain/logs/dev-store-check.log

scrub() { chmod -R u+w "$CTL" 2>/dev/null; rm -rf "$CTL"; }
scrub
mkdir -p "$CTL/entries"
cp -Rp "$ENTRY" "$CTL/entries/$ID" || exit 1
PACK=$(find "$CTL/entries/$ID/std-store" -name intern.pack | head -1) || exit 1
[ -n "$PACK" ] || { echo 'no intern.pack in entry' >&2; exit 1; }
cp "$PACK" "$CTL/pack.orig" || exit 1

check() { TRANSFUSION_DEV_STORE="$CTL" sh scripts/bootstrap-chain.sh dev-store-check 2>&1; }
reject_reason() { grep 'dev-store: REJECT' "$VLOG" | tail -n 1; }

{
    echo '## control 1: pristine copy accepted'
    check; echo "rc=$?"
    echo '## control 2: mode tamper (chmod u+w intern.pack) rejected'
    chmod u+w "$PACK"
    check; echo "rc=$?"
    reject_reason
    echo '## control 3: read-only mode restored accepted again'
    chmod u-w "$PACK"
    check; echo "rc=$?"
    echo '## control 4: content tamper (append one byte) rejected'
    chmod u+w "$PACK"
    printf 'x' >> "$PACK"
    chmod u-w "$PACK"
    check; echo "rc=$?"
    reject_reason
    echo '## control 5: content restored accepted again'
    chmod u+w "$PACK"
    cp "$CTL/pack.orig" "$PACK"
    chmod u-w "$PACK"
    check; echo "rc=$?"
    echo '## control 6: symlinked entry rejected'
    mv "$CTL/entries/$ID" "$CTL/entries/$ID.real"
    ln -s "$ID.real" "$CTL/entries/$ID"
    check; echo "rc=$?"
    reject_reason
    echo '## control 7: restored entry accepted again'
    rm "$CTL/entries/$ID"
    mv "$CTL/entries/$ID.real" "$CTL/entries/$ID"
    check; echo "rc=$?"
} > "$R/controls.log" 2>&1
sed -i '' "s|$PWD|<WT>|g; s|/Users/[^/]*|<HOME>|g" "$R/controls.log"
scrub
echo "controls complete"
