error Failure = Options(certainty: Str, message: Str) | Busy(message: Str)
proc describe(r: Result[Int, Failure]) -> Str {
  match r {
    Ok(v) => f"ok {v}"
    Err(.Options {certainty, ..}) => f"options {certainty}"
    Err(.Busy {message}) => f"busy {message}"
    Err(_) => "other"
  }
}
assert describe(Err(Failure.Options(certainty: "not-submitted", message: "bad"))) == "options not-submitted"
assert describe(Err(Failure.Busy(message: "later"))) == "busy later"
assert describe(Ok(3)) == "ok 3"
print "patfield-ok"
