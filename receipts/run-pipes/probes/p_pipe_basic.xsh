let upper = run.text printf "%s\n" "hello" | run tr a-z A-Z
assert upper == "HELLO\n", upper
let raw = run.bytes printf "a\\377" | run cat | run cat
assert raw == b"a\xff"
let head = run.text yes | run head -n 2
assert head == "y\ny\n", head
let status = run true | run false
assert ! status.success
assert status.segments.len() == 2
assert status.segments[1].code == 1
let mixed = run true | run.status false
assert ! mixed.success
assert mixed.segments[1].code == 1
let sg = run sh -c "kill -TERM $$" | run true
assert ! sg.success
assert sg.segments[0].kind == "signal"
let sink = Path("probe-sink.txt")
let broken = run yes | run head -n 1 > $sink
assert broken.success
assert broken.segments[0].kind == "signal"
assert sink.read_text()? == "y\n"
let out = Path("probe-out.txt")
run printf "%s\n" "hello" | run tr a-z A-Z > $out
assert out.read_bytes()? == b"HELLO\n"
print "basic-ok"
