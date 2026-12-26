#!/usr/bin/env python3
"""Drive the five unchanged Repomod workloads like receipts/D10/repomod-rerun/run_repomod.py.

Same argv/stdin/env/cwd/sandbox shape; candidate binary is arbitrary and no pinned digest check.
Sanitizes host paths with placeholders.
"""

import argparse
import hashlib
import json
import os
import platform
import re
import shutil
import subprocess
import sys
from pathlib import Path

TITLES = json.dumps({"rows": {"acme/demo": [
    {"number": i, "title": "messy title" if i % 2 else "fix: handle empty input", "url": "url", "draft": False}
    for i in range(1, 65)]}, "errors": {}}).encode()

SANDBOX_PROFILE = """(version 1)
(allow default)
(deny network*)
(deny file-write*)
(allow file-write* (subpath "{root}"))
(allow file-write* (literal "/dev/null"))
(allow file-write* (literal "/dev/tty"))
(allow file-write* (literal "/dev/dtracehelper"))
(allow file-write* (literal "/dev/ptmx"))
(allow file-write* (regex #"^/dev/ttys[0-9]+$"))
"""

HOST_PATH_RE = re.compile(r"/(?:private/)?(?:Users|home)/[^/\s'\"]+(?:/[^\s'\"]*)?")


def sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


def case_table(stuff, buildlib):
    request = dict(
        operation="files",
        checkout=str(buildlib),
        repository="laputa-systems/buildlib",
        fork=False,
        changed=[],
    )
    cli = str(stuff / "xsh/repomod/cli.xsh")
    return {
        "workflows": {
            "argv": [cli, "rule", "workflows"],
            "stdin": json.dumps(request).encode(),
        },
        "languages": {
            "argv": [cli, "rule", "check", "--rule", "language-tags",
                     "--repository", "laputa-systems/buildlib",
                     "--checkout", str(buildlib), "--tag", "python"],
            "stdin": b"",
        },
        "substitute": {
            "argv": [cli, "tools", "substitute", "ninja", "--json"],
            "stdin": b"",
        },
        "missing": {
            "argv": [cli, "tools", "substitute", "no-such-fleet-tool", "--json"],
            "stdin": b"",
        },
        "titles": {
            "argv": [cli, "rule", "titles"],
            "stdin": TITLES,
        },
    }


def sanitize(text, pairs):
    for needle, replacement in sorted(pairs, key=lambda p: -len(p[0])):
        if needle:
            text = text.replace(needle, replacement)
    text = HOST_PATH_RE.sub("<home>", text)
    return text


def run_case(scratch, case, binary, argv_template, stdin_bytes, stuff, buildlib, worktree):
    cell = scratch / case
    if cell.exists():
        shutil.rmtree(cell)
    root = cell / "root"
    work, home, tmp = root / "work", root / "home", root / "tmp"
    for directory in (work, home, tmp):
        directory.mkdir(parents=True)
    profile = SANDBOX_PROFILE.replace("{root}", os.path.realpath(str(root)))
    profile_path = cell / "sandbox.sb"
    profile_path.write_text(profile, encoding="utf-8")
    env = {
        "PATH": "/usr/local/bin:/usr/bin:/bin",
        "HOME": str(home),
        "TMPDIR": str(tmp),
        "LC_ALL": "C.UTF-8",
        "REPOMOD_CATALOG": str(stuff / "fleet/catalog.toml"),
    }
    command = ["/usr/bin/sandbox-exec", "-f", str(profile_path), str(binary), *argv_template]
    try:
        proc = subprocess.run(
            command, cwd=str(work), env=env, input=stdin_bytes,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True, timeout=120,
        )
    except subprocess.TimeoutExpired:
        return {"case": case, "exit": None, "timeout": True, "stdout": "", "stderr": ""}
    pairs = [
        (os.path.realpath(str(root)), "<sandbox>"),
        (str(root), "<sandbox>"),
        (str(cell), "<case-dir>"),
        (str(scratch), "<scratch>"),
        (str(stuff), "<stuff>"),
        (str(buildlib), "<buildlib>"),
        (str(stuff.resolve()), "<stuff>"),
        (str(buildlib.resolve()), "<buildlib>"),
        (str(worktree), "<WT>"),
        (str(binary), "<candidate-xsh>"),
    ]
    return {
        "case": case,
        "exit": proc.returncode,
        "stdout_bytes": len(proc.stdout),
        "stderr_bytes": len(proc.stderr),
        "stdout_sha256": sha256_bytes(proc.stdout),
        "stderr_sha256": sha256_bytes(proc.stderr),
        "stdout": sanitize(proc.stdout.decode("utf-8", "replace"), pairs),
        "stderr": sanitize(proc.stderr.decode("utf-8", "replace"), pairs),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--candidate-xsh", type=Path, required=True)
    parser.add_argument("--stuff", type=Path, required=True)
    parser.add_argument("--buildlib", type=Path, required=True)
    parser.add_argument("--scratch", type=Path, required=True)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--cases", default="workflows,languages,substitute,missing,titles")
    parser.add_argument("--stderr-lines", type=int, default=12)
    args = parser.parse_args()
    for name in ("candidate_xsh", "stuff", "buildlib", "scratch"):
        setattr(args, name, getattr(args, name).resolve())
    worktree = Path(__file__).resolve().parents[4]
    if args.scratch.exists():
        shutil.rmtree(args.scratch)
    args.scratch.mkdir(parents=True)
    cases = case_table(args.stuff, args.buildlib)
    summary = {}
    for case in args.cases.split(","):
        entry = cases[case]
        result = run_case(args.scratch, case, args.candidate_xsh, entry["argv"], entry["stdin"],
                          args.stuff, args.buildlib, worktree)
        summary[case] = result
        lines = result["stderr"].splitlines()
        print("== %s exit=%s stdout=%dB stderr=%dB" % (
            case, result["exit"], result.get("stdout_bytes", 0), result.get("stderr_bytes", 0)))
        if lines:
            print("\n".join(lines[:args.stderr_lines]))
        if result.get("stdout"):
            print("stdout:", result["stdout"][:600].replace("\n", "\\n"))
        print()
    if args.out:
        args.out.write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
