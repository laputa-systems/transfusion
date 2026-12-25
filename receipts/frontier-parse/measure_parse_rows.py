#!/usr/bin/env python3
import argparse
import collections
import gzip
import json
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--frontier", default="apps/bxsh/compat/frontier/frontier.tsv.gz")
    parser.add_argument("--source", default=".work/xsh-ref")
    parser.add_argument("--candidate", default=".work/chain/out/xsht")
    parser.add_argument("--json", default="")
    args = parser.parse_args()

    rows_by_file = collections.Counter()
    with gzip.open(args.frontier, "rt", encoding="utf-8") as handle:
        header = handle.readline().rstrip("\n").split("\t")
        for line in handle:
            row = dict(zip(header, line.rstrip("\n").split("\t")))
            if row["first_cause"] == "refused/parse.unexpected-token":
                rows_by_file[row["path"]] += 1

    source = Path(args.source)

    def check(rel: str):
        try:
            proc = subprocess.run(
                [args.candidate, "check", str(source / rel)],
                capture_output=True,
                text=True,
                errors="replace",
                timeout=30,
            )
        except Exception as exc:
            return rel, "ERROR", str(exc)
        for line in proc.stderr.splitlines():
            if line.startswith("err["):
                code = line[4 : line.find("]")]
                return rel, code, line
        return rel, "OK", ""

    with ThreadPoolExecutor(max_workers=12) as pool:
        results = list(pool.map(check, sorted(rows_by_file)))

    still = 0
    moved = 0
    by_code = collections.Counter()
    for rel, code, _detail in results:
        weight = rows_by_file[rel]
        if code.startswith("parse.") or code.startswith("lex."):
            still += weight
        else:
            moved += weight
        by_code[code] += weight

    summary = {
        "files": len(results),
        "baseline_parse_rows": sum(rows_by_file.values()),
        "parse_rows_still": still,
        "moved": moved,
        "by_code": dict(by_code),
    }
    print(json.dumps(summary, indent=2, sort_keys=True))
    if args.json:
        Path(args.json).write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
