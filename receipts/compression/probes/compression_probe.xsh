##! Probe for the compression std module surface shared by the reference and candidate.

proc main() [fs, error] {
  let plain = b"hello\0\xff\nhello compression\n"
  match fp"plain".write(plain) {
    Ok(_) => print "write=ok"
    Err(e) => print "write=err",
  }
  for format in ["gzip", "bzip2", "xz", "lzma", "zstd"] {
    let packed = fp"packed-{format}"
    let out = fp"decoded-{format}"
    match compression.transform(fp"plain", packed, format, metadata: false, overwrite: true) {
      Ok(_) => match compression.transform(packed, out, "auto", decode: true, metadata: false, overwrite: true) {
        Ok(_) => match out.read_bytes() {
          Ok(data) => print f"{format} roundtrip={data == plain}",
          Err(e) => print f"{format} read=err",
        },
        Err(e) => print f"{format} decode=err",
      },
      Err(e) => print f"{format} encode=err",
    }
  }
  match fp"vec".write(b"hello") {
    Ok(_) => print "vec-write=ok"
    Err(e) => print "vec-write=err",
  }
  for format in ["zlib", "deflate-raw"] {
    match compression.transform(fp"vec", fp"vec-{format}", format, metadata: false, overwrite: true) {
      Ok(_) => match fp"vec-{format}".read_bytes() {
        Ok(data) => print f"{format}={data.hex()}",
        Err(e) => print f"{format} read=err",
      },
      Err(e) => print f"{format} encode=err",
    }
  }
  for level in [1, 9] {
    match compression.transform(fp"plain", fp"level-{level}.gz", "gzip", level: level, metadata: false, overwrite: true) {
      Ok(_) => match fp"level-{level}.gz".read_bytes() {
        Ok(data) => print f"gzip-level-{level}-xfl={data.byte_at(8) ?? -1}",
        Err(e) => print f"gzip-level-{level} read=err",
      },
      Err(e) => print f"gzip-level-{level} encode=err",
    }
    match compression.transform(fp"plain", fp"level-{level}.bz2", "bzip2", level: level, metadata: false, overwrite: true) {
      Ok(_) => match fp"level-{level}.bz2".read_bytes() {
        Ok(data) => print f"bzip2-level-{level}-magic={data.slice(0, 4).hex()}",
        Err(e) => print f"bzip2-level-{level} read=err",
      },
      Err(e) => print f"bzip2-level-{level} encode=err",
    }
  }
  match compression.transform(fp"plain", fp"named.gz", "gzip", metadata: true, overwrite: true) {
    Ok(_) => match compression.gzip_name(fp"named.gz") {
      Ok(original) => print f"gzip-name-null={original == null}",
      Err(e) => print "gzip-name-err",
    },
    Err(e) => print "named-encode=err",
  }
  for case in [
    {format: "auto", decode: false, level: 6, message: "auto-encode"},
    {format: "xz,lzma", decode: false, level: 6, message: "multi-encode"},
    {format: "gzip,zlib", decode: true, level: 6, message: "bad-listing"},
    {format: "zlib", decode: false, level: 10, message: "zlib-level"},
    {format: "bzip2", decode: false, level: 0, message: "bzip2-level"},
    {format: "gzip", decode: true, level: 6, message: "gzip-bad-data"},
  ] {
    let outcome = match compression.transform(fp"plain", null, case.format, decode: case.decode, level: case.level) {
      Ok(_) => "ok",
      Err(e) => "err",
    }
    print f"{case.message}={outcome}"
  }
  match fp"plain".write(b"plain text not compressed\n") {
    Ok(_) => match compression.transform(fp"plain", null, "auto", decode: true, pass_through: true) {
      Ok(_) => print "pass-through=ok"
      Err(e) => print "pass-through=err",
    },
    Err(e) => print "plain-rewrite=err",
  }
}
