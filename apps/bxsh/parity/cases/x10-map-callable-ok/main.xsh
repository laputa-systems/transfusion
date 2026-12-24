pure eleven() -> Int { 11 }
pure twelve() -> Int { 12 }
let named = map.empty().set("run", eleven).set("other", twelve)
let selected = named.get("run")?
assert selected() == eleven()
assert named.get("other")?() == 12
print "ok"
