assert rx"é+".find("xééy") == [{start: 1, end: 5, text: "éé"}]
assert rx"(é+)".replace("xééy", with: "<$1>") == "x<éé>y"
assert rx"a".replace("éaé", with: "é") == "ééé"
assert rx"é".matches("é")
assert rx"文".captures("a文b") == ["文"]
print "unicode-ok"
