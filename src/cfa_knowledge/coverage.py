"""Per-cabinet coverage inventory: what the catalog holds, which registered record types are still empty, and why.

Counts come from the catalog itself; the notes state the known gap and the permitted next step. Nothing here
invents coverage: an empty drawer stays empty until a permitted source fills it.
"""
from __future__ import annotations

import json
from pathlib import Path

from .catalog import CABINET_NAMES, TYPES

GAPS = {
    "ID": ("Programs and conferences only (138 FBS programs, 578 non-FBS opponents, 11 conferences). No player, coach "
           "or venue identities: the repository holds no named people.",
           "Venue identities from the existing CFBD game feed; people only from a source that names them."),
    "SE": ("2026 season, CFP 2026 competition and format version, 138 conference memberships, the four first-round "
           "slots. Prior seasons' memberships and rule versions are not filed.",
           "File historical memberships from the existing 2014-2025 research data."),
    "GE": ("All 2026 regular-season and postseason games in the CFBD feed plus announced bowls. One completed game "
           "(Washburn 16, Colorado School of Mines 16, game 401907138) is rejected as an invalid tie and held for review. "
           "No drives or plays are filed (the raw per-game storage was excluded from the repository).",
           "File prior-season games from the research archive; drives/plays only in a private store."),
    "ST": ("2026 team season statistics (138) and their definition. No player or game-level box scores.",
           "File per-game team statistics from the existing v8 pipeline outputs."),
    "RA": ("CFP rankings weeks 11-15, AP and Coaches weeks 14-15, the 2026 official CFP selection and 10 conference "
           "championships. Earlier poll weeks and historical honors are not in the repository.",
           "Earlier 2026 poll weeks from the permitted poll sources already used in production."),
    "PL": ("Empty. The repository contains no player rosters or careers.",
           "Needs a permitted roster source; not acquired (no restricted-source acquisition)."),
    "RE": ("133 recruiting acquisition cohorts (team-level). No individual recruits or transfer transactions.",
           "Transfer events only from a permitted source; the lifecycle demonstration is labeled synthetic."),
    "CO": ("Head-coach continuity (continuing/new/unknown) for 138 programs. The source does not name coaches, so no "
           "person identities or appointments are filed; names stay unknown.",
           "Named appointments need a source that names coaches; the lifecycle demonstration is labeled synthetic."),
    "PR": ("Empty. No professional-outcome data in the repository.", "Not scheduled; requires a permitted source."),
    "HI": ("136 program history summaries from the existing research data.", "Season-by-season records from the research archive."),
    "SC": ("Empty. No scheme or tactical data in the repository.", "Not scheduled."),
    "ME": ("Empty. No film or media references in the repository.", "Not scheduled; media stays metadata-only when added."),
    "AN": ("Three model versions (Official/Standard/Momentum) with code hashes, 1,041 forecasts including the archived "
           "pregame history and the Official postseason forecasts pinned to the game version they were computed for, "
           "three forecast archives, the CFP simulation and two accountability results.",
           "Conference projections and per-week simulation history from existing outputs."),
    "RS": ("Research Lab study run, protocol, 8 findings, 6 null results and 22 open questions.",
           "Contradictions and replication records as studies produce them."),
    "EV": ("9 registered sources with grants, 504 repository evidence objects (metadata; restricted bytes never "
           "published) and 12 operational incidents.", "Rights review records per source; source-health observations."),
}


def build(catalog):
    inventory = catalog.inventory()
    cabinets = []
    for code, name in CABINET_NAMES.items():
        rows = [r for r in inventory if r["cabinet"] == code]
        registered = sorted(k for k, s in TYPES.items() if s["cabinet"] == code and not s.get("legacy_proof_kind"))
        filled = {r["kind"]: r["records"] for r in rows}
        held, next_step = GAPS[code]
        cabinets.append({"code": code, "name": name, "records": sum(filled.values()), "record_types_registered": len(registered),
                         "record_types_populated": len([k for k in filled if k in registered]),
                         "populated": filled, "empty_types": [k for k in registered if k not in filled],
                         "holds": held, "next_permitted_step": next_step})
    return {"schema": "cfa-knowledge-coverage/1", "catalog_fingerprint": catalog.fingerprint(),
            "totals": {"records": sum(c["records"] for c in cabinets),
                       "cabinets_with_records": sum(1 for c in cabinets if c["records"]),
                       "record_types_registered": sum(c["record_types_registered"] for c in cabinets),
                       "record_types_populated": sum(c["record_types_populated"] for c in cabinets)},
            "cabinets": cabinets}


def write(catalog, json_path, md_path):
    data = build(catalog)
    Path(json_path).write_text(json.dumps(data, indent=1) + "\n")
    t = data["totals"]
    lines = ["# Records Room coverage inventory", "",
             f"Generated from the catalog (fingerprint `{data['catalog_fingerprint'][:16]}…`). "
             f"{t['records']:,} current records in {t['cabinets_with_records']} of 15 cabinets; "
             f"{t['record_types_populated']} of {t['record_types_registered']} registered record types hold data.", "",
             "| Cabinet | Records | Types filled | What it holds | Next permitted step |", "|---|---:|---:|---|---|"]
    for c in data["cabinets"]:
        lines.append(f"| {c['code']} {c['name']} | {c['records']:,} | {c['record_types_populated']}/{c['record_types_registered']} "
                     f"| {c['holds']} | {c['next_permitted_step']} |")
    lines += ["", "Empty record types per cabinet are listed in `cabinet-coverage.json` (`empty_types`). Missing information "
              "stays missing: no drawer is filled with estimates or synthetic records outside the labeled lifecycle demonstrations."]
    Path(md_path).write_text("\n".join(lines) + "\n")
    return data
