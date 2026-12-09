"""Canonical identities.

Record IDs are opaque: `urn:cfa:<type>:<uuid>`. A UUID is minted once, from the first provider key that
introduced the entity (uuid5 under a fixed namespace, so a clean rebuild mints the same value). After that the
committed identity registry is the authority: names, slugs and conference membership can change without
changing an ID, and new provider keys attach as aliases instead of new identities.

The organization registry (data/knowledge/organizations.json) is committed to Git. It is the permanent
crosswalk for schools and conferences, replacing the alias tables that were previously duplicated across
cfp_publish.py, postseason.py and favoriteDefaults.ts.
"""
from __future__ import annotations

import json
import uuid
from pathlib import Path

NAMESPACE = uuid.UUID("6f0c1e8a-2d7b-5c3e-9a41-cfa000000001")
REGISTRY_PATH = Path(__file__).resolve().parents[2] / "data" / "knowledge" / "organizations.json"

# The audited display aliases already verified in production (V9 favorite defaults, CFP publication).
AUDITED_SCHOOL_ALIASES = {"Miami": "Miami (FL)", "App State": "Appalachian State",
                          "Sam Houston": "Sam Houston State", "UL Monroe": "ULM"}
# Full conference names used by the CFBD membership archive for 2016-2026 (the same conferences, formal names).
# Spellings used by the retained 2016-2025 archives for registered schools.
ARCHIVE_SCHOOL_ALIASES = {"San Jose State": "San José State", "Mississippi": "Ole Miss", "Southern California": "USC",
                          "Hawaii": "Hawai'i", "Connecticut": "UConn", "Louisiana-Lafayette": "Louisiana"}
AUDITED_CONFERENCE_ALIASES = {"Mid-American": "MAC", "American Athletic": "American"}


def cfa_id(kind: str, provider_key: str) -> str:
    """Mint the opaque ID for an entity first introduced by provider_key. Never call with a display label alone
    for people; a person needs a provider key, or remains an unresolved identity case."""
    if not kind or not provider_key:
        raise ValueError("kind and provider key required")
    return f"urn:cfa:{kind}:{uuid.uuid5(NAMESPACE, kind + '/' + provider_key)}"


def school_key(cfbd_name: str) -> str:
    return "cfbd-team-name/" + cfbd_name


def load_registry(path: Path = REGISTRY_PATH):
    return json.loads(path.read_text()) if path.exists() else {"schema": "cfa-organizations/1", "organizations": []}


class Identities:
    """In-memory view of the committed registry: name/alias lookups for importers."""

    def __init__(self, registry):
        self.registry = registry
        self.by_id = {o["id"]: o for o in registry["organizations"]}
        self.by_name = {}
        for o in registry["organizations"]:
            for name in [o["name"], *o.get("aliases", [])]:
                if name in self.by_name and self.by_name[name] != o["id"]:
                    raise ValueError(f"alias {name!r} resolves to two organizations")
                self.by_name[name] = o["id"]

    def school(self, name: str):
        """Exact name or audited alias only. Unknown names return None; they are never guessed."""
        return self.by_name.get(name)

    def require(self, name: str):
        found = self.school(name)
        if not found:
            raise KeyError(f"no canonical identity for {name!r}")
        return found

    def label(self, org_id: str):
        return self.by_id[org_id]["name"]


def build_registry(fbs_teams, conferences, extra_teams, previous=None):
    """Create or extend the organization registry. Existing entries are kept exactly; only new names are added.

    fbs_teams: [(name, conference)], extra_teams: names seen in games (FCS opponents etc.).
    """
    previous = previous or {"schema": "cfa-organizations/1", "organizations": []}
    orgs = {o["id"]: dict(o) for o in previous["organizations"]}
    known = {n for o in orgs.values() for n in [o["name"], *o.get("aliases", [])]}

    def add(name, kind, **fields):
        if name in known:
            return
        oid = cfa_id("organization", ("cfbd-conference-name/" if kind == "conference" else "cfbd-team-name/") + name)
        orgs[oid] = {"id": oid, "name": name, "entity_kind": kind, "aliases": [], "provider_keys": [
            {"namespace": "cfbd-conference-name" if kind == "conference" else "cfbd-team-name", "key": name}], **fields}
        known.add(name)

    for conf in sorted(conferences):
        add(conf, "conference")
    for name, conf in sorted(fbs_teams):
        add(name, "program", division="FBS", conference_2026=conf)
    for name in sorted(extra_teams):
        if name in AUDITED_SCHOOL_ALIASES:
            continue  # an audited alias of a registered school, not a new identity
        add(name, "program", division="non-FBS or unclassified")
    for alias, canonical_name in AUDITED_SCHOOL_ALIASES.items():
        for o in orgs.values():
            if o["name"] == canonical_name and alias not in o["aliases"]:
                o["aliases"].append(alias)
                o["provider_keys"].append({"namespace": "display-alias", "key": alias, "basis": "audited production alias"})
    for alias, canonical_name in ARCHIVE_SCHOOL_ALIASES.items():
        for o in orgs.values():
            if o["name"] == canonical_name and o["entity_kind"] == "program" and alias not in o["aliases"] and alias not in known:
                o["aliases"].append(alias)
                o["provider_keys"].append({"namespace": "archive-alias", "key": alias, "basis": "spelling in retained historical archives"})
    for alias, canonical_name in AUDITED_CONFERENCE_ALIASES.items():
        for o in orgs.values():
            if o["name"] == canonical_name and o["entity_kind"] == "conference" and alias not in o["aliases"]:
                o["aliases"].append(alias)
                o["provider_keys"].append({"namespace": "cfbd-conference-name", "key": alias, "basis": "formal conference name"})
    return {"schema": "cfa-organizations/1",
            "policy": "IDs are permanent. Edit only by appending organizations or aliases; never rename an id.",
            "organizations": sorted(orgs.values(), key=lambda o: (o["entity_kind"], o["name"]))}
