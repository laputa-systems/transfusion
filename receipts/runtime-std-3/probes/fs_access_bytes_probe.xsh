use fs
use bytes
use applet

let m1 = fs.umask()?
let m2 = fs.umask()?
assert m1 == m2 and m1 >= 0 and m1 <= 0o777

let root = fs.tempdir()?
let base = root.host_path()?
let file = fp"{base}/file"
file.write("content", mode: 0o600)?
assert fs.access(file)?
assert fs.access(file, read: true, write: true)?
assert ! fs.access(file, execute: true)?
assert ! fs.access(file, read: true, execute: true)?
file.chmod(0o700)?
assert fs.access(file, read: true, write: true, execute: true)?
file.chmod(0o400)?
assert fs.access(file, read: true)?
if applet.current_euid() != 0 {
  assert ! fs.access(file, write: true)?
  assert ! fs.access(file, read: true, write: true)?
}
assert fs.access(base)?
assert fs.access(base, execute: true)?
let link = fp"{base}/link"
link.symlink(to: p"file")?
assert fs.access(link, read: true)?
assert ! fs.access(link, execute: true)?
assert fs.access(link, follow_symlinks: false)?
let dangling = fp"{base}/dangling"
dangling.symlink(to: p"missing")?
assert fs.access(dangling, follow_symlinks: false)?
test.error_kind(fs.access(dangling), "fs-access")
test.error_kind(fs.access(fp"{base}/missing"), "fs-access")
let below = fs.access(fp"{file}/child")
test.error_kind(below, "fs-access")
match below {
  Err(e) => assert e.errno == 20
  Ok(_) => test.fail("below file")
}

let bf = fp"{base}/bytes-file"
bf.write("abcdef")?
assert bytes.read_at(bf, 0, 4)? == b"abcd"
assert bytes.read_at(bf, 2, 3)? == b"cde"
bytes.resize(bf, 9)?
assert bytes.read_at(bf, 0, 9)? == b"abcdef\0\0\0"
assert bytes.zero_at(bf, 2, 2)? == 2
assert bytes.read_at(bf, 0, 9)? == b"ab\0\0ef\0\0\0"
test.error_kind(bytes.read_at(bf, 0 - 1, 1), "bytes-read-at")
test.error_kind(bytes.read_at(bf, 0, 0 - 1), "bytes-read-at")
test.error_kind(bytes.read_at(fp"{base}/missing", 0, 1), "bytes-read-at")
test.error_kind(bytes.read_at(bf, 0, 100), "bytes-read-at")
test.error_kind(bytes.zero_at(bf, 0 - 1, 1), "bytes-zero-at")
let zf = fp"{base}/zero-file"
assert bytes.zero_at(zf, 2, 3, create: true)? == 3
assert zf.read_bytes()? == b"\0\0\0\0\0"
let slink = fp"{base}/bytes-link"
slink.symlink(to: p"bytes-file")?
assert bytes.read_at(slink, 0, 2, regular: true)? == b"ab"
assert bytes.read_at(p"/dev/null", 0, 1, regular: true) is Err(_)
assert bytes.zero_at(p"/dev/null", 0, 1, regular: true) is Err(_)
let fifo = fp"{base}/fifo"
fs.mkfifo(fifo, mode: 0o600)?
assert bytes.read_at(fifo, 0, 1, regular: true) is Err(_)

match root.close() {
  Ok(_) => ()
  Err(_) => ()
}
print "fs-access-bytes-ok"
