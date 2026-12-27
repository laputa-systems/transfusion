let r: Result[Unit, Error] = try {
  let rows = run.stream --bytes --timeout=100ms sh -c "exec 1>&-; exec sleep 10" ?
  for chunk in rows {}
  Ok()
}
match r {
  Ok(_) => print "ok"
  Err(ProcessError.Timeout {..}) => print "timeout"
  Err(_) => print "other"
}
