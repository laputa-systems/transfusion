#!/bin/sh
# Derive Blood's package dependency graph and bootstrap closure from the pristine
# upstream/blood snapshot, verify tools/bootstrap-members.txt against it, and write the
# closure and classification records under provenance/.
#
#   scripts/bootstrap-closure.sh            regenerate provenance/blood-{package-graph,bootstrap-closure,package-classification}.*
#   scripts/bootstrap-closure.sh --verify   verify the committed records and bootstrap-members.txt
#
# No network access; macOS arm64 (aarch64-apple-darwin) campaign pass.
set -eu
LC_ALL=C
export LC_ALL

die() { printf 'closure: %s\n' "$*" >&2; exit 1; }

mode=write
case "${1:-}" in
    '') ;;
    --verify) mode=verify ;;
    *) die "unknown argument: $1" ;;
esac

root=$(CDPATH='' cd -- "$(dirname -- "$0")/.." && pwd)
up=$root/upstream/blood
out=$root/provenance
[ -d "$up" ] || die "missing snapshot: $up"
mkdir -p "$out"

work=$(mktemp -d "${TMPDIR:-/tmp}/transfusion-closure.XXXXXXXX") || die 'cannot create temporary directory'
trap 'rm -rf -- "$work"' 0 HUP INT QUIT TERM

# Workspace members from workspace.blood: std, compiler, pkg/** (recursive), docs, apps/* (one
# level), and the named bench members. Every member holds a package.blood.
{
    echo std/package.blood
    echo compiler/package.blood
    find "$up/pkg" -name package.blood
    echo docs/package.blood
    find "$up/apps" -mindepth 2 -maxdepth 2 -name package.blood
    for member in bench/compress bench/everyday/etl bench/everyday/todobackend bench/everyday/webhook-hub bench/ui bench/wasm/resolver-probe; do
        [ -f "$up/$member/package.blood" ] || die "workspace member $member has no package.blood"
        echo "$member/package.blood"
    done
} | sed "s|^$up/||" | LC_ALL=C sort > "$work/manifests"
[ "$(wc -l < "$work/manifests" | tr -d ' ')" -gt 0 ] || die "no package manifests found"

# Manifest reader: package name and direct workspace `deps` / `test_deps` package names.
# A `Dep { source: ... }` variant is reported so the closure cannot silently depend on a path
# dependency outside the workspace.
cat > "$work/parse.awk" <<'AWK'
function emit(kind, value) { print dir "\t" kind "\t" value }
function handle() {
    if (!saw_package && token == "word" && text == "Package") { saw_package = 1; return }
    if (token == "punct" && text == "{") {
        brace++
        if (saw_package && brace == 1) in_root = 1
        return
    }
    if (token == "punct" && text == "}") { brace--; return }
    if (token == "punct" && text == "[") {
        if (in_root && brace == 1 && bracket == 0 && want_list_open) {
            in_deps = 1
            dep_kind = want_list
            want_list_open = 0
            want_list = ""
        }
        bracket++
        return
    }
    if (token == "punct" && text == "]") {
        bracket--
        if (in_deps && bracket == 0) in_deps = 0
        return
    }
    if (in_deps) {
        if (token == "punct" && text == ":") { if (last_word == "name") want_dep_name = 1; return }
        if (token == "str") {
            if (want_dep_name) { emit(dep_kind, text); want_dep_name = 0; return }
            return
        }
        if (token == "word") {
            if (text == "source") emit(dep_kind "_source", "non-workspace")
            last_word = text
        }
        return
    }
    if (in_root && brace == 1 && bracket == 0) {
        if (token == "word") {
            last_word = text
            return
        }
        if (token == "punct" && text == ":") {
            if (last_word == "name") want_root_name = 1
            else if (last_word == "deps" || last_word == "test_deps") {
                want_list = last_word
                want_list_open = 1
            }
            return
        }
        if (token == "punct" && text == "[") {
            if (want_list_open) {
                in_deps = 1
                dep_kind = want_list
                want_list_open = 0
                want_list = ""
            }
            return
        }
        if (token == "str") {
            if (want_root_name) { emit("name", text); want_root_name = 0; return }
            return
        }
        return
    }
    if (token == "word") last_word = text
}
BEGIN { FS = "" }
{
    line = $0
    if (line ~ /^[[:space:]]*\/\//) next
    len = length(line)
    i = 1
    while (i <= len) {
        c = substr(line, i, 1)
        if (in_str) {
            if (esc) { str = str c; esc = 0; i++; continue }
            if (c == "\\") { esc = 1; i++; continue }
            if (c == "\"") { in_str = 0; token = "str"; text = str; handle(); i++; continue }
            str = str c
            i++
            continue
        }
        if (c == "/" && i < len && substr(line, i + 1, 1) == "/") break
        if (c == "\"") { in_str = 1; str = ""; esc = 0; i++; continue }
        if (c ~ /[A-Za-z0-9_]/) {
            j = i
            while (j <= len && substr(line, j, 1) ~ /[A-Za-z0-9_]/) j++
            token = "word"
            text = substr(line, i, j - i)
            handle()
            i = j
            continue
        }
        if (c ~ /[[:space:]]/) { i++; continue }
        token = "punct"
        text = c
        handle()
        i++
    }
}
BEGINFILE {
    saw_package = 0; in_root = 0; brace = 0; bracket = 0; in_deps = 0
    want_root_name = 0; want_dep_name = 0; want_list = ""; want_list_open = 0
    last_word = ""; in_str = 0; str = ""; esc = 0
}
AWK

: > "$work/edges"
while IFS= read -r manifest; do
    dir=${manifest%/package.blood}
    awk -v dir="$dir" -f "$work/parse.awk" "$up/$manifest" >> "$work/edges" || die "cannot parse $manifest"
done < "$work/manifests"

if grep -q '_source	non-workspace' "$work/edges"; then
    die "a workspace package manifest has a non-workspace Dep source"
fi

awk -F '\t' '$2 == "name" { print $1 "\t" $3 }' "$work/edges" | LC_ALL=C sort > "$work/defs"
awk -F '\t' '$2 == "deps" { print $1 "\t" $3 }' "$work/edges" | LC_ALL=C sort > "$work/deps"
awk -F '\t' '$2 == "test_deps" { print $1 "\t" $3 }' "$work/edges" | LC_ALL=C sort > "$work/test_deps"

# Every manifest declares exactly one name; names are unique across the workspace.
[ "$(wc -l < "$work/defs" | tr -d ' ')" = "$(wc -l < "$work/manifests" | tr -d ' ')" ] ||
    die "every manifest must declare exactly one package name ($(wc -l < "$work/defs") names for $(wc -l < "$work/manifests") manifests)"
if [ "$(awk '{ print $2 }' "$work/defs" | LC_ALL=C sort | uniq -d | wc -l)" -ne 0 ]; then
    die "duplicate package name across workspace manifests"
fi

# Resolve dep package names to workspace directories; fail on missing names.
resolve() { # kind file
    awk -F '\t' -v defs="$work/defs" -v kind="$1" -v src="$2" '
        BEGIN { while ((getline l < defs) > 0) { split(l, a, "\t"); dir_of[a[2]] = a[1] } }
        {
            dir = $1; dep = $2
            if (!(dep in dir_of)) {
                print "closure: " kind " dependency " dep " of " dir " is not a workspace package" > "/dev/stderr"
                failed = 1
                exit 1
            }
            print dir "\t" dep "\t" dir_of[dep] "\t" kind
        }
        END { if (failed) exit 1 }
    ' "$2"
}
{ resolve deps "$work/deps" && resolve test_deps "$work/test_deps"; } > "$work/dep_resolved" ||
    die "unresolved dependency"

# Package graph record: one row per edge, plus one row per package with no edges.
{
    printf '#dir\tpackage\tdep_package\tdep_dir\tkind\n'
    awk -F '\t' '
        FILENAME == ARGV[1] { name[$1] = $2; next }
        {
            print $1 "\t" name[$1] "\t" $2 "\t" $3 "\t" $4
            has[$1] = 1
        }
        END {
            for (dir in name) if (!(dir in has)) print dir "\t" name[dir] "\t" "-" "\t" "-" "\t" "none"
        }
    ' "$work/defs" "$work/dep_resolved" | LC_ALL=C sort -t "$(printf '\t')" -k1,1 -k3,3
} > "$out/blood-package-graph.tsv"

# Transitive workspace deps closure of compiler/package.blood (tools/kaizen-check rule):
# std, compiler, then sorted pkg/* dirs.
awk -F '\t' '
    FILENAME == ARGV[1] { name[$1] = $2; next }
    FILENAME == ARGV[2] { if ($4 == "deps") { dep_dir[$1, ++n[$1]] = $3 }; next }
    {
        dir = $1
        seen[dir] = 1
        for (i = 1; i <= n[dir]; i++) {
            d = dep_dir[dir, i]
            if (!(d in seen)) { seen[d] = 1; queue[++tail] = d }
        }
    }
    END {
        seen["compiler"] = 1
        queue[++tail] = "compiler"
        # Process newly discovered dirs until the queue is empty.
        for (head = 1; head <= tail; head++) {
            cur = queue[head]
            for (i = 1; i <= n[cur]; i++) {
                d = dep_dir[cur, i]
                if (!(d in seen)) { seen[d] = 1; queue[++tail] = d }
            }
        }
        seen["std"] = 1
        for (d in seen) print d
    }
' "$work/defs" "$work/dep_resolved" | LC_ALL=C sort > "$work/closure_dirs"
grep -Ev '^[[:space:]]*(#|$)' "$up/tools/bootstrap-members.txt" | LC_ALL=C sort > "$work/members_raw"
{
    grep -x 'std' "$work/members_raw" || true
    grep -x 'compiler' "$work/members_raw" || true
    grep -Ev '^(std|compiler)$' "$work/members_raw" || true
} > "$work/members_listed"

{
    printf 'std\ncompiler\n'
    awk '$1 != "std" && $1 != "compiler"' "$work/closure_dirs" | LC_ALL=C sort
} > "$work/closure_want"

{
    printf '#package\tdir\tdep_package\tdep_dir\n'
    awk -F '\t' '
        FILENAME == ARGV[1] { name[$1] = $2; next }
        FILENAME == ARGV[2] { in_closure[$1] = 1; next }
        $5 == "deps" && ($1 in in_closure) && ($4 in in_closure) {
            print name[$1] "\t" $1 "\t" $3 "\t" $4
        }
    ' "$work/defs" "$work/closure_dirs" "$out/blood-package-graph.tsv" | LC_ALL=C sort
} > "$out/blood-bootstrap-edges.tsv"

verified=false
if cmp -s "$work/members_listed" "$work/closure_want"; then
    verified=true
fi

if [ "$mode" = verify ]; then
    [ "$verified" = true ] || die "closure derived from package manifests differs from tools/bootstrap-members.txt"
    for record in blood-bootstrap-edges.tsv blood-package-graph.tsv blood-bootstrap-closure.json blood-package-classification.tsv; do
        [ -f "$out/$record" ] || die "missing provenance/$record"
    done
    printf 'closure: verified bootstrap closure (%s packages) matches tools/bootstrap-members.txt\n' \
        "$(wc -l < "$work/closure_want" | tr -d ' ')"
    exit 0
fi
[ "$verified" = true ] ||
    die "derived bootstrap closure differs from tools/bootstrap-members.txt:
$(diff -u "$work/members_listed" "$work/closure_want" || true)"

sha256_file() {
    if command -v shasum >/dev/null 2>&1; then
        shasum -a 256 -- "$1" | awk '{print $1}'
    else
        sha256sum -- "$1" | awk '{print $1}'
    fi
}

# Roadmap donor-map roots: package and app directories named in the prescriptive donor table.
cat > "$work/donor_roots" <<'EOF'
pkg/syntax
pkg/grammar
pkg/walk
pkg/watch
pkg/pty
pkg/yaml
pkg/toml
pkg/csv
pkg/config
pkg/regex
pkg/diff
pkg/trie
pkg/time
pkg/decimal
pkg/rational
pkg/uint
pkg/xz
pkg/tar
pkg/zip
pkg/lz4
pkg/brotli
pkg/snappy
pkg/bsqlite
pkg/sql
pkg/http
pkg/tls
pkg/quic
pkg/jsonrpc
pkg/grpc
pkg/proto
pkg/abi
pkg/binfmt
pkg/terminal
pkg/vt
pkg/tui
pkg/verify
apps/bjq
apps/btoml
apps/bcsv
apps/bgrep
apps/bdiff
apps/bsed
apps/bawk2
apps/bhash
apps/bfd
apps/bsqlite
apps/bterm
apps/bdev
apps/bjq
EOF
LC_ALL=C sort -u "$work/donor_roots" > "$work/donor_roots_sorted"

# Transitive workspace deps closure of the donor roots.
awk -F '\t' '
    FILENAME == ARGV[1] { root[$1] = 1; next }
    FILENAME == ARGV[2] { if ($5 == "deps") { dep_name[$1, ++n[$1]] = $4 }; next }
    {
        dirs[$1] = 1
    }
    END {
        for (d in root) if (d in dirs) seen[d] = 1
        changed = 1
        while (changed) {
            changed = 0
            for (d in seen) {
                for (i = 1; i <= n[d]; i++) {
                    t = dep_name[d, i]
                    if (!(t in seen)) { seen[t] = 1; changed = 1 }
                }
            }
        }
        for (d in seen) print d
    }
' "$work/donor_roots_sorted" "$out/blood-package-graph.tsv" "$work/defs" | LC_ALL=C sort > "$work/donor_closure"

{
    printf '#path\tclass\treason\n'
    awk -F '\t' -v closure="$work/closure_want" -v donor_direct="$work/donor_roots_sorted" -v donor_closure="$work/donor_closure" '
        BEGIN {
            while ((getline l < closure) > 0) boot[l] = 1
            while ((getline l < donor_direct) > 0) direct[l] = 1
            while ((getline l < donor_closure) > 0) donor[l] = 1
        }
        {
            path = $1
            dir = path
            sub(/\/package\.blood$/, "", dir)
            if (dir in boot) {
                cls = "bootstrap closure"
                why = "transitive compiler deps closure (tools/bootstrap-members.txt); B0/B1 qualification scope"
            } else if (dir in direct) {
                cls = "optional donor"
                why = "named in the roadmap donor map; not compiled or qualified in this pass"
            } else if (dir in donor) {
                cls = "optional donor"
                why = "transitive workspace dependency of a roadmap-named donor; not compiled or qualified in this pass"
            } else {
                cls = "unrelated retained source"
                why = "retained pristine in the snapshot; not a required qualification surface unless a dependency or consumer proves otherwise"
            }
            print path "\t" cls "\t" why
        }
    ' "$work/manifests" | LC_ALL=C sort -t "$(printf '\t')" -k1,1
} > "$out/blood-package-classification.tsv"

{
    printf '{\n'
    printf '  "schema": 1,\n'
    printf '  "target": "aarch64-apple-darwin",\n'
    printf '  "source_commit": "8b39d92952b9cbf980d6fa9e0684d8e3df0d76fe",\n'
    printf '  "source_tree": "e433279a5724ed89b2e9dec4590b3aa63919412c",\n'
    printf '  "manifest": "upstream/blood/tools/bootstrap-members.txt",\n'
    printf '  "derived_from": "workspace package.blood direct deps closure of compiler/package.blood plus std (tools/kaizen-check rule)",\n'
    printf '  "matches_manifest": %s,\n' "$verified"
    printf '  "closure": [\n'
    awk 'BEGIN { n = 0 } { n++; printf "%s    \"%s\"", (n > 1 ? ",\n" : ""), $0 } END { printf "\n" }' "$work/closure_want"
    printf '  ],\n'
    printf '  "listed_in_manifest": [\n'
    awk 'BEGIN { n = 0 } { n++; printf "%s    \"%s\"", (n > 1 ? ",\n" : ""), $0 } END { printf "\n" }' "$work/members_listed"
    printf '  ],\n'
    printf '  "edges": [\n'
    awk 'BEGIN { n = 0 } NR > 1 { n++; printf "%s    {\"package\": \"%s\", \"dir\": \"%s\", \"dep_package\": \"%s\", \"dep_dir\": \"%s\"}", (n > 1 ? ",\n" : ""), $1, $2, $3, $4 } END { printf "\n" }' "$out/blood-bootstrap-edges.tsv"
    printf '  ],\n'
    printf '  "classes": {\n'
    printf '    "bootstrap closure": "std, compiler and the transitive workspace deps of compiler/package.blood; the B0/B1 qualification scope",\n'
    printf '    "required XSH closure": "none promoted yet; frozen by T03b from native reference outcomes",\n'
    printf '    "optional donor": "packages and apps named in the roadmap donor map and their workspace dependency closure; retained unmodified, not qualified in this pass",\n'
    printf '    "unrelated retained source": "remaining workspace members; retained pristine, never a blocking admission gate"\n'
    printf '  },\n'
    printf '  "records": {\n'
    printf '    "package_graph": {"path": "provenance/blood-package-graph.tsv", "sha256": "%s"},\n' "$(sha256_file "$out/blood-package-graph.tsv")"
    printf '    "bootstrap_edges": {"path": "provenance/blood-bootstrap-edges.tsv", "sha256": "%s"},\n' "$(sha256_file "$out/blood-bootstrap-edges.tsv")"
    printf '    "classification": {"path": "provenance/blood-package-classification.tsv", "sha256": "%s"}\n' "$(sha256_file "$out/blood-package-classification.tsv")"
    printf '  }\n'
    printf '}\n'
} > "$out/blood-bootstrap-closure.json"

printf 'closure: wrote provenance/blood-{package-graph.tsv,package-classification.tsv,bootstrap-closure.json} (%s packages in bootstrap closure, manifest match)\n' \
    "$(wc -l < "$work/closure_want" | tr -d ' ')"
