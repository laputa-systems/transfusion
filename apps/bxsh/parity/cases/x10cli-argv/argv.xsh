proc main(...argv: List[Str]) {
  print f"len={argv.len()}"
  for a in argv { print f"arg=[{a}]" }
}
