pure eleven() -> Int { 11 }
let named = map.empty().set("run", eleven)
let selected = named.get("run")?
assert selected() == "text"
