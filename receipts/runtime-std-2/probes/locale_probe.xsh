use system
let c = system.locale_numeric_info("C")?
assert c.decimal_point == b"." and c.thousands_separator == b""
let sv = system.locale_numeric_info("sv_SE")?
assert sv.decimal_point == b"," and sv.thousands_separator == b"\xc2\xa0"
let frn = system.locale_numeric_info("fr_FR.UTF-8")?
assert frn.decimal_point == b"," and frn.thousands_separator == b"\xe2\x80\xaf"
let en = system.locale_numeric_info("en_US.UTF-8")?
assert en.decimal_point == b"." and en.thousands_separator == b","
let tm = system.locale_time_info("C")?
assert tm.abbreviated_months == [b"Jan", b"Feb", b"Mar", b"Apr", b"May", b"Jun", b"Jul", b"Aug", b"Sep", b"Oct", b"Nov", b"Dec"]
let frt = system.locale_time_info("fr_FR.UTF-8")?
assert frt.abbreviated_months[1].decode_lossy() == "févr."
assert frt.abbreviated_months[7].decode_lossy() == "août"
let hut = system.locale_time_info("hu_HU.UTF-8")?
assert hut.abbreviated_months[1].decode_lossy() == "febr."
let jat = system.locale_time_info("ja_JP.UTF-8")?
assert jat.abbreviated_months[0].decode_lossy() == " 1月"
assert jat.abbreviated_months[11].decode_lossy() == "12月"
test.error_kind(system.locale_numeric_info(""), "locale-name")
test.error_kind(system.locale_time_info("C\0suffix"), "locale-name")
test.error_kind(system.locale_numeric_info("xsh_nonexistent_locale.UTF-8"), "locale-unavailable")
test.error_kind(system.locale_time_info("xsh_nonexistent_locale.UTF-8"), "locale-unavailable")
print "loc-ok"
