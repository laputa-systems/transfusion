use cli

proc main() [io, error, fs] {
  let _ = cli.parse(["--nope"], {name: "Str"})?
  print "unreached"
}
