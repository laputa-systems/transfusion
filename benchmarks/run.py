#!/usr/bin/env python3
"""P10 benchmark harness: matched alternating A/B samples for bxsh vs Rust XSH.

Scope: macOS arm64 only, Python 3 standard library only.
The harness never downloads anything and never edits benchmark inputs.
"""

import argparse
import hashlib
import json
import math
import os
import platform
import shutil
import signal
import subprocess
import sys
import threading
import time
from pathlib import Path

RAW_SCHEMA = "p10-bench-sample/1"
SUMMARY_SCHEMA = "p10-summary/1"
REPO_ROOT = Path(__file__).resolve().parent.parent
WORKLOAD_ROOT = REPO_ROOT / "benchmarks" / "workloads"

MAIN_CELLS = [
    {
        "name": "xsh-trivial",
        "binary": "xsh",
        "argv": ["main.xsh"],
        "workload": "trivial",
        "description": "xsh startup on a 1-line pure file (no output)",
        "artifact": None,
    },
    {
        "name": "xsh-small",
        "binary": "xsh",
        "argv": ["main.xsh"],
        "workload": "small",
        "description": "xsh small script (S1 s1-arithmetic equivalent)",
        "artifact": None,
    },
    {
        "name": "xsh-medium",
        "binary": "xsh",
        "argv": ["main.xsh"],
        "workload": "medium",
        "description": "xsh medium script with modules, typed functions and Result/error patterns",
        "artifact": None,
    },
    {
        "name": "xsh-fs-tree",
        "binary": "xsh",
        "argv": ["main.xsh"],
        "workload": "fs-tree",
        "description": "xsh filesystem tree read/write (S1 s1-host-service equivalent)",
        "artifact": "data/result.txt",
    },
    {
        "name": "xsht-test",
        "binary": "xsht",
        "argv": ["test"],
        "workload": "test-fixture",
        "description": "xsht test discovery and execution of one test declaration",
        "artifact": None,
    },
    {
        "name": "xsht-test-list-json",
        "binary": "xsht",
        "argv": ["test", "--list-json"],
        "workload": "test-fixture",
        "description": "xsht test --list-json on one test declaration (reference supports; candidate ignores flag)",
        "artifact": None,
    },
    {
        "name": "xsh-help",
        "binary": "xsh",
        "argv": ["--help"],
        "workload": "empty",
        "description": "xsh --help (reference supports; candidate refuses)",
        "artifact": None,
    },
]

STAGE_SIZES = [0, 8, 32, 128, 512]
CACHE_WORKLOADS = ["small", "medium"]
MODES = ["warm", "cold"]
ROLES = ["candidate", "reference"]

BASE_ENV = {
    "PATH": "/usr/bin:/bin:/usr/sbin:/sbin",
    "LANG": "C",
    "LC_ALL": "C",
    "TZ": "UTC",
    "BLOOD_COLOR": "never",
}

RAW_REQUIRED = [
    "schema",
    "group",
    "cell",
    "mode",
    "role",
    "seq",
    "pair",
    "order_in_pair",
    "binary_name",
    "binary_role",
    "binary_path",
    "binary_sha256",
    "binary_bytes",
    "argv",
    "cwd",
    "env",
    "exit_code",
    "timeout",
    "wall_ns",
    "cpu_user_ns",
    "cpu_sys_ns",
    "cpu_ns",
    "maxrss_bytes",
    "stdout_bytes",
    "stdout_sha256",
    "stderr_bytes",
    "stderr_sha256",
    "stdout_preview",
    "stderr_preview",
    "home_cache_files",
    "artifact_present",
    "artifact_sha256",
    "artifact_bytes",
    "started_at",
]


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


def sanitize_text(text, tokens):
    if text is None:
        return None
    out = str(text)
    for real, token in tokens:
        out = out.replace(str(real), token)
    return out


def sanitize_obj(obj, tokens):
    if isinstance(obj, str):
        return sanitize_text(obj, tokens)
    if isinstance(obj, list):
        return [sanitize_obj(v, tokens) for v in obj]
    if isinstance(obj, tuple):
        return [sanitize_obj(v, tokens) for v in obj]
    if isinstance(obj, dict):
        return {k: sanitize_obj(v, tokens) for k, v in obj.items()}
    return obj


def nearest_rank(values, p):
    if not values:
        return None
    ordered = sorted(values)
    k = max(1, int(math.ceil(p / 100.0 * len(ordered))))
    return ordered[k - 1]


def dist(values):
    return {
        "n": len(values),
        "p50": nearest_rank(values, 50),
        "p95": nearest_rank(values, 95),
    }


def run_capture(argv, timeout=5):
    try:
        cp = subprocess.run(
            argv, capture_output=True, text=True, timeout=timeout, check=False
        )
        return {"argv": argv, "rc": cp.returncode, "stdout": cp.stdout.strip(), "stderr": cp.stderr.strip()}
    except Exception as exc:  # pragma: no cover - host diagnostic only
        return {"argv": argv, "rc": None, "stdout": "", "stderr": str(exc)}


def host_metadata():
    sw = run_capture(["sw_vers"])
    sw_data = {}
    if sw["rc"] == 0:
        for line in sw["stdout"].splitlines():
            if ":" in line:
                key, val = line.split(":", 1)
                sw_data[key.strip()] = val.strip()
    sysctl = {}
    for name in ("machdep.cpu.brand_string", "hw.ncpu", "hw.memsize", "kern.osversion"):
        cp = run_capture(["sysctl", "-n", name])
        sysctl[name] = cp["stdout"] if cp["rc"] == 0 else None
    uname = platform.uname()
    return {
        "platform": platform.platform(),
        "system": uname.system,
        "release": uname.release,
        "version": uname.version,
        "machine": uname.machine,
        "python": platform.python_version(),
        "os_product": sw_data.get("ProductName"),
        "os_version": sw_data.get("ProductVersion"),
        "os_build": sw_data.get("BuildVersion"),
        "sw_vers": sw_data,
        "sysctl": sysctl,
        "cpu_brand": sysctl.get("machdep.cpu.brand_string"),
        "logical_cpus": os.cpu_count(),
        "hw_ncpu": int(sysctl["hw.ncpu"]) if sysctl.get("hw.ncpu") else None,
        "hw_memsize_bytes": int(sysctl["hw.memsize"]) if sysctl.get("hw.memsize") else None,
        "kern_osversion": sysctl.get("kern.osversion"),
    }


def workload_manifest(workload_name):
    if workload_name == "empty":
        return []
    root = WORKLOAD_ROOT / workload_name
    if not root.is_dir():
        raise SystemExit("missing workload directory: %s" % root)
    files = []
    for path in sorted(p for p in root.rglob("*") if p.is_file()):
        rel = path.relative_to(root).as_posix()
        data = path.read_bytes()
        files.append({"path": rel, "bytes": len(data), "sha256": sha256_bytes(data)})
    return files


def manifest_digest(manifest):
    lines = "".join("%s\t%d\t%s\n" % (f["path"], f["bytes"], f["sha256"]) for f in manifest)
    return sha256_bytes(lines.encode("utf-8"))


def binary_info(path, token_root):
    path = Path(path)
    if not path.is_file():
        raise SystemExit("missing binary: %s" % path)
    st = path.stat()
    return {
        "path": sanitize_text(str(path), token_root),
        "bytes": st.st_size,
        "sha256": sha256_file(path),
    }


def prepare_workload(workload_name, work_dir, source_dir=None):
    work_dir = Path(work_dir)
    if work_dir.exists():
        shutil.rmtree(work_dir)
    work_dir.mkdir(parents=True, exist_ok=True)
    if source_dir is not None:
        src = Path(source_dir)
    elif workload_name == "empty":
        return
    else:
        src = WORKLOAD_ROOT / workload_name
    if not src.is_dir():
        raise SystemExit("missing workload directory: %s" % src)
    shutil.copytree(src, work_dir, dirs_exist_ok=True)


def cache_files_in(home):
    home = Path(home)
    if not home.exists():
        return []
    out = []
    for p in sorted(x for x in home.rglob("*") if x.is_file()):
        out.append(p.relative_to(home).as_posix())
    return out


def env_for_sample(home, tmpdir, extra_env):
    env = dict(BASE_ENV)
    env["HOME"] = str(home)
    env["TMPDIR"] = str(tmpdir)
    if extra_env:
        env.update(extra_env)
    return env


def run_process(binary, argv, cwd, env, stdout_path, stderr_path, timeout_s):
    """Run one child and capture wall, rusage CPU and peak RSS."""
    stdout_path = Path(stdout_path)
    stderr_path = Path(stderr_path)
    stdout_path.parent.mkdir(parents=True, exist_ok=True)
    stderr_path.parent.mkdir(parents=True, exist_ok=True)
    mode = 0o600
    file_actions = [
        (os.POSIX_SPAWN_OPEN, 0, str(os.devnull), os.O_RDONLY, 0),
        (
            os.POSIX_SPAWN_OPEN,
            1,
            str(stdout_path),
            os.O_WRONLY | os.O_CREAT | os.O_TRUNC,
            mode,
        ),
        (
            os.POSIX_SPAWN_OPEN,
            2,
            str(stderr_path),
            os.O_WRONLY | os.O_CREAT | os.O_TRUNC,
            mode,
        ),
    ]
    old_cwd = os.getcwd()
    os.chdir(str(cwd))
    try:
        t0 = time.monotonic_ns()
        pid = os.posix_spawn(
            str(binary),
            [str(binary)] + list(argv),
            env,
            file_actions=file_actions,
        )
    finally:
        os.chdir(old_cwd)

    timed_out = threading.Event()
    done = threading.Event()

    def killer():
        if not done.is_set():
            timed_out.set()
            try:
                os.kill(pid, signal.SIGKILL)
            except ProcessLookupError:
                pass

    timer = threading.Timer(timeout_s, killer)
    timer.daemon = True
    timer.start()
    try:
        _, status, ru = os.wait4(pid, 0)
        t1 = time.monotonic_ns()
    finally:
        done.set()
        timer.cancel()

    exit_code = os.waitstatus_to_exitcode(status)
    return {
        "wall_ns": t1 - t0,
        "cpu_user_ns": int(round(ru.ru_utime * 1e9)),
        "cpu_sys_ns": int(round(ru.ru_stime * 1e9)),
        "cpu_ns": int(round(ru.ru_utime * 1e9)) + int(round(ru.ru_stime * 1e9)),
        "maxrss_bytes": int(ru.ru_maxrss),
        "exit_code": exit_code,
        "timeout": bool(timed_out.is_set()),
        "signaled": exit_code < 0,
        "stdout_path": stdout_path,
        "stderr_path": stderr_path,
    }


def preview_text(path, limit=200):
    try:
        data = Path(path).read_bytes()
    except OSError:
        return ""
    text = data[: limit * 4].decode("utf-8", errors="replace")
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    return text[:limit]


class Harness:
    def __init__(self, args):
        self.args = args
        self.pairs = args.pairs
        self.timeout = args.timeout
        self.out_dir = Path(args.out).resolve()
        self.raw_dir = self.out_dir / "raw"
        self.candidate_dir = Path(args.candidate_dir).resolve()
        self.reference_dir = Path(args.reference_dir).resolve()
        self.run_id = time.strftime("run-%Y%m%dT%H%M%SZ", time.gmtime())
        self.run_root = REPO_ROOT / ".work" / "p10-bench" / self.run_id
        self.tokens = [(self.run_root, "<SCRATCH>"), (REPO_ROOT, "<WT>")]
        self.binaries = {}
        self.stdout_samples = {}
        self.warm_homes = {}
        self.warm_home_cache = {}
        self.raw_files = []
        self.main_raw = {}
        self.cache_raw = {}
        self.stage_raw = {}
        self.load_start = list(os.getloadavg())
        self.started_at = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())

    def discover_binaries(self):
        self.binaries = {
            "candidate": {
                "xsh": binary_info(self.candidate_dir / "xsh", self.tokens),
                "xsht": binary_info(self.candidate_dir / "xsht", self.tokens),
            },
            "reference": {
                "xsh": binary_info(self.reference_dir / "xsh", self.tokens),
                "xsht": binary_info(self.reference_dir / "xsht", self.tokens),
            },
        }

    def binary_path(self, role, name):
        base = self.candidate_dir if role == "candidate" else self.reference_dir
        return base / name

    def make_warm_home(self, key):
        path = self.run_root / "homes" / key
        path.mkdir(parents=True, exist_ok=True)
        return path

    def sample(self, group, cell, mode, role, binary_name, argv, workload_name, seq, pair, order_in_pair, home, home_mode, extra_env=None, artifact_rel=None, scratch_tag=None, work_path=None, source_dir=None):
        """Execute one measured sample in a fresh scratch copy.

        For warm cache cells, work_path is a stable directory reused across
        warmup and all samples so the reference prepared cache key matches.
        For cold cells, each sample gets its own fresh work path and HOME.
        """
        if scratch_tag is None:
            scratch_tag = "%s-%s-%s-%s" % (cell, mode, role, pair)
        sample_dir = self.run_root / "samples" / scratch_tag
        if sample_dir.exists():
            shutil.rmtree(sample_dir)
        tmp_dir = sample_dir / "tmp"
        tmp_dir.mkdir(parents=True, exist_ok=True)
        work_dir = Path(work_path) if work_path is not None else sample_dir / "work"
        if home_mode == "fresh":
            home_dir = sample_dir / "home"
            home_dir.mkdir(parents=True, exist_ok=True)
        else:
            home_dir = Path(home)
        prepare_workload(workload_name, work_dir, source_dir=source_dir)
        env = env_for_sample(home_dir, tmp_dir, extra_env or {})
        kind = "candidate" if role.startswith("candidate") else "reference"
        binary = self.binary_path(kind, binary_name)
        bin_info = self.binaries[kind][binary_name]
        stdout_path = sample_dir / "stdout.bin"
        stderr_path = sample_dir / "stderr.bin"
        started_at = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        result = run_process(
            binary,
            argv,
            work_dir,
            env,
            stdout_path,
            stderr_path,
            self.timeout,
        )
        stdout_data = stdout_path.read_bytes() if stdout_path.exists() else b""
        stderr_data = stderr_path.read_bytes() if stderr_path.exists() else b""
        artifact_present = False
        artifact_sha = None
        artifact_bytes = None
        if artifact_rel:
            ap = work_dir / artifact_rel
            if ap.is_file():
                ad = ap.read_bytes()
                artifact_present = True
                artifact_sha = sha256_bytes(ad)
                artifact_bytes = len(ad)
        home_cache_count = len(cache_files_in(home_dir))
        row = {
            "schema": RAW_SCHEMA,
            "group": group,
            "cell": cell,
            "mode": mode,
            "role": role,
            "seq": seq,
            "pair": pair,
            "order_in_pair": order_in_pair,
            "binary_name": binary_name,
            "binary_role": "candidate" if role.startswith("candidate") else "reference",
            "binary_path": bin_info["path"],
            "binary_sha256": bin_info["sha256"],
            "binary_bytes": bin_info["bytes"],
            "argv": sanitize_obj([str(binary)] + list(argv), self.tokens),
            "cwd": sanitize_text(str(work_dir), self.tokens),
            "env": sanitize_obj(env, self.tokens),
            "exit_code": result["exit_code"],
            "timeout": result["timeout"],
            "wall_ns": result["wall_ns"],
            "cpu_user_ns": result["cpu_user_ns"],
            "cpu_sys_ns": result["cpu_sys_ns"],
            "cpu_ns": result["cpu_ns"],
            "maxrss_bytes": result["maxrss_bytes"],
            "stdout_bytes": len(stdout_data),
            "stdout_sha256": sha256_bytes(stdout_data),
            "stderr_bytes": len(stderr_data),
            "stderr_sha256": sha256_bytes(stderr_data),
            "stdout_preview": sanitize_text(preview_text(stdout_path), self.tokens),
            "stderr_preview": sanitize_text(preview_text(stderr_path), self.tokens),
            "home_cache_files": home_cache_count,
            "artifact_present": artifact_present,
            "artifact_sha256": artifact_sha,
            "artifact_bytes": artifact_bytes,
            "started_at": started_at,
        }
        # Retain artifacts only after the sample is fully summarized.
        shutil.rmtree(sample_dir, ignore_errors=True)
        return row

    def write_raw(self, relpath, rows):
        path = self.out_dir / relpath
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w", encoding="utf-8") as fh:
            for row in rows:
                fh.write(json.dumps(row, sort_keys=True, separators=(",", ":")) + "\n")
        if relpath not in self.raw_files:
            self.raw_files.append(relpath)

    def run_main_matrix(self):
        summary_cells = {}
        for cell in MAIN_CELLS:
            cname = cell["name"]
            summary_cells[cname] = {}
            for mode in MODES:
                rows = []
                warm_info = {}
                warm_work = {}
                if mode == "warm":
                    for role in ROLES:
                        home = self.make_warm_home("%s/%s" % (cname, role))
                        wpath = self.run_root / "warm-work" / cname / role
                        warm_work[role] = wpath
                        warmup_scratch = self.run_root / "warmups" / ("%s-%s" % (cname, role))
                        (warmup_scratch / "tmp").mkdir(parents=True, exist_ok=True)
                        # Warmup uses the same work path as samples so the prepared cache key matches.
                        prepare_workload(cell["workload"], wpath)
                        wenv = env_for_sample(home, warmup_scratch / "tmp", {})
                        wr = run_process(
                            self.binary_path(role, cell["binary"]),
                            cell["argv"],
                            wpath,
                            wenv,
                            warmup_scratch / "stdout.bin",
                            warmup_scratch / "stderr.bin",
                            self.timeout,
                        )
                        shutil.rmtree(warmup_scratch, ignore_errors=True)
                        self.warm_homes[(cname, role)] = home
                        warm_info[role] = {
                            "warmup_exit_code": wr["exit_code"],
                            "warmup_timeout": wr["timeout"],
                        }
                        cfiles = cache_files_in(home)
                        warm_info[role]["home_cache_file_count_after_warmup"] = len(cfiles)
                    for role in ROLES:
                        self.warm_home_cache[(cname, role)] = cache_files_in(self.warm_homes[(cname, role)])
                for pair in range(self.pairs):
                    for order, role in enumerate(ROLES):
                        seq = pair * 2 + order
                        home = self.warm_homes.get((cname, role)) if mode == "warm" else None
                        row = self.sample(
                            group="main",
                            cell=cname,
                            mode=mode,
                            role=role,
                            binary_name=cell["binary"],
                            argv=cell["argv"],
                            workload_name=cell["workload"],
                            seq=seq,
                            pair=pair,
                            order_in_pair=order,
                            home=home,
                            home_mode="warm" if mode == "warm" else "fresh",
                            artifact_rel=cell["artifact"],
                            scratch_tag="%s/%s/%s-%d" % (cname, mode, role, pair),
                            work_path=warm_work.get(role) if mode == "warm" else None,
                        )
                        rows.append(row)
                if mode == "warm":
                    for role in ROLES:
                        cfiles = cache_files_in(self.warm_homes[(cname, role)])
                        warm_info[role]["home_cache_file_count_after_samples"] = len(cfiles)
                        warm_info[role]["home_cache_files_stable"] = (
                            len(cfiles) == warm_info[role]["home_cache_file_count_after_warmup"]
                        )
                        self.warm_home_cache[(cname, role)] = cfiles
                relpath = "raw/%s.%s.jsonl" % (cname, mode)
                self.write_raw(relpath, rows)
                self.main_raw[(cname, mode)] = relpath
                entry = {"raw": relpath, "pairs": self.pairs, "warmup": warm_info if mode == "warm" else None}
                for role in ROLES:
                    role_rows = [r for r in rows if r["role"] == role]
                    entry[role] = aggregate_role(role_rows)
                summary_cells[cname][mode] = entry
        return summary_cells

    def run_cache_comparison(self):
        comp = {}
        bin_name = "xsh"
        for workload in CACHE_WORKLOADS:
            rows = []
            enabled_home = self.make_warm_home("cache-%s-enabled" % workload)
            enabled_work = self.run_root / "cache-work" / workload
            warmup_scratch = self.run_root / "cache-warmups" / workload
            (warmup_scratch / "tmp").mkdir(parents=True, exist_ok=True)
            prepare_workload(workload, enabled_work)
            wenv = env_for_sample(enabled_home, warmup_scratch / "tmp", {})
            wr = run_process(
                self.binary_path("reference", bin_name),
                ["main.xsh"],
                enabled_work,
                wenv,
                warmup_scratch / "stdout.bin",
                warmup_scratch / "stderr.bin",
                self.timeout,
            )
            shutil.rmtree(warmup_scratch, ignore_errors=True)
            enabled_cfiles = cache_files_in(enabled_home)
            enabled_cache_details = []
            for rel in enabled_cfiles:
                p = enabled_home / rel
                enabled_cache_details.append(
                    {"path": rel, "bytes": p.stat().st_size, "sha256": sha256_file(p)}
                )
            for pair in range(self.pairs):
                variants = ["cache_enabled", "cache_disabled"]
                for order, variant in enumerate(variants):
                    seq = pair * 2 + order
                    role = "reference_" + variant
                    if variant == "cache_enabled":
                        home = enabled_home
                        home_mode = "warm"
                        extra = {}
                        wpath = enabled_work
                    else:
                        home = None
                        home_mode = "fresh"
                        extra = {"XSH_PREPARED_CACHE": "off"}
                        wpath = None
                    row = self.sample(
                        group="cache",
                        cell="cache-" + workload,
                        mode="warm",
                        role=role,
                        binary_name=bin_name,
                        argv=["main.xsh"],
                        workload_name=workload,
                        seq=seq,
                        pair=pair,
                        order_in_pair=order,
                        home=home,
                        home_mode=home_mode,
                        extra_env=extra,
                        scratch_tag="cache/%s/%s-%d" % (workload, variant, pair),
                        work_path=wpath,
                    )
                    rows.append(row)
            relpath = "raw/cache-%s.jsonl" % workload
            self.write_raw(relpath, rows)
            self.cache_raw[workload] = relpath
            enabled_rows = [r for r in rows if r["role"] == "reference_cache_enabled"]
            disabled_rows = [r for r in rows if r["role"] == "reference_cache_disabled"]
            es = aggregate_role(enabled_rows)
            ds = aggregate_role(disabled_rows)
            enabled_after = cache_files_in(enabled_home)
            entry = {
                "workload": workload,
                "raw": relpath,
                "pairs": self.pairs,
                "reference_cache_enabled": es,
                "reference_cache_disabled": ds,
                "warmup_exit_code": wr["exit_code"],
                "cache_enabled_home_cache_files": enabled_cache_details,
                "cache_enabled_home_cache_file_count_after_samples": len(enabled_after),
                "cache_enabled_home_cache_files_stable": len(enabled_after) == len(enabled_cfiles),
                "cache_disabled_observed_home_cache_files": sorted(
                    set(r["home_cache_files"] for r in disabled_rows)
                ),
                "cache_enabled_observed_home_cache_files": sorted(
                    set(r["home_cache_files"] for r in enabled_rows)
                ),
                "ratio_enabled_over_disabled": make_ratio(es, ds),
            }
            comp[workload] = entry
        candidate_counts = {
            "%s/%s" % (cell, role): len(files)
            for (cell, role), files in sorted(self.warm_home_cache.items())
            if role == "candidate"
        }
        comp["bxsh_runtime"] = {
            "on_disk_cache": False,
            "evidence": (
                "bxsh runtime has no on-disk cache: source under apps/bxsh/src has no cache "
                "read/write path, and candidate warm runs created zero files under the "
                "isolated HOME/TMPDIR (%s)"
                % ", ".join("%s=%d" % (k, v) for k, v in sorted(candidate_counts.items()))
            ),
            "candidate_warm_home_cache_file_counts": candidate_counts,
        }
        return comp

    def run_stage_attribution(self):
        sizes = []
        for defs in STAGE_SIZES:
            src_dir = self.run_root / "stage-src" / ("prep-%d" % defs)
            src_dir.mkdir(parents=True, exist_ok=True)
            lines = []
            for i in range(defs):
                lines.append("pure f%d(x: Int) -> Int { x + %d }" % (i, i))
            lines.append('print f"%d"' % defs)
            source = ("\n".join(lines) + "\n").encode("utf-8")
            (src_dir / "main.xsh").write_bytes(source)
            source_sha = sha256_bytes(source)
            rows = []
            warm_homes = {}
            warm_work = {}
            warm_cache_info = {}
            for role in ROLES:
                home = self.make_warm_home("stage-prep-%d/%s" % (defs, role))
                warm_homes[role] = home
                wpath = self.run_root / "stage-work" / ("prep-%d" % defs) / role
                warm_work[role] = wpath
                prepare_workload("stage-prep-%d" % defs, wpath, source_dir=src_dir)
                ws = self.run_root / "stage-warmups" / ("prep-%d-%s" % (defs, role))
                (ws / "tmp").mkdir(parents=True, exist_ok=True)
                env = env_for_sample(home, ws / "tmp", {})
                run_process(
                    self.binary_path(role, "xsh"),
                    ["main.xsh"],
                    wpath,
                    env,
                    ws / "stdout.bin",
                    ws / "stderr.bin",
                    self.timeout,
                )
                shutil.rmtree(ws, ignore_errors=True)
                warm_cache_info[role] = {"after_warmup": len(cache_files_in(home))}
            for pair in range(self.pairs):
                for order, role in enumerate(ROLES):
                    seq = pair * 2 + order
                    row = self.sample(
                        group="stage",
                        cell="stage-prep-%d" % defs,
                        mode="warm",
                        role=role,
                        binary_name="xsh",
                        argv=["main.xsh"],
                        workload_name="stage-prep-%d" % defs,
                        seq=seq,
                        pair=pair,
                        order_in_pair=order,
                        home=warm_homes[role],
                        home_mode="warm",
                        scratch_tag="stage/prep-%d-%s-%d" % (defs, role, pair),
                        work_path=warm_work[role],
                        source_dir=src_dir,
                    )
                    rows.append(row)
            for role in ROLES:
                warm_cache_info[role]["after_samples"] = len(cache_files_in(warm_homes[role]))
                warm_cache_info[role]["stable"] = (
                    warm_cache_info[role]["after_samples"] == warm_cache_info[role]["after_warmup"]
                )
            relpath = "raw/stage-prep-%d.jsonl" % defs
            self.write_raw(relpath, rows)
            self.stage_raw[defs] = relpath
            cand = aggregate_role([r for r in rows if r["role"] == "candidate"])
            ref = aggregate_role([r for r in rows if r["role"] == "reference"])
            sizes.append(
                {
                    "defs": defs,
                    "source_bytes": len(source),
                    "source_sha256": source_sha,
                    "raw": relpath,
                    "reference_cache": warm_cache_info["reference"],
                    "candidate": cand,
                    "reference": ref,
                }
            )
        xs = [s["defs"] for s in sizes]
        stage_summary = {
            "method": (
                "Estimate by increasing deterministic pure-function file size (defs=%s). "
                "Least-squares linear model ns = intercept + slope * defs over warm p50s. "
                "This conflates lex/parse/check/lower/verify/registration; it does not "
                "separate preparation stages. bxsh has no stage-timing hook, so no true "
                "stage breakdown is claimed."
                % ",".join(str(n) for n in STAGE_SIZES)
            ),
            "bxsh_stage_hook": False,
            "reference_stage_tool": "Rust xsht runtime-stats (reference only; no bxsh equivalent)",
            "sizes": sizes,
            "fit_candidate_wall_ns": fit_linear(xs, [s["candidate"]["wall_ns"]["p50"] for s in sizes]),
            "fit_candidate_cpu_ns": fit_linear(xs, [s["candidate"]["cpu_ns"]["p50"] for s in sizes]),
            "fit_reference_wall_ns": fit_linear(xs, [s["reference"]["wall_ns"]["p50"] for s in sizes]),
            "fit_reference_cpu_ns": fit_linear(xs, [s["reference"]["cpu_ns"]["p50"] for s in sizes]),
        }
        return stage_summary


def fit_linear(xs, ys):
    n = len(xs)
    xbar = sum(xs) / float(n)
    ybar = sum(ys) / float(n)
    denom = sum((x - xbar) ** 2 for x in xs)
    if denom == 0:
        return {"intercept_ns": None, "slope_ns_per_def": None, "r_squared": None}
    slope = sum((x - xbar) * (y - ybar) for x, y in zip(xs, ys)) / denom
    intercept = ybar - slope * xbar
    ss_tot = sum((y - ybar) ** 2 for y in ys)
    ss_res = sum((y - (intercept + slope * x)) ** 2 for x, y in zip(xs, ys))
    r2 = None if ss_tot == 0 else 1.0 - ss_res / ss_tot
    return {
        "intercept_ns": int(round(intercept)),
        "slope_ns_per_def": round(slope, 4),
        "r_squared": None if r2 is None else round(r2, 6),
    }


def aggregate_role(rows):
    return {
        "samples": len(rows),
        "exit_codes": sorted(set(r["exit_code"] for r in rows)),
        "timeouts": sum(1 for r in rows if r["timeout"]),
        "wall_ns": dist([r["wall_ns"] for r in rows]),
        "cpu_ns": dist([r["cpu_ns"] for r in rows]),
        "cpu_user_ns": dist([r["cpu_user_ns"] for r in rows]),
        "cpu_sys_ns": dist([r["cpu_sys_ns"] for r in rows]),
        "maxrss_bytes": dist([r["maxrss_bytes"] for r in rows]),
    }


def make_ratio(a, b):
    out = {}
    for key in ("wall_ns", "cpu_ns", "maxrss_bytes"):
        av = a[key]["p50"]
        bv = b[key]["p50"]
        out[key.replace("_ns", "").replace("_bytes", "")] = (
            round(av / float(bv), 4) if bv else None
        )
    return out


def build_compatibility(summary_cells, raw_rows_by_key):
    comp = {}
    for cell in MAIN_CELLS:
        cname = cell["name"]
        modes = summary_cells[cname]
        previews = {}
        stdout_sets = {}
        stderr_sets = {}
        artifacts = {}
        for mode in MODES:
            key = (cname, mode)
            rows = raw_rows_by_key[key]
            for role in ROLES:
                role_rows = [r for r in rows if r["role"] == role]
                previews.setdefault(role, {})[mode] = {
                    "stdout_preview": role_rows[0]["stdout_preview"],
                    "stderr_preview": role_rows[0]["stderr_preview"],
                    "exit_codes": sorted(set(r["exit_code"] for r in role_rows)),
                }
                stdout_sets.setdefault(role, set()).update(r["stdout_sha256"] for r in role_rows)
                stderr_sets.setdefault(role, set()).update(r["stderr_sha256"] for r in role_rows)
                if cell["artifact"]:
                    artifacts.setdefault(role, set()).update(
                        r["artifact_sha256"] for r in role_rows if r["artifact_present"]
                    )
        cand_codes = sorted(set(r["exit_code"] for mode in MODES for r in raw_rows_by_key[(cname, mode)] if r["role"] == "candidate"))
        ref_codes = sorted(set(r["exit_code"] for mode in MODES for r in raw_rows_by_key[(cname, mode)] if r["role"] == "reference"))
        cand_timeouts = sum(1 for mode in MODES for r in raw_rows_by_key[(cname, mode)] if r["role"] == "candidate" and r["timeout"])
        ref_timeouts = sum(1 for mode in MODES for r in raw_rows_by_key[(cname, mode)] if r["role"] == "reference" and r["timeout"])
        cand_preview = previews["candidate"]["warm"]["stderr_preview"] + previews["candidate"]["warm"]["stdout_preview"]
        cand_stdout = previews["candidate"]["warm"]["stdout_preview"]
        ref_stdout = previews["reference"]["warm"]["stdout_preview"]
        status = "ok"
        excluded = False
        reason = None
        note = None
        if cname == "xsh-help":
            if cand_codes != [0] and "load.file-not-found" in cand_preview:
                status = "refused"
                excluded = True
                reason = "candidate refuses --help with exit %s and err[load.file-not-found]" % cand_codes
                note = "reference supports xsh --help; candidate command-line entry does not treat --help as an option"
            elif ref_codes != [0]:
                excluded = True
                reason = "reference did not exit 0 for --help: %s" % ref_codes
        elif cname == "xsht-test-list-json":
            if cand_codes == [0] and not cand_stdout.lstrip().startswith("["):
                status = "unsupported_flag_ignored"
                excluded = True
                reason = "candidate ignores --list-json (prints test output instead of a JSON array); excluded from speed ratio"
                note = "reference prints a JSON array; candidate runs the fixture test and emits non-JSON output"
            elif ref_codes != [0] or not ref_stdout.lstrip().startswith("["):
                excluded = True
                reason = "reference did not produce a JSON array for --list-json"
        else:
            if cand_codes != [0] or ref_codes != [0] or cand_timeouts or ref_timeouts:
                excluded = True
                reason = "nonzero exit or timeout (candidate=%s reference=%s timeouts=%d/%d)" % (
                    cand_codes,
                    ref_codes,
                    cand_timeouts,
                    ref_timeouts,
                )
                status = "failed"
        if cname == "xsht-test" and not excluded:
            note = "both run one passing test; reference adds a running header and per-test timing, so stdout bytes differ"
        stdout_match = stdout_sets.get("candidate", set()) == stdout_sets.get("reference", set())
        stderr_match = stderr_sets.get("candidate", set()) == stderr_sets.get("reference", set())
        artifact_match = None
        if cell["artifact"]:
            artifact_match = artifacts.get("candidate", set()) == artifacts.get("reference", set()) and all(artifacts.values())
        entry = {
            "description": cell["description"],
            "candidate_exit_codes": cand_codes,
            "reference_exit_codes": ref_codes,
            "candidate_timeouts": cand_timeouts,
            "reference_timeouts": ref_timeouts,
            "candidate_status": status if status != "failed" else "failed",
            "reference_status": "ok" if ref_codes == [0] and not ref_timeouts else "failed",
            "stdout_match": stdout_match,
            "stderr_match": stderr_match,
            "artifact_match": artifact_match,
            "ratio_excluded": excluded,
            "ratio_excluded_reason": reason,
            "note": note,
            "previews": previews,
        }
        comp[cname] = entry
        for mode in MODES:
            entry_mode = summary_cells[cname][mode]
            entry_mode["compatibility"] = {
                "candidate_status": entry["candidate_status"],
                "reference_status": entry["reference_status"],
                "stdout_match": stdout_match,
                "stderr_match": stderr_match,
                "artifact_match": artifact_match,
                "ratio_excluded": excluded,
                "ratio_excluded_reason": reason,
            }
            if not excluded:
                entry_mode["ratio_candidate_over_reference"] = make_ratio(
                    entry_mode["candidate"], entry_mode["reference"]
                )
            else:
                entry_mode["ratio_candidate_over_reference"] = None
    return comp


def write_summary(args, harness, summary):
    path = harness.out_dir / "summary.json"
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=2, sort_keys=True)
        fh.write("\n")
    return path


def run_command(args):
    out_dir = Path(args.out).resolve()
    if (out_dir / "raw").exists():
        shutil.rmtree(out_dir / "raw")
    (out_dir / "raw").mkdir(parents=True, exist_ok=True)
    harness = Harness(args)
    harness.discover_binaries()
    host_start = host_metadata()
    host_start["loadavg_start"] = list(os.getloadavg())
    summary_cells = harness.run_main_matrix()
    raw_rows_by_key = {}
    for cell in MAIN_CELLS:
        for mode in MODES:
            role_rows = []
            # raw rows are needed for compatibility; read back from written files
            rel = harness.main_raw[(cell["name"], mode)]
            role_rows = read_jsonl(out_dir / rel)
            raw_rows_by_key[(cell["name"], mode)] = role_rows
    compatibility = build_compatibility(summary_cells, raw_rows_by_key)
    cache_comparison = harness.run_cache_comparison()
    stage_attribution = harness.run_stage_attribution()
    host_end = host_start.copy()
    host_end["loadavg_end"] = list(os.getloadavg())
    summary = {
        "schema": SUMMARY_SCHEMA,
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "started_at": harness.started_at,
        "scope": "macOS arm64 only (aarch64-apple-darwin); no Linux/musl/ELF qualification",
        "host": host_end,
        "isolation": {
            "os_page_cache_purged": False,
            "caveat": (
                "No OS page-cache drop or CPU pinning is performed (unprivileged). "
                "Host background load at start/end is recorded; numbers are conditional "
                "on those conditions and are a bounded baseline, not a release claim."
            ),
        },
        "percentile_method": "nearest-rank: index ceil(p/100*n)-1 on the sorted sample list (n=%d per role)" % args.pairs,
        "environment": dict(BASE_ENV),
        "binaries": harness.binaries,
        "workloads": {
            name: {
                "files": workload_manifest(name),
                "manifest_sha256": manifest_digest(workload_manifest(name)),
            }
            for name in sorted(set(c["workload"] for c in MAIN_CELLS) | set(CACHE_WORKLOADS))
        },
        "cells": summary_cells,
        "compatibility": compatibility,
        "cache_comparison": cache_comparison,
        "stage_attribution": stage_attribution,
        "zxsh": {
            "claimed": False,
            "available_offline_at_roadmap_pin": False,
            "roadmap_pin": "joshuarli/big-pile-of-zig@3e795e6a627c17e33281a61492c70d92f6bedb00",
            "observation": (
                "No checkout at the roadmap pin was found offline. A local build exists at "
                "big-pile-of-zig/zig-out/bin/{zxsh,zxsht} from checkout HEAD 74888c8285d1ce3755d98e1b16963627732a7f30 "
                "(not the roadmap pin); it was not used as a comparator and no ZXSH claim is made."
            ),
        },
        "raw_files": sorted(harness.raw_files),
        "run_root": sanitize_text(str(harness.run_root), harness.tokens),
    }
    path = write_summary(args, harness, summary)
    # Cleanup benchmark scratch (all outputs are in raw/summary).
    shutil.rmtree(harness.run_root, ignore_errors=True)
    print("wrote %s (%d raw files)" % (path, len(harness.raw_files)))
    print("host load start=%s end=%s" % (summary["host"]["loadavg_start"], summary["host"]["loadavg_end"]))
    return 0


def read_jsonl(path):
    rows = []
    with open(path, "r", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


# ---------------------------------------------------------------------------
# verification
# ---------------------------------------------------------------------------


def verify_summary(summary_path, check_binaries=False):
    errors = []

    def err(msg):
        errors.append(msg)

    summary_path = Path(summary_path)
    if not summary_path.is_file():
        return ["summary not found: %s" % summary_path]
    try:
        summary = json.loads(summary_path.read_text(encoding="utf-8"))
    except Exception as exc:
        return ["cannot parse summary: %s" % exc]
    if summary.get("schema") != SUMMARY_SCHEMA:
        err("unexpected summary schema: %r" % summary.get("schema"))
    required_top = [
        "scope",
        "host",
        "binaries",
        "workloads",
        "cells",
        "compatibility",
        "cache_comparison",
        "stage_attribution",
        "raw_files",
        "percentile_method",
        "isolation",
    ]
    for key in required_top:
        if key not in summary:
            err("summary missing required key: %s" % key)
    if errors:
        return errors

    out_dir = summary_path.parent
    raw_dir = out_dir / "raw"
    # Sanitization check over summary and raw files.
    for p in [summary_path] + sorted(raw_dir.glob("*.jsonl")):
        try:
            text = p.read_text(encoding="utf-8")
        except Exception as exc:
            err("cannot read %s: %s" % (p, exc))
            continue
        if "/Users/" in text or str(REPO_ROOT) in text:
            err("absolute host/worktree path leaked in %s" % p.name)

    # Artifact sanity and optional binary identity check.
    for role in ("candidate", "reference"):
        for name in ("xsh", "xsht"):
            b = summary["binaries"].get(role, {}).get(name)
            if not b or not b.get("sha256") or not isinstance(b.get("bytes"), int):
                err("missing binary identity %s/%s" % (role, name))
                continue
            if check_binaries:
                real = b["path"].replace("<WT>", str(REPO_ROOT))
                rp = Path(real)
                if not rp.is_file():
                    err("binary missing on disk: %s" % b["path"])
                else:
                    if rp.stat().st_size != b["bytes"]:
                        err("binary size mismatch %s: summary=%d disk=%d" % (b["path"], b["bytes"], rp.stat().st_size))
                    if sha256_file(rp) != b["sha256"]:
                        err("binary sha256 mismatch %s" % b["path"])

    referenced_raw = set(summary["raw_files"])
    for rel in referenced_raw:
        p = out_dir / rel
        if not p.is_file():
            err("raw file missing: %s" % rel)
    for p in raw_dir.glob("*.jsonl"):
        rel = "raw/" + p.name
        if rel not in referenced_raw:
            err("unreferenced raw file: %s" % rel)

    for cell_name, modes in summary["cells"].items():
        for mode in MODES:
            if mode not in modes:
                err("cell %s missing mode %s" % (cell_name, mode))
                continue
            entry = modes[mode]
            rel = entry.get("raw")
            if rel not in referenced_raw:
                err("cell %s/%s raw not referenced: %s" % (cell_name, mode, rel))
                continue
            rows = read_jsonl(out_dir / rel)
            pairs = entry.get("pairs")
            if not isinstance(pairs, int) or pairs <= 0:
                err("cell %s/%s invalid pairs" % (cell_name, mode))
                continue
            if len(rows) != pairs * 2:
                err("cell %s/%s row count %d != %d" % (cell_name, mode, len(rows), pairs * 2))
                continue
            # Field / sequence checks.
            for i, row in enumerate(rows):
                for key in RAW_REQUIRED:
                    if key not in row:
                        err("cell %s/%s row %d missing field %s" % (cell_name, mode, i, key))
                if row.get("schema") != RAW_SCHEMA:
                    err("cell %s/%s row %d bad schema" % (cell_name, mode, i))
                if row.get("cell") != cell_name or row.get("mode") != mode:
                    err("cell %s/%s row %d identity mismatch" % (cell_name, mode, i))
                if row.get("seq") != i:
                    err("cell %s/%s row %d seq mismatch" % (cell_name, mode, i))
                if row.get("pair") != i // 2 or row.get("order_in_pair") != i % 2:
                    err("cell %s/%s row %d pair/order mismatch" % (cell_name, mode, i))
                expected_role = "candidate" if i % 2 == 0 else "reference"
                if row.get("role") != expected_role:
                    err("cell %s/%s row %d role %r breaks alternating order (expected %s)" % (cell_name, mode, i, row.get("role"), expected_role))
                b = summary["binaries"][expected_role][row.get("binary_name")]
                if row.get("binary_sha256") != b["sha256"] or row.get("binary_bytes") != b["bytes"]:
                    err("cell %s/%s row %d binary identity mismatch" % (cell_name, mode, i))
                for numeric in ("wall_ns", "cpu_user_ns", "cpu_sys_ns", "cpu_ns", "maxrss_bytes", "stdout_bytes", "stderr_bytes", "home_cache_files"):
                    if not isinstance(row.get(numeric), int) or row[numeric] < 0:
                        err("cell %s/%s row %d invalid %s" % (cell_name, mode, i, numeric))
                if row["cpu_ns"] != row["cpu_user_ns"] + row["cpu_sys_ns"]:
                    err("cell %s/%s row %d cpu sum mismatch" % (cell_name, mode, i))
            if errors:
                continue
            for role in ROLES:
                role_rows = [r for r in rows if r["role"] == role]
                agg = aggregate_role(role_rows)
                entry_role = entry.get(role)
                if not entry_role:
                    err("cell %s/%s summary missing role %s" % (cell_name, mode, role))
                    continue
                compare_role_summary("cell %s/%s/%s" % (cell_name, mode, role), agg, entry_role, err)
            comp = entry.get("compatibility", {})
            excluded = comp.get("ratio_excluded")
            ratio = entry.get("ratio_candidate_over_reference")
            if excluded:
                if ratio is not None:
                    err("cell %s/%s ratio must be null when excluded" % (cell_name, mode))
                if not comp.get("ratio_excluded_reason"):
                    err("cell %s/%s exclusion missing reason" % (cell_name, mode))
            else:
                if ratio is None:
                    err("cell %s/%s ratio missing for included cell" % (cell_name, mode))
                else:
                    expected_ratio = make_ratio(entry["candidate"], entry["reference"])
                    if ratio != expected_ratio:
                        err("cell %s/%s ratio mismatch summary=%r expected=%r" % (cell_name, mode, ratio, expected_ratio))

    # Cache comparison verification.
    for workload, entry in summary["cache_comparison"].items():
        if workload == "bxsh_runtime":
            continue
        rel = entry.get("raw")
        if rel not in referenced_raw:
            err("cache %s raw not referenced" % workload)
            continue
        rows = read_jsonl(out_dir / rel)
        if len(rows) != entry.get("pairs", 0) * 2:
            err("cache %s row count mismatch" % workload)
            continue
        expected_roles = ["reference_cache_enabled", "reference_cache_disabled"]
        field_error = False
        for i, row in enumerate(rows):
            for key in RAW_REQUIRED:
                if key not in row:
                    err("cache %s row %d missing %s" % (workload, i, key))
                    field_error = True
            if row.get("role") != expected_roles[i % 2]:
                err("cache %s row %d role/order mismatch" % (workload, i))
            if row.get("group") != "cache":
                err("cache %s row %d group mismatch" % (workload, i))
        if field_error:
            continue
        for role in expected_roles:
            role_rows = [r for r in rows if r["role"] == role]
            agg = aggregate_role(role_rows)
            compare_role_summary("cache %s/%s" % (workload, role), agg, entry[role], err)
        ratio = entry.get("ratio_enabled_over_disabled")
        expected_ratio = make_ratio(entry["reference_cache_enabled"], entry["reference_cache_disabled"])
        if ratio != expected_ratio:
            err("cache %s ratio mismatch" % workload)
        if sorted(set(r["home_cache_files"] for r in rows if r["role"] == "reference_cache_disabled")) != [0]:
            err("cache %s disabled variant observed cache files" % workload)
        if not entry.get("cache_enabled_home_cache_files"):
            err("cache %s enabled home has no cache files evidence" % workload)

    # Stage attribution verification.
    stage = summary["stage_attribution"]
    xs = []
    cw = []
    cc = []
    rw = []
    rc = []
    for s in stage.get("sizes", []):
        rel = s.get("raw")
        if rel not in referenced_raw:
            err("stage prep-%s raw not referenced" % s.get("defs"))
            continue
        rows = read_jsonl(out_dir / rel)
        if len(rows) != summary["cells"]["xsh-trivial"]["warm"]["pairs"] * 2:
            err("stage prep-%s row count mismatch" % s.get("defs"))
            continue
        field_error = False
        for i, row in enumerate(rows):
            for key in RAW_REQUIRED:
                if key not in row:
                    err("stage prep-%s row %d missing %s" % (s.get("defs"), i, key))
                    field_error = True
            if row.get("role") != ("candidate" if i % 2 == 0 else "reference"):
                err("stage prep-%s row %d role order mismatch" % (s.get("defs"), i))
            if row.get("group") != "stage":
                err("stage prep-%s row %d group mismatch" % (s.get("defs"), i))
        if field_error:
            continue
        for role in ROLES:
            agg = aggregate_role([r for r in rows if r["role"] == role])
            compare_role_summary("stage prep-%s/%s" % (s.get("defs"), role), agg, s[role], err)
        xs.append(s["defs"])
        cw.append(s["candidate"]["wall_ns"]["p50"])
        cc.append(s["candidate"]["cpu_ns"]["p50"])
        rw.append(s["reference"]["wall_ns"]["p50"])
        rc.append(s["reference"]["cpu_ns"]["p50"])
    if xs:
        for key, ys, label in [
            ("fit_candidate_wall_ns", cw, "candidate wall"),
            ("fit_candidate_cpu_ns", cc, "candidate cpu"),
            ("fit_reference_wall_ns", rw, "reference wall"),
            ("fit_reference_cpu_ns", rc, "reference cpu"),
        ]:
            expected_fit = fit_linear(xs, ys)
            if stage.get(key) != expected_fit:
                err("stage %s mismatch summary=%r expected=%r" % (label, stage.get(key), expected_fit))

    return errors


def compare_role_summary(label, computed, stored, err):
    for key in ("samples", "exit_codes", "timeouts", "wall_ns", "cpu_ns", "cpu_user_ns", "cpu_sys_ns", "maxrss_bytes"):
        if stored.get(key) != computed.get(key):
            err("%s %s mismatch: summary=%r raw=%r" % (label, key, stored.get(key), computed.get(key)))


def verify_command(args):
    errors = verify_summary(args.summary, check_binaries=args.check_binaries)
    if errors:
        for e in errors:
            print("verify: FAILED: %s" % e)
        print("verify: %d error(s)" % len(errors))
        return 1
    summary = json.loads(Path(args.summary).read_text(encoding="utf-8"))
    total_samples = 0
    for rel in summary["raw_files"]:
        total_samples += len(read_jsonl(Path(args.summary).parent / rel))
    print(
        "verify: OK (%d raw files, %d samples, %d main cells, %d cache workloads, %d stage sizes)"
        % (
            len(summary["raw_files"]),
            total_samples,
            len(summary["cells"]),
            len([k for k in summary["cache_comparison"] if k != "bxsh_runtime"]),
            len(summary["stage_attribution"]["sizes"]),
        )
    )
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description="P10 benchmark harness")
    sub = parser.add_subparsers(dest="command", required=True)

    p_run = sub.add_parser("run", help="run the benchmark matrix and write raw + summary")
    p_run.add_argument("--out", default=str(REPO_ROOT / "receipts" / "P10"), help="output directory (default receipts/P10)")
    p_run.add_argument("--candidate-dir", default=str(REPO_ROOT / ".work" / "chain" / "out"), help="candidate binaries directory")
    p_run.add_argument("--reference-dir", default=str(REPO_ROOT / ".work" / "ref"), help="reference binaries directory")
    p_run.add_argument("--pairs", type=int, default=9, help="alternating A/B pairs per cell/mode (default 9)")
    p_run.add_argument("--timeout", type=float, default=30.0, help="per-sample timeout seconds (default 30)")
    p_run.set_defaults(func=run_command)

    p_verify = sub.add_parser("verify", help="validate raw samples and recompute summary statistics")
    p_verify.add_argument("--summary", default=str(REPO_ROOT / "receipts" / "P10" / "summary.json"), help="summary.json path")
    p_verify.add_argument("--check-binaries", action="store_true", help="also verify current binary files match summary digests")
    p_verify.set_defaults(func=verify_command)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
