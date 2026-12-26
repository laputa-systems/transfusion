#!/usr/bin/env python3
"""Check BXSH-refused fleet files with the pinned Rust XSH reference.

Files where BXSH refused to check or lower are sent through the pinned
reference `xsht check --format json --summary` in snapshot-relative chunks.
The result records whether the reference accepts them and which reference
diagnostic codes remain, making BXSH frontend/checker gaps explicit.
"""

import argparse
import gzip
import json
import os
import subprocess
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent


def read_tsv(path):
    rows = []
    with open(path, encoding="utf-8") as handle:
        header = handle.readline().rstrip("\n").split("\t")
        for line in handle:
            if not line.strip():
                continue
            values = line.rstrip("\n").split("\t")
            rows.append(dict(zip(header, values + [""] * (len(header) - len(values)))))
    return rows


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--ref-xsht", type=Path, required=True)
    parser.add_argument("--scratch", type=Path, required=True)
    parser.add_argument("--results", type=Path, default=HERE / "results")
    parser.add_argument("--chunk", type=int, default=25)
    parser.add_argument("--include-reference", action="store_true")
    args = parser.parse_args()
    results = args.results.resolve()
    scratch = args.scratch.resolve()
    staged = {row["name"]: row for row in read_tsv(results / "staged-repos.tsv")}
    refused = defaultdict(list)
    with gzip.open(results / "static-files.tsv.gz", "rt", encoding="utf-8") as handle:
        header = handle.readline().rstrip("\n").split("\t")
        for line in handle:
            if not line.strip():
                continue
            row = dict(zip(header, line.rstrip("\n").split("\t")))
            role = staged.get(row["repo"], {}).get("role", "")
            if role == "reference" and not args.include_reference:
                continue
            if row["status"] != "checked" or row["lower"] != "ok":
                refused[row["repo"]].append(row)
    env = {
        "PATH": "/usr/bin:/bin:/usr/sbin:/sbin",
        "HOME": str(scratch / "home"),
        "TMPDIR": str(scratch / "tmp"),
        "LC_ALL": "C.UTF-8",
    }
    out_rows = []
    for repo in sorted(refused):
        rows = refused[repo]
        source = scratch / "sources" / repo
        paths = [row["path"] for row in rows]
        accepted = 0
        rejected = 0
        code_counts = Counter()
        status_counts = Counter(row["status"] for row in rows)
        for start in range(0, len(paths), args.chunk):
            chunk = paths[start:start + args.chunk]
            proc = subprocess.run(
                [str(args.ref_xsht), "check", "--format", "json", "--summary", *chunk],
                cwd=source,
                env=env,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                timeout=180,
            )
            rejected_files = set()
            for line in proc.stdout.decode("utf-8", "replace").splitlines():
                if not line.strip():
                    continue
                try:
                    diag = json.loads(line)
                except json.JSONDecodeError:
                    continue
                code_counts[diag.get("code", "")] += 1
                diag_file = diag.get("file") or ""
                if diag_file:
                    diag_file = diag_file.lstrip("./")
                    rejected_files.add(diag_file)
            for path in chunk:
                if path in rejected_files or any(path.endswith(item) or item.endswith(path) for item in rejected_files):
                    rejected += 1
                else:
                    accepted += 1
        out_rows.append(
            {
                "repo": repo,
                "role": staged.get(repo, {}).get("role", ""),
                "refused_files": len(rows),
                "check_refused": status_counts.get("check_refused", 0),
                "parse_refused": status_counts.get("load_parse_refused", 0),
                "lower_only_refused": sum(1 for row in rows if row["status"] == "checked"),
                "reference_accepted": accepted,
                "reference_rejected": rejected,
                "reference_codes": ";".join(
                    "%s:%d" % pair for pair in sorted(code_counts.items(), key=lambda item: (-item[1], item[0]))[:8]
                ),
            }
        )
        print(
            "%-16s refused=%-4d ref_ok=%-4d ref_bad=%-3d codes=%s"
            % (repo, len(rows), accepted, rejected, out_rows[-1]["reference_codes"])
        )
    with open(results / "reference-fallback.tsv", "w", encoding="utf-8") as handle:
        handle.write(
            "repo\trole\trefused_files\tcheck_refused\tparse_refused\tlower_only_refused\treference_accepted\treference_rejected\treference_codes\n"
        )
        for row in out_rows:
            handle.write(
                "\t".join(str(row[column]) for column in (
                    "repo", "role", "refused_files", "check_refused", "parse_refused",
                    "lower_only_refused", "reference_accepted", "reference_rejected", "reference_codes",
                ))
                + "\n"
            )
    total = {
        "refused_files": sum(row["refused_files"] for row in out_rows),
        "reference_accepted": sum(row["reference_accepted"] for row in out_rows),
        "reference_rejected": sum(row["reference_rejected"] for row in out_rows),
    }
    (results / "reference-fallback.json").write_text(
        json.dumps({"schema": "bxsh-fleet-surface/reference-fallback/v1", "total": total, "repos": out_rows}, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print("reference fallback total: %s" % total)


if __name__ == "__main__":
    main()
