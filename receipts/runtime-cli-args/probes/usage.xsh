use cli

print cli.usage({zebra: {positional: true}, alpha: {positional: true, required: false}}, "demo")
print "---"
print cli.usage({secret: {kind: "Bool", hidden: true}, name: {positional: true, help: "a name"}}, "demo")
print "---"
print cli.usage({old: {kind: "Bool", deprecated: true}, older: {kind: "Bool", deprecated: "use --new"}}, "demo")
