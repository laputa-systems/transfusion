use cli

type BuildOptions = {command: Str, action: Str, root: Path, rest: List[Str]}
type CleanOptions = {command: Str, action: Str}
let schema = {
  build: {aliases: ["b"], form: "build ROOT ...REST", types: {root: "Path"}},
  clean: {form: "clean"},
}
let a = cli.commands(["b", "target/demo", "extra"], schema)?.require(BuildOptions)?
print f"{a.command} {a.action} {a.root.name()} {a.rest.join(",")}"
let c = cli.commands(["clean"], schema)?.require(CleanOptions)?
print f"{c.command} {c.action}"
match cli.commands(["nope"], schema) {
  Ok(_) => print "unexpected"
  Err(e) => print $e.message
}
match cli.commands([], schema) {
  Ok(_) => print "unexpected"
  Err(e) => print $e.message
}
