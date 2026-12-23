proc main() [fs, error] {
  p"input.txt".write("payload\n")
  let text = p"input.txt".read_text()?
  let trimmed = text.trim()
  print f"read:{trimmed}"
  p"output.txt".write(f"processed:{trimmed}\n", mode: 0o600)
  print "wrote:output.txt"
}
