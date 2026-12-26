use cli

proc main() [io, error, fs] {
  let _ = cli.parse(["--help"], {})?
  print "unreached"
}
