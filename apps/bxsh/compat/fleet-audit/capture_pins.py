#!/usr/bin/env python3
"""Capture the pinned fleet repository manifest (revisions, trees, xsh counts).

Locations are recorded relative to $HOME so the committed manifest carries no
host-specific absolute paths. Git repositories pin HEAD and its tree; non-git
trees pin a worktree snapshot digest over `.xsh` files and xsht-config.ini.
"""

import argparse
import hashlib
import json
import os
import subprocess
from pathlib import Path

REPOS = [
    ("stuff", "repos/laputa-systems/stuff", "automation", "Repomod/fleet tooling CLI"),
    ("buildlib", "repos/laputa-systems/buildlib", "automation", "CI filter, task runner and build framework"),
    ("usr", "usr", "automation", "personal automation scripts and agent skills"),
    ("cmake-build", "repos/laputa-systems/cmake-build", "automation", "CMake build automation"),
    ("bun-build", "repos/laputa-systems/bun-build", "automation", "Bun build automation"),
    ("node-build", "repos/laputa-systems/node-build", "automation", "Node build automation"),
    ("ffmpeg-build", "repos/laputa-systems/ffmpeg-build", "automation", "FFmpeg build automation"),
    ("zig-build", "repos/laputa-systems/zig-build", "automation", "Zig build automation"),
    ("laputa", "repos/laputa-systems/laputa", "software", "Laputa distribution: package manager, recipes, init, installer"),
    ("boxes", "repos/iac/boxes", "software", "Remote development environments"),
    ("xsqlite", "repos/laputa-systems/xsqlite", "software", "SQLite-compatible database engine"),
    ("xgit", "repos/laputa-systems/xgit", "software", "No tracked .xsh sources at pin"),
    ("xfx", "repos/xfx", "software", "xfx product tree"),
    ("fx", "repos/laputa-systems/fx", "software", "fx release scripts"),
    ("xd", "repos/laputa-systems/xd", "software", "Durable task runtime"),
    ("xld", "repos/laputa-systems/xld", "software", "Native link editor"),
    ("xts", "repos/laputa-systems/xts", "software", "TypeScript toolchain in XSH"),
    ("xinfer", "repos/lab/xinfer", "software", "xinfer inference harness"),
    ("mdevd-rs", "repos/laputa-systems/mdevd-rs", "software", "mdevd example"),
    ("forge", "repos/laputa-systems/forge", "software", "Rust compiler/build cache tool"),
    ("freight", "repos/laputa-systems/freight", "software", "Fleet Rust build planner"),
    ("rattle", "repos/laputa-systems/rattle", "software", "Toolchain proof/publish scripts"),
    ("big-pile-of-xsh", "repos/laputa-systems/big-pile-of-xsh", "donor", "BPOZ donor corpus (read-only, not fleet)"),
    ("transfusion", "repos/laputa-systems/transfusion", "campaign", "Transfusion compatibility campaign repository"),
    ("xsh", "repos/laputa-systems/xsh", "reference", "XSH source and native test corpus (reference)"),
]


def sha256_file(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def origin_for(repo):
    try:
        url = subprocess.check_output(["git", "-C", str(repo), "remote", "get-url", "origin"], text=True).strip()
    except Exception:
        return "local-worktree"
    if url.startswith("git@github.com:"):
        url = "github.com/" + url[len("git@github.com:"):]
    url = url.replace("https://github.com/", "github.com/")
    return url[:-4] if url.endswith(".git") else url


def worktree_snapshot(repo):
    excluded = {".git", ".work", "node_modules", "target"}
    entries = []
    for current, dirs, files in os.walk(repo):
        dirs[:] = sorted(name for name in dirs if name not in excluded)
        for name in sorted(files):
            if name.endswith(".xsh") or name == "xsht-config.ini":
                entries.append(Path(current, name).relative_to(repo))
    digest = hashlib.sha256()
    for rel in sorted(entries):
        digest.update(str(rel).encode())
        digest.update(b"\t")
        digest.update(sha256_file(repo / rel).encode())
        digest.update(b"\n")
    xsh = [str(rel) for rel in entries if str(rel).endswith(".xsh")]
    return "worktree:" + digest.hexdigest()[:40], len(xsh)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    home = Path.home()
    rows = []
    for name, location, role, note in REPOS:
        repo = home / location
        if not repo.exists():
            raise SystemExit("missing repository %s" % repo)
        if (repo / ".git").exists():
            revision = subprocess.check_output(["git", "-C", str(repo), "rev-parse", "HEAD"], text=True).strip()
            tree = subprocess.check_output(["git", "-C", str(repo), "rev-parse", "HEAD^{tree}"], text=True).strip()
            files = subprocess.check_output(["git", "-C", str(repo), "ls-files", "*.xsh"], text=True).splitlines()
            dirty = bool(subprocess.check_output(["git", "-C", str(repo), "status", "--porcelain"], text=True).strip())
            origin = origin_for(repo)
        else:
            revision, count = worktree_snapshot(repo)
            tree = revision
            files = [None] * count
            dirty = False
            origin = "local-worktree"
        rows.append(
            {
                "name": name,
                "origin": origin,
                "location": location,
                "revision": revision,
                "tree": tree,
                "xsh_files": len(files),
                "role": role,
                "dirty": "yes" if dirty else "no",
                "note": note,
            }
        )
        print("%-16s %-10s %s %d xsh%s" % (name, role, revision[:12], len(files), " dirty" if dirty else ""))
    columns = ["name", "origin", "location", "revision", "tree", "xsh_files", "role", "dirty", "note"]
    with open(args.out, "w", encoding="utf-8") as handle:
        handle.write("\t".join(columns) + "\n")
        for row in rows:
            handle.write("\t".join(str(row[column]) for column in columns) + "\n")


if __name__ == "__main__":
    main()
