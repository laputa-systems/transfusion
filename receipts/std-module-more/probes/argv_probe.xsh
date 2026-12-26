let a = process.argv_words("cmd 'two words' \"double quoted\" escaped\\ space 'literal *'")?
print f"a={a.join("|")}"
print f"b={process.argv_words("'a'b\"c\"")?.join("|")}"
print f"c={process.argv_words("''")?.len()}"
print f"d={process.argv_words("")?.len()}"
print f"e={process.argv_words("\"\\$HOME\"")?.join("|")}"
match process.argv_words("echo hi | wc") {
  Ok(_) => print "bad"
  Err(e) => print f"err={e.message}"
}
match process.argv_words("unterminated 'quote") {
  Ok(_) => print "bad"
  Err(e) => print f"err2={e.message}"
}
