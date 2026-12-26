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
    roles = {}
    with open(results / "staged-repos.tsv", encoding="utf-8") as handle:
        header = handle.readline().rstrip("\n").split("\t")
        for line in handle:
            if line.strip():
                row = dict(zip(header, line.rstrip("\n").split("\t")))
                roles[row["name"]] = row["role"]
    repo_stats = defaultdict(lambda: {"files": 0, "files_with_deps": 0, "dep_references": 0, "unique_deps": set()})
    dep_referencers = defaultdict(list)
    import_referencers = Counter()
    module_role_files = defaultdict(lambda: defaultdict(set))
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
                deps = sorted({dep[2:] if dep.startswith("./") else dep for dep in record.get("deps", [])})
                imports = sorted(set(record.get("imports", [])))
                stats = repo_stats[repo]
                stats["files"] += 1
                if deps:
                    stats["files_with_deps"] += 1
                stats["dep_references"] += len(deps)
                for dep in deps:
                    key = repo + "/" + dep
                    stats["unique_deps"].add(key)
                    dep_referencers[key].append(repo + "/" + rel)
                for name in imports:
                    import_referencers[name] += 1
                role = roles.get(repo, "")
                for api_id in record.get("std_calls", []):
                    parts = api_id.split(".")
                    if len(parts) < 3 or parts[0] != "module":
                        continue
                    module_name = parts[1]
                    if role == "automation":
                        module_role_files[module_name]["automation"].add((repo, rel))
                        if reachable.get((repo, rel), "no") == "yes":
                            module_role_files[module_name]["automation_reachable"].add((repo, rel))
                    elif role == "software":
                        module_role_files[module_name]["software"].add((repo, rel))
                    else:
                        module_role_files[module_name]["other"].add((repo, rel))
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
        handle.write("repo\tdependency\treferencing_files\n")
        order = sorted(dep_referencers, key=lambda dep: (-len(dep_referencers[dep]), dep))
        for key in order:
            repo, dep = key.split("/", 1)
            handle.write(
                "%s\t%s\t%d\n" % (repo, dep, len(dep_referencers[key]))
            )
    with open(results / "static-module-usage.tsv", "w", encoding="utf-8") as handle:
        handle.write("module\tautomation_files\tautomation_reachable_files\tsoftware_files\tother_files\n")
        for module_name in sorted(module_role_files):
            buckets = module_role_files[module_name]
            handle.write(
                "%s\t%d\t%d\t%d\t%d\n"
                % (
                    module_name,
                    len(buckets.get("automation", set())),
                    len(buckets.get("automation_reachable", set())),
                    len(buckets.get("software", set())),
                    len(buckets.get("other", set())),
                )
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
        "modules_used": len(module_role_files),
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
            {"dependency": key, "referencing_files": len(dep_referencers[key])}
            for key in order[:25]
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
