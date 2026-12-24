#!/bin/sh
# Native macOS arm64 B1 compiler chain and S1 app build, one step per invocation.
# Every step runs from build.xsh through the approved Buildlib launcher:
#
#   sh bootstrap/buildlib-tasks build.xsh run bootstrap/build   # seed -> stage1 -> gate -> stage2 -> stage3 -> stage4
#   sh bootstrap/buildlib-tasks build.xsh run apps/build        # bxsh.main -> xsh, bxsht.main -> xsht
#
# usage: scripts/bootstrap-chain.sh STEP
#
# Scope: macOS arm64 (aarch64-apple-darwin) only. No Linux/musl/ELF claim.
# Inputs are the pinned pristine upstream/blood snapshot, the locked macOS arm64 seed
# archive already cached under .work/cache/seed (acquire explicitly with the
# bootstrap/acquire task; this script never touches the network) and the locked
# toolchain. Everything generated stays under the ignored per-worktree store
# .work/chain: staged workspace, per-step --db stores, sealed std stores, isolated
# HOME/TMPDIR/XDG_CACHE_HOME/BLOOD_OBJ_CACHE and step logs. A clean checkout plus an
# empty .work/chain reproduces the chain from the seed.
set -eu
LC_ALL=C
export LC_ALL

die() { printf 'chain: %s\n' "$*" >&2; exit 1; }
say() { printf 'chain: %s\n' "$*"; }

root=$(CDPATH='' cd -- "$(dirname -- "$0")/.." && pwd)
chain=${TRANSFUSION_CHAIN:-$root/.work/chain}
cache=${TRANSFUSION_CACHE:-$root/.work/cache}
tmp=${TRANSFUSION_TMP:-$root/.work/tmp}
seed_archive_expected_size=121604720
seed_archive_expected_sha256=7cbb55dae59d7224e2d1fb1c6a204a4d360105c258f7a8a0e463637ced922128

step=${1:-}
[ -n "$step" ] || die 'usage: scripts/bootstrap-chain.sh STEP'

method=$(uname -s 2>/dev/null || true)
machine=$(uname -m 2>/dev/null || true)
[ "$method" = Darwin ] && [ "$machine" = arm64 ] ||
    die "this chain is qualified for macOS arm64 only; host is $method/$machine"

log_dir=$chain/logs
mkdir -p "$chain/home" "$chain/obj-cache" "$log_dir" "$tmp"
log=$log_dir/$step.log
: > "$log"

# Isolated environment for every compiler, gate and app invocation in this chain.
HOME=$chain/home
TMPDIR=$tmp
XDG_CACHE_HOME=$cache
BLOOD_COLOR=never
BLOOD_OBJ_CACHE=$chain/obj-cache
export HOME TMPDIR XDG_CACHE_HOME BLOOD_COLOR BLOOD_OBJ_CACHE
unset BLOOD_QUERY_V2 B2_QUERY_V2 BLOOD_STD_STORE BLOOD_DB BLOOD_CC BLOOD_COMPTIME_NATIVE \
      BLOOD_COMPTIME_DIFF BLOOD_QUERY_PROFILE BLOOD_LIBLLVM_TRACE BLOOD_NO_VERDICT_CACHE \
      BLOOD_MAX_STAGE2_RSS_GIB BLOOD_VERIFY 2>/dev/null || true

sha256_file() {
    if command -v shasum >/dev/null 2>&1; then
        shasum -a 256 -- "$1" | awk '{print $1}'
    else
        sha256sum -- "$1" | awk '{print $1}'
    fi
}

# run_logged LOG CWD CMD...: run one command from CWD with stdout/stderr captured into LOG
# (and echoed), recording the exact argv, exit status and elapsed wall seconds. The raw
# streams of the last command stay in LOG.out and LOG.err for JSON assertions.
run_logged() {
    logfile=$1
    cwd=$2
    shift 2
    started=$(date +%s)
    rc=0
    ( cd "$cwd" && "$@" ) >"$logfile.out" 2>"$logfile.err" || rc=$?
    elapsed=$(( $(date +%s) - started ))
    {
        printf '$ (cd %s && %s)\n' "$cwd" "$*"
        cat "$logfile.out"
        if [ -s "$logfile.err" ]; then
            printf -- '--- stderr ---\n'
            cat "$logfile.err"
        fi
        printf 'rc=%s elapsed=%ss\n' "$rc" "$elapsed"
    } >> "$logfile"
    cat "$logfile.out"
    if [ -s "$logfile.err" ]; then cat "$logfile.err" >&2; fi
    say "$step: rc=$rc elapsed=${elapsed}s: $*"
    return "$rc"
}

# note LOG: record a command's output (hashes, file, otool, versions) in LOG.
note() {
    logfile=$1
    shift
    out=$("$@" 2>&1) || { printf '%s\n' "$out" >> "$logfile"; die "note failed: $*"; }
    printf '$ %s\n' "$*" >> "$logfile"
    printf '%s\n' "$out" >> "$logfile"
}

artifacts() {
    logfile=$1
    shift
    note "$logfile" shasum -a 256 "$@"
    note "$logfile" file "$@"
    note "$logfile" otool -L "$@"
}

seed_archive() {
    lock=$root/locks/blood.json
    [ -f "$lock" ] && [ ! -L "$lock" ] || die "missing lock: $lock"
    field() {
        sed -n "s/^[[:space:]]*\"$1\"[[:space:]]*:[[:space:]]*\"\([^\"]*\)\".*$/\1/p" "$lock" | head -n 1
    }
    name=$(field archive_name)
    size=$(sed -n 's/^[[:space:]]*"archive_size"[[:space:]]*:[[:space:]]*\([0-9][0-9]*\).*$/\1/p' "$lock" | head -n 1)
    sha=$(field archive_sha256)
    [ -n "$name" ] && [ -n "$size" ] && [ -n "$sha" ] || die "locks/blood.json lacks seed archive fields"
    [ "$size" = "$seed_archive_expected_size" ] || die "unexpected locked seed size $size"
    [ "$sha" = "$seed_archive_expected_sha256" ] || die "unexpected locked seed SHA-256 $sha"
    archive=$cache/seed/$name
}

seed_binary() {
    seed=$chain/seed-root/blood
    [ -x "$seed" ] || die "seed compiler missing at $seed (run the seed-extract step first)"
}

ws_dir() {
    [ -d "$chain/ws" ] && [ -f "$chain/ws/workspace.blood" ] ||
        die "staged workspace missing at $chain/ws (run the closure-ws step first)"
}

case "$step" in
    seed-extract)
        # Verify the locked seed archive already in the isolated cache and extract it.
        # No network: acquisition is the separate bootstrap/acquire task.
        seed_archive
        [ -f "$archive" ] && [ ! -L "$archive" ] ||
            die "seed archive is not cached at $archive; run sh bootstrap/buildlib-tasks build.xsh run bootstrap/acquire"
        bytes=$(wc -c < "$archive" | tr -d ' ')
        [ "$bytes" = "$size" ] || die "cached seed size $bytes != locked $size: $archive"
        digest=$(sha256_file "$archive")
        [ "$digest" = "$sha" ] || die "cached seed sha256 $digest != locked $sha: $archive"
        say "seed archive $archive ($bytes bytes, sha256 $digest) matches locks/blood.json"
        rm -rf -- "$chain/seed-root"
        mkdir -p -- "$chain/seed-root"
        run_logged "$log" "$root" tar -xzf "$archive" -C "$chain/seed-root"
        seed_binary
        run_logged "$log" "$root" "$seed" --version
        note "$log" shasum -a 256 "$seed"
        ;;
    closure-ws)
        # Stage the exact bootstrap compiler closure (std, compiler, pkg/{binfmt,core,diff,verify})
        # from the pristine snapshot with upstream's own staging tool.
        [ -f "$root/upstream/blood/package.blood" ] ||
            die "missing pristine snapshot at $root/upstream/blood"
        run_logged "$log" "$root" sh "$root/upstream/blood/tools/stage-bootstrap-ws.sh" \
            "$chain/ws" "$root/upstream/blood"
        note "$log" cat "$chain/ws/workspace.blood"
        note "$log" shasum -a 256 "$root/upstream/blood/tools/stage-bootstrap-ws.sh"
        ;;
    load)
        ws_dir
        seed_binary
        run_logged "$log" "$root" "$seed" --version
        rm -rf -- "$chain/db-seed"
        run_logged "$log" "$chain/ws" "$seed" --db "$chain/db-seed" load .
        ;;
    stage1-build)
        ws_dir
        seed_binary
        rm -f -- "$chain/stage1"
        run_logged "$log" "$chain/ws" "$seed" --db "$chain/db-seed" \
            build --dev --target aarch64-apple-darwin blood.drive.main -o "$chain/stage1"
        [ -x "$chain/stage1" ] || die "stage1 compiler missing at $chain/stage1"
        run_logged "$log" "$root" "$chain/stage1" --version
        artifacts "$log" "$chain/stage1"
        ;;
    stage1-check)
        ws_dir
        [ -x "$chain/stage1" ] || die "stage1 compiler missing at $chain/stage1"
        rm -rf -- "$chain/db-stage1"
        run_logged "$log" "$chain/ws" "$chain/stage1" --db "$chain/db-stage1" check .
        ;;
    stage1-std-store)
        ws_dir
        [ -x "$chain/stage1" ] || die "stage1 compiler missing at $chain/stage1"
        # The compiler refuses to seal into a non-empty store; clean it so the step reruns.
        rm -rf -- "$chain/std-store-stage1"
        run_logged "$log" "$chain/ws" "$chain/stage1" build --std-store "$chain/std-store-stage1"
        [ -f "$chain/std-store-stage1/sysroot.k2" ] || die "stage1 std-store has no sysroot.k2"
        note "$log" shasum -a 256 "$chain/std-store-stage1/sysroot.k2"
        ;;
    stage2-gate)
        ws_dir
        [ -x "$chain/stage1" ] || die "stage1 compiler missing at $chain/stage1"
        # Upstream's Stage-2 gate: stage1 builds stage2 on the default K2 route, stage2
        # seals its own K2 sysroot from this workspace's std/, builds and runs a fresh app
        # that exits 37, runs one passing and one failing test, refuses an empty selection,
        # proves a refused edit leaves the accepted head unchanged, and rebuilds the app.
        # The gate unsets BLOOD_QUERY_V2 itself, so a pass proves K2 is the sole default.
        rm -rf -- "$chain/k2"
        run_logged "$log" "$chain/ws" sh "$root/upstream/blood/tools/k2-stage2.sh" \
            "$chain/stage1" "$chain/k2"
        [ -x "$chain/k2/blood-stage2" ] || die "stage2 compiler missing at $chain/k2/blood-stage2"
        [ -f "$chain/k2/std-store/sysroot.k2" ] || die "gate std-store has no sysroot.k2"
        run_logged "$log" "$root" "$chain/k2/blood-stage2" --version
        artifacts "$log" "$chain/k2/blood-stage2"
        ;;
    stage2-check)
        ws_dir
        [ -x "$chain/k2/blood-stage2" ] || die "stage2 compiler missing at $chain/k2/blood-stage2"
        rm -rf -- "$chain/db-stage2-check"
        run_logged "$log" "$chain/ws" "$chain/k2/blood-stage2" --db "$chain/db-stage2-check" check .
        ;;
    stage2-check-fresh)
        ws_dir
        [ -x "$chain/k2/blood-stage2" ] || die "stage2 compiler missing at $chain/k2/blood-stage2"
        [ -f "$chain/k2/std-store/sysroot.k2" ] || die "gate std-store has no sysroot.k2"
        rm -rf -- "$chain/db-stage2-check2"
        run_logged "$log" "$chain/ws" env BLOOD_STD_STORE="$chain/k2/std-store" BLOOD_OBJ_CACHE=0 \
            "$chain/k2/blood-stage2" --db "$chain/db-stage2-check2" check .
        ;;
    stage3-build)
        ws_dir
        [ -x "$chain/k2/blood-stage2" ] || die "stage2 compiler missing at $chain/k2/blood-stage2"
        rm -f -- "$chain/stage3"
        rm -rf -- "$chain/db-stage3"
        run_logged "$log" "$chain/ws" "$chain/k2/blood-stage2" --db "$chain/db-stage3" \
            --json build blood.drive.main -o "$chain/stage3"
        jq -e '.ok == true and .route == "query-v2"' "$log.out" >/dev/null ||
            die "stage3 build JSON is not an ok query-v2 receipt"
        [ -x "$chain/stage3" ] || die "stage3 compiler missing at $chain/stage3"
        run_logged "$log" "$root" "$chain/stage3" --version
        artifacts "$log" "$chain/stage3"
        ;;
    stage3-std-store)
        ws_dir
        [ -x "$chain/stage3" ] || die "stage3 compiler missing at $chain/stage3"
        rm -rf -- "$chain/std-store-stage3" "$chain/db-stage3-stdstore"
        run_logged "$log" "$chain/ws" env BLOOD_DB="$chain/db-stage3-stdstore" \
            "$chain/stage3" build --std-store "$chain/std-store-stage3"
        [ -f "$chain/std-store-stage3/sysroot.k2" ] || die "stage3 std-store has no sysroot.k2"
        note "$log" shasum -a 256 "$chain/std-store-stage3/sysroot.k2"
        ;;
    stage4-build)
        ws_dir
        [ -x "$chain/stage3" ] || die "stage3 compiler missing at $chain/stage3"
        rm -f -- "$chain/stage4"
        rm -rf -- "$chain/db-stage4"
        run_logged "$log" "$chain/ws" "$chain/stage3" --db "$chain/db-stage4" \
            --json build blood.drive.main -o "$chain/stage4"
        jq -e '.ok == true and .route == "query-v2"' "$log.out" >/dev/null ||
            die "stage4 build JSON is not an ok query-v2 receipt"
        [ -x "$chain/stage4" ] || die "stage4 compiler missing at $chain/stage4"
        run_logged "$log" "$root" "$chain/stage4" --version
        artifacts "$log" "$chain/stage4"
        ;;
    reproduce)
        # Compare the four compiler generations honestly: raw, Buildlib-normalized and
        # content digests plus a byte-level diff. stage3 and stage4 are the same source
        # built by the same content-identical compiler code under equal-length output
        # names; their content bytes must match. stage2 (`k2/blood-stage2`) is reported,
        # not required to match, because its signature identifier is a different name.
        for compiler in "$chain/stage1" "$chain/k2/blood-stage2" "$chain/stage3" "$chain/stage4"; do
            [ -x "$compiler" ] || die "compiler missing at $compiler (run the earlier chain steps)"
        done
        note "$log" python3 "$root/scripts/macho-content.py" "$chain/stage1"
        note "$log" python3 "$root/scripts/macho-content.py" "$chain/k2/blood-stage2"
        note "$log" python3 "$root/scripts/macho-content.py" "$chain/stage3" "$chain/stage4"
        note "$log" python3 "$root/scripts/macho-content.py" "$chain/k2/blood-stage2" "$chain/stage3"
        note "$log" shasum -a 256 "$chain/stage1" "$chain/k2/blood-stage2" "$chain/stage3" "$chain/stage4"
        run_logged "$log" "$root" python3 "$root/scripts/macho-content.py" \
            --require-identical "$chain/stage3" "$chain/stage4"
        note "$log" sh "$root/scripts/bootstrap-macho.sh" \
            "$chain/stage1" "$chain/k2/blood-stage2" "$chain/stage3" "$chain/stage4"
        ;;
    apps-build)
        # Build the S1 apps from a fresh apps workspace with the stage4 native compiler and
        # the sealed stage3 std-store, exactly like an out-of-tree consumer mounts its store.
        [ -x "$chain/stage4" ] || die "stage4 compiler missing at $chain/stage4"
        [ -f "$chain/std-store-stage3/sysroot.k2" ] || die "stage3 std-store has no sysroot.k2"
        rm -rf -- "$chain/apps-ws" "$chain/out" "$chain/db-apps"
        mkdir -p -- "$chain/apps-ws" "$chain/out"
        cp -R "$root/apps/bxsh" "$chain/apps-ws/bxsh"
        cp -R "$root/apps/bxsht" "$chain/apps-ws/bxsht"
        printf 'Workspace { members: ["bxsh", "bxsht"] }\n' > "$chain/apps-ws/workspace.blood"
        note "$log" shasum -a 256 "$root/apps/bxsh/package.blood" "$root/apps/bxsht/package.blood"
        run_logged "$log" "$chain/apps-ws" env BLOOD_STD_STORE="$chain/std-store-stage3" BLOOD_OBJ_CACHE=0 \
            "$chain/stage4" --db "$chain/db-apps" --json build bxsh.main -o "$chain/out/xsh"
        jq -e '.ok == true and .route == "query-v2"' "$log.out" >/dev/null ||
            die "xsh build JSON is not an ok query-v2 receipt"
        run_logged "$log" "$chain/apps-ws" env BLOOD_STD_STORE="$chain/std-store-stage3" BLOOD_OBJ_CACHE=0 \
            "$chain/stage4" --db "$chain/db-apps" --json build bxsht.main -o "$chain/out/xsht"
        jq -e '.ok == true and .route == "query-v2"' "$log.out" >/dev/null ||
            die "xsht build JSON is not an ok query-v2 receipt"
        [ -x "$chain/out/xsh" ] || die "app binary missing at $chain/out/xsh"
        [ -x "$chain/out/xsht" ] || die "app binary missing at $chain/out/xsht"
        artifacts "$log" "$chain/out/xsh" "$chain/out/xsht"
        note "$log" python3 "$root/scripts/macho-content.py" "$chain/out/xsh" "$chain/out/xsht"
        note "$log" sh "$root/scripts/bootstrap-macho.sh" "$chain/out/xsh" "$chain/out/xsht"
        ;;
    *)
        die "unknown step: $step"
        ;;
esac

say "$step: ok (log $log)"
