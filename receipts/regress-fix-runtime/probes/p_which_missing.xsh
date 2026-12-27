match process.which("nonexistent-xyz") {
  Err(e) => {
    print $e.message
  }
  Ok(_) => print "ok"
}
