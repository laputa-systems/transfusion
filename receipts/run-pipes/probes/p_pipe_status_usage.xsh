run true <& 0
let sent = run.status sh -c "echo status-err; exit 7" >&2
assert sent.exited_with(7)
let closed = try run.status true >&250
match closed {
  Ok(_) => assert false
  Err(e) => assert e.kind == "redirection"
}
let piped = run.status sh -c "exit 3" | run true
assert piped.exited_with(3)
assert piped.usage()?.max_rss_bytes > 0
print "status-usage-ok"
