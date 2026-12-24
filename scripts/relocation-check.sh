#!/bin/sh
# Relocation, external compiler sentinel and standalone consumer check (T06).
#
#   scripts/relocation-check.sh relocate   # copy the built toolchain/apps to a clean absolute path
#   scripts/relocation-check.sh sentinel   # install PATH sentinels for host tools/interpreters
#   scripts/relocation-check.sh consumer   # build + run a standalone Blood consumer, relocated
#   scripts/relocation-check.sh apps       # smoke-run the relocated xsh app on a tiny script
#   scripts/relocation-check.sh all        # relocate, sentinel, consumer, apps
#
# Scope: macOS arm64 (aarch64-apple-darwin) only. Inputs come from the ignored
# per-worktree chain store built by the canonical Buildlib tasks:
#   sh bootstrap/buildlib-tasks build.xsh run bootstrap/build
#   sh bootstrap/buildlib-tasks build.xsh run apps/build
# The relocated tree defaults to /private/tmp/transfusion-t06-relocated, a
# clean absolute path outside the repository (override with TRANSFUSION_RELOC;
# a path inside the repository is refused). It carries its own isolated
# HOME/TMPDIR/XDG_CACHE_HOME. Step logs and the sentinel log stay in the
# ignored scratch copy receipts/T06/relocation/ for durability.
#
# The sentinel directory is placed first on PATH. Its wrappers record every
# invocation in .work/relocated/sentinel/sentinel.log before acting:
#   - host compiler/linker tools (clang, cc, c++, ld, xcrun) log and exec the
#     real system tool, so if anything had linked through the host toolchain the
#     log would name it;
#   - interpreters and foreign compilers (xsh, xsht, zxsh, rustc, cargo, rustup,
#     blood on PATH) log and exit 97, proving no silent fallback to a Rust
#     interpreter or a PATH-resolved compiler.
set -eu
LC_ALL=C
export LC_ALL

die() { printf 'relocation: %s\n' "$*" >&2; exit 1; }
say() { printf 'relocation: %s\n' "$*"; }

root=$(CDPATH='' cd -- "$(dirname -- "$0")/.." && pwd)
chain=${TRANSFUSION_CHAIN:-$root/.work/chain}
rel=${TRANSFUSION_RELOC:-/private/tmp/transfusion-t06-relocated}
tmp=${TRANSFUSION_TMP:-$root/.work/tmp}

case "$rel" in
    "$root"|"$root"/*) die "relocation root must be outside the repository: $rel" ;;
esac

step=${1:-all}
method=$(uname -s 2>/dev/null || true)
machine=$(uname -m 2>/dev/null || true)
[ "$method" = Darwin ] && [ "$machine" = arm64 ] ||
    die "this check is qualified for macOS arm64 only; host is $method/$machine"

log_dir=$rel/logs
sentinel_dir=$rel/sentinel
sentinel_bin=$sentinel_dir/bin
sentinel_log=$sentinel_dir/sentinel.log
mkdir -p "$log_dir" "$rel/home" "$rel/tmp" "$rel/xdg-cache" "$tmp"

# Isolated runtime environment shared by every command below. PATH names the
# sentinel directory first, then only system directories; the compiler and apps
# are always invoked by absolute path from the relocated tree.
rel_path=$sentinel_bin:/usr/bin:/bin:/usr/sbin:/sbin
HOME=$rel/home
TMPDIR=$rel/tmp
XDG_CACHE_HOME=$rel/xdg-cache
BLOOD_COLOR=never
PATH=$rel_path
unset BLOOD_DB BLOOD_CC BLOOD_OBJ_CACHE BLOOD_STD_STORE 2>/dev/null || true
export HOME TMPDIR XDG_CACHE_HOME BLOOD_COLOR PATH

log() { printf '%s\n' "$*" >> "$log_dir/$step.log"; }

# sentinel_section SECTION BEFORE_LINE REQUIRE_FORWARDED
# Append the sentinel log lines emitted since BEFORE_LINE to the step log and
# gate on them: refused entries fail unconditionally; when REQUIRE_FORWARDED
# is 1 at least one forwarded external compiler/linker invocation is required.
sentinel_section() {
    section=$1
    before=$2
    require=$3
    [ -f "$sentinel_log" ] || die "sentinel log missing at $sentinel_log; run: scripts/relocation-check.sh sentinel"
    tail -n +"$((before + 1))" "$sentinel_log" > "$log_dir/$section.sentinel.log"
    cat "$log_dir/$section.sentinel.log" >> "$log_dir/$step.log"
    forwarded=$(grep -c "sentinel-exec" "$log_dir/$section.sentinel.log" || true)
    refused=$(grep -c "sentinel-refused" "$log_dir/$section.sentinel.log" || true)
    log "sentinel section $section: forwarded=$forwarded refused=$refused"
    [ "$refused" = 0 ] || die "forbidden interpreter/PATH compiler ran during $section; see $log_dir/$section.sentinel.log"
    if [ "$require" = 1 ]; then
        [ "$forwarded" -gt 0 ] || die "no external compiler/linker sentinel invocation during $section"
        grep "sentinel-exec" "$log_dir/$section.sentinel.log" |
            sed -n 's/^.*sentinel-exec real=\([^ ]*\) argv=\(-c \)\{0,1\}.*$/forwarded external tool: \1/p' |
            sort -u >> "$log_dir/$step.log" || true
    fi
}
note() {
    # note LOGFILE CMD...: append the command line and its output to LOGFILE.
    logfile=$1
    shift
    out=$("$@" 2>&1) || { printf '%s\n' "$out" >> "$logfile"; die "note failed: $*"; }
    printf '$ %s\n%s\n' "$*" "$out" >> "$logfile"
    printf '%s\n' "$out"
}
artifacts() {
    note "$log_dir/$step.log" shasum -a 256 "$@"
    note "$log_dir/$step.log" file "$@"
    note "$log_dir/$step.log" otool -L "$@"
}

ensure_tree() {
    [ -x "$rel/toolchain/bin/blood" ] || die "relocated toolchain missing; run: scripts/relocation-check.sh relocate"
    [ -d "$rel/toolchain/std-store" ] || die "relocated std-store missing; run: scripts/relocation-check.sh relocate"
    [ -d "$sentinel_bin" ] || die "sentinels missing; run: scripts/relocation-check.sh sentinel"
}

case "$step" in
    relocate)
        [ -x "$chain/stage4" ] || die "stage4 compiler missing at $chain/stage4 (run bootstrap/build)"
        [ -f "$chain/std-store-stage3/sysroot.k2" ] || die "stage3 std-store missing (run bootstrap/build)"
        [ -x "$chain/out/xsh" ] || die "xsh app missing at $chain/out/xsh (run apps/build)"
        [ -x "$chain/out/xsht" ] || die "xsht app missing at $chain/out/xsht (run apps/build)"
        # Start from a clean relocation target so no stale store or account leaks in.
        rm -rf -- "$rel"
        mkdir -p -- "$log_dir" "$rel/home" "$rel/tmp" "$rel/xdg-cache" "$rel/toolchain/bin" "$rel/toolchain/std-store" "$rel/apps" "$rel/out"
        : > "$log_dir/$step.log"
        cp "$chain/stage4" "$rel/toolchain/bin/blood"
        chmod 755 "$rel/toolchain/bin/blood"
        cp -R "$chain/std-store-stage3/." "$rel/toolchain/std-store/"
        cp "$chain/out/xsh" "$rel/apps/xsh"
        cp "$chain/out/xsht" "$rel/apps/xsht"
        chmod 755 "$rel/apps/xsh" "$rel/apps/xsht"
        log "relocated from $chain into $rel (clean absolute path outside the repository $root)"
        log "isolated environment: HOME=$rel/home TMPDIR=$rel/tmp XDG_CACHE_HOME=$rel/xdg-cache"
        artifacts "$rel/toolchain/bin/blood" "$rel/apps/xsh" "$rel/apps/xsht"
        note "$log_dir/$step.log" ls -la "$rel/toolchain/bin" "$rel/toolchain/std-store"
        note "$log_dir/$step.log" "$rel/toolchain/bin/blood" --version
        ;;
    sentinel)
        : > "$log_dir/$step.log"
        rm -rf -- "$sentinel_bin"
        mkdir -p -- "$sentinel_bin"
        : > "$sentinel_log"
        for name in clang cc c++ ld xcrun; do
            real=$(PATH=/usr/bin:/bin:/usr/sbin:/sbin command -v "$name" 2>/dev/null || true)
            [ -n "$real" ] || continue
            cat > "$sentinel_bin/$name" <<EOF
#!/bin/sh
# T06 sentinel: log the host tool invocation, then exec the real system tool.
tool=$(basename "\$0")
printf '%s %s real=%s argv=%s ppid=%s parent=%s\n' "\$tool" sentinel-exec "$real" "\$*" "\$PPID" "\$(ps -p \$PPID -o comm= 2>/dev/null || echo '?')" >> "$sentinel_log"
exec "$real" "\$@"
EOF
            chmod 755 "$sentinel_bin/$name"
        done
        for name in rustc cargo rustup xsh xsht zxsh blood; do
            cat > "$sentinel_bin/$name" <<EOF
#!/bin/sh
# T06 sentinel: a forbidden interpreter or PATH-resolved compiler was invoked.
tool=$(basename "\$0")
printf '%s %s real=- argv=%s ppid=%s parent=%s\n' "\$tool" sentinel-refused "\$*" "\$PPID" "\$(ps -p \$PPID -o comm= 2>/dev/null || echo '?')" >> "$sentinel_log"
printf 'transfusion: sentinel refused %s\n' "\$tool" >&2
exit 97
EOF
            chmod 755 "$sentinel_bin/$name"
        done
        log "installed sentinels in $sentinel_bin (forwarding: clang cc c++ ld xcrun; refusing: rustc cargo rustup xsh xsht zxsh blood)"
        note "$log_dir/$step.log" ls -la "$sentinel_bin"
        # Compiler and linker identity evidence, captured through the sentinels
        # so the forwarded host tools are named in sentinel.log.
        note "$log_dir/$step.log" env PATH="$rel_path" "$sentinel_bin/clang" --version
        note "$log_dir/$step.log" env PATH="$rel_path" "$sentinel_bin/xcrun" -f ld
        note "$log_dir/$step.log" xcode-select -p
        ;;
    probe)
        : > "$log_dir/$step.log"
        ensure_tree
        # Negative control: a bare-name interpreter or PATH compiler must be
        # refused by the sentinel and logged, never silently resolved.
        before=$(wc -l < "$sentinel_log")
        printf '%s\n' '--- negative-control probe (bare-name interpreters) ---' >> "$sentinel_log"
        refused_ok=1
        for name in xsh xsht zxsh rustc cargo blood; do
            set +e
            out=$(PATH="$rel_path" "$name" --version 2>&1)
            rc=$?
            set -e
            printf 'refuse-probe %s rc=%s output=%s\n' "$name" "$rc" "$(printf '%s' "$out" | tr '\n' '|')" >> "$log_dir/$step.log"
            [ "$rc" = 97 ] || refused_ok=0
        done
        tail -n +"$((before + 1))" "$sentinel_log" >> "$log_dir/$step.log"
        [ "$refused_ok" = 1 ] || die "sentinel refusal negative control failed; see $log_dir/$step.log"
        log "negative control: all six forbidden interpreters/PATH compilers refused with exit 97"
        ;;
    consumer)
        : > "$log_dir/$step.log"
        ensure_tree
        before_sentinel=$(wc -l < "$sentinel_log" | tr -d ' ')
        mkdir -p -- "$rel/consumer/src" "$rel/out"
        cat > "$rel/consumer/package.blood" <<'EOF'
Package {
    name: "consumer"
    src: "src"
    entry: "consumer.main"
    caps: [.Fs, .Env, .Stdio]
}
EOF
        cat > "$rel/consumer/src/main.blood" <<'EOF'
namespace consumer

// T06 standalone consumer: one stdout write and one helper, no repo import.
fn answer() -> u64 { 6 * 7 }

pub fn main() needs { std.sys.Stdio } fails { std.sys.IoError } {
    std.sys.Stdio.write_out("consumer: ${answer()}\n")?
}
EOF
        note "$log_dir/$step.log" shasum -a 256 "$rel/consumer/package.blood" "$rel/consumer/src/main.blood"
        # Route every child compiler and link-driver invocation through the
        # sentinel wrapper: BLOOD_CC names the sentinel `clang`, and
        # BLOOD_DIRECT_LD=0 keeps linking in the compiler driver instead of a
        # probe-resolved absolute linker path the PATH sentinel could not log.
        run_start=$(date +%s)
        run_rc=0
        ( cd "$rel/consumer" && BLOOD_CC="$sentinel_bin/clang" BLOOD_DIRECT_LD=0 \
            BLOOD_STD_STORE="$rel/toolchain/std-store" BLOOD_OBJ_CACHE=0 \
            "$rel/toolchain/bin/blood" --db "$rel/consumer-db" --json \
            build consumer.main -o "$rel/out/consumer" ) > "$log_dir/consumer-build.json" 2> "$log_dir/consumer-build.err" || run_rc=$?
        printf '$ (cd %s && BLOOD_CC=%s BLOOD_DIRECT_LD=0 BLOOD_STD_STORE=%s BLOOD_OBJ_CACHE=0 %s --db %s --json build consumer.main -o %s) rc=%s elapsed=%ss\n' \
            "$rel/consumer" "$sentinel_bin/clang" "$rel/toolchain/std-store" "$rel/toolchain/bin/blood" \
            "$rel/consumer-db" "$rel/out/consumer" "$run_rc" "$(( $(date +%s) - run_start ))" >> "$log_dir/$step.log"
        cat "$log_dir/consumer-build.json" >> "$log_dir/$step.log"
        [ -s "$log_dir/consumer-build.err" ] && cat "$log_dir/consumer-build.err" >> "$log_dir/$step.log"
        sentinel_section consumer "$before_sentinel" 1
        [ "$run_rc" = 0 ] || die "consumer build failed (rc=$run_rc); see $log_dir/consumer-build.json"
        jq -e '.ok == true and .route == "query-v2"' "$log_dir/consumer-build.json" >/dev/null ||
            die "consumer build JSON is not an ok query-v2 receipt"
        [ -x "$rel/out/consumer" ] || die "consumer binary missing at $rel/out/consumer"
        artifacts "$rel/out/consumer"
        # Run from an empty directory so nothing is resolved relative to the build tree.
        mkdir -p "$rel/run-cwd"
        run_start=$(date +%s)
        run_rc=0
        ( cd "$rel/run-cwd" && "$rel/out/consumer" ) > "$log_dir/consumer-run.out" 2> "$log_dir/consumer-run.err" || run_rc=$?
        printf '$ (cd %s && %s) rc=%s elapsed=%ss\n' "$rel/run-cwd" "$rel/out/consumer" "$run_rc" \
            "$(( $(date +%s) - run_start ))" >> "$log_dir/$step.log"
        printf 'stdout: %s\n' "$(cat "$log_dir/consumer-run.out" | tr '\n' '|')" >> "$log_dir/$step.log"
        [ -s "$log_dir/consumer-run.err" ] && printf 'stderr: %s\n' "$(cat "$log_dir/consumer-run.err")" >> "$log_dir/$step.log"
        [ "$run_rc" = 0 ] || die "consumer run failed (rc=$run_rc)"
        [ "$(cat "$log_dir/consumer-run.out")" = "consumer: 42" ] ||
            die "consumer output differs: $(cat "$log_dir/consumer-run.out")"
        log "consumer build+run ok: $(cat "$log_dir/consumer-run.out")"
        ;;
    apps)
        : > "$log_dir/$step.log"
        ensure_tree
        before_sentinel=$(wc -l < "$sentinel_log" | tr -d ' ')
        mkdir -p -- "$rel/apps-cwd"
        cat > "$rel/apps-cwd/arith.xsh" <<'EOF'
pure add(left: Int, right: Int) -> Int { left + right }

print f"{2 + 3 * 4}"
print f"{add(40, 2)}"
EOF
        mkdir -p -- "$rel/apps-cwd/tests"
        cat > "$rel/apps-cwd/tests/smoke.xsh" <<'EOF'
test smoke_adds {
  assert 2 + 3 == 5
}
EOF
        run_start=$(date +%s)
        run_rc=0
        ( cd "$rel/apps-cwd" && "$rel/apps/xsh" "$rel/apps-cwd/arith.xsh" ) \
            > "$log_dir/apps-xsh.out" 2> "$log_dir/apps-xsh.err" || run_rc=$?
        printf '$ (cd %s && %s %s) rc=%s elapsed=%ss\n' "$rel/apps-cwd" "$rel/apps/xsh" "$rel/apps-cwd/arith.xsh" \
            "$run_rc" "$(( $(date +%s) - run_start ))" >> "$log_dir/$step.log"
        printf 'stdout: %s\n' "$(cat "$log_dir/apps-xsh.out" | tr '\n' '|')" >> "$log_dir/$step.log"
        [ -s "$log_dir/apps-xsh.err" ] && printf 'stderr: %s\n' "$(cat "$log_dir/apps-xsh.err")" >> "$log_dir/$step.log"
        sentinel_section apps "$before_sentinel" 0
        [ "$run_rc" = 0 ] || die "relocated xsh smoke run failed (rc=$run_rc)"
        [ "$(cat "$log_dir/apps-xsh.out")" = "$(printf '14\n42')" ] ||
            die "relocated xsh output differs: $(cat "$log_dir/apps-xsh.out")"
        log "relocated xsh smoke run ok"
        before_sentinel=$(wc -l < "$sentinel_log" | tr -d ' ')
        run_start=$(date +%s)
        run_rc=0
        ( cd "$rel/apps-cwd" && "$rel/apps/xsht" ) \
            > "$log_dir/apps-xsht.out" 2> "$log_dir/apps-xsht.err" || run_rc=$?
        printf '$ (cd %s && %s) rc=%s elapsed=%ss\n' "$rel/apps-cwd" "$rel/apps/xsht" \
            "$run_rc" "$(( $(date +%s) - run_start ))" >> "$log_dir/$step.log"
        printf 'stdout: %s\n' "$(cat "$log_dir/apps-xsht.out" | tr '\n' '|')" >> "$log_dir/$step.log"
        [ -s "$log_dir/apps-xsht.err" ] && cat "$log_dir/apps-xsht.err" >> "$log_dir/$step.log"
        sentinel_section apps-xsht "$before_sentinel" 0
        [ "$run_rc" = 0 ] || die "relocated xsht smoke run failed (rc=$run_rc)"
        grep -q '1 passed; 0 failed; 0 skipped' "$log_dir/apps-xsht.out" ||
            die "relocated xsht output differs: $(cat "$log_dir/apps-xsht.out")"
        log "relocated xsht smoke run ok"
        ;;
    all)
        sh "$0" relocate
        sh "$0" sentinel
        sh "$0" probe
        sh "$0" consumer
        sh "$0" apps
        ;;
    *)
        die "unknown step: $step"
        ;;
esac

say "$step: ok (log $log_dir/$step.log)"
