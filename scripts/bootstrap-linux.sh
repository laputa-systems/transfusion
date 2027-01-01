# shellcheck shell=sh
# Linux x86-64 host profile for scripts/bootstrap-chain.sh, which sources this file.
#
# The Blood compiler generations run on the glibc build host (`linux-x64`), which is the
# only Linux target upstream supports for the compiler itself. The apps they build
# (xsh, xsht) are static x86_64-unknown-linux-musl executables, linked against the musl
# sysroot named below and refused if they need a dynamic loader.
# The macOS constants in bootstrap-chain.sh stay untouched: digests are per host.

seed_lock=$root/locks/blood-linux-x86_64.json
seed_archive_expected_size=136750597
seed_archive_expected_sha256=9b79537d6096747979ea1d63d92a14aacd4a041ab8e1b4c6e8e74329ab421083
chain_target=linux-x64
apps_target=x86_64-unknown-linux-musl
dev_identity_extra='locks/blood-linux-x86_64.json scripts/bootstrap-linux.sh scripts/bootstrap-elf.sh scripts/bootstrap-elf.xsh'

dev_expected_stage3_bytes=49807280
dev_expected_stage3_sha256=afb354bbb54ab27fcdd3cd7aca7dcae16f943813fdbc06d5f665fbdaefc6ecc3
dev_expected_stage4_bytes=49807280
dev_expected_stage4_sha256=afb354bbb54ab27fcdd3cd7aca7dcae16f943813fdbc06d5f665fbdaefc6ecc3
dev_expected_std_manifest_sha256=12f2e7fa99a223922f58e2df202cf1b78c71cce9b6a51ff132bf16e450fbb1ce
dev_expected_std_sysroot_bytes=9866
dev_expected_std_sysroot_sha256=ed129645b537a744c2e847ac0152b57e7f30743e289c3eb6957524191f88f182

musl_sysroot=${BLOOD_MUSL_SYSROOT:-/usr}

# The C toolchain and both libcs decide the linked bytes, as the SDK does on macOS.
dev_host_sdk_compute() {
    for dev_need in /usr/bin/clang /usr/bin/ld; do
        [ -x "$dev_need" ] || die "host_sdk: missing $dev_need"
    done
    dev_musl_libc=
    for dev_candidate in "$musl_sysroot/lib/x86_64-linux-musl/libc.a" "$musl_sysroot/lib/libc.a"; do
        if [ -f "$dev_candidate" ]; then dev_musl_libc=$dev_candidate; break; fi
    done
    [ -n "$dev_musl_libc" ] || die "host_sdk: no static musl libc under $musl_sysroot (install musl-dev)"
    dev_glibc=$(/usr/bin/clang -print-file-name=libc.so.6)
    dev_sdk_value="ld=$(/usr/bin/ld --version | head -n 1);glibc=$(sha256_file "$dev_glibc");musl=$(sha256_file "$dev_musl_libc")"
}

artifacts() {
    logfile=$1
    shift
    note "$logfile" sha256sum "$@"
    note "$logfile" file "$@"
}

content_report() {
    note "$log" sh "$root/scripts/bootstrap-elf.sh" inspect "$@"
}

content_identical() {
    run_logged "$log" "$root" cmp "$1" "$2" || die "$1 and $2 differ"
    say "require-identical: PASS $(wc -c < "$1" | tr -d ' ') bytes"
}

apps_report() {
    note "$log" sh "$root/scripts/bootstrap-elf.sh" static "$@"
}
