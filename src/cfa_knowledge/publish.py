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
from .catalog import canonical, digest, now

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


def _by_kind(catalog, kinds, records):
    """Current public records of each kind: from one snapshot already read (`records`), or read per kind."""
    if records is None:
        return {k: catalog.current([k], audience="public") for k in kinds}
    out = {k: [] for k in kinds}
    for r in records:
        if r["kind"] in out:
            out[r["kind"]].append(r)
    return out


def build_facts(catalog, season, records=None):
    cur = _by_kind(catalog, [*ESSENTIAL_KINDS, "forecast", "conflict_case"], records)
    forecasts = cur["forecast"]
    # Open conflict cases per game: the accepted score stays published, marked under review until the case is resolved.
    open_cases = {}
    for c in cur["conflict_case"]:
        if c["payload"].get("status") == "open" and c["payload"].get("game_id"):
            open_cases.setdefault(c["payload"]["game_id"], []).append(ref(c))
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
            "participation", "condition", "result_status", "result_source")},
            "display_label": display_label(p), "verification": g["verification"], "synthetic": g["synthetic"],
            "schedule_note": p.get("schedule_note")}
        if g["record_id"] in open_cases:
            # Scores of the competing claims stay in the case records: only the state and the case references are public.
            item["review"] = {"status": "under_review", "cases": sorted(open_cases[g["record_id"]])}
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


def build_catalog_index(catalog, season=2026, records=None):
    """The Records Room's small entry file: coverage counts for every public current record by cabinet, drawer and record
    type, plus the sources. Records themselves are retrieved through the partitioned index (index.py), so this file does
    not grow with the archive (listing every record made it 26 MB with full history)."""
    from .index import coverage, row
    records = records if records is not None else catalog.current(audience="public")
    rows = {r["record_id"]: row(r) for r in records}
    return {"schema": "cfa-knowledge-catalog/1", "cabinets": coverage(rows),
            "listing": {"season": season, "counted": len(rows),
                        "scope": "every public current record, all seasons, is individually retrievable through the partitioned index"},
            "sources": [{k: s[k] for k in ("id", "grants", "independence_group", "description", "revoked", "expires_at")} for s in catalog.sources()]}


def build_research(catalog, records=None):
    kinds = ["finding", "null_result", "question", "protocol", "study_run", "incident", "model_version", "forecast_archive",
             "accountability_result", "cfp_simulation"]
    out = {}
    for kind in kinds:
        out[kind] = [{"ref": ref(r), "title": r["title"], "epistemic": r["epistemic"], "verification": r["verification"],
                      "known_at": r["known_at"], "payload": r["payload"] if kind not in {"cfp_simulation", "accountability_result", "forecast_archive"} else None,
                      "stale_dependencies": r["stale_dependencies"]} for r in _by_kind(catalog, [kind], records)[kind]]
    return {"schema": "cfa-knowledge-research/1", **out}


def build_expertise(catalog, records=None):
    """The expertise departments as filed (ninth pass), with the indicator registry and the lens definitions."""
    from . import expertise
    from .demonstrations import lens_catalog
    from .ninth_studies import STUDIES as NINTH
    from .tenth_studies import STUDIES as TENTH
    STUDIES = NINTH + TENTH
    records = records if records is not None else catalog.current(["concept", "technique_rubric"], audience="public")
    departments = {}
    for r in records:
        p = r["payload"]
        if r["kind"] in ("concept", "technique_rubric") and p.get("department") and "expertise" in r["facets"].get("subject", []):
            departments.setdefault(p["department"], {"title": p["department_title"], "entries": []})["entries"].append(
                {"ref": ref(r), **{k: p[k] for k in ("id", "kind", "topic", "title", "definition", "explanation", "evidence_status",
                                                     "indicators", "deepens", "related", "sources", "profile", *expertise.RUBRIC_FIELDS) if k in p}})
    for d in departments.values():
        d["entries"].sort(key=lambda e: (e["topic"], e["title"]))
    # Study records carry permanent identifiers; the registered study name is in the title (research_cycle files them).
    names = {f.__name__.replace("_", " ") for f in STUDIES}
    studies = sorted(({"ref": ref(r), "study": r["title"].split(": ", 1)[1], "kind": r["kind"], "supported": r["kind"] == "finding",
                       "question": r["payload"].get("question"), "conclusion": r["payload"].get("conclusion"),
                       "practical_importance": (r["payload"].get("result") or {}).get("practical_importance"),
                       "limitations": r["payload"].get("limitations", [])}
                      for r in records if r["kind"] in ("finding", "null_result") and r["payload"]
                      and r["title"].split(": ", 1)[-1] in names and r["payload"].get("status") != "superseded"), key=lambda x: x["study"])
    data = expertise.load()
    return {"schema": "cfa-knowledge-expertise/1", "departments": {k: departments[k] for k in expertise.DEPARTMENTS if k in departments},
            "indicators": data["indicators"]["indicators"], "not_in_catalog": data["indicators"]["not_in_catalog"],
            "indicator_note": expertise.INDICATOR_NOTE, "lenses": lens_catalog(), "studies": studies,
            "sources": data["sources"]["sources"], "authorship": data["departments"]["offense"]["authorship"]}


def publish(catalog, out_dir, season=2026, channel="essential", programs=False):
    """Publish one generation atomically and verify it by reading it back. Returns the receipt.

    programs=True also publishes one program-intelligence file per active FBS program (programs-<generation>/<id>.json),
    listed and hashed in the manifest like every other file; the full-build CLI paths turn it on."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    through = catalog.outbox_high_water()
    pending = len(catalog.pending_outbox())
    started = now()
    staging = out_dir / f".staging-{os.getpid()}"
    shutil.rmtree(staging, ignore_errors=True)
    staging.mkdir()
    files = {}
    # One consistent snapshot of the public catalog feeds every file of this generation.
    records = catalog.current(audience="public")
    files["facts.json"] = _write(staging / "facts.json", dict(build_facts(catalog, season, records), fingerprint=catalog.fingerprint()))
    files["catalog.json"] = _write(staging / "catalog.json", build_catalog_index(catalog, season, records))
    files["research.json"] = _write(staging / "research.json", build_research(catalog, records))
    files["expertise.json"] = _write(staging / "expertise.json", build_expertise(catalog, records))
    generation = len(catalog.generations(channel)) + 1
    # The partitioned index lives in a generation-numbered folder, so a reader holding the previous manifest still finds
    # the partitions it names while this generation is moved into place.
    from .index import publish_index
    index_dir = f"index-{generation:05d}"
    # Partitions go straight into the shared, content-addressed parts folder: adding files there never changes what an
    # existing generation reads, and the new index folder names them relative to its final location.
    files[f"{index_dir}/manifest.json"] = publish_index(catalog, staging / index_dir, season, records, shared=out_dir / "parts")[0]
    program_dir = None
    if programs:
        from .program_intelligence import build_all
        program_dir = f"programs-{generation:05d}"
        (staging / program_dir).mkdir()
        from .football_questions import APP_KEYS, analyst, for_app
        built = build_all(catalog, season)
        ask = analyst(catalog, season)
        index = []
        for p in built["programs"]:
            p["questions"] = for_app(ask.answer(p["program_id"], APP_KEYS))
            name = f"{program_dir}/{p['program_id'].rsplit(':', 1)[-1]}.json"
            files[name] = _write(staging / name, p)
            index.append({"program_id": p["program_id"], "team": p["team"], "file": name})
        files[f"{program_dir}/index.json"] = _write(staging / program_dir / "index.json",
                                                    {"schema": built["schema"], "season": season, "programs": index, "scope": built["scope"]})
    manifest = {"schema": "cfa-knowledge-manifest/1", "channel": channel, "generation": generation, "season": season,
                "published_at": now(), "started_at": started, "outbox_through": through, "outbox_entries_covered": pending,
                "catalog_fingerprint": catalog.fingerprint(), "files": files, "index": f"{index_dir}/manifest.json",
                **({"programs": f"{program_dir}/index.json"} if program_dir else {}),
                "policy": "Public audience only. Essential facts publish without waiting for analytics or research."}
    manifest_raw = json.dumps(manifest, indent=1, sort_keys=True).encode()
    (staging / "manifest.json").write_bytes(manifest_raw)
    shutil.rmtree(out_dir / index_dir, ignore_errors=True)
    os.replace(staging / index_dir, out_dir / index_dir)
    if program_dir:
        shutil.rmtree(out_dir / program_dir, ignore_errors=True)
        os.replace(staging / program_dir, out_dir / program_dir)
    for name in files:
        if "/" not in name:
            os.replace(staging / name, out_dir / name)
    os.replace(staging / "manifest.json", out_dir / "manifest.json")
    staging.rmdir()
    # Read back what a reader would get; never record a generation that is not actually available.
    readback = json.loads((out_dir / "manifest.json").read_bytes())
    for name, meta in readback["files"].items():
        raw = (out_dir / name).read_bytes()
        if digest(raw) != meta["sha256"] or len(raw) != meta["bytes"]:
            raise RuntimeError(f"published {name} does not match its manifest; generation not recorded")
    index_root = out_dir / index_dir
    from .index import read_partition
    index_manifest = json.loads((index_root / "manifest.json").read_bytes())
    for name in index_manifest["files"]:
        try:
            read_partition(index_root, index_manifest, name)
        except ValueError as e:
            raise RuntimeError(f"published index partition {name} does not match its manifest; generation not recorded") from e
    # Keep this generation's index and the previous one (readers mid-switch); older index folders are removed.
    for prefix in ("index", "programs"):
        for old in sorted(out_dir.glob(prefix + "-*")):
            if old.is_dir() and old.name < f"{prefix}-{generation - 1:05d}":
                shutil.rmtree(old)
    from .index import prune_parts
    prune_parts(out_dir)
    recorded = catalog.record_generation(channel, digest(manifest_raw), sum(1 for _ in files), through)
    return {"generation": generation, "catalog_generation_id": recorded, "outbox_through": through, "outbox_entries_covered": pending,
            "files": files, "manifest_sha256": digest(manifest_raw), "verified_readback": True}
