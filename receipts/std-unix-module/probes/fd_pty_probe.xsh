let root = fs.cwd()? / ".probe-unix-path"
root.mkdir()
let file = root / "data"
file.write("abcdef")
let fd = unix.open_fd(file)?
let saved = unix.duplicate_fd(fd, min_fd: 100)?
let ok_saved = saved >= 100 and saved != fd
print f"dup={ok_saved}"
let ab = unix.read_fd(fd, 2)?
let ok_ab = ab == b"ab"
print f"ab={ok_ab}"
let cd = unix.read_fd(saved, 2)?
let ok_cd = cd == b"cd"
print f"cd={ok_cd}"
unix.close_fd(saved)
let ef = unix.read_fd(fd, 2)?
let ok_ef = ef == b"ef"
print f"ef={ok_ef}"
test.error_kind(unix.read_fd(saved, 1), "unix-read-fd")
test.error_kind(unix.close_fd(saved), "unix-close-fd")
unix.close_fd(fd)
let fd2 = unix.open_fd(file)?
let ok_seek = unix.seek_fd(fd2, 3)? == 3
print f"seek={ok_seek}"
let de = unix.read_fd(fd2, 2)?
let ok_de = de == b"de"
print f"de={ok_de}"
let ok_seekend = unix.seek_fd(fd2, -1, whence: "end")? == 5
print f"seekend={ok_seekend}"
let ff = unix.read_fd(fd2, 1)?
let ok_ff = ff == b"f"
print f"f={ok_ff}"
let polled = unix.poll_fd(fd2, ["readable"], timeout_ms: 100)?
let ok_poll = "readable" in polled
print f"poll={ok_poll}"
unix.close_fd(fd2)
let closed_events = unix.poll_fd(fd2, [])?
let ok_closed = closed_events == ["invalid"]
print f"poll_closed={ok_closed}"
let log = root / "log"
let sink = unix.open_fd(p"/dev/null")?
unix.redirect_fd(sink, log, write: true, append: true, mode: 0o600)?
let wr = unix.write_fd(sink, b"xy")?
let ok_wr = wr == 2
print f"wr={ok_wr}"
unix.close_fd(sink)
let logtext = log.read_text()?
let ok_log = logtext == "xy"
print f"log={ok_log}"
let existing = root / "existing"
existing.write("prefix")
let sink2 = unix.open_fd(p"/dev/null")?
unix.redirect_fd(sink2, existing, write: true, append: true, mode: 0o600, exact_create_mode: true)?
let wsuf = unix.write_fd(sink2, b"suffix")?
let ok_suf = wsuf == 6
print f"suf={ok_suf}"
unix.close_fd(sink2)
let extext = existing.read_text()?
let ok_exact = extext == "prefixsuffix"
print f"exact={ok_exact}"
let fl = unix.open_fd(file)?
unix.set_fd_flags(fl, ["nonblock"])?
print "flags=true"
let nready = unix.notify_ready(fl)?
print f"notify_ready={nready}"
unix.notify_close(fl)
let pty = unix.open_pty()?
let pty_ok = pty.name.starts_with("/dev/") and pty.master > 2 and pty.replica > 2
print f"pty_ok={pty_ok}"
unix.set_window_size(rows: 24, cols: 80, xpixel: 1, ypixel: 2, fd: pty.replica)?
let ws = unix.window_size(pty.master)?
let ok_ws = ws.rows == 24 and ws.cols == 80 and ws.xpixel == 1 and ws.ypixel == 2
print f"ws={ok_ws}"
print f"isatty={unix.isatty(pty.replica)}"
unix.close_fd(pty.master)
unix.close_fd(pty.replica)
test.error_kind(unix.close_fd(1), "invalid-argument")
test.error_kind(unix.close_fd(-1), "invalid-argument")
test.error_kind(unix.read_fd(-1, 1), "unix-read-fd")
test.error_kind(unix.read_fd(0, 0), "unix-read-fd")
let missing = root / "missing"
test.error_kind(unix.open_fd(missing), "unix-open-fd")
test.error_kind(unix.redirect_fd(-1, log, write: true), "unix-redirect-fd")
test.error_kind(unix.redirect_fd(1, log, append: true), "unix-redirect-fd")
test.error_kind(unix.redirect_fd(1, log, write: true, mode: 4096), "unix-redirect-fd")
test.error_kind(unix.redirect_fd(1, log, exact_create_mode: true), "unix-redirect-fd")
test.error_kind(unix.dup_fd(-1, 1), "unix-dup-fd")
test.error_kind(unix.duplicate_fd(-1), "unix-duplicate-fd")
test.error_kind(unix.duplicate_fd(0, min_fd: -1), "unix-duplicate-fd")
test.error_kind(unix.poll_fd(-1, ["readable"]), "unix-poll-fd")
test.error_kind(unix.poll_fd(0, ["unknown"]), "unix-poll-fd")
test.error_kind(unix.poll_fd(0, [], timeout_ms: -2), "unix-poll-fd")
test.error_kind(unix.set_window_size(rows: -1, cols: 80), "invalid-argument")
test.error_kind(unix.set_window_size(rows: 24, cols: 70000), "invalid-argument")
test.error_kind(unix.seek_fd(-1, 0), "unix-seek-fd")
test.error_kind(unix.seek_fd(0, -1), "unix-seek-fd")
test.error_kind(unix.seek_fd(0, 0, whence: "bogus"), "unix-seek-fd")
test.error_kind(unix.set_fd_flags(-1, []), "invalid-argument")
test.error_kind(unix.set_fd_flags(0, ["bogus"]), "invalid-argument")
print "neg-ok"
