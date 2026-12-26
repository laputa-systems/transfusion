stream child() [] -> Stream[Int] { yield @[1, 2, 3] }
stream parent(source: Stream[Int]) [error] -> Stream[Int] { yield @source }
let source = child()
let wrapped = parent(source)
var total = 0
for n in wrapped { total += n }
print ${total}
let again = child() |> collect()
print ${again == [1, 2, 3]}
let s2 = child()
let w2 = parent(s2)
var firstn = 0
for n in w2 { firstn = n; break }
print ${firstn} ${(s2 |> collect()).len()}
