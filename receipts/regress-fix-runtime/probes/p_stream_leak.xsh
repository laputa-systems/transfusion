stream items() [] -> Stream[Int] {
  yield 1
  yield 2
  yield 3
}
proc failed() [error] -> Result[Unit, Error] {
  for x in items() {
    fail "stop"
  }
  Ok()
}
let r = failed()
assert r is Err(_)
print "clean"
