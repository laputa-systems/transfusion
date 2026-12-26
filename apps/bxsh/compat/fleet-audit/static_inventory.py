#!/usr/bin/env python3
"""Stage pinned fleet repositories and extract BXSH static surface records.

The extractor drives `xsht surface` (BXSH frontend, checker, lowerer and IR
verifier) over every `.xsh` file in pinned repository snapshots. It never
modifies a fleet repository: git repositories are staged with `git archive`
at their recorded revision and non-git trees are copied as `.xsh` snapshots.
Host paths are sanitized before anything is written under results/.

Usage:
  static_inventory.py stage   --scratch .work/tmp/fleet-audit
  static_inventory.py extract --bxsht .work/chain/out/xsht \
      --scratch .work/tmp/fleet-audit --out apps/bxsh/compat/fleet-audit/results
"""

import argparse
import gzip
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEFAULT_MANIFEST = HERE / "repo-pins.tsv"
HOME_RE = re.compile(r"/(?:private/)?(?:Users|home)/[^/\s'\"]+(?:/[^\s'\"]*)?")
TEMP_RE = re.compile(r"/(?:private/)?(?:var/folders|tmp)/[^\s'\"]+")


def sanitize(text, replacements):
    for needle, token in sorted(replacements, key=lambda item: -len(item[0])):
        if needle:
            text = text.replace(needle, token)
    text = HOME_RE.sub("<HOME>", text)
    text = TEMP_RE.sub("<TMP>", text)
    return text


def sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


def sha256_file(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def read_manifest(path):
    rows = []
    with open(path, encoding="utf-8") as handle:
        header = handle.readline().rstrip("\n").split("\t")
        for line in handle:
            if not line.strip():
                continue
            values = line.rstrip("\n").split("\t")
            if len(values) != len(header):
                raise SystemExit("bad manifest row: %r" % line)
            rows.append(dict(zip(header, values)))
    return rows


def write_manifest_tsv(path, rows, columns):
    with open(path, "w", encoding="utf-8") as handle:
        handle.write("\t".join(columns) + "\n")
        for row in rows:
            handle.write("\t".join(str(row.get(column, "")) for column in columns) + "\n")


def resolve_location(location, home):
    if location == "home":
        return home
    return home / location


def is_git_repo(path):
    return (path / ".git").exists()


def git_output(repo, *args):
    return subprocess.check_output(["git", "-C", str(repo), *args])


def stage_git(repo, revision, destination):
    if destination.exists():
        shutil.rmtree(destination)
    destination.mkdir(parents=True)
    tree = git_output(repo, "rev-parse", revision + "^{tree}").decode().strip()
    listing = git_output(repo, "ls-tree", "-r", "-z", revision)
    entries = []
    for record in listing.split(b"\0"):
        if not record:
            continue
        meta, _, path_bytes = record.partition(b"\t")
        parts = meta.split()
        if len(parts) < 3 or parts[1] != b"blob":
            continue
        path = path_bytes.decode("utf-8", "surrogateescape")
        name = path.rsplit("/", 1)[-1]
        if path.endswith(".xsh") or name == "xsht-config.ini":
            entries.append((parts[0].decode(), path))
    entries.sort(key=lambda item: item[1])
    tracked = sorted(path for _, path in entries if path.endswith(".xsh"))
    digest = hashlib.sha256()
    for blob_sha, path in entries:
        digest.update(path.encode())
        digest.update(b"\t")
        digest.update(blob_sha.encode())
        digest.update(b"\n")
    paths = [path for _, path in entries]
    for start in range(0, len(paths), 200):
        chunk = paths[start:start + 200]
        proc = subprocess.run(
            ["git", "-C", str(repo), "archive", "--format=tar", revision, "--", *chunk],
            stdout=subprocess.PIPE,
            check=True,
        )
        with tarfile.open(fileobj=io.BytesIO(proc.stdout)) as archive:
            archive.extractall(destination)
    staged = sorted(
        str(path.relative_to(destination))
        for path in destination.rglob("*.xsh")
        if path.is_file()
    )
    return tree, tracked, staged, digest.hexdigest()


def stage_worktree(repo, destination):
    if destination.exists():
        shutil.rmtree(destination)
    destination.mkdir(parents=True)
    excluded = {".git", ".work", "node_modules", "target"}
    entries = []
    for current, dirs, files in os.walk(repo):
        dirs[:] = sorted(name for name in dirs if name not in excluded)
        for name in sorted(files):
            rel = Path(current, name).relative_to(repo)
            if name.endswith(".xsh") or name == "xsht-config.ini":
                entries.append(rel)
    for rel in entries:
        target = destination / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(repo / rel, target)
    xsh_files = sorted(str(rel) for rel in entries if str(rel).endswith(".xsh"))
    digest = hashlib.sha256()
    for rel in sorted(entries):
        digest.update(str(rel).encode())
        digest.update(b"\t")
        digest.update(sha256_file(destination / rel).encode())
        digest.update(b"\n")
    return "worktree:" + digest.hexdigest()[:40], xsh_files, xsh_files, digest.hexdigest()


def command_stage(args):
    home = Path.home()
    manifest = read_manifest(args.manifest)
    scratch = Path(args.scratch).resolve()
    sources = scratch / "sources"
    sources.mkdir(parents=True, exist_ok=True)
    (scratch / "home").mkdir(parents=True, exist_ok=True)
    (scratch / "tmp").mkdir(parents=True, exist_ok=True)
    staged_rows = []
    for row in manifest:
        name = row["name"]
        repo = resolve_location(row["location"], home)
        destination = sources / name
        if not repo.exists():
            raise SystemExit("missing repository %s at %s" % (name, repo))
        if is_git_repo(repo) and not row["revision"].startswith("worktree:"):
            tree, tracked, staged, archive_sha = stage_git(repo, row["revision"], destination)
            if staged != tracked:
                raise SystemExit(
                    "%s staged xsh list differs from revision tree (%d vs %d)"
                    % (name, len(staged), len(tracked))
                )
            if len(staged) != int(row["xsh_files"]):
                raise SystemExit(
                    "%s xsh count %d differs from manifest %s" % (name, len(staged), row["xsh_files"])
                )
            if row["tree"] and row["tree"] != tree:
                raise SystemExit("%s tree %s differs from manifest %s" % (name, tree, row["tree"]))
            kind = "git-archive"
        else:
            tree, tracked, staged, archive_sha = stage_worktree(repo, destination)
            if len(staged) != int(row["xsh_files"]):
                raise SystemExit(
                    "%s xsh count %d differs from manifest %s" % (name, len(staged), row["xsh_files"])
                )
            if row["tree"] and row["tree"] != tree:
                raise SystemExit("%s tree %s differs from manifest %s" % (name, tree, row["tree"]))
            kind = "worktree-snapshot"
        staged_rows.append(
            {
                "name": name,
                "origin": row["origin"],
                "role": row["role"],
                "revision": row["revision"],
                "tree": tree,
                "xsh_files": len(staged),
                "snapshot_sha256": archive_sha,
                "stage_kind": kind,
            }
        )
        print("staged %-16s %s %s (%d xsh)" % (name, row["revision"][:12], kind, len(staged)))
    write_manifest_tsv(
        scratch / "staged-repos.tsv",
        staged_rows,
        ["name", "origin", "role", "revision", "tree", "xsh_files", "snapshot_sha256", "stage_kind"],
    )
    (scratch / "staged-repos.json").write_text(
        json.dumps(staged_rows, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )


def command_extract(args):
    scratch = Path(args.scratch).resolve()
    staged = json.loads((scratch / "staged-repos.json").read_text(encoding="utf-8"))
    bxsht = Path(args.bxsht).resolve()
    out_dir = Path(args.out).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    logs = scratch / "logs"
    logs.mkdir(parents=True, exist_ok=True)
    env = {
        "PATH": "/usr/bin:/bin:/usr/sbin:/sbin",
        "HOME": str(scratch / "home"),
        "TMPDIR": str(scratch / "tmp"),
        "LC_ALL": "C.UTF-8",
    }
    all_records = []
    repo_rows = []
    api_repos = {}
    api_files = {}
    api_role_files = {}
    construct_files = {}
    construct_uses = {}
    cap_files = {}
    cap_repos = {}
    refusal_counts = {}
    unknown_api = {}
    only = {item for item in (args.only.split(",") if args.only else []) if item}
    skip_roles = {item for item in (args.skip_roles.split(",") if args.skip_roles else []) if item}
    skipped = []
    for entry in staged:
        name = entry["name"]
        role = entry["role"]
        if (only and name not in only) or role in skip_roles:
            skipped.append({"name": name, "role": role, "revision": entry["revision"], "xsh_files": entry["xsh_files"]})
            continue
        source = scratch / "sources" / name
        raw_path = logs / (name + ".surface.jsonl")
        err_path = logs / (name + ".surface.stderr")
        with open(raw_path, "wb") as stdout, open(err_path, "wb") as stderr:
            result = subprocess.run(
                [str(bxsht), "surface", "."],
                cwd=source,
                env=env,
                stdout=stdout,
                stderr=stderr,
                timeout=args.timeout,
            )
        if result.returncode != 0:
            raise SystemExit("%s surface exited %d" % (name, result.returncode))
        replacements = [
            (str(source), "<REPO>"),
            (str(scratch), "<SCRATCH>"),
        ]
        records = []
        status_counts = {}
        lower_counts = {}
        construct_total = {}
        reachable = set()
        entry_count = 0
        with open(raw_path, encoding="utf-8") as handle:
            for line in handle:
                if not line.strip():
                    continue
                record = json.loads(line)
                if record.get("schema") != "bxsh-fleet-surface/v1":
                    raise SystemExit("%s: unexpected schema %r" % (name, record.get("schema")))
                path = record["path"]
                if path.startswith("./"):
                    path = path[2:]
                if path.startswith("/"):
                    try:
                        path = str(Path(path).resolve().relative_to(source))
                    except ValueError:
                        raise SystemExit("%s: path outside snapshot %r" % (name, path))
                record["path"] = path
                record["role"] = role
                record["repo"] = name
                record["role"] = role
                record["first_diag_code"] = sanitize(record.get("first_diag_code", ""), replacements)
                record["first_diag_message"] = sanitize(record.get("first_diag_message", ""), replacements)
                for key in ("imports", "deps"):
                    record[key] = [sanitize(item, replacements) for item in record.get(key, [])]
                status = record["status"]
                status_counts[status] = status_counts.get(status, 0) + 1
                lower_counts[record["lower"]] = lower_counts.get(record["lower"], 0) + 1
                if status != "checked" or record["lower"] != "ok":
                    key = (status, record["first_diag_code"])
                    bucket = refusal_counts.setdefault(
                        key,
                        {"status": status, "code": record["first_diag_code"], "files": 0, "repos": set(), "example": "", "message": ""},
                    )
                    bucket["files"] += 1
                    bucket["repos"].add(name)
                    if not bucket["example"]:
                        bucket["example"] = "%s/%s" % (name, path)
                        bucket["message"] = record["first_diag_message"]
                deps = []
                for dep in record.get("deps", []):
                    if dep.startswith("./"):
                        dep = dep[2:]
                    deps.append(dep)
                record["deps"] = deps
                fn_info = record.get("fn", {})
                for key, construct_name in (("pure", "fn_pure"), ("proc", "fn_proc"), ("cli", "fn_cli"), ("export", "fn_export")):
                    count = int(fn_info.get(key, 0))
                    if count > 0:
                        construct_files.setdefault(construct_name, set()).add((name, path))
                        construct_uses[construct_name] = construct_uses.get(construct_name, 0) + count
                        construct_total[construct_name] = construct_total.get(construct_name, 0) + 1
                records.append(record)
        entries = [record for record in records if record.get("fn", {}).get("cli", 0) > 0]
        entry_count = len(entries)
        if entry_count == 0:
            reachable = {record["path"] for record in records}
        else:
            stack = [record["path"] for record in entries]
            all_paths = {record["path"] for record in records}
            while stack:
                current = stack.pop()
                if current in reachable:
                    continue
                reachable.add(current)
                record = next((item for item in records if item["path"] == current), None)
                if record is None:
                    continue
                for dep in record.get("deps", []):
                    if dep in all_paths and dep not in reachable:
                        stack.append(dep)
        for record in records:
            record["reachable"] = record["path"] in reachable
            path = record["path"]
            for api_id in record.get("std_calls", []):
                api_files.setdefault(api_id, set()).add((name, path))
                api_repos.setdefault(api_id, set()).add(name)
                if role == "automation":
                    api_role_files.setdefault(api_id, {}).setdefault("automation", set()).add((name, path))
                    if record["reachable"]:
                        api_role_files.setdefault(api_id, {}).setdefault("automation_reachable", set()).add((name, path))
                elif role == "software":
                    api_role_files.setdefault(api_id, {}).setdefault("software", set()).add((name, path))
                else:
                    api_role_files.setdefault(api_id, {}).setdefault("other", set()).add((name, path))
            for api_id in record.get("methods", []):
                api_files.setdefault(api_id, set()).add((name, path))
                api_repos.setdefault(api_id, set()).add(name)
                if role == "automation":
                    api_role_files.setdefault(api_id, {}).setdefault("automation", set()).add((name, path))
                    if record["reachable"]:
                        api_role_files.setdefault(api_id, {}).setdefault("automation_reachable", set()).add((name, path))
                elif role == "software":
                    api_role_files.setdefault(api_id, {}).setdefault("software", set()).add((name, path))
                else:
                    api_role_files.setdefault(api_id, {}).setdefault("other", set()).add((name, path))
            for api_id in record.get("records", []):
                api_files.setdefault(api_id, set()).add((name, path))
                api_repos.setdefault(api_id, set()).add(name)
                if role == "automation":
                    api_role_files.setdefault(api_id, {}).setdefault("automation", set()).add((name, path))
                    if record["reachable"]:
                        api_role_files.setdefault(api_id, {}).setdefault("automation_reachable", set()).add((name, path))
                elif role == "software":
                    api_role_files.setdefault(api_id, {}).setdefault("software", set()).add((name, path))
                else:
                    api_role_files.setdefault(api_id, {}).setdefault("other", set()).add((name, path))
            for api_id in record.get("unknown_methods", []):
                unknown_api[api_id] = unknown_api.get(api_id, 0) + 1
            for cap in record.get("caps", []):
                cap_files.setdefault(cap, set()).add((name, path))
                cap_repos.setdefault(cap, set()).add(name)
            for construct, count in record.get("constructs", {}).items():
                construct_files.setdefault(construct, set()).add((name, path))
                construct_uses[construct] = construct_uses.get(construct, 0) + int(count)
                construct_total[construct] = construct_total.get(construct, 0) + 1
        all_records.extend(records)
        repo_rows.append(
            {
                "name": name,
                "role": role,
                "revision": entry["revision"],
                "tree": entry["tree"],
                "xsh_files": entry["xsh_files"],
                "entry_files": entry_count,
                "reachable_files": len(reachable),
                "status_counts": status_counts,
                "lower_counts": lower_counts,
                "construct_kinds": len(construct_total),
            }
        )
        print(
            "extracted %-16s files=%d entries=%d reachable=%d status=%s lower=%s"
            % (name, len(records), entry_count, len(reachable), status_counts, lower_counts)
        )

    repo_rows.sort(key=lambda row: row["name"])
    (out_dir / "static-repo-summary.json").write_text(
        json.dumps(repo_rows, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    with open(out_dir / "static-repo-summary.tsv", "w", encoding="utf-8") as handle:
        handle.write("repo\trole\trevision\txsh_files\tentry_files\treachable_files\tchecked\tcheck_refused\tparse_refused\tlower_ok\tlower_unsupported\tlower_invalid\n")
        for row in repo_rows:
            counts = row["status_counts"]
            lower = row["lower_counts"]
            handle.write(
                "\t".join(
                    str(value)
                    for value in [
                        row["name"],
                        row["role"],
                        row["revision"],
                        row["xsh_files"],
                        row["entry_files"],
                        row["reachable_files"],
                        counts.get("checked", 0),
                        counts.get("check_refused", 0),
                        counts.get("load_parse_refused", 0),
                        lower.get("ok", 0),
                        lower.get("unsupported", 0),
                        lower.get("invalid", 0),
                    ]
                )
                + "\n"
            )
    with open(out_dir / "static-api-usage.tsv", "w", encoding="utf-8") as handle:
        handle.write("api_id\tkind\tfiles\tautomation_files\tautomation_reachable_files\tsoftware_files\tother_files\trepos\n")
        for api_id in sorted(api_files):
            kind = api_id.split(".", 1)[0]
            role_counts = api_role_files.get(api_id, {})
            handle.write(
                "%s\t%s\t%d\t%d\t%d\t%d\t%d\t%s\n"
                % (
                    api_id,
                    kind,
                    len(api_files[api_id]),
                    len(role_counts.get("automation", set())),
                    len(role_counts.get("automation_reachable", set())),
                    len(role_counts.get("software", set())),
                    len(role_counts.get("other", set())),
                    ",".join(sorted(api_repos[api_id])),
                )
            )
    with open(out_dir / "static-unknown-api.tsv", "w", encoding="utf-8") as handle:
        handle.write("api_id\tfiles\n")
        for api_id in sorted(unknown_api):
            handle.write("%s\t%d\n" % (api_id, unknown_api[api_id]))
    with open(out_dir / "static-constructs.tsv", "w", encoding="utf-8") as handle:
        handle.write("construct\tfiles\toccurrences\trepos\n")
        for construct in sorted(construct_files):
            repos = sorted({repo for repo, _ in construct_files[construct]})
            handle.write(
                "%s\t%d\t%d\t%s\n"
                % (construct, len(construct_files[construct]), construct_uses[construct], ",".join(repos))
            )
    with open(out_dir / "static-caps.tsv", "w", encoding="utf-8") as handle:
        handle.write("cap\tfiles\trepos\n")
        for cap in sorted(cap_files):
            handle.write(
                "%s\t%d\t%s\n" % (cap, len(cap_files[cap]), ",".join(sorted(cap_repos[cap])))
            )
    with open(out_dir / "static-refusals.tsv", "w", encoding="utf-8") as handle:
        handle.write("status\tfirst_diag_code\tfiles\trepos\texample\tmessage\n")
        for key in sorted(refusal_counts):
            bucket = refusal_counts[key]
            handle.write(
                "%s\t%s\t%d\t%s\t%s\t%s\n"
                % (
                    bucket["status"],
                    bucket["code"],
                    bucket["files"],
                    ",".join(sorted(bucket["repos"])),
                    bucket["example"],
                    bucket["message"].replace("\t", " ").replace("\n", " "),
                )
            )
    with gzip.open(out_dir / "static-files.tsv.gz", "wt", encoding="utf-8") as handle:
        handle.write("repo\tpath\tstatus\tlower\treachable\tdiag_count\tfirst_diag_code\tcalls\tmethods\trecords\tunknown\tcaps\timports\tdeps\tcli_fns\tconstructs\n")
        for record in sorted(all_records, key=lambda item: (item["repo"], item["path"])):
            handle.write(
                "\t".join(
                    str(value)
                    for value in [
                        record["repo"],
                        record["path"],
                        record["status"],
                        record["lower"],
                        "yes" if record.get("reachable") else "no",
                        record["diag_count"],
                        record["first_diag_code"],
                        len(record.get("std_calls", [])),
                        len(record.get("methods", [])),
                        len(record.get("records", [])),
                        len(record.get("unknown_methods", [])),
                        len(record.get("caps", [])),
                        len(record.get("imports", [])),
                        len(record.get("deps", [])),
                        record.get("fn", {}).get("cli", 0),
                        json.dumps(record.get("constructs", {}), sort_keys=True, separators=(",", ":")),
                    ]
                )
                + "\n"
            )
    all_apis = sorted(api_files)
    summary = {
        "schema": "bxsh-fleet-surface/static/v1",
        "repos": repo_rows,
        "skipped_repos": skipped,
        "files": len(all_records),
        "api_items_referenced": len(all_apis),
        "constructs": {name: {"files": len(construct_files[name]), "occurrences": construct_uses[name]} for name in sorted(construct_files)},
        "caps": {name: len(cap_files[name]) for name in sorted(cap_files)},
        "refusals": sorted(
            [
                {
                    "status": bucket["status"],
                    "code": bucket["code"],
                    "files": bucket["files"],
                    "repos": sorted(bucket["repos"]),
                }
                for bucket in refusal_counts.values()
            ],
            key=lambda item: (item["status"], item["code"]),
        ),
    }
    (out_dir / "static-summary.json").write_text(
        json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    shutil.copy2(scratch / "staged-repos.tsv", out_dir / "staged-repos.tsv")
    print("wrote results to %s (%d files, %d api ids)" % (out_dir, len(all_records), len(all_apis)))


def main():
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command", required=True)
    stage_parser = sub.add_parser("stage")
    stage_parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    stage_parser.add_argument("--scratch", type=Path, required=True)
    extract_parser = sub.add_parser("extract")
    extract_parser.add_argument("--bxsht", type=Path, required=True)
    extract_parser.add_argument("--scratch", type=Path, required=True)
    extract_parser.add_argument("--out", type=Path, default=HERE / "results")
    extract_parser.add_argument("--timeout", type=int, default=3600)
    extract_parser.add_argument("--only", help="comma-separated repo names to extract")
    extract_parser.add_argument("--skip-roles", help="comma-separated roles to skip")
    args = parser.parse_args()
    if args.command == "stage":
        command_stage(args)
    elif args.command == "extract":
        command_extract(args)


if __name__ == "__main__":
    main()
