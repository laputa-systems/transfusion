let p_split = "a,b,c".split(",", 1).join("|")
print ("split_str=" + p_split)
print ("split_empty=" + "abc".split("").join("|"))
print ("split_zero=" + "a,b,c".split(",", 0).join("|"))
print ("split_neg=" + "a,b,c".split(",", -1).join("|"))
let bsp = bytes.from_text("a b  c").split(b" ")
print ("split_bytes=" + f"{bsp.len()} {bsp[3].len()}")
print ("translate=" + "banana".translate("an", "AN"))
print ("translate2=" + "abc".translate("ac", "A"))
print ("wrap=" + "hello world".wrap(5).join("|") + ";" + "a b c".wrap(2).join("|"))
print ("delete=" + "a-b-c".delete("-") + " squeeze=" + "boook".squeeze("o"))
print ("trim=" + "  a  ".trim() + "|" + "  a  ".trim_end() + "|")
let ord_a = "A".ord() ?? 0
let ord_e = "é".ord() ?? 0
let ord_ea = "".ord() == null
let ord_eb = "ab".ord() == null
print (f"ord={ord_a} {ord_e} {ord_ea} {ord_eb}")
print ("upper=" + "café".upper() + "|" + "CAFÉ".lower() + "|" + "Straße".lower())
print ("close=" + "appel".close_matches(["ape", "apple", "peach", "puppy"]).join("|"))
print ("close2=" + "instal".close_matches(["install", "insta", "restall"], limit: 2).join("|"))
print ("close3=" + "quick-start".close_matches(["quickstart", "quick", "start"], cutoff: 0.8).join("|"))
print ("fmt=" + 0.125.format(precision: 2) + "|" + 0.375.format(precision: 2) + "|" + 2.5.format(precision: 0) + "|" + 3.5.format(precision: 0) + "|" + (-0.04).format(precision: 1) + "|" + 3.float().format(precision: 1))
print (f"rounds={3.2.floor()?} {3.2.ceil()?} {3.5.round()?} {2.5.round()?} {(-2.5).round()?}")
print (f"math={16.0.sqrt()} {2.0.pow(3.0)} {(-3.5).abs()} {0.0.atan2(1.0)} {1.0.ln()}")
let f1 = 12.375.format_number("f", precision: 2)?
let f2 = 12.375.format_number("g", precision: 3)?
let f3 = 12.0.format_number("e", precision: 1)?
let f4 = (-12.9).format_number("d", precision: 1)?
let f5 = 255.0.format_number("X", precision: 1)?
print ("fmtnum=" + f1 + "|" + f2 + "|" + f3 + "|" + f4 + "|" + f5)
test.error_kind("not-a-number".parse_float(), "parse-float")
test.error_kind(" ".parse_float(), "parse-float")
let pf1 = "3.14159".parse_float()?
let pf2 = "1e3".parse_float()?
print ("parse_float=" + pf1.format(precision: 3) + "|" + pf2.format(precision: 0))
test.error_kind("nope".parse_int(), "parse-int")
test.error_kind("+42".parse_uint(), "parse-uint")
test.error_kind("-1".parse_uint(), "parse-uint")
test.error_kind("0".parse_uint_positive(), "parse-uint-positive")
test.error_kind("0x10".parse_uint_positive(), "parse-uint-positive")
test.error_kind("0x2a".parse_int_decimal(), "parse-int")
test.error_kind("+5".parse_int_decimal(), "parse-int")
print ("parse_ok=" + f"{"42".parse_int()?} {"0x2a".parse_int()?} {"42".parse_uint_positive()?}")
test.error_kind(1.0.format_number("f", precision: -1), "text-format-number")
test.error_kind(1.0.format_number("%f", precision: 1), "text-format-number")
print ("percent=" + "a+b".percent_decode(plus_as_space: true)? + "|" + "a+b".percent_decode()? + "|" + "%q1%%41%".percent_decode()?)
test.error_kind("%ff".percent_decode(), "invalid-utf8")
let b321 = "mzxw6ytboi======".base32_decode()? == b"foobar"
let b322 = "mzxw6ytboi".base32_decode()? == b"foobar"
print (f"base32={b321} {b322}")
test.error_kind("M!".base32_decode(), "invalid-base32")
let text = "\u{e9} \u{c5} \u{fb01} \u{bd} \u{2460} \u{216b}"
print ("nfd=" + text.nfd())
print ("nfkc=" + text.nfkc())
print ("nfkd=" + text.nfkd())
print ("nfc_rt=" + f"{text.nfd().nfc() == text}")
let h1 = "\u{ac00}".nfd() == "\u{1100}\u{1161}"
let h2 = "\u{1100}\u{1161}".nfc() == "\u{ac00}"
print (f"hangul={h1} {h2}")
let ordok = "q\u{307}\u{323}".nfd() == "q\u{323}\u{307}"
print (f"order={ordok}")
let u = "Cr\u{e8}me Br\u{fb}l\u{e9}e \u{2014} \u{1c4} \u{939}\u{93f}\u{928}\u{94d}\u{926}\u{940}"
print ("rmcomb=" + u.nfkd().remove_combining())
print ("rmcomb2=" + "\u{dc}ber Stra\u{df}e".nfkd().remove_combining().lower())
print ("slice=" + "a\u{e9}b".byte_slice(1, length: 2).nfd())
let hello = bytes.from_text("hello")
print ("dump=" + hello.dump())
print ("dumphex=" + hello.dump("hex-u8"))
print ("dumpoct=" + hello.dump("octal-u8"))
print ("dumpempty=" + b"".dump() + "|" + b"".dump("hex-u8"))
let setl = [3, 1, 3].to_set().to_list()
print (f"sets={setl.len()} {setl[0]} {setl[1]}")
let work = ["a", "b"].to_queue()
var seen: List[Str] = []
for item in work {
  seen += [item]
  if item == "a" { work.push("c") }
}
print ("queue=" + seen.join("|"))

let empty: Map[Int, Str] = {}
let empty2 = empty.set(3, "three")
let e3 = empty2.get(3)?
print ("mapset=" + e3 + "|" + f"{empty2.len()}")
test.error_kind(empty.get(3), "map-missing")
let base_map: Map[Str, Int] = {a: 1}
let updated = base_map.set("b", 2).set("a", 3)
print ("mappersist=" + f"{updated.get("a")?} {updated.get("b")?} {base_map.get("a")?}")
print ("path=" + f"{p"a/b".parent()} {p"a/./b".parent()} {p"/".parent()} {p"a/./b".normalize()} {p"a/../b".normalize()} {p"".normalize()}")
let clen = p"".components().len()
var cs = ""
for c in p"/usr//lib/".components() { cs = cs + c.display() + "|" }
var cs2 = ""
for c in p"./a".components() { cs2 = cs2 + c.display() + "|" }
print ("comps=" + cs + ";" + f"{clen}" + ";" + cs2)
print ("withext=" + f"{p"dir/file.b".with_ext("txt")} {p"dir/file.b".with_ext("")} {p".foo".with_ext("txt")} {p"dir/".with_ext("txt")}")
test.error_kind("nope".parse_int().context("using", "here"), "parse-int")
match "nope".parse_int().context("using", "here") {
  Err(e) => print ("ctxmsg=" + e.message)
  Ok(_) => print "ctxmsg=ok"
}
error CtxFailure = Failed(kind: Str, message: Str)
let wrapped: Result[Int, Error] = Err(CtxFailure.Failed(kind: "compiler-failed", message: "outer")).context("stage", "preparation")
let wrapped_ok = wrapped is Err(CtxFailure.Failed {..})
print (f"ctxvariant_pattern={wrapped_ok}")
match Err(CtxFailure.Failed(kind: "compiler-failed", message: "outer")).context("stage", "preparation") {
  Err(e) => print ("ctxvariant=" + e.message)
  Ok(_) => print "ctxvariant=ok"
}
let nested_ctx: Result[Int, Error] = Err(CtxFailure.Failed(kind: "k", message: "m")).context("a", "b").context("c")
match nested_ctx {
  Err(e) => print ("ctxnested=" + e.message)
  Ok(_) => print "ctxnested=ok"
}
let cok = "42".parse_int().context("any")?
print ("ctxok=" + f"{cok}")
let st = run.status false
test.error_kind(st.signal_number(), "status-kind")
let ste = st.usage() is Err(_)
print (f"status_usage={ste} exited={st.exited_with(1)}")
let good = run.status true
let usage = good.usage()?
let uok = usage.user_ns >= 0 and usage.system_ns >= 0 and usage.max_rss_bytes >= 0
print ("usage_ok=" + f"{uok}")
let sg = run.status -9
print ("sigflags=" + f"{sg.exited()} {sg.signaled()}")
test.error_kind(sg.usage(), "status-usage")
test.error_kind(sg.exit_code(), "status-kind")
test.error_kind(sg.signal_number(), "status-kind")
test.error_kind(sg.shell_code(), "status-kind")
let root = p"."
let report = fp"report.txt"
report.write_lines(["first", "second", ""])?
let wl = report.read_text()?
print ("write_lines=" + wl)
print ("read_prefix=" + f"{report.read_prefix(5)? == b"first"} {report.read_prefix(0)? == b""} {report.read_prefix(99)? == report.read_bytes()?}")
test.error_kind(report.read_prefix(-1), "fs-read")
let nf = fp"new.txt"
nf.write_new("first")?
match nf.write_new("other") {
  Err(e) => print ("write_new_errno=" + f"{e.errno ?? -1}")
  Ok(_) => print "write_new_ok"
}
let missing = fp"missing.txt"
print ("exists_missing=" + f"{missing.exists()?} {missing.exists(follow_symlinks: true)?}")
test.error_kind(missing.touch(create: false), "fs-touch")
missing.touch()?
print ("touch_exists=" + f"{missing.exists()?} {missing.exists(follow_symlinks: true)?}")
let link = fp"link"
link.symlink(to: missing)?
print ("link_exists=" + f"{link.exists()?} {link.exists(follow_symlinks: true)?}")
let dangling = fp"dangling"
dangling.symlink(to: fp"nowhere")?
print ("dangling_exists=" + f"{dangling.exists()?} {dangling.exists(follow_symlinks: true)?}")
let moved = fp"moved"
nf.rename(to: moved)?
print ("rename=" + f"{moved.exists()?} {nf.exists()?}")
let occupied = fp"occupied"
occupied.write_new("x")?
test.error_kind(moved.rename(to: occupied), "fs-rename")
moved.rename(to: occupied, overwrite: true)?
let ro = occupied.read_text()?
print ("rename_over=" + ro)
let hl = fp"hl"
occupied.hardlink(at: hl)?
let hlt = hl.read_text()?
print ("hardlink=" + hlt)
hl.unlink()?
print ("unlink=" + f"{hl.exists()?}")
let sub = fp"sub"
sub.mkdir()?
sub.remove_dir()?
print ("remove_dir=" + f"{sub.exists()?}")
let nonempty = fp"nonempty"
nonempty.mkdir()?
fp"nonempty/child".write("x")?
test.error_kind(nonempty.remove_dir(), "fs-remove-dir")
let src = fp"src.txt"
src.write("abc")?
let srcr = src.read_text()?
print ("read_text=" + srcr)
let absent = fp"absent/leaf"
let rl = absent.resolve_lenient()?
print ("resolve_lenient=" + f"{rl}")
let dangling2 = fp"dangling2"
dangling2.symlink(to: fp"nowhere")?
test.error_kind(dangling2.resolve_lenient(), "path-resolve")
print "probes-done"
