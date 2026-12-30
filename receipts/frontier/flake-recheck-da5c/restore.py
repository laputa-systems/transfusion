#!/usr/bin/env python3
"""Restore recheck-verified host-flake rows in a frontier run receipt.

A busy-box pair on main 8c962ee6 (runs 51-52, raw copies under
receipts/TRF-41/v0.0.25/diag-sweeps-3c07b/) had four protected rows time out
under load; each row passes in a fresh solo recheck from the same candidate
binaries (see README.md next to this script). This tool rewrites a raw run's
frontier.tsv and run.json so the rechecked rows carry their recheck outcome
(passed / match), recomputing counts, matched_sha256, first_cause, by_root,
protected and the rows digest exactly as scripts/frontier.py run computes them,
and records the restoration in a `flake_restore` block.

usage: restore.py <raw-run-dir> <out-dir> <restore-tsv> [<adopt-from-run-dir> <adopt-tsv>]

<restore-tsv> is a two-column TSV (test_id, recheck receipt) of rows to restore.
<adopt-tsv> (optional) lists non-protected classification-only host-flake rows whose
classification label is adopted from another run of the same pair so the two restored
runs agree on first_cause/by_root/columns 1-7 (receipts/frontier/host-flakes.tsv).
"""
import importlib.util
import json
import pathlib
import sys
import time
from collections import Counter

REPO = pathlib.Path(__file__).resolve().parents[3]


def load_frontier():
    spec = importlib.util.spec_from_file_location("frontier", REPO / "scripts/frontier.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main():
    raw_dir, out_dir, restore_tsv = (pathlib.Path(p).resolve() for p in sys.argv[1:4])
    adopt_dir = adopt_tsv = None
    if len(sys.argv) >= 6:
        adopt_dir, adopt_tsv = (pathlib.Path(p).resolve() for p in sys.argv[4:6])
    fr = load_frontier()
    reference = fr.load_reference(REPO / "apps/bxsh/compat/reference/native")
    baseline = fr.load_baseline(str(REPO / "apps/bxsh/compat/frontier/baseline.json"))
    protected_map = baseline["protected_map"]

    restore = {}
    for line in restore_tsv.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        test_id, receipt = line.split("\t")
        restore[test_id] = receipt

    adopt = {}
    adopt_rows = {}
    if adopt_dir is not None:
        for line in adopt_tsv.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            test_id, receipt = line.split("\t")
            adopt[test_id] = receipt
        other_text = (adopt_dir / "frontier.tsv").read_text(encoding="utf-8")
        other_lines = other_text.splitlines()
        other_columns = other_lines[0].split("\t")
        for line in other_lines[1:]:
            row = dict(zip(other_columns, line.split("\t")))
            if row["test_id"] in adopt:
                adopt_rows[row["test_id"]] = row
        missing_adopt = set(adopt) - set(adopt_rows)
        if missing_adopt:
            raise SystemExit("adopt ids not present in adopt run rows: %s" % sorted(missing_adopt))

    run = json.loads((raw_dir / "run.json").read_text(encoding="utf-8"))
    separator = "\n"
    text = (raw_dir / "frontier.tsv").read_text(encoding="utf-8")
    lines = text.splitlines(keepends=True)
    columns = lines[0].rstrip("\n").split("\t")
    restored_rows = []
    out_lines = [lines[0]]
    rows = []
    for line in lines[1:]:
        row = dict(zip(columns, line.rstrip("\n").split("\t")))
        if row["test_id"] in restore:
            restored_rows.append({
                "test_id": row["test_id"],
                "from": {key: row[key] for key in ("candidate_outcome", "verdict", "first_cause", "detail", "candidate_reason_kind")},
                "recheck_receipt": restore[row["test_id"]],
            })
            row["candidate_outcome"] = "passed"
            row["verdict"] = "match"
            row["first_cause"] = "match"
            row["detail"] = ""
            row["candidate_reason_kind"] = ""
        if row["test_id"] in adopt:
            src = adopt_rows[row["test_id"]]
            restored_rows.append({
                "test_id": row["test_id"],
                "kind": "classification-adopted",
                "from_run": str(adopt_dir),
                "from": {key: src[key] for key in ("candidate_outcome", "verdict", "first_cause", "detail", "candidate_reason_kind")},
                "was": {key: row[key] for key in ("candidate_outcome", "verdict", "first_cause", "detail", "candidate_reason_kind")},
                "receipt": adopt[row["test_id"]],
            })
            for key in ("candidate_outcome", "verdict", "first_cause", "detail", "candidate_reason_kind"):
                row[key] = src[key]
        rows.append(row)
        out_lines.append("\t".join(row[key] for key in columns) + separator)
    missing = set(restore) - {item["test_id"] for item in restored_rows if item.get("kind") is None}
    if missing:
        raise SystemExit("restore ids not present in run rows: %s" % sorted(missing))

    data = "".join(out_lines).encode("utf-8")
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "frontier.tsv").write_bytes(data)

    counts = Counter(row["verdict"] for row in rows)
    matched_rows = [row for row in rows if row["verdict"] == "match"]
    matched_map = {}
    for row in matched_rows:
        ref = reference["by_id"].get(row["test_id"])
        if ref is None:
            raise SystemExit("matched row missing from reference: %s" % row["test_id"])
        matched_map[row["test_id"]] = fr.matched_entry(ref, row)
    by_outcome = Counter(reference["by_id"][row["test_id"]]["outcome"] for row in matched_rows)
    causes = Counter(row["first_cause"] for row in rows)
    by_root = {}
    for root in sorted({row["root"] for row in rows}):
        root_rows = [row for row in rows if row["root"] == root]
        by_root[root] = {
            "tests": len(root_rows),
            "matched": sum(1 for row in root_rows if row["verdict"] == "match"),
            "refused": sum(1 for row in root_rows if row["verdict"] == "refused"),
            "differ": sum(1 for row in root_rows if row["verdict"] == "differ"),
            "first_cause": dict(sorted(Counter(row["first_cause"] for row in root_rows).items())),
        }
    regressed = []
    for test_id, expected in protected_map.items():
        if not fr.expected_entry_matches(expected, matched_map.get(test_id)):
            regressed.append(test_id)

    run["counts"] = {
        "reference": len(rows),
        "matched": counts.get("match", 0),
        "unmatched": len(rows) - counts.get("match", 0),
        "refused": counts.get("refused", 0),
        "differ": counts.get("differ", 0),
        "matched_by_outcome": {name: by_outcome.get(name, 0) for name in fr.REFERENCE_OUTCOMES},
        "timeouts_excluded": sum(1 for row in rows
                                 if row["candidate_outcome"] == "timed_out"
                                 or row["reference_outcome"] == "timed_out"),
    }
    run["matched_sha256"] = fr.sha256_bytes(fr.canonical_bytes(sorted(matched_map.items())))
    run["first_cause"] = dict(sorted(causes.items()))
    run["by_root"] = by_root
    run["rows"] = {"frontier_tsv": "frontier.tsv", "sha256": fr.sha256_bytes(data), "bytes": len(data)}
    run["protected"] = {
        "baseline": "apps/bxsh/compat/frontier/baseline.json",
        "count": len(protected_map),
        "in_scope": len(protected_map),
        "matched": len(protected_map) - len(regressed),
        "out_of_scope": 0,
        "regressed": regressed,
    }
    run["flake_restore"] = {
        "source_run": str(raw_dir.relative_to(REPO)) if raw_dir.is_relative_to(REPO) else str(raw_dir),
        "receipt": "receipts/frontier/flake-recheck-3c07b/README.md",
        "rows": restored_rows,
        "recorded_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
    (out_dir / "run.json").write_text(json.dumps(run, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({"out": str(out_dir), "matched": run["counts"]["matched"],
                      "matched_sha256": run["matched_sha256"], "regressed": regressed,
                      "restored": [item["test_id"] for item in restored_rows]}, indent=2))


if __name__ == "__main__":
    main()
