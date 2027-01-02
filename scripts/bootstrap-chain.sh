#!/bin/sh
# Native B1 compiler chain and S1 app build, one step per invocation.
# Every step runs from build.xsh through the approved Buildlib launcher:
#
#   sh bootstrap/buildlib-tasks build.xsh run bootstrap/build   # full chain qualification (never reads dev store)
#   sh bootstrap/buildlib-tasks build.xsh run apps/build        # verified dev store fast path -> xsh/xsht
#   sh bootstrap/buildlib-tasks build.xsh run apps/dev-store    # verify the dev store entry only
#
# usage: scripts/bootstrap-chain.sh STEP
#
# Hosts: macOS arm64 (this file's constants) and Linux x86-64 (scripts/bootstrap-linux.sh
# overrides them: static musl apps, its own seed lock and digests).
# Inputs are the pinned pristine upstream/blood snapshot, the locked seed
# archive already cached under .work/cache/seed (acquire explicitly with the
# bootstrap/acquire task; this script never touches the network) and the locked
# toolchain. Everything generated stays under the ignored per-worktree store
# .work/chain: staged workspace, per-step --db stores, sealed std stores, isolated
# HOME/TMPDIR/XDG_CACHE_HOME/BLOOD_OBJ_CACHE and step logs. A clean checkout plus an
# empty .work/chain reproduces the chain from the seed.
#
# TRF-38 dev fast path: dev-apps-build verifies a content-addressed entry under the
# shared (default: common checkout .work/cache/devbuild, override TRANSFUSION_DEV_STORE)
# store before every use. On a missing/invalid identity key it runs the full chain in
# .work/chain, verifies the chain artifacts against the pinned T06 digests, seals the
# immutable entry (read-only mode bits) and builds the apps from the sealed store.
# `bootstrap/build` (chain-reproduce and the chain-* steps) never computes the dev
# identity or reads the dev store.
set -eu
LC_ALL=C
export LC_ALL

die() { printf 'chain: %s\n' "$*" >&2; exit 1; }
say() { printf 'chain: %s\n' "$*"; }

root=$(CDPATH='' cd -- "$(dirname -- "$0")/.." && pwd)
chain=${TRANSFUSION_CHAIN:-$root/.work/chain}
cache=${TRANSFUSION_CACHE:-$root/.work/cache}
tmp=${TRANSFUSION_TMP:-$root/.work/tmp}
seed_archive_expected_size=131539117
seed_archive_expected_sha256=f9d08c66232ecf20ac9b57653e9556fd1f21e956e72cae2ba7cf829e303e7e86

step=${1:-}
[ -n "$step" ] || die 'usage: scripts/bootstrap-chain.sh STEP'

method=$(uname -s 2>/dev/null || true)
machine=$(uname -m 2>/dev/null || true)
case "$method/$machine" in
    Darwin/arm64 | Linux/x86_64) ;;
    *) die "this chain supports macOS arm64 and Linux x86-64; host is $method/$machine" ;;
esac
seed_lock=$root/locks/blood.json
chain_target=aarch64-apple-darwin
apps_target=
dev_identity_extra=

log_dir=$chain/logs
mkdir -p "$chain/home" "$chain/obj-cache" "$log_dir" "$tmp"
log=$log_dir/$step.log
: > "$log"

# Isolated environment for every compiler, gate and app invocation in this chain.
HOME=$chain/home
TMPDIR=$tmp
XDG_CACHE_HOME=$cache
BLOOD_COLOR=never
unset BLOOD_OBJ_CACHE BLOOD_CACHE_DIR BLOOD_PKG_CACHE 2>/dev/null || true
export HOME TMPDIR XDG_CACHE_HOME BLOOD_COLOR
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

sha256_stream() {
    if command -v shasum >/dev/null 2>&1; then
        shasum -a 256 | awk '{print $1}'
    else
        sha256sum | awk '{print $1}'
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

# Host-specific binary reports; scripts/bootstrap-linux.sh replaces them with ELF checks.
content_report() {
    note "$log" python3 "$root/scripts/macho-content.py" "$@"
}

content_identical() {
    run_logged "$log" "$root" python3 "$root/scripts/macho-content.py" --require-identical "$1" "$2"
}

apps_report() {
    content_report "$@"
    note "$log" sh "$root/scripts/bootstrap-macho.sh" "$@"
}

# --- TRF-38 verified dev-build store (macOS arm64 only) ----------------------------
# Pinned expected chain artifacts (receipts/T06/README.md). The identity digest and
# every stored entry are verified against these constants; a store entry is never
# trusted on its own manifest alone.
dev_schema=1
dev_expected_stage3_bytes=42413235
dev_expected_stage3_sha256=fe5982bc5272d3e2f65a496e9677c5817a702a9be93d039547d4f4ddd4ad0265
dev_expected_stage4_bytes=42413235
dev_expected_stage4_sha256=6365c1ba238c97523b6dfafd014602439161fc0edbdba9f43ab0add4996a54a1
dev_expected_std_manifest_sha256=a411e01ee9dc83774e4fd73c9a9e92e5410f5c863356a91debf1a7295baec420
dev_expected_std_sysroot_bytes=9728
dev_expected_std_sysroot_sha256=3fcb23c1e6f0f788d10136eb2629980a207c3173fb34988e297663a0148e24fe
dev_lock_dir=
dev_stage_dir=
dev_identity_file=
dev_identity_hash=

dev_store_dir() {
    if [ -n "${TRANSFUSION_DEV_STORE:-}" ]; then
        case "$TRANSFUSION_DEV_STORE" in
            /*) printf '%s\n' "$TRANSFUSION_DEV_STORE" ;;
            *) die "TRANSFUSION_DEV_STORE must be an absolute path: $TRANSFUSION_DEV_STORE" ;;
        esac
        return
    fi
    common=$(git -C "$root" rev-parse --git-common-dir 2>/dev/null || true)
    if [ -n "$common" ]; then
        case "$common" in
            /*) ;;
            *) common=$root/$common ;;
        esac
        common_root=$(CDPATH='' cd -- "$(dirname -- "$common")" 2>/dev/null && pwd) || common_root=
        if [ -n "$common_root" ]; then
            printf '%s\n' "$common_root/.work/cache/devbuild"
            return
        fi
    fi
    printf '%s\n' "$cache/devbuild"
}

# Actual working-tree snapshot digest of upstream/blood: every file's SHA-256 in
# sorted path order plus the executable-bit file list.
dev_source_tree_digest() {
    ( cd "$root/upstream/blood" &&
      {
          find . -type f -exec shasum -a 256 -- {} + | LC_ALL=C sort -k 2
          printf '%s\n' '--executable--'
          find . -type f \( -perm -0100 -o -perm -0010 -o -perm -0001 \) -print | LC_ALL=C sort
      } | sha256_stream )
}

# Selected host SDK directory: SDKROOT when set, otherwise the SDK /usr/bin/clang
# itself selects by default. xcrun follows xcode-select, which can name a
# different installed Xcode SDK than the one clang links with.
dev_host_sdk_path() {
    if [ -n "${SDKROOT:-}" ]; then
        [ -d "$SDKROOT" ] || die "host_sdk: SDKROOT is not a directory: $SDKROOT"
        printf '%s\n' "$SDKROOT"
    else
        dev_sdk_default=$(/usr/bin/clang -### -c -x c /dev/null 2>&1 |
            sed -n 's/.*"-isysroot" "\([^"]*\)".*/\1/p' | head -n 1 || true)
        [ -n "$dev_sdk_default" ] ||
            die 'host_sdk: cannot resolve the default SDK from /usr/bin/clang'
        printf '%s\n' "$dev_sdk_default"
    fi
}

# Compute dev_sdk_value for the selected host SDK identity line.
dev_host_sdk_compute() {
    dev_sdk_root=$(dev_host_sdk_path) || exit 1
    [ -d "$dev_sdk_root" ] || die "host_sdk: SDK path is not a directory: $dev_sdk_root"
    dev_sdk_path=$(cd "$dev_sdk_root" && pwd -P) ||
        die "host_sdk: cannot resolve SDK path: $dev_sdk_root"
    dev_sdk_plist=$dev_sdk_path/SDKSettings.plist
    [ -f "$dev_sdk_plist" ] || die "host_sdk: missing SDKSettings.plist under $dev_sdk_path"
    [ -d "$dev_sdk_path/usr/lib" ] || die "host_sdk: missing usr/lib under $dev_sdk_path"
    dev_sdk_settings=$(python3 -c '
import json, plistlib, sys
try:
    with open(sys.argv[1], "rb") as handle:
        settings = plistlib.load(handle)
except Exception as error:
    sys.stderr.write("host_sdk: cannot read %s: %s\n" % (sys.argv[1], error))
    sys.exit(1)
version = settings.get("Version")
build = settings.get("ProductBuildVersion")
if not isinstance(version, str) or not version:
    sys.stderr.write("host_sdk: SDKSettings.plist lacks Version\n")
    sys.exit(1)
if build is None:
    build = version
elif not isinstance(build, str) or not build:
    sys.stderr.write("host_sdk: SDKSettings.plist has invalid ProductBuildVersion\n")
    sys.exit(1)
print(json.dumps({"version": version, "build": build}))
' "$dev_sdk_plist") || die "host_sdk: cannot read $dev_sdk_plist"
    dev_sdk_version=$(printf '%s' "$dev_sdk_settings" |
        python3 -c 'import json, sys; print(json.load(sys.stdin)["version"])') ||
        die "host_sdk: cannot parse SDK settings JSON: $dev_sdk_plist"
    dev_sdk_build=$(printf '%s' "$dev_sdk_settings" |
        python3 -c 'import json, sys; print(json.load(sys.stdin)["build"])') ||
        die "host_sdk: cannot parse SDK settings JSON: $dev_sdk_plist"
    dev_sdk_tbd_manifest=$( ( cd "$dev_sdk_path" || exit 1
        find usr/lib -name '*.tbd' -type f -exec shasum -a 256 -- {} + | LC_ALL=C sort -k 2 ) ) ||
        die "host_sdk: cannot hash *.tbd files under $dev_sdk_path/usr/lib"
    [ -n "$dev_sdk_tbd_manifest" ] || die "host_sdk: no *.tbd files under $dev_sdk_path/usr/lib"
    dev_sdk_tbd_count=$(printf '%s\n' "$dev_sdk_tbd_manifest" | wc -l | tr -d ' ')
    dev_sdk_tbd_sha=$(printf '%s\n' "$dev_sdk_tbd_manifest" | sha256_stream)
    dev_sdk_plist_sha=$(sha256_file "$dev_sdk_plist")
    dev_sdk_value="version=$dev_sdk_version;build=$dev_sdk_build;plist=$dev_sdk_plist_sha;tbd=$dev_sdk_tbd_count:$dev_sdk_tbd_sha;path=$dev_sdk_path"
    case "$dev_sdk_value" in
        *"$(printf '\t')"*)
            die 'host_sdk: unexpected tab in SDK identity' ;;
    esac
    [ "$(printf '%s\n' "$dev_sdk_value" | wc -l | tr -d ' ')" = 1 ] ||
        die 'host_sdk: unexpected newline in SDK identity'
}

# Compute the identity breakdown into $log_dir/dev-identity.tsv and its SHA-256.
dev_identity_compute() {
    dev_identity_file=$log_dir/dev-identity.tsv
    if [ -d "$root/upstream/blood" ] && [ ! -L "$root/upstream/blood" ]; then
        dev_source_digest=$(dev_source_tree_digest)
    else
        dev_source_digest=absent
    fi
    dev_probe_sha=absent
    if [ -n "${TRANSFUSION_DEV_IDENTITY_PROBE:-}" ]; then
        dev_probe_sha=$(printf '%s' "$TRANSFUSION_DEV_IDENTITY_PROBE" | sha256_stream)
    fi
    dev_host_value=$(uname -s)/$(uname -m)
    dev_cc_value=$(/usr/bin/clang --version 2>/dev/null | head -n 1 || true)
    dev_host_sdk_compute
    {
        printf 'devbuild-identity-schema\t%s\n' "$dev_schema"
        printf 'host\t%s\n' "$dev_host_value"
        printf 'host_cc\t%s\n' "$dev_cc_value"
        printf 'host_sdk\t%s\n' "$dev_sdk_value"
        printf 'input\tupstream/blood-tree\t%s\n' "$dev_source_digest"
        for dev_rel in \
            provenance/blood-source.sha256 \
            provenance/blood-source.manifest.tsv \
            provenance/blood-source.executable.txt \
            locks/blood.json \
            locks/toolchain.json \
            bootstrap/buildlib-tasks \
            bootstrap/buildlib-tasks.lock \
            build.xsh \
            scripts/bootstrap-chain.sh \
            scripts/acquire-seed.sh \
            scripts/macho-content.py \
            scripts/bootstrap-macho.sh \
            $dev_identity_extra; do
            dev_file=$root/$dev_rel
            if [ -f "$dev_file" ] && [ ! -L "$dev_file" ]; then
                printf 'input\t%s\t%s\n' "$dev_rel" "$(sha256_file "$dev_file")"
            else
                printf 'input\t%s\tabsent\n' "$dev_rel"
            fi
        done
        printf 'expected\tstage3_bytes\t%s\n' "$dev_expected_stage3_bytes"
        printf 'expected\tstage3_sha256\t%s\n' "$dev_expected_stage3_sha256"
        printf 'expected\tstage4_bytes\t%s\n' "$dev_expected_stage4_bytes"
        printf 'expected\tstage4_sha256\t%s\n' "$dev_expected_stage4_sha256"
        printf 'expected\tstd_store_manifest_sha256\t%s\n' "$dev_expected_std_manifest_sha256"
        printf 'expected\tstd_store_sysroot_k2_bytes\t%s\n' "$dev_expected_std_sysroot_bytes"
        printf 'expected\tstd_store_sysroot_k2_sha256\t%s\n' "$dev_expected_std_sysroot_sha256"
        printf 'probe\ttransfusion-dev-identity-probe\t%s\n' "$dev_probe_sha"
    } > "$dev_identity_file"
    dev_identity_hash=$(sha256_file "$dev_identity_file")
}

# Canonical tree manifest digest: sorted relative paths, directories as `d`, regular
# files as `f<TAB>bytes<TAB>sha256<TAB>path`. Symlinks and special entries are refused.
dev_tree_manifest_digest() {
    dev_tree_dir=$1
    if [ ! -d "$dev_tree_dir" ] || [ -L "$dev_tree_dir" ]; then
        return 1
    fi
    dev_tree_odd=$(find "$dev_tree_dir" \( -type l -o \( ! -type d -a ! -type f \) \) -print 2>/dev/null | head -n 1)
    if [ -n "$dev_tree_odd" ]; then
        return 1
    fi
    dev_manifest_tmp=$tmp/dev-tree-manifest.$$
    rm -f -- "$dev_manifest_tmp"
    (
        cd "$dev_tree_dir" || exit 1
        find . -mindepth 1 -print | LC_ALL=C sort | while IFS= read -r p; do
            r=${p#./}
            if [ -d "$p" ] && [ ! -L "$p" ]; then
                printf 'd\t%s\n' "$r"
            elif [ -f "$p" ] && [ ! -L "$p" ]; then
                sz=$(wc -c < "$p" | tr -d ' ')
                sh=$(sha256_file "$p")
                printf 'f\t%s\t%s\t%s\n' "$sz" "$sh" "$r"
            fi
        done
    ) > "$dev_manifest_tmp" || { rm -f -- "$dev_manifest_tmp"; return 1; }
    dev_manifest_digest=$(sha256_file "$dev_manifest_tmp")
    rm -f -- "$dev_manifest_tmp"
    printf '%s\n' "$dev_manifest_digest"
}

dev_entry_manifest_text() {
    printf 'devbuild-store-schema\t%s\n' "$dev_schema"
    printf 'identity\t%s\n' "$1"
    printf 'stage3_bytes\t%s\n' "$dev_expected_stage3_bytes"
    printf 'stage3_sha256\t%s\n' "$dev_expected_stage3_sha256"
    printf 'stage4_bytes\t%s\n' "$dev_expected_stage4_bytes"
    printf 'stage4_sha256\t%s\n' "$dev_expected_stage4_sha256"
    printf 'std_store_manifest_sha256\t%s\n' "$dev_expected_std_manifest_sha256"
    printf 'std_store_sysroot_k2_bytes\t%s\n' "$dev_expected_std_sysroot_bytes"
    printf 'std_store_sysroot_k2_sha256\t%s\n' "$dev_expected_std_sysroot_sha256"
}

dev_reject() {
    printf 'dev-store: REJECT identity=%s entry=%s: %s\n' "$dev_verify_id" "$dev_verify_entry_path" "$*" >> "$log"
}

dev_check_stored_file() { # path bytes sha label
    dev_cf_path=$1
    dev_cf_bytes=$2
    dev_cf_sha=$3
    dev_cf_label=$4
    if [ ! -f "$dev_cf_path" ] || [ -L "$dev_cf_path" ]; then
        dev_reject "$dev_cf_label is missing or a symlink"
        return 1
    fi
    dev_cf_actual_bytes=$(wc -c < "$dev_cf_path" | tr -d ' ')
    if [ "$dev_cf_actual_bytes" != "$dev_cf_bytes" ]; then
        dev_reject "$dev_cf_label bytes $dev_cf_actual_bytes != expected $dev_cf_bytes"
        return 1
    fi
    dev_cf_actual_sha=$(sha256_file "$dev_cf_path")
    if [ "$dev_cf_actual_sha" != "$dev_cf_sha" ]; then
        dev_reject "$dev_cf_label sha256 $dev_cf_actual_sha != expected $dev_cf_sha"
        return 1
    fi
    return 0
}

dev_verify_entry() { # entry id
    dev_verify_entry_path=$1
    dev_verify_id=$2
    if [ ! -d "$dev_verify_entry_path" ] || [ -L "$dev_verify_entry_path" ]; then
        dev_reject 'entry directory is missing or a symlink'
        return 1
    fi
    dev_top=$(cd "$dev_verify_entry_path" || exit 1; for dev_child in * .[!.]* ..?*; do
        [ -e "$dev_child" ] || [ -L "$dev_child" ] || continue
        printf '%s\n' "$dev_child"
    done | LC_ALL=C sort | tr '\n' ' ')
    if [ "$dev_top" != 'manifest.tsv stage4 std-store ' ]; then
        dev_reject "unexpected top-level entries: $dev_top"
        return 1
    fi
    if [ ! -x "$dev_verify_entry_path/stage4" ]; then
        dev_reject 'stage4 is not executable'
        return 1
    fi
    dev_check_stored_file "$dev_verify_entry_path/stage4" "$dev_expected_stage4_bytes" "$dev_expected_stage4_sha256" stage4 || return 1
    if [ ! -d "$dev_verify_entry_path/std-store" ] || [ -L "$dev_verify_entry_path/std-store" ]; then
        dev_reject 'std-store directory is missing or a symlink'
        return 1
    fi
    dev_check_stored_file "$dev_verify_entry_path/std-store/sysroot.k2" "$dev_expected_std_sysroot_bytes" "$dev_expected_std_sysroot_sha256" std-store/sysroot.k2 || return 1
    dev_std_manifest=$(dev_tree_manifest_digest "$dev_verify_entry_path/std-store") || {
        dev_reject 'std-store contains symlinks or unsupported entries'
        return 1
    }
    if [ "$dev_std_manifest" != "$dev_expected_std_manifest_sha256" ]; then
        dev_reject "std-store manifest sha256 $dev_std_manifest != expected $dev_expected_std_manifest_sha256"
        return 1
    fi
    if [ ! -f "$dev_verify_entry_path/manifest.tsv" ] || [ -L "$dev_verify_entry_path/manifest.tsv" ]; then
        dev_reject 'manifest.tsv is missing or a symlink'
        return 1
    fi
    dev_expected_manifest=$(dev_entry_manifest_text "$dev_verify_id")
    dev_stored_manifest=$(cat "$dev_verify_entry_path/manifest.tsv")
    if [ "$dev_stored_manifest" != "$dev_expected_manifest" ]; then
        dev_reject 'manifest.tsv does not match the current identity and expected digests'
        return 1
    fi
    dev_writable=$(find "$dev_verify_entry_path" \( -perm -0200 -o -perm -0020 -o -perm -0002 \) -print 2>/dev/null | head -n 1)
    if [ -n "$dev_writable" ]; then
        dev_reject "store entry is writable at $dev_writable"
        return 1
    fi
    printf 'dev-store: verify-ok identity=%s entry=%s\n' "$dev_verify_id" "$dev_verify_entry_path" >> "$log"
    return 0
}

dev_verify_chain_outputs() {
    dev_chain_bad=
    if [ ! -f "$chain/stage3" ] || [ -L "$chain/stage3" ]; then
        dev_chain_bad="stage3 missing or symlink"
    elif [ "$(wc -c < "$chain/stage3" | tr -d ' ')" != "$dev_expected_stage3_bytes" ]; then
        dev_chain_bad="stage3 bytes $(wc -c < "$chain/stage3" | tr -d ' ') != expected $dev_expected_stage3_bytes"
    elif [ "$(sha256_file "$chain/stage3")" != "$dev_expected_stage3_sha256" ]; then
        dev_chain_bad="stage3 sha256 $(sha256_file "$chain/stage3") != expected $dev_expected_stage3_sha256"
    elif [ ! -x "$chain/stage4" ] || [ -L "$chain/stage4" ]; then
        dev_chain_bad="stage4 missing, symlinked or not executable"
    elif [ "$(wc -c < "$chain/stage4" | tr -d ' ')" != "$dev_expected_stage4_bytes" ]; then
        dev_chain_bad="stage4 bytes $(wc -c < "$chain/stage4" | tr -d ' ') != expected $dev_expected_stage4_bytes"
    elif [ "$(sha256_file "$chain/stage4")" != "$dev_expected_stage4_sha256" ]; then
        dev_chain_bad="stage4 sha256 $(sha256_file "$chain/stage4") != expected $dev_expected_stage4_sha256"
    elif [ ! -f "$chain/std-store-stage3/sysroot.k2" ] || [ -L "$chain/std-store-stage3/sysroot.k2" ]; then
        dev_chain_bad="stage3 std-store sysroot.k2 missing or symlink"
    elif [ "$(wc -c < "$chain/std-store-stage3/sysroot.k2" | tr -d ' ')" != "$dev_expected_std_sysroot_bytes" ]; then
        dev_chain_bad="stage3 std-store sysroot.k2 bytes $(wc -c < "$chain/std-store-stage3/sysroot.k2" | tr -d ' ') != expected $dev_expected_std_sysroot_bytes"
    elif [ "$(sha256_file "$chain/std-store-stage3/sysroot.k2")" != "$dev_expected_std_sysroot_sha256" ]; then
        dev_chain_bad="stage3 std-store sysroot.k2 sha256 $(sha256_file "$chain/std-store-stage3/sysroot.k2") != expected $dev_expected_std_sysroot_sha256"
    else
        dev_chain_std_manifest=$(dev_tree_manifest_digest "$chain/std-store-stage3") || dev_chain_std_manifest=invalid
        if [ "$dev_chain_std_manifest" != "$dev_expected_std_manifest_sha256" ]; then
            dev_chain_bad="stage3 std-store manifest sha256 $dev_chain_std_manifest != expected $dev_expected_std_manifest_sha256"
        fi
    fi
    if [ -n "$dev_chain_bad" ]; then
        printf 'dev-store: REFUSE SEAL identity=%s: %s\n' "$dev_identity_hash" "$dev_chain_bad" >> "$log"
        printf 'dev-store: REFUSE SEAL: %s\n' "$dev_chain_bad" >&2
        return 1
    fi
    printf 'dev-seal-input\tstage3\t%s\t%s\n' "$dev_expected_stage3_bytes" "$dev_expected_stage3_sha256" >> "$log"
    printf 'dev-seal-input\tstage4\t%s\t%s\n' "$dev_expected_stage4_bytes" "$dev_expected_stage4_sha256" >> "$log"
    printf 'dev-seal-input\tstd-store-manifest\t%s\n' "$dev_expected_std_manifest_sha256" >> "$log"
    printf 'dev-seal-input\tstd-store-sysroot.k2\t%s\t%s\n' "$dev_expected_std_sysroot_bytes" "$dev_expected_std_sysroot_sha256" >> "$log"
    return 0
}

dev_cleanup() {
    if [ -n "${dev_stage_dir:-}" ] && [ -d "$dev_stage_dir" ]; then
        chmod -R u+w "$dev_stage_dir" 2>/dev/null || true
        rm -rf -- "$dev_stage_dir" 2>/dev/null || true
    fi
    if [ -n "${dev_lock_dir:-}" ] && [ -d "$dev_lock_dir" ]; then
        rm -rf -- "$dev_lock_dir" 2>/dev/null || true
    fi
}

dev_lock() {
    if [ -L "$dev_store" ]; then
        die "dev-store: refusing symlinked store root: $dev_store"
    fi
    mkdir -p -- "$dev_store/entries" "$dev_store/locks" "$dev_store/identities" ||
        die "dev-store: cannot create store directories under $dev_store"
    for dev_dir in entries locks identities; do
        [ ! -L "$dev_store/$dev_dir" ] || die "dev-store: refusing symlinked store directory: $dev_store/$dev_dir"
    done
    dev_lock_dir=$dev_store/locks/populate.lock
    dev_lock_wait=0
    while ! mkdir -- "$dev_lock_dir" 2>/dev/null; do
        dev_lock_owner=
        if [ -f "$dev_lock_dir/pid" ]; then
            dev_lock_owner=$(cat "$dev_lock_dir/pid" 2>/dev/null || true)
        fi
        if [ -n "$dev_lock_owner" ] && ! kill -0 "$dev_lock_owner" 2>/dev/null; then
            rm -rf -- "$dev_lock_dir" 2>/dev/null || true
            continue
        fi
        if [ "$dev_lock_wait" -ge 1800 ]; then
            die "dev-store: timed out waiting for populate lock $dev_lock_dir"
        fi
        sleep 1
        dev_lock_wait=$((dev_lock_wait + 1))
    done
    printf '%s\n' "$$" > "$dev_lock_dir/pid"
    printf 'dev-store: acquired populate lock %s\n' "$dev_lock_dir" >> "$log"
}

dev_unlock() {
    if [ -n "${dev_lock_dir:-}" ] && [ -d "$dev_lock_dir" ]; then
        rm -rf -- "$dev_lock_dir" 2>/dev/null || true
    fi
    dev_lock_dir=
}

dev_run_chain_step() {
    dev_step_name=$1
    dev_step_started=$(date +%s)
    dev_step_rc=0
    env TRANSFUSION_CHAIN="$chain" TRANSFUSION_CACHE="$cache" TRANSFUSION_TMP="$tmp" \
        sh "$root/scripts/bootstrap-chain.sh" "$dev_step_name" \
        > "$log_dir/dev-chain-$dev_step_name.log" 2>&1 || dev_step_rc=$?
    dev_step_elapsed=$(( $(date +%s) - dev_step_started ))
    printf 'dev-chain-step\t%s\trc=%s\telapsed=%ss\n' "$dev_step_name" "$dev_step_rc" "$dev_step_elapsed" >> "$log"
    say "dev-chain: $dev_step_name rc=$dev_step_rc elapsed=${dev_step_elapsed}s"
    if [ "$dev_step_rc" -ne 0 ]; then
        tail -n 40 "$log_dir/dev-chain-$dev_step_name.log" >&2 || true
        die "dev-chain step $dev_step_name failed (rc=$dev_step_rc)"
    fi
}

dev_seal_entry() {
    dev_seal_id=$1
    mkdir -p -- "$dev_store/entries" "$dev_store/identities" ||
        die "dev-store: cannot create store directories under $dev_store"
    dev_stage_dir=$dev_store/entries/.seal.$dev_seal_id.$$
    rm -rf -- "$dev_stage_dir"
    mkdir -p -- "$dev_stage_dir/std-store" || die "dev-store: cannot create staging directory $dev_stage_dir"
    cp "$chain/stage4" "$dev_stage_dir/stage4" || die "dev-store: cannot stage stage4"
    cp -R "$chain/std-store-stage3/." "$dev_stage_dir/std-store/" || die "dev-store: cannot stage std-store"
    dev_entry_manifest_text "$dev_seal_id" > "$dev_stage_dir/manifest.tsv" || die "dev-store: cannot write entry manifest"
    chmod 555 "$dev_stage_dir/stage4" || die "dev-store: cannot seal stage4 permissions"
    chmod 444 "$dev_stage_dir/manifest.tsv" || die "dev-store: cannot seal manifest permissions"
    find "$dev_stage_dir/std-store" -type d -exec chmod 555 {} + || die "dev-store: cannot seal std-store directory permissions"
    find "$dev_stage_dir/std-store" -type f -exec chmod 444 {} + || die "dev-store: cannot seal std-store file permissions"
    chmod 555 "$dev_stage_dir" || die "dev-store: cannot seal entry directory permissions"
    dev_verify_entry "$dev_stage_dir" "$dev_seal_id" || die "dev-store: staged entry failed verification; refusing to publish"
    dev_target=$dev_store/entries/$dev_seal_id
    if [ -e "$dev_target" ] || [ -L "$dev_target" ]; then
        chmod -R u+w "$dev_target" 2>/dev/null || true
        rm -rf -- "$dev_target" || die "dev-store: cannot replace invalid entry $dev_target"
    fi
    mv "$dev_stage_dir" "$dev_target" || die "dev-store: cannot publish entry $dev_target"
    dev_stage_dir=
    dev_verify_entry "$dev_target" "$dev_seal_id" || die "dev-store: published entry failed verification: $dev_target"
    dev_identity_record=$dev_store/identities/$dev_seal_id.tsv
    cat "$dev_identity_file" > "$dev_identity_record.tmp.$$" || die "dev-store: cannot write identity record"
    chmod 444 "$dev_identity_record.tmp.$$"
    rm -f -- "$dev_identity_record" 2>/dev/null || true
    mv "$dev_identity_record.tmp.$$" "$dev_identity_record" || die "dev-store: cannot publish identity record"
    printf 'dev-seal\tidentity\t%s\n' "$dev_seal_id" >> "$log"
    printf 'dev-seal\tentry\t%s\n' "$dev_target" >> "$log"
    printf 'dev-seal\tstage4\t%s\t%s\n' "$dev_expected_stage4_bytes" "$dev_expected_stage4_sha256" >> "$log"
    printf 'dev-seal\tstd-store-manifest\t%s\n' "$dev_expected_std_manifest_sha256" >> "$log"
    printf 'dev-seal\tstd-store-sysroot.k2\t%s\t%s\n' "$dev_expected_std_sysroot_bytes" "$dev_expected_std_sysroot_sha256" >> "$log"
    printf 'dev-seal\tidentity-record\t%s\n' "$dev_identity_record" >> "$log"
}

dev_populate() {
    dev_lock
    dev_entry=$dev_store/entries/$dev_identity_hash
    if dev_verify_entry "$dev_entry" "$dev_identity_hash"; then
        printf 'dev-populate\tsealed-by-other-lane\t%s\n' "$dev_entry" >> "$log"
        say "dev-populate: another lane sealed $dev_entry while waiting for the lock"
        dev_unlock
        return 0
    fi
    dev_chain_started=$(date +%s)
    for dev_step in seed-extract closure-ws load stage1-build stage1-check stage1-std-store \
        stage2-gate stage2-check stage2-check-fresh stage3-build stage3-std-store \
        stage4-build reproduce; do
        dev_run_chain_step "$dev_step"
    done
    dev_chain_elapsed=$(( $(date +%s) - dev_chain_started ))
    printf 'dev-chain\ttotal_elapsed=%ss\n' "$dev_chain_elapsed" >> "$log"
    say "dev-populate: full chain finished in ${dev_chain_elapsed}s; verifying artifacts for sealing"
    dev_verify_chain_outputs || die 'dev-store: chain artifacts do not match pinned expected digests; refusing to seal'
    dev_seal_started=$(date +%s)
    dev_seal_entry "$dev_identity_hash"
    dev_seal_elapsed=$(( $(date +%s) - dev_seal_started ))
    printf 'dev-seal\ttotal_elapsed=%ss\n' "$dev_seal_elapsed" >> "$log"
    say "dev-populate: sealed verified artifacts in ${dev_seal_elapsed}s"
    dev_unlock
}

apps_build_with() { # compiler std_store
    apps_compiler=$1
    apps_std_store=$2
    [ -x "$apps_compiler" ] || die "app compiler missing at $apps_compiler"
    [ -f "$apps_std_store/sysroot.k2" ] || die "app std-store has no sysroot.k2 at $apps_std_store"
    rm -rf -- "$chain/apps-ws" "$chain/out" "$chain/db-apps"
    mkdir -p -- "$chain/apps-ws" "$chain/out"
    cp -R "$root/apps/bxsh" "$chain/apps-ws/bxsh"
    cp -R "$root/apps/bxsht" "$chain/apps-ws/bxsht"
    cp -R "$root/apps/xsh" "$chain/apps-ws/xsh"
    apps_members='"bxsh", "bxsht", "xsh"'
    apps_lib_names=
    apps_lib_manifests=
    if [ -d "$root/libs" ] && [ ! -L "$root/libs" ]; then
        # Transfusion-owned library packages live directly under libs/<name>/ with a regular
        # package.blood and become workspace members beside bxsh/bxsht. Loose files and
        # symlinks under libs/ are never staged; a real directory without package.blood is
        # an error rather than a silent skip, except libs/xz-ext which holds only the LZMA1
        # extension applied over the staged upstream xz package below. These are app-side
        # sources, never part of the compiler/std-store identity.
        for apps_lib_dir in "$root"/libs/*; do
            [ -e "$apps_lib_dir" ] || [ -L "$apps_lib_dir" ] || continue
            if [ ! -d "$apps_lib_dir" ] || [ -L "$apps_lib_dir" ]; then
                continue
            fi
            apps_lib_name=${apps_lib_dir##*/}
            if [ "$apps_lib_name" = "xz-ext" ]; then
                continue
            fi
            apps_lib_manifest=$apps_lib_dir/package.blood
            [ -f "$apps_lib_manifest" ] && [ ! -L "$apps_lib_manifest" ] ||
                die "libs/$apps_lib_name has no regular package.blood"
            apps_lib_names="$apps_lib_names $apps_lib_name"
            apps_lib_manifests="$apps_lib_manifests $apps_lib_manifest"
        done
        if [ -n "$apps_lib_names" ]; then
            mkdir -p -- "$chain/apps-ws/libs"
            for apps_lib_name in $apps_lib_names; do
                cp -R "$root/libs/$apps_lib_name" "$chain/apps-ws/libs/$apps_lib_name"
            done
            apps_members='"libs/*", "bxsh", "bxsht", "xsh"'
        fi
    fi
    # Stage the pinned upstream XZ package verbatim from the pristine snapshot and apply
    # Transfusion's narrow LZMA1 extension on top; no copy of the upstream sources lives
    # under libs/. Missing inputs fail closed instead of falling back to another tree.
    apps_xz_pkg=$root/upstream/blood/pkg/xz
    apps_xz_ext=$root/libs/xz-ext/lzma1.blood
    [ -d "$apps_xz_pkg" ] && [ ! -L "$apps_xz_pkg" ] ||
        die "missing pristine upstream xz package at $apps_xz_pkg"
    [ -f "$apps_xz_pkg/package.blood" ] && [ ! -L "$apps_xz_pkg/package.blood" ] ||
        die "upstream xz package has no regular package.blood at $apps_xz_pkg"
    apps_xz_link=$(find "$apps_xz_pkg" -type l -print 2>/dev/null | head -n 1)
    [ -z "$apps_xz_link" ] || die "upstream xz package contains a symlink: $apps_xz_link"
    [ -f "$apps_xz_ext" ] && [ ! -L "$apps_xz_ext" ] ||
        die "missing LZMA1 extension at $apps_xz_ext"
    mkdir -p -- "$chain/apps-ws/libs/xz"
    cp -R "$apps_xz_pkg/." "$chain/apps-ws/libs/xz/"
    cp "$apps_xz_ext" "$chain/apps-ws/libs/xz/xz/lzma1.blood"
    # TOML and YAML are the pinned upstream packages as they stand, without their tests.
    apps_codec_manifests=
    for apps_codec in toml yaml; do
        apps_codec_pkg=$root/upstream/blood/pkg/$apps_codec
        [ -f "$apps_codec_pkg/package.blood" ] && [ ! -L "$apps_codec_pkg/package.blood" ] ||
            die "missing pristine upstream $apps_codec package at $apps_codec_pkg"
        [ -z "$(find "$apps_codec_pkg" -type l -print 2>/dev/null)" ] || die "upstream $apps_codec package contains a symlink"
        mkdir -p -- "$chain/apps-ws/libs/$apps_codec"
        cp -R "$apps_codec_pkg/." "$chain/apps-ws/libs/$apps_codec/"
        find "$chain/apps-ws/libs/$apps_codec" -name '*_tests.blood' -type f -exec rm -f -- {} +
        apps_codec_manifests="$apps_codec_manifests $apps_codec_pkg/package.blood"
    done
    apps_members='"libs/*", "bxsh", "bxsht", "xsh"'
    printf 'Workspace { members: [%s] }\n' "$apps_members" > "$chain/apps-ws/workspace.blood"
    note "$log" cat "$chain/apps-ws/workspace.blood"
    # shellcheck disable=SC2086
    note "$log" shasum -a 256 "$root/apps/bxsh/package.blood" "$root/apps/bxsht/package.blood" "$root/apps/xsh/package.blood" \
        $apps_lib_manifests "$apps_xz_pkg/package.blood" "$apps_xz_ext" $apps_codec_manifests \
        "$chain/apps-ws/libs/xz/package.blood" "$chain/apps-ws/libs/xz/xz/lzma1.blood"
    apps_xz_files=$(cd "$chain/apps-ws/libs/xz" &&
        find . -type f -exec shasum -a 256 {} + | LC_ALL=C sort -k 2) ||
        die "cannot digest staged xz files under $chain/apps-ws/libs/xz"
    {
        printf '$ staged xz files (libs/xz, sorted by path)\n%s\n' "$apps_xz_files"
        printf 'staged-xz-tree-sha256\t%s\n' "$(printf '%s\n' "$apps_xz_files" | sha256_stream)"
    } >> "$log"
    run_logged "$log" "$chain/apps-ws" env BLOOD_STD_STORE="$apps_std_store" BLOOD_OBJ_CACHE=0 \
        "$apps_compiler" --db "$chain/db-apps" --json build ${apps_target:+--target "$apps_target"} xsh.main -o "$chain/out/xsh"
    jq -e '.ok == true and .route == "query-v2"' "$log.out" >/dev/null ||
        die "xsh build JSON is not an ok query-v2 receipt"
    run_logged "$log" "$chain/apps-ws" env BLOOD_STD_STORE="$apps_std_store" BLOOD_OBJ_CACHE=0 \
        "$apps_compiler" --db "$chain/db-apps" --json build ${apps_target:+--target "$apps_target"} bxsht.main -o "$chain/out/xsht"
    jq -e '.ok == true and .route == "query-v2"' "$log.out" >/dev/null ||
        die "xsht build JSON is not an ok query-v2 receipt"
    [ -x "$chain/out/xsh" ] || die "app binary missing at $chain/out/xsh"
    [ -x "$chain/out/xsht" ] || die "app binary missing at $chain/out/xsht"
    artifacts "$log" "$chain/out/xsh" "$chain/out/xsht"
    apps_report "$chain/out/xsh" "$chain/out/xsht"
    printf 'app\tout/xsh\t%s\t%s\n' "$(wc -c < "$chain/out/xsh" | tr -d ' ')" "$(sha256_file "$chain/out/xsh")" >> "$log"
    printf 'app\tout/xsht\t%s\t%s\n' "$(wc -c < "$chain/out/xsht" | tr -d ' ')" "$(sha256_file "$chain/out/xsht")" >> "$log"
}

seed_archive() {
    lock=$seed_lock
    [ -f "$lock" ] && [ ! -L "$lock" ] || die "missing lock: $lock"
    field() {
        sed -n "s/^[[:space:]]*\"$1\"[[:space:]]*:[[:space:]]*\"\([^\"]*\)\".*$/\1/p" "$lock" | head -n 1
    }
    name=$(field archive_name)
    size=$(sed -n 's/^[[:space:]]*"archive_size"[[:space:]]*:[[:space:]]*\([0-9][0-9]*\).*$/\1/p' "$lock" | head -n 1)
    sha=$(field archive_sha256)
    [ -n "$name" ] && [ -n "$size" ] && [ -n "$sha" ] || die "$lock lacks seed archive fields"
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

if [ "$method" = Linux ]; then
    . "$root/scripts/bootstrap-linux.sh"
fi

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
        say "seed archive $archive ($bytes bytes, sha256 $digest) matches ${lock#"$root"/}"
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
        # Match upstream CI's seed-load-check/release-tarball-lib: the pinned seed
        # cannot full-check newer test files that use post-seed checker rules, so
        # warm the store stage-only; stage1-check/stage2-check run the full checks.
        run_logged "$log" "$chain/ws" "$seed" --db "$chain/db-seed" load --stage-only .
        ;;
    stage1-build)
        ws_dir
        seed_binary
        rm -f -- "$chain/stage1"
        run_logged "$log" "$chain/ws" "$seed" --db "$chain/db-seed" \
            build --dev --target "$chain_target" blood.drive.main -o "$chain/stage1"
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
        content_report "$chain/stage1"
        content_report "$chain/k2/blood-stage2"
        content_report "$chain/stage3" "$chain/stage4"
        note "$log" shasum -a 256 "$chain/stage1" "$chain/k2/blood-stage2" "$chain/stage3" "$chain/stage4"
        content_identical "$chain/stage3" "$chain/stage4"
        ;;
    apps-build)
        # Build the S1 apps from a fresh apps workspace with the stage4 native compiler and
        # the sealed stage3 std-store, exactly like an out-of-tree consumer mounts its store.
        [ -x "$chain/stage4" ] || die "stage4 compiler missing at $chain/stage4"
        [ -f "$chain/std-store-stage3/sysroot.k2" ] || die "stage3 std-store has no sysroot.k2"
        apps_build_with "$chain/stage4" "$chain/std-store-stage3"
        ;;
    dev-apps-build)
        # TRF-38 fast path: verify the content-addressed dev store entry for the current
        # identity; on a miss or failed verification run the full chain and seal a verified
        # immutable entry, then build the apps from the verified store artifacts. Per-worktree
        # outputs stay in .work/chain (apps workspace, db and out/xsh, out/xsht).
        dev_started=$(date +%s)
        trap 'dev_cleanup' 0
        trap 'dev_cleanup; exit 129' HUP
        trap 'dev_cleanup; exit 130' INT
        trap 'dev_cleanup; exit 131' QUIT
        trap 'dev_cleanup; exit 143' TERM
        dev_store=$(dev_store_dir)
        dev_identity_compute
        dev_entry=$dev_store/entries/$dev_identity_hash
        printf 'dev-store\t%s\n' "$dev_store" >> "$log"
        printf 'dev-identity\t%s\n' "$dev_identity_hash" >> "$log"
        while IFS= read -r dev_id_line; do
            printf 'identity-input\t%s\n' "$dev_id_line" >> "$log"
        done < "$dev_identity_file"
        say "dev-apps-build: store $dev_store identity $dev_identity_hash"
        if dev_verify_entry "$dev_entry" "$dev_identity_hash"; then
            printf 'dev-store\tHIT\t%s\n' "$dev_entry" >> "$log"
            say "dev-apps-build: verified store HIT $dev_entry"
        else
            printf 'dev-store\tMISS-OR-INVALID\t%s\n' "$dev_entry" >> "$log"
            say "dev-apps-build: store miss or verification failure; full chain fallback"
            dev_populate
            dev_entry=$dev_store/entries/$dev_identity_hash
            if ! dev_verify_entry "$dev_entry" "$dev_identity_hash"; then
                die "dev-store: entry failed verification after sealing: $dev_entry"
            fi
        fi
        # Never hand the sealed entry's std-store to the compiler: Blood hardlinks
        # std-store packs into its per-worktree k2-cache and chmods the linked pack
        # inodes writable, which would mutate a sealed entry and invalidate it after
        # the first build. Stage a fresh per-worktree copy and pass only that copy
        # (BLOOD_STD_STORE); re-verify the sealed entry after the build.
        dev_std_copy=$chain/dev-std-store
        if [ -e "$dev_std_copy" ] || [ -L "$dev_std_copy" ]; then
            chmod -R u+w "$dev_std_copy" 2>/dev/null || true
            rm -rf -- "$dev_std_copy" || die "dev-store: cannot reset std-store copy $dev_std_copy"
        fi
        mkdir -p -- "$dev_std_copy" || die "dev-store: cannot create std-store copy $dev_std_copy"
        cp -R "$dev_entry/std-store/." "$dev_std_copy/" ||
            die "dev-store: cannot copy sealed std-store to $dev_std_copy"
        printf 'dev-store\tstd-copy\t%s\n' "$dev_std_copy" >> "$log"
        apps_build_with "$dev_entry/stage4" "$dev_std_copy"
        if ! dev_verify_entry "$dev_entry" "$dev_identity_hash"; then
            die "dev-store: sealed entry changed during build: $dev_entry"
        fi
        printf 'dev-store\tpost-build-verify\tOK\t%s\n' "$dev_entry" >> "$log"
        dev_total_elapsed=$(( $(date +%s) - dev_started ))
        printf 'dev-apps-build\ttotal_elapsed=%ss\n' "$dev_total_elapsed" >> "$log"
        say "dev-apps-build: total elapsed ${dev_total_elapsed}s"
        ;;
    dev-store-check)
        dev_store=$(dev_store_dir)
        dev_identity_compute
        dev_entry=$dev_store/entries/$dev_identity_hash
        printf 'dev-store\t%s\n' "$dev_store" >> "$log"
        printf 'dev-identity\t%s\n' "$dev_identity_hash" >> "$log"
        while IFS= read -r dev_id_line; do
            printf 'identity-input\t%s\n' "$dev_id_line" >> "$log"
        done < "$dev_identity_file"
        if dev_verify_entry "$dev_entry" "$dev_identity_hash"; then
            printf 'dev-store-check\tOK\t%s\n' "$dev_entry" >> "$log"
            printf 'dev-store-check: OK identity=%s entry=%s\n' "$dev_identity_hash" "$dev_entry"
        else
            printf 'dev-store-check\tREJECTED\t%s\n' "$dev_entry" >> "$log"
            printf 'dev-store-check: REJECTED identity=%s entry=%s (see %s)\n' "$dev_identity_hash" "$dev_entry" "$log" >&2
            exit 1
        fi
        ;;
    *)
        die "unknown step: $step"
        ;;
esac

say "$step: ok (log $log)"
