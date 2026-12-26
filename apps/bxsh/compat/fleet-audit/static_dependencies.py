#!/usr/bin/env python3
"""Aggregate transitive module dependencies from raw xsht surface JSONL logs."""

import argparse
import gzip
import json
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--scratch", type=Path, required=True)
    parser.add_argument("--results", type=Path, default=HERE / "results")
    args = parser.parse_args()
    scratch = args.scratch.resolve()
    results = args.results.resolve()
    reachable = {}
    with gzip.open(results / "static-files.tsv.gz", "rt", encoding="utf-8") as handle:
        header = handle.readline().rstrip("\n").split("\t")
        for line in handle:
            if not line.strip():
                continue
            row = dict(zip(header, line.rstrip("\n").split("\t")))
            reachable[(row["repo"], row["path"])] = row.get("reachable", "no")
    repo_stats = defaultdict(lambda: {"files": 0, "files_with_deps": 0, "dep_references": 0, "unique_deps": set()})
    dep_referencers = defaultdict(list)
    dep_repos = defaultdict(set)
    import_referencers = Counter()
    file_rows = []
    logs = scratch / "logs"
    for path in sorted(logs.glob("*.surface.jsonl")):
        repo = path.name[:-len(".surface.jsonl")]
        with open(path, encoding="utf-8") as handle:
            for line in handle:
                if not line.strip():
                    continue
                record = json.loads(line)
                rel = record.get("path", "")
                if rel.startswith("./"):
                    rel = rel[2:]
                deps = sorted(set(record.get("deps", [])))
                imports = sorted(set(record.get("imports", [])))
                stats = repo_stats[repo]
                stats["files"] += 1
                if deps:
                    stats["files_with_deps"] += 1
                stats["dep_references"] += len(deps)
                for dep in deps:
                    stats["unique_deps"].add(dep)
                    dep_referencers[dep].append(repo + "/" + rel)
                    dep_repos[dep].add(repo)
                for name in imports:
                    import_referencers[name] += 1
                file_rows.append((repo, rel, reachable.get((repo, rel), "no"), imports, deps))
    with gzip.open(results / "static-dependencies.tsv.gz", "wt", encoding="utf-8") as handle:
        handle.write("repo\tpath\treachable\timports\tdeps\n")
        for repo, rel, reach, imports, deps in sorted(file_rows):
            handle.write("%s\t%s\t%s\t%s\t%s\n" % (repo, rel, reach, ";".join(imports), ";".join(deps)))
    with open(results / "static-dependency-summary.tsv", "w", encoding="utf-8") as handle:
        handle.write("repo\tfiles\tfiles_with_deps\tdep_references\tunique_dependency_files\n")
        for repo in sorted(repo_stats):
            stats = repo_stats[repo]
            handle.write(
                "%s\t%d\t%d\t%d\t%d\n"
                % (repo, stats["files"], stats["files_with_deps"], stats["dep_references"], len(stats["unique_deps"]))
            )
    with open(results / "static-dependency-files.tsv", "w", encoding="utf-8") as handle:
        handle.write("dependency\treferencing_files\trepos\n")
        order = sorted(dep_referencers, key=lambda dep: (-len(dep_referencers[dep]), dep))
        for dep in order:
            handle.write(
                "%s\t%d\t%s\n" % (dep, len(dep_referencers[dep]), ",".join(sorted(dep_repos[dep])))
            )
    with open(results / "static-imports.tsv", "w", encoding="utf-8") as handle:
        handle.write("import\treferencing_files\n")
        for name, count in sorted(import_referencers.items(), key=lambda pair: (-pair[1], pair[0])):
            handle.write("%s\t%d\n" % (name, count))
    summary = {
        "schema": "bxsh-fleet-surface/dependencies/v1",
        "files": len(file_rows),
        "files_with_dependencies": sum(1 for row in file_rows if row[4]),
        "dependency_references": sum(len(row[4]) for row in file_rows),
        "unique_dependency_files": len(dep_referencers),
        "repos": {
            repo: {
                "files": repo_stats[repo]["files"],
                "files_with_deps": repo_stats[repo]["files_with_deps"],
                "dep_references": repo_stats[repo]["dep_references"],
                "unique_dependency_files": len(repo_stats[repo]["unique_deps"]),
            }
            for repo in sorted(repo_stats)
        },
        "top_dependency_files": [
            {"dependency": dep, "referencing_files": len(dep_referencers[dep])}
            for dep in order[:25]
        ],
    }
    (results / "static-dependency-summary.json").write_text(
        json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    print(
        "wrote dependency aggregation: %d files, %d dep refs, %d unique deps"
        % (summary["files"], summary["dependency_references"], summary["unique_dependency_files"])
    )


if __name__ == "__main__":
    main()
