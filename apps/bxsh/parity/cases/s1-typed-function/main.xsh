pure scale(value: Int, factor: Int) -> Int {
  value * factor
}

pure label(count: Int) -> Str {
  f"count={count}"
}

let scaled: Int = scale(7, 6)
print f"{scaled}"
print $label(scaled)
