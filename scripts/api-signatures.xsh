#!/usr/bin/env xsh
## Writes apps/bxsh/src/api_signatures.blood from the reference `xsht api`, sorted by name.
##
## Usage: xsh scripts/api-signatures.xsh REFERENCE_XSHT OUTPUT

type Member = {name: Str}

type Owner = {name: Str, functions: List[Member]}

type Receiver = {name: Str, methods: List[Member]}

type Summary = {modules: List[Owner], method_receivers: List[Receiver]}

type Match = {id: Str, signatures: List[Str]}

type Answer = {matches: List[Match]}

proc main(xsht: Path, output: Path) [fs, process, error] {
  let summary = json.decode(run.text $xsht api summary --format jsonl?)?.require(Summary)?
  var queries: List[Str] = [
    f"api:{module.name}.{function.name}"
    for module in summary.modules
    for function in module.functions
  ]
  for receiver in summary.method_receivers {
    let name = receiver.name.split(" ")[0]
    for method in receiver.methods { queries += [f"method:{name}.{method.name}"] }
  }

  # A constructor is a module function, and the constants record is a built-in type.
  let wanted = [query for query in queries if "constructor" not in query and query != "api:linux.net_constants"]
  let text = bytes.from_text(wanted.join("\n") + "\n")
  let answers = run.text $xsht api --stdin --format jsonl --details full < $text
  var lines = []
  var index = 0
  for line in answers.lines() {
    for found in json.decode(line)?.require(Answer)?.matches {
      for signature in found.signatures {
        let id = wanted[index].split(":", 1)[1]
        lines += [id + "(" + signature.split("(", 1)[1]]
      }
    }

    index = index + 1
  }

  var source = "namespace bxsh\n\n// Written by scripts/api-signatures.xsh. Sorted: one standard function or method overload a line.\npub fn api_signatures_data() -> str {\n    let out = \"\"\n"
  for line in lines |> sort { source = source + f"    out.push(\"{line}\\n\")\n" }
  source = source + "    out\n}\n"
  output.write(source)
}
