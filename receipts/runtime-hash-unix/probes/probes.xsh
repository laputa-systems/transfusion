proc sum_field(rec: Record, name: Str) -> Int {
  match rec.get(name) {
    Ok(v) => match v.require(Int) {
      Ok(n) => n,
      Err(_) => -1,
    },
    Err(_) => -1,
  }
}
let file = p"probe-abc.bin"
file.write("abc")
let empty = p"probe-empty.bin"
empty.write("")
print "digest_file"
print hash.digest_file(file, "md5")?.hex()
print hash.digest_file(file, "sha224")?.hex()
print hash.digest_file(file, "blake2b", length: 8)?.hex()
print hash.digest_file(file, "sha3", length: 256)?.hex()
print hash.digest_file(file, "shake128")?.hex()
print hash.digest_file(file, "sm3")?.hex()
print hash.digest_file(file, "blake3")?.hex()
print hash.digest_file(empty, "sha256")?.hex()
match hash.digest_file(file, "crc") {
  Ok(_) => { print "err:ok" },
  Err(e) => { print f"err:{e.message}" },
}
print "checksum"
let crc = hash.checksum(file, "crc")?.require(Record)?
print f"crc:{sum_field(crc, "checksum")}:{sum_field(crc, "size")}"
let ce = hash.checksum(empty, "crc")?.require(Record)?
print f"empty-crc:{sum_field(ce, "checksum")}"
let c32 = hash.checksum(file, "crc32b")?.require(Record)?
print f"crc32b:{sum_field(c32, "checksum")}"
let bsd = hash.checksum(file, "bsd")?.require(Record)?
print f"bsd:{sum_field(bsd, "checksum")}"
let sysv = hash.checksum(file, "sysv")?.require(Record)?
print f"sysv:{sum_field(sysv, "checksum")}"
match hash.checksum(file, "md5") {
  Ok(_) => { print "err:ok" },
  Err(e) => { print f"err:{e.message}" },
}
match hash.checksum(p"probe-missing.bin", "crc") {
  Ok(_) => { print "err:ok" },
  Err(e) => { print f"err:{e.message}" },
}
print "digest_stream"
stream chunks() [] -> Stream[Bytes] {
  yield b"a"
  yield b"bc"
}
print hash.digest_stream(chunks(), "sha256")?.hex()
print hash.digest_stream(chunks(), "sha3", length: 256)?.hex()
print "fd_info"
proc sfield(rec: Record, name: Str) -> Str {
  match rec.get(name) {
    Ok(v) => match v.require(Str) {
      Ok(s) => s,
      Err(_) => "?",
    },
    Err(_) => "?",
  }
}
proc ifield(rec: Record, name: Str) -> Int {
  match rec.get(name) {
    Ok(v) => match v.require(Int) {
      Ok(n) => n,
      Err(_) => -1,
    },
    Err(_) => -1,
  }
}
proc flag_list(rec: Record) -> Str {
  match rec.get("flags") {
    Ok(v) => match v.require(List[Str]) {
      Ok(fs) => fs.join(","),
      Err(_) => "?",
    },
    Err(_) => "?",
  }
}
let st = fs.stat(file)?
let f1 = unix.open_fd(file, nonblock: false)?
let i1 = unix.fd_info(f1)?
print f"file:{sfield(i1, "kind")}:{sfield(i1, "access")}:{ifield(i1, "dev") == st.dev}:{ifield(i1, "ino") == st.ino}:{flag_list(i1)}"
unix.close_fd(f1)?
let f2 = unix.open_fd(file, nonblock: true, flags: ["append"])?
let i2 = unix.fd_info(f2)?
print f"append:{sfield(i2, "kind")}:{sfield(i2, "access")}:{flag_list(i2)}"
unix.close_fd(f2)?
let nullf = unix.open_fd(p"/dev/null", nonblock: false)?
let ni = unix.fd_info(nullf)?
print f"null:{sfield(ni, "kind")}:{sfield(ni, "access")}:{ifield(ni, "dev")}"
unix.close_fd(nullf)?
let f3 = unix.open_fd(file, write: true, nonblock: false)?
let i3 = unix.fd_info(f3)?
print f"write:{sfield(i3, "access")}"
unix.close_fd(f3)?
match unix.fd_info(99) {
  Ok(_) => { print "closed:ok" },
  Err(e) => { print f"closed:{e.message}" },
}
match unix.fd_info(-1) {
  Ok(_) => { print "neg:ok" },
  Err(e) => { print f"neg:{e.message}" },
}
print "tty_table"
let table = unix.tty_table()
print f"counts:{table.flags.len()}:{table.chars.len()}:{table.speeds.len()}"
for f in table.flags { print f"flag\t{f.name}\t{f.field}\t{f.mask}\t{f.value}\t{f.sane}" }
for c in table.chars { print f"char\t{c.name}\t{c.index}\t{c.sane}" }
for s in table.speeds { print f"speed\t{s}" }
print "current_exe"
match applet.current_exe() {
  Ok(p) => { print f"exe-starts-slash:{p.display().starts_with("/")}" },
  Err(e) => { print f"exe-err:{e.message}" },
}
