proc show(label: Str, r: Result[Digest, Error]) {
  match r {
    Ok(d) => { print f"{label}:{d.hex()}" },
    Err(e) => { print f"{label}:ERR:{e.message}" },
  }
}
let sel = args[0]
if sel == "sha3-256" { show(sel, hash.digest_stdin("sha3", length: 256)) } else if sel == "shake128-3" { show(sel, hash.digest_stdin("shake128", length: 3)) } else if sel == "shake256-3" { show(sel, hash.digest_stdin("shake256", length: 3)) } else if sel == "blake2b-8" { show(sel, hash.digest_stdin("blake2b", length: 8)) } else if sel == "blake2b-128" { show(sel, hash.digest_stdin("blake2b", length: 128)) } else if sel == "blake3-8" { show(sel, hash.digest_stdin("blake3", length: 8)) } else if sel == "sha3-224" { show(sel, hash.digest_stdin("sha3", length: 224)) } else if sel == "sha3-384" { show(sel, hash.digest_stdin("sha3", length: 384)) } else if sel == "sha3-512" { show(sel, hash.digest_stdin("sha3", length: 512)) } else if sel == "err-algo" { show(sel, hash.digest_stdin("nope")) } else if sel == "err-sha3" { show(sel, hash.digest_stdin("sha3")) } else if sel == "err-sm3" { show(sel, hash.digest_stdin("sm3", length: 8)) } else if sel == "err-shake" { show(sel, hash.digest_stdin("shake128", length: -1)) } else if sel == "err-blake3" { show(sel, hash.digest_stdin("blake3", length: 9)) } else if sel == "err-blake2b" { show(sel, hash.digest_stdin("blake2b", length: 9)) } else { show(sel, hash.digest_stdin(sel)) }
