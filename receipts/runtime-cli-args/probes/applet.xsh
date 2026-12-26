use cli

type GnuOptions = {all: Bool, lines: Int, color: Str, paths: List[Str], help_opt: Bool}
type StrictOptions = {a: Bool, b: Bool}
let gnu = {
  gnu: {prog: "demo", status: 2},
  all: {form: "-a --all", default: false},
  lines: {form: "-n --lines N", kind: "Int", default: 10, numeric: true},
  color: {form: "--color --colour[=WHEN]", default: "never", optional_default: "always"},
  help_opt: {form: "--help", default: false, stop: true},
  paths: {form: "...FILE"},
}
let g = cli.applet(["-an5", "--col"], gnu)?.require(GnuOptions)?
print f"{g.all} {g.lines} {g.color} {g.paths.join(",")}"
let h = cli.applet(["--help", "--bogus"], gnu)?.require(GnuOptions)?
print f"{h.help_opt}"
let strict = cli.applet(["-ab"], {a: {form: "-a", default: false}, b: {form: "-b", default: false}})?.require(StrictOptions)?
print f"{strict.a} {strict.b}"
