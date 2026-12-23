##! Inspect native Mach-O build outputs with the pinned Buildlib `macho_file` module.
##!
##! Run through scripts/bootstrap-macho.sh so the runtime and modules come from the verified
##! Buildlib XSH cache. Every claim about a binary's bytes (architecture, kind, PIE, deployment
##! floor, dependencies, rpaths, signature, normalized digest) comes from this parse.

use macho_file
use hashing

proc show(path: Str) -> Result[Unit, Error] {
  let source = Path(path)
  let info = macho_file.inspect(source)?
  let digest = hashing.digest_file(source)?
  let signature = macho_file.signature_status(source)?
  let normalized = hash.sha256(macho_file.normalized_bytes(source)?).hex()
  print f"path: {path}"
  print f"size: {digest.size}"
  print f"sha256: {digest.sha256}"
  print f"normalized_sha256: {normalized}"
  print f"arch: {info.arch}"
  print f"kind: {info.kind}"
  print f"is_64: {info.is_64}"
  print f"pie: {info.pie}"
  var platform = "none"
  if let value = info.platform {
    platform = value
  }
  print f"platform: {platform}"
  var minos = "none"
  if let value = info.minos {
    minos = value
  }
  print f"minos: {minos}"
  var sdk = "none"
  if let value = info.sdk {
    sdk = value
  }
  print f"sdk: {sdk}"
  var install_name = "none"
  if let value = info.install_name {
    install_name = value
  }
  print f"install_name: {install_name}"
  print f"dependencies: {info.dependencies.len()}"
  for dependency in info.dependencies {
    print f"dependency: {dependency}"
  }
  print f"rpaths: {info.rpaths.len()}"
  for rpath in info.rpaths {
    print f"rpath: {rpath}"
  }
  print f"codesign_valid: {signature.valid}"
  if signature.detail != "" {
    print f"codesign_detail: {signature.detail}"
  }
  Ok()
}

if args.len() == 0 {
  eprint "usage: bootstrap-macho.sh PATH..."
  exit 2
}
for path in args {
  show(path)?
}
