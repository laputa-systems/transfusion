#!/usr/bin/env python3
"""Write the frozen target inventory of this host for T03b (TRF-35).

Reads the extracted pinned target source tree (default .work/xsh-ref) and the
pinned reference xsht, and writes deterministic machine-readable inventories
under apps/bxsh/compat/inventory/:

  files.tsv             every target .xsh file, its primary kind, disposition,
                        case IDs and exclusion reason
  sweep.tsv             the BPOZ-contract sweep case set (top-level scripts)
  core-check.tsv        core commands and libraries checked, never run
  native-tests.tsv      every native test ID discovered by xsht test
  excluded.tsv          every .xsh file omitted from those case sets, with
                        an explicit disposition and reason
  xsht.tsv              xsht subcommands at the frozen target
  api-summary.jsonl     xsht api summary --format jsonl (raw)
  api-items.tsv         modules, functions, methods, records, language items
  summary.json          denominators, dispositions, inputs and output digests
  README.md             layout and commands

Usage:
  python3 scripts/target_inventory.py build \
      --source .work/xsh-ref --reference-dir .work/ref \
      --out-dir apps/bxsh/compat/inventory
  python3 scripts/target_inventory.py verify \
      --source .work/xsh-ref --reference-dir .work/ref \
      --inventory-dir apps/bxsh/compat/inventory
"""

import argparse
import json
import os
import re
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

REPO = Path(__file__).resolve().parent.parent
PINS_PATH = REPO / "apps/bxsh/compat/pins.json"
DEFAULT_SOURCE = REPO / ".work/xsh-ref"
DEFAULT_REFERENCE_DIR = REPO / ".work/ref"
DEFAULT_OUT = REPO / "apps/bxsh/compat/inventory"
SCRATCH = REPO / ".work/t03b/inventory-scratch"


def scratch_env(binary_dir):
    for name in ("home", "tmp"):
        directory = SCRATCH / name
        directory.mkdir(parents=True, exist_ok=True)
    env = {
        "PATH": str(Path(binary_dir).resolve()) + ":" + tc.SYSTEM_PATH,
        "HOME": str(SCRATCH / "home"),
        "TMPDIR": str(SCRATCH / "tmp"),
        "LANG": "C.UTF-8",
        "LC_ALL": "C.UTF-8",
        "XSH_PREPARED_CACHE": "off",
    }
    return env


def run_tool(binary, argv, cwd, timeout=300):
    proc = subprocess.run(
        [str(binary)] + list(argv),
        cwd=str(cwd),
        env=scratch_env(binary.parent),
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        timeout=timeout,
    )
    return proc.returncode, proc.stdout, proc.stderr


def tree_digest(tree):
    entries = []
    for path in sorted(tree.paths):
        if path in tree.symlinks:
            entries.append([path, "symlink", tree.symlinks[path]])
        else:
            entries.append([path, "file", "%04o" % (tree.mode(path)[1]),
                            oracle.sha256_bytes(tree.read(path))])
    return oracle.sha256_bytes(oracle.canonical_json(entries)), entries


def discover_native_tests(xsht, source):
    code, stdout, stderr = run_tool(xsht, ["test", "--list-json"], source)
    if code != 0:
        raise SystemExit("xsht test --list-json failed (%d): %s" % (code, stderr.decode("utf-8", "replace")[:500]))
    try:
        ids = json.loads(stdout.decode("utf-8"))
    except ValueError as exc:
        raise SystemExit("xsht test --list-json did not return JSON: %s" % exc)
    if not isinstance(ids, list) or not all(isinstance(item, str) for item in ids):
        raise SystemExit("xsht test --list-json did not return a JSON string array")
    if len(set(ids)) != len(ids):
        raise SystemExit("xsht test --list-json returned duplicate test IDs")
    record = {
        "argv": ["xsht", "test", "--list-json"],
        "exit": code,
        "stdout_bytes": len(stdout),
        "stdout_sha256": oracle.sha256_bytes(stdout),
        "stderr_bytes": len(stderr),
        "stderr_sha256": oracle.sha256_bytes(stderr),
        "count": len(ids),
    }
    return ids, record


def parse_xsht_commands(help_text):
    rows = []
    in_reference = False
    for line in help_text.splitlines():
        if line.strip() == "Command reference:":
            in_reference = True
            continue
        if not in_reference:
            continue
        if not line.strip():
            continue
        match = re.match(r"^([a-z][a-z0-9-]*) \u2014 (.+)$", line)
        if match:
            rows.append((match.group(1), match.group(2).strip()))
            continue
        if rows and line[:1] not in (" ", "\t"):
            break
    return rows


def api_rows(summary):
    rows = []
    for key in ("standard_modules", "module_functions", "module_overloads",
                "method_receiver_count", "methods", "method_overloads",
                "standard_records", "language_reference_items",
                "total_queryable_items", "documented_items"):
        if key in summary:
            rows.append(("summary", key, "-", str(summary[key])))
    for module in summary.get("modules", []):
        rows.append(("module", module.get("name", ""), "-", ""))
        for function in module.get("functions", []):
            rows.append(("module-function", module.get("name", "") + "." + function.get("name", ""),
                         str(function.get("overloads", "")), ""))
    for receiver in summary.get("method_receivers", []):
        rows.append(("method-receiver", receiver.get("name", ""), "-", ""))
        for method in receiver.get("methods", []):
            rows.append(("method", receiver.get("name", "") + "." + method.get("name", ""),
                         str(method.get("overloads", "")), ""))
    records = summary.get("records", [])
    if isinstance(records, list):
        for record in records:
            if isinstance(record, str):
                rows.append(("record", record, "-", ""))
            elif isinstance(record, dict):
                rows.append(("record", record.get("name", ""), "-", ""))
    for group in summary.get("language_groups", []):
        rows.append(("language-group", group.get("name", ""), "-", ""))
        for item in group.get("items", []):
            rows.append(("language-item", item if isinstance(item, str) else str(item), "-", group.get("name", "")))
    return rows


def build_inventory(source, reference_dir, out_dir):
    pins = oracle.load_pins()
    tree = tc.TargetTree(source)
    tree_sha, tree_entries = tree_digest(tree)
    all_xsh = tree.xsh_paths()
    reference_dir = Path(reference_dir).resolve()
    xsh_bin = reference_dir / "xsh"
    xsht_bin = reference_dir / "xsht"
    for binary in (xsh_bin, xsht_bin):
        if not binary.is_file():
            raise SystemExit("missing reference binary %s" % binary)

    ids, native_record = discover_native_tests(xsht_bin, source)
    help_code, help_bytes, help_err = run_tool(xsht_bin, ["--help"], source)
    if help_code != 0:
        raise SystemExit("xsht --help failed (%d): %s" % (help_code, help_err.decode("utf-8", "replace")[:300]))
    commands = parse_xsht_commands(help_bytes.decode("utf-8", "replace"))
    code, api_bytes, api_err = run_tool(xsht_bin, ["api", "summary", "--format", "jsonl"], source)
    if code != 0:
        raise SystemExit("xsht api summary failed (%d): %s" % (code, api_err.decode("utf-8", "replace")[:300]))
    api_summary = json.loads(api_bytes.decode("utf-8"))
    if api_summary.get("schema_version") != 1:
        raise SystemExit("unexpected api summary schema_version")

    native_by_file = Counter()
    native_by_root = Counter()
    for test_id in ids:
        if "::" not in test_id:
            raise SystemExit("native test ID has no :: separator: %r" % test_id)
        path = test_id.split("::", 1)[0]
        root = tc.native_root_for(path) or path.split("/")[0]
        native_by_file[path] += 1
        native_by_root[root] += 1

    sweep = set(tc.sweep_paths(all_xsh))
    checks = set(tc.core_check_paths(all_xsh))
    native_files = set(native_by_file)

    files_rows = []
    sweep_rows = []
    check_rows = []
    excluded_rows = []
    disposition_counts = Counter()
    kind_counts = Counter()
    sweep_by_root = Counter()
    sweep_by_disposition = Counter()
    named_rules = Counter()

    for path in all_xsh:
        sha = oracle.sha256_bytes(tree.read(path))
        size = len(tree.read(path))
        root = tc.native_root_for(path) or (
            "/".join(path.split("/")[:2]) if path.startswith(("tests/", "core/", "docs/", "bench/")) else path.split("/")[0]
        )
        cat = tc.category(path)
        is_native = path in native_files
        if path in sweep:
            disp = tc.sweep_disposition(path)
            case_id = tc.sweep_case_id(path)
            rule = tc.named_rule_for(path) or "-"
            kind = "sweep-script"
            sweep_id = case_id
            check_id = "-"
            reason = tc.SWEEP_UNMEASURED.get(path, "")
            sweep_rows.append({
                "case_id": case_id, "path": path, "root": root, "disposition": disp,
                "named_rule": rule, "native_top_level": "yes" if path.startswith(tc.BPOZ_NATIVE_TEST_ROOTS) else "no",
                "reason": reason,
            })
            sweep_by_root[root] += 1
            sweep_by_disposition[disp] += 1
            if rule != "-":
                named_rules[rule] += 1
        elif path in checks:
            disp = "check-only-core-command" if cat == "core-command" else (
                "check-only-core-lib" if cat == "core-lib" else "check-only-core-other")
            case_id = tc.check_case_id(path)
            kind = "core-check"
            sweep_id = "-"
            check_id = case_id
            rule = "-"
            reason = ""
            check_rows.append({
                "case_id": case_id, "path": path, "category": cat,
                "root": "core", "disposition": disp, "reason": "",
            })
        elif is_native:
            disp = "native-test-body"
            kind = "native-test-only"
            sweep_id = "-"
            check_id = "-"
            rule = "-"
            reason = tc.EXCLUSION_REASONS[disp]
        else:
            disp = tc.excluded_disposition(path, False)
            kind = "excluded"
            sweep_id = "-"
            check_id = "-"
            rule = "-"
            reason = tc.EXCLUSION_REASONS[disp]
        if kind in ("excluded", "native-test-only"):
            excluded_rows.append({
                "path": path, "root": root, "category": cat, "disposition": disp,
                "reason": reason, "sha256": sha, "bytes": str(size),
            })
        disposition_counts[disp] += 1
        kind_counts[kind] += 1
        files_rows.append({
            "path": path, "root": root, "category": cat, "kind": kind,
            "disposition": disp, "sweep_case_id": sweep_id, "check_case_id": check_id,
            "native_test_ids": str(native_by_file.get(path, 0)),
            "named_rule": rule, "reason": reason, "sha256": sha, "bytes": str(size),
        })

    if len(files_rows) != len(all_xsh):
        raise SystemExit("files.tsv row count mismatch")
    if len(set(r["case_id"] for r in sweep_rows)) != len(sweep_rows):
        raise SystemExit("duplicate sweep case ID")
    if len(set(r["case_id"] for r in check_rows)) != len(check_rows):
        raise SystemExit("duplicate check case ID")

    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)

    def write_tsv(name, columns, rows):
        lines = ["\t".join(columns)]
        for row in rows:
            lines.append("\t".join(str(row.get(col, "")).replace("\t", " ").replace("\n", " ") for col in columns))
        data = ("\n".join(lines) + "\n").encode("utf-8")
        (out / name).write_bytes(data)
        return {"sha256": oracle.sha256_bytes(data), "bytes": len(data), "rows": len(rows)}

    outputs = {}
    outputs["files.tsv"] = write_tsv("files.tsv", [
        "path", "root", "category", "kind", "disposition", "sweep_case_id",
        "check_case_id", "native_test_ids", "named_rule", "reason", "sha256", "bytes",
    ], files_rows)
    outputs["sweep.tsv"] = write_tsv("sweep.tsv", [
        "case_id", "path", "root", "disposition", "named_rule", "native_top_level", "reason",
    ], sweep_rows)
    outputs["core-check.tsv"] = write_tsv("core-check.tsv", [
        "case_id", "path", "category", "root", "disposition", "reason",
    ], check_rows)
    outputs["excluded.tsv"] = write_tsv("excluded.tsv", [
        "path", "root", "category", "disposition", "reason", "sha256", "bytes",
    ], excluded_rows)

    native_rows = []
    for test_id in sorted(ids):
        path = test_id.split("::", 1)[0]
        native_rows.append({
            "test_id": test_id, "root": tc.native_root_for(path) or path.split("/")[0],
        })
    outputs["native-tests.tsv"] = write_tsv("native-tests.tsv", [
        "test_id", "root",
    ], native_rows)

    outputs["xsht.tsv"] = write_tsv("xsht.tsv", ["subcommand", "summary"], [
        {"subcommand": name, "summary": desc} for name, desc in sorted(commands)
    ])
    tree_rows = []
    for path in sorted(tree.paths):
        if path in tree.symlinks:
            tree_rows.append({"path": path, "kind": "symlink", "mode": "-",
                              "sha256": tree.symlinks[path], "bytes": 0})
        else:
            data = tree.read(path)
            tree_rows.append({"path": path, "kind": "file",
                              "mode": "%04o" % (tree.mode(path)[1] & 0o7777),
                              "sha256": oracle.sha256_bytes(data), "bytes": len(data)})
    outputs["source-tree.tsv"] = write_tsv("source-tree.tsv", [
        "path", "kind", "mode", "sha256", "bytes",
    ], tree_rows)
    (out / "api-summary.jsonl").write_bytes(api_bytes)
    outputs["api-summary.jsonl"] = {
        "sha256": oracle.sha256_bytes(api_bytes), "bytes": len(api_bytes), "rows": 1,
    }
    api_item_rows = [{"kind": kind, "id": ident, "overloads": overloads, "detail": detail}
                     for kind, ident, overloads, detail in api_rows(api_summary)]
    outputs["api-items.tsv"] = write_tsv("api-items.tsv", ["kind", "id", "overloads", "detail"], api_item_rows)

    excluded_counts = Counter(row["disposition"] for row in excluded_rows)
    sweep_unmeasured = {path: reason for path, reason in tc.SWEEP_UNMEASURED.items()}
    missing_unmeasured = sorted(set(sweep_unmeasured) - sweep)
    if missing_unmeasured:
        raise SystemExit("named unmeasured sweeps missing from target: %s" % missing_unmeasured)

    non_xsh_by_root = Counter()
    for path in tree.paths:
        if not path.endswith(".xsh"):
            non_xsh_by_root["/".join(path.split("/")[:2]) if "/" in path else path] += 1

    summary = {
        "schema": "transfusion.compat.target-inventory/v1",
        "generated_by": "scripts/target_inventory.py",
        "scope": {
            "ratchet": tr.HOST_SCOPE,
            "note": "Frozen target inventory for this host only. No other host's outcome is inherited or claimed.",
        },
        "pins": {
            "foundation": pins["foundation"],
            "target": pins["target"],
            "bpoz_contract_pin": tc.BPOZ_CONTRACT_PIN,
        },
        "inputs": {
            "pins_json": {"path": "apps/bxsh/compat/pins.json", "sha256": oracle.sha256_file(PINS_PATH)},
            "source_tree": {
                "paths": len(tree.paths), "xsh_files": len(all_xsh),
                "sha256": tree_sha,
                "entries": len(tree_entries),
                "listing": "source-tree.tsv",
                "listing_sha256": outputs["source-tree.tsv"]["sha256"],
            },
            "reference": {
                "xsh": {"sha256": oracle.sha256_file(xsh_bin), "size": xsh_bin.stat().st_size},
                "xsht": {"sha256": oracle.sha256_file(xsht_bin), "size": xsht_bin.stat().st_size},
            },
            "native_list": native_record,
            "xsht_help": {
                "argv": ["xsht", "--help"], "exit": help_code,
                "stdout_bytes": len(help_bytes), "stdout_sha256": oracle.sha256_bytes(help_bytes),
                "stderr_bytes": len(help_err), "stderr_sha256": oracle.sha256_bytes(help_err),
            },
            "api_summary": {
                "argv": ["xsht", "api", "summary", "--format", "jsonl"], "exit": code,
                "stdout_bytes": len(api_bytes), "stdout_sha256": oracle.sha256_bytes(api_bytes),
            },
        },
        "denominators": {
            "sweep_scripts": {
                "total": len(sweep_rows),
                "by_root": dict(sorted(sweep_by_root.items())),
                "by_disposition": dict(sorted(sweep_by_disposition.items())),
                "named_rules": dict(sorted(named_rules.items())),
                "unmeasured": sweep_unmeasured,
                "run_eligible": sum(1 for row in sweep_rows
                                    if row["disposition"] in ("sweep-safe", "sweep-safe-native-top-level")),
                "grammar": {
                    "roots": list(tc.SWEEP_ROOTS),
                    "core_tests_rule": "only top-level core/tests/test-*.xsh; core/tests/data/ excluded",
                    "native_top_level_roots": list(tc.BPOZ_NATIVE_TEST_ROOTS),
                },
            },
            "core_check_only": {
                "total": len(check_rows),
                "by_category": dict(sorted(Counter(row["category"] for row in check_rows).items())),
                "disposition": "check-only: never executed as a program",
            },
            "native_test_bodies": {
                "total": len(ids),
                "files": len(native_by_file),
                "by_root": dict(sorted(native_by_root.items())),
                "disposition": "native-test-body",
                "discovery": "xsht test --list-json at frozen target",
            },
            "xsht_cli": {"subcommands": len(commands)},
            "api": {
                "standard_modules": api_summary.get("standard_modules"),
                "module_functions": api_summary.get("module_functions"),
                "methods": api_summary.get("methods"),
                "standard_records": api_summary.get("standard_records"),
                "language_reference_items": api_summary.get("language_reference_items"),
                "total_queryable_items": api_summary.get("total_queryable_items"),
                "items_rows": len(api_item_rows),
            },
            "files": {
                "total_xsh": len(files_rows),
                "by_kind": dict(sorted(kind_counts.items())),
                "by_disposition": dict(sorted(disposition_counts.items())),
            },
        },
        "omitted": {
            "excluded_xsh_files": len(excluded_rows),
            "excluded_by_disposition": dict(sorted(excluded_counts.items())),
            "sweep_unmeasured": len(sweep_unmeasured),
            "every_xsh_file_has_disposition": all(row["disposition"] for row in files_rows),
            "non_xsh_files": len(tree.paths) - len(all_xsh),
            "non_xsh_by_root": dict(sorted(non_xsh_by_root.items())),
            "non_xsh_disposition": "supporting resources, fixtures and source data, not cases; counted here for completeness",
        },
        "outputs": outputs,
    }
    summary_bytes = (json.dumps(summary, indent=2, sort_keys=True, ensure_ascii=False) + "\n").encode("utf-8")
    (out / "summary.json").write_bytes(summary_bytes)
    readme = render_readme(summary)
    (out / "README.md").write_text(readme, encoding="utf-8")
    return summary


def render_readme(summary):
    sweep = summary["denominators"]["sweep_scripts"]
    checks = summary["denominators"]["core_check_only"]
    native = summary["denominators"]["native_test_bodies"]
    files = summary["denominators"]["files"]
    return f"""# Frozen target inventory (T03b / TRF-35)

Generated by `scripts/target_inventory.py build` from the extracted frozen
target source and the pinned reference `xsht`. Deterministic: rerunning
`verify` recomputes every file here byte for byte.

Scope: {summary['scope']['ratchet']} only. No other host's outcomes are inherited or claimed.

## Inputs

- Target pin: `{summary['pins']['target']}` (from `apps/bxsh/compat/pins.json`).
- BPOZ contract pin: `{summary['pins']['bpoz_contract_pin']}` (grammar read
  read-only from the donor; independently implemented in
  `scripts/target_contract.py`; no BPOZ source copied).
- Reference binaries: `xsh` sha256 `{summary['inputs']['reference']['xsh']['sha256']}`,
  `xsht` sha256 `{summary['inputs']['reference']['xsht']['sha256']}`.
- Source tree: {summary['inputs']['source_tree']['paths']} paths,
  {summary['inputs']['source_tree']['xsh_files']} `.xsh` files,
  tree sha256 `{summary['inputs']['source_tree']['sha256']}`.

## Denominators (kept separate)

| Denominator | Total | Notes |
| --- | --- | --- |
| Sweep scripts (`sweep.tsv`) | {sweep['total']} | top-level-script runs; {sweep['run_eligible']} run-eligible, {sweep['by_disposition'].get('sweep-unmeasured', 0)} named unmeasured |
| Core check-only (`core-check.tsv`) | {checks['total']} | `xsht check` only; never executed as a program |
| Native test bodies (`native-tests.tsv`) | {native['total']} | {native['files']} files from `xsht test --list-json` |
| xsht subcommands (`xsht.tsv`) | {summary['denominators']['xsht_cli']['subcommands']} | CLI inventory |
| API items (`api-items.tsv`) | {summary['denominators']['api']['items_rows']} | `xsht api summary --format jsonl` |
| Target `.xsh` files (`files.tsv`) | {files['total_xsh']} | every file has an explicit disposition |

Sweep roots follow the BPOZ contract: {', '.join('`' + r + '`' for r in sweep['grammar']['roots'])}.
Native test bodies are discovered by the pinned `xsht` from the target's
`test_roots`; running a native test file as a sweep script executes only its
top level (imports and declarations), never a test body.

## Files

- `files.tsv` — one row per target `.xsh` file: path, root, category, kind,
  disposition, sweep/check case IDs, native test ID count, named rule, reason,
  sha256 and bytes.
- `sweep.tsv` — sweep case set (`xsh/<path-without-.xsh>`), disposition
  (`sweep-safe`, `sweep-safe-native-top-level`, `sweep-unmeasured`), named rule.
- `core-check.tsv` — `check/<path-without-.xsh>` check-only cases.
- `native-tests.tsv` — every discovered native test ID and its root.
- `excluded.tsv` — every `.xsh` file omitted from all case sets with explicit
  disposition and reason.
- `xsht.tsv`, `api-summary.jsonl`, `api-items.tsv` — CLI/API inventory.
- `source-tree.tsv` — every path in the frozen target source: kind, mode,
  sha256, bytes (symlinks record their target). Its digest is the tree sha256
  recorded in `summary.json`.
- `summary.json` — counts, inputs, outputs and digests.

## Commands

```sh
python3 scripts/target_inventory.py build \
    --source .work/xsh-ref --reference-dir .work/ref \
    --out-dir apps/bxsh/compat/inventory
python3 scripts/target_inventory.py verify \
    --source .work/xsh-ref --reference-dir .work/ref \
    --inventory-dir apps/bxsh/compat/inventory
```
"""


def compare_inventory(expected_dir, actual_dir):
    differences = []
    expected_files = sorted(p.name for p in Path(expected_dir).iterdir()
                            if p.is_file() and p.name != "summary.json" and p.name != "README.md")
    actual_files = sorted(p.name for p in Path(actual_dir).iterdir()
                          if p.is_file() and p.name != "summary.json" and p.name != "README.md")
    if expected_files != actual_files:
        differences.append("file-set: %s != %s" % (expected_files, actual_files))
    for name in sorted(set(expected_files) & set(actual_files)):
        a = (Path(expected_dir) / name).read_bytes()
        b = (Path(actual_dir) / name).read_bytes()
        if a != b:
            differences.append("%s: bytes differ (expected sha256 %s, got %s)" % (
                name, oracle.sha256_bytes(a), oracle.sha256_bytes(b)))
    expected_summary = json.loads((Path(expected_dir) / "summary.json").read_text(encoding="utf-8"))
    actual_summary = json.loads((Path(actual_dir) / "summary.json").read_text(encoding="utf-8"))
    if expected_summary != actual_summary:
        diffs = []
        for key in sorted(set(expected_summary) | set(actual_summary)):
            if expected_summary.get(key) != actual_summary.get(key):
                diffs.append(key)
        differences.append("summary.json differs in: %s" % ", ".join(diffs))
    return differences


def cmd_build(args):
    summary = build_inventory(args.source, args.reference_dir, args.out_dir)
    print(json.dumps({
        "out_dir": oracle.repo_rel(args.out_dir),
        "source_tree_sha256": summary["inputs"]["source_tree"]["sha256"],
        "sweep_total": summary["denominators"]["sweep_scripts"]["total"],
        "core_check_total": summary["denominators"]["core_check_only"]["total"],
        "native_test_bodies": summary["denominators"]["native_test_bodies"]["total"],
        "xsh_files": summary["denominators"]["files"]["total_xsh"],
        "every_xsh_file_has_disposition": summary["omitted"]["every_xsh_file_has_disposition"],
    }, indent=2, sort_keys=True))
    return 0


def cmd_verify(args):
    (REPO / ".work/t03b").mkdir(parents=True, exist_ok=True)
    scratch = Path(tempfile.mkdtemp(prefix="inventory-verify-", dir=str(REPO / ".work/t03b")))
    try:
        build_inventory(args.source, args.reference_dir, scratch)
        differences = compare_inventory(args.inventory_dir, scratch)
        result = {
            "schema": "transfusion.compat.target-inventory-verify/v1",
            "inventory_dir": oracle.repo_rel(args.inventory_dir),
            "differences": differences,
            "pass": not differences,
        }
        print(json.dumps(result, indent=2, sort_keys=True))
        return 0 if not differences else 1
    finally:
        shutil.rmtree(scratch, ignore_errors=True)


def run_verify(source, reference_dir, inventory_dir):
    """Run verify in a child process so the control observes the real exit."""
    proc = subprocess.run(
        [sys.executable, str(Path(__file__).resolve()), "verify",
         "--source", str(source), "--reference-dir", str(reference_dir),
         "--inventory-dir", str(inventory_dir)],
        capture_output=True, text=True,
    )
    try:
        details = json.loads(proc.stdout) if proc.stdout.strip() else {"differences": [proc.stderr]}
    except ValueError:
        details = {"differences": [proc.stdout + proc.stderr]}
    return proc.returncode, details


def cmd_self_test(args):
    """Negative controls: mutated inventory/source/runner must turn verify red."""
    (REPO / ".work/t03b").mkdir(parents=True, exist_ok=True)
    source = Path(args.source).resolve()
    reference_dir = Path(args.reference_dir).resolve()
    inventory_dir = Path(args.inventory_dir).resolve()
    scratch = Path(tempfile.mkdtemp(prefix="inventory-self-test-", dir=str(REPO / ".work/t03b")))
    controls = []
    try:
        # Green control: an untouched copy of the inventory must verify.
        control_dir = scratch / "inventory-copy"
        shutil.copytree(inventory_dir, control_dir)
        code, details = run_verify(source, reference_dir, control_dir)
        controls.append({
            "control": "inventory/unmutated-copy",
            "expect": "verify passes",
            "passed": code == 0 and details.get("pass") is True,
            "differences": details.get("differences", [])[:3],
        })

        def mutated_inventory(label, mutate):
            target_dir = scratch / ("inventory-" + label)
            shutil.copytree(inventory_dir, target_dir)
            mutate(target_dir)
            code, details = run_verify(source, reference_dir, target_dir)
            controls.append({
                "control": "inventory/" + label,
                "expect": "verify fails",
                "passed": code != 0 and details.get("pass") is not True,
                "returncode": code,
                "differences": details.get("differences", [])[:3],
            })

        def drop_file_row(target_dir):
            path = target_dir / "files.tsv"
            lines = path.read_text(encoding="utf-8").splitlines()
            path.write_text("\n".join(lines[:-1]) + "\n", encoding="utf-8")

        def flip_disposition(target_dir):
            path = target_dir / "sweep.tsv"
            lines = path.read_text(encoding="utf-8").splitlines()
            changed = False
            for index, line in enumerate(lines):
                columns = line.split("\t")
                if len(columns) > 3 and columns[3] == "sweep-unmeasured":
                    columns[3] = "sweep-safe"
                    lines[index] = "\t".join(columns)
                    changed = True
                    break
            if not changed:
                raise SystemExit("no sweep-unmeasured row to mutate")
            path.write_text("\n".join(lines) + "\n", encoding="utf-8")

        def tamper_summary_digest(target_dir):
            path = target_dir / "summary.json"
            data = json.loads(path.read_text(encoding="utf-8"))
            data["outputs"]["files.tsv"]["sha256"] = "0" * 64
            path.write_text(json.dumps(data, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
                            encoding="utf-8")

        def drop_native_test_id(target_dir):
            path = target_dir / "native-tests.tsv"
            lines = path.read_text(encoding="utf-8").splitlines()
            path.write_text("\n".join(lines[:-1]) + "\n", encoding="utf-8")

        mutated_inventory("dropped-file-row", drop_file_row)
        mutated_inventory("flipped-sweep-disposition", flip_disposition)
        mutated_inventory("tampered-summary-digest", tamper_summary_digest)
        mutated_inventory("dropped-native-test-id", drop_native_test_id)

        # Mutated source tree: append a byte to one file of a cloned tree. The
        # inventory rebuilt from it must differ, proving the source pin digest
        # is load-bearing rather than decorative.
        source_copy = scratch / "source-mutated"
        subprocess.run(["cp", "-cR", str(source), str(source_copy)], check=True)
        mutated_file = sorted(source_copy.rglob("*.xsh"))[0]
        with mutated_file.open("ab") as handle:
            handle.write(b"\n# mutated by target_inventory self-test\n")
        code, details = run_verify(source_copy, reference_dir, inventory_dir)
        controls.append({
            "control": "source/mutated-target-file",
            "expect": "verify fails",
            "passed": code != 0 and details.get("pass") is not True,
            "returncode": code,
            "mutated": "<self-test>/source-mutated/" + mutated_file.relative_to(source_copy).as_posix(),
            "differences": details.get("differences", [])[:3],
        })

        # Mutated runner: swap the reference xsht for a wrapper that answers
        # `--help` differently; the rebuilt inventory must differ.
        mutated_bin_dir = scratch / "reference-mutated"
        mutated_bin_dir.mkdir()
        (mutated_bin_dir / "xsh").symlink_to(reference_dir / "xsh")
        wrapper = mutated_bin_dir / "xsht"
        wrapper.write_text('#!/bin/sh\nexec "%s" "$@" 2>/dev/null\nexit $?\n' % (reference_dir / "xsht"),
                           encoding="utf-8")
        wrapper.chmod(0o755)
        code, details = run_verify(source, mutated_bin_dir, inventory_dir)
        controls.append({
            "control": "runner/mutated-reference-xsht",
            "expect": "verify fails",
            "passed": code != 0 and details.get("pass") is not True,
            "returncode": code,
            "differences": details.get("differences", [])[:3],
        })
    finally:
        if not args.keep:
            shutil.rmtree(scratch, ignore_errors=True)
    report = {
        "schema": "transfusion.compat.target-inventory-negative-controls/v1",
        "inventory_dir": oracle.repo_rel(inventory_dir),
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
    parser = argparse.ArgumentParser(description="Frozen target inventory for T03b (TRF-35)")
    sub = parser.add_subparsers(dest="command", required=True)
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--source", default=str(DEFAULT_SOURCE))
    common.add_argument("--reference-dir", default=str(DEFAULT_REFERENCE_DIR))
    p = sub.add_parser("build", parents=[common])
    p.add_argument("--out-dir", default=str(DEFAULT_OUT))
    p.set_defaults(func=cmd_build)
    p = sub.add_parser("verify", parents=[common])
    p.add_argument("--inventory-dir", default=str(DEFAULT_OUT))
    p.set_defaults(func=cmd_verify)
    p = sub.add_parser("self-test", parents=[common])
    p.add_argument("--inventory-dir", default=str(DEFAULT_OUT))
    p.add_argument("--report", default=None)
    p.add_argument("--keep", action="store_true")
    p.set_defaults(func=cmd_self_test)
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
