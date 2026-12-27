type Thread = {
  pid: Int, parent_pid: Int, command: Str, argv: Str, argv0: Str, user: Str, uid: Int,
  status: Str, start_time: Str, start_time_ms: Int, runtime_seconds: Int, owner_pid: Int,
  thread_id: Int, thread_name: Str,
}
pure thread_row(row: Thread) -> Int { row.pid + row.owner_pid + row.thread_id }
proc threads_of(pid: Int) [process, error] -> Result[List[Int], Error] {
  let rows = [thread_row(thread) for thread in process.threads(pid)?]
  Ok(rows)
}
