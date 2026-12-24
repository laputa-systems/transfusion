proc bare_early(marker, done: Bool) {
  return when done
  let _ = marker
}

proc bare_terminal(marker) {
  let _ = marker
  return
}

proc bare_result_contract(marker, done: Bool) -> Result[Unit] {
  return when done
  let _ = marker
}

assert bare_early(7, true) == Ok()
assert bare_early("word", false) == Ok()
assert bare_terminal(7) == Ok()
assert bare_result_contract("word", false) == Ok()
print "ok"
