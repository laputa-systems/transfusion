#!/bin/sh
# Candidate corpus smoke: run the admitted vendored corpus slices with the old
# qualified compiler entry and the candidate stage4 on identical copied fixtures.
set -u
WT=$(cd "$(dirname "$0")/../../.." && pwd) || exit 1
CAND=$WT/.work/candidate
CORPUS=$WT/corpus/blood/vendor
OUT=$CAND/logs/corpus-smoke
SCRATCH=$CAND/corpus-smoke
OLD_ENTRY=<REPO>/.work/cache/devbuild/entries/c580e06dc39b6550c04071477f3f0db493c24fd50b55a7bf7194e15fa868c770
OLD_STD=$WT/.work/chain/dev-std-store
NEW_STAGE4=$CAND/chain/stage4
NEW_STD=$CAND/chain/std-store-stage3
PROFILE_TEMPLATE=$CAND/tmp/sandbox.sb.template

rm -rf "$OUT" "$SCRATCH"
mkdir -p "$OUT" "$SCRATCH"

cat > "$PROFILE_TEMPLATE" <<'EOF'
(version 1)
(allow default)
(deny network*)
(deny file-write*)
(allow file-write* (subpath "WORK"))
(allow file-write* (literal "/dev/null"))
(allow file-write* (literal "/dev/tty"))
(allow file-write* (literal "/dev/dtracehelper"))
(allow file-write* (literal "/dev/ptmx"))
(allow file-write* (regex #"^/dev/ttys[0-9]+$"))
EOF

slice_dir() {
    case "$1" in
        uq) echo "$CORPUS/kaumnen/uq" ;;
        bjsonpath) echo "$CORPUS/vedantdadhich21/bjsonpath" ;;
        bson) echo "$CORPUS/infinitytmbots/bson.blood" ;;
        jsonschema) echo "$CORPUS/Hebilicious/jsonschema-blood" ;;
        bproc) echo "$CORPUS/maria-rcks/bproc" ;;
        blood-pdf) echo "$CORPUS/luisfelipeluis49/blood-pdf" ;;
    esac
}

tree_digest() {
    (cd "$1" && find . -type f | LC_ALL=C sort | while IFS= read -r f; do shasum -a 256 "$f"; done | shasum -a 256 | awk '{print $1}')
}

old_stage4=$OLD_ENTRY/stage4

{
    printf 'compiler\tproject\tverb\trc\tok\tpassed\tfailed\tpicked\tdetail\n'
} > "$OUT/summary.tsv"

{
    printf 'compiler\tstage4_sha256\tstd_store_sysroot_sha256\tstd_store_manifest_sha256\n'
    printf 'old\t%s\t%s\t%s\n' \
        "$(shasum -a 256 "$old_stage4" | awk '{print $1}')" \
        "$(shasum -a 256 "$OLD_STD/sysroot.k2" | awk '{print $1}')" \
        "$(cd "$OLD_STD" && find . -type f | LC_ALL=C sort | while IFS= read -r f; do shasum -a 256 "$f"; done | shasum -a 256 | awk '{print $1}')"
    printf 'candidate\t%s\t%s\t%s\n' \
        "$(shasum -a 256 "$NEW_STAGE4" | awk '{print $1}')" \
        "$(shasum -a 256 "$NEW_STD/sysroot.k2" | awk '{print $1}')" \
        "$(cd "$NEW_STD" && find . -type f | LC_ALL=C sort | while IFS= read -r f; do shasum -a 256 "$f"; done | shasum -a 256 | awk '{print $1}')"
} > "$OUT/compilers.tsv"

for project in uq bjsonpath bson jsonschema bproc blood-pdf; do
    src=$(slice_dir "$project")
    digest=$(tree_digest "$src")
    printf '%s\t%s\n' "$project" "$digest" >> "$OUT/sources.tsv"
    for compiler in old candidate; do
        case "$compiler" in
            old) stage4=$old_stage4; stdsrc=$OLD_STD ;;
            candidate) stage4=$NEW_STAGE4; stdsrc=$NEW_STD ;;
        esac
        work=$SCRATCH/$compiler/$project
        mkdir -p "$work/db" "$work/home" "$work/tmp" "$work/cache/pkg" "$work/cache/xdg" "$work/cache/clang" "$work/work"
        cp -R -c "$src" "$work/src" 2>/dev/null || cp -R "$src" "$work/src"
        cp -R -c "$stdsrc" "$work/std-store" 2>/dev/null || cp -R "$stdsrc" "$work/std-store"
        chmod -R u+w "$work/std-store"
        sed "s|WORK|$work|" "$PROFILE_TEMPLATE" > "$work/sandbox.sb"
        for verb in check test; do
            start=$(date +%s)
            (
                cd "$work/src" && env \
                    PATH=/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin \
                    HOME="$work/home" TMPDIR="$work/tmp" USER=corpus LOGNAME=corpus LANG=C LC_ALL=C \
                    BLOOD_STD_STORE="$work/std-store" BLOOD_OBJ_CACHE=0 BLOOD_OFFLINE=1 \
                    BLOOD_TOOLCHAIN=local BLOOD_TOOLCHAIN_AUTO=0 BLOOD_COLOR=never \
                    BLOOD_PKG_CACHE="$work/cache/pkg" XDG_CACHE_HOME="$work/cache/xdg" \
                    CLANG_MODULE_CACHE_PATH="$work/cache/clang" BLOOD_TEST_COHORT=0 \
                    /usr/bin/sandbox-exec -f "$work/sandbox.sb" \
                    "$stage4" --db "$work/db/$verb.db" --json "$verb" \
                    > "$OUT/$compiler-$project-$verb.json" 2> "$OUT/$compiler-$project-$verb.err"
            )
            rc=$?
            elapsed=$(( $(date +%s) - start ))
            printf '%s\t%s\t%s\trc=%s\telapsed=%ss\n' "$compiler" "$project" "$verb" "$rc" "$elapsed" >> "$OUT/timing.tsv"
            python3 - "$OUT/$compiler-$project-$verb.json" "$OUT/$compiler-$project-$verb.err" "$compiler" "$project" "$verb" "$rc" >> "$OUT/detail.txt" <<'PY'
import json, sys
path, errpath, compiler, project, verb, rc = sys.argv[1:]
try:
    d = json.load(open(path))
except Exception as exc:
    print("%s\t%s\t%s\t%s\tno-json\t-\t-\t-\t%s" % (compiler, project, verb, rc, exc))
else:
    detail = ""
    fails = d.get("failures") or d.get("failed_cases") or []
    if isinstance(fails, list):
        for f in fails[:2]:
            if isinstance(f, dict):
                detail += (f.get("detail") or f.get("message") or str(f)) + "; "
    if not detail and verb == "test":
        for c in d.get("choices", []) or []:
            obs = c.get("observation") or {}
            if obs.get("detail"):
                detail += str(obs.get("detail")).replace("\n", " ")[:240] + "; "
    if not detail and verb == "check":
        for diag in (d.get("diagnostics") or [])[:2]:
            detail += str(diag)[:240] + "; "
    if not detail:
        err = open(errpath, errors="replace").read().strip().replace("\n", " ")[:240]
        detail = err
    print("%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s" % (
        compiler, project, verb, rc, d.get("ok"), d.get("passed", "-"),
        d.get("failed", "-"), d.get("picked", d.get("records", "-")),
        detail.replace("\t", " ").strip()))
PY
        done
    done
done
python3 - "$OUT" <<'PY'
import sys, json, os
out = sys.argv[1]
rows = []
for doc in ("detail.txt", "timing.tsv"):
    p = os.path.join(out, doc)
    if os.path.exists(p):
        print("== %s" % doc)
        print(open(p).read())
PY
