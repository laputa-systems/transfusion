use system
assert system.long_double_precision() == 53
let p1 = system.parse_long_double(" \t-0x1.8p+2tail")?
assert p1.consumed == 11 and ! p1.range_error
let p2 = system.parse_long_double("invalid")?
assert p2.consumed == 0 and ! p2.range_error and p2.order_key == "0"
assert (system.parse_long_double("1\0junk")?).consumed == 1
assert (system.parse_long_double("1e99999")?).range_error
assert (system.parse_long_double("1e-99999")?).range_error
assert (system.parse_long_double("1e-320")?).range_error
assert ! (system.parse_long_double("1e300")?).range_error
assert (system.parse_long_double("0")?).range_error == false
let order = ["invalid", "nan", "-inf", "-2", "-0.1", "-0", "0.1", "2", "inf"]
var prev = ""
for item in order {
  let key = (system.parse_long_double(item)?).order_key
  assert prev < key
  prev = key
}
assert (system.parse_long_double("-0")?).order_key == (system.parse_long_double("0")?).order_key
assert (system.parse_long_double("nan(foo)")?).order_key == (system.parse_long_double("-nan")?).order_key
assert (system.parse_long_double("1")?).order_key == (system.parse_long_double("0x1p0")?).order_key
let f1 = system.format_long_double("1.25tail", "f", precision: 2)?
assert f1.text == "1.25" and f1.consumed == 4 and ! f1.range_error
assert (system.format_long_double("-0", "f", precision: 1)?).text == "-0.0"
assert (system.format_long_double("1", "g", alternate: true)?).text == "1.00000"
assert (system.format_long_double("0.875", "a")?).text == "0x1.cp-1"
assert (system.format_long_double("0.875", "A")?).text == "0X1.CP-1"
let hex = (system.format_long_double("0.875", "a")?).text
assert (system.parse_long_double(hex)?).order_key == (system.parse_long_double("0.875")?).order_key
assert (system.format_long_double("0.1", "f", precision: 30)?).text == "0.100000000000000005551115123126"
assert (system.format_long_double("0.9999995", "f")?).text == "1.000000"
assert (system.format_long_double("3.14159", "e", precision: 2)?).text == "3.14e+00"
assert (system.format_long_double("3.14159", "g", precision: 3)?).text == "3.14"
assert (system.format_long_double("0.00001", "g")?).text == "1e-05"
assert (system.format_long_double("12345.6789", "g")?).text == "12345.7"
assert (system.format_long_double("123456.7", "g")?).text == "123457"
assert (system.format_long_double("1000010", "g")?).text == "1.00001e+06"
assert (system.format_long_double("-nan", "f")?).text == "nan"
assert (system.format_long_double("-inf", "f")?).text == "-inf"
assert (system.format_long_double("nan", "F")?).text == "NAN"
assert (system.format_long_double("inf", "E")?).text == "INF"
assert (system.format_long_double(".999", "a", precision: 0)?).text == "0x2p-1"
assert (system.format_long_double(".999", "a", precision: 1)?).text == "0x2.0p-1"
assert (system.format_long_double("1.0625", "a", precision: 0)?).text == "0x1p+0"
assert (system.format_long_double("1", "a", precision: 0, alternate: true)?).text == "0x1.p+0"
assert (system.format_long_double("0x1p-1074", "a")?).text == "0x1p-1074"
let wide = system.format_long_double("3.25", "f", precision: 70123)?
assert wide.text.byte_len() == 70125 and wide.text.starts_with("3.25")
assert wide.text.ends_with("0")
test.error_kind(system.format_long_double("1", "%f"), "numeric-long-double")
test.error_kind(system.format_long_double("1", "f", precision: -1), "numeric-long-double")
test.error_kind(system.format_long_double("1", "f", precision: 2147483648), "numeric-long-double")
print "ok"
