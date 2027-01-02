"""Live candidate validation, kept independent of the frozen scenario (independent review, 2027-01-01).

Scenario tests read frozen December 31 copies. The data about to be published is still validated as it is: these checks
run on the live repository files, and the same checks must reject a deliberately broken candidate while the frozen
counterpart stays valid.
"""
from __future__ import annotations

import copy
import json
from collections import Counter
from datetime import date, timedelta

import scenario

from cfa_knowledge.identity import Identities, cfa_id, load_registry
from cfa_knowledge.importers import ROOT
from cfa_knowledge.intake import Intake, correction_evidence


def problems(cat, fast, postseason):
    """Publication obligations of a rapid-results and public-postseason candidate against the library."""
    out, ids = [], Identities(load_registry())
    seen = Counter(e.get("game_id") for e in fast.get("events", []))
    out += [f"duplicate rapid event for game {g}" for g, n in seen.items() if n > 1]
    for e in fast.get("events", []):
        if e.get("status") not in Intake.RESULT_STATUSES:
            continue
        rec = cat.resolve(cfa_id("game", f"cfbd-game/{e['game_id']}"))
        if not rec["available"]:
            out.append(f"rapid result for a game the library does not list: {e['game_id']}")
            continue
        p = rec["payload"]
        if (ids.school(e.get("home") or ""), ids.school(e.get("away") or "")) != (p["home_id"], p["away_id"]):
            out.append(f"rapid result teams differ from the library game: {e['game_id']}")
        elif p["completed"] and (p["home_score"], p["away_score"]) != (e["home_score"], e["away_score"]) \
                and not (e["status"] == "corrected" and correction_evidence(e, e["home_score"], e["away_score"])):
            # A "corrected" label is not authority: only the review's evidence is (intake.correction_evidence).
            out.append(f"rapid result contradicts the accepted final without correction authority: {e['game_id']}")
        if e.get("status") == "corrected" and not correction_evidence(e, e.get("home_score"), e.get("away_score")):
            out.append(f"rapid result labelled corrected without correction evidence: {e['game_id']}")
    days = Counter()
    for g in postseason.get("games", []):
        day = str(g.get("start_date") or "")[:10]
        if day:
            days[(frozenset((g["home"], g["away"])), day)] += 1
    for (teams, day), n in days.items():
        d = date.fromisoformat(day)
        near = sum(days.get((teams, (d + timedelta(days=k)).isoformat()), 0) for k in (-1, 0, 1))
        if n > 1 or near > n:
            out.append(f"duplicate postseason game: {sorted(teams)} around {day}")
    return sorted(set(out))


def live():
    return (json.loads((ROOT / "web/public/fast-results.json").read_bytes()),
            json.loads((ROOT / "web/public/postseason-2026.json").read_bytes()))


def test_the_live_candidate_meets_its_publication_obligations(populated_root):
    from cfa_knowledge import Catalog
    cat = Catalog(populated_root / "catalog.sqlite", populated_root / "objects", durable=False)
    fast, post = live()
    assert problems(cat, fast, post) == []


def test_a_broken_live_candidate_is_rejected_while_the_frozen_scenario_stays_valid(populated_root, scenario_populated_root):
    from cfa_knowledge import Catalog
    cat = Catalog(populated_root / "catalog.sqlite", populated_root / "objects", durable=False)
    fast, post = live()
    target = next(e for e in fast["events"] if e.get("status") in Intake.RESULT_STATUSES)
    swapped = copy.deepcopy(fast)
    next(e for e in swapped["events"] if e["game_id"] == target["game_id"]).update(home=target["away"], away=target["home"])
    assert f"rapid result teams differ from the library game: {target['game_id']}" in problems(cat, swapped, post)
    doubled = copy.deepcopy(post)
    g = doubled["games"][0]
    doubled["games"].append(dict(g, game_id=f"calendar-copy-of-{g['game_id']}"))
    assert any(p.startswith("duplicate postseason game") for p in problems(cat, fast, doubled))
    frozen = Catalog(scenario_populated_root / "catalog.sqlite", scenario_populated_root / "objects", durable=False)
    assert problems(frozen, scenario.load("web/public/fast-results.json"), scenario.load("web/public/postseason-2026.json")) == []


def test_an_unsupported_correction_label_is_rejected_by_the_candidate_check(populated_root):
    """Independent re-review counterexample: an event carrying only the game, teams, score, time and status corrected
    passed this check. It must not."""
    from cfa_knowledge import Catalog
    cat = Catalog(populated_root / "catalog.sqlite", populated_root / "objects", durable=False)
    fast, post = live()
    target = next(e for e in fast["events"] if e.get("status") in ("confirmed", "provisional"))
    bare = copy.deepcopy(fast)
    next(e for e in bare["events"] if e["game_id"] == target["game_id"]).update(
        status="corrected", home_score=target["home_score"] + 2)
    found = problems(cat, bare, post)
    assert f"rapid result labelled corrected without correction evidence: {target['game_id']}" in found
