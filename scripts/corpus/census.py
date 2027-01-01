#!/usr/bin/env python3
"""Render the Blood ecosystem census document.

Reads corpus/blood/sources.json (curated + qualification layers) and
corpus/blood/discovery.json (discovery layer) and writes
docs/blood-corpus-census.md. The JSON data is authoritative; this script only
formats it. Python stdlib only; no network and no builds.
"""

import argparse
import enum
import json
import os
import sys
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

sys.dont_write_bytecode = True

REPO = Path(__file__).resolve().parents[2]
SOURCES_REL = "corpus/blood/sources.json"
DISCOVERY_REL = "corpus/blood/discovery.json"
OUT_REL = "docs/blood-corpus-census.md"

SOURCES_SCHEMA = "transfusion.blood-corpus.sources/v3"
DISCOVERY_SCHEMA = "transfusion.blood-corpus.discovery/v1"
TOOL_VERSION = "1.0.0"


class CensusError(Exception):
    pass


class Tier(str, enum.Enum):
    P0 = "P0"
    P1 = "P1"
    P2 = "P2"


class Qualification(str, enum.Enum):
    ADMITTED = "admitted"
    DEFERRED = "deferred"
    STUDY_ONLY = "study-only"


class QueryStatus(str, enum.Enum):
    OK = "ok"
    ERROR = "error"


def die(message: str) -> None:
    raise CensusError(message)


def load_json(path: Any, expected_schema: str) -> Dict[str, Any]:
    path = Path(path)
    if not path.is_file():
        die("missing input: %s" % path)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        die("%s is not valid JSON: %s" % (path, exc))
    if not isinstance(data, dict):
        die("%s must be a JSON object" % path)
    schema = data.get("schema")
    if schema != expected_schema:
        die("%s schema is %r; expected %r" % (path, schema, expected_schema))
    return data


def validate_sources(sources_doc: Dict[str, Any]) -> None:
    for field_name in ("sources", "candidates"):
        rows = sources_doc.get(field_name)
        if not isinstance(rows, list):
            die("sources.json %s must be a list" % field_name)
        for row in rows:
            if not isinstance(row, dict):
                die("sources.json %s entry must be an object" % field_name)
            repo = row.get("repo")
            if not isinstance(repo, str) or "/" not in repo:
                die("sources.json %s entry has invalid repo: %r" % (field_name, repo))
            try:
                row["tier"] = Tier(row.get("tier"))
            except ValueError:
                die("%s has invalid tier %r" % (repo, row.get("tier")))
            try:
                row["qualification"] = Qualification(row.get("qualification"))
            except ValueError:
                die("%s has invalid qualification %r" % (repo, row.get("qualification")))


def validate_discovery(discovery_doc: Dict[str, Any]) -> None:
    snap = discovery_doc.get("snapshot")
    if not isinstance(snap, dict):
        die("discovery.json snapshot must be an object")
    fields = snap.get("fields")
    rows = snap.get("rows")
    if not isinstance(fields, list) or not isinstance(rows, list):
        die("discovery.json snapshot.fields and snapshot.rows must be lists")
    for row in rows:
        if not isinstance(row, list) or len(row) != len(fields):
            die("discovery.json snapshot row does not match fields")
    prov = discovery_doc.get("provenance") or {}
    search = prov.get("search") or {}
    queries = search.get("queries")
    if not isinstance(queries, list):
        die("discovery.json provenance.search.queries must be a list")
    for query in queries:
        if not isinstance(query, dict):
            die("discovery.json query entry must be an object")
        try:
            query["status"] = QueryStatus(query.get("status"))
        except ValueError:
            die("discovery.json query %r has invalid status %r" % (query.get("query"), query.get("status")))


def pct(part: int, total: int) -> str:
    if not total:
        return "0.0%"
    return "%.1f%%" % (100.0 * part / total)


def human_bytes(value: Optional[int]) -> str:
    if value is None:
        return "n/a"
    value = int(value)
    if value >= 1024 * 1024:
        return "%.2f MiB" % (value / (1024.0 * 1024.0))
    if value >= 1024:
        return "%.1f KiB" % (value / 1024.0)
    return "%d B" % value


def esc(text: Any) -> str:
    return str(text if text is not None else "").replace("|", "\\|").replace("\n", " ")


def counter_rows(counter: Dict[Any, int]) -> List[Tuple[Any, int]]:
    return sorted(counter.items(), key=lambda kv: (-kv[1], str(kv[0])))


def count_by(rows: List[Dict[str, Any]], keyfun: Callable[[Dict[str, Any]], Any]) -> Dict[Any, int]:
    counts: Dict[Any, int] = {}
    for row in rows:
        key = keyfun(row)
        counts[key] = counts.get(key, 0) + 1
    return counts


def table(headers: List[str], rows: List[Tuple[Any, ...]]) -> str:
    lines = ["| " + " | ".join(headers) + " |",
             "| " + " | ".join("---" for _ in headers) + " |"]
    for row in rows:
        lines.append("| " + " | ".join(esc(cell) for cell in row) + " |")
    return "\n".join(lines)


def render(sources_doc: Dict[str, Any], discovery_doc: Dict[str, Any]) -> str:
    sources = sources_doc["sources"]
    candidates = sources_doc["candidates"]
    curated = sources + candidates
    snap = discovery_doc["snapshot"]
    snap_fields = snap["fields"]
    snap_rows = [dict(zip(snap_fields, row)) for row in snap["rows"]]
    prov = discovery_doc["provenance"]
    summary = discovery_doc.get("summary") or {}

    lines: List[str] = []
    lines.append("<!-- generated from corpus/blood/*.json by scripts/corpus/census.py -->")
    lines.append("# Blood ecosystem census")
    lines.append("")
    lines.append("> Generated from `corpus/blood/*.json` by `scripts/corpus/census.py`; do not edit by hand. "
                 "Regenerate with `python3 scripts/corpus/census.py`.")
    lines.append("")
    lines.append("Data inputs: [corpus/blood/sources.json](../corpus/blood/sources.json) "
                 "(schema `%s`, curated and qualification layers) and "
                 "[corpus/blood/discovery.json](../corpus/blood/discovery.json) "
                 "(schema `%s`, discovery layer). Companion capability data "
                 "(not rendered here): [corpus/blood/capabilities.json](../corpus/blood/capabilities.json)." % (
                     sources_doc["schema"], discovery_doc["schema"]))
    lines.append("")
    lines.append("## Totals by layer")
    lines.append("")
    pinned_bytes = sum(int(r.get("blood_bytes") or 0) for r in sources)
    pinned_files = sum(int(r.get("blood_files") or 0) for r in sources)
    qual_counts = count_by(curated, lambda r: r["qualification"])
    tier_counts = count_by(curated, lambda r: r["tier"])
    layer_rows = [
        ("discovery: blood-watch snapshot", len(snap_rows),
         "`%s` @ `%s` (%s)" % (prov["snapshot"]["source_repo"], prov["snapshot"]["commit"][:12], prov["snapshot"]["date"]),
         "Metadata snapshot; forks, archived repos and experiments included; nothing vendored."),
        ("discovery: awesome-blood catalogue", len(discovery_doc["catalogues"]["awesome_blood"]["resources"]),
         "`hashgraph-online/awesome-blood` @ `%s`" % prov["catalogues"]["awesome_blood"]["commit"][:12],
         "README entries: %d; unique GitHub targets: %d; HOL registry linked, browser registry not queried." % (
             prov["catalogues"]["awesome_blood"]["readme"]["entries"],
             prov["catalogues"]["awesome_blood"]["readme"]["unique_github_targets"])),
        ("discovery: search queries", len(prov["search"]["queries"]),
         "%s queries, 50 results max each" % prov["search"]["endpoint"],
         "Query metadata recorded; %d Blood-related repos outside the snapshot retained in `search_discoveries`." % summary.get("search_discoveries_not_in_snapshot", 0)),
        ("discovery: extra verified repos", len(discovery_doc.get("extra_repos") or []),
         "repos API + default-branch head commit",
         "New repos not in the 2026-12-24 snapshot; metadata-only, latest commit resolved."),
        ("discovery: first-party monorepo", discovery_doc["monorepo"]["package_count"],
         "`anomalyco/blood` @ `%s` (snapshot core `%s`)" % (
             discovery_doc["monorepo"]["pinned_source_commit"][:12],
             (discovery_doc["monorepo"].get("snapshot_core_commit") or "")[:12]),
         "Packages: %d top-level of %d manifests; apps: %d; first-party corpus not duplicated as donor rows." % (
             discovery_doc["monorepo"]["top_level_package_count"],
             discovery_doc["monorepo"]["package_count"],
             discovery_doc["monorepo"]["app_count"])),
        ("curated: pinned sources", len(sources),
         "`sources` array at pinned commits",
         "%d `.blood` files, %d bytes (%s) measured at pins." % (pinned_files, pinned_bytes, human_bytes(pinned_bytes))),
        ("curated: additions", len(candidates),
         "`candidates` array, metadata-only",
         "Verified via `repos/<owner>/<repo>` and default-branch head commit only; no `.blood` blob counts measured."),
        ("qualification: admitted", qual_counts.get(Qualification.ADMITTED, 0),
         "`qualification: admitted`",
         "P0/P1 vendored slices and acquired manifests actually checked, tested or vendored."),
        ("qualification: deferred", qual_counts.get(Qualification.DEFERRED, 0),
         "`qualification: deferred`",
         "Not yet acquired/built/tested; includes license-ineligible (unconfirmed/review-needed) rows."),
        ("qualification: study-only", qual_counts.get(Qualification.STUDY_ONLY, 0),
         "`qualification: study-only`",
         "GPL-2.0/GPL-3.0 or declared unaudited crypto; study without reuse or import."),
    ]
    lines.append(table(["Layer", "Rows", "Provenance", "Notes"], layer_rows))
    lines.append("")
    lines.append("## Curated corpus totals by tier, license, role and qualification")
    lines.append("")
    lines.append("### By tier")
    lines.append("")
    tier_keys = sorted(tier_counts.keys(), key=lambda tier: tier.value)
    tier_table: List[Tuple[Any, ...]] = []
    for tier in tier_keys:
        pin = sum(1 for r in sources if r["tier"] == tier)
        add = sum(1 for r in candidates if r["tier"] == tier)
        tier_table.append((tier.value, pin, add, pin + add,
                           sum(int(r.get("blood_files") or 0) for r in curated if r["tier"] == tier),
                           sum(int(r.get("blood_bytes") or 0) for r in curated if r["tier"] == tier)))
    tier_table.append(("total", len(sources), len(candidates), len(curated), pinned_files, pinned_bytes))
    lines.append(table(["Tier", "Pinned rows", "Addition rows", "Total", "Pinned .blood files", "Pinned bytes"], tier_table))
    lines.append("")
    lines.append("### By license (declared metadata; component review still required)")
    lines.append("")
    lic_pin = count_by(sources, lambda r: r.get("license_metadata") or "unstated")
    lic_add = count_by(candidates, lambda r: r.get("license_metadata") or "unstated")
    lic_rows: List[Tuple[Any, ...]] = []
    for lic in sorted(set(list(lic_pin.keys()) + list(lic_add.keys())), key=lambda k: (-(lic_pin.get(k, 0) + lic_add.get(k, 0)), str(k))):
        lic_rows.append((lic, lic_pin.get(lic, 0), lic_add.get(lic, 0), lic_pin.get(lic, 0) + lic_add.get(lic, 0)))
    lines.append(table(["License metadata", "Pinned rows", "Addition rows", "Total"], lic_rows))
    lines.append("")
    review_pin = count_by(sources, lambda r: r.get("license_review") or "unstated")
    lines.append("License review status (pinned rows): " + ", ".join(
        "`%s` %d" % (k, v) for k, v in counter_rows(review_pin)) + ".")
    lines.append("")
    lines.append("### By role")
    lines.append("")
    role_pin = count_by(sources, lambda r: r.get("role") or "unstated")
    role_add = count_by(candidates, lambda r: r.get("role") or "unstated")
    role_rows: List[Tuple[Any, ...]] = []
    for role in sorted(set(list(role_pin.keys()) + list(role_add.keys())), key=lambda k: (-(role_pin.get(k, 0) + role_add.get(k, 0)), str(k))):
        role_rows.append((role, role_pin.get(role, 0), role_add.get(role, 0), role_pin.get(role, 0) + role_add.get(role, 0)))
    lines.append(table(["Role", "Pinned rows", "Addition rows", "Total"], role_rows))
    lines.append("")
    lines.append("### By qualification")
    lines.append("")
    q_rows: List[Tuple[Any, ...]] = []
    for qualification in (Qualification.ADMITTED, Qualification.DEFERRED, Qualification.STUDY_ONLY):
        total = qual_counts.get(qualification, 0)
        q_rows.append((qualification.value, sum(1 for r in sources if r["qualification"] == qualification),
                       sum(1 for r in candidates if r["qualification"] == qualification),
                       total, pct(total, len(curated))))
    lines.append(table(["Qualification", "Pinned rows", "Addition rows", "Total", "Share"], q_rows))
    lines.append("")
    admitted_rows = [(r["repo"], r["tier"].value, r.get("role"), r.get("license_metadata"))
                     for r in curated if r["qualification"] == Qualification.ADMITTED]
    lines.append("Admitted (qualification corpus start set): " + ", ".join(
        "`%s` (%s)" % (x[0], x[1]) for x in sorted(admitted_rows)) + ".")
    study_rows = [(r["repo"], r["tier"].value, r.get("license_metadata"))
                  for r in curated if r["qualification"] == Qualification.STUDY_ONLY]
    lines.append("")
    lines.append("Study-only: " + ", ".join(
        "`%s` (%s, %s)" % (x[0], x[1], x[2]) for x in sorted(study_rows)) + ".")
    lines.append("")
    lines.append("## Top 20 curated sources by size")
    lines.append("")
    top = sorted(curated, key=lambda r: (-(int(r.get("blood_bytes") or 0)), r["repo"]))[:20]
    top_rows: List[Tuple[Any, ...]] = []
    for i, r in enumerate(top, 1):
        top_rows.append((i, r["repo"], r["tier"].value, r.get("role"), r["qualification"].value,
                         r.get("license_metadata"), r.get("blood_files", "n/a"),
                         r.get("blood_bytes", "n/a"),
                         human_bytes(r.get("blood_bytes")) if r.get("blood_bytes") is not None else "n/a (metadata-only)"))
    lines.append(table(["#", "Repo", "Tier", "Role", "Qualification", "License", ".blood files", ".blood bytes", "Size"], top_rows))
    lines.append("")
    lines.append("## Top 20 discovery snapshot repositories by `bloodBytes`")
    lines.append("")
    snap_top = sorted(snap_rows, key=lambda r: (-(r.get("bloodBytes") or 0), r.get("repo") or ""))[:20]
    snap_top_rows: List[Tuple[Any, ...]] = []
    for i, r in enumerate(snap_top, 1):
        snap_top_rows.append((i, r.get("repo"), r.get("group"), r.get("license") or "none",
                              r.get("files"), r.get("lines"), r.get("testLines"),
                              r.get("bloodBytes"), human_bytes(r.get("bloodBytes")),
                              r.get("stars"), r.get("archived")))
    lines.append(table(["#", "Repo", "Group", "License", "Files", "Lines", "Test lines", "bloodBytes", "Size", "Stars", "Archived"], snap_top_rows))
    lines.append("")
    lines.append("## Discovery index summary")
    lines.append("")
    sp = prov["snapshot"]
    lines.append("- Snapshot: `%s` `%s` @ `%s`, date `%s`, capturedAt `%s`, %d bytes, sha256 `%s`." % (
        sp["source_repo"], sp["path"], sp["commit"], sp["date"], sp["capturedAt"], sp["bytes"], sp["sha256"]))
    lines.append("- Retrieval date: `%s`; read-only GitHub metadata (`gh api`), no source vendored and no pin promoted." % discovery_doc.get("retrieved_at"))
    snap_totals = sp.get("totals") or {}
    lines.append("- Snapshot totals: repos %s, owners %s, files %s, lines %s, codeLines %s, bloodBytes %s." % (
        snap_totals.get("repos"), snap_totals.get("owners"), snap_totals.get("files"),
        snap_totals.get("lines"), snap_totals.get("codeLines"),
        sum(int(r.get("bloodBytes") or 0) for r in snap_rows)))
    groups = count_by(snap_rows, lambda r: r.get("group") or "?")
    group_rows: List[Tuple[Any, ...]] = []
    for group in sorted(groups.keys(), key=lambda g: (-groups[g], str(g))):
        g_rows = [r for r in snap_rows if (r.get("group") or "?") == group]
        group_rows.append((group, len(g_rows), sum(int(r.get("files") or 0) for r in g_rows),
                           sum(int(r.get("lines") or 0) for r in g_rows),
                           sum(int(r.get("codeLines") or 0) for r in g_rows),
                           sum(int(r.get("bloodBytes") or 0) for r in g_rows)))
    lines.append("")
    lines.append("### Snapshot groups")
    lines.append("")
    lines.append(table(["Group", "Repos", "Files", "Lines", "Code lines", "bloodBytes"], group_rows))
    lines.append("")
    lines.append("### Snapshot license distribution (top 12)")
    lines.append("")
    slam = count_by(snap_rows, lambda r: r.get("license") or "none reported")
    lic_snap_rows: List[Tuple[Any, ...]] = [(lic, count, pct(count, len(snap_rows))) for lic, count in counter_rows(slam)[:12]]
    lines.append(table(["License", "Repos", "Share"], lic_snap_rows))
    lines.append("")
    owners = count_by(snap_rows, lambda r: r.get("owner") or "?")
    arch = sum(1 for r in snap_rows if r.get("archived"))
    lines.append("Archived repositories in snapshot: %d. Top owners: %s." % (
        arch, ", ".join("`%s` (%d)" % (o, c) for o, c in counter_rows(owners)[:10])))
    lines.append("")
    lines.append("### Catalogues and HOL registry")
    lines.append("")
    awp = prov["catalogues"]["awesome_blood"]
    lines.append("- `hashgraph-online/awesome-blood` @ `%s`: README %d entries, %d unique GitHub targets (sha256 `%s`); "
                 "`blood.json` %d resources across %d categories, %d unique GitHub repos (sha256 `%s`)." % (
                     awp["commit"], awp["readme"]["entries"], awp["readme"]["unique_github_targets"],
                     awp["readme"]["sha256"], awp["catalog_index"]["total"], len(awp["catalog_index"]["categories"]),
                     awp["catalog_index"]["unique_github_repos"], awp["catalog_index"]["sha256"]))
    hol = awp["hol_registry"]
    lines.append("- HOL registry: `%s` linked from README (not queried; browser registry). Machine-readable index: `%s`; scanner: `%s`." % (
        hol["url"], hol["machine_readable_index"], hol["scanner_repo"]))
    lines.append("")
    lines.append("### Bounded search queries")
    lines.append("")
    q_rows: List[Tuple[Any, ...]] = []
    for q in prov["search"]["queries"]:
        if q["status"] is QueryStatus.OK:
            shown = q.get("top_relevant_results") or q.get("top_results_by_stars", [])
            q_rows.append((q["query"], q["status"].value, q.get("total_count"), q.get("returned"),
                           q.get("relevant_returned"), ", ".join(shown[:3])))
        else:
            q_rows.append((q["query"], q["status"].value, q.get("total_count"), q.get("returned"), 0, q.get("error", "")))
    lines.append(table(["Query", "Status", "Total count", "Returned", "Blood-related", "Top 3 Blood-related by stars"], q_rows))
    lines.append("")
    lines.append("### First-party monorepo inventory")
    lines.append("")
    mono = discovery_doc["monorepo"]
    lines.append("- `anomalyco/blood` pinned source `%s`, snapshot core `%s`, latest dev observed (metadata only) `%s`." % (
        mono["pinned_source_commit"], mono.get("snapshot_core_commit"), mono.get("latest_dev_observed_commit")))
    pkg_names = [p["name"] or p["path"] for p in mono["packages"] if p["path"].count("/") == 2]
    lines.append("- Packages: %d manifests (%d top-level): %s." % (
        mono["package_count"], mono["top_level_package_count"], ", ".join("`%s`" % n for n in pkg_names)))
    lines.append("- Apps: %d: %s." % (mono["app_count"], ", ".join("`%s`" % (a["name"] or a["path"]) for a in mono["apps"])))
    lines.append("")
    lines.append("### Extra repos discovered beyond the snapshot")
    lines.append("")
    extra_rows: List[Tuple[Any, ...]] = []
    for r in discovery_doc.get("extra_repos") or []:
        extra_rows.append((r.get("repo"), r.get("commit"), (r.get("commit_date") or "")[:10],
                           r.get("license") or "unconfirmed", r.get("stars"), r.get("default_branch"),
                           esc((r.get("description") or "")[:88])))
    lines.append(table(["Repo", "Head commit", "Commit date", "License", "Stars", "Branch", "Description"],
                       extra_rows))
    lines.append("")
    lines.append("### Search discoveries outside the snapshot")
    lines.append("")
    sd = discovery_doc.get("search_discoveries") or []
    lines.append("%d Blood-related repos found by the bounded searches were not in the blood-watch snapshot; all are metadata-only and unverified." % len(sd))
    if sd:
        lines.append("")
        lines.append("Top 15 by stars:")
        lines.append("")
        lines.append(table(["Repo", "Stars", "License", "Pushed", "Description"],
                           [(r.get("repo"), r.get("stars"), r.get("license") or "unconfirmed",
                             (r.get("pushed_at") or "")[:10], esc((r.get("description") or "")[:88]))
                            for r in sd[:15]]))
    lines.append("")
    lines.append("### Transitive manifest references")
    lines.append("")
    tr = discovery_doc.get("transitive_references") or {}
    lines.append("%d declared/locked references recorded from curated rows and vendored slice manifests." % len(tr.get("references") or []))
    lines.append("")
    lines.append(tr.get("not_attempted") or "")
    lines.append("")
    lines.append("## Curated additions (metadata-only verification)")
    lines.append("")
    add_rows: List[Tuple[Any, ...]] = []
    for r in candidates:
        add_rows.append((r["repo"], r["tier"].value, r.get("role"), r["qualification"].value,
                         r.get("license_metadata"), r.get("commit"),
                         (r.get("notes") or "")[:110]))
    lines.append(table(["Repo", "Tier", "Role", "Qualification", "License", "Head commit", "Notes"], add_rows))
    lines.append("")
    lines.append("## Unverified and deferred items")
    lines.append("")
    lines.append("- Curated additions are metadata-only: manifest/tree contents, `.blood` blob counts, platform support and test evidence were not fetched or run.")
    lines.append("- `fleet-mapping.json` was not present in this worktree at generation; capabilities cross-reference it by name only.")
    lines.append("- Head commits for additions are resolved at retrieval time and are not registry pins; no pin was advanced.")
    lines.append("- The HOL browser registry was not queried; `blood.json` from the pinned awesome-blood commit is the machine-readable catalogue.")
    lines.append("- Transitive dependency closure was extracted only from local curated metadata and vendored slice manifests, not from all %d snapshot repositories." % len(snap_rows))
    lines.append("")
    return "\n".join(lines)


def write_atomic(out: Path, text: str) -> None:
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_name(out.name + ".tmp.%d" % os.getpid())
    try:
        with open(tmp, "w", encoding="utf-8") as handle:
            handle.write(text)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp, out)
    finally:
        if tmp.exists():
            tmp.unlink()


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description=__doc__.splitlines()[0],
        epilog="Examples:\n"
               "  python3 scripts/corpus/census.py\n"
               "  python3 scripts/corpus/census.py --check\n"
               "  python3 scripts/corpus/census.py --out docs/blood-corpus-census.md",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--sources", default=str(REPO / SOURCES_REL), help="sources.json path (default: corpus/blood/sources.json)")
    parser.add_argument("--discovery", default=str(REPO / DISCOVERY_REL), help="discovery.json path (default: corpus/blood/discovery.json)")
    parser.add_argument("--out", default=str(REPO / OUT_REL), help="census markdown output path (default: docs/blood-corpus-census.md)")
    parser.add_argument("--check", action="store_true", help="verify the output file is current instead of writing")
    parser.add_argument("--version", action="version", version="census.py %s" % TOOL_VERSION)
    args = parser.parse_args(argv)
    try:
        sources_doc = load_json(args.sources, SOURCES_SCHEMA)
        discovery_doc = load_json(args.discovery, DISCOVERY_SCHEMA)
        validate_sources(sources_doc)
        validate_discovery(discovery_doc)
        text = render(sources_doc, discovery_doc) + "\n"
    except CensusError as exc:
        print("census: %s" % exc, file=sys.stderr)
        return 1
    out = Path(args.out)
    if args.check:
        if not out.is_file():
            print("census: %s is missing" % out, file=sys.stderr)
            return 1
        if out.read_text(encoding="utf-8") != text:
            print("census: %s is stale; run python3 scripts/corpus/census.py" % out, file=sys.stderr)
            return 1
        print("census: %s is current" % out)
        return 0
    write_atomic(out, text)
    print("wrote %s (%d bytes)" % (out, len(text.encode("utf-8"))))
    return 0


if __name__ == "__main__":
    sys.exit(main())
