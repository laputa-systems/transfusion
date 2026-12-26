print f"x={env.get_or("XSM_X", "fallback")?}"
print f"empty={env.get_or("XSM_EMPTY", "fallback")?}"
print f"absent={env.get_or("XSM_ABSENT_XYZ", "fallback")?}"
print f"bool={env.bool("XSM_BOOL")?}"
print f"badbool={env.bool("XSM_BADBOOL")?}"
print f"boolmixed={env.bool("XSM_BOOLMIX")?}"
print f"int={env.int("XSM_INT")?}"
print f"intspaced={env.int("XSM_SPACED_INT")?}"
match env.int("XSM_BADINT") {
  Ok(v) => print f"badint={v}"
  Err(e) => print f"badint={e.message}"
}
match env.get_or("") {
  Ok(v) => print f"emptyname={v}"
  Err(e) => print f"emptyname={e.message}"
}
match env.get("XSM_ABSENT_XYZ") {
  Ok(v) => print f"missing={v}"
  Err(e) => print f"missing={e.message}"
}
test.error_kind(env.get_or(""), "env-name")?
test.error_kind(env.int("XSM_BADINT"), "env-int")?
print "env-probe-ok"
