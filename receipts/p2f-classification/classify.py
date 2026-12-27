#!/usr/bin/env python3
"""Classify frontier passed-to-failed rows by underlying cause.

Inputs: a frontier.tsv from a complete strict-v2 sweep (columns: test_id, root,
path, reference_outcome, candidate_outcome, verdict, first_cause, detail,
candidate_reason_kind) and the fleet-audit test-tier map (test_id, root, path,
tier, protected). Rows with first_cause == outcome/passed-to-failed are grouped
into five evidence-based cause categories, then sub-family and top primitive.

Categories (rule order matters; first match wins):
  missing_api             candidate runtime reports an API it does not implement
                          (bxsh.unsupported: unsupported module call / method /
                          xsht command or option)
  diagnostic_mismatch     a nested check/lint/parse produced an err[...] code or
                          message different from what the test expects
  nested_invocation_failure  the failure is in the nested invocation wrapper
                          itself (test.expect status/stdout/stderr comparison
                          with no visible inner code, spawn/redirection errors,
                          nested xsh helper exiting with a nonzero status)
  value_representation    runtime dynamic-kind/shape errors on values whose
                          representation differs from the reference (status is
                          unknown, field access on non-record, missing field,
                          find on incompatible value, ...)
  evaluator_semantic_defect  program ran and produced a wrong behavioral
                          outcome (assertion mismatch, wrong exit status,
                          ProcessError.NonzeroExit of the SUT, ...)
"""

import argparse
import collections
import gzip
import json
import re
from pathlib import Path

CATEGORIES = (
    "missing_api",
    "diagnostic_mismatch",
    "nested_invocation_failure",
    "value_representation",
    "evaluator_semantic_defect",
)

VALUE_REPRESENTATION = [
    (r"^status is unknown", "status is unknown"),
    (r"^missing field", "missing field"),
    (r"^find on incompatible value", "find on incompatible value"),
    (r"^integer arithmetic on non-integer value", "integer arithmetic on non-integer value"),
    (r"^standard method failed", "standard method failed"),
    (r"^fail message is not a Str", "fail message is not a Str"),
    (r"^repeat on non-Str value", "repeat on non-Str value"),
    (r"^field access on non-record value", "field access on non-record value"),
    (r"^option branch on non-Optional value", "option branch on non-Optional value"),
    (r"^index-out-of-range", "index-out-of-range"),
    (r"^comparison on incompatible values", "comparison on incompatible values"),
    (r"^list length on non-List value", "list length on non-List value"),
    (r"^utf8 on non-Bytes value", "utf8 on non-Bytes value"),
    (r"^trim on non-Str value", "trim on non-Str value"),
    (r"^bytes\.from_text expects Str", "bytes.from_text expects Str"),
    (r"^parse-int: invalid integer", "parse-int: invalid integer"),
    (r"^floating point numbers are not supported", "floating point numbers are not supported"),
    (r"^floats are not supported", "floating point numbers are not supported"),
    (r"^value budget exceeded", "value budget exceeded"),
    (r"^MetricError\.Contract", "MetricError.Contract"),
    (r"on non-Record value", "on non-Record value"),
    (r"on non-Map value", "on non-Map value"),
    (r"on non-Str value", "on non-Str value"),
    (r"on non-Bytes value", "on non-Bytes value"),
    (r"on non-Int value", "on non-Int value"),
    (r"on non-Optional value", "on non-Optional value"),
    (r"on non-List value", "on non-List value"),
    (r"^expected .* got ", "type/value shape mismatch"),
]

NESTED_INVOCATION = [
    (r"^AssertionError\.Failed: test\.expect: the script did not behave as expected", "test.expect wrapper"),
    (r"failed to spawn", "spawn failed"),
    (r"raw byte argv does not support stdin redirection", "spawn raw byte argv stdin redirection"),
    (r"stdin path is not a regular file", "redirection stdin path not regular"),
    (r"^ProcessError\.Spawn", "ProcessError.Spawn"),
    (r"^ProcessError\.Run", "ProcessError.Run"),
    (r"`xsh` exited with status", "nested xsh helper nonzero exit"),
    (r"`xsh-bin` exited with status", "nested xsh helper nonzero exit"),
    (r"fs-read:", "sandbox fs read failure"),
    (r"fs-chmod:", "sandbox fs chmod failure"),
    (r"^xsht check: \d+ files? in ", "nested xsht check status/summary"),
    (r"^xsht: ", "nested xsht CLI output"),
]

ERR_CODE_RE = re.compile(r"err\[([a-z][a-z0-9.\-]+)\]")
MODULE_CALL_RE = re.compile(r"unsupported module call ([A-Za-z0-9_.]+)")
METHOD_RE = re.compile(r"unsupported method ([A-Za-z0-9_]+)")


def norm(detail):
    d = (detail or "").replace("\n", " ").replace("\t", " ").replace("\r", " ").replace("\x00", " ")
    return d.strip()


def extract_primitive(category, detail, test_id, path):
    d = norm(detail)
    if category == "missing_api":
        m = MODULE_CALL_RE.search(d)
        if m:
            return "module call " + m.group(1)
        m = METHOD_RE.search(d)
        if m:
            return "method " + m.group(1)
        if "xsht: bxsh.unsupported" in d or "bxsh.unsupported" in d:
            base = Path(path).name.lower()
            name = Path(path).stem.lower()
            table = (
                ("grep", "xsht grep"),
                ("lint", "xsht lint"),
                ("trace", "xsht trace"),
                ("fmt", "xsht fmt"),
                ("formatter", "xsht fmt"),
                ("tooling-test", "xsht test option"),
                ("check-compare", "xsht check --compare-with"),
                ("tooling-check", "xsht check option"),
                ("coverage", "xsht coverage option"),
                ("tooling-commands", "xsht help/commands"),
                ("xsht-help", "xsht help/commands"),
                ("signature-cli", "xsh cli signature"),
                ("parser-diagnostics", "xsht check diagnostics"),
            )
            for token, prim in table:
                if token in base:
                    return prim
            if "check" in base:
                return "xsht check option"
            return "xsht CLI/option"
        return "other bxsh.unsupported"
    if category == "diagnostic_mismatch":
        codes = ERR_CODE_RE.findall(d)
        if codes:
            return codes[0]
        if "err[" in d:
            return "nested diagnostic text"
        if "headers(reported.stderr)" in d:
            return "diagnostic header list"
        return "diagnostic text"
    if category == "nested_invocation_failure":
        for pat, name in NESTED_INVOCATION:
            if re.search(pat, d):
                return name
        return "nested invocation"
    if category == "value_representation":
        for pat, name in VALUE_REPRESENTATION:
            if re.search(pat, strip_err_prefix(d)):
                return name
        return "value shape"
    if category == "evaluator_semantic_defect":
        if "test.error_kind failed" in d:
            return "test.error_kind failed"
        if "failures.is_empty()" in d:
            return "GNU case table mismatch"
        if "assertion failed: fragment in text" in d:
            return "stdout/stderr fragment mismatch"
        if re.search(r"\b(status|exit_code|exit status|success)\b", d) and (
                "assertion failed" in d or "exited with status" in d or "NonzeroExit" in d
                or d.startswith("ProcessError")):
            return "CLI/process exit-status mismatch"
        if re.search(r"\b(stdout|stderr)\b", d) and "assertion failed" in d:
            return "CLI stdout/stderr text mismatch"
        if "assertion failed" in d:
            return "generic assertion mismatch"
        if d.startswith("ProcessError"):
            return "CLI/process exit-status mismatch"
        return "other behavioral divergence"
    return "unclassified"


def strip_err_prefix(d):
    return d[len("error: "):] if d.startswith("error: ") else d


def classify_row(row):
    d = norm(row.get("detail"))
    dv = strip_err_prefix(d)
    # 1. missing API (runtime unsupported feature)
    if "bxsh.unsupported" in d:
        return "missing_api", extract_primitive("missing_api", d, row.get("test_id"), row.get("path"))[len("module call "):] if False else None
    # 2. nested diagnostics
    if ERR_CODE_RE.search(d) or "headers(reported.stderr)" in d:
        return "diagnostic_mismatch", None
    # 3. nested invocation failures (including test.expect wrapper)
    for pat, _ in NESTED_INVOCATION:
        if re.search(pat, d):
            return "nested_invocation_failure", None
    # 4. value representation / dynamic value-kind errors
    for pat, _ in VALUE_REPRESENTATION:
        if re.search(pat, dv):
            return "value_representation", None
    # 5. everything else is an evaluator/behavioral divergence
    return "evaluator_semantic_defect", None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--frontier", required=True)
    ap.add_argument("--tier-map", required=True)
    ap.add_argument("--out-dir", required=True)
    args = ap.parse_args()

    tier = {}
    with gzip.open(args.tier_map, "rt", encoding="utf-8") as f:
        f.readline()
        for line in f:
            c = line.rstrip("\n").split("\t")
            tier[c[0]] = c[3]

    rows = []
    with open(args.frontier, encoding="utf-8") as f:
        header = f.readline().rstrip("\n").split("\t")
        for line in f:
            rows.append(dict(zip(header, line.rstrip("\n").split("\t"))))

    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    records = []
    summary = {}
    for scope in ("all", "A"):
        p2f = [r for r in rows if r["first_cause"] == "outcome/passed-to-failed"
               and (scope == "all" or tier.get(r["test_id"]) == "A")]
        cat_counts = collections.Counter()
        cat_prim = collections.defaultdict(collections.Counter)
        cat_files = collections.defaultdict(collections.Counter)
        cat_docs = collections.defaultdict(collections.Counter)
        for r in p2f:
            cat, _ = classify_row(r)
            prim = extract_primitive(cat, r["detail"], r["test_id"], r["path"])
            cat_counts[cat] += 1
            cat_prim[cat][prim] += 1
            cat_files[cat][r["path"]] += 1
            cat_docs[cat][norm(r["detail"])[:110]] += 1
            if scope == "all":
                records.append(dict(
                    test_id=r["test_id"], root=r["root"], path=r["path"],
                    tier=tier.get(r["test_id"], ""), category=cat, primitive=prim,
                    detail=norm(r["detail"])[:400],
                ))
        summary[scope] = {
            "passed_to_failed": len(p2f),
            "by_category": {c: cat_counts.get(c, 0) for c in CATEGORIES},
            "top_primitives": {c: cat_prim[c].most_common(25) for c in CATEGORIES},
            "top_files": {c: cat_files[c].most_common(15) for c in CATEGORIES},
            "top_details": {c: cat_docs[c].most_common(10) for c in CATEGORIES},
        }
    with open(out / "classification.tsv", "w", encoding="utf-8") as f:
        f.write("test_id\troot\tpath\ttier\tcategory\tprimitive\tdetail\n")
        for rec in records:
            f.write("\t".join(rec[k] for k in ("test_id", "root", "path", "tier",
                                              "category", "primitive", "detail")) + "\n")
    with open(out / "summary.json", "w", encoding="utf-8") as f:
        json.dump({"schema": "transfusion.p2f-classification/v1",
                   "frontier": str(args.frontier), "scope": "macos-arm64",
                   "categories": list(CATEGORIES), "summary": summary},
                  f, indent=1, sort_keys=True)
        f.write("\n")
    for scope in ("all", "A"):
        s = summary[scope]
        print("== scope", scope, "passed-to-failed", s["passed_to_failed"])
        for c in CATEGORIES:
            print("  %-28s %5d" % (c, s["by_category"][c]))
            for prim, n in s["top_primitives"][c][:8]:
                print("      %5d  %s" % (n, prim))


if __name__ == "__main__":
    main()
