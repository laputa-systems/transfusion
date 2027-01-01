#!/usr/bin/env python3
"""Reference sweep and core check-only receipts for T03b (TRF-35).

Records frozen native macOS arm64 reference outcomes from the pinned Rust
`xsh`/`xsht` for the frozen target's sweep case set and core check-only case
set (see apps/bxsh/compat/inventory/). Every case runs in a disposable
workdir under .work/, under a macOS sandbox profile that denies writes
outside that workdir and denies network access, with a 60s watchdog and a
4 MiB per-stream output limit.

Subcommands:
  record    record reference outcomes for selected cases (incremental merge)
  verify    recompute summary/pending from records and check the inventory
  compare   run a candidate binary over frozen reference records and judge
  self-test negative controls: mutated candidate and tampered receipts go red
"""

import argparse
import json
import os
import platform
import posixpath
import re
import shutil
import subprocess
import sys
import tempfile
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import oracle
import target_contract as tc
import target_runner as tr

REPO = Path(__file__).resolve().parent.parent
DEFAULT_SOURCE = REPO / ".work/xsh-ref"
DEFAULT_REFERENCE_DIR = REPO / ".work/ref"
DEFAULT_INVENTORY = REPO / "apps/bxsh/compat/inventory"
DEFAULT_OUT = REPO / "apps/bxsh/compat/reference/sweep"
DEFAULT_CHECK_OUT = REPO / "apps/bxsh/compat/reference/check"
RUN_ROOT = REPO / ".work/t03b/sweep-run"

WALL_CLOCK_LINE = re.compile(
    rb"^[A-Z][a-z]{2} [A-Z][a-z]{2} [ \d]\d \d\d:\d\d:\d\d [A-Z]{3,5} \d{4}$", re.MULTILINE
)

CLOSING_SELECTION_RULE = (
    'Roadmap closing-set rule: "If no open ticket and closing set incomplete, '
    'select file with fewest remaining gaps, ties by most case IDs then path."'
)


def read_tsv(path):
    lines = Path(path).read_text(encoding="utf-8").splitlines()
    columns = lines[0].split("\t")
    rows = []
    for line in lines[1:]:
        if not line:
            continue
        rows.append(dict(zip(columns, line.split("\t"))))
    return rows


def load_inventory(inventory_dir):
    inventory = Path(inventory_dir)
    sweep_rows = read_tsv(inventory / "sweep.tsv")
    check_rows = read_tsv(inventory / "core-check.tsv")
    files_rows = read_tsv(inventory / "files.tsv")
    summary = json.loads((inventory / "summary.json").read_text(encoding="utf-8"))
    category = {row["path"]: row["category"] for row in files_rows}
    cases = {}
    for row in sweep_rows:
        cases[row["case_id"]] = {
            "case_id": row["case_id"],
            "path": row["path"],
            "root": row["root"],
            "category": category.get(row["path"], "other"),
            "denominator": "sweep-scripts",
            "disposition": row["disposition"],
            "named_rule": None if row["named_rule"] == "-" else row["named_rule"],
            "run": row["disposition"] in ("sweep-safe", "sweep-safe-native-top-level"),
            "reason": row.get("reason", ""),
        }
    for row in check_rows:
        cases[row["case_id"]] = {
            "case_id": row["case_id"],
            "path": row["path"],
            "root": "core",
            "category": row["category"],
            "denominator": "core-check-only",
            "disposition": row["disposition"],
            "named_rule": None,
            "run": True,
            "reason": row.get("reason", ""),
            "tool": "xsht",
        }
    return cases, summary


def root_slug(root):
    return root.replace("/", "__")


def receipt_path(out_dir, case):
    if case["denominator"] == "core-check-only":
        return Path(out_dir) / "core__check.jsonl"
    return Path(out_dir) / (root_slug(case["root"]) + ".jsonl")


def normalize_wall_clock(data):
    return WALL_CLOCK_LINE.sub(b"<wall clock>", data)


def stage_case(work, tree, entry):
    closure = tree.closure(entry)
    if closure:
        files = dict(closure)
        files[entry] = tree.staged_record(entry)
        operand = entry
    else:
        name = posixpath.basename(entry)
        files = {name: tree.staged_record(entry)}
        operand = name
    written = tc._write_staged(work, files)
    return operand, written, bool(closure)


def reference_case_meta(case, binary, sha):
    tool = case.get("tool", "xsh")
    return {
        "case_id": case["case_id"],
        "path": case["path"],
        "root": case["root"],
        "category": case["category"],
        "denominator": case["denominator"],
        "disposition": case["disposition"],
        "named_rule": case["named_rule"],
        "runner": {"tool": tool, "sha256": sha},
        "staged": {},
    }


def run_one(case, tree, binary, sha, run_root, timeout, keep=False, candidate=False):
    """Run one case in a disposable workdir and return its frozen record."""
    if not case["run"]:
        record = {
            "schema": tr.RECEIPT_SCHEMA,
            "case_id": case["case_id"],
            "path": case["path"],
            "root": case["root"],
            "category": case["category"],
            "denominator": case["denominator"],
            "disposition": case["disposition"],
            "named_rule": case["named_rule"],
            "runner": {"tool": case.get("tool", "xsh"), "sha256": sha},
            "staged": {},
            "termination": {"kind": "unmeasured"},
            "exit": None,
            "stdout": None,
            "stderr": None,
            "effects": {"count": 0, "changes": [], "omitted": 0},
            "problems": [],
            "reason": case["reason"],
            "verdict": "unmeasured",
        }
        return record
    tool = case.get("tool", "xsh")
    base = Path(run_root) / tr.case_slug(case["case_id"])
    if base.exists():
        shutil.rmtree(base)
    work = base / "work"
    (work / "tmp").mkdir(parents=True)
    wires = base / "wires"
    tr.tripwires(wires, base / "tripwire.log")
    tr.fixture_wires(wires, tr.FIXTURE_TOOLS)
    meta = reference_case_meta(case, binary, sha)
    setup_error = None
    try:
        operand, written, closure = stage_case(work, tree, case["path"])
    except Exception as error:  # setup failure is classified, never promoted
        setup_error = "staging failed: %s" % error
        operand, written, closure = posixpath.basename(case["path"]), [], False
    meta["staged"] = {
        "files": sorted(written),
        "closure": closure,
        "source_sha256": oracle.sha256_bytes(tree.read(case["path"]) or b""),
    }
    if setup_error is not None:
        record = {
            "schema": tr.RECEIPT_SCHEMA,
            "case_id": case["case_id"],
            "path": case["path"],
            "root": case["root"],
            "category": case["category"],
            "denominator": case["denominator"],
            "disposition": case["disposition"],
            "named_rule": case["named_rule"],
            "runner": meta["runner"],
            "staged": meta["staged"],
            "termination": {"kind": "invalid"},
            "exit": None,
            "stdout": None,
            "stderr": None,
            "effects": {"count": 0, "changes": [], "omitted": 0},
            "problems": [setup_error],
            "verdict": "invalid",
            "setup_error": True,
        }
        if not keep:
            shutil.rmtree(base, ignore_errors=True)
        return record
    argv = ["check", operand] if tool == "xsht" else [operand]
    observed = tr.run_observed(binary, argv, work, wires, base, timeout=timeout)
    captured = observed["captured"]
    record = tr.record_observation(meta, observed)
    if case["named_rule"] == "wall-clock-line":
        record["stdout_normalized_sha256"] = tr.sha256_bytes(normalize_wall_clock(captured.stdout))
    if case["named_rule"] == "concurrent-stderr":
        normalized_stderr = tr.normalize_stream(captured.stderr, observed["paths"])
        record["stderr_sorted_bytes_sha256"] = tr.sha256_bytes(bytes(sorted(normalized_stderr)))
    record["verdict"] = tr.record_verdict(record)
    record["confinement_blocked"] = tr.confinement_blocked(record)
    record.pop("_raw_stderr", None)
    if not keep:
        shutil.rmtree(base, ignore_errors=True)
    return record


def case_order_key(case_id):
    return case_id


def selected_cases(cases, args):
    chosen = []
    for case_id in sorted(cases):
        case = cases[case_id]
        if args.case and case_id not in args.case:
            continue
        if args.root and case["root"] not in args.root and not any(
                case["root"].startswith(root.rstrip("/") + "/") or case["root"] == root.rstrip("/")
                for root in args.root):
            continue
        if args.denominator and case["denominator"] not in args.denominator:
            continue
        chosen.append(case)
    if args.limit:
        chosen = chosen[:args.limit]
    return chosen


def build_summary(cases, records_by_root, out_dir, inventory_dir, reference_dir, check_mode):
    """Rebuild the summary and pending list from the records on disk."""
    records = {}
    for record in records_by_root.values():
        records[record["case_id"]] = record
    expected = {case_id: case for case_id, case in cases.items()
                if not check_mode or case["denominator"] == "core-check-only"}
    if not check_mode:
        expected = {case_id: case for case_id, case in cases.items()
                    if case["denominator"] == "sweep-scripts"}
    unknown = sorted(set(records) - set(expected))
    missing = sorted(set(expected) - set(records))
    by_verdict = Counter()
    by_root = Counter()
    by_verdict_root = Counter()
    named = Counter()
    blocked = 0
    for case_id, record in sorted(records.items()):
        by_verdict[record["verdict"]] += 1
        by_root[record["root"]] += 1
        by_verdict_root[(record["root"], record["verdict"])] += 1
        if record.get("named_rule"):
            named[record["named_rule"]] += 1
        if record.get("confinement_blocked"):
            blocked += 1
    pending_rows = []
    for case_id in missing:
        case = expected[case_id]
        pending_rows.append({
            "case_id": case_id, "path": case["path"], "root": case["root"],
            "disposition": case["disposition"],
            "reason": case.get("reason", "") if not case["run"] else "",
        })
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    pending_data = "case_id\tpath\troot\tdisposition\treason\n" + "".join(
        "\t".join(row[col] for col in ("case_id", "path", "root", "disposition", "reason")) + "\n"
        for row in pending_rows
    )
    pending_bytes = pending_data.encode("utf-8")
    (out / "pending.tsv").write_bytes(pending_bytes)
    outputs = {}
    for path in sorted(out.glob("*.jsonl")):
        data = path.read_bytes()
        outputs[path.name] = {
            "sha256": tr.sha256_bytes(data),
            "bytes": len(data),
            "records": sum(1 for line in data.splitlines() if line.strip()),
        }
    xsh_sha = oracle.sha256_file(Path(reference_dir) / "xsh")
    xsht_sha = oracle.sha256_file(Path(reference_dir) / "xsht")
    expected_by_root = Counter(case["root"] for case in expected.values())
    expected_by_disposition = Counter(case["disposition"] for case in expected.values())
    summary = {
        "schema": "transfusion.compat.reference-sweep-summary/v1",
        "generated_by": "scripts/target_sweep.py",
        "scope": {
            "ratchet": "macos-arm64",
            "note": "Frozen native macOS arm64 reference outcomes from the pinned Rust xsh/xsht. "
                    "BPOZ Linux outcomes are context only and not inherited; no Linux parity is claimed.",
        },
        "host": {
            "system": platform.system(),
            "release": platform.release(),
            "machine": platform.machine(),
            "python": platform.python_version(),
        },
        "pins": {
            "foundation": json.loads((REPO / "apps/bxsh/compat/pins.json").read_text())["foundation"],
            "target": json.loads((REPO / "apps/bxsh/compat/pins.json").read_text())["target"],
            "bpoz_contract_pin": tc.BPOZ_CONTRACT_PIN,
        },
        "reference": {
            "xsh": {"sha256": xsh_sha, "size": (Path(reference_dir) / "xsh").stat().st_size},
            "xsht": {"sha256": xsht_sha, "size": (Path(reference_dir) / "xsht").stat().st_size},
        },
        "inputs": {
            "inventory": {
                "dir": oracle.repo_rel(str(Path(inventory_dir).resolve())),
                "sweep_tsv_sha256": oracle.sha256_file(Path(inventory_dir) / "sweep.tsv"),
                "core_check_tsv_sha256": oracle.sha256_file(Path(inventory_dir) / "core-check.tsv"),
                "files_tsv_sha256": oracle.sha256_file(Path(inventory_dir) / "files.tsv"),
            },
        },
        "confinement": {
            "executor": tr.CONFINEMENT if sys.platform == "linux" else "/usr/bin/sandbox-exec",
            "write_roots": ["work"],
            "network": "denied",
            "watchdog_seconds": tr.SWEEP_TIMEOUT,
            "output_limit_bytes": tr.OUTPUT_LIMIT,
            "path_wires": ["xsh-tripwire", "zxsh-tripwire", "python3", "openssl"],
            "fixture_tools": {name: str(Path(path).resolve()) for name, path in sorted(tr.FIXTURE_TOOLS.items())},
        },
        "denominator": "core-check-only" if check_mode else "sweep-scripts",
        "expected": {
            "total": len(expected),
            "by_root": dict(sorted(expected_by_root.items())),
            "by_disposition": dict(sorted(expected_by_disposition.items())),
            "run_eligible": sum(1 for case in expected.values() if case["run"]),
        },
        "recorded": {
            "total": len(records),
            "by_verdict": dict(sorted(by_verdict.items())),
            "by_root": dict(sorted(by_root.items())),
            "by_root_verdict": {"%s|%s" % key: value for key, value in sorted(by_verdict_root.items())},
            "named_rules": dict(sorted(named.items())),
            "confinement_blocked_hint": blocked,
        },
        "pending": {
            "total": len(missing),
            "by_root": dict(sorted(Counter(expected[case_id]["root"] for case_id in missing).items())),
            "selection_rule": CLOSING_SELECTION_RULE,
            "pending_tsv_sha256": tr.sha256_bytes(pending_bytes),
        },
        "unknown_records": unknown,
        "outputs": outputs,
    }
    summary_bytes = (json.dumps(summary, indent=2, sort_keys=True, ensure_ascii=False) + "\n").encode("utf-8")
    (out / "summary.json").write_bytes(summary_bytes)
    return summary


def load_root_records(out_dir):
    records = {}
    for path in sorted(Path(out_dir).glob("*.jsonl")):
        for record in tr.read_records(path):
            records[(path.name, record["case_id"])] = record
    return records


def record_group(out_dir, by_file):
    digests = {}
    for name, records in sorted(by_file.items()):
        count, digest = tr.merge_records(Path(out_dir) / name, records)
        digests[name] = {"records": count, "sha256": digest}
    return digests


def default_out_for(denominator):
    """Receipt directory for a denominator when --out-dir is not given."""
    return DEFAULT_CHECK_OUT if denominator == "core-check-only" else DEFAULT_OUT


def cmd_record(args):
    cases, _ = load_inventory(args.inventory)
    source = Path(args.source).resolve()
    tree = tc.TargetTree(source)
    reference_dir = Path(args.reference_dir).resolve()
    out_dir = Path(args.out_dir or DEFAULT_OUT).resolve()
    selected = selected_cases(cases, args)
    if not selected:
        raise SystemExit("no cases selected")
    binaries = {}
    for check_mode, name in ((False, "xsh"), (True, "xsht")):
        binary = reference_dir / name
        if not binary.is_file():
            raise SystemExit("missing reference binary %s" % binary)
        binaries[check_mode] = (binary, oracle.sha256_file(binary))
    if args.workers < 1:
        raise SystemExit("--workers must be positive")
    if args.keep:
        keep_root = RUN_ROOT
    else:
        keep_root = RUN_ROOT
    keep_root.mkdir(parents=True, exist_ok=True)

    def run(case):
        binary, sha = binaries[case["denominator"] == "core-check-only"]
        try:
            return run_one(case, tree, binary, sha, keep_root, args.timeout, keep=args.keep)
        except Exception as error:  # runner failure stays classified, never promoted
            return {
                "schema": tr.RECEIPT_SCHEMA,
                "case_id": case["case_id"],
                "path": case["path"],
                "root": case["root"],
                "category": case["category"],
                "denominator": case["denominator"],
                "disposition": case["disposition"],
                "named_rule": case["named_rule"],
                "runner": {"tool": case.get("tool", "xsh"), "sha256": sha},
                "staged": {},
                "termination": {"kind": "invalid"},
                "exit": None,
                "stdout": None,
                "stderr": None,
                "effects": {"count": 0, "changes": [], "omitted": 0},
                "problems": ["runner failure: %s: %s" % (type(error).__name__, error)],
                "verdict": "invalid",
                "runner_error": True,
            }

    check_dir = Path(args.check_out_dir).resolve()
    if args.resume:
        existing = {}
        for directory in (out_dir, check_dir):
            if directory.exists():
                for path in sorted(directory.glob("*.jsonl")):
                    for record in tr.read_records(path):
                        existing[record["case_id"]] = record
        pending_selection = [case for case in selected if case["case_id"] not in existing]
        print("resume: %d selected, %d already recorded, %d to run"
              % (len(selected), len(selected) - len(pending_selection), len(pending_selection)), file=sys.stderr)
        selected = pending_selection
    by_dir = {out_dir: {}, check_dir: {}}
    pending_writes = {}
    done = 0

    def flush():
        for (directory, name), records in sorted(pending_writes.items()):
            record_group(directory, {name: records})
        pending_writes.clear()

    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        for record in pool.map(run, selected):
            target_dir = check_dir if record["denominator"] == "core-check-only" else out_dir
            name = "core__check.jsonl" if record["denominator"] == "core-check-only" else (
                root_slug(record["root"]) + ".jsonl")
            by_dir[target_dir].setdefault(name, []).append(record)
            pending_writes.setdefault((target_dir, name), []).append(record)
            done += 1
            if done % 25 == 0:
                flush()
                print("recorded %d/%d" % (done, len(selected)), file=sys.stderr)
    flush()
    summaries = {}
    for directory, check_mode in ((out_dir, False), (check_dir, True)):
        if directory.exists() and list(directory.glob("*.jsonl")):
            records_all = {}
            for path in sorted(directory.glob("*.jsonl")):
                for record in tr.read_records(path):
                    records_all[(path.name, record["case_id"])] = record
            summaries[oracle.repo_rel(str(directory))] = build_summary(
                cases, records_all, directory, args.inventory, reference_dir, check_mode=check_mode)
    print(json.dumps({
        "selected": len(selected),
        "summaries": {
            directory: {
                "recorded_total": summary["recorded"]["total"],
                "expected_total": summary["expected"]["total"],
                "pending": summary["pending"]["total"],
                "by_verdict": summary["recorded"]["by_verdict"],
            } for directory, summary in sorted(summaries.items())
        },
    }, indent=2, sort_keys=True))
    return 0


def cmd_verify(args):
    cases, inventory_summary = load_inventory(args.inventory)
    out_dir = Path(args.out_dir or default_out_for(args.denominator)).resolve()
    records = {}
    for path in sorted(out_dir.glob("*.jsonl")):
        for record in tr.read_records(path):
            key = record["case_id"]
            if key in records:
                raise SystemExit("duplicate record %s in %s" % (key, path.name))
            records[key] = record
    needles = tr.host_leak_needles()
    problems = []
    for case_id, record in sorted(records.items()):
        problems += tr.leak_problems(case_id, record, needles)
    expected = {case_id: case for case_id, case in cases.items()
                if case["denominator"] == args.denominator}
    for case_id in sorted(set(records) - set(expected)):
        problems.append("record for unknown case: %s" % case_id)
    for case_id in sorted(set(expected) - set(records)):
        problems.append("missing record: %s" % case_id)
    for case_id, record in sorted(records.items()):
        case = expected.get(case_id)
        if case is None:
            continue
        for field in ("path", "root", "disposition"):
            if record.get(field) != case[field]:
                problems.append("%s: %s differs from inventory (%r != %r)"
                                % (case_id, field, record.get(field), case[field]))
        if record.get("schema") != tr.RECEIPT_SCHEMA:
            problems.append("%s: schema %r" % (case_id, record.get("schema")))
        verdict = record.get("verdict")
        if record.get("disposition") == "sweep-unmeasured":
            if verdict != "unmeasured":
                problems.append("%s: unmeasured case has verdict %r" % (case_id, verdict))
            continue
        if verdict == "recorded":
            if record["termination"].get("kind") != "exit":
                problems.append("%s: recorded record without exit termination" % case_id)
            if record["problems"]:
                problems.append("%s: recorded record with problems" % case_id)
            effects = record["effects"]
            if effects["count"] != len(effects["changes"]) + effects["omitted"]:
                problems.append("%s: effects count mismatch" % case_id)
        elif verdict in ("timeout", "output-overflow", "signaled", "invalid"):
            pass
        else:
            problems.append("%s: unexpected verdict %r" % (case_id, verdict))
        for stream_name in ("stdout", "stderr"):
            stream = record.get(stream_name)
            if stream is None:
                continue
            excerpt_key = "normalized_head" if "normalized_head" in stream else "head"
            if excerpt_key not in stream:
                problems.append("%s: %s has no excerpt" % (case_id, stream_name))
                continue
            excerpt_bytes = len(stream[excerpt_key].encode("utf-8"))
            if stream["bytes"] < excerpt_bytes and not stream.get("truncated"):
                if stream[excerpt_key].isascii():
                    problems.append("%s: %s excerpt longer than stream" % (case_id, stream_name))
    summary_path = out_dir / "summary.json"
    if not summary_path.exists():
        problems.append("missing summary.json")
    else:
        problems += tr.leak_problems("summary.json", summary_path.read_text(encoding="utf-8"), needles)
        summary = json.loads(summary_path.read_text(encoding="utf-8"))
        if summary.get("denominator") != args.denominator:
            problems.append("summary denominator mismatch")
        if summary.get("expected", {}).get("total") != len(expected):
            problems.append("summary expected total %s != inventory %d"
                            % (summary.get("expected", {}).get("total"), len(expected)))
        for name, info in sorted(summary.get("outputs", {}).items()):
            path = out_dir / name
            if not path.exists():
                problems.append("summary lists missing %s" % name)
                continue
            if tr.sha256_bytes(path.read_bytes()) != info["sha256"]:
                problems.append("%s digest differs from summary" % name)
        pending = out_dir / "pending.tsv"
        if not pending.exists():
            problems.append("missing pending.tsv")
        elif tr.sha256_bytes(pending.read_bytes()) != summary.get("pending", {}).get("pending_tsv_sha256"):
            problems.append("pending.tsv digest differs from summary")
        # Record-level digests stored in the summary: every jsonl must be
        # listed, with no extra jsonl present.
        listed = set(summary.get("outputs", {}))
        present = set(p.name for p in out_dir.glob("*.jsonl"))
        if listed != present:
            problems.append("jsonl set differs from summary: %s" % sorted(listed ^ present))
    result = {
        "schema": "transfusion.compat.reference-sweep-verify/v1",
        "out_dir": oracle.repo_rel(str(out_dir)),
        "denominator": args.denominator,
        "records": len(records),
        "expected": len(expected),
        "problems": problems,
        "pass": not problems,
    }
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0 if not problems else 1


def stream_fingerprint(stream):
    """Comparison view of a captured stream: the normalized digest when the
    receipt carries one (host-noise and timing normalisation), else the raw
    digest. Raw digests stay in the receipt as provenance."""
    if stream is None:
        return None
    return (
        stream.get("normalized_sha256", stream.get("sha256")),
        stream.get("normalized_head", stream.get("head", "")),
        stream.get("bytes"),
        stream.get("truncated"),
    )


def compare_records(reference_records, candidate_records):
    """Judge candidate observations against frozen reference records."""
    reference_by_id = {record["case_id"]: record for record in reference_records}
    candidate_by_id = {record["case_id"]: record for record in candidate_records}
    verdicts = {}
    differences = {}
    for case_id in sorted(reference_by_id):
        ref = reference_by_id[case_id]
        cand = candidate_by_id.get(case_id)
        reasons = []
        if cand is None:
            verdicts[case_id] = "missing"
            differences[case_id] = ["candidate produced no record"]
            continue
        if ref.get("disposition") == "sweep-unmeasured":
            verdicts[case_id] = "unmeasured"
            continue
        if ref["verdict"] == "timeout" or cand["verdict"] == "timeout":
            reasons.append("termination: reference %s, candidate %s"
                           % (ref["termination"]["kind"], cand["termination"]["kind"]))
        if ref["termination"] != cand["termination"]:
            reasons.append("termination %s != %s" % (ref["termination"], cand["termination"]))
        named = ref.get("named_rule")
        if named == "wall-clock-line":
            if ref.get("stdout_normalized_sha256") != cand.get("stdout_normalized_sha256"):
                reasons.append("stdout (wall-clock-line normalized) differs")
        elif named == "concurrent-stderr":
            if ref.get("stderr_sorted_bytes_sha256") != cand.get("stderr_sorted_bytes_sha256"):
                reasons.append("stderr (concurrent-stderr byte multiset) differs")
        else:
            if stream_fingerprint(ref.get("stdout")) != stream_fingerprint(cand.get("stdout")):
                reasons.append("stdout differs")
            if named == "backup-tar-stderr":
                # tar diagnostics on this host are compared raw until the
                # named rule is qualified for macOS bsdtar.
                if ref.get("stderr") != cand.get("stderr"):
                    reasons.append("stderr differs (backup-tar-stderr rule raw)")
            elif stream_fingerprint(ref.get("stderr")) != stream_fingerprint(cand.get("stderr")):
                reasons.append("stderr differs")
        ref_effects = [(c["path"], c["change"], c["after"]) for c in ref["effects"]["changes"]]
        cand_effects = [(c["path"], c["change"], c["after"]) for c in cand["effects"]["changes"]]
        if ref_effects != cand_effects:
            reasons.append("effects differ (%d reference changes, %d candidate changes)"
                           % (len(ref_effects), len(cand_effects)))
        if reasons:
            verdicts[case_id] = "differ"
            differences[case_id] = reasons
        else:
            verdicts[case_id] = "match"
    for case_id in sorted(set(candidate_by_id) - set(reference_by_id)):
        verdicts[case_id] = "extra"
        differences[case_id] = ["candidate record has no reference case"]
    return verdicts, differences


def run_candidate_cases(cases, candidate, tree, run_root, timeout, workers, selection):
    binary_sha = oracle.sha256_file(candidate)
    chosen = [cases[case_id] for case_id in selection]

    def run(case):
        return run_one(case, tree, candidate, binary_sha, run_root, timeout, candidate=True)

    records = []
    with ThreadPoolExecutor(max_workers=workers) as pool:
        for record in pool.map(run, chosen):
            record["runner"] = {"tool": "candidate", "sha256": binary_sha}
            records.append(record)
    return records


def cmd_compare(args):
    cases, _ = load_inventory(args.inventory)
    source = Path(args.source).resolve()
    tree = tc.TargetTree(source)
    candidate = Path(args.candidate).resolve()
    if not candidate.is_file():
        raise SystemExit("missing candidate %s" % candidate)
    reference_records = []
    for path in sorted(Path(args.out_dir or DEFAULT_OUT).resolve().glob("*.jsonl")):
        reference_records.extend(tr.read_records(path))
    if args.case:
        reference_records = [r for r in reference_records if r["case_id"] in args.case]
    if args.limit:
        reference_records = reference_records[:args.limit]
    selection = [record["case_id"] for record in reference_records if record["case_id"] in cases]
    unknown = [record["case_id"] for record in reference_records if record["case_id"] not in cases]
    if unknown:
        raise SystemExit("reference records not in inventory: %s" % unknown[:3])
    run_root = Path(tempfile.mkdtemp(prefix="compare-", dir=str(RUN_ROOT)))
    try:
        candidate_records = run_candidate_cases(cases, candidate, tree, run_root, args.timeout,
                                                args.workers, selection)
    finally:
        if not args.keep:
            shutil.rmtree(run_root, ignore_errors=True)
    # Keep only the compared subset of reference records for judging.
    verdicts, differences = compare_records(reference_records, candidate_records)
    counts = Counter(verdicts.values())
    report = {
        "schema": "transfusion.compat.reference-compare/v1",
        "candidate": {"sha256": oracle.sha256_file(candidate), "size": candidate.stat().st_size},
        "cases": len(verdicts),
        "counts": dict(sorted(counts.items())),
        "verdicts": verdicts,
        "differences": differences,
        "pass": counts.get("differ", 0) == 0 and counts.get("missing", 0) == 0
                and counts.get("extra", 0) == 0 and counts.get("timeout", 0) == 0,
    }
    if args.report:
        Path(args.report).write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({k: report[k] for k in ("schema", "candidate", "cases", "counts", "pass")},
                     indent=2, sort_keys=True))
    return 0 if report["pass"] else 1


def write_wrapper(path, body):
    path.write_text("#!/bin/sh\n" + body, encoding="utf-8")
    path.chmod(0o755)
    return path


def cmd_self_test(args):
    """Negative controls: a mutated candidate and tampered receipts go red."""
    reference_dir = Path(args.reference_dir).resolve()
    source = Path(args.source).resolve()
    out_dir = Path(args.out_dir or default_out_for(args.denominator)).resolve()
    cases, _ = load_inventory(args.inventory)
    tree = tc.TargetTree(source)
    reference_tool = reference_dir / ("xsht" if args.denominator == "core-check-only" else "xsh")
    controls = []
    # Choose deterministic control cases from the frozen receipts: a passing
    # simple snippet and a rejected snippet, both recorded normally.
    records = []
    for path in sorted(out_dir.glob("*.jsonl")):
        records.extend(tr.read_records(path))
    recorded = [r for r in records if r["verdict"] == "recorded" and r["effects"]["count"] == 0]
    recorded = sorted(recorded, key=lambda r: (r["stdout"]["bytes"] + r["stderr"]["bytes"], r["case_id"]))
    if len(recorded) < 2:
        raise SystemExit("need at least two recorded deterministic cases for self-test")
    chosen = [recorded[0], recorded[-1]]
    scratch = Path(tempfile.mkdtemp(prefix="self-test-", dir=str(RUN_ROOT)))
    try:
        references = [r for r in records if r["case_id"] in {c["case_id"] for c in chosen}]
        for label, body, expect_pass in (
            ("mutated-stdout", '"%s" "$@"; status=$?\necho mutated\nexit $status\n' % reference_tool, False),
            ("mutated-exit", '"%s" "$@"; status=$?\nexit $(( (status + 1) %% 2 ))\n' % reference_tool, False),
            ("mutated-effects", 'touch mutated-effect-file\nexec "%s" "$@"\n' % reference_tool, False),
            ("mutated-timeout", 'sleep 5\nexec "%s" "$@"\n' % reference_tool, False),
        ):
            wrapper = write_wrapper(scratch / ("candidate-" + label), body)
            run_root = scratch / ("run-" + label)
            run_root.mkdir(parents=True, exist_ok=True)
            selection = [r["case_id"] for r in references]
            candidate_records = run_candidate_cases(cases, wrapper, tree, run_root, 1.0 if "timeout" in label else 60.0,
                                                    1, selection)
            verdicts, differences = compare_records(references, candidate_records)
            passed = all(v == "match" for v in verdicts.values())
            controls.append({
                "control": "candidate/" + label,
                "expect": "differ",
                "passed": (not passed) == (not expect_pass),
                "verdicts": verdicts,
                "differences": differences,
            })
        # A wrapper that just execs the reference must stay green.
        exact = write_wrapper(scratch / "candidate-exact", 'exec "%s" "$@"\n' % reference_tool)
        run_root = scratch / "run-exact"
        run_root.mkdir(parents=True, exist_ok=True)
        candidate_records = run_candidate_cases(cases, exact, tree, run_root, 60.0, 1,
                                                 [r["case_id"] for r in references])
        verdicts, differences = compare_records(references, candidate_records)
        controls.append({
            "control": "candidate/unmutated-reference",
            "expect": "match",
            "passed": all(v == "match" for v in verdicts.values()),
            "verdicts": verdicts,
            "differences": differences,
        })
        # Tampered receipt: a copy of the receipt directory whose summary or
        # record digest was changed must fail verify-style digest checks.
        for label, mutate in (
            ("tampered-summary-digest", "summary"),
            ("tampered-record-exit", "record"),
            ("dropped-record", "drop"),
        ):
            copy_dir = scratch / ("receipts-" + label)
            shutil.copytree(out_dir, copy_dir)
            jsonl = sorted(copy_dir.glob("*.jsonl"))[0]
            if mutate == "summary":
                data = jsonl.read_bytes() + b" "
                jsonl.write_bytes(data)
            elif mutate == "record":
                lines = jsonl.read_text(encoding="utf-8").splitlines()
                first = json.loads(lines[0])
                first["exit"] = 99
                first["termination"] = {"kind": "exit", "value": 99}
                lines[0] = json.dumps(first, sort_keys=True, ensure_ascii=False)
                jsonl.write_text("\n".join(lines) + "\n", encoding="utf-8")
            else:
                lines = jsonl.read_text(encoding="utf-8").splitlines()
                jsonl.write_text("\n".join(lines[1:]) + "\n", encoding="utf-8")
            result = subprocess.run(
                [sys.executable, str(Path(__file__).resolve()), "verify",
                 "--inventory", str(args.inventory), "--out-dir", str(copy_dir),
                 "--denominator", args.denominator],
                capture_output=True, text=True,
            )
            details = json.loads(result.stdout) if result.stdout.strip() else {"problems": [result.stderr]}
            controls.append({
                "control": "receipt/" + label,
                "expect": "verify fails",
                "passed": result.returncode != 0 and not details.get("pass", False),
                "returncode": result.returncode,
                "problems": details.get("problems", [])[:3],
            })
    finally:
        if not args.keep:
            shutil.rmtree(scratch, ignore_errors=True)
    report = {
        "schema": "transfusion.compat.reference-negative-controls/v1",
        "denominator": args.denominator,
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
    parser = argparse.ArgumentParser(description="Reference sweep receipts for T03b (TRF-35)")
    sub = parser.add_subparsers(dest="command", required=True)
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--source", default=str(DEFAULT_SOURCE))
    common.add_argument("--reference-dir", default=str(DEFAULT_REFERENCE_DIR))
    common.add_argument("--inventory", default=str(DEFAULT_INVENTORY))
    common.add_argument("--out-dir", default=None)
    common.add_argument("--workers", type=int, default=8)
    common.add_argument("--timeout", type=float, default=tr.SWEEP_TIMEOUT)
    common.add_argument("--keep", action="store_true")

    p = sub.add_parser("record", parents=[common])
    p.add_argument("--case", action="append", default=[])
    p.add_argument("--root", action="append", default=[])
    p.add_argument("--denominator", action="append", default=[])
    p.add_argument("--limit", type=int)
    p.add_argument("--resume", action="store_true")
    p.add_argument("--check-out-dir", default=str(DEFAULT_CHECK_OUT))
    p.set_defaults(func=cmd_record)

    p = sub.add_parser("verify", parents=[common])
    p.add_argument("--denominator", choices=("sweep-scripts", "core-check-only"), default="sweep-scripts")
    p.set_defaults(func=cmd_verify)

    p = sub.add_parser("compare", parents=[common])
    p.add_argument("--candidate", required=True)
    p.add_argument("--case", action="append", default=[])
    p.add_argument("--limit", type=int)
    p.add_argument("--report")
    p.set_defaults(func=cmd_compare)

    p = sub.add_parser("self-test", parents=[common])
    p.add_argument("--denominator", choices=("sweep-scripts", "core-check-only"), default="sweep-scripts")
    p.add_argument("--report")
    p.set_defaults(func=cmd_self_test)

    args = parser.parse_args(argv)
    RUN_ROOT.mkdir(parents=True, exist_ok=True)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
