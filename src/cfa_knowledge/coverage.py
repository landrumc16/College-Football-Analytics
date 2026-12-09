"""Per-cabinet coverage inventory: what the catalog holds, which registered record types are still empty, and why.

Counts come from the catalog itself; the notes state the known gap and the permitted next step. Nothing here
invents coverage: an empty drawer stays empty until a permitted source fills it.
"""
from __future__ import annotations

import json
from pathlib import Path

from .catalog import CABINET_NAMES, TYPES

GAPS = {
    "ID": ("Programs and conferences (727 organizations), 41 venues and 15 duplicate-match candidates from the "
           "acquisition review. No player or coach identities: the repository holds no named people.",
           "People only from a source that permits names (see PERMISSION-REGISTER.md)."),
    "SE": ("Seasons 2016-2026 with conference memberships (1,586), the CFP 2026 competition, format version and the four "
           "first-round slots.", "Pre-2016 seasons need a readable, permitted historical source."),
    "GE": ("12,479 games, 2016-2026, from the retained research archive and the 2026 CFBD feed. One 2026 game is held as "
           "an invalid tie for review. No drives or plays (raw per-game storage stays private).",
           "Drives and plays only in a private store."),
    "ST": ("19,068 per-game team statistic lines (2016-2026), 5,815 derived metrics, 138 team season statistics and "
           "their definition. No player box scores.", "Player-level statistics need a permitted source that names players."),
    "RA": ("555 historical ranking snapshots (2016-2026), 2026 CFP and poll releases, the 2026 official selection and "
           "10 conference championships.", "Pre-2016 polls once a permitted archive is readable."),
    "PL": ("1,449 team-season roster-continuity measures (2016-2026). No named players, rosters or careers.",
           "Individual players wait on the CFBD answer about names (CFBD-PERMISSION-REQUEST-DRAFT.md)."),
    "RE": ("1,449 team-season recruiting class snapshots and 133 acquisition cohorts. No individual recruits or "
           "transfer transactions.", "Individual ratings wait on the CFBD answer about upstream recruiting rights."),
    "CO": ("1,450 head-coach continuity measures (2016-2026) and 138 staff contexts. Coaches are not named; names stay "
           "unknown.", "Named appointments wait on the CFBD answer about factual names and the owner's decision."),
    "PR": ("Empty. No professional-outcome data in the repository.",
           "nflverse draft data (CC BY 4.0) after its per-table source statement is read; not acquired."),
    "HI": ("1,310 team-season records (2016-2025), 413 program history summaries, 28 historical events awaiting "
           "citation, 9 eras, 9 concept lineages, 6 historical gaps, 3 contested origins and 1 innovation claim.", "Citations for the dated events; pre-2016 history from a permitted source."),
    "SC": ("First-party concept library: 161 concepts, 21 position dependencies, 19 countermeasures, 13 terminology "
           "aliases, 13 technique rubrics, 12 scheme-fit hypotheses, 8 variants and 4 personnel packages. No "
           "team-specific tactical observations.",
           "Team observations need a permitted charting or film source and an inter-rater protocol."),
    "ME": ("Empty. No film or media references in the repository.", "Not scheduled; media stays metadata-only when added."),
    "AN": ("Three model versions with code hashes, 1,041 forecasts, 1,383 forecast archives, 345 input snapshots, 414 "
           "conference projections, the CFP simulation, 11 evaluations and 2 accountability results.",
           "Per-week simulation history from existing outputs."),
    "RS": ("Research Lab and cross-cabinet investigations: 39 questions (2 filed as blocked), 22 study runs, 20 findings, "
           "9 null results and 1 protocol; 48 queue items (28 inventory sources, 20 reviewed topics), 28 publication "
           "records, 23 proposed claims with their validations, 3 contradictions and 28 re-evaluation dates.",
           "Replication records as studies are rerun on new seasons."),
    "EV": ("38 sources (10 registered with grants, 28 from the acquisition inventory), 28 rights records and 28 "
           "credibility verifications, 561 evidence objects (metadata; restricted bytes never published), 12 "
           "operational incidents and a run receipt.", "Re-check blocked sources when due; source-health observations."),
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
