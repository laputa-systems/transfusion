#!/usr/bin/env python3
"""Capture the pinned reference API inventory and per-item effects/tags.

Runs the pinned reference `xsht api` only (no network) against the canonical
item list from apps/bxsh/compat/inventory/api-items.tsv. Records the pinned
6aa5a740 summary and, separately, the master 2be6974b1 counts reported by the
XSH captain (reported, not measured offline).
"""

import argparse
import gzip
import json
import subprocess
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
INVENTORY_ITEMS = HERE.parent / "inventory" / "api-items.tsv"
MASTER_REPORT = {
    "source": "XSH captain report (b559b4e3, 2026-12-26T14:28Z); not measured offline",
    "revision": "2be6974b1",
    "standard_modules": 45,
    "module_functions": 570,
    "methods": 299,
    "standard_records": 111,
    "new_apis_reported": [
        "Path.name_bytes",
        "Path.basename_bytes",
        "Path.ext_bytes",
        "Path.ext_bytes_or",
        "Path.with_ext_bytes",
        "FsEntry.name_bytes",
        "bytes.read_le",
        "bytes.read_be",
        "bytes.read_signed",
        "bytes.with_le",
        "bytes.with_be",
        "bytes.with_bytes",
        "dense scalar list storage",
    ],
}


def canonical_method(row_id):
    if row_id.startswith("Path methods."):
        return "Path." + row_id[len("Path methods."):]
    if row_id.startswith("Path constructor."):
        return "Path." + row_id[len("Path constructor."):]
    return row_id


def load_items(path):
    items = []
    with open(path, encoding="utf-8") as handle:
        header = handle.readline().rstrip("\n").split("\t")
        for line in handle:
            if not line.strip():
                continue
            row = dict(zip(header, line.rstrip("\n").split("\t")))
            kind = row["kind"]
            if kind == "module":
                items.append(("module." + row["id"], "module:" + row["id"]))
            elif kind == "module-function":
                module, name = row["id"].split(".", 1)
                items.append(("module." + row["id"], "api:" + row["id"]))
            elif kind == "method":
                canon = canonical_method(row["id"])
                items.append(("method." + canon, "method:" + canon))
            elif kind == "record":
                items.append(("record." + row["id"], "record:" + row["id"]))
            elif kind == "language-item":
                items.append(("language." + row["id"], "language:" + row["id"]))
    return items


def run_queries(xsht, selectors):
    with tempfile.NamedTemporaryFile("w", suffix=".queries", delete=False) as handle:
        for selector in selectors:
            handle.write(selector + "\n")
        query_path = Path(handle.name)
    try:
        proc = subprocess.run(
            [str(xsht), "api", "--format", "jsonl", "--query-file", str(query_path)],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        rows = []
        for line in proc.stdout.decode("utf-8", "replace").splitlines():
            if not line.strip():
                continue
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError:
                continue
        return rows, proc.returncode, proc.stderr.decode("utf-8", "replace")
    finally:
        query_path.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--ref-xsht", type=Path, required=True)
    parser.add_argument("--out", type=Path, default=HERE / "results")
    parser.add_argument("--items", type=Path, default=INVENTORY_ITEMS)
    parser.add_argument("--batch", type=int, default=120)
    args = parser.parse_args()
    out_dir = args.out.resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    xsht = args.ref_xsht.resolve()
    summary_proc = subprocess.run(
        [str(xsht), "api", "summary", "--format", "jsonl"],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=True,
    )
    summary = json.loads(summary_proc.stdout.decode())
    (out_dir / "api-summary-pinned.json").write_text(
        json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    items = load_items(args.items)
    lookup = {}
    queryable = []
    for item_id, selector in items:
        if " " in selector or "->" in selector:
            lookup[item_id] = {
                "api_id": item_id,
                "query": selector,
                "status": "unqueryable-selector",
                "kind": "",
                "effects": [],
                "tags": [],
                "summary": "",
            }
        else:
            queryable.append((item_id, selector))
    for start in range(0, len(queryable), args.batch):
        batch = queryable[start:start + args.batch]
        rows, code, err = run_queries(xsht, [selector for _, selector in batch])
        if code != 0:
            for item_id, selector in batch:
                one, one_code, one_err = run_queries(xsht, [selector])
                if one_code != 0:
                    lookup[item_id] = {
                        "api_id": item_id,
                        "query": selector,
                        "status": "query-error",
                        "kind": "",
                        "effects": [],
                        "tags": [],
                        "summary": one_err[:160],
                    }
                else:
                    row = one[0] if one else {}
                    matches = row.get("matches") or []
                    match = matches[0] if matches else {}
                    lookup[item_id] = {
                        "api_id": item_id,
                        "query": selector,
                        "status": row.get("status", "missing"),
                        "kind": match.get("kind", ""),
                        "effects": match.get("effects", []),
                        "tags": match.get("tags", []),
                        "summary": match.get("summary", "")[:240] if match.get("summary") else "",
                    }
            continue
        by_query = {row.get("query"): row for row in rows if isinstance(row, dict)}
        for item_id, selector in batch:
            row = by_query.get(selector, {})
            matches = row.get("matches") or []
            match = matches[0] if matches else {}
            lookup[item_id] = {
                "api_id": item_id,
                "query": selector,
                "status": row.get("status", "missing"),
                "kind": match.get("kind", ""),
                "effects": match.get("effects", []),
                "tags": match.get("tags", []),
                "summary": match.get("summary", "")[:240] if match.get("summary") else "",
            }
        print("queried %d/%d items" % (min(start + args.batch, len(queryable)), len(queryable)))
    with gzip.open(out_dir / "api-inventory.jsonl.gz", "wt", encoding="utf-8") as handle:
        for item_id in sorted(lookup):
            handle.write(json.dumps(lookup[item_id], sort_keys=True, separators=(",", ":")) + "\n")
    counts = {}
    for row in lookup.values():
        counts[row["status"]] = counts.get(row["status"], 0) + 1
    meta = {
        "schema": "bxsh-fleet-surface/api-inventory/v1",
        "reference_revision": "6aa5a740ab1fb218bad6ec161c96edbfda9d99c8",
        "pinned_summary": {
            key: summary.get(key)
            for key in (
                "standard_modules",
                "module_functions",
                "module_overloads",
                "method_receiver_count",
                "methods",
                "method_overloads",
                "standard_records",
                "language_reference_items",
                "total_queryable_items",
                "documented_items",
            )
        },
        "master_report": MASTER_REPORT,
        "items_queried": len(lookup),
        "query_status": counts,
    }
    (out_dir / "api-inventory-summary.json").write_text(
        json.dumps(meta, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    print("wrote %s (%d items, status %s)" % (out_dir, len(lookup), counts))


if __name__ == "__main__":
    main()
