proc main() [fs, error, io] {
  let text = fp"data.txt".read_text()?
  let first = text.lines()[0]
  let words = first.fields()
  print f"{words.len()}:{words[0]}:{text.byte_len()}"
}
