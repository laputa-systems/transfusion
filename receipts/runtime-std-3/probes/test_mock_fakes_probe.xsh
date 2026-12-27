use fs

let root = fs.tempdir()?
let base = root.host_path()?
let ctx = {name: "probe", file: p"probe.xsh", temp_root: base, core_dir: base, xsh_bin: p"xsh"}

test.mock(ctx, "dns.lookup", {name: "example.test"}, Ok([{name: "example.test", record: "A", value: "127.0.0.1", ttl: 60}]))?
let records = dns.lookup("example.test")?
assert records[0].value == "127.0.0.1"
let calls = test.calls(ctx, "dns.lookup")
assert calls.len() == 1
assert calls[0].op == "dns.lookup"
assert calls[0].args.get("name")? == "example.test"

let response = {status: 200, reason: "OK", bytes: 2, headers: [], url: "https://e.test/", effective_url: "https://e.test/", redirect_count: 0, body: b"ok", truncated: false}
test.mock(ctx, "net.request", {url: "https://e.test/"}, Ok(response), 2)?
assert net.request({method: "GET", url: "https://e.test/"})?.body == b"ok"
assert net.request({method: "GET", url: "https://e.test/"})?.status == 200
test.error_kind(net.request({method: "GET", url: "https://e.test/"}), "test-unmatched-mock")
let netcalls = test.calls(ctx, "net.request")
assert netcalls.len() == 3
assert netcalls[0].args.get("method")? == "GET"

test.mock(ctx, "net.start", {url: "https://e.test/job"}, Ok(response))?
let job = net.start({method: "GET", url: "https://e.test/job"})?
let completed_job = job
assert job.wait()?.status == 200
test.error_kind(completed_job.cancel(), "net-job-not-live")

let pool = net.pool(name: "pool-x", max_idle_per_host: 1, idle_timeout: 1s)?
assert pool.name == "pool-x"
assert pool.max_idle_per_host == 1
let _ = net.close_pool("pool-x")
let _ = net.close_all_pools()

test.error_kind(test.mock(ctx, "dns.reverse", {addr: "1.2.3.4"}, Ok(["x"]), 0), "test-mock")
test.mock(ctx, "dns.reverse", {addr: "1.2.3.4"}, Ok(["x"]))?
test.error_kind(dns.reverse("9.9.9.9"), "test-unmatched-mock")

test.error_kind(test.linux_fake(ctx, {dry_run: "1"}), "test-linux-fake")
test.error_kind(test.linux_fake(ctx, {log: true}), "test-linux-fake")
test.error_kind(test.unix_fake(ctx, {uptime_seconds: 17}), "test-unix-fake")
test.error_kind(test.unix_fake(ctx, {log: true}), "test-unix-fake")

test.linux_fake(ctx, {log: fp"{base}/linux.jsonl"})?
let mem = linux.meminfo()?
assert mem.total == 1073741824
assert mem.free == 268435456 and mem.available == 536870912
assert mem.buffers == 67108864 and mem.cached == 134217728
assert mem.swap_total == 536870912 and mem.swap_free == 402653184
let mods = linux.modules()?.collect()
assert mods.len() == 1
assert mods[0].name == "xsh_demo" and mods[0].size == 4096
assert mods[0].used_by == ["xsh_dep"]
let log_text = fp"{base}/linux.jsonl".read_text()?
assert "op" in log_text and "meminfo" in log_text
assert "modules" in log_text
assert log_text.split("\n").len() == 3

test.linux_fake(ctx, {sysctl_value: "65535"})?
let du = linux.disk_usage()?.collect()
assert du[0].device == "rootfs" and du[0].mount == "/" and du[0].fstype == "tmpfs"
assert du[0].total == 1073741824 and du[0].used == 268435456 and du[0].available == 805306368
assert linux.disk_usage(p"/tmp")?.collect()[0].mount == "/tmp"
assert linux.is_mountpoint(p"/proc")?
assert ! linux.is_mountpoint(p"/tmp")?
assert linux.sysctl_get("kernel.pid_max")? == "65535"
test.error_kind(linux.sysctl_get("kernel..pid_max"), "linux-sysctl")
test.error_kind(linux.sysctl_set("../kernel.pid_max", "1"), "linux-sysctl")
test.error_kind(linux.set_file_attrs(p"/tmp/file", 0 - 1), "linux-file-attrs")
test.error_kind(linux.set_file_version(p"/tmp/file", 0 - 1), "linux-file-version")
test.error_kind(linux.kill_all(signal: "BOGUS"), "invalid-signal")
test.error_kind(linux.mknod(p"/tmp/file", "socket", 0, 0), "linux-mknod")

test.linux_fake(ctx, {file_attrs_flags: 250111, file_version: 7})?
let attrs = linux.file_attrs(p"{base}")?
assert attrs.flags == 250111
assert attrs.indexed_directory and attrs.secure_deletion and attrs.undelete
assert attrs.sync and attrs.dirsync and attrs.immutable and attrs.append_only
assert attrs.no_dump and attrs.no_atime and attrs.compression_requested
assert attrs.journaled_data and attrs.no_tailmerging and attrs.top_of_directory_hierarchies
assert linux.file_version(p"{base}")? == 7
let _ = linux.set_file_attrs(p"{base}", attrs.flags)
let _ = linux.set_file_version(p"{base}", 7)

test.unix_fake(ctx, {event_kind: "timeout"})?
assert unix.wait_pid1_event(timeout: 5ms)?.kind == "timeout"
test.unix_fake(ctx, {event_kind: "child", pid: 42, child_pid: 43, status_kind: "signal", status_code: 15})?
let events = unix.reap_child_events()?.collect()
assert events[0].pid == 43
assert events[0].status.signaled()
assert events[0].status.signal_number()? == 15

match root.close() {
  Ok(_) => ()
  Err(_) => ()
}
print "mock-fakes-ok"
