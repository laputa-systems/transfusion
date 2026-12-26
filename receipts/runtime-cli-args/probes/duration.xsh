use cli

print f"{1s} {250ms} {2m} {1h} {1500ms}"
let full = cli.parse_full([], {timeout: {form: "--timeout DURATION", default: 1s, positive: true}}, {}, "demo")?
print f"{full.values.timeout}"
