#!/usr/bin/env python3
"""D10 Repomod unchanged-workload differential rerun on main f0ff3609 (macOS arm64 only).

Runs the pinned Stuff ``xsh/repomod/cli.xsh`` cases from the BPOZ
``fleet-pinned.py`` contract against the pinned Buildlib export, first with the
pinned Rust XSH reference binary and then with the current-main candidate
binary, each in a fresh macOS sandbox-exec cell. Reference outputs must match
the pinned contract; candidate outputs are compared byte for byte and the
first failure is recorded. Receipts are sanitized with placeholders.
"""

import argparse
import hashlib
import json
import os
import platform
import re
import shutil
import stat
import subprocess
import sys
from pathlib import Path

REFERENCE_XSH_SHA256 = "8e73634a55cc904b7373f4cebe94939064c84646c6436ae6e8dfac010259352c"
REFERENCE_XSH_BYTES = 48232880
CANDIDATE_XSH_SHA256 = "12d8193fc770f0c87ada9fc7e169cd1650494abd93f0e8955683ecc6c3a1951f"
CANDIDATE_XSH_BYTES = 1763616
CANDIDATE_XSHT_SHA256 = "ea0d30054b09306d80f33e4e34dca2d8829af6e486a05fce2b0b82f5fcf08f0d"
CANDIDATE_XSHT_BYTES = 2028449
BASE_COMMIT = "f0ff3609fc8b867b24331cc6cbd5ee80b9a19299"
DEV_STORE_IDENTITY = "5e9418e7aad93f581ccfa2e62e9f1ac3c62b936e1dc39af84679fa0d7eeedb1c"

STUFF_PIN = "3bc0b34cddd332c4b0ceaaaa334e0fff2b743068"
STUFF_TREE = "0fa09940374ba0ecc2d2bf91df28c196f617f378"
BUILDLIB_PIN = "57aabfcf3b933e810193cf271f84a95f17e5ae0f"
BUILDLIB_TREE = "3a477b02c2089cb18ddf8ab7a2ff73fa7a7896a3"

STUFF_FILES = {
    "fleet/catalog.toml": {
        "bytes": 46748,
        "sha256": "2daf0d2344b2fd1185a981cd8968cf31390d8a87c7627a0c3283ff63f4ea00b6",
    },
    "fleet/policy/owned-substitutes.toml": {
        "bytes": 33023,
        "sha256": "8f4ef7f32c4c4a142a75198918eb957c8007434ce5ba02bce777dd8e7ffb252e",
    },
    "xsh/repomod/cli.xsh": {
        "bytes": 36169,
        "sha256": "34a725990c23b372c76b9eb5dc49ddc87c286b169f39e254138392ddedff0bb4",
    },
}

BUILDLIB_ACTION_FILES = [
    *[f".github/workflows/{job}.yml" for job in ("ci", "lint", "release", "setup")],
    *[f"{action}/action.yml" for action in (
        "ci-filter", "forge-restore", "forge-save", "kache-restore",
        "kache-save", "release-gate", "setup",
    )],
]

TITLES = json.dumps({"rows": {"acme/demo": [
    {"number": i, "title": "messy title" if i % 2 else "fix: handle empty input", "url": "url", "draft": False}
    for i in range(1, 65)]}, "errors": {}}).encode()

MISSING_STDERR = b"repomod: no owned substitute for 'no-such-fleet-tool'\n"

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
HOST_TEMP_RE = re.compile(r"/(?:private/)?var/folders/[^\s'\"]+")
FORBIDDEN_TEXT = ("/" + "Users/", "/var/" + "folders/", "/private/" + "var/folders/", "/private/" + "tmp/")
FORBIDDEN_BYTES = tuple(fragment.encode("utf-8") for fragment in FORBIDDEN_TEXT)

SENTINEL_NAMES = ("xsh", "zxsh", "blood", "rustc", "cargo")


def sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


def sha256_file(path):
    digest = hashlib.sha256()
    with open(path, "rb") as stream:
        for chunk in iter(lambda: stream.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def file_info(path, placeholder, expected_sha, expected_bytes):
    actual_sha = sha256_file(path)
    actual_bytes = os.path.getsize(path)
    if actual_sha != expected_sha or actual_bytes != expected_bytes:
        raise SystemExit(
            "%s does not match the pinned artifact: sha256 %s (%d bytes), expected %s (%d bytes)"
            % (placeholder, actual_sha, actual_bytes, expected_sha, expected_bytes)
        )
    return {"placeholder": placeholder, "sha256": actual_sha, "bytes": actual_bytes}


def describe_entry(path):
    info = os.lstat(path)
    if stat.S_ISLNK(info.st_mode):
        return "symlink " + os.readlink(path)
    if stat.S_ISDIR(info.st_mode):
        return "dir %04o" % stat.S_IMODE(info.st_mode)
    if stat.S_ISREG(info.st_mode):
        return "file %04o %d %s" % (stat.S_IMODE(info.st_mode), info.st_size, sha256_file(path))
    return "other %o" % stat.S_IFMT(info.st_mode)


def snapshot(root):
    entries = {}
    pending = [Path(root)]
    while pending:
        current = pending.pop()
        for entry in sorted(os.scandir(current), key=lambda e: e.name):
            rel = Path(entry.path).relative_to(root).as_posix()
            entries[rel] = describe_entry(entry.path)
            if stat.S_ISDIR(entry.stat(follow_symlinks=False).st_mode):
                pending.append(Path(entry.path))
    return entries


def tree_digest(entries):
    digest = hashlib.sha256()
    for rel in sorted(entries):
        digest.update(rel.encode("utf-8") + b"\0" + entries[rel].encode("utf-8") + b"\n")
    return digest.hexdigest()


def effect_changes(before, after):
    changes = []
    for rel in sorted(set(before) | set(after)):
        old, new = before.get(rel), after.get(rel)
        if old == new:
            continue
        if old is None:
            change = "created"
        elif new is None:
            change = "removed"
        else:
            change = "modified"
        changes.append({"path": rel, "change": change, "before": old, "after": new})
    return changes


def tree_manifest_digest(root):
    digest = hashlib.sha256()
    root = Path(root)
    count = 0
    for path in sorted(p for p in root.rglob("*") if p.is_file() and not p.is_symlink()):
        rel = path.relative_to(root).as_posix()
        digest.update(rel.encode("utf-8") + b"\0" + sha256_file(path).encode("utf-8") + b"\n")
        count += 1
    return digest.hexdigest(), count


class Sanitizer:
    def __init__(self, pairs):
        self.pairs = sorted(pairs, key=lambda pair: -len(pair[0]))

    def text(self, value):
        for needle, replacement in self.pairs:
            if needle:
                value = value.replace(needle, replacement)
        value = HOST_TEMP_RE.sub("<host-tmp>", value)
        value = HOST_PATH_RE.sub("<home>", value)
        return value

    def bytes(self, data):
        return self.text(data.decode("utf-8", "backslashreplace")).encode("utf-8")

    def check_clean(self, label, value):
        text = value if isinstance(value, str) else value.decode("utf-8", "backslashreplace")
        for fragment in FORBIDDEN_TEXT:
            if fragment in text:
                raise SystemExit("%s still leaks host path fragment %r" % (label, fragment))
        return value


def stream_record(raw, sanitizer, label):
    text = raw.decode("utf-8", "replace")
    sanitized = sanitizer.text(text)
    sanitizer.check_clean(label, sanitized)
    record = {"bytes": len(raw), "sha256": sha256_bytes(raw)}
    record["text"] = sanitized if len(sanitized) <= 4096 else sanitized[:4096] + "...[truncated]"
    if sanitized != text:
        record["sanitized_sha256"] = sha256_bytes(sanitized.encode("utf-8"))
    return record, sanitized.encode("utf-8")


def first_differing_line(candidate_bytes, reference_bytes, sanitizer):
    if candidate_bytes == reference_bytes:
        return None
    cand = candidate_bytes.split(b"\n")
    ref = reference_bytes.split(b"\n")
    for index in range(max(len(cand), len(ref))):
        c = cand[index] if index < len(cand) else None
        r = ref[index] if index < len(ref) else None
        if c != r:
            return {
                "line": index + 1,
                "candidate": None if c is None else sanitizer.text(c.decode("utf-8", "replace"))[:400],
                "reference": None if r is None else sanitizer.text(r.decode("utf-8", "replace"))[:400],
            }
    return {"line": None, "candidate_bytes": len(candidate_bytes), "reference_bytes": len(reference_bytes)}


def parse_diagnostics(stderr_bytes, sanitizer):
    lines = stderr_bytes.decode("utf-8", "replace").splitlines()
    codes = {}
    blocks = []
    i = 0
    while i < len(lines):
        line = lines[i]
        if line.startswith("err[") and "]" in line:
            code = line[4:line.index("]")]
            codes[code] = codes.get(code, 0) + 1
            block = [line]
            j = i + 1
            while j < len(lines) and lines[j].strip() != "" and not lines[j].startswith("err["):
                block.append(lines[j])
                j += 1
            blocks.append(block)
            i = j
            while i < len(lines) and lines[i].strip() == "":
                i += 1
        else:
            i += 1
    first = [sanitizer.text(part) for part in blocks[0]] if blocks else None
    sample = [[sanitizer.text(part) for part in block] for block in blocks[:8]]
    return {"count": sum(codes.values()), "codes": codes, "first_block": first, "first_blocks": sample}


def recorded_reference_record(case_dir):
    out = (case_dir / "stdout.bin").read_bytes()
    err = (case_dir / "stderr.bin").read_bytes()
    run = json.loads((case_dir / "run.json").read_text(encoding="utf-8"))
    record = {
        "exit": run["exit"],
        "stdout_bytes": len(out),
        "stdout_sha256": sha256_bytes(out),
        "stderr_bytes": len(err),
        "stderr_sha256": sha256_bytes(err),
    }
    return record, out, err


def host_cc():
    try:
        proc = subprocess.run(["cc", "--version"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, timeout=10)
    except (OSError, subprocess.SubprocessError):
        return "unavailable"
    lines = proc.stdout.splitlines()
    return lines[0].strip() if proc.returncode == 0 and lines else "unavailable"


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


def validate_reference(case, exit_code, stdout, stderr):
    checks = {"exit_expected": exit_code == (1 if case == "missing" else 0)}
    if case == "missing":
        checks["stderr_exact"] = stderr == MISSING_STDERR
    else:
        checks["stderr_empty"] = stderr == b""
    try:
        report = json.loads(stdout.decode("utf-8"))
        checks["json"] = True
    except (UnicodeDecodeError, json.JSONDecodeError):
        report = None
        checks["json"] = False
    if case == "workflows":
        checks["paths_and_problems"] = report == {"paths": BUILDLIB_ACTION_FILES, "problems": []}
    elif case == "languages":
        checks["one_finding"] = (
            isinstance(report, list) and len(report) == 1
            and report[0].get("rule") == "language-tags"
            and report[0].get("repository") == "laputa-systems/buildlib"
            and report[0].get("message") == "XSH source is present but the catalog has no xsh tag"
        )
    elif case == "substitute":
        checks["substitute_report"] = report == [
            {"kind": "package:apk", "matched": "ninja", "producer": "laputa-systems/gluon"}
        ]
    elif case == "missing":
        checks["empty_list"] = report == []
    elif case == "titles":
        findings = report.get("acme/demo") if isinstance(report, dict) else None
        checks["title_findings"] = (
            isinstance(findings, list) and len(findings) == 32
            and all(isinstance(item, dict) and item.get("kind") == "violation" for item in findings)
        )
    return checks, all(checks.values())


def sandbox_run(scratch, case, role, binary, placeholder, argv_template, stdin_bytes, fs_env,
                stuff, buildlib, worktree):
    cell = scratch / "cells" / case / role
    if cell.exists():
        shutil.rmtree(cell)
    root = cell / "root"
    work, home, tmp, path_dir = root / "work", root / "home", root / "tmp", root / "path"
    for directory in (work, home, tmp, path_dir):
        directory.mkdir(parents=True)
    profile = SANDBOX_PROFILE.replace("{root}", os.path.realpath(str(root)))
    profile_path = cell / "sandbox.sb"
    profile_path.write_text(profile, encoding="utf-8")
    argv = list(argv_template)
    env = {
        "PATH": "/usr/local/bin:/usr/bin:/bin",
        "HOME": str(home),
        "TMPDIR": str(tmp),
        "LC_ALL": "C.UTF-8",
        "REPOMOD_CATALOG": str(stuff / "fleet/catalog.toml"),
    }
    env.update(fs_env)
    before_root = snapshot(root)
    before_work = snapshot(work)
    command = ["/usr/bin/sandbox-exec", "-f", str(profile_path), str(binary), *argv]
    try:
        proc = subprocess.run(
            command, cwd=str(work), env=env, input=stdin_bytes,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True, timeout=120,
        )
    except subprocess.TimeoutExpired as expired:
        raise SystemExit("%s/%s timed out after 120s" % (case, role)) from expired
    after_root = snapshot(root)
    after_work = snapshot(work)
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
    ]
    if not str(binary).startswith(("/bin/", "/usr/bin/", "/usr/sbin/", "/sbin/")):
        pairs.extend([(str(binary), placeholder), (str(binary.resolve()), placeholder)])
    sanitizer = Sanitizer(pairs)
    canonical_profile = SANDBOX_PROFILE.replace("{root}", "<sandbox>")
    stdout_record, stdout_bytes = stream_record(proc.stdout, sanitizer, case + "/" + role + "/stdout")
    stderr_record, stderr_bytes = stream_record(proc.stderr, sanitizer, case + "/" + role + "/stderr")
    stdin_text = stdin_bytes.decode("utf-8", "replace")
    stdin_record = {
        "bytes": len(stdin_bytes),
        "sha256": sha256_bytes(stdin_bytes),
        "text": sanitizer.text(stdin_text),
    }
    record = {
        "case": case,
        "role": role,
        "binary": {
            "placeholder": placeholder,
            "sha256": sha256_file(binary),
            "bytes": os.path.getsize(binary),
        },
        "argv": [sanitizer.text(arg) for arg in argv],
        "command": [sanitizer.text(part) for part in command],
        "cwd": sanitizer.text(str(work)),
        "env": {name: sanitizer.text(value) for name, value in sorted(env.items())},
        "stdin": stdin_record,
        "confinement": {
            "kind": "macos-sandbox-exec",
            "profile_sha256": sha256_bytes(canonical_profile.encode("utf-8")),
            "write_roots": ["<sandbox>"],
            "network": "denied",
            "path_mode": "harness:/usr/local/bin:/usr/bin:/bin",
            "timeout_seconds": 120,
        },
        "exit": proc.returncode,
        "stdout": stdout_record,
        "stderr": stderr_record,
        "fs": {
            "work": {
                "before_sha256": tree_digest(before_work),
                "after_sha256": tree_digest(after_work),
                "changes": effect_changes(before_work, after_work),
            },
            "sandbox": {
                "before_sha256": tree_digest(before_root),
                "after_sha256": tree_digest(after_root),
                "changes": effect_changes(before_root, after_root),
            },
        },
    }
    return record, proc.stdout, proc.stderr, stdout_bytes, stderr_bytes, sanitizer


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--reference-xsh", type=Path, required=True)
    parser.add_argument("--candidate-xsh", type=Path, required=True)
    parser.add_argument("--stuff", type=Path, required=True)
    parser.add_argument("--buildlib", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--summary", type=Path, required=True)
    parser.add_argument("--scratch", type=Path, required=True)
    parser.add_argument("--recorded-reference", type=Path,
                        default=Path(__file__).resolve().parent.parent / "repomod")
    args = parser.parse_args()
    for name in ("reference_xsh", "candidate_xsh", "stuff", "buildlib", "out", "summary", "scratch",
                 "recorded_reference"):
        setattr(args, name, getattr(args, name).resolve())

    if sys.platform != "darwin" or platform.machine() != "arm64":
        raise SystemExit("D10 Repomod workloads are scoped to macOS arm64 only")

    reference_xsh = file_info(args.reference_xsh, "<reference-xsh>", REFERENCE_XSH_SHA256, REFERENCE_XSH_BYTES)
    candidate_xsh = file_info(args.candidate_xsh, "<candidate-xsh>", CANDIDATE_XSH_SHA256, CANDIDATE_XSH_BYTES)

    stuff_manifest_sha, stuff_count = tree_manifest_digest(args.stuff)
    buildlib_manifest_sha, buildlib_count = tree_manifest_digest(args.buildlib)
    stuff_sources = {}
    for rel, expected in sorted(STUFF_FILES.items()):
        path = args.stuff / rel
        actual = sha256_file(path)
        size = os.path.getsize(path)
        if actual != expected["sha256"] or size != expected["bytes"]:
            raise SystemExit("staged stuff %s does not match the pinned digest" % rel)
        stuff_sources[rel] = {"bytes": size, "sha256": actual}
    for rel in BUILDLIB_ACTION_FILES:
        if not (args.buildlib / rel).is_file():
            raise SystemExit("staged buildlib is missing action file %s" % rel)
    counts = {
        "xsh/repomod": sum(1 for p in (args.stuff / "xsh/repomod").rglob("*") if p.is_file()),
        "xsh/fleet": sum(1 for p in (args.stuff / "xsh/fleet").rglob("*") if p.is_file()),
        "xsh/ci": sum(1 for p in (args.stuff / "xsh/ci").rglob("*") if p.is_file()),
    }
    if counts != {"xsh/repomod": 412, "xsh/fleet": 25, "xsh/ci": 10}:
        raise SystemExit("staged stuff file counts do not match the pinned tree: %r" % counts)

    path_entries = {}
    for name in SENTINEL_NAMES:
        found = shutil.which(name, path="/usr/local/bin:/usr/bin:/bin")
        path_entries[name] = found

    if args.scratch.exists():
        shutil.rmtree(args.scratch)
    args.scratch.mkdir(parents=True)
    args.out.mkdir(parents=True, exist_ok=True)

    worktree = Path(__file__).resolve().parents[3]
    cases = case_table(args.stuff, args.buildlib)
    summary = {
        "schema": "transfusion.d10.repomod/v1",
        "ticket": "D10 Repomod unchanged workloads rerun (main f0ff3609)",
        "scope": "macOS arm64 (aarch64-apple-darwin) only; Linux and musl unrun and unqualified",
        "host": {
            "system": platform.system(),
            "machine": platform.machine(),
            "release": platform.release(),
            "macos": platform.mac_ver()[0],
            "cc": host_cc(),
        },
        "binaries": {
            "reference_xsh": reference_xsh,
            "candidate_xsh": candidate_xsh,
        },
        "rerun": {
            "base_commit": BASE_COMMIT,
            "dev_store_identity": DEV_STORE_IDENTITY,
            "candidate_xsht": {"bytes": CANDIDATE_XSHT_BYTES, "sha256": CANDIDATE_XSHT_SHA256},
            "recorded_reference_dir": "<WT>/receipts/D10/repomod",
        },
        "path_probe": {
            "path": "/usr/local/bin:/usr/bin:/bin",
            "names": list(SENTINEL_NAMES),
            "resolved": path_entries,
            "xsh_absent_from_path": all(path_entries[name] is None for name in ("xsh", "zxsh")),
        },
        "pins": {
            "stuff": {"commit": STUFF_PIN, "tree": STUFF_TREE, "files": stuff_count,
                      "manifest_sha256": stuff_manifest_sha, "key_files": stuff_sources,
                      "subtree_file_counts": counts},
            "buildlib": {"commit": BUILDLIB_PIN, "tree": BUILDLIB_TREE, "files": buildlib_count,
                         "manifest_sha256": buildlib_manifest_sha,
                         "action_files": BUILDLIB_ACTION_FILES},
        },
        "cases": {},
    }

    failures = []
    for case in ("workflows", "languages", "substitute", "missing", "titles"):
        entry = cases[case]
        reference, ref_stdout, ref_stderr, ref_san_out, ref_san_err, ref_sanitizer = sandbox_run(
            args.scratch, case, "reference", args.reference_xsh, "<reference-xsh>",
            entry["argv"], entry["stdin"], {}, args.stuff, args.buildlib, worktree,
        )
        candidate, cand_stdout, cand_stderr, cand_san_out, cand_san_err, cand_sanitizer = sandbox_run(
            args.scratch, case, "candidate", args.candidate_xsh, "<candidate-xsh>",
            entry["argv"], entry["stdin"], {}, args.stuff, args.buildlib, worktree,
        )
        ref_checks, ref_ok = validate_reference(case, reference["exit"], ref_stdout, ref_stderr)
        reference["expected_checks"] = ref_checks
        reference["reference_matches_expected"] = ref_ok

        recorded_dir = args.recorded_reference / case / "reference"
        recorded_record, recorded_out, recorded_err = recorded_reference_record(recorded_dir)
        recorded_match = {
            "exit_equal": reference["exit"] == recorded_record["exit"],
            "stdout_sanitized_equal": ref_san_out == recorded_out,
            "stderr_sanitized_equal": ref_san_err == recorded_err,
            "raw_stdout_equals_sanitized": ref_stdout == ref_san_out,
            "raw_stderr_equals_sanitized": ref_stderr == ref_san_err,
        }
        recorded_match["match"] = (
            recorded_match["exit_equal"]
            and recorded_match["stdout_sanitized_equal"]
            and recorded_match["stderr_sanitized_equal"]
        )

        candidate_vs_recorded = {
            "exit_equal": candidate["exit"] == recorded_record["exit"],
            "stdout_equal": cand_san_out == recorded_out,
            "stderr_equal": cand_san_err == recorded_err,
        }
        candidate_vs_recorded["match"] = all(candidate_vs_recorded.values())

        byte_equal = {
            "exit_equal": candidate["exit"] == reference["exit"],
            "stdout_equal": candidate["stdout"]["sha256"] == reference["stdout"]["sha256"]
            and candidate["stdout"]["bytes"] == reference["stdout"]["bytes"],
            "stderr_equal": candidate["stderr"]["sha256"] == reference["stderr"]["sha256"]
            and candidate["stderr"]["bytes"] == reference["stderr"]["bytes"],
        }
        byte_equal["byte_equal"] = all(byte_equal.values())
        cand_lines = cand_san_err.decode("utf-8", "replace").splitlines()
        diagnostics = parse_diagnostics(cand_stderr, cand_sanitizer)
        first_lines = {
            "stdout": first_differing_line(cand_stdout, ref_stdout, cand_sanitizer),
            "stderr": first_differing_line(cand_stderr, ref_stderr, cand_sanitizer),
            "stdout_vs_recorded": first_differing_line(cand_san_out, recorded_out, cand_sanitizer),
            "stderr_vs_recorded": first_differing_line(cand_san_err, recorded_err, cand_sanitizer),
        }
        first_failure = None
        if not byte_equal["byte_equal"]:
            first_failure = {
                "exit": candidate["exit"],
                "stdout_bytes": len(cand_stdout),
                "stderr_bytes": len(cand_stderr),
                "stderr_sha256": sha256_bytes(cand_stderr),
                "stderr_line_count": len(cand_lines),
                "diagnostic_count": diagnostics["count"],
                "diagnostic_codes": diagnostics["codes"],
                "first_diagnostic": cand_lines[:4],
                "first_diagnostic_block": diagnostics["first_block"],
            }

        for role, record, raw_out, raw_err, san_out, san_err in (
            ("reference", reference, ref_stdout, ref_stderr, ref_san_out, ref_san_err),
            ("candidate", candidate, cand_stdout, cand_stderr, cand_san_out, cand_san_err),
        ):
            case_dir = args.out / case / role
            if case_dir.exists():
                shutil.rmtree(case_dir)
            case_dir.mkdir(parents=True, exist_ok=True)
            (case_dir / "stdout.bin").write_bytes(san_out)
            (case_dir / "stderr.bin").write_bytes(san_err)
            (case_dir / "run.json").write_text(json.dumps(record, indent=2, sort_keys=True) + "\n", encoding="utf-8")

        case_pass = (
            byte_equal["byte_equal"]
            and recorded_match["match"]
            and candidate_vs_recorded["match"]
            and ref_ok
        )
        entry_summary = {
            "argv": [part.replace(str(args.stuff), "<stuff>").replace(str(args.buildlib), "<buildlib>")
                     for part in entry["argv"]],
            "stdin": reference["stdin"],
            "env": reference["env"],
            "pass": case_pass,
            "candidate_result": {
                "exit": candidate["exit"],
                "stdout_bytes": candidate["stdout"]["bytes"],
                "stdout_sha256": candidate["stdout"]["sha256"],
                "stderr_bytes": candidate["stderr"]["bytes"],
                "stderr_sha256": candidate["stderr"]["sha256"],
            },
            "recorded_reference": recorded_record,
            "recorded_reference_match": recorded_match,
            "candidate_matches_recorded_reference": candidate_vs_recorded,
            "first_differing_line": first_lines,
            "diagnostics": {
                "count": diagnostics["count"],
                "codes": diagnostics["codes"],
                "first_block": diagnostics["first_block"],
                "first_blocks": diagnostics["first_blocks"],
            },
            "reference": reference,
            "candidate": candidate,
            "comparison": {
                "candidate_matches_reference": byte_equal["byte_equal"],
                "byte_equal": byte_equal,
                "candidate_first_failure": first_failure,
                "reference_matches_expected": ref_ok,
            },
        }
        summary["cases"][case] = entry_summary
        if not ref_ok:
            failures.append(case)

    summary["verdict"] = {
        "reference_all_expected": not failures,
        "reference_failed_cases": failures,
        "recorded_reference_all_match": all(
            value["recorded_reference_match"]["match"] for value in summary["cases"].values()
        ),
        "passed_cases": [case for case, value in summary["cases"].items() if value["pass"]],
        "failed_cases": [case for case, value in summary["cases"].items() if not value["pass"]],
        "pass_count": sum(1 for value in summary["cases"].values() if value["pass"]),
        "fail_count": sum(1 for value in summary["cases"].values() if not value["pass"]),
        "candidate_matches_reference_cases": [
            case for case, value in summary["cases"].items()
            if value["comparison"]["candidate_matches_reference"]
        ],
        "candidate_failed_cases": [
            case for case, value in summary["cases"].items()
            if not value["comparison"]["candidate_matches_reference"]
        ],
    }

    args.summary.write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(summary["verdict"], indent=2, sort_keys=True))
    return 0 if not failures else 1


if __name__ == "__main__":
    sys.exit(main())
