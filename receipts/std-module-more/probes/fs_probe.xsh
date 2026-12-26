use fs
use bytes
let root = fs.tempdir()?.host_path()?
let f = fp"{root}/f"
f.write("a\nb\nc\n")
let joined = f.read_lines()?.join(",")
print f"lines={joined}"
f.chmod(0o640)
let st1 = fs.stat(f)?
print f"mode={st1.mode.bit_and(0o777)}"
f.truncate(2)
print f"trunc={f.read_text()?}"
f.truncate(6)
print f"trunc2={f.read_text()?.byte_len()}"
let l = fp"{root}/l"
fs.symlink(f, l)
print f"stat-default={fs.stat(l)?.kind}"
print f"stat-follow={fs.stat(l, follow_symlinks: true)?.kind}"
let l2 = fp"{root}/l2"
fs.link(l, l2)
print f"link-kind={fs.stat(l2)?.kind}"
fs.set_times(l, atime_ns: 1000000000, mtime_ns: 2000000000)
let tl = fs.stat(l)?
let tf = fs.stat(l, follow_symlinks: true)?
print f"times={tl.mtime_ns == 2000000000},{tf.mtime_ns == 2000000000}"
let missing = fp"{root}/missing"
test.error_kind(fs.stat(missing), "fs-stat")?
test.error_kind(missing.read_text(), "fs-read")?
test.error_kind(missing.read_bytes(), "fs-read")?
test.error_kind(missing.readlink(), "fs-readlink")?
test.error_kind(missing.chmod(0o600), "fs-chmod")?
test.error_kind(missing.truncate(1), "fs-truncate")?
test.error_kind(fs.set_times(missing, atime_ns: 1, mtime_ns: 2), "fs-set-times")?
test.error_kind(missing.metadata(), "fs-metadata")?
test.error_kind(missing.resolve(), "path-resolve")?
test.error_kind(fs.symlink(f, f), "fs-symlink")?
test.error_kind(fs.link(f, l), "fs-hardlink")?
let bb = bytes.from_text("aGVsbG8=")
print f"b64={bb.utf8()?}"
let ds = "aGVsbG8="
print f"b64dec={ds.base64_decode()?.utf8()?}"
test.error_kind("%%%".base64_decode(), "invalid-base64")?
let six = 6
let three = 3
print f"bits={six.bit_and(three)},{three.bit_or(4)},{six.clear_bits(2)}"
let rec: Record = {b: 2, a: 1}
let keys = rec.keys().join(",")
print f"keys={keys}"
let m: Map[Str] = {b: "2", a: "1", c: "3"}
let mkeys = m.keys().join(",")
print f"mkeys={mkeys}"
print "fs-probe-ok"
