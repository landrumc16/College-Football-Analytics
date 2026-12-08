"""Independent essential publication: catalog → verified, generation-numbered read models for the application.

Essential facts (schools, games, rankings, official selections, championships) are published straight from the
catalog's current versions. They never wait for a model run, research job or app deployment. Existing analytical
outputs are joined only where they already exist, with an Update Pending flag when the facts they used have moved on.

Every file is written to a staging folder, moved into place, read back and checked against the manifest's hashes.
Only then does the catalog record the generation and mark the outbox entries it covers as delivered.
"""
from __future__ import annotations

import json
import os
import re
import shutil
from pathlib import Path

from .bundles import next_game
from .catalog import CABINET_NAMES, DRAWERS, TYPES, canonical, digest, now

ROUND_NAMES = {"first_round": "CFP First Round", "quarterfinal": "CFP Quarterfinal", "semifinal": "CFP Semifinal",
               "national_championship": "CFP National Championship"}
ESSENTIAL_KINDS = ["organization", "membership", "game", "ranking_release", "selection", "postseason_slot", "championship",
                   "appointment", "staff_context", "transfer_event", "person", "season", "competition", "format_version"]


def ref(record):
    return f"{record['record_id']}@{record['version']}"


def display_label(payload):
    rnd, label = payload.get("round"), payload.get("label") or ""
    if not rnd:
        return label or None
    bowl = re.sub(r"\s*[-–·]?\s*\b(College Football Playoff|CFP)\b.*$", "", label, flags=re.I).strip()
    return (bowl + " · " if bowl and bowl.lower() != "game" else "") + ROUND_NAMES[rnd]


def _write(path: Path, data) -> dict:
    raw = json.dumps(data, ensure_ascii=False, separators=(",", ":"), sort_keys=True).encode()
    path.write_bytes(raw)
    return {"sha256": digest(raw), "bytes": len(raw)}


def build_facts(catalog, season):
    cur = {k: catalog.current([k], audience="public") for k in ESSENTIAL_KINDS}
    forecasts = catalog.current(["forecast"], audience="public")
    orgs = {r["record_id"]: r for r in cur["organization"]}
    fbs = {rid for rid, r in orgs.items() if r["payload"].get("division") == "FBS"}
    # Current-season conference memberships; historical engine-input rows (membership documents) carry no program_id.
    membership = {r["payload"]["program_id"]: r for r in cur["membership"]
                  if r["payload"].get("season") == season and "program_id" in r["payload"]}
    coaches = {}
    people = {r["record_id"]: r for r in cur["person"]}
    for s in cur["staff_context"]:
        p = s["payload"]
        if p.get("season") == season and p.get("role") == "Head Coach":
            coaches[p["program_id"]] = {"name": None, "continuity": p["continuity"], "ref": ref(s)}
    # An appointment (a named person) supersedes continuity-only context for the same program.
    for a in sorted(cur["appointment"], key=lambda a: (a["payload"].get("effective_at") or "", a["known_at"])):
        p = a["payload"]
        if p.get("season") == season and p.get("role") == "Head Coach":
            coaches[p["program_id"]] = {"name": people.get(p["person_id"], {}).get("title"), "ref": ref(a), "person_id": p["person_id"],
                                        "continuity": coaches.get(p["program_id"], {}).get("continuity")}

    # Latest published official forecast for each game, with the exact game version it was computed for.
    latest_forecast = {}
    for f in forecasts:
        gid = f["payload"].get("game_id")
        if not gid:
            continue
        if gid not in latest_forecast or (f["payload"]["issued_at"] or "") > (latest_forecast[gid]["payload"]["issued_at"] or ""):
            latest_forecast[gid] = f

    games = []
    season_games = [g for g in cur["game"] if g["payload"]["season"] == season]
    for g in season_games:
        p = g["payload"]
        if p["home_id"] not in fbs and p["away_id"] not in fbs and p.get("season_type") != "postseason":
            continue
        item = {"id": g["record_id"], "ref": ref(g), **{k: p.get(k) for k in (
            "provider_game_id", "week", "season_type", "home_id", "away_id", "home", "away", "neutral_site", "start_date",
            "completed", "home_score", "away_score", "label", "competition", "round", "home_seed", "away_seed", "venue",
            "participation", "condition")},
            "display_label": display_label(p), "verification": g["verification"], "synthetic": g["synthetic"],
            "schedule_note": p.get("schedule_note")}
        f = latest_forecast.get(g["record_id"])
        if f and not p["completed"]:
            fp = f["payload"]
            item["forecast"] = {"ref": ref(f), "home_win_probability": fp["home_win_probability"], "home_margin": fp["home_margin"],
                                "predicted_winner": fp["predicted_winner"], "issued_at": fp["issued_at"],
                                "update_pending": bool(f["stale_dependencies"])}
        games.append(item)
    games.sort(key=lambda x: (x["start_date"] or "9999", x["id"]))

    releases = sorted(cur["ranking_release"], key=lambda r: (r["payload"]["poll"], r["payload"]["week"]))
    latest = {}
    for r in releases:
        latest[r["payload"]["poll"]] = r
    def release(r):
        p = r["payload"]
        return {"ref": ref(r), "poll": p["poll"], "season": p["season"], "week": p["week"], "published_at": p.get("published_at"),
                "entries": p["entries"], "verification_note": p.get("verification_note"), "synthetic": r["synthetic"]}

    selection = next((s for s in cur["selection"] if s["payload"]["season"] == season), None)
    slots = sorted((s for s in cur["postseason_slot"] if s["payload"]["season"] == season), key=lambda s: s["payload"]["home_seed"])

    by_school = {}
    seeds = {s["team_id"]: s for s in selection["payload"]["seeds"]} if selection else {}
    for school in fbs:
        mine = [g for g in season_games if school in (g["payload"]["home_id"], g["payload"]["away_id"])]
        choice = next_game(mine, school)
        entry = {"next_game": choice["game"]["record_id"] if choice["game"] else None, "next_game_label": choice["label"],
                 "unscheduled_games": [g["record_id"] for g in choice["unscheduled"]]}
        if school in seeds:
            entry["seed"] = seeds[school]["seed"]
        by_school[school] = entry

    return {
        "schema": "cfa-knowledge-facts/1", "season": season,
        "schools": sorted(({"id": rid, "name": r["payload"]["name"], "aliases": r["payload"].get("aliases", []),
                            "division": r["payload"].get("division"), "ref": ref(r),
                            **({"conference_id": membership[rid]["payload"]["conference_id"], "conference": membership[rid]["payload"]["conference"]}
                               if rid in membership else {}),
                            **({"head_coach": coaches[rid]} if rid in coaches else {})}
                           for rid, r in orgs.items() if r["payload"]["entity_kind"] == "program"
                           and (rid in fbs or any(rid in (g["home_id"], g["away_id"]) for g in games))), key=lambda s: s["name"]),
        "conferences": sorted(({"id": r["record_id"], "name": r["payload"]["name"], "ref": ref(r)} for r in cur["organization"]
                               if r["payload"]["entity_kind"] == "conference"), key=lambda c: c["name"]),
        "games": games,
        "rankings": {"latest": {poll: release(r) for poll, r in latest.items()},
                     "history": [{"ref": ref(r), "poll": r["payload"]["poll"], "week": r["payload"]["week"],
                                  "published_at": r["payload"].get("published_at")} for r in releases]},
        "selection": {"ref": ref(selection), "synthetic": selection["synthetic"],
                      **{k: selection["payload"].get(k) for k in ("season", "seeds", "announced_at", "status")},
                      "slots": [{"ref": ref(s), **s["payload"]} for s in slots]} if selection else None,
        "championships": sorted(({"ref": ref(c), **c["payload"]} for c in cur["championship"] if c["payload"]["season"] == season),
                                key=lambda c: c["conference"]),
        "transfers": [{"ref": ref(t), "synthetic": t["synthetic"], "person": people.get(t["payload"]["person_id"], {}).get("title"),
                       **t["payload"]} for t in cur["transfer_event"]],
        "by_school": by_school,
    }


def _listed(record, season):
    """Browsable in the published index: records of the current season, or with no season (identities, studies, sources)."""
    seasons = record["facets"].get("season")
    return not seasons or str(season) in seasons


def build_catalog_index(catalog, season=2026):
    """The Records Room: coverage counts for every public current record, by cabinet and drawer, and a browsable list of
    the current season's and season-independent records. Earlier seasons stay filed and counted but are not listed, so the
    file a visitor loads does not grow with the archive (the full history made it 26 MB)."""
    records = catalog.current(audience="public")
    rows = [{"id": r["record_id"], "v": r["version"], "kind": r["kind"], "cabinet": r["cabinet"], "drawer": DRAWERS[r["kind"]],
             "title": r["title"], "epistemic": r["epistemic"], "verification": r["verification"], "synthetic": r["synthetic"],
             "known_at": r["known_at"], "schools": r["facets"].get("school", [])[:4], "sha256": r["sha256"],
             "stale": bool(r["stale_dependencies"]), "_listed": _listed(r, season)} for r in records]
    counts = {}
    for row in rows:
        counts.setdefault(row["cabinet"], {}).setdefault(row["drawer"], {}).setdefault(row["kind"], 0)
        counts[row["cabinet"]][row["drawer"]][row["kind"]] += 1
    cabinets = []
    for code, name in CABINET_NAMES.items():
        drawers = []
        for drawer in sorted({spec["drawer"] for spec in TYPES.values() if spec["cabinet"] == code}):
            types = sorted(k for k, spec in TYPES.items() if spec["cabinet"] == code and spec["drawer"] == drawer and not spec.get("legacy_proof_kind"))
            filled = counts.get(code, {}).get(drawer, {})
            if not types and not filled:
                continue
            drawers.append({"drawer": drawer, "record_types": types, "records": filled})
        cabinets.append({"code": code, "name": name, "records": sum(sum(d["records"].values()) for d in drawers), "drawers": drawers})
    listed = [{k: v for k, v in row.items() if k != "_listed"} for row in rows if row["_listed"]]
    return {"schema": "cfa-knowledge-catalog/1", "cabinets": cabinets, "records": listed,
            "listing": {"season": season, "listed": len(listed), "counted": len(rows),
                        "scope": f"{season} season records and records without a season; earlier seasons are counted, not listed"},
            "sources": [{k: s[k] for k in ("id", "grants", "independence_group", "description", "revoked", "expires_at")} for s in catalog.sources()]}


def build_research(catalog):
    kinds = ["finding", "null_result", "question", "protocol", "study_run", "incident", "model_version", "forecast_archive",
             "accountability_result", "cfp_simulation"]
    out = {}
    for kind in kinds:
        out[kind] = [{"ref": ref(r), "title": r["title"], "epistemic": r["epistemic"], "verification": r["verification"],
                      "known_at": r["known_at"], "payload": r["payload"] if kind not in {"cfp_simulation", "accountability_result", "forecast_archive"} else None,
                      "stale_dependencies": r["stale_dependencies"]} for r in catalog.current([kind], audience="public")]
    return {"schema": "cfa-knowledge-research/1", **out}


def publish(catalog, out_dir, season=2026, channel="essential"):
    """Publish one generation atomically and verify it by reading it back. Returns the receipt."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    through = catalog.outbox_high_water()
    pending = len(catalog.pending_outbox())
    started = now()
    staging = out_dir / f".staging-{os.getpid()}"
    shutil.rmtree(staging, ignore_errors=True)
    staging.mkdir()
    files = {}
    files["facts.json"] = _write(staging / "facts.json", dict(build_facts(catalog, season), fingerprint=catalog.fingerprint()))
    files["catalog.json"] = _write(staging / "catalog.json", build_catalog_index(catalog, season))
    files["research.json"] = _write(staging / "research.json", build_research(catalog))
    generation = len(catalog.generations(channel)) + 1
    manifest = {"schema": "cfa-knowledge-manifest/1", "channel": channel, "generation": generation, "season": season,
                "published_at": now(), "started_at": started, "outbox_through": through, "outbox_entries_covered": pending,
                "catalog_fingerprint": catalog.fingerprint(), "files": files,
                "policy": "Public audience only. Essential facts publish without waiting for analytics or research."}
    manifest_raw = json.dumps(manifest, indent=1, sort_keys=True).encode()
    (staging / "manifest.json").write_bytes(manifest_raw)
    for name in files:
        os.replace(staging / name, out_dir / name)
    os.replace(staging / "manifest.json", out_dir / "manifest.json")
    staging.rmdir()
    # Read back what a reader would get; never record a generation that is not actually available.
    readback = json.loads((out_dir / "manifest.json").read_bytes())
    for name, meta in readback["files"].items():
        raw = (out_dir / name).read_bytes()
        if digest(raw) != meta["sha256"] or len(raw) != meta["bytes"]:
            raise RuntimeError(f"published {name} does not match its manifest; generation not recorded")
    recorded = catalog.record_generation(channel, digest(manifest_raw), sum(1 for _ in files), through)
    return {"generation": generation, "catalog_generation_id": recorded, "outbox_through": through, "outbox_entries_covered": pending,
            "files": files, "manifest_sha256": digest(manifest_raw), "verified_readback": True}
