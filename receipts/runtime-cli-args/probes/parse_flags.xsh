use cli

type Parsed = {name: Str, count: Int, verbose: Bool, rest: List[Str]}
let parsed: Parsed = cli.parse(["--name", "x", "--count=2", "--verbose", "pos"], {
  name: {kind: "Str", required: true},
  count: {kind: "Int", required: true},
  verbose: "Bool",
  rest: {positional: true, form: "...RAW"},
}, "demo")?
print f"{parsed.name} {parsed.count} {parsed.verbose} {parsed.rest.join(",")}"
let full = cli.parse_full(["--name", "x"], {name: {kind: "Str", env: "DEMO_NAME", required: true}}, {DEMO_NAME: "from-env"}, "demo")?
print json.encode(full)?
let dep = cli.parse_full(["--bb", "--aa"], {aa: {kind: "Bool", deprecated: true}, bb: {kind: "Bool", deprecated: true}}, {}, "demo")?
print json.encode(dep)?
let env_full = cli.parse_full([], {name: {kind: "Str", env: "DEMO_NAME", default: "d"}}, {DEMO_NAME: "from-env"}, "demo")?
print json.encode(env_full)?
let opt = cli.parse_full([], {verbose: "Bool", mode: {kind: "Str", optional_value: true}}, {}, "demo")?
print json.encode(opt)?
