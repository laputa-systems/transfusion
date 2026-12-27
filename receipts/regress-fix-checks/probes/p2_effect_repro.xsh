proc f() [process, error] -> Result[Unit, Error] {
  let s = run.capture --bytes --timeout=time.seconds(5) true
  let _ = s
  Ok(())
}
