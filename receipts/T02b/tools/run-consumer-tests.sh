#!/bin/sh
# Run the B1 consumer build + test matrix against one stage compiler.
# usage: helpers/run-consumer-tests.sh STAGE LABEL BINARY STD_STORE
set -u
stage=$1; label=$2; bin=$3; store=$4
root=$(CDPATH='' cd -- "$(dirname "$0")/.." && pwd)
cd "$root/consumer" || exit 90
db="$root/app-db-tests-$label"
rm -rf "$db" "$root/app-test-$label"
log="$root/logs/tests-$label.log"
: > "$log"
run() {
  tag=$1; shift
  out="$root/logs/$label-$tag"
  rc=0
  env BLOOD_STD_STORE="$store" BLOOD_OBJ_CACHE=0 "$@" >"$out.json" 2>"$out.err" || rc=$?
  echo "[$tag] rc=$rc cmd: $*" >> "$log"
  [ -s "$out.err" ] && printf '[%s] stderr:\n' "$tag" >> "$log" && sed 's/^/  /' "$out.err" >> "$log"
  return 0
}
run build "$bin" --db "$db" --json build app.main -o "$root/app-test-$label"
rc=0; "$root/app-test-$label" || rc=$?
echo "[run-app] rc=$rc (want 37)" >> "$log"
run test-pass "$bin" --db "$db" --json test src/main_tests.blood
run test-fail "$bin" --db "$db" --json test src/fail_tests.blood
run test-empty "$bin" --db "$db" --json test -k no-such-consumer-test
# build receipt summary and JSON assertions
python3 - "$root" "$label" "$log" <<'PY'
import json,sys,os
root,label,log=sys.argv[1:4]
def j(tag):
    p=os.path.join(root,'logs',f'{label}-{tag}.json')
    try: return json.load(open(p))
    except Exception as e: return {'_parse_error':str(e)}
print('=== summary', label)
for tag in ('build','test-pass','test-fail','test-empty'):
    d=j(tag)
    pick={k:d.get(k) for k in ('route','ok','exit_code','executed','passed','failed','refused','skipped','answers','roots','causes','head','compiler_hash') if k in d}
    print(tag, json.dumps(pick,sort_keys=True))
PY
