use linux
let c = linux.net_constants()
print f"consts={c.AF_UNIX},{c.AF_INET},{c.SOCK_STREAM},{c.SO_REUSEADDR},{c.RTM_NEWADDR},{c.SIOCGIFADDR},{c.IFREQ_SIZE}"
test.error_kind(linux.socket(c.AF_INET, c.SOCK_STREAM), "unsupported")?
match linux.socket(c.AF_INET, c.SOCK_STREAM) {
  Ok(_) => print "socket=ok"
  Err(e) => print f"socket-msg={e.message}"
}
test.error_kind(linux.bind(-1, {family: "inet", address: "127.0.0.1", port: 0}), "unsupported")?
test.error_kind(linux.privileges(), "linux-privileges")?
match linux.privileges() {
  Ok(_) => print "priv=ok"
  Err(e) => print f"priv-msg={e.message}"
}
test.error_kind(linux.umount(p"linux-probe-missing"), "linux-unsupported")?
match linux.umount(p"linux-probe-missing") {
  Ok(_) => print "umount=ok"
  Err(e) => print f"umount-msg={e.message}"
}
print "linux-probe-ok"
