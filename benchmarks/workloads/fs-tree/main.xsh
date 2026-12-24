proc main() [fs, error] {
  let a = p"data/input.txt".read_text()?
  let b = p"data/nested/second.txt".read_text()?
  let joined = f"{a.trim()}|{b.trim()}"
  print f"tree:{joined}"
  p"data/result.txt".write(f"combined:{joined}\n", mode: 0o600)
  print "wrote:data/result.txt"
}
