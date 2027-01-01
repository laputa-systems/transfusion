#!/usr/bin/env python3
"""Generate docs/fleet-donor-map.md from corpus/blood/fleet-mapping.json and
corpus/blood/capabilities.json.

Usage:
  python3 scripts/corpus/fleet_map.py          # write docs/fleet-donor-map.md
  python3 scripts/corpus/fleet_map.py --check  # exit non-zero if the doc is stale

Standard library only; Python 3.9+.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
from collections import Counter
from collections.abc import Mapping
from enum import Enum
from pathlib import Path
from typing import Any, Optional

ROOT = Path(__file__).resolve().parents[2]
MAPPING_PATH = ROOT / "corpus/blood/fleet-mapping.json"
CAPABILITIES_PATH = ROOT / "corpus/blood/capabilities.json"
DOC_PATH = ROOT / "docs/fleet-donor-map.md"
MAPPING_SCHEMA = "transfusion.blood-fleet-map/v1"
CAPABILITIES_SCHEMA = "transfusion.blood-capabilities/v1"
VERSION = "1 (source script; no compiled build revision)"


class Confidence(Enum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class Disposition(Enum):
    ADOPT_DONOR = "adopt-donor"
    STUDY_ONLY = "study-only"
    RETAIN_OWNED = "retain-owned"
    CATALOG_ONLY = "catalog-only"


class Verification(Enum):
    FOUND_IN_SNAPSHOT = "found-in-snapshot"
    VERIFIED_EXACT_REPO = "verified-exact-repo"
    VERIFIED_IN_PINNED_MONOREPO = "verified-in-pinned-monorepo"
    UNRESOLVED = "unresolved"


def parse_enum(enum_type: type[Enum], value: object, label: str) -> Enum:
    if not isinstance(value, str):
        raise ValueError("%s must be a string, got %r" % (label, value))
    try:
        return enum_type(value)
    except ValueError as exc:
        raise ValueError("%s has unsupported value %r" % (label, value)) from exc


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def require_mapping(value: object, label: str) -> Mapping[str, Any]:
    require(isinstance(value, Mapping), "%s must be an object" % label)
    return value


def require_list(value: object, label: str) -> list[Any]:
    require(isinstance(value, list), "%s must be a list" % label)
    return value


def require_nonempty_str(value: object, label: str) -> str:
    require(isinstance(value, str) and bool(value), "%s must be a non-empty string" % label)
    return value


def require_nonempty_str_list(value: object, label: str) -> list[str]:
    items = require_list(value, label)
    require(bool(items), "%s must not be empty" % label)
    for item in items:
        require_nonempty_str(item, label + " item")
    return items


def validate(mapping: object, capabilities: object) -> None:
    data = require_mapping(mapping, "fleet-mapping")
    require(data.get("schema") == MAPPING_SCHEMA, "unexpected fleet-mapping schema")
    require_nonempty_str(data.get("generated_on"), "generated_on")

    consumers = require_list(data.get("consumers"), "consumers")
    consumer_by_repo: dict[str, Mapping[str, Any]] = {}
    for index, raw in enumerate(consumers):
        consumer = require_mapping(raw, "consumers[%d]" % index)
        repo = require_nonempty_str(consumer.get("repo"), "consumers[%d].repo" % index)
        require(repo not in consumer_by_repo, "duplicate consumer repo %s" % repo)
        require_nonempty_str(consumer.get("revision"), "consumer %s revision" % repo)
        xsh_files = consumer.get("xsh_files")
        require(isinstance(xsh_files, int) and not isinstance(xsh_files, bool) and xsh_files >= 0, "consumer %s xsh_files" % repo)
        consumer_by_repo[repo] = consumer

    donors = require_list(data.get("donors"), "donors")
    donor_by_repo: dict[str, Mapping[str, Any]] = {}
    for index, raw in enumerate(donors):
        donor = require_mapping(raw, "donors[%d]" % index)
        repo = require_nonempty_str(donor.get("repo"), "donors[%d].repo" % index)
        require(repo not in donor_by_repo, "duplicate donor repo %s" % repo)
        require_nonempty_str(donor.get("revision"), "donor %s revision" % repo)
        parse_enum(Verification, donor.get("verification"), "donor %s verification" % repo)
        packages_count = donor.get("packages_count")
        require(
            isinstance(packages_count, int) and not isinstance(packages_count, bool) and packages_count >= 0,
            "donor %s packages_count" % repo,
        )
        donor_by_repo[repo] = donor

    mappings = require_list(data.get("mappings"), "mappings")
    mapping_ids: set[str] = set()
    consumer_backlinks: dict[str, set[str]] = {}
    donor_backlinks: dict[str, set[str]] = {}
    for index, raw in enumerate(mappings):
        item = require_mapping(raw, "mappings[%d]" % index)
        mapping_id = require_nonempty_str(item.get("id"), "mappings[%d].id" % index)
        require(mapping_id not in mapping_ids, "duplicate mapping id %s" % mapping_id)
        mapping_ids.add(mapping_id)
        donor_repo = require_nonempty_str(item.get("donor"), "%s donor" % mapping_id)
        consumer_repo = require_nonempty_str(item.get("consumer"), "%s consumer" % mapping_id)
        require(donor_repo in donor_by_repo, "%s references unknown donor %s" % (mapping_id, donor_repo))
        require(consumer_repo in consumer_by_repo, "%s references unknown consumer %s" % (mapping_id, consumer_repo))
        parse_enum(Confidence, item.get("confidence"), "%s confidence" % mapping_id)
        parse_enum(Disposition, item.get("proposed_disposition"), "%s disposition" % mapping_id)
        revisions = require_mapping(item.get("revisions"), "%s revisions" % mapping_id)
        require(
            revisions.get("donor") == donor_by_repo[donor_repo].get("revision"),
            "%s donor revision does not match donor entry" % mapping_id,
        )
        require(
            revisions.get("consumer") == consumer_by_repo[consumer_repo].get("revision"),
            "%s consumer revision does not match consumer entry" % mapping_id,
        )
        symbols = require_nonempty_str_list(item.get("relevant_symbols"), "%s relevant_symbols" % mapping_id)
        require(any(s.startswith("donor: ") for s in symbols), "%s relevant_symbols lacks donor side" % mapping_id)
        require(any(s.startswith("consumer: ") for s in symbols), "%s relevant_symbols lacks consumer side" % mapping_id)
        require_nonempty_str_list(item.get("semantic_differences"), "%s semantic_differences" % mapping_id)
        require_nonempty_str_list(item.get("qualification_requirements"), "%s qualification_requirements" % mapping_id)
        license_status = require_mapping(item.get("license_status"), "%s license_status" % mapping_id)
        for field in ("donor", "consumer", "assessment"):
            require_nonempty_str(license_status.get(field), "%s license_status.%s" % (mapping_id, field))
        consumer_backlinks.setdefault(consumer_repo, set()).add(mapping_id)
        donor_backlinks.setdefault(donor_repo, set()).add(mapping_id)

    backlinks = require_mapping(data.get("capability_backlinks"), "capability_backlinks")
    actual_consumer_links = require_mapping(backlinks.get("consumer_to_donors"), "consumer_to_donors")
    actual_donor_links = require_mapping(backlinks.get("donor_to_consumers"), "donor_to_consumers")
    for key in set(actual_consumer_links) | set(consumer_backlinks):
        links = require_list(actual_consumer_links.get(key, []), "consumer_to_donors[%s]" % key)
        linked_ids = {require_mapping(link, "consumer backlink").get("mapping_id") for link in links}
        require(
            linked_ids == consumer_backlinks.get(key, set()),
            "consumer backlinks do not match mappings for %s" % key,
        )
    for key in set(actual_donor_links) | set(donor_backlinks):
        links = require_list(actual_donor_links.get(key, []), "donor_to_consumers[%s]" % key)
        linked_ids = {require_mapping(link, "donor backlink").get("mapping_id") for link in links}
        require(
            linked_ids == donor_backlinks.get(key, set()),
            "donor backlinks do not match mappings for %s" % key,
        )

    counts = require_mapping(data.get("counts"), "counts")
    expected_counts = {
        "consumers": len(consumers),
        "consumers_with_xsh": sum(1 for consumer in consumers if consumer.get("xsh_files", 0) > 0),
        "consumers_in_fleet_catalog_tier_1_2": sum(1 for consumer in consumers if consumer.get("in_catalog") is True),
        "donors": len(donors),
        "mappings": len(mappings),
        "unresolved": len(require_list(data.get("unresolved"), "unresolved")),
    }
    for key, expected in expected_counts.items():
        require(counts.get(key) == expected, "counts.%s is %r, expected %r" % (key, counts.get(key), expected))

    cap_data = require_mapping(capabilities, "capabilities")
    require(cap_data.get("schema") == CAPABILITIES_SCHEMA, "unexpected capabilities schema")
    sources = require_mapping(cap_data.get("sources"), "capabilities.sources")
    cap_consumers = require_mapping(cap_data.get("consumers"), "capabilities.consumers")
    require(bool(sources), "capabilities.sources must not be empty")
    for key, raw in sources.items():
        source = require_mapping(raw, "capabilities.sources[%s]" % key)
        require_nonempty_str(source.get("revision"), "capability source %s revision" % key)
        served = require_list(source.get("serves_consumers"), "capability source %s serves_consumers" % key)
        for consumer in served:
            require(isinstance(consumer, str), "capability source %s serves_consumers item" % key)
    for repo in consumer_by_repo:
        require(repo in cap_consumers, "capabilities.consumers missing %s" % repo)
        entry = require_mapping(cap_consumers[repo], "capabilities.consumers[%s]" % repo)
        require(isinstance(entry.get("needs"), list), "capabilities.consumers[%s].needs" % repo)
    for item in mappings:
        donor_repo = item["donor"]
        donor_package = item.get("donor_package")
        key = donor_repo + ":" + donor_package if donor_package else donor_repo
        if key not in sources and donor_repo not in sources:
            raise ValueError("no capability source for donor %s" % key)
        if key in sources:
            served = sources[key].get("serves_consumers", [])
            require(item["consumer"] in served, "capability source %s does not list %s" % (key, item["consumer"]))


def load_data() -> tuple[Mapping[str, Any], Mapping[str, Any]]:
    mapping = json.loads(MAPPING_PATH.read_text())
    capabilities = json.loads(CAPABILITIES_PATH.read_text())
    validate(mapping, capabilities)
    return mapping, capabilities


def cell(text: object) -> str:
    if text is None:
        return ""
    return str(text).replace("|", "\\|").replace("\n", " ").strip()


def short_sha(sha: object, width: int = 12) -> str:
    if not sha:
        return "none"
    return str(sha)[:width]


def donor_label(donor: str, donor_package: Optional[str]) -> str:
    if donor_package:
        return "%s#%s" % (donor, donor_package)
    return donor


def unique_in_order(values: list[str]) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for value in values:
        if value not in seen:
            seen.add(value)
            out.append(value)
    return out


def render(mapping: Mapping[str, Any], capabilities: Mapping[str, Any]) -> str:
    generated_on = mapping.get("generated_on", "unknown")
    counts = mapping.get("counts", {})
    consumers = mapping.get("consumers", [])
    donors = mapping.get("donors", [])
    mappings = mapping.get("mappings", [])
    unresolved = mapping.get("unresolved", [])
    backlinks = mapping.get("capability_backlinks", {})
    consumer_back = backlinks.get("consumer_to_donors", {})
    donor_back = backlinks.get("donor_to_consumers", {})
    caps_sources = capabilities.get("sources", {})

    lines: list[str] = []
    add = lines.append

    add("# Blood donor capability map (preparation 2027-01)")
    add("")
    add(
        "Generated %s by scripts/corpus/fleet_map.py from "
        "`corpus/blood/fleet-mapping.json` and `corpus/blood/capabilities.json`. "
        "Do not edit by hand." % generated_on
    )
    add("")
    add(
        "Revision-bound bidirectional capability map between Blood ecosystem donor "
        "implementations and Tier 1/2 XSH consumers of the Laputa fleet. Candidate "
        "pairs are **not** drop-in claims and do not propose Blood as a production "
        "dependency of consumers; transfer is potential implementation, design or "
        "contract transfer into the XSH stack. Unaudited crypto is **study-only**; "
        "unconfirmed or GPL licenses are **study-only** unless cleared."
    )
    add("")

    fleet = mapping.get("fleet_source", {})
    blood = mapping.get("blood_source", {})
    watch = blood.get("blood_watch_snapshot", {})
    add("## Sources and revisions")
    add("")
    add("- Fleet catalog: `%s` at commit `%s` (%s); tiers %s; %s tier 1/2 repositories." % (
        fleet.get("catalog"),
        fleet.get("catalog_commit"),
        fleet.get("catalog_revision_source"),
        ", ".join(str(t) for t in fleet.get("tier_filter", [])),
        fleet.get("tier_1_2_repositories"),
    ))
    add("- Consumer revisions are local checkout `git rev-parse HEAD` values; `.xsh` counts are tracked files present on disk at that revision (`git ls-files '*.xsh'`). Language-record tags are only a `tags_note` because several tags lag actual `.xsh` presence.")
    add("- Blood pinned source: `%s` at `%s` (tree `%s`); pinned version %s." % (
        blood.get("pinned_source_repo"),
        blood.get("pinned_source_commit"),
        blood.get("pinned_source_tree"),
        blood.get("pinned_version"),
    ))
    add("- Blood-watch snapshot: `%s`, date %s, captured %s, %s repositories / %s owners, core commit `%s`." % (
        watch.get("source"),
        watch.get("date"),
        watch.get("captured_at"),
        watch.get("repositories"),
        watch.get("owners"),
        watch.get("core_commit"),
    ))
    add("")

    add("## Counts")
    add("")
    add("| Item | Count |")
    add("| --- | ---: |")
    for key in (
        "consumers",
        "consumers_with_xsh",
        "consumers_in_fleet_catalog_tier_1_2",
        "donors",
        "mappings",
        "unresolved",
    ):
        add("| %s | %s |" % (cell(key), cell(counts.get(key, "—"))))
    add("")
    conf_counts = counts.get("mappings_by_confidence") or dict(
        Counter(item["confidence"] for item in mappings)
    )
    disp_counts = counts.get("mappings_by_disposition") or dict(
        Counter(item["proposed_disposition"] for item in mappings)
    )
    verif_counts = counts.get("donors_by_verification") or dict(
        Counter(item.get("verification", "unknown") for item in donors)
    )
    add("Mappings by confidence: " + ", ".join(
        "%s %s" % (key, value) for key, value in sorted(conf_counts.items())
    ) + ".")
    add("")
    add("Mappings by disposition: " + ", ".join(
        "%s %s" % (key, value) for key, value in sorted(disp_counts.items())
    ) + ".")
    add("")
    add("Donors by verification: " + ", ".join(
        "%s %s" % (key, value) for key, value in sorted(verif_counts.items())
    ) + ".")
    add("")
    add("Capability inventory: %s sources (mapped sources listed below)." % len(caps_sources))
    add("")

    add("## Per-consumer map")
    add("")
    add("| Consumer | Tier | .xsh files | Candidate donors (confidence, disposition) | Confidence | Disposition |")
    add("| --- | ---: | ---: | --- | --- | --- |")
    for consumer in consumers:
        repo = consumer["repo"]
        rows = sorted(consumer_back.get(repo, []), key=lambda row: row["mapping_id"])
        if rows:
            candidate_cell = "<br>".join(
                "`%s` (%s, %s)" % (
                    donor_label(row["donor"], row.get("donor_package")),
                    row["confidence"],
                    row["disposition"],
                )
                for row in rows
            )
            confidence = ", ".join(unique_in_order([row["confidence"] for row in rows]))
            disposition = ", ".join(unique_in_order([row["disposition"] for row in rows]))
        else:
            candidate_cell = "none assessed in this pass"
            confidence = "—"
            disposition = "—"
        tier = consumer.get("tier")
        if tier is None:
            tier_text = "outside catalog" if not consumer.get("in_catalog", True) else "—"
        else:
            tier_text = str(tier)
        add("| %s | %s | %s | %s | %s | %s |" % (
            cell(repo),
            cell(tier_text),
            cell(consumer.get("xsh_files")),
            candidate_cell,
            cell(confidence),
            cell(disposition),
        ))
    add("")

    if unresolved:
        add("## Unresolved")
        add("")
        add("| Id | Consumer | Candidate donor | Verification | Reason | Next step |")
        add("| --- | --- | --- | --- | --- | --- |")
        for item in unresolved:
            add("| %s | %s | %s | %s | %s | %s |" % (
                cell(item.get("id")),
                cell(item.get("consumer")),
                cell(item.get("candidate_donor")),
                cell(item.get("verification")),
                cell(item.get("reason")),
                cell(item.get("next_step")),
            ))
        add("")

    add("## Per-donor back-links")
    add("")
    add("| Donor | Verification | Revision | License | Packages | Candidate consumers (confidence, disposition) |")
    add("| --- | --- | --- | --- | ---: | --- |")
    for donor in donors:
        repo = donor["repo"]
        rows = sorted(donor_back.get(repo, []), key=lambda row: row["mapping_id"])
        if rows:
            consumers_cell = "<br>".join(
                "`%s`%s (%s, %s)" % (
                    row["consumer"],
                    " #" + row["donor_package"] if row.get("donor_package") else "",
                    row["confidence"],
                    row["disposition"],
                )
                for row in rows
            )
        else:
            consumers_cell = "none"
        add("| %s | %s | %s | %s | %s | %s |" % (
            cell(repo),
            cell(donor.get("verification")),
            cell(short_sha(donor.get("revision"))),
            cell(donor.get("license")),
            cell(donor.get("packages_count")),
            consumers_cell,
        ))
    add("")

    add("## Mapped capability sources")
    add("")
    add("Only capability sources with at least one mapped consumer are listed; the full inventory is in `corpus/blood/capabilities.json`.")
    add("")
    add("| Source | Packages | Blood version | Revision | Consumers served | Capabilities |")
    add("| --- | ---: | --- | --- | --- | --- |")
    mapped_sources = []
    for key, source in caps_sources.items():
        served = source.get("serves_consumers") or []
        if not served:
            continue
        mapped_sources.append((key, source, served))
    for key, source, served in sorted(mapped_sources, key=lambda entry: entry[0].lower()):
        capabilities_list = source.get("capabilities") or []
        caps_text = "; ".join(capabilities_list[:2])
        if len(capabilities_list) > 2:
            caps_text += " (+%d more)" % (len(capabilities_list) - 2)
        add("| %s | %s | %s | %s | %s | %s |" % (
            cell(key),
            cell(source.get("packages_count")),
            cell(source.get("blood_version") or "unspecified"),
            cell(short_sha(source.get("revision"))),
            cell(", ".join(served)),
            cell(caps_text),
        ))
    add("")

    add("## Notes")
    add("")
    add("- Call every pair a **candidate donor** / potential implementation, design or contract transfer; never a drop-in replacement.")
    add("- Donor package counts count `package.blood` manifests in the cited revision tree (except `anomalyco/blood`, which records all package.blood manifests in the pinned tree). Monorepo sources are keyed `anomalyco/blood:<path>` in `corpus/blood/capabilities.json` and summarized by `anomalyco/blood`.")
    add("- Crypto-bearing donors (`anomalyco/blood-p2p`, `pkg/tls`, `pkg/http`, TLS-using packages, `blood-agent-suite`) remain study-only until independent security audit.")
    add("- `maria-rcks/brep` is GPL-3.0 and `spinualexandru/libwayland-blood` / `ikurotime/blood-pdf` have unconfirmed licenses; all three are study-only unless licensing is cleared.")
    add("- Preparation-only pass: no builds, qualification runs, frontier sweeps, pin promotion or consumer changes were performed.")
    add("")
    return "\n".join(lines)


def write_atomic(path: Path, text: str) -> None:
    """Replace path atomically so an interrupted write never leaves a partial doc.

    The temp file lives in the destination directory and is written, flushed
    and fsynced before os.replace, with mode 0644. Destination symlinks are
    replaced as links (never followed); a directory destination fails in
    os.replace and the temp file is removed. The rename is atomic on one
    filesystem; parent-directory crash durability is not claimed because the
    doc is regenerable.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp_name = tempfile.mkstemp(prefix=path.name + ".", suffix=".tmp", dir=str(path.parent))
    temp_path = Path(temp_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(text)
            handle.flush()
            os.fsync(handle.fileno())
        os.chmod(temp_path, 0o644)
        os.replace(temp_path, path)
    except BaseException:
        try:
            temp_path.unlink()
        except FileNotFoundError:
            pass
        raise


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="fleet_map.py",
        description="Generate docs/fleet-donor-map.md from the Blood fleet map data.",
        epilog=(
            "Examples:\n"
            "  python3 scripts/corpus/fleet_map.py\n"
            "  python3 scripts/corpus/fleet_map.py --check\n\n"
            "Ctrl-C before the atomic replace leaves an existing doc untouched."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="exit non-zero if docs/fleet-donor-map.md is stale or the map data is invalid",
    )
    parser.add_argument(
        "--version",
        action="version",
        version="fleet_map.py " + VERSION,
    )
    args = parser.parse_args(argv)
    try:
        mapping, capabilities = load_data()
        text = render(mapping, capabilities)
        if args.check:
            if not DOC_PATH.exists():
                sys.stderr.write("docs/fleet-donor-map.md is missing; regenerate with scripts/corpus/fleet_map.py\n")
                return 1
            existing = DOC_PATH.read_text()
            if existing != text:
                sys.stderr.write("docs/fleet-donor-map.md is stale; regenerate with scripts/corpus/fleet_map.py\n")
                return 1
            sys.stdout.write("docs/fleet-donor-map.md is up to date\n")
            return 0
        write_atomic(DOC_PATH, text)
        sys.stdout.write("wrote %s (%d bytes)\n" % (DOC_PATH.relative_to(ROOT), len(text.encode())))
        return 0
    except (OSError, ValueError) as exc:
        sys.stderr.write("fleet_map.py: error: %s\n" % exc)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
