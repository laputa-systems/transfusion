use helper
use shapes

pure scale(value: Int, factor: Int) -> Int {
  value * factor
}

pure label(count: Int) -> Str {
  f"count={count}"
}

pure add(left: Int, right: Int) -> Int { left + right }

error LookupError = Malformed(message: Str)

pure parse_number(text: Str) -> Result[Int, LookupError] {
  if text == "good" {
    Ok(8080)
  } else {
    Err(.Malformed(message: "bad input"))
  }
}

let scaled: Int = scale(7, 6)
print f"{scaled}"
print $label(scaled)
print f"{add(2 + 3 * 4, helper.double(21))}"
print f"{shapes.area(6, 7)}"
if let Ok(value) = parse_number("good") {
  print f"ok:{value}"
} else {
  print "unexpected-success"
}
if let Err(.Malformed {message: message}) = parse_number("bad") {
  print f"err:{message}"
} else {
  print "unexpected-failure"
}
