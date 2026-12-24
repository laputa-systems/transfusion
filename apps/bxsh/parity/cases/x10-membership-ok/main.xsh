let m = map.empty().set("a", 1).set("b", 2)
assert "a" in m
assert "z" not in m
assert "bc" in "abcd"
assert "z" not in "abcd"
assert "ab" in "abc"
assert "ac" not in "abc"
print "ok"
