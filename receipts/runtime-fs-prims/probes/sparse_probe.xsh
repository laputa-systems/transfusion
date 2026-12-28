use fs
use bytes
let root = fp"<WT>/.work/tmp/probe/sparse-final"
let _ = run.capture --text /bin/rm -rf "{root}"
root.mkdir()
let z4 = bytes.zero(4096)?
let z8 = bytes.zero(8192)?
let z16 = bytes.zero(16384)?
proc show(root: Path, name: Str, payload: Bytes) {
  let src = fp"{root}/s-{name}"
  let dst = fp"{root}/d-{name}"
  let w = src.write(payload)
  if w is Err(_) { print f"{name}: write-err"; return }
  match fs.copy_file(src, dst, sparse: "always", reflink: "never") {
    Err(f) => print f"{name}: copy-err {f.message}",
    Ok(rep) => {
      let out = dst.read_bytes()?
      let st = fs.stat(dst)?
      let eq = out == payload
      let first = out.byte_at(0) ?? -1
      let at4096 = out.byte_at(4096) ?? -1
      print f"{name}: bytes={rep.bytes} holes={rep.hole_bytes} eq={eq} b0={first} b4096={at4096} size={st.size}"
      for r in fs.data_ranges(dst)? { print f"  range {r.offset} {r.length}" }
    },
  }
}
show(root, "zeros16k_tail", bytes.concat([z16, b"data"]))
show(root, "data_then_zeros", bytes.concat([b"data", z8]))
show(root, "zeros_data_zeros", bytes.concat([z4, b"data", z4]))
show(root, "zeros8k_data", bytes.concat([z8, b"data"]))
