#!/usr/bin/env python3
"""Re-tier the fleet surface from the Rust-authoritative xsht surface extraction.

Usage comes from `rust-surface-files.jsonl.gz` (per-file canonical API ids,
constructs, effects, type forms, imports and transitive deps produced by
`xsht surface`), plus the Rust API catalog inventory `rust-api-items.tsv`
(`xsht api summary --format jsonl`). The tier rules, approximate test-tier
mapping, strict protected baseline and frontier blocker accounting match
`analyze_surface.py`; only the usage source changes from the BXSH scan to the
Rust frontend extractor. Runtime calls come from the pinned reference trace
workloads (`results/runtime-api-counts.tsv`); the frozen test mention map is
from the pinned `6aa5a740` XSH source (`xsh-ref`). ZXSH is not measured.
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
DEFAULT_INVENTORY = HERE.parent / "inventory"
DEFAULT_FRONTIER = HERE.parent / "frontier" / "frontier.tsv.gz"
DEFAULT_BASELINE = HERE.parent / "frontier" / "baseline.json"

CLI_MAIN_CONSTRUCT = "language.decl.cli-main"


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


def load_surface_files(path):
    rows = []
    with gzip.open(path, "rt", encoding="utf-8") as handle:
        for line in handle:
            if line.strip():
                rows.append(json.loads(line))
    return rows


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


def compute_reachability(files_by_repo):
    reachable = {}
    for repo, rows in files_by_repo.items():
        entries = [row["file"] for row in rows if CLI_MAIN_CONSTRUCT in row.get("constructs", [])]
        if not entries:
            reachable[repo] = {row["file"] for row in rows}
            continue
        deps_by_file = {row["file"]: row.get("deps", []) for row in rows}
        seen = set()
        stack = list(entries)
        while stack:
            current = stack.pop()
            if current in seen:
                continue
            seen.add(current)
            for dep in deps_by_file.get(current, []):
                if dep not in seen and dep in deps_by_file:
                    stack.append(dep)
        reachable[repo] = seen
    return reachable


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--rust-results", type=Path, default=DEFAULT_RUST_RESULTS)
    parser.add_argument("--bxsh-results", type=Path, default=DEFAULT_BXSH_RESULTS)
    parser.add_argument("--inventory-dir", type=Path, default=DEFAULT_INVENTORY)
    parser.add_argument("--frontier", type=Path, default=DEFAULT_FRONTIER)
    parser.add_argument("--baseline", type=Path, default=DEFAULT_BASELINE)
    parser.add_argument("--xsh-source", type=Path, required=True)
    parser.add_argument("--out", type=Path, default=DEFAULT_RUST_RESULTS)
    args = parser.parse_args()

    rust_results = args.rust_results.resolve()
    bxsh_results = args.bxsh_results.resolve()
    out_dir = args.out.resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    items = load_rust_items(rust_results / "rust-api-items.tsv")
    surface_files = load_surface_files(rust_results / "rust-surface-files.jsonl.gz")
    runtime, runtime_workloads = surface.load_runtime(bxsh_results)
    api_inv = load_rust_inventory(rust_results / "rust-api-inventory.jsonl.gz")
    runtime_event_kinds = set()
    for workload in runtime_workloads.get("workloads", []):
        runtime_event_kinds.update(workload.get("event_kinds", {}).keys())

    files_by_repo = defaultdict(list)
    for row in surface_files:
        files_by_repo[row["repo"]].append(row)
    reachable_by_repo = compute_reachability(files_by_repo)

    api_files = defaultdict(set)
    api_automation = defaultdict(set)
    api_automation_reachable = defaultdict(set)
    api_software = defaultdict(set)
    api_other = defaultdict(set)
    api_repos = defaultdict(set)
    module_automation = defaultdict(set)
    module_automation_reachable = defaultdict(set)
    module_software = defaultdict(set)
    module_other = defaultdict(set)
    module_repos = defaultdict(set)
    effect_auto = set()
    effect_soft = set()
    extra_api_ids = Counter()
    file_status = Counter()
    file_status_by_role = defaultdict(Counter)
    for row in surface_files:
        repo = row["repo"]
        role = row["role"]
        path = row["file"]
        key = (repo, path)
        file_status[row["status"]] += 1
        file_status_by_role[role][row["status"]] += 1
        reachable = path in reachable_by_repo.get(repo, set())
        for effect in row.get("effects", []):
            if role == "automation":
                effect_auto.add(effect)
            if role == "software":
                effect_soft.add(effect)
        seen_modules = set()
        for entry in row.get("api", []):
            api_id = entry["id"]
            if api_id not in items:
                extra_api_ids[api_id] += 1
                continue
            api_files[api_id].add(key)
            api_repos[api_id].add(repo)
            if role == "automation":
                api_automation[api_id].add(key)
                if reachable:
                    api_automation_reachable[api_id].add(key)
            elif role == "software":
                api_software[api_id].add(key)
            else:
                api_other[api_id].add(key)
            parts = api_id.split(".")
            if api_id.startswith("module.") and len(parts) >= 3:
                module = parts[1]
                seen_modules.add(module)
        for module in seen_modules:
            module_repos[module].add(repo)
            if role == "automation":
                module_automation[module].add(key)
                if reachable:
                    module_automation_reachable[module].add(key)
            elif role == "software":
                module_software[module].add(key)
            else:
                module_other[module].add(key)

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
        run = runtime.get(api_id, {"calls": 0, "workloads": []})
        stats[api_id] = {
            "files": len(api_files.get(api_id, set())),
            "automation_files": len(api_automation.get(api_id, set())),
            "automation_reachable_files": len(api_automation_reachable.get(api_id, set())),
            "software_files": len(api_software.get(api_id, set())),
            "other_files": len(api_other.get(api_id, set())),
            "runtime_calls": run["calls"],
            "runtime_workloads": run["workloads"],
            "test_mentions": test_mentions.get(api_id, 0),
            "repos": sorted(api_repos.get(api_id, set())),
        }

    for api_id, meta in items.items():
        if meta["kind"] != "module":
            continue
        module = meta["raw"]
        children = module_children(module)
        runtime_calls = sum(stats[child]["runtime_calls"] for child in children)
        mentions = sum(stats[child]["test_mentions"] for child in children)
        repos = sorted(set(module_repos.get(module, set())) | {repo for child in children for repo in stats[child]["repos"]})
        stats[api_id].update(
            {
                "automation_files": len(module_automation.get(module, set())),
                "automation_reachable_files": len(module_automation_reachable.get(module, set())),
                "software_files": len(module_software.get(module, set())),
                "other_files": len(module_other.get(module, set())),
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
        signals = []
        if meta.get("group") == "trace" and meta["raw"] in runtime_event_kinds:
            signals.append("runtime_event:" + meta["raw"])
            stats[api_id]["runtime_calls"] = 1
        stats[api_id]["signals"] = signals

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
            rationale = ["usage=xsht surface"]
            if stat.get("derived"):
                rationale.append(stat["derived"])
            if stat.get("test_proxy_module"):
                rationale.append("module-test-proxy=" + stat["test_proxy_module"])
            if meta["kind"] == "language-item":
                rationale.append("group=" + meta.get("group", ""))
                if stat.get("signals"):
                    rationale.append("signals=" + ";".join(stat["signals"]))
                rationale.append("direct rust language reference")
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

    def top_causes(counter, limit=15):
        return [
            {"first_cause": cause, "tests": count}
            for cause, count in sorted(counter.items(), key=lambda pair: (-pair[1], pair[0]))[:limit]
        ]

    blocker_by_tier = defaultdict(Counter)
    for (tier, cause), count in blocker_tier_counts.items():
        blocker_by_tier[tier][cause] += count

    tier_items = {}
    for tier in ("A", "B", "C", "D"):
        tier_items[tier] = sorted(api_id for api_id in items if tiers[api_id] == tier)
    tier_modules = {}
    for tier in ("A", "B", "C", "D"):
        tier_modules[tier] = sorted(
            items[api_id]["raw"] for api_id in tier_items[tier] if items[api_id]["kind"] == "module"
        )

    summary = {
        "schema": "bxsh-fleet-surface/rust-tiers/v1",
        "authoritative": True,
        "extractor": {
            "command": "xsht surface --format jsonl <files>",
            "xsht_binary_sha256": "e474373b7429e643fe7091b1e5b79ca7ae2931a53dd5c6a49921a21ed129defc",
            "xsh_branch": "feat/xsht-surface",
            "xsh_pr": "laputa-systems/xsh#1699",
            "xsh_commits": ["72b4db90e", "9086e8b4b"],
            "base": "cbfcff179",
            "status": "branch build from PR #1699; merged SHA and release binary pending",
        },
        "method": {
            "tier_a": "API item referenced by a Rust surface row in an automation-role repository (or reachable from a cli-main entry through deps) or observed in a traced automation workload",
            "tier_b": "not A, referenced by a Rust surface row in a software-role (Laputa stack) repository",
            "tier_c": "not A/B, general-purpose surface with at least one approximate native-test mention or module test proxy",
            "tier_d": "not A/B and no observed fleet or approximate native-test consumer (candidate for deprioritization; not a removal recommendation)",
            "language_items": "direct language.* references from xsht surface api rows; trace-group items also count observed runtime event kinds from the pinned reference trace workloads",
            "test_mapping": "approximate: test-tier map from stdlib file subject and API symbol mentions in the frozen 6aa5a740 XSH source; non-tests/xsh files and unmapped tests default to Tier C; protected counts are measured strict protected test ids",
        },
        "inventory_basis": {
            "file": "results-rust/rust-api-items.tsv",
            "items": len(items),
            "queryable_items_summary": json.loads((rust_results / "rust-api-summary.json").read_text(encoding="utf-8")).get("total_queryable_items")
            if (rust_results / "rust-api-summary.json").exists()
            else None,
        },
        "usage_basis": {
            "static": "results-rust/rust-surface-files.jsonl.gz (xsht surface authoritative extraction)",
            "files_extracted": len(surface_files),
            "file_status": dict(sorted(file_status.items())),
            "file_status_by_role": {role: dict(sorted(counts.items())) for role, counts in sorted(file_status_by_role.items())},
            "reachability": "cli-main construct entries (language.decl.cli-main) expanded through surface deps within each repository; repositories with no cli-main entry treat all files as reachable",
            "runtime": "results/runtime-api-counts.tsv (pinned reference xsht trace workloads)",
            "test_mentions": "frozen 6aa5a740 XSH source xsh-ref; new APIs added after 6aa5a740 have no corpus mentions and are flagged in gaps",
        },
        "api_items": {
            "total": len(items),
            "by_tier": dict(item_counts),
            "by_kind": {kind: dict(counts) for kind, counts in sorted(kind_counts.items())},
            "with_protected_test_mention": dict(item_protected_by_tier),
            "tier_d_items": tier_items["D"],
            "tier_modules": tier_modules,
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
        "top_blockers_overall": top_causes(blocker_counts),
        "top_blockers_by_tier": {
            tier: top_causes(blocker_by_tier[tier], 12) for tier in ("A", "B", "C", "D")
        },
        "top_lower_detail_families": top_causes(blocker_detail),
        "tier_effects": {
            "automation_effects": sorted(effect_auto),
            "software_effects": sorted(effect_soft),
        },
        "non_inventory_api_ids": dict(extra_api_ids.most_common(40)),
        "zxsh": {
            "status": "not measured",
            "reason": "no ZXSH qualification data exists in receipts/docs/roadmap",
        },
        "gaps": [
            "frozen test-mention map and native-tests denominators are from 6aa5a740; new modules/methods added later have no test-corpus mentions until the inventory is refreshed",
            "xsht surface extraction used the PR #1699 branch binary (sha256 e474373b...); rerun with the merged/release binary when the XSH captain publishes it",
            "mdevd-rs checkout missing (1 fleet file not extracted); xinfer non-git snapshot drifted from its pinned digest (40 files, pin_match=no)",
            "ZXSH is not measured",
        ],
    }
    bxsh_summary_path = bxsh_results / "tier-summary.json"
    if bxsh_summary_path.exists():
        bxsh_summary = json.loads(bxsh_summary_path.read_text(encoding="utf-8"))
        summary["comparison_vs_bxsh"] = {
            "bxsh_inventory_items": bxsh_summary.get("api_items", {}).get("total"),
            "bxsh_api_items_by_tier": bxsh_summary.get("api_items", {}).get("by_tier"),
            "bxsh_by_kind": bxsh_summary.get("api_items", {}).get("by_kind"),
            "bxsh_native_tests_by_tier": bxsh_summary.get("native_tests", {}).get("by_tier"),
            "bxsh_protected_by_tier": bxsh_summary.get("native_tests", {}).get("protected_by_tier"),
            "bxsh_qualified": {
                key: value.get("percent")
                for key, value in bxsh_summary.get("native_tests", {}).get("qualified", {}).items()
            },
        }
    (out_dir / "tier-summary.json").write_text(
        json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    print(json.dumps(summary["api_items"]["by_tier"], sort_keys=True))
    print(json.dumps({key: value["percent"] for key, value in summary["native_tests"]["qualified"].items()}, sort_keys=True))
    print("wrote authoritative tiers and qualification to %s" % out_dir)


if __name__ == "__main__":
    main()
