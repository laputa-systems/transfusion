#!/usr/bin/env python3
"""Classify the fleet API surface into tiers A/B/C/D and map qualification.

Inputs are the committed/static results produced by static_inventory.py,
runtime_trace.py and reference_inventory.py, the frozen inventory
(api-items.tsv, native-tests.tsv), the strict protected baseline and the
frontier TSV. The frozen XSH source tree supplies only the approximate
API-symbol-to-native-test mention map; it is labeled as an estimate.
"""

import argparse
import gzip
import json
import os
import re
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEFAULT_INVENTORY = HERE.parent / "inventory"
DEFAULT_FRONTIER = HERE.parent / "frontier" / "frontier.tsv.gz"
DEFAULT_BASELINE = HERE.parent / "frontier" / "baseline.json"

GENERIC_MEMBERS = {
    "len", "is_empty", "push", "get", "set", "keys", "values", "trim", "lines",
    "split", "lower", "upper", "replace", "contains", "starts_with", "ends_with",
    "to_string", "clone", "append", "pop", "remove", "join", "is_file", "is_dir",
    "exists", "read_text", "write", "display",
}

LANG_CONSTRUCT_MAP = {
    "assert": ["assert"], "assertions": ["assert"],
    "bindings": ["let", "const", "assign"], "constants": ["const"],
    "bare-blocks": ["block"], "boolean-guards": ["guard", "when"],
    "cli-main": ["fn_cli"], "comprehensions": ["collect", "clause"],
    "context-scopes": ["scope"], "defer": ["defer"],
    "duration-arithmetic": ["duration", "bin"], "enums": ["enum", "enumdecl"],
    "error-context": ["errorfam", "guard"], "exit": ["exit"], "fail": ["fail"],
    "field-labels": ["fieldinit", "record"], "glob-literals": ["glob"],
    "guarded-control": ["guard", "when", "if", "iflet"],
    "list-concatenation": ["bin", "list"], "list-element-assignment": ["assign", "index"],
    "list-splicing": ["spread"], "local-inference": ["let"],
    "membership": ["is", "bin"], "native-tests": ["test"],
    "optional-postfix": ["question"], "path-literals": ["path"],
    "pattern-conditionals": ["match", "arm", "pat"], "pattern-tests": ["is", "pat"],
    "postfix-question": ["question"], "print": ["print", "eprint"],
    "procs": ["fn_proc"], "pure-functions": ["fn_pure"],
    "records": ["record", "typedecl", "fielddecl", "fieldinit"],
    "regex-literals": ["regex"], "results": ["question", "try", "fail"],
    "run": ["run"], "scalar-iteration": ["for"], "slicing": ["slice"],
    "statements": ["exprstmt", "block"], "try": ["try"],
    "value-pipelines": ["pipe"],
}

LANG_EFFECT_MAP = {
    "env": "env", "error": "error", "fs": "fs", "io": "io",
    "net": "net", "process": "process", "time": "time",
}

LANG_TEST_KEYWORDS = {
    "assert": r"\bassert\b", "assertions": r"\bassert\b",
    "bindings": r"\b(let|var|const)\b", "block-strings": r'"""',
    "boolean-guards": r"\b(when|unless)\b", "captures": r"\bcapture(d)?\b",
    "cli-main": r"\bcli\s+main\b", "command-interpolation": r"\brun\b",
    "comprehensions": r"\bcollect\b", "constants": r"\bconst\b",
    "defer": r"\bdefer\b", "duration-arithmetic": r"\bms\b|\bs\b",
    "enums": r"\benum\b", "exit": r"\bexit\b", "fail": r"\bfail\b",
    "fallback": r"\?\?|\bunwrap_or\b", "glob-literals": r'g"',
    "guarded-control": r"\bguard\b|\bwhen\b", "local-inference": r"\blet\b",
    "map-literals": r"\bMap\[|\bmap\.empty\b", "membership": r"\bin\b",
    "native-tests": r"\btest\.", "optional-postfix": r"\?",
    "path-literals": r'p"', "pattern-conditionals": r"\bmatch\b",
    "pattern-tests": r"\bis\b", "postfix-question": r"\?",
    "print": r"\bprint\b|\beprint\b", "procs": r"\bproc\b",
    "pure-functions": r"\bpure\b", "records": r"\brecord\b|\btype\s+\w+\s*=",
    "regex-literals": r'rx"', "results": r"\bResult\b|\bOk\b|\bErr\b",
    "run": r"\brun\b", "scalar-iteration": r"\bfor\b", "slicing": r"\[\.\.",
    "statements": r";|\n", "streams": r"\|>|stream", "try": r"\btry\b",
    "value-pipelines": r"\|>|->|\.\w+\(",
    "env": r"\benv\.", "error": r"\bError\b|\bfail\b", "fs": r"\bfs\.|\bPath\b",
    "io": r"\bio\.|\bprint\b", "net": r"\bnet\.|\bhttp", "process": r"\bprocess\.|\bspawn\b",
    "time": r"\btime\.|\bduration\b",
}


def read_tsv(path):
    rows = []
    with open(path, encoding="utf-8") as handle:
        header = handle.readline().rstrip("\n").split("\t")
        for line in handle:
            if not line.strip():
                continue
            values = line.rstrip("\n").split("\t")
            rows.append(dict(zip(header, values + [""] * (len(header) - len(values)))))
    return rows


def read_gz_tsv(path):
    with gzip.open(path, "rt", encoding="utf-8") as handle:
        header = handle.readline().rstrip("\n").split("\t")
        for line in handle:
            if not line.strip():
                continue
            values = line.rstrip("\n").split("\t")
            yield dict(zip(header, values + [""] * (len(header) - len(values))))


def split_list(value):
    return [item for item in value.split(",") if item]


def load_api_items(inventory_dir):
    items = {}
    with open(inventory_dir / "api-items.tsv", encoding="utf-8") as handle:
        header = handle.readline().rstrip("\n").split("\t")
        for line in handle:
            if not line.strip():
                continue
            row = dict(zip(header, line.rstrip("\n").split("\t")))
            kind = row["kind"]
            raw = row["id"]
            if kind == "module":
                items["module." + raw] = {"kind": "module", "raw": raw, "group": ""}
            elif kind == "module-function":
                items["module." + raw] = {"kind": "module-function", "raw": raw, "group": raw.split(".", 1)[0]}
            elif kind == "method":
                items["method." + raw] = {"kind": "method", "raw": raw, "group": raw.split(".", 1)[0]}
            elif kind == "record":
                items["record." + raw] = {"kind": "record", "raw": raw, "group": ""}
            elif kind == "language-item":
                items.setdefault("language." + raw, {"kind": "language-item", "raw": raw, "group": ""})
    return items


def load_api_inventory(path):
    data = {}
    if not path.exists():
        return data
    with gzip.open(path, "rt", encoding="utf-8") as handle:
        for line in handle:
            if not line.strip():
                continue
            row = json.loads(line)
            data[row["api_id"]] = row
    return data


def load_static(results_dir):
    usage = {}
    for row in read_tsv(results_dir / "static-api-usage.tsv"):
        usage[row["api_id"]] = {
            "files": int(row["files"]),
            "automation_files": int(row["automation_files"]),
            "automation_reachable_files": int(row["automation_reachable_files"]),
            "software_files": int(row["software_files"]),
            "other_files": int(row["other_files"]),
            "repos": split_list(row["repos"]),
        }
    return usage


def load_runtime(results_dir):
    runtime = {}
    path = results_dir / "runtime-api-counts.tsv"
    if path.exists():
        for row in read_tsv(path):
            runtime[row["api_id"]] = {
                "calls": int(row["calls"]),
                "workloads": split_list(row["workloads"]),
            }
    workloads = {}
    workloads_path = results_dir / "runtime-workloads.json"
    if workloads_path.exists():
        workloads = json.loads(workloads_path.read_text(encoding="utf-8"))
    return runtime, workloads


PAIR_RE = re.compile(r"(?<![A-Za-z0-9_.])([A-Za-z_][A-Za-z0-9_]*)\s*\.\s*([A-Za-z_][A-Za-z0-9_]*)")
IDENT_CAP_RE = re.compile(r"\b[A-Z][A-Za-z0-9_]*\b")
DOT_MEMBER_RE = re.compile(r"\.\s*([A-Za-z_][A-Za-z0-9_]*)")


def build_test_mentions(items, test_files, xsh_source):
    module_fn = {}
    for api_id, meta in items.items():
        if meta["kind"] == "module-function":
            module, name = meta["raw"].split(".", 1)
            module_fn[(module, name)] = api_id
    records = {meta["raw"]: api_id for api_id, meta in items.items() if meta["kind"] == "record"}
    methods = defaultdict(list)
    for api_id, meta in items.items():
        if meta["kind"] == "method":
            methods[meta["raw"].split(".", 1)[1]].append(api_id)
    lang_re = {}
    for api_id, meta in items.items():
        if meta["kind"] != "language-item":
            continue
        name = meta["raw"]
        if name in LANG_TEST_KEYWORDS:
            pattern = LANG_TEST_KEYWORDS[name]
        else:
            pattern = r"\b" + re.escape(name).replace(r"\-", "[-_ ]") + r"\b"
        lang_re[api_id] = re.compile(pattern)
    test_mentions = Counter()
    file_api_mentions = {}
    changed_issue = []
    for path in test_files:
        source_path = Path(xsh_source) / path
        try:
            text = source_path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            changed_issue.append(path)
            continue
        per = Counter()
        for match in PAIR_RE.finditer(text):
            api_id = module_fn.get((match.group(1), match.group(2)))
            if api_id:
                per[api_id] += 1
        for match in IDENT_CAP_RE.finditer(text):
            api_id = records.get(match.group(0))
            if api_id:
                per[api_id] += 1
        for match in DOT_MEMBER_RE.finditer(text):
            for api_id in methods.get(match.group(1), ()):
                per[api_id] += 1
        for api_id, regex in lang_re.items():
            found = len(regex.findall(text))
            if found:
                per[api_id] += min(found, 30)
        for api_id, count in per.items():
            test_mentions[api_id] += min(count, 40)
        file_api_mentions[path] = set(per)
    return test_mentions, file_api_mentions, changed_issue


def construct_role_sets(constructs_tsv, repo_roles):
    auto = set()
    soft = set()
    all_repos = set()
    for row in read_tsv(constructs_tsv):
        repos = set(split_list(row["repos"]))
        all_repos.update(repos)
        if any(repo_roles.get(repo) == "automation" for repo in repos):
            auto.add(row["construct"])
        if any(repo_roles.get(repo) == "software" for repo in repos):
            soft.add(row["construct"])
    return auto, soft, all_repos


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--results", type=Path, default=HERE / "results")
    parser.add_argument("--inventory-dir", type=Path, default=DEFAULT_INVENTORY)
    parser.add_argument("--frontier", type=Path, default=DEFAULT_FRONTIER)
    parser.add_argument("--baseline", type=Path, default=DEFAULT_BASELINE)
    parser.add_argument("--xsh-source", type=Path, required=True)
    parser.add_argument("--scratch", type=Path, help="staged fleet scratch (for core command token evidence)")
    args = parser.parse_args()
    results = args.results.resolve()
    results.mkdir(parents=True, exist_ok=True)
    items = load_api_items(args.inventory_dir)
    summary_path = results / "api-summary-pinned.json"
    if summary_path.exists():
        pinned_summary = json.loads(summary_path.read_text(encoding="utf-8"))
        for group in pinned_summary.get("language_groups", []):
            for name in group.get("items", []):
                if "language." + name in items:
                    items["language." + name]["group"] = group.get("name", "")
    api_inv = load_api_inventory(results / "api-inventory.jsonl.gz")
    usage = load_static(results)
    runtime, runtime_workloads = load_runtime(results)
    manifest = {row["name"]: row for row in read_tsv(results / "staged-repos.tsv")}
    repo_roles = {name: row["role"] for name, row in manifest.items()}

    construct_auto, construct_soft, construct_all = construct_role_sets(results / "static-constructs.tsv", repo_roles)
    cap_rows = {
        row["cap"]: set(split_list(row["repos"]))
        for row in read_tsv(results / "static-caps.tsv")
    }
    cap_auto = {cap for cap, repos in cap_rows.items() if any(repo_roles.get(r) == "automation" for r in repos)}
    cap_soft = {cap for cap, repos in cap_rows.items() if any(repo_roles.get(r) == "software" for r in repos)}
    cli_repos = set()
    for row in read_gz_tsv(results / "static-files.tsv.gz"):
        if int(row.get("cli_fns") or 0) > 0:
            cli_repos.add(row["repo"])
    runtime_event_kinds = set()
    for workload in runtime_workloads.get("workloads", []):
        runtime_event_kinds.update(workload.get("event_kinds", {}).keys())
    effect_auto = set()
    effect_soft = set()

    test_file_rows = read_tsv(args.inventory_dir / "native-tests.tsv")
    test_files = sorted({row["test_id"].split("::", 1)[0] for row in test_file_rows})
    test_mentions, file_api_mentions, missing_sources = build_test_mentions(items, test_files, args.xsh_source)

    automation_tokens = set()
    if args.scratch:
        auto_sources = Path(args.scratch) / "sources"
        word_re = re.compile(r"[A-Za-z0-9_][A-Za-z0-9_.-]*")
        for name, row in manifest.items():
            if row["role"] != "automation":
                continue
            repo_dir = auto_sources / name
            if not repo_dir.is_dir():
                continue
            for path in repo_dir.rglob("*.xsh"):
                text = path.read_text(encoding="utf-8", errors="replace")
                for token in word_re.findall(text):
                    automation_tokens.add(token)
                    if "." in token:
                        automation_tokens.add(token.split(".", 1)[0])

    def module_children(module_name):
        return [
            api_id for api_id, meta in items.items()
            if meta["kind"] == "module-function" and meta["group"] == module_name
        ]

    stats = {}
    for api_id, meta in items.items():
        row = usage.get(api_id, {"files": 0, "automation_files": 0, "automation_reachable_files": 0,
                                 "software_files": 0, "other_files": 0, "repos": []})
        run = runtime.get(api_id, {"calls": 0, "workloads": []})
        stats[api_id] = {
            "files": row["files"],
            "automation_files": row["automation_files"],
            "automation_reachable_files": row["automation_reachable_files"],
            "software_files": row["software_files"],
            "other_files": row["other_files"],
            "runtime_calls": run["calls"],
            "runtime_workloads": run["workloads"],
            "test_mentions": test_mentions.get(api_id, 0),
            "repos": row["repos"],
        }
        effects = api_inv.get(api_id, {}).get("effects", [])
        for effect in effects:
            if effect and effect != "none":
                if row["automation_files"] > 0 or run["calls"] > 0:
                    effect_auto.add(effect)
                if row["software_files"] > 0:
                    effect_soft.add(effect)

    for api_id, meta in items.items():
        if meta["kind"] != "module":
            continue
        children = module_children(meta["raw"])
        auto_files = sum(stats[child]["automation_files"] for child in children)
        auto_reach = sum(stats[child]["automation_reachable_files"] for child in children)
        soft_files = sum(stats[child]["software_files"] for child in children)
        other_files = sum(stats[child]["other_files"] for child in children)
        runtime_calls = sum(stats[child]["runtime_calls"] for child in children)
        mentions = sum(stats[child]["test_mentions"] for child in children)
        repos = sorted({repo for child in children for repo in stats[child]["repos"]})
        stats[api_id].update({
            "automation_files": auto_files,
            "automation_reachable_files": auto_reach,
            "software_files": soft_files,
            "other_files": other_files,
            "runtime_calls": runtime_calls,
            "test_mentions": mentions,
            "repos": repos,
            "derived": "sum of module-function references",
        })

    constructor_modes = {}
    for api_id, meta in items.items():
        if meta["kind"] == "method" and "constructor -> module." in meta["raw"]:
            target = "module." + meta["raw"].split("constructor -> module.", 1)[1]
            if target in items:
                constructor_modes[api_id] = target
    for api_id, target in constructor_modes.items():
        stats[api_id] = dict(stats[target])
        stats[api_id]["derived"] = "constructor alias of " + target
    module_test_mentions = defaultdict(int)
    for api_id, meta in items.items():
        if meta["kind"] == "module-function":
            module_test_mentions[meta["group"]] += stats[api_id]["test_mentions"]
    module_names = [meta["raw"] for meta in items.values() if meta["kind"] == "module"]
    record_alias = {"Spawn": "process", "Signal": "process", "Rlimit": "process", "MeasuredCommand": "process"}
    for api_id, meta in items.items():
        if meta["kind"] != "record":
            continue
        if stats[api_id]["test_mentions"] == 0:
            raw = meta["raw"]
            owner = record_alias.get(raw)
            if owner is None:
                for module in module_names:
                    if raw.lower().startswith(module.lower()):
                        owner = module
                        break
            if owner and module_test_mentions.get(owner, 0) > 0:
                stats[api_id]["test_proxy_module"] = owner
    for api_id, meta in items.items():
        if meta["kind"] != "language-item":
            continue
        name = meta["raw"]
        signals = []
        for construct in LANG_CONSTRUCT_MAP.get(name, []):
            if construct in construct_auto:
                signals.append((construct, {repo for repo, r in repo_roles.items() if r == "automation"}))
            if construct in construct_soft:
                signals.append((construct, {repo for repo, r in repo_roles.items() if r == "software"}))
        if name in LANG_EFFECT_MAP:
            effect = LANG_EFFECT_MAP[name]
            if effect in cap_auto or effect in effect_auto:
                signals.append(("effect:" + effect, {repo for repo, r in repo_roles.items() if r == "automation"}))
            if effect in cap_soft or effect in effect_soft:
                signals.append(("effect:" + effect, {repo for repo, r in repo_roles.items() if r == "software"}))
        if meta.get("group") == "trace" and name in runtime_event_kinds:
            signals.append(("runtime_event:" + name, {"runtime-trace"}))
        auto_hit = False
        soft_hit = False
        for signal, repos in signals:
            if any(repo_roles.get(repo) == "automation" or repo == "runtime-trace" for repo in repos):
                auto_hit = True
            if any(repo_roles.get(repo) == "software" for repo in repos):
                soft_hit = True
        stats[api_id].update({
            "automation_files": 1 if auto_hit else 0,
            "automation_reachable_files": 1 if auto_hit else 0,
            "software_files": 1 if soft_hit else 0,
            "runtime_calls": 1 if ("runtime_event:" + name) in [s[0] for s in signals] else 0,
            "signals": [s[0] for s in signals],
        })

    tiers = {}
    for api_id, meta in items.items():
        stat = stats[api_id]
        if meta["kind"] == "language-item":
            if stat["automation_files"] > 0 or stat["runtime_calls"] > 0:
                tier = "A"
            elif stat["software_files"] > 0:
                tier = "B"
            elif stat["test_mentions"] > 0:
                tier = "C"
            else:
                tier = "D"
        else:
            if stat["automation_reachable_files"] > 0 or stat["automation_files"] > 0 or stat["runtime_calls"] > 0:
                tier = "A"
            elif stat["software_files"] > 0:
                tier = "B"
            elif stat["test_mentions"] == 0 and not stat.get("test_proxy_module"):
                tier = "D"
            else:
                tier = "C"
        tiers[api_id] = tier

    # Approximate API -> native test tier mapping.
    tier_rank = {"A": 0, "B": 1, "C": 2, "D": 3}
    module_fn_tier = {}
    for api_id, meta in items.items():
        if meta["kind"] == "module-function":
            module, name = meta["raw"].split(".", 1)
            module_fn_tier[(module, name)] = tiers[api_id]
    record_tier = {meta["raw"]: tiers[api_id] for api_id, meta in items.items() if meta["kind"] == "record"}
    method_members_tier = defaultdict(list)
    for api_id, meta in items.items():
        if meta["kind"] == "method":
            member = meta["raw"].split(".", 1)[1]
            if member not in GENERIC_MEMBERS:
                method_members_tier[member].append(tiers[api_id])
    file_tier = {}
    test_file_texts = {}
    for path in test_files:
        forced = None
        if path.startswith("tests/xsh/stdlib/"):
            module_name = Path(path).stem
            if "module." + module_name in items:
                forced = tiers["module." + module_name]
        elif not path.startswith("tests/xsh/"):
            forced = "C"
        if forced is not None:
            file_tier[path] = forced
            continue
        source_path = Path(args.xsh_source) / path
        try:
            text = source_path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            text = ""
        scores = Counter()
        module_counts = Counter()
        for match in PAIR_RE.finditer(text):
            tier = module_fn_tier.get((match.group(1), match.group(2)))
            if tier:
                module_counts[tier] += 1
        for tier, count in module_counts.items():
            scores[tier] += min(count, 12) * 10
        record_counts = Counter()
        for match in IDENT_CAP_RE.finditer(text):
            tier = record_tier.get(match.group(0))
            if tier:
                record_counts[tier] += 1
        for tier, count in record_counts.items():
            scores[tier] += min(count, 8) * 5
        method_counts = Counter()
        for match in DOT_MEMBER_RE.finditer(text):
            for tier in method_members_tier.get(match.group(1), ()):
                method_counts[tier] += 1
        for tier, count in method_counts.items():
            scores[tier] += min(count, 5) * 2
        if not scores:
            scores["C"] += 1
        best = sorted(scores.items(), key=lambda pair: (-pair[1], tier_rank[pair[0]]))[0][0]
        file_tier[path] = best

    def tier_for_test(test_id):
        return file_tier.get(test_id.split("::", 1)[0], "C")

    # Protected baseline and frontier rows.
    baseline = json.loads(args.baseline.read_text(encoding="utf-8"))
    protected = {
        entry["test_id"] if isinstance(entry, dict) else entry
        for entry in baseline.get("protected", [])
    }
    test_rows_by_tier = Counter()
    protected_by_tier = Counter()
    test_rows_by_root = Counter()
    protected_by_root = Counter()
    for row in test_file_rows:
        path = row["test_id"].split("::", 1)[0]
        tier = file_tier.get(path, "C")
        test_rows_by_tier[tier] += 1
        test_rows_by_root[row["root"]] += 1
        if row["test_id"] in protected:
            protected_by_tier[tier] += 1
            protected_by_root[row["root"]] += 1

    blocker_counts = Counter()
    blocker_tier_counts = Counter()
    blocker_detail = Counter()
    blocker_detail_tier = Counter()
    detail_re = re.compile(r"`[^`]*`")
    loc_re = re.compile(r" at [^ ]+:\d+:\d+")
    with gzip.open(args.frontier, "rt", encoding="utf-8") as handle:
        header = handle.readline().rstrip("\n").split("\t")
        for line in handle:
            if not line.strip():
                continue
            row = dict(zip(header, line.rstrip("\n").split("\t") + [""] * 10))
            if row.get("verdict") == "match":
                continue
            cause = row.get("first_cause", "")
            detail = row.get("detail", "")
            tier = tier_for_test(row.get("test_id", ""))
            blocker_counts[cause] += 1
            blocker_tier_counts[(tier, cause)] += 1
            if cause == "refused/lower.unsupported":
                first = detail.split("\n", 1)[0]
                first = loc_re.sub("", first)
                family = first[:140]
                blocker_detail[family] += 1
                blocker_detail_tier[(tier, family)] += 1

    with open(results / "tiers.tsv", "w", encoding="utf-8") as handle:
        handle.write(
            "api_id\tkind\ttier\tautomation_files\tautomation_reachable_files\tsoftware_files\tother_files\truntime_calls\ttest_mentions\teffects\ttags\trationale\n"
        )
        for api_id in sorted(items):
            meta = items[api_id]
            stat = stats[api_id]
            inv = api_inv.get(api_id, {})
            effects = ",".join(inv.get("effects", []))
            tags = ",".join(inv.get("tags", []))
            rationale = []
            if stat.get("derived"):
                rationale.append(stat["derived"])
            if stat.get("test_proxy_module"):
                rationale.append("module-test-proxy=" + stat["test_proxy_module"])
            if meta["kind"] == "language-item":
                rationale.append("group=" + meta.get("group", ""))
                rationale.append("signals=" + ";".join(stat.get("signals", [])) if stat.get("signals") else "construct heuristic")
            handle.write(
                "\t".join(
                    str(value) if value is not None else ""
                    for value in [
                        api_id,
                        meta["kind"],
                        tiers[api_id],
                        stat["automation_files"],
                        stat["automation_reachable_files"],
                        stat["software_files"],
                        stat["other_files"],
                        stat["runtime_calls"],
                        stat["test_mentions"],
                        effects,
                        tags,
                        " ".join(rationale),
                    ]
                )
                + "\n"
            )

    with open(results / "blockers.tsv", "w", encoding="utf-8") as handle:
        handle.write("scope\ttier\tfirst_cause\tfamily\ttests\n")
        for cause, count in sorted(blocker_counts.items(), key=lambda pair: (-pair[1], pair[0])):
            handle.write("overall\tall\t%s\t%s\t%d\n" % (cause, cause, count))
        for (tier, cause), count in sorted(blocker_tier_counts.items(), key=lambda pair: (-pair[1], pair[0])):
            handle.write("%s\t%s\t%s\t%s\t%d\n" % (tier, tier, cause, cause, count))
        for family, count in sorted(blocker_detail.items(), key=lambda pair: (-pair[1], pair[0])):
            handle.write("lower-detail\tall\trefused/lower.unsupported\t%s\t%d\n" % (family, count))
        for (tier, family), count in sorted(blocker_detail_tier.items(), key=lambda pair: (-pair[1], pair[0])):
            handle.write("lower-detail\t%s\trefused/lower.unsupported\t%s\t%d\n" % (tier, family, count))

    with gzip.open(results / "test-tier-map.tsv.gz", "wt", encoding="utf-8") as handle:
        handle.write("test_id\troot\tpath\ttier\tprotected\n")
        for row in test_file_rows:
            path = row["test_id"].split("::", 1)[0]
            handle.write(
                "%s\t%s\t%s\t%s\t%s\n"
                % (
                    row["test_id"],
                    row["root"],
                    path,
                    file_tier.get(path, "C"),
                    "yes" if row["test_id"] in protected else "no",
                )
            )

    def tier_item_counts():
        counts = Counter()
        kind_counts = defaultdict(Counter)
        for api_id, tier in tiers.items():
            counts[tier] += 1
            kind_counts[items[api_id]["kind"]][tier] += 1
        return counts, kind_counts

    item_counts, item_kind_counts = tier_item_counts()
    protected_mentions = Counter()
    for test_id in protected:
        path = test_id.split("::", 1)[0]
        for api_id in file_api_mentions.get(path, ()):
            protected_mentions[api_id] += 1
    item_totals_by_tier = Counter()
    item_protected_by_tier = Counter()
    for api_id, tier in tiers.items():
        item_totals_by_tier[tier] += 1
        if protected_mentions.get(api_id, 0) > 0:
            item_protected_by_tier[tier] += 1

    def qualify_fraction(tiers_in):
        total = sum(test_rows_by_tier[t] for t in tiers_in)
        hit = sum(protected_by_tier[t] for t in tiers_in)
        return {
            "tests": total,
            "protected": hit,
            "fraction": (hit / total) if total else None,
            "percent": round(100.0 * hit / total, 2) if total else None,
        }

    summary = {
        "schema": "bxsh-fleet-surface/tiers/v1",
        "method": {
            "tier_a": "API item statically referenced in an automation-role repository or observed in a traced automation workload",
            "tier_b": "not A, statically referenced in a software-role (Laputa stack) repository",
            "tier_c": "not A/B, general-purpose surface with at least one approximate native-test or non-fleet reference",
            "tier_d": "not A/B and no observed fleet or approximate native-test consumer (candidate for deprioritization; not a removal recommendation)",
            "language_items": "classified heuristically from AST constructs, capability clauses, used-API effects and runtime event kinds; see rationale column",
            "test_mapping": "approximate: test-tier map from stdlib file subject, core command token presence in automation sources, and API symbol mentions in frozen XSH sources; protected counts are measured test ids",
            "core_command_token_evidence": bool(args.scratch),
        },
        "api_items": {
            "total": len(items),
            "by_tier": dict(item_counts),
            "by_kind": {kind: dict(counts) for kind, counts in sorted(item_kind_counts.items())},
            "with_protected_test_mention": dict(item_protected_by_tier),
        },
        "native_tests": {
            "total": len(test_file_rows),
            "by_tier": dict(test_rows_by_tier),
            "protected_by_tier": dict(protected_by_tier),
            "by_root": dict(test_rows_by_root),
            "protected_by_root": dict(protected_by_root),
            "qualified": {
                "A": qualify_fraction(["A"]),
                "B": qualify_fraction(["B"]),
                "C": qualify_fraction(["C"]),
                "D": qualify_fraction(["D"]),
                "A+B": qualify_fraction(["A", "B"]),
                "all": qualify_fraction(["A", "B", "C", "D"]),
            },
            "api_item_proxy_qualified": {
                tier: {
                    "items": item_totals_by_tier[tier],
                    "items_with_protected_mention": item_protected_by_tier[tier],
                    "fraction": round(item_protected_by_tier[tier] / item_totals_by_tier[tier], 4)
                    if item_totals_by_tier[tier] else None,
                }
                for tier in ("A", "B", "C", "D")
            },
        },
        "test_mention_sources_missing": missing_sources[:20],
        "top_blockers_overall": [
            {"first_cause": cause, "tests": count}
            for cause, count in sorted(blocker_counts.items(), key=lambda pair: (-pair[1], pair[0]))[:15]
        ],
        "top_lower_detail_families": [
            {"family": family, "tests": count}
            for family, count in sorted(blocker_detail.items(), key=lambda pair: (-pair[1], pair[0]))[:15]
        ],
        "tier_effects": {
            "automation_effects": sorted(effect_auto),
            "software_effects": sorted(effect_soft),
        },
    }
    (results / "tier-summary.json").write_text(
        json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    print(json.dumps(summary["api_items"]["by_tier"], sort_keys=True))
    print(json.dumps(summary["native_tests"]["qualified"], sort_keys=True))
    print("wrote tiers and qualification to %s" % results)


if __name__ == "__main__":
    main()
