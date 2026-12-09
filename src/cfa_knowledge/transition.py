"""Staged operational transition of the Records Room (prepared and tested here; executing any stage needs the owner).

Stages, chosen by the RECORDS_ROOM_STAGE setting (anything unknown or missing reads as `dormant`, failing closed):

  dormant      Stage 1. Foundation code is present; production keeps publishing from its existing files and nothing is
               filed or published by the Records Room. The app already falls back when no verified generation exists.
  parallel     Stage 2. Production workflows also file every artifact through the universal intake and publish a
               generation to a private directory (never the site), recording a per-item timing chain.
  observation  Stage 3. As parallel, plus an independent reader verifies each item in the private generation; the
               observation report decides whether the evidence is representative and meets the objective.
  active       Stage 4. The catalog-based generation is published to the site. Allowed only when the activation gate
               has no blockers AND the owner approved a tested SHA.

Each item's chain is measured segment by segment, never as one number, and each timestamp records where it came from
(`production` from the existing latency ledger, `local` from this cycle):

  event -> source_available -> detected -> validated -> filed -> published -> readback

A segment with a missing end stays unknown; the 95%-within-5-minutes objective is computed only over items whose chain
from source availability to an independent readback is complete and comes from actual events, otherwise it is unknown.

    PYTHONPATH=src python -m cfa_knowledge.transition rehearse --ledger operations/latency-ledger.json --out <dir>
"""
from __future__ import annotations

import copy
import json
import os
import statistics
import time
from datetime import datetime, timezone
from pathlib import Path

STAGE_ENV = "RECORDS_ROOM_STAGE"
STAGES = {
    "dormant": {"files": False, "publishes_private": False, "independent_readback": False, "publishes_site": False},
    "parallel": {"files": True, "publishes_private": True, "independent_readback": False, "publishes_site": False},
    "observation": {"files": True, "publishes_private": True, "independent_readback": True, "publishes_site": False},
    "active": {"files": True, "publishes_private": True, "independent_readback": True, "publishes_site": True},
}
CHAIN = ("event", "source_available", "detected", "validated", "filed", "published", "readback")
SEGMENTS = list(zip(CHAIN, CHAIN[1:]))
TARGET_SECONDS, OBJECTIVE = 300, 0.95
# Representative actual-event evidence: elapsed time alone is not enough (two quiet weeks prove nothing).
REPRESENTATIVE = {"games": 100, "ranking_releases": 6, "game_days": 6, "saturdays": 3, "busiest_day_games": 40}
CLOCKS = {"artifact": "actual", "production": "actual", "local": "local"}
GAME_FIELDS = ("game_id", "home", "away", "start_date", "completed")


def current_stage(env=None) -> str:
    value = (env if env is not None else os.environ).get(STAGE_ENV, "dormant").strip().lower()
    return value if value in STAGES else "dormant"


def _now():
    return datetime.now(timezone.utc)


def _iso(t):
    return t.isoformat() if t else None


def _t(value):
    if not value:
        return None
    t = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    return t if t.tzinfo else t.replace(tzinfo=timezone.utc)


def validate_games(doc):
    """The artifact contract checked before anything is filed (missing fields reject the whole artifact)."""
    problems = [f"row {i}: missing {f}" for i, g in enumerate(doc.get("games", [])) for f in GAME_FIELDS if f not in g]
    if not doc.get("retrieved_at") or "season" not in doc:
        problems.append("artifact: missing retrieved_at or season")
    return problems


def _readback(publish_dir, game_ids):
    """Independent reader: a fresh read of the published manifest and facts, verified by hash, then each item located."""
    from .catalog import digest
    manifest = json.loads((Path(publish_dir) / "manifest.json").read_bytes())
    raw = (Path(publish_dir) / "facts.json").read_bytes()
    if digest(raw) != manifest["files"]["facts.json"]["sha256"]:
        raise RuntimeError("facts.json does not match its manifest")
    finals = {g["provider_game_id"]: g for g in json.loads(raw)["games"] if g.get("completed")}
    return {gid: gid in finals for gid in game_ids}


def cycle(catalog, doc, publish_dir, stage="parallel", production=None, mechanism="cfbd_refresh", clock=_now):
    """One parallel-filing cycle for a games artifact. Returns per-item chains; files nothing in the dormant stage."""
    flags = STAGES[stage]
    if not flags["files"]:
        return {"stage": stage, "filed": False, "items": []}
    from .intake import Intake
    production = production or {}
    detected = clock()
    problems = validate_games(doc)
    if problems:
        return {"stage": stage, "filed": False, "rejected": problems[:20], "items": []}
    validated = clock()
    result = Intake(catalog).games(doc, mechanism=mechanism)
    filed = clock()
    changed = [c["provider_game_id"] for c in catalog.resolve(result["receipt"])["payload"].get("changes", [])]
    published = readback = None
    found = {}
    if flags["publishes_private"] and changed:
        from .publish import publish
        publish(catalog, publish_dir, season=doc["season"])
        published = clock()
        if flags["independent_readback"]:
            found = _readback(publish_dir, changed)
            readback = clock()
    rows = {g["game_id"]: g for g in doc["games"]}
    items = []
    for gid in changed:
        prod = production.get(f"game:{int(gid)}", {})
        chain = {
            # Kickoff from the artifact: the final whistle is not in any retained artifact, so event->available includes the game.
            "event": (rows[gid].get("start_date"), "artifact" if rows[gid].get("start_date") else None),
            "source_available": (prod.get("available_after"), "production" if prod.get("available_after") else None),
            "detected": (prod.get("detected_at") or _iso(detected), "production" if prod.get("detected_at") else "local"),
            "validated": (_iso(validated), "local"), "filed": (_iso(filed), "local"),
            "published": (_iso(published), "local") if published else (None, None),
            "readback": (_iso(readback), "local") if readback and found.get(gid) else (None, None),
        }
        items.append({"key": f"game:{int(gid)}", "outcome": "filed",
                      "chain": {k: {"at": v[0], "origin": v[1]} for k, v in chain.items()}})
    return {"stage": stage, "filed": True, "outcomes": result["outcomes"], "items": items}


def report(items):
    """Per-segment timings and the objective, keeping unknowns unknown and production separate from local."""
    seg = {}
    for a, b in SEGMENTS:
        vals, mixed = [], 0
        for it in items:
            ea, eb = it["chain"][a], it["chain"][b]
            ta, tb = _t(ea["at"]), _t(eb["at"])
            if not (ta and tb):
                continue
            if CLOCKS.get(ea["origin"]) != CLOCKS.get(eb["origin"]):
                mixed += 1  # a production time and a local rehearsal time are different clocks and different moments
                continue
            vals.append((tb - ta).total_seconds())
        seg[f"{a}->{b}"] = ({"items": len(vals), "excluded_mixed_origin": mixed, "median_seconds": round(statistics.median(vals), 3),
                             "p95_seconds": round(sorted(vals)[max(0, int(0.95 * len(vals)) - 1)], 3), "max_seconds": round(max(vals), 3)}
                            if vals else {"items": 0, "excluded_mixed_origin": mixed, "median_seconds": None, "p95_seconds": None, "max_seconds": None})
    actual = [it for it in items if it["chain"]["source_available"]["origin"] == "production"
              and it["chain"]["readback"]["origin"] == "production"]
    totals = [(_t(it["chain"]["readback"]["at"]) - _t(it["chain"]["source_available"]["at"])).total_seconds() for it in actual]
    within = sum(1 for s in totals if s <= TARGET_SECONDS)
    games = [it for it in actual if it["key"].startswith("game:")]
    days = {}
    for it in games:
        t = _t(it["chain"]["event"]["at"])
        if t:
            days.setdefault(t.date(), 0)
            days[t.date()] += 1
    coverage = {"games": len(actual), "ranking_releases": sum(1 for it in actual if not it["key"].startswith("game:")),
                "game_days": len(days), "saturdays": sum(1 for d in days if d.weekday() == 5),
                "busiest_day_games": max(days.values(), default=0)}
    representative = all(coverage[k] >= v for k, v in REPRESENTATIVE.items())
    share = within / len(totals) if totals else None
    return {"items": len(items), "segments": seg,
            "actual_event_chains_complete": len(actual), "coverage": coverage, "representative_thresholds": REPRESENTATIVE,
            "representative": representative,
            "objective": {"target_seconds": TARGET_SECONDS, "required_share": OBJECTIVE,
                          "share_within": round(share, 4) if share is not None else None,
                          "status": ("met" if share >= OBJECTIVE else "not met") if representative and share is not None else "unknown"}}


def gate(rep, android_passed=False, owner_approved_sha=None, stage=None):
    """Stage-4 activation blockers. An empty list is necessary, not sufficient: the owner still decides."""
    blockers = []
    if rep["objective"]["status"] != "met":
        blockers.append(f"objective {rep['objective']['status']}: {rep['actual_event_chains_complete']} complete actual-event chains")
    if not rep["representative"]:
        short = {k: f"{rep['coverage'][k]}/{v}" for k, v in REPRESENTATIVE.items() if rep["coverage"][k] < v}
        blockers.append(f"evidence not representative: {short}")
    if not android_passed:
        blockers.append("physical Android PWA acceptance not recorded")
    if not owner_approved_sha:
        blockers.append("no owner approval at a tested SHA")
    if stage not in (None, "observation"):
        blockers.append(f"activation must follow the observation stage, not {stage}")
    return blockers


def rehearse(ledger_path, out_dir, root=None):
    """Replay the production ledger's actual game events through stages 2 and 3 on a scratch catalog.

    For each game the production ledger measured, the scheduled row is filed first, then the final row is offered to
    one observation-stage cycle with the production timestamps attached. Local segments are timed for real; production
    segments come from the ledger; the source-to-public objective stays unknown because the readback is local."""
    from .catalog import Catalog
    from .importers import ROOT, Identities, Importer, load_registry
    root = Path(root or ROOT)
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    ledger = json.loads(Path(ledger_path).read_bytes())["items"]
    catalog = Catalog(out / "catalog.sqlite", out / "objects", durable=False)
    imp = Importer(catalog, Identities(load_registry()))
    imp.sources(); imp.organizations(); imp.season()
    rows = {}
    for rel in ("data/cfbd-2026-games.json", "data/cfbd-2026-postseason.json"):
        doc = json.loads((root / rel).read_bytes())
        for g in doc["games"]:
            rows[int(g["game_id"])] = (doc, g)
    items, skipped = [], []
    for key, prod in sorted(ledger.items()):
        if not key.startswith("game:"):
            skipped.append({"key": key, "reason": "ranking releases are replayed by the poll intake, not this games rehearsal"})
            continue
        gid = int(key.split(":")[1])
        if gid not in rows or not rows[gid][1].get("completed"):
            skipped.append({"key": key, "reason": "no completed row in the retained artifacts"})
            continue
        doc, g = rows[gid]
        start = _t(g["start_date"])
        pre = copy.deepcopy(doc)
        pre["games"] = [dict(g, completed=False, home_score=None, away_score=None)]
        pre["retrieved_at"] = _iso(start)
        from .intake import Intake
        Intake(catalog).games(pre, mechanism="rehearsal_schedule")
        final = copy.deepcopy(doc)
        final["games"] = [g]
        final["retrieved_at"] = prod.get("detected_at") or prod.get("published_at") or doc["retrieved_at"]
        c = cycle(catalog, final, out / "generation", stage="observation", production={key: prod})
        items.extend(c["items"])
    rep = report(items)
    return {"label": "Rehearsal of stages 2-3 on actual events from the production latency ledger. Production timestamps "
                     "are labelled 'production'; validation, filing, publication and readback ran locally.",
            "ledger": str(ledger_path), "ledger_items": len(ledger), "replayed": len(items), "skipped": skipped,
            "report": rep, "gate": gate(rep, stage="observation"), "stage_default": current_stage({}),
            "items": items}


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("command", choices=["rehearse", "stage"])
    ap.add_argument("--ledger", default="operations/latency-ledger.json")
    ap.add_argument("--out")
    ap.add_argument("--evidence")
    a = ap.parse_args(argv)
    if a.command == "stage":
        print(json.dumps({"stage": current_stage(), **STAGES[current_stage()]}))
        return 0
    started = time.monotonic()
    result = rehearse(a.ledger, a.out)
    result["seconds"] = round(time.monotonic() - started, 1)
    text = json.dumps(result, indent=1, sort_keys=True) + "\n"
    if a.evidence:
        Path(a.evidence).write_text(text)
    print(json.dumps({k: v for k, v in result.items() if k != "items"}, indent=1, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
