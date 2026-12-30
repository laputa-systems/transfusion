#!/usr/bin/env python3
"""Re-express a frontier run's `protected` block against the current baseline.

The ratchet pair da5c (runs 53-54) ran while the baseline still protected 13,181
ids; the ratchet then promoted the baseline to 13,332. The TRF-41 promotion
receipts (run-39/run-40) are the same two runs re-expressed against the new
baseline: the rows are unchanged and the protected block is recomputed exactly
as `scripts/frontier.py run --baseline <baseline>` computes it (in-scope ids
from the baseline, each compared with expected_entry_matches against the
matched map derived from the rows).

usage: rescore_protected.py <run-dir> <out-dir> <baseline.json> [<baseline-name>]
"""
import importlib.util
import json
import pathlib
import sys

REPO = pathlib.Path(__file__).resolve().parents[3]


def load_frontier():
    spec = importlib.util.spec_from_file_location("frontier", REPO / "scripts/frontier.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main():
    run_dir, out_dir, baseline_path = (pathlib.Path(p).resolve() for p in sys.argv[1:4])
    baseline_name = sys.argv[4] if len(sys.argv) > 4 else "apps/bxsh/compat/frontier/baseline.json"
    fr = load_frontier()
    baseline = fr.load_baseline(str(baseline_path))
    protected_map = baseline["protected_map"]

    run = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
    rows = fr.read_rows(run_dir / "frontier.tsv")
    reference = fr.load_reference(REPO / "apps/bxsh/compat/reference/native")
    selected = {row["test_id"] for row in rows}
    matched_map = {}
    for row in rows:
        if row["verdict"] == "match":
            matched_map[row["test_id"]] = fr.matched_entry(reference["by_id"][row["test_id"]], row)

    in_scope = [test_id for test_id in protected_map if test_id in selected]
    regressions = []
    for test_id in in_scope:
        if not fr.expected_entry_matches(protected_map[test_id], matched_map.get(test_id)):
            regressions.append(test_id)
    previous = run.get("protected")
    run["protected"] = {
        "baseline": baseline_name,
        "count": len(protected_map),
        "in_scope": len(in_scope),
        "matched": len(in_scope) - len(regressions),
        "regressed": sorted(regressions),
        "out_of_scope": len(protected_map) - len(in_scope),
    }
    run["protected_rescore"] = {
        "receipt": "receipts/frontier/flake-recheck-da5c/README.md",
        "baseline": baseline_name,
        "baseline_sha256": fr.sha256_file(baseline_path),
        "previous": previous,
    }
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "run.json").write_text(json.dumps(run, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    data = (run_dir / "frontier.tsv").read_bytes()
    (out_dir / "frontier.tsv").write_bytes(data)
    print(json.dumps({"out": str(out_dir), "protected": run["protected"]}, indent=2))


if __name__ == "__main__":
    main()
