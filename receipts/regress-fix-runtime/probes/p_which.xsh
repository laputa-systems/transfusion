for command in [".", "/", "/tmp", "nonexistent-xyz", "/etc/passwd", "/bin/sh"] {
  match process.which(command) {
    Ok(_) => print f"{command}: ok"
    Err(is NotFound) => print f"{command}: notfound"
    Err(is PermissionDenied) => print f"{command}: permissiondenied"
    Err(_) => print f"{command}: other"
  }
}
