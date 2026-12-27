let late = try run.text true | run false
match late {
  Ok(_) => assert false
  Err(e) => {
    assert e.kind == "pipeline-failure"
    assert "pipeline segment 1 `false` exited with status 1" in e.message
  }
}
let early = try run.bytes sh -c "echo lost; exit 2" | run cat
match early {
  Ok(_) => assert false
  Err(e) => {
    assert e.kind == "pipeline-failure"
    assert "pipeline segment 0 `sh` exited with status 2" in e.message
  }
}
let invalid = try run.text printf "\\377" | run cat
match invalid {
  Ok(_) => assert false
  Err(e) => assert e.kind == "invalid-utf8"
}
let too_large = try run.bytes head -c 16777217 /dev/zero | run cat
match too_large {
  Ok(_) => assert false
  Err(e) => assert e.kind == "capture-limit"
}
let timed = try run --timeout=100ms sleep 5 | run cat
match timed {
  Ok(_) => assert false
  Err(e) => assert e.kind == "timeout"
}
let badredir = try run true | run cat > /nonexistent/dir/xsh-run-pipes-probe
match badredir {
  Ok(_) => assert false
  Err(e) => assert e.kind == "redirection"
}
let accepted = run.text true | run --accept=[0, 1] sh -c "echo kept; exit 1"
assert accepted == "kept\n"
let record = run.capture --text sh -c "echo out0; echo err0 >&2" | run sh -c "cat; echo err1 >&2; exit 3"
assert record.stdout == "out0\n"
assert "err0\n" in record.stderr
assert "err1\n" in record.stderr
assert ! record.status.success
assert record.status.segments[1].code == 3
let raw_record = run.capture --bytes printf "x" | run cat
assert raw_record.stdout == b"x"
assert raw_record.stderr == b""
assert raw_record.status.success
print "errors-ok"
