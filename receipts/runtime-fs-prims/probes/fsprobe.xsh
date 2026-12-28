proc show(label: Str, r: Result[Any, Error]) {
  match r {
    Ok(_) => print f"{label}=ok",
    Err(f) => {
      let en = if let e = f.errno { f"errno={e}" } else { "errno=null" }
      print f"{label}=err msg={f.message} {en}"
    },
  }
}

let root = fp"<WT>/.work/tmp/probe/run"
let src = fp"{root}/src"
src.write("hello")
let dst = fp"{root}/dst"
show("copy", fs.copy_file(src, dst))
show("missing", fs.copy_file(fp"{root}/missing", dst))
show("same", fs.copy_file(src, src))
show("badsparse", fs.copy_file(src, dst, sparse: "sometimes"))
show("owner_ok", fs.set_owner(src))
show("owner_zero", fs.set_owner(src, uid: 0))
show("owner_neg", fs.set_owner(src, uid: -1))
show("fifo", fs.mknod(fp"{root}/fifo", "fifo", 0o600))
show("fifo_again", fs.mknod(fp"{root}/fifo", "fifo", 0o600))
show("badkind", fs.mknod(fp"{root}/bad", "pipe", 0o600))
show("char", fs.mknod(fp"{root}/node", "char", 0o600, major: 1, minor: 3))
let ms = fs.mounts()
print f"mounts_ok={ms is Ok(_)}"
if let Ok(st) = ms { for x in st { print f"mount={x.filesystem}|{x.mounted_on}|{x.fstype}|{x.device}|{x.blocks_1k}|{x.readonly}"; break } }
show("fsync", fs.fsync(src))
show("fsync_missing", fs.fsync(fp"{root}/missing"))
let v1 = fs.statvfs(root)
print f"statvfs_ok={v1 is Ok(_)}"
if let Ok(v) = v1 {
  let tm = if let t = v.type_magic { f"{t}" } else { "null" }
  print f"v={v.block_size}|{v.fragment_size}|{v.blocks}|{v.blocks_free}|{v.blocks_available}|{v.files}|{v.files_free}|{v.files_available}|{v.fsid}|{v.name_max}|{tm}|{v.flags}|{v.readonly}|{v.nosuid}|{v.nodev}|{v.noexec}"
}
let mf = fs.mount_for(root)
print f"mount_for_ok={mf is Ok(_)}"
if let Ok(m) = mf { print f"mf={m.filesystem}|{m.mounted_on}|{m.fstype}|{m.device}" }
