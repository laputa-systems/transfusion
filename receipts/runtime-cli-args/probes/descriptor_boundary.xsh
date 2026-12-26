use cli

proc main() [io, error, fs] {
  let schema = {count: {kind: "Nope"}}
  let _ = cli.parse([], schema)?
}
