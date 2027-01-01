#!/usr/bin/env python3
"""Generate or check docs/fleet-donor-map.md from the Blood fleet map data.

Standard library only; Python 3.9+.
"""
from __future__ import annotations

import argparse
import json
import os
import signal
import sys
import tempfile
from collections import Counter
from collections.abc import Mapping
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import NoReturn, TypeVar

ROOT = Path(__file__).resolve().parents[2]
MAPPING_PATH = ROOT / "corpus/blood/fleet-mapping.json"
CAPABILITIES_PATH = ROOT / "corpus/blood/capabilities.json"
DOC_PATH = ROOT / "docs/fleet-donor-map.md"
MAPPING_SCHEMA = "transfusion.blood-fleet-map/v1"
CAPABILITIES_SCHEMA = "transfusion.blood-capabilities/v1"
STUDY_ONLY_LICENSES = frozenset({"GPL-3.0", "NOASSERTION"})
STUDY_ONLY_CRYPTO_MARKERS = ("unaudited", "not audited", "security audit", "study-only")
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


EnumT = TypeVar("EnumT", bound=Enum)


@dataclass(frozen=True)
class Consumer:
    repo: str
    tier: int | None
    revision: str
    xsh_files: int
    in_catalog: bool


@dataclass(frozen=True)
class Donor:
    repo: str
    revision: str
    verification: Verification
    license: str
    packages_count: int


@dataclass(frozen=True)
class MappingEntry:
    id: str
    donor: str
    donor_package: str | None
    consumer: str
    confidence: Confidence
    disposition: Disposition
    verification: Verification


@dataclass(frozen=True)
class UnresolvedEntry:
    id: str
    consumer: str
    candidate_donor: str
    verification: Verification
    reason: str
    next_step: str


@dataclass(frozen=True)
class FleetSource:
    catalog: str
    catalog_commit: str
    catalog_revision_source: str
    tier_filter: tuple[int, ...]
    tier_1_2_repositories: int


@dataclass(frozen=True)
class BloodSource:
    pinned_version: str
    pinned_source_repo: str
    pinned_source_commit: str
    pinned_source_tree: str
    watch_source: str
    watch_date: str
    watch_captured_at: str
    watch_repositories: int
    watch_owners: int
    watch_core_commit: str


@dataclass(frozen=True)
class Counts:
    consumers: int
    consumers_with_xsh: int
    consumers_in_fleet_catalog_tier_1_2: int
    donors: int
    mappings: int
    unresolved: int
    mappings_by_confidence: dict[str, int]
    mappings_by_disposition: dict[str, int]
    donors_by_verification: dict[str, int]


@dataclass(frozen=True)
class MappingDocument:
    generated_on: str
    fleet_source: FleetSource
    blood_source: BloodSource
    consumers: tuple[Consumer, ...]
    donors: tuple[Donor, ...]
    mappings: tuple[MappingEntry, ...]
    unresolved: tuple[UnresolvedEntry, ...]
    counts: Counts


@dataclass(frozen=True)
class CapabilitySource:
    key: str
    packages_count: int
    revision: str
    blood_version: str | None
    capabilities: tuple[str, ...]
    serves_consumers: tuple[str, ...]
    crypto: str | None


@dataclass(frozen=True)
class CapabilityDocument:
    sources: dict[str, CapabilitySource]
    consumer_needs: dict[str, tuple[str, ...]]


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def require_mapping(value: object, label: str) -> Mapping[str, object]:
    if not isinstance(value, Mapping):
        raise ValueError("%s must be an object" % label)
    return value


def require_list(value: object, label: str) -> list[object]:
    if not isinstance(value, list):
        raise ValueError("%s must be a list" % label)
    return value


def require_nonempty_str(value: object, label: str) -> str:
    if not isinstance(value, str) or not value:
        raise ValueError("%s must be a non-empty string" % label)
    return value


def require_optional_str(value: object, label: str) -> str | None:
    if value is None:
        return None
    return require_nonempty_str(value, label)


def require_int(value: object, label: str, minimum: int = 0) -> int:
    if not isinstance(value, int) or isinstance(value, bool) or value < minimum:
        raise ValueError("%s must be an integer >= %d" % (label, minimum))
    return value


def require_str_list(value: object, label: str) -> tuple[str, ...]:
    items = require_list(value, label)
    out = []
    for item in items:
        out.append(require_nonempty_str(item, label + " item"))
    return tuple(out)


def require_nonempty_str_list(value: object, label: str) -> tuple[str, ...]:
    items = require_str_list(value, label)
    require(bool(items), "%s must not be empty" % label)
    return items


def parse_enum(enum_type: type[EnumT], value: object, label: str) -> EnumT:
    text = require_nonempty_str(value, label)
    try:
        return enum_type(text)
    except ValueError as exc:
        raise ValueError("%s has unsupported value %r" % (label, text)) from exc


def parse_fleet_source(raw: object) -> FleetSource:
    data = require_mapping(raw, "fleet_source")
    tier_filter_raw = require_list(data.get("tier_filter"), "fleet_source.tier_filter")
    tier_filter = tuple(require_int(item, "fleet_source.tier_filter item", 1) for item in tier_filter_raw)
    return FleetSource(
        catalog=require_nonempty_str(data.get("catalog"), "fleet_source.catalog"),
        catalog_commit=require_nonempty_str(data.get("catalog_commit"), "fleet_source.catalog_commit"),
        catalog_revision_source=require_nonempty_str(data.get("catalog_revision_source"), "fleet_source.catalog_revision_source"),
        tier_filter=tier_filter,
        tier_1_2_repositories=require_int(data.get("tier_1_2_repositories"), "fleet_source.tier_1_2_repositories"),
    )


def parse_blood_source(raw: object) -> BloodSource:
    data = require_mapping(raw, "blood_source")
    watch = require_mapping(data.get("blood_watch_snapshot"), "blood_source.blood_watch_snapshot")
    return BloodSource(
        pinned_version=require_nonempty_str(data.get("pinned_version"), "blood_source.pinned_version"),
        pinned_source_repo=require_nonempty_str(data.get("pinned_source_repo"), "blood_source.pinned_source_repo"),
        pinned_source_commit=require_nonempty_str(data.get("pinned_source_commit"), "blood_source.pinned_source_commit"),
        pinned_source_tree=require_nonempty_str(data.get("pinned_source_tree"), "blood_source.pinned_source_tree"),
        watch_source=require_nonempty_str(watch.get("source"), "blood_source.blood_watch_snapshot.source"),
        watch_date=require_nonempty_str(watch.get("date"), "blood_source.blood_watch_snapshot.date"),
        watch_captured_at=require_nonempty_str(watch.get("captured_at"), "blood_source.blood_watch_snapshot.captured_at"),
        watch_repositories=require_int(watch.get("repositories"), "blood_source.blood_watch_snapshot.repositories"),
        watch_owners=require_int(watch.get("owners"), "blood_source.blood_watch_snapshot.owners"),
        watch_core_commit=require_nonempty_str(watch.get("core_commit"), "blood_source.blood_watch_snapshot.core_commit"),
    )


def parse_counts(raw: object, expected: Counts) -> Counts:
    data = require_mapping(raw, "counts")
    for field in (
        "consumers",
        "consumers_with_xsh",
        "consumers_in_fleet_catalog_tier_1_2",
        "donors",
        "mappings",
        "unresolved",
        "mappings_by_confidence",
        "mappings_by_disposition",
        "donors_by_verification",
    ):
        value = getattr(expected, field)
        require(data.get(field) == value, "counts.%s is %r, expected %r" % (field, data.get(field), value))
    return expected


def parse_mapping_document(raw: object) -> MappingDocument:
    data = require_mapping(raw, "fleet-mapping")
    require(require_nonempty_str(data.get("schema"), "schema") == MAPPING_SCHEMA, "unexpected fleet-mapping schema")
    generated_on = require_nonempty_str(data.get("generated_on"), "generated_on")
    fleet_source = parse_fleet_source(data.get("fleet_source"))
    blood_source = parse_blood_source(data.get("blood_source"))

    consumers_list = require_list(data.get("consumers"), "consumers")
    consumers: list[Consumer] = []
    consumer_by_repo: dict[str, Consumer] = {}
    for index, item_raw in enumerate(consumers_list):
        item = require_mapping(item_raw, "consumers[%d]" % index)
        repo = require_nonempty_str(item.get("repo"), "consumers[%d].repo" % index)
        require(repo not in consumer_by_repo, "duplicate consumer repo %s" % repo)
        require_nonempty_str(item.get("name"), "consumer %s name" % repo)
        require_nonempty_str(item.get("revision"), "consumer %s revision" % repo)
        require_optional_str(item.get("revision_source"), "consumer %s revision_source" % repo)
        require(isinstance(item.get("tags_note"), str), "consumer %s tags_note" % repo)
        tier_raw = item.get("tier")
        if tier_raw is not None:
            require_int(tier_raw, "consumer %s tier" % repo, 1)
        in_catalog = item.get("in_catalog", True)
        require(isinstance(in_catalog, bool), "consumer %s in_catalog" % repo)
        consumer = Consumer(
            repo=repo,
            tier=tier_raw,
            revision=require_nonempty_str(item.get("revision"), "consumer %s revision" % repo),
            xsh_files=require_int(item.get("xsh_files"), "consumer %s xsh_files" % repo),
            in_catalog=in_catalog,
        )
        consumer_by_repo[repo] = consumer
        consumers.append(consumer)

    donors_list = require_list(data.get("donors"), "donors")
    donors: list[Donor] = []
    donor_by_repo: dict[str, Donor] = {}
    for index, item_raw in enumerate(donors_list):
        item = require_mapping(item_raw, "donors[%d]" % index)
        repo = require_nonempty_str(item.get("repo"), "donors[%d].repo" % index)
        require(repo not in donor_by_repo, "duplicate donor repo %s" % repo)
        require_optional_str(item.get("license_note"), "donor %s license_note" % repo)
        if item.get("blood_watch_commit") is not None:
            require_nonempty_str(item.get("blood_watch_commit"), "donor %s blood_watch_commit" % repo)
        donor = Donor(
            repo=repo,
            revision=require_nonempty_str(item.get("revision"), "donor %s revision" % repo),
            verification=parse_enum(Verification, item.get("verification"), "donor %s verification" % repo),
            license=require_nonempty_str(item.get("license"), "donor %s license" % repo),
            packages_count=require_int(item.get("packages_count"), "donor %s packages_count" % repo),
        )
        donor_by_repo[repo] = donor
        donors.append(donor)

    mappings_list = require_list(data.get("mappings"), "mappings")
    mappings: list[MappingEntry] = []
    mapping_by_id: dict[str, MappingEntry] = {}
    consumer_backlinks: dict[str, set[str]] = {}
    donor_backlinks: dict[str, set[str]] = {}
    for index, item_raw in enumerate(mappings_list):
        item = require_mapping(item_raw, "mappings[%d]" % index)
        mapping_id = require_nonempty_str(item.get("id"), "mappings[%d].id" % index)
        require(mapping_id not in mapping_by_id, "duplicate mapping id %s" % mapping_id)
        donor_repo = require_nonempty_str(item.get("donor"), "%s donor" % mapping_id)
        consumer_repo = require_nonempty_str(item.get("consumer"), "%s consumer" % mapping_id)
        require(donor_repo in donor_by_repo, "%s references unknown donor %s" % (mapping_id, donor_repo))
        require(consumer_repo in consumer_by_repo, "%s references unknown consumer %s" % (mapping_id, consumer_repo))
        donation_verification = parse_enum(Verification, item.get("verification"), "%s verification" % mapping_id)
        require(
            donation_verification == donor_by_repo[donor_repo].verification,
            "%s verification does not match donor entry" % mapping_id,
        )
        confidence = parse_enum(Confidence, item.get("confidence"), "%s confidence" % mapping_id)
        disposition = parse_enum(Disposition, item.get("proposed_disposition"), "%s disposition" % mapping_id)
        donor_package = require_optional_str(item.get("donor_package"), "%s donor_package" % mapping_id)
        require_optional_str(item.get("notes"), "%s notes" % mapping_id)
        revisions = require_mapping(item.get("revisions"), "%s revisions" % mapping_id)
        require(revisions.get("donor") == donor_by_repo[donor_repo].revision, "%s donor revision does not match donor entry" % mapping_id)
        require(revisions.get("consumer") == consumer_by_repo[consumer_repo].revision, "%s consumer revision does not match consumer entry" % mapping_id)
        symbols = require_nonempty_str_list(item.get("relevant_symbols"), "%s relevant_symbols" % mapping_id)
        require(any(s.startswith("donor: ") for s in symbols), "%s relevant_symbols lacks donor side" % mapping_id)
        require(any(s.startswith("consumer: ") for s in symbols), "%s relevant_symbols lacks consumer side" % mapping_id)
        require_nonempty_str_list(item.get("semantic_differences"), "%s semantic_differences" % mapping_id)
        require_nonempty_str_list(item.get("qualification_requirements"), "%s qualification_requirements" % mapping_id)
        license_status = require_mapping(item.get("license_status"), "%s license_status" % mapping_id)
        for field in ("donor", "consumer", "assessment"):
            require_nonempty_str(license_status.get(field), "%s license_status.%s" % (mapping_id, field))
        require_optional_str(license_status.get("caveat"), "%s license_status.caveat" % mapping_id)
        if donor_by_repo[donor_repo].license in STUDY_ONLY_LICENSES:
            require(
                disposition == Disposition.STUDY_ONLY,
                "%s maps a %s donor but disposition is %s; unconfirmed/GPL licenses are study-only unless cleared"
                % (mapping_id, donor_by_repo[donor_repo].license, disposition.value),
            )
        entry = MappingEntry(
            id=mapping_id,
            donor=donor_repo,
            donor_package=donor_package,
            consumer=consumer_repo,
            confidence=confidence,
            disposition=disposition,
            verification=donation_verification,
        )
        mapping_by_id[mapping_id] = entry
        mappings.append(entry)
        consumer_backlinks.setdefault(consumer_repo, set()).add(mapping_id)
        donor_backlinks.setdefault(donor_repo, set()).add(mapping_id)

    unresolved_list = require_list(data.get("unresolved"), "unresolved")
    unresolved: list[UnresolvedEntry] = []
    for index, item_raw in enumerate(unresolved_list):
        item = require_mapping(item_raw, "unresolved[%d]" % index)
        unresolved.append(UnresolvedEntry(
            id=require_nonempty_str(item.get("id"), "unresolved[%d].id" % index),
            consumer=require_nonempty_str(item.get("consumer"), "unresolved[%d].consumer" % index),
            candidate_donor=require_nonempty_str(item.get("candidate_donor"), "unresolved[%d].candidate_donor" % index),
            verification=parse_enum(Verification, item.get("verification"), "unresolved[%d].verification" % index),
            reason=require_nonempty_str(item.get("reason"), "unresolved[%d].reason" % index),
            next_step=require_nonempty_str(item.get("next_step"), "unresolved[%d].next_step" % index),
        ))

    backlinks = require_mapping(data.get("capability_backlinks"), "capability_backlinks")
    actual_consumer_links = require_mapping(backlinks.get("consumer_to_donors"), "consumer_to_donors")
    actual_donor_links = require_mapping(backlinks.get("donor_to_consumers"), "donor_to_consumers")
    for key in set(actual_consumer_links) | set(consumer_backlinks):
        links = require_list(actual_consumer_links.get(key, []), "consumer_to_donors[%s]" % key)
        linked_ids: set[str] = set()
        for index, link_raw in enumerate(links):
            row = require_mapping(link_raw, "consumer_to_donors[%s][%d]" % (key, index))
            link_id = require_nonempty_str(row.get("mapping_id"), "consumer backlink mapping_id")
            linked_ids.add(link_id)
            expected = mapping_by_id.get(link_id)
            require(expected is not None and expected.consumer == key, "consumer backlink %s does not match consumer %s" % (link_id, key))
            require(row.get("donor") == expected.donor, "consumer backlink %s donor mismatch" % link_id)
            require(row.get("donor_package") == expected.donor_package, "consumer backlink %s donor_package mismatch" % link_id)
            require(parse_enum(Confidence, row.get("confidence"), "consumer backlink confidence") == expected.confidence, "consumer backlink %s confidence mismatch" % link_id)
            require(parse_enum(Disposition, row.get("disposition"), "consumer backlink disposition") == expected.disposition, "consumer backlink %s disposition mismatch" % link_id)
        require(linked_ids == consumer_backlinks.get(key, set()), "consumer backlinks do not match mappings for %s" % key)
    for key in set(actual_donor_links) | set(donor_backlinks):
        links = require_list(actual_donor_links.get(key, []), "donor_to_consumers[%s]" % key)
        linked_ids = set()
        for index, link_raw in enumerate(links):
            row = require_mapping(link_raw, "donor_to_consumers[%s][%d]" % (key, index))
            link_id = require_nonempty_str(row.get("mapping_id"), "donor backlink mapping_id")
            linked_ids.add(link_id)
            expected = mapping_by_id.get(link_id)
            require(expected is not None and expected.donor == key, "donor backlink %s does not match donor %s" % (link_id, key))
            require(row.get("consumer") == expected.consumer, "donor backlink %s consumer mismatch" % link_id)
            require(row.get("donor_package") == expected.donor_package, "donor backlink %s donor_package mismatch" % link_id)
            require(parse_enum(Confidence, row.get("confidence"), "donor backlink confidence") == expected.confidence, "donor backlink %s confidence mismatch" % link_id)
            require(parse_enum(Disposition, row.get("disposition"), "donor backlink disposition") == expected.disposition, "donor backlink %s disposition mismatch" % link_id)
        require(linked_ids == donor_backlinks.get(key, set()), "donor backlinks do not match mappings for %s" % key)

    expected_counts = Counts(
        consumers=len(consumers),
        consumers_with_xsh=sum(1 for consumer in consumers if consumer.xsh_files > 0),
        consumers_in_fleet_catalog_tier_1_2=sum(1 for consumer in consumers if consumer.in_catalog),
        donors=len(donors),
        mappings=len(mappings),
        unresolved=len(unresolved),
        mappings_by_confidence=dict(Counter(entry.confidence.value for entry in mappings)),
        mappings_by_disposition=dict(Counter(entry.disposition.value for entry in mappings)),
        donors_by_verification=dict(Counter(donor.verification.value for donor in donors)),
    )
    counts = parse_counts(data.get("counts"), expected_counts)
    return MappingDocument(
        generated_on=generated_on,
        fleet_source=fleet_source,
        blood_source=blood_source,
        consumers=tuple(consumers),
        donors=tuple(donors),
        mappings=tuple(mappings),
        unresolved=tuple(unresolved),
        counts=counts,
    )


def parse_capability_document(raw: object) -> CapabilityDocument:
    data = require_mapping(raw, "capabilities")
    require(require_nonempty_str(data.get("schema"), "capabilities.schema") == CAPABILITIES_SCHEMA, "unexpected capabilities schema")
    sources_raw = require_mapping(data.get("sources"), "capabilities.sources")
    require(bool(sources_raw), "capabilities.sources must not be empty")
    sources: dict[str, CapabilitySource] = {}
    for key, item_raw in sources_raw.items():
        require(isinstance(key, str) and bool(key), "capabilities.sources key")
        item = require_mapping(item_raw, "capabilities.sources[%s]" % key)
        packages = require_str_list(item.get("packages"), "capability source %s packages" % key)
        packages_count = require_int(item.get("packages_count"), "capability source %s packages_count" % key)
        if not packages and packages_count:
            raise ValueError("capability source %s has no packages but packages_count %d" % (key, packages_count))
        sources[key] = CapabilitySource(
            key=key,
            packages_count=packages_count,
            revision=require_nonempty_str(item.get("revision"), "capability source %s revision" % key),
            blood_version=require_optional_str(item.get("blood_version"), "capability source %s blood_version" % key),
            capabilities=require_str_list(item.get("capabilities"), "capability source %s capabilities" % key),
            serves_consumers=require_str_list(item.get("serves_consumers"), "capability source %s serves_consumers" % key),
            crypto=require_optional_str(item.get("crypto"), "capability source %s crypto" % key),
        )
    consumers_raw = require_mapping(data.get("consumers"), "capabilities.consumers")
    consumer_needs: dict[str, tuple[str, ...]] = {}
    for repo, item_raw in consumers_raw.items():
        require(isinstance(repo, str) and bool(repo), "capabilities.consumers key")
        item = require_mapping(item_raw, "capabilities.consumers[%s]" % repo)
        needs = require_str_list(item.get("needs"), "capabilities.consumers[%s].needs" % repo)
        consumer_needs[repo] = needs
    return CapabilityDocument(sources=sources, consumer_needs=consumer_needs)


def cross_validate(mapping: MappingDocument, capabilities: CapabilityDocument) -> None:
    consumer_by_repo = {consumer.repo: consumer for consumer in mapping.consumers}
    for repo in consumer_by_repo:
        require(repo in capabilities.consumer_needs, "capabilities.consumers missing %s" % repo)
    for entry in mapping.mappings:
        key = entry.donor + ":" + entry.donor_package if entry.donor_package else entry.donor
        source = capabilities.sources.get(key)
        if source is None:
            raise ValueError("no capability source for donor %s" % key)
        require(entry.consumer in source.serves_consumers, "capability source %s does not list %s" % (key, entry.consumer))
        crypto_text = " ".join((source.crypto or "",) + source.capabilities).lower()
        if any(marker in crypto_text for marker in STUDY_ONLY_CRYPTO_MARKERS):
            require(
                entry.disposition == Disposition.STUDY_ONLY,
                "%s maps unaudited-crypto source %s but disposition is %s; unaudited crypto is study-only"
                % (entry.id, key, entry.disposition.value),
            )


def load_data() -> tuple[MappingDocument, CapabilityDocument]:
    mapping_raw = json.loads(MAPPING_PATH.read_text(encoding="utf-8"))
    capabilities_raw = json.loads(CAPABILITIES_PATH.read_text(encoding="utf-8"))
    mapping = parse_mapping_document(mapping_raw)
    capabilities = parse_capability_document(capabilities_raw)
    cross_validate(mapping, capabilities)
    return mapping, capabilities


def cell(text: object) -> str:
    if text is None:
        return ""
    return str(text).replace("|", "\\|").replace("\n", " ").strip()


def short_sha(sha: str | None, width: int = 12) -> str:
    if not sha:
        return "none"
    return sha[:width]


def donor_label(donor: str, donor_package: str | None) -> str:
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


def render(mapping: MappingDocument, capabilities: CapabilityDocument) -> str:
    lines: list[str] = []
    add = lines.append
    add("# Blood donor capability map (preparation 2027-01)")
    add("")
    add(
        "Generated %s by scripts/corpus/fleet_map.py from "
        "`corpus/blood/fleet-mapping.json` and `corpus/blood/capabilities.json`. "
        "Do not edit by hand." % mapping.generated_on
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

    fleet = mapping.fleet_source
    blood = mapping.blood_source
    add("## Sources and revisions")
    add("")
    add("- Fleet catalog: `%s` at commit `%s` (%s); tiers %s; %s tier 1/2 repositories." % (
        fleet.catalog,
        fleet.catalog_commit,
        fleet.catalog_revision_source,
        ", ".join(str(t) for t in fleet.tier_filter),
        fleet.tier_1_2_repositories,
    ))
    add("- Consumer revisions are local checkout `git rev-parse HEAD` values; `.xsh` counts are tracked files present on disk at that revision (`git ls-files '*.xsh'`). Language-record tags are only a `tags_note` because several tags lag actual `.xsh` presence.")
    add("- Blood pinned source: `%s` at `%s` (tree `%s`); pinned version %s." % (
        blood.pinned_source_repo,
        blood.pinned_source_commit,
        blood.pinned_source_tree,
        blood.pinned_version,
    ))
    add("- Blood-watch snapshot: `%s`, date %s, captured %s, %s repositories / %s owners, core commit `%s`." % (
        blood.watch_source,
        blood.watch_date,
        blood.watch_captured_at,
        blood.watch_repositories,
        blood.watch_owners,
        blood.watch_core_commit,
    ))
    add("")

    add("## Counts")
    add("")
    add("| Item | Count |")
    add("| --- | ---: |")
    counts = mapping.counts
    for label, value in (
        ("consumers", counts.consumers),
        ("consumers_with_xsh", counts.consumers_with_xsh),
        ("consumers_in_fleet_catalog_tier_1_2", counts.consumers_in_fleet_catalog_tier_1_2),
        ("donors", counts.donors),
        ("mappings", counts.mappings),
        ("unresolved", counts.unresolved),
    ):
        add("| %s | %s |" % (cell(label), cell(value)))
    add("")
    add("Mappings by confidence: " + ", ".join(
        "%s %s" % (key, value) for key, value in sorted(counts.mappings_by_confidence.items())
    ) + ".")
    add("")
    add("Mappings by disposition: " + ", ".join(
        "%s %s" % (key, value) for key, value in sorted(counts.mappings_by_disposition.items())
    ) + ".")
    add("")
    add("Donors by verification: " + ", ".join(
        "%s %s" % (key, value) for key, value in sorted(counts.donors_by_verification.items())
    ) + ".")
    add("")
    add("Capability inventory: %s sources (mapped sources listed below)." % len(capabilities.sources))
    add("")

    rows_by_consumer: dict[str, list[MappingEntry]] = {}
    rows_by_donor: dict[str, list[MappingEntry]] = {}
    for entry in mapping.mappings:
        rows_by_consumer.setdefault(entry.consumer, []).append(entry)
        rows_by_donor.setdefault(entry.donor, []).append(entry)

    add("## Per-consumer map")
    add("")
    add("| Consumer | Tier | .xsh files | Candidate donors (confidence, disposition) | Confidence | Disposition |")
    add("| --- | ---: | ---: | --- | --- | --- |")
    for consumer in mapping.consumers:
        rows = sorted(rows_by_consumer.get(consumer.repo, []), key=lambda row: row.id)
        if rows:
            candidate_cell = "<br>".join(
                "`%s` (%s, %s)" % (
                    donor_label(row.donor, row.donor_package),
                    row.confidence.value,
                    row.disposition.value,
                )
                for row in rows
            )
            confidence = ", ".join(unique_in_order([row.confidence.value for row in rows]))
            disposition = ", ".join(unique_in_order([row.disposition.value for row in rows]))
        else:
            candidate_cell = "none assessed in this pass"
            confidence = "—"
            disposition = "—"
        if consumer.tier is None:
            tier_text = "outside catalog" if not consumer.in_catalog else "—"
        else:
            tier_text = str(consumer.tier)
        add("| %s | %s | %s | %s | %s | %s |" % (
            cell(consumer.repo),
            cell(tier_text),
            cell(consumer.xsh_files),
            candidate_cell,
            cell(confidence),
            cell(disposition),
        ))
    add("")

    if mapping.unresolved:
        add("## Unresolved")
        add("")
        add("| Id | Consumer | Candidate donor | Verification | Reason | Next step |")
        add("| --- | --- | --- | --- | --- | --- |")
        for item in mapping.unresolved:
            add("| %s | %s | %s | %s | %s | %s |" % (
                cell(item.id),
                cell(item.consumer),
                cell(item.candidate_donor),
                cell(item.verification.value),
                cell(item.reason),
                cell(item.next_step),
            ))
        add("")

    add("## Per-donor back-links")
    add("")
    add("| Donor | Verification | Revision | License | Packages | Candidate consumers (confidence, disposition) |")
    add("| --- | --- | --- | --- | ---: | --- |")
    for donor in mapping.donors:
        rows = sorted(rows_by_donor.get(donor.repo, []), key=lambda row: row.id)
        if rows:
            consumers_cell = "<br>".join(
                "`%s`%s (%s, %s)" % (
                    row.consumer,
                    " #" + row.donor_package if row.donor_package else "",
                    row.confidence.value,
                    row.disposition.value,
                )
                for row in rows
            )
        else:
            consumers_cell = "none"
        add("| %s | %s | %s | %s | %s | %s |" % (
            cell(donor.repo),
            cell(donor.verification.value),
            cell(short_sha(donor.revision)),
            cell(donor.license),
            cell(donor.packages_count),
            consumers_cell,
        ))
    add("")

    add("## Mapped capability sources")
    add("")
    add("Only capability sources with at least one mapped consumer are listed; the full inventory is in `corpus/blood/capabilities.json`.")
    add("")
    add("| Source | Packages | Blood version | Revision | Consumers served | Capabilities |")
    add("| --- | ---: | --- | --- | --- | --- |")
    mapped_sources = [
        source for source in capabilities.sources.values() if source.serves_consumers
    ]
    for source in sorted(mapped_sources, key=lambda item: item.key.lower()):
        caps_text = "; ".join(source.capabilities[:2])
        if len(source.capabilities) > 2:
            caps_text += " (+%d more)" % (len(source.capabilities) - 2)
        add("| %s | %s | %s | %s | %s | %s |" % (
            cell(source.key),
            cell(source.packages_count),
            cell(source.blood_version or "unspecified"),
            cell(short_sha(source.revision)),
            cell(", ".join(source.serves_consumers)),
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
    fd, temp_name = tempfile.mkstemp(prefix=path.name + ".", suffix=".tmp", dir=path.parent)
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


class FleetMapParser(argparse.ArgumentParser):
    def error(self, message: str) -> NoReturn:
        self.print_usage(sys.stderr)
        self.exit(2, "%s: error: %s\ntry '%s -h'\n" % (self.prog, message, self.prog))


def build_parser() -> argparse.ArgumentParser:
    parser = FleetMapParser(
        prog="fleet_map.py",
        description="Generate docs/fleet-donor-map.md from the Blood fleet map data.",
        epilog=(
            "Examples:\n"
            "  python3 scripts/corpus/fleet_map.py\n"
            "  python3 scripts/corpus/fleet_map.py --check\n\n"
            "Exit codes: 0 success, 1 stale doc or invalid data, 2 usage error.\n"
            "Ctrl-C stops before the atomic replace, leaves any existing doc untouched\n"
            "and dies by SIGINT (shell 130); a second Ctrl-C forces exit."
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
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        mapping, capabilities = load_data()
        text = render(mapping, capabilities)
        if args.check:
            if not DOC_PATH.exists():
                sys.stderr.write("docs/fleet-donor-map.md is missing; regenerate with scripts/corpus/fleet_map.py\n")
                return 1
            existing = DOC_PATH.read_text(encoding="utf-8")
            if existing != text:
                sys.stderr.write("docs/fleet-donor-map.md is stale; regenerate with scripts/corpus/fleet_map.py\n")
                return 1
            sys.stdout.write("docs/fleet-donor-map.md is up to date\n")
            return 0
        write_atomic(DOC_PATH, text)
        sys.stdout.write("wrote %s (%d bytes)\n" % (DOC_PATH.relative_to(ROOT), len(text.encode("utf-8"))))
        return 0
    except (OSError, ValueError) as exc:
        sys.stderr.write("fleet_map.py: error: %s\n" % exc)
        return 1


def entrypoint(argv: list[str] | None = None) -> int:
    try:
        return main(argv)
    except KeyboardInterrupt:
        sys.stderr.write("fleet_map.py: interrupted; existing doc left unchanged\n")
        signal.signal(signal.SIGINT, signal.SIG_DFL)
        os.kill(os.getpid(), signal.SIGINT)
        return 130


if __name__ == "__main__":
    raise SystemExit(entrypoint())
