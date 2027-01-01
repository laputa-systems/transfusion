##! Inspect native ELF build outputs with the pinned Buildlib `elf_file` module.
##!
##! Run through scripts/bootstrap-elf.sh. `inspect` reports; `static` also refuses an image
##! that names a dynamic loader or any shared library.

use elf_file
use hashing

proc show(path: Str) -> Result[Bool, Error] {
  let source = Path(path)
  let info = elf_file.inspect(source)?
  let digest = hashing.digest_file(source)?
  print f"path: {path}"
  print f"size: {digest.size}"
  print f"sha256: {digest.sha256}"
  print f"arch: {info.arch}"
  print f"kind: {info.kind}"
  print f"pie: {info.pie}"
  let loader = info.interpreter ?? "none"
  print f"interpreter: {loader}"
  for dependency in info.dependencies {
    print f"dependency: {dependency}"
  }
  for rpath in info.rpaths {
    print f"rpath: {rpath}"
  }
  Ok(info.interpreter == null and info.dependencies.len() == 0)
}

if args.len() < 2 or (args[0] != "inspect" and args[0] != "static") {
  eprint "usage: bootstrap-elf.sh inspect|static PATH..."
  exit 2
}
var refused = false
for path in args[1..] {
  let is_static = show(path)?
  if args[0] == "static" and !is_static {
    eprint f"bootstrap-elf: {path} is not a static executable"
    refused = true
  }
}
if refused {
  exit 1
}
