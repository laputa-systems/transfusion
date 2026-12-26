use mime
use json
let missing = {mime: "missing", exts: ["missing"]}
let gz = json.encode(mime.lookup_ext(".GZ") ?? missing)?
print f"gz={gz}"
let empty = ""
print f"none={mime.lookup_ext(empty) == null}"
let pv = json.encode(mime.lookup_path(p"a/b/package.tgz") ?? missing)?
print f"path={pv}"
print f"pathnone={mime.lookup_path(p"dir.d/file") == null}"
let parsed = mime.parse("Text/Plain; Charset=UTF-8; name=\"a b\"")?
let pr = json.encode(parsed.params)?
print f"type={parsed.type} params={pr}"
match mime.parse("not a media type") {
  Ok(_) => print "bad=ok"
  Err(e) => print f"bad-msg={e.message}"
}
test.error_kind(mime.parse("not a media type"), "mime-parse")?
print "mime-probe-ok"
