#!/usr/bin/env python3
"""D10/S2 qualification runner (TRF-30 replay on Blood v0.0.22, macOS arm64 only).

Runs the unchanged Buildlib ci_filter operation with the pinned candidate
binaries and the pinned Rust XSH reference binary in disposable macOS
sandbox-exec cells, compares exit status, stdout, stderr and filesystem
effects byte for byte, and runs the negative controls recorded in
negative-controls.json. Exits non-zero when any required comparison,
expected stream, filesystem-effect observation or control fails.

The committed receipts are sanitized: host paths are replaced by <sandbox>,
<scratch>, <candidate-xsh>, <candidate-xsht> and <reference-xsh> placeholders.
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

CANDIDATE_XSH_SHA256 = "bec7121f299646f9f7b4312efea891d1e82b481eb311ea3cd529408b3210ec8b"
CANDIDATE_XSH_BYTES = 1233280
CANDIDATE_XSHT_SHA256 = "ad3abfa0989ee3a62fdca1b47d58880cf37471ea7fbfa4cdcf6fa3f88e421a86"
CANDIDATE_XSHT_BYTES = 1481505
REFERENCE_XSH_SHA256 = "8e73634a55cc904b7373f4cebe94939064c84646c6436ae6e8dfac010259352c"
REFERENCE_XSH_BYTES = 48232880

FIXTURES = {
    "ci_filter.xsh": {
        "bytes": 23184,
        "sha256": "c7491b854098a3c5048817510868be2e89329f9214d506f717a4e4f3ae277038",
    },
    "example-table.txt": {
        "bytes": 1128,
        "sha256": "121fe9d3e99f6d98022621a1cc634007a5118830d0a9d0ddcabb394fed35b54e",
    },
    "TODO.md": {
        "bytes": 7956,
        "sha256": "09d386ee113de5cc71145e603f40d36abc54e851a1670efd3686d198983e726c",
    },
}

PATHS_EXPECTED_OUT = b'code=false\ngroups={"code":false}\n'
AGGREGATE_FAILURE_NEEDS = '{"ci-filter":{"result":"failure"}}'
AGGREGATE_FAILURE_ERR = b"not ok: ci-filter failure\n"
AGGREGATE_SUCCESS_NEEDS = '{"ci-filter":{"result":"success"}}'
MUTATED_TABLE_OUT = b'code=true\ngroups={"code":true}\n'

# Flags shared with scripts/target_runner.py; network is denied outright here
# because the pinned ci_filter paths and aggregate modes make no network calls.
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

CASES = {
    "paths": {
        "required": True,
        "argv": ["ci_filter.xsh", "--", "paths", "example-table.txt", "TODO.md"],
        "env": {},
        "expected": {"exit": 0, "stdout": PATHS_EXPECTED_OUT, "stderr": b""},
    },
    "aggregate": {
        "required": True,
        "argv": ["ci_filter.xsh", "--", "aggregate"],
        "env": {"CI_NEEDS": AGGREGATE_FAILURE_NEEDS},
        "expected": {"exit": 1, "stdout": b"", "stderr": AGGREGATE_FAILURE_ERR},
    },
    "aggregate-success": {
        "required": True,
        "argv": ["ci_filter.xsh", "--", "aggregate"],
        "env": {"CI_NEEDS": AGGREGATE_SUCCESS_NEEDS},
        "expected": {"exit": 0, "stdout": b"", "stderr": b""},
    },
    "paths-absolute-table": {
        "required": False,
        "argv": ["ci_filter.xsh", "--", "paths", "<work>/example-table.txt", "TODO.md"],
        "env": {},
        "expected": {"exit": 0, "stdout": PATHS_EXPECTED_OUT, "stderr": b""},
    },
}

ARGV_CONTROLS = [
    ("no-mode", ["ci_filter.xsh", "--"], "red"),
    ("paths-missing-table", ["ci_filter.xsh", "--", "paths"], "red"),
    ("unknown-mode", ["ci_filter.xsh", "--", "bogus"], "red"),
    ("missing-script", ["missing.xsh", "--", "paths", "example-table.txt", "TODO.md"], "red"),
    ("separator-omitted", ["ci_filter.xsh", "paths", "example-table.txt", "TODO.md"], "compatible"),
]

SENTINEL_NAMES = ["xsh", "zxsh", "rustc", "cargo", "blood"]
TRIPWIRE_NAMES = ["xsh", "zxsh", "rustc", "cargo", "blood", "python3", "python", "sh", "bash", "zsh", "git", "gh"]
HOST_TEMP_RE = re.compile(r"/(?:private/)?var/folders/[^\s'\"]+")
HOST_HOME_RE = re.compile(r"/(?:Users|home)/[^/\s'\"]+(?:/[^\s'\"]*)?")
FORBIDDEN_TEXT = ("/" + "Users/", "/var/" + "folders/", "/private/" + "var/folders/", "/private/" + "tmp/")
FORBIDDEN_BYTES = tuple(fragment.encode("utf-8") for fragment in FORBIDDEN_TEXT)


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
            if stat.S_ISDIR(entry.stat(follow_symlinks=False).st_mode):
                entries[rel] = describe_entry(entry.path)
                pending.append(Path(entry.path))
            else:
                entries[rel] = describe_entry(entry.path)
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


class Sanitizer:
    def __init__(self, pairs):
        self.pairs = sorted(pairs, key=lambda pair: -len(pair[0]))

    def text(self, value):
        for needle, replacement in self.pairs:
            if needle:
                value = value.replace(needle, replacement)
        value = HOST_TEMP_RE.sub("<host-tmp>", value)
        return HOST_HOME_RE.sub("<home>", value)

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
    return record


def sandbox_run(scratch, key, role, binary, placeholder, argv_template, extra_env,
                fixtures_dir, fixture_bytes=None, mutate=None, path_mode="empty", timeout=120):
    cell = scratch / "cells" / key / role
    if cell.exists():
        shutil.rmtree(cell)
    root = cell / "root"
    work, home, tmp, path_dir = root / "work", root / "home", root / "tmp", root / "path"
    for directory in (work, home, tmp, path_dir):
        directory.mkdir(parents=True)
    if fixture_bytes is None:
        for name in sorted(FIXTURES):
            shutil.copyfile(fixtures_dir / name, work / name)
            os.chmod(work / name, 0o644)
    else:
        for name, data in sorted(fixture_bytes.items()):
            (work / name).write_bytes(data)
            os.chmod(work / name, 0o644)
    if mutate is not None:
        mutate(work)
    tripwire_log = None
    if path_mode == "tripwires":
        tripwire_log = root / "tripwire.log"
        for name in TRIPWIRE_NAMES:
            stub = path_dir / name
            stub.write_text(
                "#!/bin/sh\n"
                'printf "%%s\\n" "%s $*" >> "%s"\n'
                'echo "transfusion-d10 tripwire: %s was invoked" >&2\n'
                "exit 97\n" % (name, tripwire_log, name),
                encoding="utf-8",
            )
            stub.chmod(0o755)
    profile = SANDBOX_PROFILE.replace("{root}", os.path.realpath(str(root)))
    profile_path = cell / "sandbox.sb"
    profile_path.write_text(profile, encoding="utf-8")
    argv = [arg.replace("<work>", str(work)) for arg in argv_template]
    env = {"PATH": str(path_dir), "HOME": str(home), "TMPDIR": str(tmp), "LC_ALL": "C.UTF-8"}
    env.update(extra_env)
    before_root = snapshot(root)
    before_work = snapshot(work)
    command = ["/usr/bin/sandbox-exec", "-f", str(profile_path), str(binary), *argv]
    try:
        proc = subprocess.run(
            command, cwd=str(work), env=env, stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True, timeout=timeout,
        )
    except subprocess.TimeoutExpired as expired:
        raise SystemExit("%s/%s timed out after %ds" % (key, role, timeout)) from expired
    after_root = snapshot(root)
    after_work = snapshot(work)
    pairs = [
        (os.path.realpath(str(root)), "<sandbox>"),
        (str(root), "<sandbox>"),
        (str(cell), "<case-dir>"),
        (str(scratch), "<scratch>"),
    ]
    if not str(binary).startswith(("/bin/", "/usr/bin/", "/usr/sbin/", "/sbin/")):
        pairs.extend([(str(binary), placeholder), (str(binary.resolve()), placeholder)])
    sanitizer = Sanitizer(pairs)
    canonical_profile = SANDBOX_PROFILE.replace("{root}", "<sandbox>")
    record = {
        "case": key,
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
        "confinement": {
            "kind": "macos-sandbox-exec",
            "profile_sha256": sha256_bytes(canonical_profile.encode("utf-8")),
            "write_roots": ["<sandbox>"],
            "network": "denied",
            "stdin": "devnull",
            "timeout_seconds": timeout,
            "path_mode": path_mode,
        },
        "exit": proc.returncode,
        "stdout": stream_record(proc.stdout, sanitizer, key + "/" + role + "/stdout"),
        "stderr": stream_record(proc.stderr, sanitizer, key + "/" + role + "/stderr"),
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
    if tripwire_log is not None:
        invocations = []
        if tripwire_log.exists():
            invocations = tripwire_log.read_text(encoding="utf-8").splitlines()
        record["tripwire_log"] = [sanitizer.text(line) for line in invocations]
    record["raw"] = (proc.stdout, proc.stderr)
    return record


def expected_record(expected):
    return {
        "exit": expected["exit"],
        "stdout": {
            "bytes": len(expected["stdout"]),
            "sha256": sha256_bytes(expected["stdout"]),
            "text": expected["stdout"].decode("utf-8"),
        },
        "stderr": {
            "bytes": len(expected["stderr"]),
            "sha256": sha256_bytes(expected["stderr"]),
            "text": expected["stderr"].decode("utf-8"),
        },
    }


def matches_expected(record, expected):
    return (
        record["exit"] == expected["exit"]
        and record["stdout"]["bytes"] == len(expected["stdout"])
        and record["stdout"]["sha256"] == sha256_bytes(expected["stdout"])
        and record["stderr"]["bytes"] == len(expected["stderr"])
        and record["stderr"]["sha256"] == sha256_bytes(expected["stderr"])
    )


def compare_runs(candidate, reference, expected, expected_text):
    stdout_equal = candidate["stdout"]["sha256"] == reference["stdout"]["sha256"] and \
        candidate["stdout"]["bytes"] == reference["stdout"]["bytes"]
    stderr_equal = candidate["stderr"]["sha256"] == reference["stderr"]["sha256"] and \
        candidate["stderr"]["bytes"] == reference["stderr"]["bytes"]
    work_changes = {
        "candidate": candidate["fs"]["work"]["changes"],
        "reference": reference["fs"]["work"]["changes"],
    }
    result = {
        "exit_equal": candidate["exit"] == reference["exit"],
        "stdout_equal": stdout_equal,
        "stderr_equal": stderr_equal,
        "work_fs_effects_equal": work_changes["candidate"] == work_changes["reference"],
        "work_fs_zero_candidate": not work_changes["candidate"],
        "work_fs_zero_reference": not work_changes["reference"],
        "candidate_matches_expected": matches_expected(candidate, expected),
        "reference_matches_expected": matches_expected(reference, expected),
        "expected": expected_text,
    }
    return result


def store_case_outputs(out_dir, record):
    return record


def host_cc():
    try:
        proc = subprocess.run(["cc", "--version"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, timeout=10)
    except (OSError, subprocess.SubprocessError):
        return "unavailable"
    lines = proc.stdout.splitlines()
    return lines[0].strip() if proc.returncode == 0 and lines else "unavailable"


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--candidate-xsh", type=Path, required=True)
    parser.add_argument("--candidate-xsht", type=Path, required=True)
    parser.add_argument("--reference-xsh", type=Path, required=True)
    parser.add_argument("--fixtures", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--summary", type=Path, required=True)
    parser.add_argument("--controls-out", type=Path, required=True)
    parser.add_argument("--controls-evidence", type=Path, required=True)
    parser.add_argument("--scratch", type=Path, required=True)
    args = parser.parse_args()
    for name in ("candidate_xsh", "candidate_xsht", "reference_xsh", "fixtures", "out", "summary",
                 "controls_out", "controls_evidence", "scratch"):
        setattr(args, name, getattr(args, name).resolve())

    if sys.platform != "darwin" or platform.machine() != "arm64":
        raise SystemExit("D10 qualification is scoped to macOS arm64 only")
    candidate_xsh = file_info(args.candidate_xsh, "<candidate-xsh>", CANDIDATE_XSH_SHA256, CANDIDATE_XSH_BYTES)
    candidate_xsht = file_info(args.candidate_xsht, "<candidate-xsht>", CANDIDATE_XSHT_SHA256, CANDIDATE_XSHT_BYTES)
    reference_xsh = file_info(args.reference_xsh, "<reference-xsh>", REFERENCE_XSH_SHA256, REFERENCE_XSH_BYTES)
    fixture_info = {}
    for name, expected in sorted(FIXTURES.items()):
        path = args.fixtures / name
        actual = sha256_file(path)
        size = os.path.getsize(path)
        if actual != expected["sha256"] or size != expected["bytes"]:
            raise SystemExit("fixture %s does not match the pinned digest" % name)
        fixture_info[name] = {"bytes": size, "sha256": actual}

    if args.scratch.exists():
        shutil.rmtree(args.scratch)
    args.scratch.mkdir(parents=True)
    out_dir = args.out
    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True)
    args.controls_evidence.mkdir(parents=True, exist_ok=True)

    summary = {
        "schema": "transfusion.d10.qualification/v1",
        "ticket": "TRF-30-v0.0.22-replay",
        "scope": "macOS arm64 (aarch64-apple-darwin) only; Linux and musl unrun and unqualified",
        "host": {
            "system": platform.system(),
            "machine": platform.machine(),
            "release": platform.release(),
            "macos": platform.mac_ver()[0],
            "cc": host_cc(),
        },
        "binaries": {
            "candidate_xsh": candidate_xsh,
            "candidate_xsht": candidate_xsht,
            "reference_xsh": reference_xsh,
        },
        "fixtures": fixture_info,
        "cases": {},
    }

    comparison_failures = []
    for case_name, case in CASES.items():
        case_results = {}
        streams = {}
        for role, binary, placeholder in (
            ("candidate", args.candidate_xsh, "<candidate-xsh>"),
            ("reference", args.reference_xsh, "<reference-xsh>"),
        ):
            record = sandbox_run(
                args.scratch, case_name, role, binary, placeholder, case["argv"], case["env"], args.fixtures,
            )
            raw_stdout, raw_stderr = record.pop("raw")
            for label, raw in (("stdout", raw_stdout), ("stderr", raw_stderr)):
                for fragment in FORBIDDEN_BYTES:
                    if fragment in raw:
                        raise SystemExit("%s/%s %s raw bytes contain %r" % (case_name, role, label, fragment))
            cell_dir = out_dir / case_name / role
            cell_dir.mkdir(parents=True, exist_ok=True)
            (cell_dir / "stdout.bin").write_bytes(raw_stdout)
            (cell_dir / "stderr.bin").write_bytes(raw_stderr)
            (cell_dir / "run.json").write_text(json.dumps(record, indent=2, sort_keys=True) + "\n", encoding="utf-8")
            case_results[role] = record
            streams[role] = cell_dir
        cmp_results = {}
        for stream in ("stdout", "stderr"):
            compare = subprocess.run(
                ["/usr/bin/cmp", "-s", str(streams["candidate"] / (stream + ".bin")),
                 str(streams["reference"] / (stream + ".bin"))],
            )
            cmp_results[stream + "_cmp_exit"] = compare.returncode
        comparison = compare_runs(case_results["candidate"], case_results["reference"],
                                  case["expected"], expected_record(case["expected"]))
        comparison.update(cmp_results)
        comparison["pass"] = (
            comparison["exit_equal"]
            and comparison["stdout_equal"]
            and comparison["stderr_equal"]
            and comparison["stdout_cmp_exit"] == 0
            and comparison["stderr_cmp_exit"] == 0
            and comparison["work_fs_effects_equal"]
            and comparison["work_fs_zero_candidate"]
            and comparison["work_fs_zero_reference"]
            and comparison["candidate_matches_expected"]
            and comparison["reference_matches_expected"]
        )
        comparison["sandbox_effects"] = {
            "candidate_changes": len(case_results["candidate"]["fs"]["sandbox"]["changes"]),
            "reference_changes": len(case_results["reference"]["fs"]["sandbox"]["changes"]),
            "note": "outside the operation cwd; the reference Rust xsh prepares a script cache under $HOME/Library/Caches/xsh/prepared, the candidate writes nothing",
        }
        if case["required"] and not comparison["pass"]:
            comparison_failures.append(case_name)
        summary["cases"][case_name] = {
            "required": case["required"],
            "argv": case["argv"],
            "env": case["env"],
            "expected": expected_record(case["expected"]),
            "candidate": case_results["candidate"],
            "reference": case_results["reference"],
            "comparison": comparison,
        }

    controls = {}

    def control_record(run):
        raw_out, raw_err = run.pop("raw")
        return {
            "exit": run["exit"],
            "argv": run["argv"],
            "stdout": run["stdout"],
            "stderr": run["stderr"],
            "cwd": run["cwd"],
            "env": run["env"],
            "fs_work_changes": run["fs"]["work"]["changes"],
        }, raw_out, raw_err

    def fixture_bytes():
        return {name: (args.fixtures / name).read_bytes() for name in FIXTURES}

    mutation = {}
    fixture_table = (args.fixtures / "example-table.txt").read_bytes()
    lines = fixture_table.split(b"\n")
    changed_index = None
    mutated_lines = []
    for line in lines:
        if line.startswith(b"TODO.md") and line.endswith(b"-"):
            changed_index = len(mutated_lines)
            mutated_lines.append(line[:-1] + b"*")
        else:
            mutated_lines.append(line)
    if changed_index is None:
        raise SystemExit("mutation target rule not found in example-table.txt")
    mutated_table = b"\n".join(mutated_lines)
    mutations = [i for i, (old, new) in enumerate(zip(fixture_table, mutated_table)) if old != new]
    if len(mutations) != 1 or len(fixture_table) != len(mutated_table):
        raise SystemExit("mutation must change exactly one fixture byte")
    mutation = {
        "file": "example-table.txt",
        "byte_offset": mutations[0],
        "before_byte": "0x%02x" % fixture_table[mutations[0]],
        "after_byte": "0x%02x" % mutated_table[mutations[0]],
        "before_line1": changed_index + 1,
        "rule": "TODO.md - -> TODO.md *",
        "baseline_sha256": FIXTURES["example-table.txt"]["sha256"],
        "mutated_sha256": sha256_bytes(mutated_table),
        "mutated_bytes": len(mutated_table),
    }
    mutated_fixtures = fixture_bytes()
    mutated_fixtures["example-table.txt"] = mutated_table
    evidence_mutated = args.controls_evidence / "mutated_table"
    evidence_mutated.mkdir(parents=True, exist_ok=True)
    (evidence_mutated / "mutated-example-table.txt").write_bytes(mutated_table)
    mutated_runs = {}
    for role, binary, placeholder in (
        ("candidate", args.candidate_xsh, "<candidate-xsh>"),
        ("reference", args.reference_xsh, "<reference-xsh>"),
    ):
        run = sandbox_run(
            args.scratch, "control-mutated-table", role, binary, placeholder,
            CASES["paths"]["argv"], {}, args.fixtures, fixture_bytes=mutated_fixtures,
        )
        record, _, _ = control_record(run)
        (evidence_mutated / (role + ".stdout.txt")).write_text(record["stdout"]["text"], encoding="utf-8")
        (evidence_mutated / (role + ".stderr.txt")).write_text(record["stderr"]["text"], encoding="utf-8")
        record["stdout_baseline_changed"] = record["stdout"]["sha256"] != sha256_bytes(PATHS_EXPECTED_OUT)
        record["matches_mutated_expected"] = (
            record["exit"] == 0
            and record["stdout"]["sha256"] == sha256_bytes(MUTATED_TABLE_OUT)
            and record["stdout"]["bytes"] == len(MUTATED_TABLE_OUT)
            and record["stderr"]["bytes"] == 0
        )
        record["work_fs_unchanged"] = not record["fs_work_changes"]
        mutated_runs[role] = record
    controls["mutated_table_byte"] = {
        "mutation": mutation,
        "expected_changed_output": expected_record({"exit": 0, "stdout": MUTATED_TABLE_OUT, "stderr": b""}),
        "baseline_output": expected_record({"exit": 0, "stdout": PATHS_EXPECTED_OUT, "stderr": b""}),
        "candidate": mutated_runs["candidate"],
        "reference": mutated_runs["reference"],
        "candidate_reference_equal": (
            mutated_runs["candidate"]["exit"] == mutated_runs["reference"]["exit"]
            and mutated_runs["candidate"]["stdout"]["sha256"] == mutated_runs["reference"]["stdout"]["sha256"]
            and mutated_runs["candidate"]["stderr"]["sha256"] == mutated_runs["reference"]["stderr"]["sha256"]
        ),
        "red": (
            mutated_runs["candidate"]["stdout_baseline_changed"]
            and mutated_runs["reference"]["stdout_baseline_changed"]
            and mutated_runs["candidate"]["matches_mutated_expected"]
            and mutated_runs["reference"]["matches_mutated_expected"]
            and mutated_runs["candidate"]["work_fs_unchanged"]
            and mutated_runs["reference"]["work_fs_unchanged"]
            and mutated_runs["candidate"]["exit"] == mutated_runs["reference"]["exit"]
            and mutated_runs["candidate"]["stdout"]["sha256"] == mutated_runs["reference"]["stdout"]["sha256"]
            and mutated_runs["candidate"]["stderr"]["sha256"] == mutated_runs["reference"]["stderr"]["sha256"]
        ),
    }

    argv_controls = {}
    for name, argv, kind in ARGV_CONTROLS:
        roles = {}
        evidence_dir = args.controls_evidence / ("argv_" + name)
        evidence_dir.mkdir(parents=True, exist_ok=True)
        for role, binary, placeholder in (
            ("candidate", args.candidate_xsh, "<candidate-xsh>"),
            ("reference", args.reference_xsh, "<reference-xsh>"),
        ):
            run = sandbox_run(
                args.scratch, "control-argv-" + name, role, binary, placeholder, argv, {}, args.fixtures,
            )
            record, _, _ = control_record(run)
            (evidence_dir / (role + ".stdout.txt")).write_text(record["stdout"]["text"], encoding="utf-8")
            (evidence_dir / (role + ".stderr.txt")).write_text(record["stderr"]["text"], encoding="utf-8")
            if kind == "red":
                record["fails_closed"] = (
                    record["exit"] != 0
                    and record["stdout"]["bytes"] == 0
                    and record["stderr"]["bytes"] > 0
                )
            else:
                record["matches_expected"] = (
                    record["exit"] == 0
                    and record["stdout"]["sha256"] == sha256_bytes(PATHS_EXPECTED_OUT)
                    and record["stderr"]["bytes"] == 0
                )
            record["work_fs_unchanged"] = not record["fs_work_changes"]
            roles[role] = record
        equal = {
            "exit_equal": roles["candidate"]["exit"] == roles["reference"]["exit"],
            "stdout_equal": roles["candidate"]["stdout"]["sha256"] == roles["reference"]["stdout"]["sha256"],
            "stderr_equal": roles["candidate"]["stderr"]["sha256"] == roles["reference"]["stderr"]["sha256"],
        }
        if kind == "red":
            red = (
                roles["candidate"]["fails_closed"]
                and roles["reference"]["fails_closed"]
                and roles["candidate"]["work_fs_unchanged"]
                and roles["reference"]["work_fs_unchanged"]
            )
        else:
            red = (
                roles["candidate"]["matches_expected"]
                and roles["reference"]["matches_expected"]
                and all(equal.values())
                and roles["candidate"]["work_fs_unchanged"]
                and roles["reference"]["work_fs_unchanged"]
            )
        argv_controls[name] = {
            "kind": kind,
            "candidate": roles["candidate"],
            "reference": roles["reference"],
            "comparison": equal,
            "red": red,
        }
    controls["argv_misrouted"] = argv_controls

    sentinel_script = (
        "for n in " + " ".join(SENTINEL_NAMES) + "; do\n"
        '  if command -v "$n" >/dev/null 2>&1; then printf "present %s\\n" "$n"; '
        'else printf "absent %s\\n" "$n"; fi\n'
        "done\n"
        "xsh ci_filter.xsh -- paths example-table.txt TODO.md\n"
        'printf "bare_xsh_exit=%s\\n" "$?"\n'
    )
    sentinel_run = sandbox_run(
        args.scratch, "control-sentinel-path", "probe", Path("/bin/sh"), "<bin-sh>",
        ["-c", sentinel_script], {}, args.fixtures,
    )
    sentinel_record, _, _ = control_record(sentinel_run)
    sentinel_evidence = args.controls_evidence / "sentinel_path"
    sentinel_evidence.mkdir(parents=True, exist_ok=True)
    (sentinel_evidence / "probe.stdout.txt").write_text(sentinel_record["stdout"]["text"], encoding="utf-8")
    (sentinel_evidence / "probe.stderr.txt").write_text(sentinel_record["stderr"]["text"], encoding="utf-8")
    sentinel_out = sentinel_record["stdout"]["text"]
    controls["sentinel_path_probe"] = {
        "path_contents": [],
        "names": SENTINEL_NAMES,
        "probe": sentinel_record,
        "all_interpreters_absent": all(("absent " + name) in sentinel_out for name in SENTINEL_NAMES),
        "bare_xsh_refused": "bare_xsh_exit=127" in sentinel_out and "command not found" in sentinel_record["stderr"]["text"],
        "red": all(("absent " + name) in sentinel_out for name in SENTINEL_NAMES)
        and "bare_xsh_exit=127" in sentinel_out
        and "command not found" in sentinel_record["stderr"]["text"],
    }

    tripwire_run = sandbox_run(
        args.scratch, "control-tripwire-path", "candidate", args.candidate_xsh, "<candidate-xsh>",
        CASES["paths"]["argv"], {}, args.fixtures, path_mode="tripwires",
    )
    tripwire_record, _, _ = control_record(tripwire_run)
    tripwire_record["argv_record"] = tripwire_run["argv"]
    tripwire_record["tripwire_log"] = tripwire_run.get("tripwire_log", [])
    tripwire_evidence = args.controls_evidence / "tripwire_path"
    tripwire_evidence.mkdir(parents=True, exist_ok=True)
    (tripwire_evidence / "candidate.stdout.txt").write_text(tripwire_record["stdout"]["text"], encoding="utf-8")
    (tripwire_evidence / "candidate.stderr.txt").write_text(tripwire_record["stderr"]["text"], encoding="utf-8")
    tripwire_record["matches_baseline"] = (
        tripwire_record["exit"] == 0
        and tripwire_record["stdout"]["sha256"] == sha256_bytes(PATHS_EXPECTED_OUT)
        and tripwire_record["stderr"]["bytes"] == 0
    )
    tripwire_record["work_fs_unchanged"] = not tripwire_record["fs_work_changes"]
    controls["tripwire_path_probe"] = {
        "path_wires": TRIPWIRE_NAMES,
        "candidate": tripwire_record,
        "red": tripwire_record["matches_baseline"]
        and not tripwire_record["tripwire_log"]
        and tripwire_record["work_fs_unchanged"],
    }

    denied_path = args.scratch / "denied-write-probe.txt"
    write_probe = sandbox_run(
        args.scratch, "control-sandbox-write-denied", "probe", Path("/bin/sh"), "<bin-sh>",
        ["-c", 'printf probe > "$1"', "sh", str(denied_path)], {}, args.fixtures,
    )
    write_record, _, _ = control_record(write_probe)
    write_record["denied_path_created"] = denied_path.exists()
    write_probe_evidence = args.controls_evidence / "sandbox_write_denied"
    write_probe_evidence.mkdir(parents=True, exist_ok=True)
    (write_probe_evidence / "probe.stderr.txt").write_text(write_record["stderr"]["text"], encoding="utf-8")

    python = Path(sys.executable)
    net_script = (
        "import socket\n"
        "try:\n"
        "    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)\n"
        "    s.settimeout(2)\n"
        "    s.connect(('1.1.1.1', 53))\n"
        "except OSError as error:\n"
        "    print('network-denied', error.errno)\n"
        "    raise SystemExit(0)\n"
        "print('connected')\n"
    )
    net_probe = sandbox_run(
        args.scratch, "control-sandbox-network-denied", "probe", python, "<python3>",
        ["-c", net_script], {}, args.fixtures,
    )
    net_record, _, _ = control_record(net_probe)
    net_probe_evidence = args.controls_evidence / "sandbox_network_denied"
    net_probe_evidence.mkdir(parents=True, exist_ok=True)
    (net_probe_evidence / "probe.stdout.txt").write_text(net_record["stdout"]["text"], encoding="utf-8")
    (net_probe_evidence / "probe.stderr.txt").write_text(net_record["stderr"]["text"], encoding="utf-8")

    controls["sandbox_denial_probe"] = {
        "write_outside_cell": {
            "probe": write_record,
            "denied_path_created": write_record["denied_path_created"],
            "denied_message": "Operation not permitted" in write_record["stderr"]["text"],
            "red": write_record["exit"] != 0
            and not write_record["denied_path_created"]
            and "Operation not permitted" in write_record["stderr"]["text"],
        },
        "network_outbound": {
            "probe": net_record,
            "denied_output": "network-denied 1" in net_record["stdout"]["text"],
            "not_connected": "connected" not in net_record["stdout"]["text"].splitlines(),
            "red": "network-denied 1" in net_record["stdout"]["text"]
            and "connected" not in net_record["stdout"]["text"].splitlines(),
        },
    }
    controls["sandbox_denial_probe"]["red"] = (
        controls["sandbox_denial_probe"]["write_outside_cell"]["red"]
        and controls["sandbox_denial_probe"]["network_outbound"]["red"]
    )

    controls["all_controls_red_as_required"] = (
        controls["mutated_table_byte"]["red"]
        and all(entry["red"] for entry in controls["argv_misrouted"].values())
        and controls["sentinel_path_probe"]["red"]
        and controls["tripwire_path_probe"]["red"]
        and controls["sandbox_denial_probe"]["red"]
    )

    required_cases = [name for name, case in CASES.items() if case["required"]]
    summary["verdict"] = {
        "required_cases": required_cases,
        "required_cases_pass": all(
            summary["cases"][name]["comparison"]["pass"] for name in required_cases
        ),
        "supplementary_cases": [name for name, case in CASES.items() if not case["required"]],
        "supplementary_cases_pass": all(
            summary["cases"][name]["comparison"]["pass"] for name in CASES if not CASES[name]["required"]
        ),
        "failed_cases": comparison_failures,
        "controls_red_as_required": controls["all_controls_red_as_required"],
        "qualification_pass": (
            not comparison_failures
            and all(summary["cases"][name]["comparison"]["pass"] for name in CASES)
            and controls["all_controls_red_as_required"]
        ),
    }

    args.summary.write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    args.controls_out.write_text(json.dumps({
        "schema": "transfusion.d10.negative-controls/v1",
        "ticket": "TRF-30-v0.0.22-replay",
        "scope": "macOS arm64 only",
        "controls": controls,
        "all_controls_red_as_required": controls["all_controls_red_as_required"],
    }, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    print(json.dumps(summary["verdict"], indent=2, sort_keys=True))
    return 0 if summary["verdict"]["qualification_pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
