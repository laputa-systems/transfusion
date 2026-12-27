proc bad() [process] { let _ = time.now() }
proc bad2() [process] { let _ = env.get("X") }
proc bad3() [process] { run --timeout=time.now() true }
