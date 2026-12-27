let cap = run.capture --bytes --timeout=5s sh -c "printf out; printf err >&2; exit 3"
print ${cap.status.exited_with(3)} ${cap.stdout.utf8()?} ${cap.stderr.utf8()?}
let acc = run --timeout=5s --accept=[3] sh -c "exit 3"
print ${acc.exited_with(3)}
let rejected = try run --accept=[0] sh -c "exit 3"
match rejected {
  Err(_) => print "rejected"
  Ok(_) => print "accepted"
}
let timed = try run --timeout=100ms sleep 5
match timed {
  Err(ProcessError.Timeout { .. }) => print "timeout"
  Err(_) => print "other"
  Ok(_) => print "ok"
}
