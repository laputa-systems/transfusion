var closed = 0
stream nums() [io] -> Stream[Int] {
  defer { closed += 1 }
  yield 1
  yield 2
  yield 3
}
let a = nums()
let none = a |> take(0) |> collect()
print ${none.len()} ${closed}
let s = nums()
let first = s |> take(1) |> collect()
print ${first == [1]} ${closed}
let alias = s
let rest = alias |> collect()
print ${rest.len()} ${closed}
