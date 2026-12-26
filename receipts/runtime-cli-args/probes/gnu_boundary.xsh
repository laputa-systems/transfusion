use cli

proc main(...argv: List[Str]) [io, error] {
  let _ = cli.applet(argv, {gnu: {prog: "demo", status: 2}, all: {form: "--all", default: false}})?
}
