#!/usr/bin/env python3
"""Confinement, bounded capture and effect observation for T03b (TRF-35).

Shared by the sweep, check-only and native-test runners. Every child runs in
a disposable workdir under the ignored `.work/` scratch tree, confined (a
macOS sandbox profile, or scripts/confine-linux.sh) to writes inside that
workdir and to loopback. The same isolation is used when a
candidate is compared against frozen reference outcomes.

Nothing here writes outside the workspace worktree.
"""

import hashlib
import json
import os
import posixpath
import re
import selectors
import shutil
import signal
import stat
import subprocess
import ctypes
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True

SYSTEM_PATH = "/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin"
OUTPUT_LIMIT = 4 * 1024 * 1024
SWEEP_TIMEOUT = 60.0
SETTLE = 1.0
SNAPSHOT_ENTRIES = 50_000
SNAPSHOT_FILE_BYTES = 16 * 1024 * 1024
EVIDENCE_HEAD_BYTES = 1024
EFFECT_LIMIT = 200

RECEIPT_SCHEMA = "transfusion.compat.reference-outcome/v1"


def sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


def canonical_json(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def stream_record(data, limit=OUTPUT_LIMIT, normalized=None):
    """Bounded, deterministic description of one captured stream."""
    record = {
        "bytes": len(data),
        "sha256": sha256_bytes(data),
        "truncated": len(data) > limit,
        "head": data[:EVIDENCE_HEAD_BYTES].decode("utf-8", "backslashreplace"),
    }
    if normalized is not None:
        record["normalized_sha256"] = sha256_bytes(normalized)
        record["normalized_head"] = normalized[:EVIDENCE_HEAD_BYTES].decode("utf-8", "backslashreplace")
        record.pop("head")
    return record


NORMALIZATION_ID = "transfusion-reference-normalize/v3"
TIMING_LINE = re.compile(rb"in \d+(?:\.\d+)?(?:ms|s) \(thread time by stage: [^)]*\)")
# Host-noise rule `host-xcrun-cache`: macOS /usr/bin shims (make, git, cc) try to
# create a per-invocation cache file whose name carries a random suffix. Under
# confinement that write is refused, and the refusal names the random file.
# The suffix is host noise, not program output, so it is normalised away.
XCRUN_CACHE = re.compile(rb"xcrun_db-[A-Za-z0-9]+")

REPO_ROOT = Path(__file__).resolve().parent.parent
# Host-path rules: the host username, home tree, temporary directory and
# enclosing checkout are host facts, not program output. They are replaced by
# stable placeholders in the normalized comparison view; raw bytes stay
# digested in the receipt.
HOST_TEMP_TEXT_RE = re.compile(r"/(?:private/)?var/folders/[^/\s'\"]+/[^/\s'\"]+/T")
HOME_USER_TEXT_RE = re.compile(r"/(?:Users|home)/[^/\s'\"]+")
HOME_TREE_TEXT_RE = re.compile(r"(<home>)(?:/[^\s'\"<>]+)+")
HOST_TEMP_BYTES_RE = re.compile(rb"/(?:private/)?var/folders/[^/\s'\"]+/[^/\s'\"]+/T")
HOME_USER_BYTES_RE = re.compile(rb"/(?:Users|home)/[^/\s'\"]+")
HOME_TREE_BYTES_RE = re.compile(rb"(<home>)(?:/[^\s'\"<>]+)+")


def host_path_substitutions(extra=()):
    """Longest-first (text, replacement) pairs for host paths that must not
    appear in published normalized evidence."""
    pairs = {}

    def add(value, replacement):
        value = str(value)
        if value and value != "/" and value not in pairs:
            pairs[value] = replacement

    for value, replacement in extra:
        add(value, replacement)
    # Targeted tools truncate long location paths from the right before the
    # runner sees them, so a nested path under the lane's scratch directory
    # can survive after the enclosing checkout is replaced. Redact the lane
    # scratch prefix first to keep the residual off published receipts.
    add(str(REPO_ROOT / ".work" / REPO_ROOT.name), "<lane-scratch>")
    add(str(REPO_ROOT), "<repo>")
    if REPO_ROOT.parent.name == "wt" and REPO_ROOT.parent.parent.name == ".work":
        add(str(REPO_ROOT.parents[2]), "<main-repo>")
    home = str(Path.home())
    if home and home != "/":
        add(home, "<home>")
    try:
        proc = subprocess.run(["getconf", "DARWIN_USER_TEMP_DIR"], capture_output=True, text=True)
        darwin_temp = proc.stdout.strip()
    except OSError:
        darwin_temp = ""
    for candidate in (darwin_temp, os.environ.get("TMPDIR", "")):
        candidate = candidate.rstrip("/")
        if candidate.startswith(("/var/folders/", "/private/var/folders/")):
            add(candidate, "<host-tmp>")
            if candidate.startswith("/private/"):
                add(candidate[len("/private"):], "<host-tmp>")
            else:
                add("/private" + candidate, "<host-tmp>")
    return sorted(pairs.items(), key=lambda pair: -len(pair[0]))


def normalize_host_paths_text(text, extra=()):
    for needle, replacement in host_path_substitutions(extra):
        text = text.replace(needle, replacement)
    text = HOST_TEMP_TEXT_RE.sub("<host-tmp>", text)
    text = HOME_USER_TEXT_RE.sub("<home>", text)
    return HOME_TREE_TEXT_RE.sub("<home>", text)


def normalize_host_paths_bytes(data, extra=()):
    for needle, replacement in host_path_substitutions(extra):
        data = data.replace(needle.encode("utf-8"), replacement.encode("utf-8"))
    data = HOST_TEMP_BYTES_RE.sub(b"<host-tmp>", data)
    data = HOME_USER_BYTES_RE.sub(b"<home>", data)
    return HOME_TREE_BYTES_RE.sub(b"<home>", data)


def host_leak_needles():
    """Strings that identify this host or checkout and must never appear in a
    published receipt."""
    needles = {
        str(Path.home()), str(REPO_ROOT), "/Users/", "/var/folders/",
        "/private/var/folders/", "/private/tmp/", ".work/t03b",
    }
    if REPO_ROOT.parent.name == "wt" and REPO_ROOT.parent.parent.name == ".work":
        needles.add(str(REPO_ROOT.parents[2]))
    try:
        proc = subprocess.run(["getconf", "DARWIN_USER_TEMP_DIR"], capture_output=True, text=True)
        temp = proc.stdout.strip().rstrip("/")
    except OSError:
        temp = ""
    for value in (temp, os.environ.get("TMPDIR", "").rstrip("/")):
        if value.startswith(("/var/folders/", "/private/var/folders/")):
            needles.add(value)
            if value.startswith("/private/"):
                needles.add(value[len("/private"):])
            else:
                needles.add("/private" + value)
    return sorted(n for n in needles if n and n != "/")


def leak_problems(label, value, needles=None):
    """Report every host-path fragment in a published JSON value."""
    needles = needles if needles is not None else host_leak_needles()
    text = value if isinstance(value, str) else json.dumps(value, sort_keys=True, ensure_ascii=False)
    matched = [needle for needle in needles if needle in text]
    # A shorter needle contained in a longer match is the same leak.
    maximal = [n for n in matched if not any(n != other and n in other for other in matched)]
    return ["%s leaks host path %r" % (label, needle) for needle in maximal]


def normalize_stream(data, paths):
    """Replace host-specific absolute paths, measured timings and host-noise
    cache names with stable placeholders so a reference outcome is comparable
    across hosts."""
    for needle, replacement in paths:
        if needle:
            data = data.replace(needle, replacement)
    data = normalize_host_paths_bytes(data)
    data = XCRUN_CACHE.sub(b"xcrun_db-<rand>", data)
    return TIMING_LINE.sub(b"in <t> (thread time by stage: <t>)", data)


def path_substitutions(base, work, wires, binary):
    """Longest-first (needle bytes, replacement) pairs for normalize_stream."""
    pairs = {}
    for value, replacement in (
        (str(Path(binary).resolve()), b"<tool>"),
        (str(binary), b"<tool>"),
        (str(Path(work).resolve()), b"<work>"),
        (str(work), b"<work>"),
        (str(Path(wires).resolve()), b"<wires>"),
        (str(wires), b"<wires>"),
        (str(Path(base).resolve()), b"<case-root>"),
        (str(base), b"<case-root>"),
    ):
        if value and value not in pairs:
            pairs[value] = replacement
    for name, path in sorted(FIXTURE_TOOLS.items()):
        pairs.setdefault(str(Path(path).resolve()), ("<" + name + ">").encode())
        pairs.setdefault(str(path), ("<" + name + ">").encode())
    for needle, replacement in host_path_substitutions():
        pairs.setdefault(needle, replacement.encode("utf-8"))
    return sorted(((k.encode("utf-8"), v) for k, v in pairs.items()), key=lambda kv: -len(kv[0]))


def _describe_file(path, rel, problems):
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except OSError as error:
        problems.append("could not observe %s: errno %s" % (rel, error.errno))
        return "unreadable"
    try:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode):
            problems.append("%s changed kind during observation" % rel)
            return "incomplete"
        if info.st_size > SNAPSHOT_FILE_BYTES:
            problems.append("%s exceeds the %d-byte observation limit" % (rel, SNAPSHOT_FILE_BYTES))
            return "incomplete"
        digest = hashlib.sha256()
        remaining = SNAPSHOT_FILE_BYTES + 1
        while remaining > 0:
            chunk = os.read(fd, min(remaining, 1 << 20))
            if not chunk:
                break
            digest.update(chunk)
            remaining -= len(chunk)
        if remaining == 0:
            problems.append("%s exceeds the %d-byte observation limit" % (rel, SNAPSHOT_FILE_BYTES))
            return "incomplete"
        return "file %04o %d %s" % (stat.S_IMODE(info.st_mode), info.st_size, digest.hexdigest())
    finally:
        os.close(fd)


def snapshot(directory, problems):
    """Every entry under directory by kind. Symbolic links are not followed."""
    effects = {}
    pending = [Path(directory)]
    walked = 0
    while pending:
        current = pending.pop()
        try:
            entries = sorted(os.scandir(current), key=lambda e: e.name)
        except OSError as error:
            effects[Path(current).relative_to(directory).as_posix() + "/"] = "unlistable %s" % error.errno
            continue
        for entry in entries:
            walked += 1
            if walked > SNAPSHOT_ENTRIES:
                problems.append("left more than %d entries" % SNAPSHOT_ENTRIES)
                return effects
            rel = Path(entry.path).relative_to(directory).as_posix()
            mode = entry.stat(follow_symlinks=False).st_mode
            if stat.S_ISLNK(mode):
                effects[rel] = "symlink " + os.readlink(entry.path)
            elif stat.S_ISDIR(mode):
                effects[rel] = "dir %04o" % stat.S_IMODE(mode)
                pending.append(Path(entry.path))
            elif stat.S_ISREG(mode):
                effects[rel] = _describe_file(entry.path, rel, problems)
            elif stat.S_ISFIFO(mode):
                effects[rel] = "fifo"
            elif stat.S_ISSOCK(mode):
                effects[rel] = "socket"
            elif stat.S_ISCHR(mode):
                effects[rel] = "char-device"
            elif stat.S_ISBLK(mode):
                effects[rel] = "block-device"
            else:
                effects[rel] = "other %s" % oct(stat.S_IFMT(mode))
    return effects


def effect_changes(before, after):
    """Entries that differ between two snapshots, sorted by path."""
    changes = []
    for path in sorted(set(before) | set(after)):
        old = before.get(path)
        new = after.get(path)
        if old == new:
            continue
        if old is None:
            change = "created"
        elif new is None:
            change = "removed"
        elif old.split(" ", 1)[0] != new.split(" ", 1)[0]:
            change = "kind-changed"
        else:
            change = "modified"
        changes.append({"path": path, "change": change, "before": old, "after": new})
    return changes


class _ProcBsdInfo(ctypes.Structure):
    _fields_ = [
        ("pbi_flags", ctypes.c_uint32), ("pbi_status", ctypes.c_uint32),
        ("pbi_xstatus", ctypes.c_uint32), ("pbi_pid", ctypes.c_uint32),
        ("pbi_ppid", ctypes.c_uint32), ("pbi_uid", ctypes.c_uint32),
        ("pbi_gid", ctypes.c_uint32), ("pbi_ruid", ctypes.c_uint32),
        ("pbi_rgid", ctypes.c_uint32), ("pbi_svuid", ctypes.c_uint32),
        ("pbi_svgid", ctypes.c_uint32), ("rfu_1", ctypes.c_uint32),
        ("pbi_comm", ctypes.c_char * 16), ("pbi_name", ctypes.c_char * 32),
        ("pbi_nfiles", ctypes.c_uint32), ("pbi_pgid", ctypes.c_uint32),
        ("pbi_pjobc", ctypes.c_uint32), ("e_tdev", ctypes.c_uint32),
        ("e_tpgid", ctypes.c_uint32), ("pbi_nice", ctypes.c_int32),
        ("pbi_start_tvsec", ctypes.c_uint64), ("pbi_start_tvusec", ctypes.c_uint64),
    ]


class _ProcTaskInfo(ctypes.Structure):
    _fields_ = [
        ("pti_virtual_size", ctypes.c_uint64), ("pti_resident_size", ctypes.c_uint64),
        ("pti_total_user", ctypes.c_uint64), ("pti_total_system", ctypes.c_uint64),
        ("pti_threads_user", ctypes.c_uint64), ("pti_threads_system", ctypes.c_uint64),
        ("pti_policy", ctypes.c_int32), ("pti_faults", ctypes.c_int32),
        ("pti_pageins", ctypes.c_int32), ("pti_cow_faults", ctypes.c_int32),
        ("pti_messages_sent", ctypes.c_int32), ("pti_messages_received", ctypes.c_int32),
        ("pti_syscalls_mach", ctypes.c_int32), ("pti_syscalls_unix", ctypes.c_int32),
        ("pti_csw", ctypes.c_int32), ("pti_threadnum", ctypes.c_int32),
        ("pti_numrunning", ctypes.c_int32), ("pti_priority", ctypes.c_int32),
    ]


_LIBPROC = []


def _libproc():
    if not _LIBPROC:
        lib = None
        try:
            lib = ctypes.CDLL("/usr/lib/libproc.dylib")
            lib.proc_listallpids.argtypes = [ctypes.c_void_p, ctypes.c_int]
            lib.proc_listallpids.restype = ctypes.c_int
            lib.proc_pidinfo.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.c_uint64,
                                         ctypes.c_void_p, ctypes.c_int]
            lib.proc_pidinfo.restype = ctypes.c_int
        except (OSError, AttributeError):
            lib = None
        _LIBPROC.append(lib)
    return _LIBPROC[0]


def _all_pids():
    if sys.platform == "linux":
        return [int(name) for name in os.listdir("/proc") if name.isdigit()]
    lib = _libproc()
    if lib is None:
        return None
    capacity = 4096
    while True:
        buf = (ctypes.c_int * capacity)()
        count = lib.proc_listallpids(ctypes.byref(buf), ctypes.sizeof(buf))
        if count <= 0:
            return None
        if count < capacity:
            return [buf[i] for i in range(count)]
        capacity = count + 256


def group_alive(pgid):
    try:
        os.killpg(pgid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def kill_group(pgid):
    try:
        os.killpg(pgid, signal.SIGKILL)
    except ProcessLookupError:
        pass


PS_TIMEOUT = 30.0
PS_ATTEMPTS = 4
PS_RSS_TIMEOUT = 5.0
MEMORY_CHECK_INTERVAL = 0.2


def _linux_stat(pid):
    """(state, process group, RSS in KiB) from /proc/PID/stat, or None once it is gone."""
    try:
        with open("/proc/%d/stat" % pid, "rb") as handle:
            fields = handle.read().rpartition(b") ")[2].split()
    except OSError:
        return None
    return fields[0], int(fields[2]), int(fields[21]) * (os.sysconf("SC_PAGESIZE") // 1024)


def _linux_session(session):
    stats = []
    for pid in _all_pids():
        try:
            if os.getsid(pid) != session:
                continue
        except ProcessLookupError:
            continue
        stat = _linux_stat(pid)
        if stat is not None and stat[0] not in (b"Z", b"X"):
            stats.append(stat)
    return stats


def session_groups(session):
    if sys.platform == "linux":
        return {group for _, group, _ in _linux_session(session)}
    pids = _all_pids()
    if pids is not None:
        lib = _libproc()
        info = _ProcBsdInfo()
        groups = set()
        for pid in pids:
            try:
                if os.getsid(pid) != session:
                    continue
            except ProcessLookupError:
                continue
            try:
                got = lib.proc_pidinfo(pid, 3, 0, ctypes.byref(info), ctypes.sizeof(info))
            except Exception:
                got = 0
            if got == ctypes.sizeof(info) and info.pbi_status == 5:
                continue
            try:
                groups.add(os.getpgid(pid))
            except ProcessLookupError:
                pass
        return groups
    error = None
    stdout = None
    for attempt in range(PS_ATTEMPTS):
        try:
            processes = subprocess.run(
                ["/bin/ps", "-A", "-o", "pid,stat"], capture_output=True,
                env={"LC_ALL": "C", "PATH": SYSTEM_PATH}, text=True, check=True, timeout=PS_TIMEOUT,
            )
            stdout = processes.stdout
            break
        except (subprocess.SubprocessError, OSError) as caught:
            error = caught
            time.sleep(0.5 * (attempt + 1))
    if stdout is None:
        raise ValueError("cannot inspect process session %s: %s" % (session, error))
    groups = set()
    for line in processes.stdout.splitlines()[1:]:
        parts = line.split(None, 1)
        if len(parts) != 2:
            continue
        pid_text, state = parts
        if state.startswith("Z"):
            continue
        pid = int(pid_text)
        try:
            if os.getsid(pid) == session:
                groups.add(os.getpgid(pid))
        except ProcessLookupError:
            pass
    return groups


def stop_session(child):
    kill_group(child.pid)
    deadline = time.monotonic() + SETTLE
    while True:
        try:
            groups = session_groups(child.pid)
        except ValueError:
            kill_group(child.pid)
            return False
        if not groups:
            break
        for group in groups:
            kill_group(group)
        if time.monotonic() >= deadline:
            return False
        time.sleep(0.02)
    try:
        child.wait(timeout=max(0.0, deadline - time.monotonic()))
    except subprocess.TimeoutExpired:
        return False
    return True


class Captured(object):
    def __init__(self, status, stdout, stderr, timed_out, overflow, memory_capped=False):
        self.status = status
        self.stdout = stdout
        self.stderr = stderr
        self.timed_out = timed_out
        self.overflow = overflow
        self.memory_capped = memory_capped


def session_rss(session):
    """Sum resident memory (KiB) of every live process in a session, or None."""
    if sys.platform == "linux":
        return sum(rss for _, _, rss in _linux_session(session))
    pids = _all_pids()
    if pids is not None:
        lib = _libproc()
        task = _ProcTaskInfo()
        total = 0
        for pid in pids:
            try:
                if os.getsid(pid) != session:
                    continue
            except ProcessLookupError:
                continue
            try:
                got = lib.proc_pidinfo(pid, 4, 0, ctypes.byref(task), ctypes.sizeof(task))
            except Exception:
                continue
            if got == ctypes.sizeof(task):
                total += task.pti_resident_size // 1024
        return total
    try:
        processes = subprocess.run(
            ["/bin/ps", "-A", "-o", "pid,rss,stat"], capture_output=True,
            env={"LC_ALL": "C", "PATH": SYSTEM_PATH}, text=True, check=True, timeout=PS_RSS_TIMEOUT,
        )
    except (subprocess.SubprocessError, OSError):
        return None
    total = 0
    lines = processes.stdout.splitlines()
    for line in lines[1:]:
        parts = line.split()
        if len(parts) != 3:
            continue
        try:
            pid, rss = int(parts[0]), int(parts[1])
        except ValueError:
            continue
        if parts[2].startswith("Z"):
            continue
        try:
            if os.getsid(pid) == session:
                total += rss
        except ProcessLookupError:
            pass
    return total


def note_exception(error, note):
    """Attach a note to an exception on Python versions without BaseException.add_note."""
    add_note = getattr(error, "add_note", None)
    if add_note is not None:
        add_note(note)
        return
    notes = getattr(error, "__notes__", None)
    if notes is None:
        notes = []
        try:
            error.__notes__ = notes
        except AttributeError:
            return
    notes.append(note)


def collect(child, timeout, problems, memory_limit_mb=None):
    """Read both streams while the child runs, stopping it when either
    exceeds OUTPUT_LIMIT, the watchdog fires, or its session exceeds
    memory_limit_mb. Returns its wait status."""
    buffers = {child.stdout: bytearray(), child.stderr: bytearray()}
    names = {child.stdout: "stdout", child.stderr: "stderr"}
    selector = selectors.DefaultSelector()
    started = time.monotonic()
    deadline = started + timeout
    exited_at = None
    timed_out = False
    cleanup_verified = False
    overflow = False
    memory_capped = False
    next_memory_check = started
    now = started

    def drain(wait):
        nonlocal overflow
        for key, _ in selector.select(wait):
            stream = key.fileobj
            try:
                chunk = os.read(stream.fileno(), 65536)
            except BlockingIOError:
                continue
            if not chunk:
                selector.unregister(stream)
                continue
            room = OUTPUT_LIMIT + 1 - len(buffers[stream])
            if room > 0:
                buffers[stream] += chunk[:room]
            if not overflow and len(buffers[stream]) > OUTPUT_LIMIT:
                problems.append("%s exceeded %d bytes while running" % (names[stream], OUTPUT_LIMIT))
                overflow = True

    try:
        for stream in buffers:
            os.set_blocking(stream.fileno(), False)
            selector.register(stream, selectors.EVENT_READ)
        while True:
            drain(0.02)
            now = time.monotonic()
            if child.poll() is not None and exited_at is None:
                exited_at = now
            if overflow:
                break
            if not selector.get_map() and exited_at is not None:
                break
            if exited_at is not None and now - exited_at > SETTLE:
                break
            if exited_at is None and now > deadline:
                problems.append("timed out after %gs" % timeout)
                timed_out = True
                break
            if memory_limit_mb is not None and exited_at is None and now >= next_memory_check:
                next_memory_check = now + MEMORY_CHECK_INTERVAL
                rss = session_rss(child.pid)
                if rss is not None and rss > memory_limit_mb * 1024:
                    problems.append("exceeded %d MiB memory cap (%d KiB RSS)" % (memory_limit_mb, rss))
                    memory_capped = True
                    break
        if timed_out or overflow or memory_capped:
            cleanup_verified = stop_session(child)
            if not cleanup_verified:
                problems.append("left processes running after forced cleanup")
        else:
            settled = time.monotonic() + SETTLE
            while not overflow and group_alive(child.pid) and time.monotonic() < settled:
                drain(0.02)
            sibling_deadline = min(deadline, time.monotonic() + 3 * SETTLE)
            try:
                siblings = session_groups(child.pid)
                while siblings and not overflow and not group_alive(child.pid) and time.monotonic() < sibling_deadline:
                    drain(0.05)
                    siblings = session_groups(child.pid)
            except ValueError as error:
                problems.append("could not verify process session cleanup: %s" % error)
                siblings = set()
            if group_alive(child.pid) or siblings:
                problems.append("left processes running after exit")
                if not stop_session(child):
                    problems.append("left processes running after forced cleanup")
        end = time.monotonic() + SETTLE
        while selector.get_map() and time.monotonic() < end:
            drain(0.02)
    except BaseException as error:
        try:
            if not stop_session(child):
                note_exception(error, "processes survived forced cleanup")
        except (OSError, ValueError, subprocess.SubprocessError) as cleanup_error:
            note_exception(error, "could not verify process cleanup: %s" % cleanup_error)
        raise
    finally:
        selector.close()
        for stream in buffers:
            stream.close()
    timeout_status = child.poll() if not (timed_out or overflow or memory_capped) else child.poll()
    return Captured(
        timeout_status,
        bytes(buffers[child.stdout][:OUTPUT_LIMIT]),
        bytes(buffers[child.stderr][:OUTPUT_LIMIT]),
        timed_out and cleanup_verified and not overflow and not memory_capped,
        overflow,
        memory_capped,
    )


# Isolation policy shared by every reference run:
#   - no file writes outside the disposable work dir (plus the null/tty device
#     nodes and the pseudoterminal pair a tty fixture legitimately needs);
#   - no network except loopback bind/inbound/outbound, so local HTTP and
#     socket fixtures work while every external destination stays denied;
#   - process listing is not granted (macOS sandbox-exec denies it), so tests
#     that call ps/process.list are classified host-blocked, never passed.
SANDBOX_PROFILE = """(version 1)
(allow default)
(deny network*)
(allow network-bind (local ip "localhost:*"))
(allow network-inbound (local ip "localhost:*"))
(allow network-outbound (remote ip "localhost:*"))
(deny file-write*)
(allow file-write* (subpath "{work}"))
(allow file-write* (literal "/dev/null"))
(allow file-write* (literal "/dev/tty"))
(allow file-write* (literal "/dev/dtracehelper"))
(allow file-write* (literal "/dev/ptmx"))
(allow file-write* (regex #"^/dev/ttys[0-9]+$"))
"""


def sandbox_profile(work, extra_write_roots=()):
    lines = [SANDBOX_PROFILE.format(work=os.path.realpath(str(work)))]
    for root in extra_write_roots:
        lines.append('(allow file-write* (subpath "%s"))\n' % os.path.realpath(str(root)))
    return "".join(lines).encode("utf-8")


# The unprivileged account that Linux runs use, as an ordinary user's runs do on macOS.
LINUX_UID = 1000
CONFINEMENT = "linux-namespaces" if sys.platform == "linux" else "macos-sandbox-exec"
HOST_SCOPE = "linux-x86_64" if sys.platform == "linux" else "macos-arm64"
LINUX_LAUNCHER = REPO_ROOT / "scripts/confine-linux.sh"


def confine(command, profile_path, roots):
    """Wrap a command so that it writes only inside `roots` and reaches only loopback."""
    if sys.platform != "linux":
        return ["/usr/bin/sandbox-exec", "-f", str(profile_path)] + list(command)
    if os.geteuid() != 0:
        raise SystemExit("confinement on Linux needs root to make its namespaces")
    return [str(LINUX_LAUNCHER), str(LINUX_UID), ":".join(os.path.realpath(str(r)) for r in roots)] + list(command)


def profile_bytes(profile):
    """What `confinement` digests name: the seatbelt profile, or the Linux launcher."""
    return LINUX_LAUNCHER.read_bytes() if sys.platform == "linux" else profile


def give(path):
    """Hand a disposable tree to the account that confined runs use."""
    if sys.platform == "linux":
        subprocess.run(["chown", "-Rh", "%d:%d" % (LINUX_UID, LINUX_UID), "--", str(path)], check=True)


def tripwires(directory, log):
    """PATH wires that log an interpreter invoked by bare name."""
    directory.mkdir(parents=True, exist_ok=True)
    for name in ("xsh", "zxsh"):
        tool = directory / name
        tool.write_text(
            "#!/bin/sh\n"
            'printf "%%s\\n" "%s $*" >> "%s"\n'
            'echo "transfusion: tripwire %s was invoked" >&2\n'
            "exit 97\n" % (name, log, name),
            encoding="utf-8",
        )
        tool.chmod(0o755)


def fixture_wires(wires, tools):
    """Symlink the named fixture tools onto the wires directory."""
    for name, path in sorted(tools.items()):
        link = wires / name
        if link.exists() or link.is_symlink():
            link.unlink()
        link.symlink_to(Path(path).resolve())


def resolve_fixture_tools():
    """The tools swept scripts may launch by bare name, resolved on this host."""
    tools = {}
    python = shutil.which("python3") or sys.executable
    if python:
        tools["python3"] = python
    for name in ("openssl",):
        found = shutil.which(name)
        if found:
            tools[name] = found
    return tools


FIXTURE_TOOLS = resolve_fixture_tools()


def base_env(work, wires):
    return {
        "PATH": "%s:%s" % (wires, SYSTEM_PATH),
        "HOME": str(work),
        "TMPDIR": str(work / "tmp"),
        "LANG": "C.UTF-8",
        "LC_ALL": "C.UTF-8",
        "XSH_PREPARED_CACHE": "off",
        # Isolation policy `git-ceiling`: stop git repository discovery at the
        # disposable run root so a `git` invocation inside a fixture can never
        # observe the enclosing Transfusion checkout (or its working tree).
        "GIT_CEILING_DIRECTORIES": str(Path(work).resolve().parent),
    }


def run_observed(binary, argv, work, wires, base, timeout=SWEEP_TIMEOUT,
                 confinement=CONFINEMENT, stdin_devnull=True):
    """Run `binary argv...` in `work` with confined writes, bounded streams
    and process-group cleanup. Returns (record_parts, Captured, files)."""
    problems = []
    before = snapshot(work, problems)
    staged_problems = list(problems)
    profile = sandbox_profile(work)
    profile_path = base / "sandbox.sb"
    profile_path.write_bytes(profile)
    canonical_profile = sandbox_profile("<work>")
    command = [str(binary)] + list(argv)
    if confinement == CONFINEMENT:
        give(work)
        command = confine(command, profile_path, [work])
    env = base_env(work, wires)
    child = subprocess.Popen(
        command,
        cwd=str(work),
        env=env,
        stdin=subprocess.DEVNULL if stdin_devnull else None,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        start_new_session=True,
        restore_signals=True,
    )
    captured_problems = []
    captured = collect(child, timeout, captured_problems)
    post_problems = []
    after = snapshot(work, post_problems)
    changes = effect_changes(before, after)
    wire_log = base / "tripwire.log"
    return {
        "problems": staged_problems + captured_problems + post_problems,
        "wire_log": wire_log,
        "before": before,
        "after": after,
        "changes": changes,
        "profile_sha256": sha256_bytes(profile_bytes(canonical_profile)),
        "env": env,
        "command": command,
        "captured": captured,
        "paths": path_substitutions(base, work, wires, binary),
    }


def mojibake(text):
    return text.encode("utf-8", "surrogateescape").decode("utf-8", "replace")


def termination_of(captured):
    if captured.timed_out:
        return {"kind": "timeout"}
    if captured.overflow:
        return {"kind": "output-overflow"}
    if captured.status is None:
        return {"kind": "unknown"}
    if captured.status < 0:
        return {"kind": "signal", "value": -captured.status}
    return {"kind": "exit", "value": captured.status}


def placeholder_env(env, paths):
    """Environment with host-specific paths replaced by placeholders."""
    result = {}
    for key, value in sorted(env.items()):
        if key == "PATH":
            result[key] = "<wires>:" + SYSTEM_PATH
            continue
        data = value.encode("utf-8")
        for needle, replacement in paths:
            data = data.replace(needle, replacement)
        result[key] = data.decode("utf-8", "backslashreplace")
    return result


def record_observation(case_meta, observed, extra=None):
    """Build one frozen reference-outcome record from an observation."""
    captured = observed["captured"]
    termination = termination_of(captured)
    problems = list(observed["problems"])
    paths = observed["paths"]
    changes = observed["changes"]
    effects = {
        "count": len(changes),
        "changes": changes[:EFFECT_LIMIT],
        "omitted": max(0, len(changes) - EFFECT_LIMIT),
    }
    if observed["wire_log"].exists():
        invocations = observed["wire_log"].read_text(encoding="utf-8").splitlines()
        effects["wire_log"] = invocations
        problems.append("invoked an interpreter through PATH: " + "; ".join(invocations))
    record = {
        "schema": RECEIPT_SCHEMA,
        "case_id": case_meta["case_id"],
        "path": case_meta["path"],
        "root": case_meta["root"],
        "category": case_meta["category"],
        "denominator": case_meta["denominator"],
        "disposition": case_meta["disposition"],
        "named_rule": case_meta.get("named_rule"),
        "normalization": NORMALIZATION_ID,
        "runner": case_meta["runner"],
        "staged": case_meta["staged"],
        "confinement": {
            "kind": "macos-sandbox-exec",
            "profile_sha256": observed["profile_sha256"],
            "write_roots": ["work"],
            "network": "denied",
            "system_path": SYSTEM_PATH,
            "watchdog_seconds": SWEEP_TIMEOUT,
            "output_limit_bytes": OUTPUT_LIMIT,
            "env_placeholders": ["<work>", "<wires>", "<tool>", "<case-root>", "<python3>", "<openssl>"],
        },
        "env": placeholder_env(observed["env"], paths),
        "path_wires": ["xsh-tripwire", "zxsh-tripwire", "python3", "openssl"],
        "termination": termination,
        "exit": captured.status if termination["kind"] == "exit" else None,
        "stdout": stream_record(captured.stdout, normalized=normalize_stream(captured.stdout, paths)),
        "stderr": stream_record(captured.stderr, normalized=normalize_stream(captured.stderr, paths)),
        "effects": effects,
        "problems": problems,
    }
    if extra:
        record.update(extra)
    return record


def record_verdict(record):
    termination = record["termination"]
    problems = record["problems"]
    if record.get("disposition") == "sweep-unmeasured":
        return "unmeasured"
    if any("timed out after" in p for p in problems) or termination["kind"] == "timeout":
        return "timeout"
    if termination["kind"] == "output-overflow" or any("exceeded" in p for p in problems):
        return "output-overflow"
    if termination["kind"] == "signal":
        return "signaled"
    if any("left processes running" in p or "cannot inspect" in p for p in problems):
        return "invalid"
    if record.get("setup_error"):
        return "invalid"
    return "recorded"


def confinement_blocked(record):
    """True when the stderr excerpt shows the sandbox denied an operation."""
    text = record["stderr"].get("normalized_head", record["stderr"].get("head", ""))
    lowered = text.lower()
    return "operation not permitted" in lowered or ("not allowed" in lowered and "sandbox" in lowered)


def merge_records(path, records):
    """Replace records in a JSONL file keyed by case_id, in case_id order."""
    existing = {}
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            record = json.loads(line)
            existing[record["case_id"]] = record
    for record in records:
        existing[record["case_id"]] = record
    ordered = [existing[key] for key in sorted(existing)]
    data = "".join(json.dumps(record, sort_keys=True, ensure_ascii=False) + "\n" for record in ordered).encode("utf-8")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return len(ordered), sha256_bytes(data)


def read_records(path):
    records = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if line.strip():
            records.append(json.loads(line))
    return records


def case_slug(case_id):
    return "".join(ch if ch.isalnum() or ch in "-._" else "__" for ch in case_id)
