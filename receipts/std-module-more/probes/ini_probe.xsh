use ini
use json
use fs
let cfg = ini.decode("Global: root\n[server]\nHost = example.test\nmessage = hello\n  world\n")?
print f"decoded={json.encode(cfg)?}"
let enc = ini.encode({Global: "root", server: {Host: "example.test", message: "hello\nworld"}})?
print f"encoded={json.encode(enc)?}"
let root = fs.tempdir()?.host_path()?
let path = fp"{root}/app.ini"
ini.write(path, {Global: "root", server: {Host: "example.test"}}) ?
print f"read={json.encode(ini.read(path)?)?}"
test.error_kind(ini.write(path, {Global: "again"}, overwrite: false), "ini-write")?
test.error_kind(ini.decode("a = first\na = second\n"), "CodecError.DuplicateKey")?
test.error_kind(ini.decode("[broken"), "CodecError.Syntax")?
test.error_kind(ini.encode({a: 1}), "CodecError.UnsupportedValue")?
print "ini-probe-ok"
