let p1 = "probe-out.txt"
let p2 = "probe-err.txt"
let r = try { run.text sh -c "printf a; printf b >&2" > $p1 2> $p2; "ok" }
print ${r is Ok(_)} ${Path(p1).read_text()? == "a"} ${Path(p2).read_text()? == "b"}
let r2 = try { run.text sh -c "printf c" >> $p1; "ok" }
print ${r2 is Ok(_)} ${Path(p1).read_text()? == "ac"}
let r3 = try { run.text sh -c "printf d >&2" 2>> $p2; "ok" }
print ${r3 is Ok(_)} ${Path(p2).read_text()? == "bd"}
let echoed = run.bytes cat < b"a\0\xff\n"
print ${echoed == b"a\0\xff\n"}
Path("probe-in.txt").write("file-content")
let fn = "probe-in.txt"
let content = run.text cat < fn
print ${content == "file-content"}
match run.text true > /definitely/missing/xsh-probe-dir/out {
  Err(ProcessError.Redirection { .. }) => print "redirection"
  Err(_) => print "other"
  Ok(_) => print "unexpected"
}
