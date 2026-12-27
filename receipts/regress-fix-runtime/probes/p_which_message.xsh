match process.which(".") {
  Err(e) => {
    print $e.message
  }
  Ok(_) => print "ok"
}
