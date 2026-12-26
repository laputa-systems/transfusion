use fs
let parent = fs.tempdir()?.host_path()?
let r = fs.tempdir_in(parent)?
let rp = r.host_path()?
let rmode = fs.stat(rp)?.mode.bit_and(0o777)
print f"mode={rmode}"
r.write(p"chunk", "data")?
r.chmod(p"chunk", 0o600)?
let cpath = fp"{rp}/chunk"
let cmode = fs.stat(cpath)?.mode.bit_and(0o777)
print f"chunk-mode={cmode}"
let rv = r.read_text(p"chunk")?
print f"read={rv}"
let ex = r.exists(p"chunk")?
print f"exists={ex}"
let rs = r.stat(p"chunk")?
print f"stat={rs.kind},{rs.size},{rs.mode.bit_and(0o777)}"
r.mkdir(p"dir")?
let ds = r.stat(p"dir")?
print f"dir={ds.kind}"
let kids = r.children(p".")?
print f"children={kids.state},{kids.children.len()}"
let obs = r.read_result(p"chunk", max_bytes: 2)?
let ob = obs.data ?? b""
let od = ob.utf8()?
print f"obs={obs.state},{od},{obs.truncated}"
let ab = r.read_result(p"missing")?
print f"absent={ab.state}"
let sub = r.open_root(p"dir")?
sub.write(p"inside", "x")?
let sv = sub.read_text(p"inside")?
print f"sub={sv}"
sub.close()
let cnt = fs.children(parent)? |> count()
print f"closed-count={cnt}"
let r2 = fs.tempdir()?
let r2p = r2.host_path()?
let out = fp"{parent}/outside"
r2.symlink(target: out, path: p"escape")?
test.error_kind(r2.read_text(p"escape"), "fs-root-read")?
r2.close()
print "fsroot-probe-ok"
