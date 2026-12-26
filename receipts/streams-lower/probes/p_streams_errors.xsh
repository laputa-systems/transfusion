error Pull = Late
pure late() -> Result[Int, Pull] { Err(.Late("late item")) }
stream items() [error] -> Stream[Int] {
  yield 1
  yield late()?
}
proc collected() [error] -> Result[Int, Error] {
  let xs = items() |> collect()
  Ok(xs.len())
}
proc looped() [error] -> Result[Int, Error] {
  var total = 0
  for x in items() { total += x }
  Ok(total)
}
print ${collected() is Err(Pull.Late)}
print ${looped() is Err(Pull.Late)}
