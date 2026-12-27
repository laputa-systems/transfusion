pure bad() -> Result[Unit, Error] { process.kill(1, signal: "TERM") }
pure bad2() -> Int { time.now() }
