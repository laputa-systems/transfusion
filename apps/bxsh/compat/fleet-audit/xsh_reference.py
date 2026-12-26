#!/usr/bin/env python3
"""Write the separate XSH reference summary (repo pin, inventory, subsystem baseline)."""

import argparse
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
INVENTORY_DIR = HERE.parent / "inventory"
BASELINE = HERE.parent / "frontier" / "baseline.json"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=HERE / "results" / "xsh-reference.json")
    args = parser.parse_args()
    rows = []
    with open(HERE / "repo-pins.tsv", encoding="utf-8") as handle:
        header = handle.readline().rstrip("\n").split("\t")
        for line in handle:
            if line.strip():
                rows.append(dict(zip(header, line.rstrip("\n").split("\t"))))
    xsh_pin = next(row for row in rows if row["name"] == "xsh")
    inventory_summary = json.loads((INVENTORY_DIR / "summary.json").read_text(encoding="utf-8"))
    baseline = json.loads(BASELINE.read_text(encoding="utf-8"))
    protected = {
        entry["test_id"] if isinstance(entry, dict) else entry
        for entry in baseline.get("protected", [])
    }
    tests = {}
    with open(INVENTORY_DIR / "native-tests.tsv", encoding="utf-8") as handle:
        header = handle.readline().rstrip("\n").split("\t")
        for line in handle:
            if not line.strip():
                continue
            row = dict(zip(header, line.rstrip("\n").split("\t")))
            tests[row["test_id"]] = row["root"]
    by_root = {}
    for test_id, root in tests.items():
        entry = by_root.setdefault(root, {"tests": 0, "protected": 0})
        entry["tests"] += 1
        if test_id in protected:
            entry["protected"] += 1
    for entry in by_root.values():
        entry["percent"] = round(100.0 * entry["protected"] / entry["tests"], 2) if entry["tests"] else None
    summary = {
        "schema": "bxsh-fleet-surface/xsh-reference/v1",
        "checkout_pin": {
            "revision": xsh_pin["revision"],
            "tree": xsh_pin["tree"],
            "location": xsh_pin["location"],
            "xsh_files": int(xsh_pin["xsh_files"]),
        },
        "reference_source_pin": "6aa5a740ab1fb218bad6ec161c96edbfda9d99c8",
        "frozen_inventory": {
            "target_xsh_files": inventory_summary["denominators"]["files"]["total_xsh"],
            "target_tree_sha256": inventory_summary["inputs"]["source_tree"]["sha256"] if "source_tree" in inventory_summary.get("inputs", {}) else None,
            "native_test_files": inventory_summary["denominators"]["native_test_bodies"]["files"],
            "native_test_bodies": inventory_summary["denominators"]["native_test_bodies"]["total"],
            "api": inventory_summary["denominators"]["api"],
        },
        "protected_baseline": {
            "protected_total": len(protected),
            "by_root": dict(sorted(by_root.items())),
            "overall_percent": round(100.0 * len(protected) / len(tests), 2) if tests else None,
        },
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print("wrote %s" % args.out)


if __name__ == "__main__":
    main()
