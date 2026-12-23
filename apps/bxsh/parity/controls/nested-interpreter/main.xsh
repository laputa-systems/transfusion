proc main() [process, error] {
  let probe = run.capture --text --accept=[97] xsh --version?
  print f"nested:{probe.stdout.trim()}"
}
main()
