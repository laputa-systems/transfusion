use fs
use bytes

let root = fs.tempdir()?
let base = root.host_path()?
let path = fp"{base}/lock"

let held = fs.lock(path)?
assert ! held.shared
let ident = fs.lock_identity(held)?
assert ident.dev >= 0 and ident.ino >= 0
let busy = fs.lock(path, nonblocking: true)
test.error_kind(busy, "fs-lock")
assert busy is Err(is WouldBlock)
assert busy is Err(is HostIo)
let missing = fs.lock(fp"{base}/missing/lock", nonblocking: true)
test.error_kind(missing, "fs-lock")
fs.rewrite_locked(held, bytes.from_text("fence"))?
assert path.read_text()? == "fence"
fs.unlock(held)?
let again = fs.lock(path, nonblocking: true)?
fs.unlock(again)?

let dir = fp"{base}/d"
dir.mkdir()?
let ex = fs.lock(dir)?
assert ex.path == dir
assert fs.lock(dir, shared: true, nonblocking: true) is Err(_)
fs.unlock(ex)?
let s1 = fs.lock(dir, shared: true, nonblocking: true)?
let s2 = fs.lock(dir, shared: true, nonblocking: true)?
assert fs.lock(dir, nonblocking: true) is Err(_)
fs.unlock(s2)?
fs.unlock(s1)?

let victim = fp"{base}/victim"
victim.write("keep")?
let link = fp"{base}/link"
link.symlink(to: p"victim")?
let refused = fs.lock(link)
test.error_kind(refused, "fs-lock")
match refused {
  Err(e) => assert e.errno == 62
  Ok(_) => test.fail("symlink lock")
}
assert victim.read_text()? == "keep"

let shared_file = fp"{base}/shared-file"
shared_file.write("old")?
let sh = fs.lock(shared_file, shared: true)?
test.error_kind(fs.rewrite_locked(sh, b"x"), "fs-lock")
fs.unlock(sh)?
let dlk = fs.lock(dir)?
test.error_kind(fs.rewrite_locked(dlk, b"x"), "fs-lock")
fs.unlock(dlk)?

let rdir = fp"{base}/rdir"
rdir.mkdir()?
let marker = with r = fs.open_root(rdir)? {
  r.write(p"note", "kept")?
  7
}?
assert marker == 7
assert fp"{rdir}/note".read_text()? == "kept"

var scratch = rdir
with t = fs.tempdir()? {
  scratch = t.host_path()?
  t.write(p"note", "x")?
  assert fp"{scratch}/note".exists()?
}
assert scratch != rdir
assert ! scratch.exists()?

let released = with l = fs.lock(fp"{base}/withlock")? { l }?
test.error_kind(fs.unlock(released), "fs-lock", message: "lock handle is not active")
let after = fs.lock(fp"{base}/withlock", nonblocking: true)?
fs.unlock(after)?

var at_defer = false
with r = fs.open_root(rdir)? {
  defer { at_defer = r.exists(p".") ?? false }
}
assert at_defer

proc early(v: Int) -> Result[Int, Error] {
  with l = fs.lock(fp"{base}/early-{v}")? {
    return v
  }
}
assert early(3)? == 3
assert early(4)? == 4

let made = fp"{base}/deep/leaf"
made.mkdir()?
assert fp"{base}/deep".exists()?
test.error_kind(fp"{base}/missing/leaf".mkdir(parents: false), "fs-mkdir")
let one = fp"{base}/one"
one.mkdir(parents: false)?
test.error_kind(one.mkdir(parents: false), "fs-mkdir")
test.error_kind(made.mkdir(parents: false), "fs-mkdir")

match root.close() {
  Ok(_) => ()
  Err(_) => ()
}
print "fs-lock-with-ok"
