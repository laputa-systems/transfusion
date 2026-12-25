const LABEL = rx"^rel-([0-9]+)$"

type Need = {result: Str}
type Row = {name: Str, note: Str?}

export pure tags(text: Str) -> List[Str] {
  [word for word in text.replace(",", with: " ").fields() if ! word.is_empty()]
}

export pure describe(row: Row) -> Str {
  let note = row.note ?? "<none>"
  f"{row.name}:{note}"
}

export pure check_needs(text: Str) -> Result[List[Str], Error] {
  let map = json.decode(text)?.require(Map[Need])?
  [f"{item.key}={item.value.result}" for item in map]
}

proc main() [error, io] {
  let parts = "alpha,beta,,gamma".split(",")
  let joined = parts.join("|")
  print f"{parts.len()}:{joined}"
  let words = tags("a b,c")
  let tagline = words.join("-")
  print $tagline
  let lines = "one\ntwo\n\n".lines()
  let lj = lines.join("/")
  print f"{lines.len()}:{lj}"
  let trimmed = "  padded  ".trim()
  print f"[{trimmed}]"
  let replaced = "a,b,,c".replace(",", with: ":")
  print $replaced
  let blen = "héllo".byte_len()
  let clen = "héllo".count_chars()
  print f"{blen}:{clen}"
  let found = "abcabc".find("bc", start: 2) ?? -1
  print $found
  let slice2 = "abcdef".byte_slice(2, 3)
  print $slice2
  let chars = "abcdef"[1..3]
  print $chars
  let xs = ["x", "y", "z"]
  let tail = xs[1..].join("")
  print f"{xs[-1]}:{tail}:{xs.is_empty()}"
  let matched = LABEL.matches("rel-42")
  let cap = LABEL.captures("rel-42")[1]
  print f"{matched}:{cap}"
  let picked = [x for x in xs if x != "y"]
  print $picked.join(",")
  let collected = collect {
    for x in xs { yield x when x != "z" }
  }
  print $collected.join(",")
  let row = Row(name: "n", note: null)
  print $describe(row)
  let needs = check_needs("{\"b\":{\"result\":\"success\"},\"a\":{\"result\":\"failure\"}}")?
  print $needs.join(",")
}
