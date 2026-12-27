pure takes_entry(row: ProcessEntry) -> Int { row.pid }
proc bad(pid: Int) [process, error] -> Result[Int, Error] {
  let ts = process.threads(pid)?
  Ok(takes_entry(ts[0]))
}
