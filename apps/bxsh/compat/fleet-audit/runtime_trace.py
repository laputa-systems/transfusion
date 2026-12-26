#!/usr/bin/env python3
"""Trace fleet workloads with the pinned Rust XSH reference and aggregate API counts.

Workloads:
  - the five unchanged Repomod workloads (argv/stdin/cwd/env shapes from
    receipts/repomod-exec/run_cases.py) against the pinned D10 Stuff/Buildlib
    exports;
  - the D10 Buildlib ci_filter paths and aggregate workloads against the
    committed Buildlib fixtures;
  - optional extra buildlib/usr workloads supplied by a JSON file.

Every workload runs in a disposable macOS sandbox cell with the pinned
reference `xsht trace --raw --trace-format jsonl --trace-file ...` as the
launcher. Raw traces stay in the disposable scratch directory; only aggregate
counters and sanitized workload metadata are written to results/.
"""

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
TITLES = json.dumps(
    {
        "rows": {
            "acme/demo": [
                {
                    "number": i,
                    "title": "messy title" if i % 2 else "fix: handle empty input",
                    "url": "url",
                    "draft": False,
                }
                for i in range(1, 65)
            ]
        },
        "errors": {},
    }
).encode()
WORKFLOW_REQUEST = json.dumps(
    {
        "operation": "files",
        "checkout": "<buildlib>",
        "repository": "laputa-systems/buildlib",
        "fork": False,
        "changed": [],
    }
).encode()
AGGREGATE_FAILURE_NEEDS = '{"ci-filter":{"result":"failure"}}'
AGGREGATE_SUCCESS_NEEDS = '{"ci-filter":{"result":"success"}}'
PATHS_EXPECTED_OUT = b'code=false\ngroups={"code":false}\n'
AGGREGATE_FAILURE_ERR = b"not ok: ci-filter failure\n"
STUFF_D10 = "3bc0b34cddd332c4b0ceaaaa334e0fff2b743068"
BUILDLIB_D10 = "57aabfcf3b933e810193cf271f84a95f17e5ae0f"
STUFF_TAR_SHA = "0edcfdf576c2a78d36c29b2c5449997f54ae106b65ba2ccb2a41d7b1b59d50a5"
BUILDLIB_TAR_SHA = "3318e3f8bbfff0dc153d3b7c443db5d6f0b7eda9058569150d1a91214f6b622e"
HOME_RE = re.compile(r"/(?:private/)?(?:Users|home)/[^/\s'\"]+(?:/[^\s'\"]*)?")
TEMP_RE = re.compile(r"/(?:private/)?(?:var/folders|tmp)/[^\s'\"]+")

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


def sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


def sanitize(text, replacements):
    for needle, token in sorted(replacements, key=lambda item: -len(item[0])):
        if needle:
            text = text.replace(needle, token)
    text = HOME_RE.sub("<HOME>", text)
    text = TEMP_RE.sub("<TMP>", text)
    return text


def module_path_env(tree):
    cfg = Path(tree) / "xsht-config.ini"
    roots = []
    if cfg.is_file():
        in_mp = False
        for raw in cfg.read_text(encoding="utf-8", errors="replace").splitlines():
            trimmed = raw.strip()
            indented = raw[:1] in (" ", "\t")
            if not trimmed or trimmed.startswith("#"):
                continue
            if in_mp and indented:
                if not trimmed.startswith("["):
                    roots.append(str((cfg.parent / trimmed).resolve()))
                continue
            in_mp = False
            if trimmed.startswith("module_path"):
                if "=" in trimmed:
                    value = trimmed.split("=", 1)[1].strip()
                    if value:
                        roots.append(str((cfg.parent / value).resolve()))
                    in_mp = True
    return os.pathsep.join(roots)


def stage_archive(repo, revision, destination, tar_sha_expected):
    if destination.exists():
        shutil.rmtree(destination)
    destination.mkdir(parents=True)
    archive_path = destination.parent / (destination.name + ".tar")
    with open(archive_path, "wb") as handle:
        subprocess.run(
            ["git", "-C", str(repo), "archive", "--format=tar", revision],
            stdout=handle,
            check=True,
        )
    tar_sha = sha256_bytes(archive_path.read_bytes())
    if tar_sha_expected and tar_sha != tar_sha_expected:
        raise SystemExit(
            "archive sha256 %s differs from D10 recorded %s for %s"
            % (tar_sha, tar_sha_expected, revision)
        )
    with tarfile.open(archive_path) as archive:
        archive.extractall(destination)
    archive_path.unlink()
    return tar_sha


def run_traced(scratch, name, ref_xsht, cwd_source, script_rel, script_args, stdin_bytes, extra_env, timeout=180):
    cell = scratch / "cells" / name
    if cell.exists():
        shutil.rmtree(cell)
    root = cell / "root"
    work = root / "work"
    home = root / "home"
    tmp = root / "tmp"
    for directory in (work, home, tmp):
        directory.mkdir(parents=True, exist_ok=True)
    if cwd_source is not None:
        for item in cwd_source.iterdir():
            target = work / item.name
            if item.is_dir():
                shutil.copytree(item, target)
            else:
                shutil.copy2(item, target)
    script_path = work / script_rel if script_rel else None
    trace_path = tmp / "trace.jsonl"
    profile_path = cell / "sandbox.sb"
    profile_path.write_text(SANDBOX_PROFILE.replace("{root}", os.path.realpath(str(root))), encoding="utf-8")
    env = {
        "PATH": "/usr/local/bin:/usr/bin:/bin",
        "HOME": str(home),
        "TMPDIR": str(tmp),
        "LC_ALL": "C.UTF-8",
    }
    env.update(extra_env)
    command = [
        "/usr/bin/sandbox-exec",
        "-f",
        str(profile_path),
        str(ref_xsht),
        "trace",
        "--raw",
        "--trace-format",
        "jsonl",
        "--trace-file",
        str(trace_path),
    ]
    if script_rel is not None:
        command.append(str(script_path))
    command.extend(script_args)
    try:
        proc = subprocess.run(
            command,
            cwd=str(work),
            env=env,
            input=stdin_bytes,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            start_new_session=True,
            timeout=timeout,
        )
    except subprocess.TimeoutExpired:
        return {"workload": name, "exit": None, "timeout": True, "events": [], "stdout": b"", "stderr": b""}
    events = []
    if trace_path.exists():
        with open(trace_path, encoding="utf-8") as handle:
            for line in handle:
                if not line.strip():
                    continue
                try:
                    row = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if isinstance(row, dict) and "kind" in row:
                    events.append(row)
    return {
        "workload": name,
        "exit": proc.returncode,
        "timeout": False,
        "stdout": proc.stdout,
        "stderr": proc.stderr,
        "events": events,
    }


def aggregate_events(events):
    counts = {}
    kinds = {}
    for event in events:
        kind = event.get("kind", "")
        kinds[kind] = kinds.get(kind, 0) + 1
        api_id = event.get("api_id")
        if not api_id:
            continue
        if not kind.endswith(".call"):
            continue
        counts[api_id] = counts.get(api_id, 0) + 1
    return counts, kinds


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--ref-xsht", type=Path, required=True)
    parser.add_argument("--stuff-repo", type=Path, required=True)
    parser.add_argument("--buildlib-repo", type=Path, required=True)
    parser.add_argument("--fixtures", type=Path, default=HERE.parents[3] / "receipts" / "D10" / "fixtures")
    parser.add_argument("--scratch", type=Path, required=True)
    parser.add_argument("--out", type=Path, default=HERE / "results")
    parser.add_argument("--extra", type=Path, help="JSON file listing extra buildlib/usr workloads")
    parser.add_argument("--usr-repo", type=Path, help="usr checkout for extra usr workloads")
    args = parser.parse_args()
    scratch = args.scratch.resolve()
    out_dir = args.out.resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    sources = scratch / "sources"
    sources.mkdir(parents=True, exist_ok=True)
    ref_xsht = args.ref_xsht.resolve()
    stuff = sources / "stuff-d10"
    buildlib = sources / "buildlib-d10"
    stuff_tar_sha = stage_archive(args.stuff_repo, STUFF_D10, stuff, STUFF_TAR_SHA)
    buildlib_tar_sha = stage_archive(args.buildlib_repo, BUILDLIB_D10, buildlib, BUILDLIB_TAR_SHA)
    usr_head = None
    usr_revision = None
    usr_tar_sha = None
    if args.usr_repo:
        usr_revision = subprocess.check_output(["git", "-C", str(args.usr_repo), "rev-parse", "HEAD"], text=True).strip()
        usr_head = sources / "usr-head"
        usr_tar_sha = stage_archive(args.usr_repo, usr_revision, usr_head, None)
    cli = stuff / "xsh" / "repomod" / "cli.xsh"
    request = WORKFLOW_REQUEST.replace(b"<buildlib>", str(buildlib).encode())
    repomod_cases = {
        "repomod-workflows": {"args": ["rule", "workflows"], "stdin": request, "expected_exit": 0},
        "repomod-languages": {
            "args": ["rule", "check", "--rule", "language-tags", "--repository", "laputa-systems/buildlib", "--checkout", str(buildlib), "--tag", "python"],
            "stdin": b"",
            "expected_exit": 0,
        },
        "repomod-substitute": {"args": ["tools", "substitute", "ninja", "--json"], "stdin": b"", "expected_exit": 0},
        "repomod-missing": {"args": ["tools", "substitute", "no-such-fleet-tool", "--json"], "stdin": b"", "expected_exit": 1},
        "repomod-titles": {"args": ["rule", "titles"], "stdin": TITLES, "expected_exit": 0},
    }
    results = []
    api_total = {}
    api_workloads = {}
    replacements = [(str(scratch), "<SCRATCH>"), (str(stuff), "<stuff>"), (str(buildlib), "<buildlib>")]

    def record(name, outcome, argv_sanitized, expected_exit=None, stdout_check=None, stderr_check=None, source=None):
        counts, kinds = aggregate_events(outcome.get("events", []))
        for api_id, count in counts.items():
            api_total[api_id] = api_total.get(api_id, 0) + count
            api_workloads.setdefault(api_id, set()).add(name)
        entry = {
            "workload": name,
            "argv": [sanitize(str(item), replacements) for item in argv_sanitized],
            "source": source,
            "exit": outcome.get("exit"),
            "expected_exit": expected_exit,
            "exit_matches": expected_exit is not None and outcome.get("exit") == expected_exit,
            "timeout": outcome.get("timeout", False),
            "stdout_bytes": len(outcome.get("stdout", b"")),
            "stdout_sha256": sha256_bytes(outcome.get("stdout", b"")),
            "stderr_bytes": len(outcome.get("stderr", b"")),
            "stderr_sha256": sha256_bytes(outcome.get("stderr", b"")),
            "stdout_match": stdout_check if stdout_check is not None else None,
            "stderr_match": stderr_check if stderr_check is not None else None,
            "events": len(outcome.get("events", [])),
            "call_events": sum(counts.values()),
            "unique_apis": len(counts),
            "event_kinds": kinds,
            "stderr_excerpt": sanitize(outcome.get("stderr", b"").decode("utf-8", "replace"), replacements)[:400],
        }
        results.append(entry)
        print(
            "traced %-22s exit=%s events=%d calls=%d apis=%d"
            % (name, entry["exit"], entry["events"], entry["call_events"], entry["unique_apis"])
        )

    for name, case in repomod_cases.items():
        outcome = run_traced(
            scratch,
            name,
            ref_xsht,
            None,
            None,
            [str(cli), *case["args"]],
            case["stdin"],
            {
                "REPOMOD_CATALOG": str(stuff / "fleet" / "catalog.toml"),
                "XSH_MODULE_PATH": module_path_env(stuff),
            },
        )
        expected_stdout = None
        reference_dir = HERE.parents[3] / "receipts" / "D10" / "repomod-rerun" / name.replace("repomod-", "") / "reference"
        stdout_match = None
        stderr_match = None
        if reference_dir.is_dir():
            ref_out = (reference_dir / "stdout.bin").read_bytes()
            ref_err = (reference_dir / "stderr.bin").read_bytes()
            stdout_match = outcome.get("stdout") == ref_out
            stderr_match = outcome.get("stderr") == ref_err
        record(
            name,
            outcome,
            [("<stuff>/xsh/repomod/cli.xsh"), *case["args"]],
            case["expected_exit"],
            stdout_match,
            stderr_match,
            "receipts/repomod-exec/run_cases.py shape",
        )

    fixtures_cell = scratch / "fixtures" / "ci_filter"
    if fixtures_cell.exists():
        shutil.rmtree(fixtures_cell)
    fixtures_cell.mkdir(parents=True)
    for name in ("ci_filter.xsh", "example-table.txt", "TODO.md"):
        shutil.copy2(args.fixtures / name, fixtures_cell / name)
    ci_cases = {
        "d10-ci-filter-paths": {
            "args": ["--", "paths", "example-table.txt", "TODO.md"],
            "env": {},
            "expected_exit": 0,
            "stdout": PATHS_EXPECTED_OUT,
            "stderr": b"",
        },
        "d10-ci-filter-aggregate-success": {
            "args": ["--", "aggregate"],
            "env": {"CI_NEEDS": AGGREGATE_SUCCESS_NEEDS},
            "expected_exit": 0,
            "stdout": b"",
            "stderr": b"",
        },
        "d10-ci-filter-aggregate-failure": {
            "args": ["--", "aggregate"],
            "env": {"CI_NEEDS": AGGREGATE_FAILURE_NEEDS},
            "expected_exit": 1,
            "stdout": b"",
            "stderr": AGGREGATE_FAILURE_ERR,
        },
    }
    for name, case in ci_cases.items():
        outcome = run_traced(
            scratch,
            name,
            ref_xsht,
            fixtures_cell,
            "ci_filter.xsh",
            case["args"],
            b"",
            case["env"],
        )
        record(
            name,
            outcome,
            ["ci_filter.xsh", *case["args"]],
            case["expected_exit"],
            outcome.get("stdout") == case["stdout"],
            outcome.get("stderr") == case["stderr"],
            "receipts/D10/fixtures (Buildlib d144c814/57aabfcf)",
        )

    if args.extra:
        extra_cases = json.loads(Path(args.extra).read_text(encoding="utf-8"))
        trees = {"buildlib-d10": buildlib, "stuff-d10": stuff}
        if usr_head is not None:
            trees["usr-head"] = usr_head
        for case in extra_cases:
            tree = trees.get(case.get("tree"))
            if tree is None:
                raise SystemExit("unknown extra workload tree %r" % case.get("tree"))
            script_path = tree / case["script"]
            if case.get("module_path"):
                roots = [str((tree / item).resolve()) for item in case["module_path"]]
                module_path = os.pathsep.join(roots)
            else:
                module_path = module_path_env(tree)
            extra_env = {"XSH_MODULE_PATH": module_path}
            extra_env.update(case.get("env", {}))
            outcome = run_traced(
                scratch,
                case["workload"],
                ref_xsht,
                None,
                None,
                [str(script_path), *case.get("args", [])],
                case.get("stdin", "").encode(),
                extra_env,
                timeout=case.get("timeout", 180),
            )
            record(
                case["workload"],
                outcome,
                ["<%s>/%s" % (case.get("tree"), case["script"]), *case.get("args", [])],
                case.get("expected_exit"),
                None,
                None,
                case.get("source", "extra workload"),
            )

    results.sort(key=lambda item: item["workload"])
    (out_dir / "runtime-workloads.json").write_text(
        json.dumps(
            {
                "schema": "bxsh-fleet-surface/runtime/v1",
                "reference": {
                    "xsht_sha256": sha256_bytes(ref_xsht.read_bytes()),
                    "xsht_bytes": ref_xsht.stat().st_size,
                },
                "pins": {
                    "stuff_d10": STUFF_D10,
                    "stuff_tar_sha256": stuff_tar_sha,
                    "buildlib_d10": BUILDLIB_D10,
                    "buildlib_tar_sha256": buildlib_tar_sha,
                    "usr_head": usr_revision,
                    "usr_tar_sha256": usr_tar_sha,
                },
                "workloads": results,
                "not_traced": [
                    "full Buildlib CI suites (network/gh lookups and multi-minute sweeps; offline sandbox only)",
                    "XSH native test suite execution (17,829 test bodies are outside the fleet workloads; reference xsht trace per test not run)",
                    "buildlib/usr commands beyond the extra workload list (see runtime-workloads.json)",
                ],
            },
            indent=2,
            sort_keys=True,
        )
        + "\n",
        encoding="utf-8",
    )
    with open(out_dir / "runtime-traces.tsv", "w", encoding="utf-8") as handle:
        handle.write("workload\texit\texpected_exit\tevents\tcall_events\tunique_apis\tstdout_match\tstderr_match\tstderr_bytes\n")
        for entry in results:
            handle.write(
                "%s\t%s\t%s\t%d\t%d\t%d\t%s\t%s\t%d\n"
                % (
                    entry["workload"],
                    entry["exit"],
                    entry["expected_exit"],
                    entry["events"],
                    entry["call_events"],
                    entry["unique_apis"],
                    entry["stdout_match"],
                    entry["stderr_match"],
                    entry["stderr_bytes"],
                )
            )
    with open(out_dir / "runtime-api-counts.tsv", "w", encoding="utf-8") as handle:
        handle.write("api_id\tcalls\tworkloads\n")
        for api_id in sorted(api_total):
            handle.write(
                "%s\t%d\t%s\n"
                % (api_id, api_total[api_id], ",".join(sorted(api_workloads[api_id])))
            )
    summary = {
        "schema": "bxsh-fleet-surface/runtime-summary/v1",
        "workloads": len(results),
        "events": sum(item["events"] for item in results),
        "call_events": sum(item["call_events"] for item in results),
        "unique_apis": len(api_total),
        "api_top": [
            {"api_id": api_id, "calls": api_total[api_id]}
            for api_id in sorted(api_total, key=lambda key: (-api_total[key], key))[:40]
        ],
    }
    (out_dir / "runtime-summary.json").write_text(
        json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    print("wrote runtime results to %s (%d workload(s), %d api ids)" % (out_dir, len(results), len(api_total)))


if __name__ == "__main__":
    main()
