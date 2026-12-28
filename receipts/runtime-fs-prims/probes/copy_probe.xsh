let root = fp"<WT>/.work/tmp/probe/run3"
let src = fp"{root}/src"
src.write("hello", mode: 0o640)
let dst = fp"{root}/dst"
match fs.copy_file(src, dst) {
  Ok(v) => print f"default=ok bytes={v.bytes} holes={v.hole_bytes} method={v.method} replaced={v.destination_replaced} reflink_null={v.reflink_error == null} offload_null={v.offload_error == null}",
  Err(f) => print f"default=err {f.message} {f.errno ?? -1}",
}
match fs.copy_file(src, dst) {
  Ok(v) => print f"existing=ok bytes={v.bytes} holes={v.hole_bytes} method={v.method} replaced={v.destination_replaced}",
  Err(f) => print f"existing=err {f.message}",
}
match fs.copy_file(src, fp"{root}/auto-new", reflink: "auto") {
  Ok(v) => print f"auto_new=ok method={v.method} reflink_null={v.reflink_error == null}",
  Err(f) => print f"auto_new=err {f.message} {f.errno ?? -1}",
}
match fs.copy_file(src, fp"{root}/always-new", reflink: "always") {
  Ok(v) => print f"always_new=ok method={v.method} bytes={v.bytes}",
  Err(f) => print f"always_new=err {f.message} {f.errno ?? -1}",
}
match fs.copy_file(src, dst, reflink: "auto") {
  Ok(v) => print f"auto_existing=ok method={v.method} same={v.method}",
  Err(f) => print f"auto_existing=err {f.message}",
}
match fs.copy_file(src, fp"{root}/sparse", sparse: "always", reflink: "never") {
  Ok(v) => print f"sparse_always=ok bytes={v.bytes} holes={v.hole_bytes} method={v.method}",
  Err(f) => print f"sparse_always=err {f.message}",
}
match fs.copy_file(src, dst, overwrite: false) {
  Ok(_) => print "exclusive=ok",
  Err(f) => print f"exclusive=err errno={f.errno ?? -1}",
}
match fs.copy_file(src, src) {
  Ok(_) => print "same=ok",
  Err(f) => print f"same=err errno_null={f.errno == null}",
}
let zero = fp"{root}/zero"
zero.write(bytes.zero(8192)?)
match fs.copy_file(zero, fp"{root}/zeros-sparse", sparse: "always", reflink: "never") {
  Ok(v) => print f"zeros_sparse=ok holes={v.hole_bytes}",
  Err(f) => print f"zeros_sparse=err {f.message}",
}
let fifo = fp"{root}/fifo"
fs.mknod(fifo, "fifo", 0o600)
match fs.copy_file(fifo, fifo) {
  Ok(_) => print "same_fifo=ok",
  Err(f) => print f"same_fifo=err",
}
match fs.copy_file(fp"{root}/missing", fp"{root}/out") {
  Ok(_) => print "missing=ok",
  Err(f) => print f"missing=err errno={f.errno ?? -1}",
}
match fs.copy_file(p"/dev/null", fp"{root}/empty") {
  Ok(v) => print f"dev_null=ok bytes={v.bytes} method={v.method}",
  Err(f) => print f"dev_null=err {f.message}",
}
match fs.copy_file(p"/dev/null", fp"{root}/dev-out", reflink: "always") {
  Ok(v) => print f"reflink_dev=ok method={v.method}",
  Err(f) => print f"reflink_dev=err errno={f.errno ?? -1}",
}
let flagged = fp"{root}/flagged"
flagged.write("flagged")
let _ = run.capture --text /usr/bin/chflags hidden $flagged
match fs.copy_file(flagged, fp"{root}/flagged-auto", reflink: "auto") {
  Ok(v) => print f"flagged_auto=ok method={v.method} reflink_null={v.reflink_error == null}",
  Err(f) => print f"flagged_auto=err {f.message}",
}
match fs.copy_file(flagged, fp"{root}/flagged-always", reflink: "always") {
  Ok(v) => print f"flagged_always=ok method={v.method}",
  Err(f) => print f"flagged_always=err errno={f.errno ?? -1}",
}
let _ = run.capture --text /usr/bin/chflags 0 $flagged
let xsrc = fp"{root}/xsrc"
xsrc.write("xattr bytes", mode: 0o640)
fs.xattr_set(xsrc, "user.xsh_probe", b"v")
match fs.copy_file(xsrc, fp"{root}/xclone", reflink: "always") {
  Ok(v) => print f"xattr_clone=ok method={v.method}",
  Err(f) => print f"xattr_clone=err {f.message}",
}
if let Ok(names) = fs.xattr_list(fp"{root}/xclone") { print f"xattr_len={names.len()}" }
print f"xsrc_mode={fs.stat(xsrc)?.mode.bit_and(0o777)}"
print f"xclone_mode={fs.stat(fp"{root}/xclone")?.mode.bit_and(0o777)}"
