#!/usr/bin/env python3
"""Provisional tier preview over the Rust API inventory using existing BXSH usage.

PROVISIONAL: this preview reuses BXSH static API usage and runtime counts from
`results/` because `xsht surface` is not yet available. The tier rules,
test-tier mapping, protected baseline and frontier blocker accounting match
`analyze_surface.py`; usage is not Rust-authoritative and must be replaced by
`rust_surface_inventory.py` surface results when the extractor lands.
"""

import argparse
import gzip
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import analyze_surface as surface

DEFAULT_RUST_RESULTS = HERE / "results-rust"
DEFAULT_BXSH_RESULTS = HERE / "results"
DEFAULT_OUT = HERE / "results-rust" / "provisional-tier-preview"
DEFAULT_INVENTORY = HERE.parent / "inventory"
DEFAULT_FRONTIER = HERE.parent / "frontier" / "frontier.tsv.gz"
DEFAULT_BASELINE = HERE.parent / "frontier" / "baseline.json"


def load_rust_items(path):
    items = {}
    for row in surface.read_tsv(path):
        api_id = row["api_id"]
        items[api_id] = {
            "kind": row["kind"],
            "raw": row["raw"],
            "group": row.get("group", ""),
            "overloads": row.get("overloads", ""),
        }
    return items


def load_bxsh_usage(path):
    usage = {}
    for row in surface.read_tsv(path):
        usage[row["api_id"]] = {
            "files": int(row["files"]),
            "automation_files": int(row["automation_files"]),
            "automation_reachable_files": int(row["automation_reachable_files"]),
            "software_files": int(row["software_files"]),
            "other_files": int(row["other_files"]),
            "repos": surface.split_list(row["repos"]),
        }
    return usage


def load_rust_inventory(path):
    inventory = {}
    if not path.exists():
        return inventory
    with gzip.open(path, "rt", encoding="utf-8") as handle:
        for line in handle:
            if not line.strip():
                continue
            row = json.loads(line)
            inventory[row["api_id"]] = row
    return inventory


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--rust-results", type=Path, default=DEFAULT_RUST_RESULTS)
    parser.add_argument("--bxsh-results", type=Path, default=DEFAULT_BXSH_RESULTS)
    parser.add_argument("--inventory-dir", type=Path, default=DEFAULT_INVENTORY)
    parser.add_argument("--frontier", type=Path, default=DEFAULT_FRONTIER)
    parser.add_argument("--baseline", type=Path, default=DEFAULT_BASELINE)
    parser.add_argument("--xsh-source", type=Path, required=True)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args()

    rust_results = args.rust_results.resolve()
    bxsh_results = args.bxsh_results.resolve()
    out_dir = args.out.resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    items = load_rust_items(rust_results / "rust-api-items.tsv")
    usage = load_bxsh_usage(bxsh_results / "static-api-usage.tsv")
    runtime, runtime_workloads = surface.load_runtime(bxsh_results)
    api_inv = load_rust_inventory(rust_results / "rust-api-inventory.jsonl.gz")
    manifest = json.loads((HERE / "fleet-manifest.json").read_text(encoding="utf-8"))
    repo_roles = {row["name"]: row["role"] for row in manifest["repositories"]}
    construct_auto, construct_soft = surface.construct_role_sets(
        bxsh_results / "static-constructs.tsv", repo_roles
    )
    module_usage = surface.load_module_usage(bxsh_results / "static-module-usage.tsv")
    cap_rows = {
        row["cap"]: set(surface.split_list(row["repos"]))
        for row in surface.read_tsv(bxsh_results / "static-caps.tsv")
    }
    cap_auto = {cap for cap, repos in cap_rows.items() if any(repo_roles.get(r) == "automation" for r in repos)}
    cap_soft = {cap for cap, repos in cap_rows.items() if any(repo_roles.get(r) == "software" for r in repos)}
    runtime_event_kinds = set()
    for workload in runtime_workloads.get("workloads", []):
        runtime_event_kinds.update(workload.get("event_kinds", {}).keys())
    effect_auto = set()
    effect_soft = set()

    test_file_rows = surface.read_tsv(args.inventory_dir / "native-tests.tsv")
    test_files = sorted({row["test_id"].split("::", 1)[0] for row in test_file_rows})
    test_mentions, file_api_mentions, missing_sources = surface.build_test_mentions(
        items, test_files, args.xsh_source
    )

    def module_children(module_name):
        return [
            api_id
            for api_id, meta in items.items()
            if meta["kind"] == "module-function" and meta["group"] == module_name
        ]

    stats = {}
    for api_id, meta in items.items():
        row = usage.get(
            api_id,
            {
                "files": 0,
                "automation_files": 0,
                "automation_reachable_files": 0,
                "software_files": 0,
                "other_files": 0,
                "repos": [],
            },
        )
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
        distinct = module_usage.get(
            meta["raw"],
            {"automation_files": 0, "automation_reachable_files": 0, "software_files": 0, "other_files": 0},
        )
        runtime_calls = sum(stats[child]["runtime_calls"] for child in children)
        mentions = sum(stats[child]["test_mentions"] for child in children)
        repos = sorted({repo for child in children for repo in stats[child]["repos"]})
        stats[api_id].update(
            {
                "automation_files": distinct["automation_files"],
                "automation_reachable_files": distinct["automation_reachable_files"],
                "software_files": distinct["software_files"],
                "other_files": distinct["other_files"],
                "runtime_calls": runtime_calls,
                "test_mentions": mentions,
                "repos": repos,
                "derived": "distinct files referencing any module function",
            }
        )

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
        for construct in surface.LANG_CONSTRUCT_MAP.get(name, []):
            if construct in construct_auto:
                signals.append((construct, {repo for repo, role in repo_roles.items() if role == "automation"}))
            if construct in construct_soft:
                signals.append((construct, {repo for repo, role in repo_roles.items() if role == "software"}))
        if name in surface.LANG_EFFECT_MAP:
            effect = surface.LANG_EFFECT_MAP[name]
            if effect in cap_auto or effect in effect_auto:
                signals.append(("effect:" + effect, {repo for repo, role in repo_roles.items() if role == "automation"}))
            if effect in cap_soft or effect in effect_soft:
                signals.append(("effect:" + effect, {repo for repo, role in repo_roles.items() if role == "software"}))
        if meta.get("group") == "trace" and name in runtime_event_kinds:
            signals.append(("runtime_event:" + name, {"runtime-trace"}))
        auto_hit = False
        soft_hit = False
        for signal, repos in signals:
            if any(repo_roles.get(repo) == "automation" or repo == "runtime-trace" for repo in repos):
                auto_hit = True
            if any(repo_roles.get(repo) == "software" for repo in repos):
                soft_hit = True
        stats[api_id].update(
            {
                "automation_files": 1 if auto_hit else 0,
                "automation_reachable_files": 1 if auto_hit else 0,
                "software_files": 1 if soft_hit else 0,
                "runtime_calls": 1 if ("runtime_event:" + name) in [signal[0] for signal in signals] else 0,
                "signals": [signal[0] for signal in signals],
            }
        )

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
            if member not in surface.GENERIC_MEMBERS:
                method_members_tier[member].append(tiers[api_id])
    file_tier = {}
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
        for match in surface.PAIR_RE.finditer(text):
            tier = module_fn_tier.get((match.group(1), match.group(2)))
            if tier:
                module_counts[tier] += 1
        for tier, count in module_counts.items():
            scores[tier] += min(count, 12) * 10
        record_counts = Counter()
        for match in surface.IDENT_CAP_RE.finditer(text):
            tier = record_tier.get(match.group(0))
            if tier:
                record_counts[tier] += 1
        for tier, count in record_counts.items():
            scores[tier] += min(count, 8) * 5
        method_counts = Counter()
        for match in surface.DOT_MEMBER_RE.finditer(text):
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
    detail_re = re.compile(r" at [^ ]+:\d+:\d+")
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
                first = detail_re.sub("", first)
                family = first[:140]
                blocker_detail[family] += 1
                blocker_detail_tier[(tier, family)] += 1

    with open(out_dir / "tiers.tsv", "w", encoding="utf-8") as handle:
        handle.write(
            "api_id\tkind\tgroup\ttier\tautomation_files\tautomation_reachable_files\tsoftware_files\tother_files\truntime_calls\ttest_mentions\teffects\ttags\trationale\n"
        )
        for api_id in sorted(items):
            meta = items[api_id]
            stat = stats[api_id]
            inv = api_inv.get(api_id, {})
            effects = ",".join(inv.get("effects", []))
            tags = ",".join(inv.get("tags", []))
            rationale = ["PROVISIONAL usage=BXSH-scan"]
            if stat.get("derived"):
                rationale.append(stat["derived"])
            if stat.get("test_proxy_module"):
                rationale.append("module-test-proxy=" + stat["test_proxy_module"])
            if meta["kind"] == "language-item":
                rationale.append("group=" + meta.get("group", ""))
                rationale.append(
                    "signals=" + ";".join(stat.get("signals", [])) if stat.get("signals") else "construct heuristic"
                )
            handle.write(
                "\t".join(
                    [
                        api_id,
                        meta["kind"],
                        meta.get("group", ""),
                        tiers[api_id],
                        str(stat["automation_files"]),
                        str(stat["automation_reachable_files"]),
                        str(stat["software_files"]),
                        str(stat["other_files"]),
                        str(stat["runtime_calls"]),
                        str(stat["test_mentions"]),
                        effects,
                        tags,
                        " ".join(rationale),
                    ]
                )
                + "\n"
            )

    with open(out_dir / "blockers.tsv", "w", encoding="utf-8") as handle:
        handle.write("scope\ttier\tfirst_cause\tfamily\ttests\n")
        for cause, count in sorted(blocker_counts.items(), key=lambda pair: (-pair[1], pair[0])):
            handle.write("overall\tall\t%s\t%s\t%d\n" % (cause, cause, count))
        for (tier, cause), count in sorted(blocker_tier_counts.items(), key=lambda pair: (-pair[1], pair[0])):
            handle.write("%s\t%s\t%s\t%s\t%d\n" % (tier, tier, cause, cause, count))
        for family, count in sorted(blocker_detail.items(), key=lambda pair: (-pair[1], pair[0])):
            handle.write("lower-detail\tall\trefused/lower.unsupported\t%s\t%d\n" % (family, count))
        for (tier, family), count in sorted(blocker_detail_tier.items(), key=lambda pair: (-pair[1], pair[0])):
            handle.write("lower-detail\t%s\trefused/lower.unsupported\t%s\t%d\n" % (tier, family, count))

    with gzip.open(out_dir / "test-tier-map.tsv.gz", "wt", encoding="utf-8") as handle:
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

    item_counts = Counter(tiers.values())
    kind_counts = defaultdict(Counter)
    for api_id, tier in tiers.items():
        kind_counts[items[api_id]["kind"]][tier] += 1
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
        "schema": "bxsh-fleet-surface/rust-tier-preview/v1",
        "provisional": True,
        "warning": "usage basis is the BXSH static scan and runtime traces (results/), not Rust-authoritative; awaiting xsht surface",
        "method": {
            "tier_a": "API item statically referenced in an automation-role repository or observed in a traced automation workload",
            "tier_b": "not A, statically referenced in a software-role (Laputa stack) repository",
            "tier_c": "not A/B, general-purpose surface with at least one approximate native-test or non-fleet reference",
            "tier_d": "not A/B and no observed fleet or approximate native-test consumer",
            "language_items": "heuristic from AST constructs, capability clauses, used-API effects and runtime event kinds; usage from BXSH scan",
            "test_mapping": "approximate test-tier map from stdlib file subject and API symbol mentions in frozen XSH sources; protected counts measured",
        },
        "inventory_basis": {
            "file": "results-rust/rust-api-items.tsv",
            "items": len(items),
        },
        "usage_basis": {
            "static": "results/static-api-usage.tsv (BXSH scan; not Rust-authoritative)",
            "runtime": "results/runtime-api-counts.tsv (BXSH/reference traces)",
        },
        "api_items": {
            "total": len(items),
            "by_tier": dict(item_counts),
            "by_kind": {kind: dict(counts) for kind, counts in sorted(kind_counts.items())},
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
                    if item_totals_by_tier[tier]
                    else None,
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
    baseline_summary_path = bxsh_results / "tier-summary.json"
    if baseline_summary_path.exists():
        old = json.loads(baseline_summary_path.read_text(encoding="utf-8"))
        summary["comparison_vs_bxsh_baseline"] = {
            "baseline_api_items_by_tier": old.get("api_items", {}).get("by_tier"),
            "preview_api_items_by_tier": dict(item_counts),
            "baseline_qualified": {
                key: value.get("percent")
                for key, value in old.get("native_tests", {}).get("qualified", {}).items()
            },
            "preview_qualified": {
                key: value.get("percent") for key, value in summary["native_tests"]["qualified"].items()
            },
        }
    (out_dir / "tier-summary.json").write_text(
        json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    print(json.dumps(summary["api_items"]["by_tier"], sort_keys=True))
    print(json.dumps(summary["native_tests"]["qualified"], sort_keys=True))
    print("wrote provisional tier preview to %s" % out_dir)


if __name__ == "__main__":
    main()
