#!/usr/bin/env python3
"""Check BXSH-refused fleet files individually with the pinned Rust XSH reference.

Every file where BXSH refused to check or lower is sent through a separate
pinned reference `xsht check --format json` invocation. Acceptance is the
per-entry process exit status (0 = accepted with no diagnostics), so
diagnostics reported in transitively loaded modules are counted against the
entry. Results are split by the BXSH refusal stage (load/parse, check, or
lowering/IR) and by reference rejection diagnostic family.
"""

import argparse
import concurrent.futures
import gzip
import json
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


def check_one(ref_xsht, source, env, row, timeout):
    try:
        proc = subprocess.run(
            [str(ref_xsht), "check", "--format", "json", row["path"]],
            cwd=source,
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=timeout,
        )
        exit_code = proc.returncode
        codes = []
        for line in proc.stdout.decode("utf-8", "replace").splitlines():
            if not line.strip():
                continue
            try:
                diag = json.loads(line)
            except json.JSONDecodeError:
                continue
            code = diag.get("code", "")
            if code:
                codes.append(code)
        stderr_text = proc.stderr.decode("utf-8", "replace")
        timed_out = False
    except subprocess.TimeoutExpired:
        exit_code = None
        codes = []
        stderr_text = ""
        timed_out = True
    return row, exit_code, codes, stderr_text, timed_out


def stage_of(row):
    if row["status"] == "load_parse_refused":
        return "parse"
    if row["status"] == "check_refused":
        return "check"
    return "lower"


def rejection_family(codes):
    for code in codes:
        if code.startswith("parse.") or code.startswith("load.") or code.startswith("lex."):
            return "parse"
        if code.startswith("check."):
            return "check"
        if code.startswith("lower.") or code.startswith("verify."):
            return "lower"
    return "other" if codes else "stderr"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--ref-xsht", type=Path, required=True)
    parser.add_argument("--scratch", type=Path, required=True)
    parser.add_argument("--results", type=Path, default=HERE / "results")
    parser.add_argument("--workers", type=int, default=8)
    parser.add_argument("--timeout", type=float, default=60.0)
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
    file_rows = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as pool:
        for repo in sorted(refused):
            rows = refused[repo]
            source = scratch / "sources" / repo
            futures = [
                pool.submit(check_one, args.ref_xsht, source, env, row, args.timeout)
                for row in rows
            ]
            for future in concurrent.futures.as_completed(futures):
                row, exit_code, codes, stderr_text, timed_out = future.result()
                accepted = exit_code == 0 and not codes and not timed_out
                family = "" if accepted else rejection_family(codes)
                file_rows.append(
                    {
                        "repo": repo,
                        "path": row["path"],
                        "bxsht_status": row["status"],
                        "bxsht_lower": row["lower"],
                        "bxsht_first_code": row.get("first_diag_code", ""),
                        "bxsht_stage": stage_of(row),
                        "ref_exit": "" if exit_code is None else str(exit_code),
                        "ref_accepted": "yes" if accepted else "no",
                        "ref_diags": len(codes),
                        "ref_first_code": codes[0] if codes else "",
                        "ref_family": family,
                        "ref_timeout": "yes" if timed_out else "no",
                    }
                )
            print("checked %-16s %d files" % (repo, len(rows)))
    out_rows = []
    for repo in sorted(refused):
        repo_rows = [row for row in file_rows if row["repo"] == repo]
        by_stage = defaultdict(lambda: {"total": 0, "accepted": 0, "rejected": 0})
        codes = Counter()
        families = Counter()
        for row in repo_rows:
            stage = row["bxsht_stage"]
            by_stage[stage]["total"] += 1
            if row["ref_accepted"] == "yes":
                by_stage[stage]["accepted"] += 1
            else:
                by_stage[stage]["rejected"] += 1
                if row["ref_first_code"]:
                    codes[row["ref_first_code"]] += 1
                families[row["ref_family"]] += 1
        accepted = sum(1 for row in repo_rows if row["ref_accepted"] == "yes")
        out_rows.append(
            {
                "repo": repo,
                "role": staged.get(repo, {}).get("role", ""),
                "refused_files": len(repo_rows),
                "parse_refused": by_stage["parse"]["total"],
                "parse_accepted": by_stage["parse"]["accepted"],
                "check_refused": by_stage["check"]["total"],
                "check_accepted": by_stage["check"]["accepted"],
                "lower_only_refused": by_stage["lower"]["total"],
                "lower_accepted": by_stage["lower"]["accepted"],
                "reference_accepted": accepted,
                "reference_rejected": len(repo_rows) - accepted,
                "rejected_parse": families["parse"],
                "rejected_check": families["check"],
                "rejected_lower": families["lower"],
                "rejected_other": families["other"] + families["stderr"],
                "reference_codes": ";".join(
                    "%s:%d" % pair for pair in sorted(codes.items(), key=lambda item: (-item[1], item[0]))[:8]
                ),
            }
        )
        print(
            "%-16s refused=%-4d accepted=%-4d (parse %d/%d, check %d/%d, lower %d/%d)"
            % (
                repo,
                len(repo_rows),
                accepted,
                by_stage["parse"]["accepted"],
                by_stage["parse"]["total"],
                by_stage["check"]["accepted"],
                by_stage["check"]["total"],
                by_stage["lower"]["accepted"],
                by_stage["lower"]["total"],
            )
        )
    columns = [
        "repo", "role", "refused_files", "parse_refused", "parse_accepted",
        "check_refused", "check_accepted", "lower_only_refused", "lower_accepted",
        "reference_accepted", "reference_rejected", "rejected_parse",
        "rejected_check", "rejected_lower", "rejected_other", "reference_codes",
    ]
    with open(results / "reference-fallback.tsv", "w", encoding="utf-8") as handle:
        handle.write("\t".join(columns) + "\n")
        for row in out_rows:
            handle.write("\t".join(str(row[column]) for column in columns) + "\n")
    with gzip.open(results / "reference-fallback-files.tsv.gz", "wt", encoding="utf-8") as handle:
        columns_files = [
            "repo", "path", "bxsht_status", "bxsht_lower", "bxsht_first_code",
            "bxsht_stage", "ref_exit", "ref_accepted", "ref_diags", "ref_first_code",
            "ref_family", "ref_timeout",
        ]
        handle.write("\t".join(columns_files) + "\n")
        for row in sorted(file_rows, key=lambda item: (item["repo"], item["path"])):
            handle.write("\t".join(str(row[column]) for column in columns_files) + "\n")

    def summarize(stage):
        subset = [row for row in file_rows if row["bxsht_stage"] == stage]
        accepted = sum(1 for row in subset if row["ref_accepted"] == "yes")
        families = Counter(row["ref_family"] for row in subset if row["ref_accepted"] == "no")
        codes = Counter(row["ref_first_code"] for row in subset if row["ref_accepted"] == "no" and row["ref_first_code"])
        return {
            "refused_files": len(subset),
            "reference_accepted": accepted,
            "reference_rejected": len(subset) - accepted,
            "rejected_families": dict(sorted(families.items())),
            "top_reference_codes": [
                {"code": code, "files": count}
                for code, count in sorted(codes.items(), key=lambda pair: (-pair[1], pair[0]))[:10]
            ],
        }

    total = {
        "refused_files": len(file_rows),
        "reference_accepted": sum(1 for row in file_rows if row["ref_accepted"] == "yes"),
        "reference_rejected": sum(1 for row in file_rows if row["ref_accepted"] == "no"),
        "by_bxsht_stage": {stage: summarize(stage) for stage in ("parse", "check", "lower")},
    }
    (results / "reference-fallback.json").write_text(
        json.dumps(
            {"schema": "bxsh-fleet-surface/reference-fallback/v2", "total": total, "repos": out_rows},
            indent=2,
            sort_keys=True,
        )
        + "\n",
        encoding="utf-8",
    )
    print("reference fallback total: %s" % json.dumps(total, sort_keys=True))


if __name__ == "__main__":
    main()
