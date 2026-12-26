use fs
use diff
let root = fs.tempdir()?.host_path()?
let a = fp"{root}/a.txt"
let b = fp"{root}/b.txt"
a.write("one\ntwo\nthree\n")
b.write("one\nTWO\nthree\n")
let d = diff.unified(a, b, context: 1)?
print f"files={d.files} hunks={d.hunks}"
print f"{d.text}"
let c = fp"{root}/c.txt"
c.write("one\ntwo\nthree\n")
let d0 = diff.unified(a, c)?
print f"same files={d0.files} hunks={d0.hunks}"
print f"{d0.text}"
let e = fp"{root}/e.txt"
e.write("a\nb\nc")
let f = fp"{root}/f.txt"
f.write("a\nX\nc")
let d3 = diff.unified(e, f)?
print f"{d3.text}"
match diff.unified(a, fp"{root}/missing") {
  Ok(_) => print "missing=ok"
  Err(e) => print f"missing-msg={e.message}"
}
test.error_kind(diff.unified(a, fp"{root}/missing"), "diff-read")?
match diff.unified(a, b, context: -1) {
  Ok(_) => print "neg=ok"
  Err(e) => print f"neg-msg={e.message}"
}
test.error_kind(diff.unified(a, b, context: -1), "diff")?
print "diff-probe-ok"
