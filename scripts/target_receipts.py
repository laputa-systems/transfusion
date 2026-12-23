#!/usr/bin/env python3
"""Closing/witness sets and receipt manifest for the T03b frozen baseline.

Reads the frozen target inventory and every recorded reference receipt
(sweep, core check-only, native test bodies), and writes deterministic
baseline sets under apps/bxsh/compat/reference/:

  closing-set.tsv   every inventory case or native test file with its frozen
                    class and whether it belongs to the baseline closing set
  witnesses.tsv     the minimal witness subset: one per sweep class and root,
                    every non-recorded sweep case, check-only classes, and
                    native files per root for each outcome shape
  receipts.json     manifest: counts per denominator, class breakdown,
                    closing/witness digests, pending selection rule, pins,
                    reference binary digests and every receipt file digest

Usage:
  python3 scripts/target_receipts.py build
  python3 scripts/target_receipts.py verify
  python3 scripts/target_receipts.py self-test
"""

import argparse
import json
import os
import platform
import shutil
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import oracle
import target_contract as tc
import target_runner as tr
import target_sweep as ts
import target_native as tn

REPO = Path(__file__).resolve().parent.parent
DEFAULT_INVENTORY = REPO / "apps/bxsh/compat/inventory"
DEFAULT_REFERENCE = REPO / "apps/bxsh/compat/reference"
SCRATCH_PARENT = REPO / ".work/t03b"

CLOSING_SELECTION_RULE = ts.CLOSING_SELECTION_RULE
MANIFEST_SCHEMA = "transfusion.compat.reference-baseline/v1"
CLOSING_COLUMNS = [
    "denominator", "case_id", "root", "path", "class", "closing", "named_rule", "receipt",
]
WITNESS_COLUMNS = ["denominator", "case_id", "root", "path", "why"]


def read_tsv(path):
    lines = Path(path).read_text(encoding="utf-8").splitlines()
    columns = lines[0].split("\t")
    rows = []
    for line in lines[1:]:
        if not line:
            continue
        rows.append(dict(zip(columns, line.split("\t"))))
    return rows


def native_class(by_outcome, by_disposition=None):
    parts = []
    for name in tn.OUTCOMES:
        count = by_outcome.get(name, 0)
        if count:
            parts.append("%s=%d" % (name, count))
    if by_disposition:
        blocked = by_disposition.get("host-blocked", 0)
        if blocked:
            parts.append("host-blocked=%d" % blocked)
    return ",".join(parts) if parts else "empty"


def host_blocked_reason(record):
    """Name the denied host capability behind a confinement-blocked outcome."""
    stderr = ((record.get("stderr") or {}).get("normalized_head") or "").lower()
    plus = ((record.get("stdout") or {}).get("normalized_head") or "").lower()
    text = stderr + "\n" + plus
    if "xcrun_db" in text:
        return "toolchain-xcrun-cache-denied"
    if "process-list: operation not permitted" in text:
        return "process-list-denied"
    if "sendto: operation not permitted" in text or "recvmsg: operation not permitted" in text:
        return "network-denied"
    if "fs-" in text and "operation not permitted" in text:
        return "external-write-denied"
    if "operation not permitted" in text:
        return "sandbox-denied"
    return "confinement-blocked"


def sweep_class(record):
    """Derived closing class of a sweep receipt.

    A confinement-blocked outcome is exact reference behaviour under the
    isolation policy but is not a script-semantics pass, so it gets its own
    class and never enters the closing set.
    """
    verdict = record["verdict"]
    if record.get("confinement_blocked"):
        return "host-blocked"
    return verdict


def native_shape(by_outcome):
    """Coarse outcome shape used for witness selection."""
    passed = by_outcome.get("passed", 0)
    others = sum(by_outcome.get(name, 0) for name in tn.OUTCOMES if name != "passed")
    if others == 0 and passed:
        return "all-passed"
    if passed and others:
        return "mixed"
    if others:
        return "all-non-passed"
    return "empty"


def collect(inventory_dir, reference_dir):
    """Load the inventory and receipts; return rows, witnesses and manifest."""
    inventory = Path(inventory_dir)
    reference = Path(reference_dir)
    inv_summary = json.loads((inventory / "summary.json").read_text(encoding="utf-8"))
    files_rows = read_tsv(inventory / "files.tsv")
    sweep_rows = read_tsv(inventory / "sweep.tsv")
    check_rows = read_tsv(inventory / "core-check.tsv")
    native_rows = read_tsv(inventory / "native-tests.tsv")
    category = {row["path"]: row["category"] for row in files_rows}

    sweep_dir = reference / "sweep"
    check_dir = reference / "check"
    native_dir = reference / "native"
    sweep_records = {}
    for path in sorted(sweep_dir.glob("*.jsonl")):
        for record in tr.read_records(path):
            sweep_records[record["case_id"]] = (path.name, record)
    check_records = {}
    for path in sorted(check_dir.glob("*.jsonl")):
        for record in tr.read_records(path):
            check_records[record["case_id"]] = (path.name, record)
    native_file_records = {}
    for path in sorted(native_dir.glob("*.jsonl")):
        for record in tn.read_native_records(path):
            native_file_records[record["path"]] = (path.name, record)
    native_root_verdicts = {}
    for path in sorted(native_dir.glob("*.root.json")):
        root_record = json.loads(path.read_text(encoding="utf-8"))
        native_root_verdicts[root_record["root"]] = root_record.get("verdict")

    closing_rows = []
    problems = []

    # Sweep scripts.
    for row in sorted(sweep_rows, key=lambda r: r["case_id"]):
        found = sweep_records.get(row["case_id"])
        if found is None:
            problems.append("sweep case has no receipt: %s" % row["case_id"])
            continue
        name, record = found
        if record["path"] != row["path"] or record["root"] != row["root"]:
            problems.append("sweep receipt disagrees with inventory: %s" % row["case_id"])
        klass = sweep_class(record)
        closing_rows.append({
            "denominator": "sweep-scripts", "case_id": row["case_id"], "root": row["root"],
            "path": row["path"], "class": klass,
            "closing": "yes" if klass == "recorded" else "no",
            "named_rule": record.get("named_rule") or "-", "receipt": "sweep/" + name,
        })

    # Core check-only.
    for row in sorted(check_rows, key=lambda r: r["case_id"]):
        found = check_records.get(row["case_id"])
        if found is None:
            problems.append("check case has no receipt: %s" % row["case_id"])
            continue
        name, record = found
        if record["path"] != row["path"]:
            problems.append("check receipt disagrees with inventory: %s" % row["case_id"])
        klass = record["verdict"]
        closing_rows.append({
            "denominator": "core-check-only", "case_id": row["case_id"], "root": record["root"],
            "path": row["path"], "class": klass,
            "closing": "yes" if klass == "recorded" else "no",
            "named_rule": "-", "receipt": "check/" + name,
        })

    # Native test bodies: one closing row per test file, plus per-ID coverage.
    ids_by_file = {}
    for row in native_rows:
        ids_by_file.setdefault(tn.native_file(row["test_id"]), []).append(row["test_id"])
    native_class_rows = []
    for path in sorted(ids_by_file):
        found = native_file_records.get(path)
        if found is None:
            problems.append("native file has no receipt: %s" % path)
            continue
        name, record = found
        seen = sorted(o["test_id"] for o in record["outcomes"])
        if seen != sorted(ids_by_file[path]):
            problems.append("native file receipt disagrees with inventory ID set: %s" % path)
        shape = native_shape(record["by_outcome"])
        by_disposition = record.get("by_disposition", {})
        parent_verdict = native_root_verdicts.get(record["root"])
        native_class_rows.append({
            "denominator": "native-test-body", "case_id": "native/" + path, "root": record["root"],
            "path": path, "class": native_class(record["by_outcome"], by_disposition), "shape": shape,
            "outcomes": record["outcomes"], "by_outcome": record["by_outcome"],
            "by_disposition": by_disposition, "receipt": "native/" + name,
        })
        closing_rows.append({
            "denominator": "native-test-body", "case_id": "native/" + path, "root": record["root"],
            "path": path, "class": native_class(record["by_outcome"], by_disposition),
            "closing": "yes" if parent_verdict in ("recorded", "recorded-with-skips") else "no",
            "named_rule": "-", "receipt": "native/" + name,
        })
    for case_id in sorted(set(sweep_records) - {row["case_id"] for row in sweep_rows}):
        problems.append("sweep receipt not in inventory: %s" % case_id)
    for case_id in sorted(set(check_records) - {row["case_id"] for row in check_rows}):
        problems.append("check receipt not in inventory: %s" % case_id)
    for path in sorted(set(native_file_records) - set(ids_by_file)):
        problems.append("native receipt not in inventory: %s" % path)

    # Witness selection (deterministic).
    witnesses = []

    def add_witness(denominator, case_id, root, path, why):
        key = (denominator, case_id)
        if any((w["denominator"], w["case_id"]) == key for w in witnesses):
            return
        witnesses.append({"denominator": denominator, "case_id": case_id, "root": root,
                          "path": path, "why": why})

    sweep_seen_class = {}
    for row in closing_rows:
        if row["denominator"] != "sweep-scripts":
            continue
        key = (row["root"], row["class"], row["named_rule"])
        if key in sweep_seen_class:
            continue
        sweep_seen_class[key] = row["case_id"]
    for (root, klass, rule), case_id in sorted(sweep_seen_class.items()):
        row = next(r for r in closing_rows if r["case_id"] == case_id)
        why = "sweep root=%s class=%s" % (root, klass)
        if rule != "-":
            why += " rule=%s" % rule
        add_witness("sweep-scripts", case_id, row["root"], row["path"], why)
    # Every non-closing sweep case is a witness: it is the class a candidate
    # must never silently turn into a pass.
    host_blocked = []
    for row in closing_rows:
        if row["denominator"] != "sweep-scripts" or row["class"] == "recorded":
            continue
        why = "non-closing witness class=%s" % row["class"]
        if row["class"] == "host-blocked":
            record = sweep_records[row["case_id"]][1]
            reason = host_blocked_reason(record)
            why += " reason=%s exit=%s" % (reason, record.get("exit"))
            host_blocked.append({"case_id": row["case_id"], "root": row["root"],
                                 "path": row["path"], "reason": reason,
                                 "exit": record.get("exit")})
        add_witness("sweep-scripts", row["case_id"], row["root"], row["path"], why)

    for cat in sorted({category.get(row["path"], "other") for row in check_rows}):
        members = sorted(row["case_id"] for row in check_rows
                         if category.get(row["path"], "other") == cat)
        if not members:
            continue
        for pick, note in ((members[0], "first"), (members[-1], "last")):
            row = next(r for r in closing_rows if r["case_id"] == pick)
            add_witness("core-check-only", pick, "core", row["path"],
                        "check-only category=%s (%s)" % (cat, note))

    for root in sorted({row["root"] for row in native_class_rows}):
        members = [row for row in native_class_rows if row["root"] == root]
        for shape in ("all-passed", "mixed", "all-non-passed"):
            matching = sorted((row for row in members if row["shape"] == shape),
                              key=lambda row: row["case_id"])
            if matching:
                pick = matching[0]
                add_witness("native-test-body", pick["case_id"], pick["root"], pick["path"],
                            "native root=%s shape=%s" % (root, shape))
        smallest = sorted(members, key=lambda row: (len(row["outcomes"]), row["path"]))[0]
        add_witness("native-test-body", smallest["case_id"], smallest["root"], smallest["path"],
                    "native root=%s smallest file (%d ids)" % (root, len(smallest["outcomes"])))
        blocked_members = sorted((row for row in members
                                  if row["by_disposition"].get("host-blocked", 0)),
                                 key=lambda row: row["case_id"])
        if blocked_members:
            pick = blocked_members[0]
            add_witness("native-test-body", pick["case_id"], pick["root"], pick["path"],
                        "native root=%s host-blocked=%d" % (root, pick["by_disposition"]["host-blocked"]))

    # Overview numbers.
    def counts(rows, key="class"):
        return dict(sorted(Counter(row[key] for row in rows).items()))

    sweep_only = [r for r in closing_rows if r["denominator"] == "sweep-scripts"]
    check_only = [r for r in closing_rows if r["denominator"] == "core-check-only"]
    write_outputs = None
    manifest = {
        "schema": MANIFEST_SCHEMA,
        "generated_by": "scripts/target_receipts.py",
        "scope": {
            "ratchet": "macos-arm64",
            "note": "Frozen native macOS arm64 reference baseline. Linux outcomes from BPOZ are "
                    "context only and are not inherited; no Linux parity is claimed.",
        },
        "host": {
            "system": platform.system(), "release": platform.release(),
            "machine": platform.machine(), "python": platform.python_version(),
        },
        "pins": inv_summary["pins"],
        "reference": inv_summary["inputs"]["reference"],
        "closing_set_rule": {
            "closing": "every case with a frozen recorded reference outcome (" + CLOSING_SELECTION_RULE + ")",
            "pending": CLOSING_SELECTION_RULE,
        },
        "inventory": {
            "summary_sha256": oracle.sha256_file(inventory / "summary.json"),
            "files_tsv_sha256": oracle.sha256_file(inventory / "files.tsv"),
            "sweep_tsv_sha256": oracle.sha256_file(inventory / "sweep.tsv"),
            "core_check_tsv_sha256": oracle.sha256_file(inventory / "core-check.tsv"),
            "native_tests_tsv_sha256": oracle.sha256_file(inventory / "native-tests.tsv"),
            "files": {
                "total_xsh": inv_summary["denominators"]["files"]["total_xsh"],
                "every_xsh_file_has_disposition": all(row.get("disposition") for row in files_rows),
                "by_kind": inv_summary["denominators"]["files"]["by_kind"],
                "by_disposition": inv_summary["denominators"]["files"]["by_disposition"],
            },
        },
        "denominators": {
            "sweep-scripts": {
                "inventory_total": len(sweep_rows),
                "summary": {
                    "total": len(sweep_rows),
                    "recorded": sum(1 for row in sweep_rows
                                    if sweep_records.get(row["case_id"], (None, {}))[1]
                                    .get("verdict") == "recorded"),
                    "classified": len(sweep_only),
                    "closing": sum(1 for r in sweep_only if r["closing"] == "yes"),
                    "host_blocked": sum(1 for r in sweep_only if r["class"] == "host-blocked"),
                    "unsupported": sum(1 for r in sweep_only if r["class"] == "unmeasured"),
                    "unrun": len(sweep_rows) - len(sweep_only),
                    "timed_out": sum(1 for r in sweep_only
                                     if sweep_records[r["case_id"]][1].get("termination", {})
                                     .get("kind") == "timeout"),
                },
                "cases": len(sweep_only),
                "by_class": counts(sweep_only),
                "by_root": dict(sorted(Counter(r["root"] for r in sweep_only).items())),
                "by_root_class": dict(sorted(Counter("%s|%s" % (r["root"], r["class"])
                                                     for r in sweep_only).items())),
                "named_rules": dict(sorted(Counter(r["named_rule"] for r in sweep_only
                                                   if r["named_rule"] != "-").items())),
                "closing": sum(1 for r in sweep_only if r["closing"] == "yes"),
                "pending": len(sweep_rows) - len(sweep_only),
                "by_verdict": dict(sorted(Counter(
                    sweep_records[r["case_id"]][1]["verdict"] for r in sweep_only).items())),
                "host_blocked": {
                    "count": len(host_blocked),
                    "by_reason": dict(sorted(Counter(h["reason"] for h in host_blocked).items())),
                    "cases": sorted(host_blocked, key=lambda h: h["case_id"]),
                },
            },
            "core-check-only": {
                "inventory_total": len(check_rows),
                "summary": {
                    "total": len(check_rows),
                    "recorded": sum(1 for r in check_only if r["class"] == "recorded"),
                    "classified": len(check_only),
                    "closing": sum(1 for r in check_only if r["closing"] == "yes"),
                    "host_blocked": 0,
                    "unsupported": 0,
                    "unrun": len(check_rows) - len(check_only),
                    "timed_out": sum(1 for r in check_only
                                     if check_records[r["case_id"]][1].get("termination", {})
                                     .get("kind") == "timeout"),
                },
                "cases": len(check_only),
                "by_class": counts(check_only),
                "by_category": dict(sorted(Counter(category.get(r["path"], "other")
                                                   for r in check_only).items())),
                "closing": sum(1 for r in check_only if r["closing"] == "yes"),
                "pending": len(check_rows) - len(check_only),
            },
            "native-test-body": {
                "inventory_ids": len(native_rows),
                "summary": {
                    "total": len(native_rows),
                    "files": len(native_class_rows),
                    "recorded": sum(len(r["outcomes"]) for r in native_class_rows),
                    "classified": sum(len(r["outcomes"]) for r in native_class_rows),
                    "closing_files": sum(1 for r in closing_rows
                                         if r["denominator"] == "native-test-body"
                                         and r["closing"] == "yes"),
                    "passed": sum(r["by_outcome"].get("passed", 0) for r in native_class_rows),
                    "skipped": sum(r["by_outcome"].get("skipped", 0) for r in native_class_rows),
                    "failed": sum(r["by_outcome"].get("failed", 0) for r in native_class_rows),
                    "host_blocked": sum(r["by_disposition"].get("host-blocked", 0)
                                        for r in native_class_rows),
                    "timed_out": sum(r["by_outcome"].get("timed_out", 0) for r in native_class_rows),
                    "cancelled": sum(r["by_outcome"].get("cancelled", 0) for r in native_class_rows),
                    "not_executed": sum(r["by_outcome"].get("not_executed", 0)
                                        for r in native_class_rows),
                    "unsupported": 0,
                    "unrun": len(native_rows) - sum(len(r["outcomes"]) for r in native_class_rows),
                },
                "files": len(native_class_rows),
                "by_root": {
                    root: {
                        "files": len([r for r in native_class_rows if r["root"] == root]),
                        "ids": sum(len(r["outcomes"]) for r in native_class_rows if r["root"] == root),
                        "root_verdict": native_root_verdicts.get(root),
                        "by_outcome": dict(sorted(Counter(
                            o["outcome"] for r in native_class_rows if r["root"] == root
                            for o in r["outcomes"]).items())),
                        "by_disposition": dict(sorted(Counter(
                            o.get("disposition", o["outcome"])
                            for r in native_class_rows if r["root"] == root
                            for o in r["outcomes"]).items())),
                        "host_blocked_by_reason": dict(sorted(Counter(
                            o.get("blocked_reason", "?")
                            for r in native_class_rows if r["root"] == root
                            for o in r["outcomes"]
                            if o.get("disposition") == "host-blocked").items())),
                        "by_shape": dict(sorted(Counter(
                            r["shape"] for r in native_class_rows if r["root"] == root).items())),
                    } for root in sorted({r["root"] for r in native_class_rows})
                },
                "by_disposition": dict(sorted(Counter(
                    o.get("disposition", o["outcome"])
                    for r in native_class_rows for o in r["outcomes"]).items())),
                "host_blocked": {
                    "count": sum(1 for r in native_class_rows for o in r["outcomes"]
                                 if o.get("disposition") == "host-blocked"),
                    "by_reason": dict(sorted(Counter(
                        o.get("blocked_reason", "?")
                        for r in native_class_rows for o in r["outcomes"]
                        if o.get("disposition") == "host-blocked").items())),
                },
                "closing": sum(1 for r in closing_rows
                               if r["denominator"] == "native-test-body" and r["closing"] == "yes"),
                "pending": len(ids_by_file) - len(native_class_rows),
            },
        },
        "disposition_vocabulary": {
            "recorded": "frozen reference receipt captured under confinement; includes host-blocked sweeps",
            "closing": "recorded case/file in the frozen baseline closing set",
            "host_blocked": "confinement denied a host capability; recorded, never passed or promoted",
            "unsupported": "named unmeasured sweep case; no paired reference outcome (never a pass)",
            "unrun": "listed in pending.tsv, not yet recorded; none in this frozen baseline",
            "timed_out": "recorded timeout outcome; never promoted to a pass or to failed",
        },
        "closing_set_counts": {
            "rows": len(closing_rows),
            "closing_yes": sum(1 for r in closing_rows if r["closing"] == "yes"),
            "closing_no": sum(1 for r in closing_rows if r["closing"] == "no"),
            "by_denominator": dict(sorted(Counter(r["denominator"] for r in closing_rows).items())),
        },
        "witnesses": {"rows": len(witnesses),
                      "by_denominator": dict(sorted(Counter(w["denominator"] for w in witnesses).items()))},
        "problems": problems,
    }
    return closing_rows, witnesses, manifest, problems


def write_tsv(path, columns, rows):
    lines = ["\t".join(columns)]
    for row in rows:
        lines.append("\t".join(str(row.get(col, "")).replace("\t", " ").replace("\n", " ")
                               for col in columns))
    data = ("\n".join(lines) + "\n").encode("utf-8")
    path.write_bytes(data)
    return {"sha256": oracle.sha256_bytes(data), "bytes": len(data), "rows": len(rows)}


def receipt_digests(reference_dir):
    reference = Path(reference_dir)
    outputs = {}
    for sub in ("sweep", "check", "native"):
        directory = reference / sub
        if not directory.is_dir():
            continue
        for path in sorted(directory.iterdir()):
            if not path.is_file():
                continue
            data = path.read_bytes()
            outputs["%s/%s" % (sub, path.name)] = {
                "sha256": oracle.sha256_bytes(data),
                "bytes": len(data),
            }
    return outputs


def build(inventory_dir, reference_dir, out_dir=None):
    reference = Path(reference_dir)
    out = Path(out_dir) if out_dir else reference
    closing_rows, witnesses, manifest, problems = collect(inventory_dir, reference)
    if problems:
        raise SystemExit("receipts do not line up with the inventory:\n  " + "\n  ".join(problems))
    out.mkdir(parents=True, exist_ok=True)
    outputs = {}
    outputs["closing-set.tsv"] = write_tsv(out / "closing-set.tsv", CLOSING_COLUMNS, closing_rows)
    outputs["witnesses.tsv"] = write_tsv(out / "witnesses.tsv", WITNESS_COLUMNS, witnesses)
    manifest["outputs"] = {"closing-set.tsv": outputs["closing-set.tsv"],
                           "witnesses.tsv": outputs["witnesses.tsv"]}
    manifest["receipts"] = receipt_digests(reference)
    # Summaries of the three receipt directories.
    for sub in ("sweep", "check", "native"):
        path = reference / sub / "summary.json"
        if path.exists():
            manifest.setdefault("receipt_summaries", {})["%s/summary.json" % sub] = {
                "sha256": oracle.sha256_file(path),
                "bytes": path.stat().st_size,
            }
    text = json.dumps(manifest, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    (out / "receipts.json").write_text(text, encoding="utf-8")
    return manifest


def compare_outputs(expected_dir, actual_dir):
    differences = []
    for name in ("closing-set.tsv", "witnesses.tsv", "receipts.json"):
        a = Path(expected_dir) / name
        b = Path(actual_dir) / name
        if not b.exists():
            differences.append("%s: missing from rebuilt output" % name)
            continue
        if a.read_bytes() != b.read_bytes():
            differences.append("%s: bytes differ (baseline sha256 %s, rebuilt %s)"
                               % (name, oracle.sha256_bytes(a.read_bytes()),
                                  oracle.sha256_bytes(b.read_bytes())))
    return differences


def cmd_build(args):
    manifest = build(args.inventory, args.reference_dir, args.out_dir)
    print(json.dumps({
        "closing_rows": manifest["closing_set_counts"]["rows"],
        "closing_yes": manifest["closing_set_counts"]["closing_yes"],
        "witness_rows": manifest["witnesses"]["rows"],
        "denominators": {name: {k: v for k, v in info.items()
                                if k in ("cases", "files", "closing", "pending", "by_class", "inventory_total")}
                         for name, info in manifest["denominators"].items()},
        "outputs": manifest["outputs"],
    }, indent=2, sort_keys=True))
    return 0


def cmd_verify(args):
    SCRATCH_PARENT.mkdir(parents=True, exist_ok=True)
    scratch = Path(tempfile.mkdtemp(prefix="receipts-verify-", dir=str(SCRATCH_PARENT)))
    try:
        closing_rows, witnesses, manifest, problems = collect(args.inventory, args.reference_dir)
        rebuilt = {}
        rebuilt["closing-set.tsv"] = write_tsv(scratch / "closing-set.tsv", CLOSING_COLUMNS, closing_rows)
        rebuilt["witnesses.tsv"] = write_tsv(scratch / "witnesses.tsv", WITNESS_COLUMNS, witnesses)
        manifest["outputs"] = rebuilt
        manifest["receipts"] = receipt_digests(args.reference_dir)
        for sub in ("sweep", "check", "native"):
            path = Path(args.reference_dir) / sub / "summary.json"
            if path.exists():
                manifest.setdefault("receipt_summaries", {})["%s/summary.json" % sub] = {
                    "sha256": oracle.sha256_file(path),
                    "bytes": path.stat().st_size,
                }
        (scratch / "receipts.json").write_text(
            json.dumps(manifest, indent=2, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8")
        differences = problems + compare_outputs(args.reference_dir, scratch)
        # Receipt digests recorded in the baseline manifest must match the
        # files on disk right now.
        stored = json.loads((Path(args.reference_dir) / "receipts.json").read_text(encoding="utf-8"))
        if stored.get("schema") != MANIFEST_SCHEMA:
            differences.append("receipts.json schema %r" % stored.get("schema"))
        if stored != json.loads((scratch / "receipts.json").read_text(encoding="utf-8")):
            differences.append("receipts.json differs from rebuilt manifest")
        for row in closing_rows:
            if row["closing"] == "yes" and row["class"] == "unmeasured":
                differences.append("%s: unmeasured case marked closing" % row["case_id"])
        result = {
            "schema": "transfusion.compat.reference-baseline-verify/v1",
            "reference_dir": oracle.repo_rel(args.reference_dir),
            "closing_rows": len(closing_rows),
            "witness_rows": len(witnesses),
            "problems": differences[:40],
            "problem_count": len(differences),
            "pass": not differences,
        }
        print(json.dumps(result, indent=2, sort_keys=True))
        return 0 if not differences else 1
    finally:
        shutil.rmtree(scratch, ignore_errors=True)


def run_verify(reference_dir, inventory):
    proc = subprocess.run(
        [sys.executable, str(Path(__file__).resolve()), "verify",
         "--inventory", str(inventory), "--reference-dir", str(reference_dir)],
        capture_output=True, text=True,
    )
    try:
        details = json.loads(proc.stdout) if proc.stdout.strip() else {"problems": [proc.stderr]}
    except ValueError:
        details = {"problems": [proc.stdout + proc.stderr]}
    return proc.returncode, details


def cmd_self_test(args):
    """Negative controls: a tampered receipt or manifest must fail verify."""
    SCRATCH_PARENT.mkdir(parents=True, exist_ok=True)
    scratch = Path(tempfile.mkdtemp(prefix="receipts-self-test-", dir=str(SCRATCH_PARENT)))
    controls = []
    try:
        reference = Path(args.reference_dir).resolve()
        # Green control: an untouched copy verifies.
        copy_dir = scratch / "reference-copy"
        shutil.copytree(reference, copy_dir)
        code, details = run_verify(copy_dir, args.inventory)
        controls.append({
            "control": "receipts/unmutated-copy", "expect": "verify passes",
            "passed": code == 0 and details.get("pass") is True,
            "problems": details.get("problems", [])[:3],
        })

        def mutated(label, mutate):
            target = scratch / ("reference-" + label)
            shutil.copytree(reference, target)
            mutate(target)
            code, details = run_verify(target, args.inventory)
            controls.append({
                "control": "receipts/" + label, "expect": "verify fails",
                "passed": code != 0 and details.get("pass") is not True,
                "returncode": code, "problems": details.get("problems", [])[:3],
            })

        def tamper_record(target):
            path = target / "sweep" / "tests__xsh.jsonl"
            lines = path.read_text(encoding="utf-8").splitlines()
            record = json.loads(lines[0])
            record["exit"] = 0 if record.get("exit") != 0 else 1
            lines[0] = json.dumps(record, sort_keys=True, ensure_ascii=False)
            path.write_text("\n".join(lines) + "\n", encoding="utf-8")

        def drop_record(target):
            path = target / "sweep" / "tests__xsh.jsonl"
            lines = path.read_text(encoding="utf-8").splitlines()
            path.write_text("\n".join(lines[1:]) + "\n", encoding="utf-8")

        def tamper_native_outcome(target):
            path = target / "native" / "tests__xsh.jsonl"
            lines = path.read_text(encoding="utf-8").splitlines()
            record = json.loads(lines[0])
            for entry in record["outcomes"]:
                if entry["outcome"] == "passed":
                    entry["outcome"] = "failed"
                    break
            lines[0] = json.dumps(record, sort_keys=True, ensure_ascii=False)
            path.write_text("\n".join(lines) + "\n", encoding="utf-8")

        def promote_unmeasured(target):
            path = target / "sweep" / "docs__snippets.jsonl"
            lines = path.read_text(encoding="utf-8").splitlines()
            for index, line in enumerate(lines):
                record = json.loads(line)
                if record["verdict"] == "unmeasured":
                    record["verdict"] = "recorded"
                    record["termination"] = {"kind": "exit", "value": 0}
                    lines[index] = json.dumps(record, sort_keys=True, ensure_ascii=False)
                    break
            path.write_text("\n".join(lines) + "\n", encoding="utf-8")

        def promote_host_blocked(target):
            path = target / "native" / "core__tests.jsonl"
            lines = path.read_text(encoding="utf-8").splitlines()
            changed = False
            for index, line in enumerate(lines):
                record = json.loads(line)
                for entry in record["outcomes"]:
                    host_blocked = (entry.get("disposition") == "host-blocked"
                                    or ("disposition" not in entry and "blocked_reason" in entry))
                    if host_blocked:
                        entry["disposition"] = "passed"
                        changed = True
                        break
                if changed:
                    lines[index] = json.dumps(record, sort_keys=True, ensure_ascii=False)
                    break
            if not changed:
                raise SystemExit("no host-blocked outcome to promote in core/tests receipts")
            path.write_text("\n".join(lines) + "\n", encoding="utf-8")

        def tamper_manifest(target):
            path = target / "receipts.json"
            data = json.loads(path.read_text(encoding="utf-8"))
            data["outputs"]["closing-set.tsv"]["sha256"] = "0" * 64
            path.write_text(json.dumps(data, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
                            encoding="utf-8")

        mutated("tampered-sweep-exit", tamper_record)
        mutated("dropped-sweep-record", drop_record)
        mutated("tampered-native-outcome", tamper_native_outcome)
        mutated("promoted-unmeasured-to-recorded", promote_unmeasured)
        mutated("promoted-host-blocked-to-passed", promote_host_blocked)
        mutated("tampered-manifest-digest", tamper_manifest)
    finally:
        if not args.keep:
            shutil.rmtree(scratch, ignore_errors=True)
    report = {
        "schema": "transfusion.compat.reference-baseline-negative-controls/v1",
        "reference_dir": oracle.repo_rel(args.reference_dir),
        "controls": controls,
        "pass": all(control["passed"] for control in controls),
    }
    text = json.dumps(report, indent=2, sort_keys=True) + "\n"
    if args.report:
        Path(args.report).write_text(text, encoding="utf-8")
    print(json.dumps({"controls": [{"control": c["control"], "expect": c["expect"], "passed": c["passed"]}
                                   for c in controls], "pass": report["pass"]}, indent=2))
    return 0 if report["pass"] else 1


def main(argv=None):
    parser = argparse.ArgumentParser(description="Closing/witness sets and manifest for T03b (TRF-35)")
    sub = parser.add_subparsers(dest="command", required=True)
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--inventory", default=str(DEFAULT_INVENTORY))
    common.add_argument("--reference-dir", default=str(DEFAULT_REFERENCE))
    p = sub.add_parser("build", parents=[common])
    p.add_argument("--out-dir", default=None)
    p.set_defaults(func=cmd_build)
    p = sub.add_parser("verify", parents=[common])
    p.set_defaults(func=cmd_verify)
    p = sub.add_parser("self-test", parents=[common])
    p.add_argument("--report", default=None)
    p.add_argument("--keep", action="store_true")
    p.set_defaults(func=cmd_self_test)
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
