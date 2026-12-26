proc cpumax() [process, error] { run --cpumax=2 true }
proc spawn_accept() [process, error] { let h = spawn run --accept=[0] true ?
  let _ = h
}
proc spawn_text() [process, error] { let h = spawn run.text true ?
  let _ = h
}
proc byte_pipe() [process, error] { let x = run true | run true
  let _ = x
}
