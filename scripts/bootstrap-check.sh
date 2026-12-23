#!/bin/sh
# Verify the repository bootstrap contract without network access:
#   - vendored Buildlib launcher and lock hashes match the approved pins;
#   - buildlib.toml and build.xsh are present;
#   - locks/blood.json carries the pinned source, seed and bootstrap identities;
#   - upstream/blood matches the pristine source manifest (file set, digests, executable bits);
#   - a cached seed archive, when present, matches its locked byte size and SHA-256;
#   - no seed archive or isolated store is tracked by Git.
set -eu
LC_ALL=C
export LC_ALL

root=$(CDPATH='' cd -- "$(dirname -- "$0")/.." && pwd)
failures=0

pass() { printf 'check: PASS %s\n' "$*"; }
fail() { printf 'check: FAIL %s\n' "$*" >&2; failures=$((failures + 1)); }
die() { printf 'check: ERROR %s\n' "$*" >&2; exit 1; }

sha256_file() {
    if command -v shasum >/dev/null 2>&1; then
        shasum -a 256 -- "$1" | awk '{print $1}'
    elif command -v sha256sum >/dev/null 2>&1; then
        sha256sum -- "$1" | awk '{print $1}'
    else
        die 'need shasum or sha256sum'
    fi
}

expect_file_sha() {
    file=$root/$1 expected=$2
    if [ ! -f "$file" ] || [ -L "$file" ]; then
        fail "$1 is missing or a symlink"
        return
    fi
    actual=$(sha256_file "$file")
    if [ "$actual" = "$expected" ]; then
        pass "$1 sha256 $actual"
    else
        fail "$1 sha256 $actual, expected $expected"
    fi
}

expect_file_sha bootstrap/buildlib-tasks 414f5b44ba6c546fa7b5490f00bda1b2198b6ea308f6e2005bf01531ba4fd3ad
expect_file_sha bootstrap/buildlib-tasks.lock 8ac4c5801165e46c56bce9bf444c9766c7e57cafd14c6550edfbcd1b5cc0d345

for file in buildlib.toml build.xsh Makefile locks/blood.json provenance/blood-source.json \
            provenance/blood-source.manifest.tsv provenance/blood-source.sha256 \
            provenance/blood-source.executable.txt provenance/blood-notices.md \
            receipts/T00/README.md receipts/T01/README.md; do
    if [ -f "$root/$file" ] && [ ! -L "$root/$file" ]; then
        pass "$file present"
    else
        fail "$file is missing or a symlink"
    fi
done

if [ -f "$root/locks/blood.json" ] && [ ! -L "$root/locks/blood.json" ]; then
    lock=$root/locks/blood.json
    while IFS= read -r needle; do
        case "$needle" in ''|'#'*) continue ;; esac
        if grep -Fq -- "$needle" "$lock"; then
            pass "locks/blood.json pins $needle"
        else
            fail "locks/blood.json is missing $needle"
        fi
    done <<'EOF'
"commit": "06a10fe07f89afd88bc2e7619cfab16b74f80ce7"
"tree": "daf01859ab6254bdf7c78f3d1af015a462da1a2e"
"tag": "v0.0.19"
"archive_size": 121604720
"archive_sha256": "7cbb55dae59d7224e2d1fb1c6a204a4d360105c258f7a8a0e463637ced922128"
"xsh_archive_sha256": "8d13add50dd03f00334c9830f4a6b30641ebfb82aa6c59693b7cbad0878764d0"
EOF
fi

if [ -f "$root/upstream/blood/package.blood" ] && [ ! -L "$root/upstream/blood/package.blood" ]; then
    manifest=$root/provenance/blood-source.manifest.tsv
    exec_list=$root/provenance/blood-source.executable.txt
    if [ -f "$manifest" ]; then
        digests_ok=0
        if command -v sha256sum >/dev/null 2>&1; then
            (cd "$root/upstream/blood" && sha256sum --quiet -c "$root/provenance/blood-source.sha256") && digests_ok=1
        elif command -v shasum >/dev/null 2>&1; then
            (cd "$root/upstream/blood" && shasum -a 256 --status -c "$root/provenance/blood-source.sha256") && digests_ok=1
        else
            die 'need shasum or sha256sum'
        fi
        if [ "$digests_ok" -eq 1 ]; then
            pass "upstream/blood matches provenance/blood-source.sha256"
        else
            fail "upstream/blood digests differ from provenance/blood-source.sha256"
        fi
        expected=$(awk -F '\t' '!/^#/ { print $1 }' "$manifest" | LC_ALL=C sort)
        actual=$(cd "$root/upstream/blood" && find . -type f -print | sed 's|^\./||' | LC_ALL=C sort)
        if [ "$expected" = "$actual" ]; then
            pass "upstream/blood file set matches provenance/blood-source.manifest.tsv ($(printf '%s\n' "$actual" | wc -l | tr -d ' ') files)"
        else
            fail "upstream/blood file set differs from the source manifest"
        fi
        actual_exec=$(cd "$root/upstream/blood" && find . -type f \( -perm -0100 -o -perm -0010 -o -perm -0001 \) -print | sed 's|^\./||' | LC_ALL=C sort)
        expected_exec=$(LC_ALL=C sort "$exec_list")
        if [ "$expected_exec" = "$actual_exec" ]; then
            pass "upstream/blood executable bits match provenance/blood-source.executable.txt"
        else
            fail "upstream/blood executable bits differ from provenance/blood-source.executable.txt"
        fi
    else
        fail "provenance/blood-source.manifest.tsv is missing"
    fi
else
    fail "upstream/blood/package.blood is missing or a symlink"
fi

cache=${TRANSFUSION_CACHE:-$root/.work/cache}
seed=$cache/seed/blood-0.0.19-macos-arm64.tar.gz
if [ -f "$seed" ] && [ ! -L "$seed" ]; then
    bytes=$(wc -c < "$seed" | tr -d ' ')
    digest=$(sha256_file "$seed")
    if [ "$bytes" = 121604720 ] && [ "$digest" = 7cbb55dae59d7224e2d1fb1c6a204a4d360105c258f7a8a0e463637ced922128 ]; then
        pass "cached seed archive $seed matches pinned size and SHA-256"
    else
        fail "cached seed archive $seed has size $bytes sha256 $digest"
    fi
else
    printf 'check: NOTE seed archive not cached at %s (acquire explicitly with bootstrap/acquire)\n' "$seed"
fi

if [ -d "$root/.git" ]; then
    if git -C "$root" ls-files | grep -Eq '(^|/)blood-0\.0\.19-macos-arm64\.tar\.gz$|^\.work/'; then
        fail "a seed archive or isolated store path is tracked by Git"
    else
        pass "no seed archive or .work store path is tracked by Git"
    fi
fi

if [ "$failures" -eq 0 ]; then
    printf 'check: OK\n'
    exit 0
fi
printf 'check: %s failure(s)\n' "$failures" >&2
exit 1
