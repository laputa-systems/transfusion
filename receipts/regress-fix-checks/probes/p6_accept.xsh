proc a() [process, error] {
  let c = process.command_argv("sh", ["sh", "-c", "exit 1"], accept: [0, 1])
  match process.run(c) {
    Ok(st) => print f"A: ok {st.ok} {st.exit_code()?}",
    Err(e) => print f"A: err {e.kind} {e.message}",
  }
}
proc b() [process, error] {
  let c = process.command_argv("sh", ["sh", "-c", "exit 2"], accept: [0, 1])
  match process.run(c) {
    Ok(st) => print f"B: ok {st.ok} {st.exit_code()?}",
    Err(e) => print f"B: err {e.kind} {e.message}",
  }
}
proc d() [process, error] {
  let ok = spawn run --accept=[0] sh -c "exit 0" ?
  match wait ok {
    Ok(st) => print f"D: ok {st.ok} {st.exit_code()?}",
    Err(e) => print f"D: err {e.kind} {e.message}",
  }
  let bad = spawn run --accept=[0] sh -c "exit 2" ?
  match wait bad {
    Ok(st) => print f"E: ok {st.ok} {st.exit_code()?}",
    Err(e) => print f"E: err {e.kind} {e.message}",
  }
}
a()
b()
d()
