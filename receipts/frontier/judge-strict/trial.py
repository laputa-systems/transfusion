#!/usr/bin/env python3
"""Trial strict-judge evaluation of two complete frontier runs.

Reads each run directory (`run.json` plus `frontier.tsv`), re-judges the
matched rows with the strict failure judge in `scripts/frontier.py`, and writes
a sanitized trial receipt with the strict matched totals, the strict-protected
intersection of the committed baseline, the non-strict ids and the strict
first-cause distribution.
"""

import argparse
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "scripts"))
import frontier  # noqa: E402

TRIAL_SCHEMA = "transfusion.compat.frontier-strict-trial/v1"


def sha256_file(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def evaluate(reference, rows, protected):
    counts = Counter()
    first_cause = Counter()
    matched_by_outcome = Counter()
    matched_map = {}
    strict_protected = []
    non_strict = []
    for row in rows:
        ref = reference["by_id"][row["test_id"]]
        if row["verdict"] == "match":
            verdict, cause = frontier.judge_row(ref, row)
        else:
            verdict, cause = row["verdict"], row["first_cause"]
        counts[verdict] += 1
        first_cause[cause] += 1
        if verdict == "match":
            matched_by_outcome[ref["outcome"]] += 1
            matched_map[row["test_id"]] = {"outcome": ref["outcome"],
                                           "reason_kind": ref["reason_kind"]}
        item = protected.get(row["test_id"])
        if item is None:
            continue
        if verdict == "match" and ref["outcome"] == item["outcome"] \
                and ref["reason_kind"] == item.get("reason_kind"):
            strict_protected.append(row["test_id"])
        else:
            non_strict.append({
                "test_id": row["test_id"],
                "baseline_outcome": item["outcome"],
                "reference_blocked_reason": ref["blocked_reason"],
                "reference_detail_normalized": ref["detail"],
                "candidate_outcome": row["candidate_outcome"],
                "candidate_detail": frontier.sanitize(row["detail"]),
                "strict_cause": cause,
            })
    strict_protected.sort()
    non_strict.sort(key=lambda entry: entry["test_id"])
    matched_protected = set(matched_map) & set(protected)
    return {
        "counts": {
            "reference": len(rows),
            "matched": counts.get("match", 0),
            "unmatched": len(rows) - counts.get("match", 0),
            "refused": counts.get("refused", 0),
            "differ": counts.get("differ", 0),
            "matched_by_outcome": {name: matched_by_outcome.get(name, 0)
                                   for name in frontier.REFERENCE_OUTCOMES},
        },
        "matched_sha256": frontier.sha256_bytes(frontier.canonical_bytes(sorted(matched_map.items()))),
        "first_cause": dict(sorted(first_cause.items())),
        "strict_protected": len(strict_protected),
        "strict_protected_by_outcome": dict(sorted(Counter(
            protected[test_id]["outcome"] for test_id in strict_protected).items())),
        "strict_protected_ids": strict_protected,
        "strict_matched_not_protected": sorted(set(matched_map) - set(protected)),
        "non_strict": non_strict,
        "non_strict_ids": [entry["test_id"] for entry in non_strict],
        "non_strict_by_cause": dict(sorted(Counter(
            entry["strict_cause"] for entry in non_strict).items())),
        "matched_protected_consistency": (
            set(strict_protected) == matched_protected
            and len(non_strict) == len(protected) - len(strict_protected)),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--run", action="append", required=True,
                        help="run directory holding run.json and frontier.tsv (twice)")
    parser.add_argument("--baseline", default=str(REPO / "apps/bxsh/compat/frontier/baseline.json"))
    parser.add_argument("--reference-dir", default=str(REPO / "apps/bxsh/compat/reference/native"))
    parser.add_argument("--out", required=True)
    args = parser.parse_args()
    if len(args.run) != 2:
        raise SystemExit("trial requires exactly two run directories")
    reference = frontier.load_reference(args.reference_dir)
    baseline_path = Path(args.baseline)
    baseline = json.loads(baseline_path.read_text(encoding="utf-8"))
    protected = {item["test_id"]: item for item in baseline["protected"]}
    runs = []
    evaluations = []
    for value in args.run:
        run_dir = Path(value)
        run_json = run_dir / "run.json"
        rows_path = run_dir / "frontier.tsv"
        run_data = json.loads(run_json.read_text(encoding="utf-8"))
        rows = frontier.read_rows(rows_path)
        evaluation = evaluate(reference, rows, protected)
        evaluations.append(evaluation)
        runs.append({
            "label": run_dir.name,
            "run_json_sha256": sha256_file(run_json),
            "rows_sha256": sha256_file(rows_path),
            "rows_bytes": rows_path.stat().st_size,
            "candidate": run_data.get("candidate"),
            "matched_sha256": run_data.get("matched_sha256"),
            "recorded_counts": run_data.get("counts"),
        })
    first, second = evaluations
    by_run = []
    for record, evaluation in zip(runs, evaluations):
        by_run.append({
            "label": record["label"],
            "counts": evaluation["counts"],
            "first_cause": evaluation["first_cause"],
            "strict_protected": evaluation["strict_protected"],
            "strict_protected_by_outcome": evaluation["strict_protected_by_outcome"],
        })
    trial = {
        "schema": TRIAL_SCHEMA,
        "judge": frontier.JUDGE_VERSION,
        "scope": "native-test-body:all; macOS arm64; compatibility frontier, not qualification",
        "reference": {
            "inputs_sha256": reference["inputs_sha256"],
            "files": reference["files"],
            "tests": reference["tests"],
        },
        "baseline": {
            "path": "apps/bxsh/compat/frontier/baseline.json",
            "sha256": sha256_file(baseline_path),
            "protected": len(protected),
            "protection": baseline.get("protection"),
        },
        "runs": runs,
        "runs_agree": {
            "strict_matched_sha256": first["matched_sha256"] == second["matched_sha256"],
            "strict_protected_ids": first["strict_protected_ids"] == second["strict_protected_ids"],
            "strict_protected_by_outcome": first["strict_protected_by_outcome"]
            == second["strict_protected_by_outcome"],
            "counts": first["counts"] == second["counts"],
            "first_cause": first["first_cause"] == second["first_cause"],
        },
        "strict": {
            "counts": first["counts"],
            "matched_sha256": first["matched_sha256"],
            "metric": "strict matched total under strict-v1",
            "matched_total": first["counts"]["matched"],
            "protected_intersection": first["strict_protected"],
            "protected_intersection_by_outcome": first["strict_protected_by_outcome"],
            "non_strict_ids": first["non_strict_ids"],
            "non_strict_by_cause": first["non_strict_by_cause"],
            "non_strict": first["non_strict"],
            "strict_matched_not_protected": first["strict_matched_not_protected"],
            "matched_protected_consistency": first["matched_protected_consistency"],
            "first_cause": first["first_cause"],
        },
        "strict_by_run": by_run,
    }
    text = json.dumps(trial, indent=2, sort_keys=True) + "\n"
    leaks = frontier.tr.leak_problems("trial", text)
    if leaks:
        raise SystemExit("; ".join(leaks))
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(text, encoding="utf-8")
    print(json.dumps({
        "trial": str(out_path),
        "runs_agree": trial["runs_agree"],
        "matched_total": trial["strict"]["matched_total"],
        "protected_intersection": trial["strict"]["protected_intersection"],
        "protected_intersection_by_outcome": trial["strict"]["protected_intersection_by_outcome"],
        "non_strict_ids": len(trial["strict"]["non_strict_ids"]),
        "non_strict_by_cause": trial["strict"]["non_strict_by_cause"],
    }, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
