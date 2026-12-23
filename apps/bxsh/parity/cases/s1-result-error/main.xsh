error LookupError = Malformed(message: Str)

pure parse_number(text: Str) -> Result[Int, LookupError] {
  if text == "good" {
    Ok(8080)
  } else {
    Err(.Malformed(message: "bad input"))
  }
}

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
