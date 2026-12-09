"""Eight filing lifecycles, demonstrated end to end on a disposable copy of the populated catalog.

Each event is filed once through the universal Lifecycle operations, then published as a new essential generation.
The receipt records the filing, the generation, the elapsed time from filing to verified publication, and what
every destination now reads. No model, simulation, research job or app build runs between filing and publication:
analytical records that depended on the changed facts are flagged Update Pending instead of being recomputed.

Every invented fact is filed with provenance 'synthetic' and is labeled as such in publication. This module never
touches the production catalog or the committed app data; it restores the populated catalog into a scratch folder.
"""
from __future__ import annotations

import json
import tempfile
import time
from pathlib import Path

from .catalog import Catalog
from .filing import Lifecycle
from .identity import Identities, cfa_id, load_registry
from .publish import publish

DEMO_SOURCE = "lifecycle-demonstration"
GRANTS = {"facts": ["store", "read", "analyze", "publish"], "metadata": ["store", "read", "analyze", "publish"]}


def _facts(pub):
    return json.loads((Path(pub) / "facts.json").read_bytes())


def _game(facts, gid):
    return next((g for g in facts["games"] if g["id"] == gid), None)


def run(catalog: Catalog, workdir):
    ids = Identities(load_registry())
    tt, miami, kansas, kstate = (ids.require(n) for n in ("Texas Tech", "Miami (FL)", "Kansas", "Kansas State"))
    catalog.register_source(DEMO_SOURCE, GRANTS, "demonstration", description="Synthetic lifecycle demonstration fixtures")
    life = Lifecycle(catalog, DEMO_SOURCE, synthetic=True)
    pub = Path(workdir) / "published"
    baseline = publish(catalog, pub)
    facts0 = _facts(pub)
    tt_game = facts0["by_school"][tt]["next_game"]
    receipts = [{"event": "baseline", "generation": baseline["generation"], "texas_tech_next_game": tt_game}]

    def step(event, file_fn, check):
        t0 = time.perf_counter()
        filed = file_fn()
        filed_s = time.perf_counter() - t0
        receipt = publish(catalog, pub)
        elapsed = time.perf_counter() - t0
        facts = _facts(pub)
        research = json.loads((pub / "research.json").read_bytes())
        result = {"event": event, "filed": {k: filed.get(k) for k in ("record_id", "version", "duplicate")},
                  "generation": receipt["generation"], "filing_seconds": round(filed_s, 3),
                  "filing_to_verified_publication_seconds": round(elapsed, 3), "analytics_run": False,
                  "observed": check(facts, research)}
        receipts.append(result)
        return result

    # 1. New game announced.
    new_game = cfa_id("game", "demonstration/2026/kansas-vs-kansas-state")
    step("new_game_announced", lambda: life.announce_game(new_game, {
        "season": 2026, "week": 17, "season_type": "postseason", "home_id": kansas, "away_id": kstate, "home": "Kansas",
        "away": "Kansas State", "neutral_site": True, "start_date": "2027-01-03T20:00:00.000Z", "home_score": None,
        "away_score": None, "label": "Demonstration Bowl"}, {"school": [kansas, kstate], "season": ["2026"]},
        "Demonstration Bowl: Kansas State vs Kansas (synthetic)"),
        lambda f, r: {"game_published": _game(f, new_game) is not None, "synthetic_label": (_game(f, new_game) or {}).get("synthetic"),
                      "kansas_next_game": f["by_school"][kansas]["next_game"] == new_game,
                      "kansas_state_next_game": f["by_school"][kstate]["next_game"] == new_game})

    # 2. Kickoff change on Texas Tech's real next game (the changed time is synthetic).
    before = _game(facts0, tt_game)
    step("kickoff_changed", lambda: life.change_kickoff(tt_game, "2026-12-20T17:00:00.000Z", "Demonstration: kickoff moved (synthetic)"),
         lambda f, r: {"old_kickoff": before["start_date"], "new_kickoff": _game(f, tt_game)["start_date"],
                       "texas_tech_next_game_unchanged": f["by_school"][tt]["next_game"] == tt_game,
                       "miami_next_game_unchanged": f["by_school"][miami]["next_game"] == tt_game,
                       "official_forecast_flagged_update_pending": _game(f, tt_game).get("forecast", {}).get("update_pending")})

    # 3. Completed game.
    step("game_completed", lambda: life.record_result(tt_game, 24, 27),
         lambda f, r: {"completed": _game(f, tt_game)["completed"], "score": [_game(f, tt_game)["away_score"], _game(f, tt_game)["home_score"]],
                       "forecast_withdrawn_from_live_card": "forecast" not in _game(f, tt_game),
                       "texas_tech_next_game": f["by_school"][tt]["next_game"]})

    # 4. Ranking release.
    latest = facts0["rankings"]["latest"]["CFP Rankings"]
    entries = [dict(e) for e in latest["entries"]]
    step("ranking_released", lambda: life.release_ranking(cfa_id("ranking_release", "demonstration/CFP Rankings/2026/week-16"),
                                                          "CFP Rankings", 2026, latest["week"] + 1, entries,
                                                          "2026-12-21T01:00:00Z", "CFP Rankings, 2026 Week 16 (synthetic)"),
         lambda f, r: {"latest_cfp_week": f["rankings"]["latest"]["CFP Rankings"]["week"],
                       "synthetic_label": f["rankings"]["latest"]["CFP Rankings"]["synthetic"],
                       "history_weeks": [h["week"] for h in f["rankings"]["history"] if h["poll"] == "CFP Rankings"]})

    # 5. Official playoff selection (a new version of the field: seeds 11 and 12 swapped, synthetic).
    sel = facts0["selection"]
    seeds = [dict(s) for s in sel["seeds"]]
    a, b = next(s for s in seeds if s["seed"] == 11), next(s for s in seeds if s["seed"] == 12)
    a["seed"], b["seed"] = 12, 11
    sel_id = sel["ref"].rsplit("@", 1)[0]
    step("playoff_selection", lambda: life.select_playoff_field(sel_id, 2026, sorted(seeds, key=lambda s: s["seed"]),
                                                                sel["announced_at"], "2026 CFP Official Field and Seeds (synthetic revision)",
                                                                extra={"status": "demonstration revision"}),
         lambda f, r: {"selection_version": f["selection"]["ref"].rsplit("@", 1)[1], "synthetic_label": f["selection"]["synthetic"],
                       "seed_of_" + a["team"].replace(" ", "_"): f["by_school"][a["team_id"]].get("seed"),
                       "seed_of_" + b["team"].replace(" ", "_"): f["by_school"][b["team_id"]].get("seed")})

    # 6. Coaching change.
    coach = cfa_id("person", "demonstration/coach/texas-tech")
    step("coaching_change", lambda: life.appoint_coach(coach, "Demonstration Coach (synthetic)", tt, "Head Coach", 2026,
                                                       effective_at="2026-12-22T00:00:00Z"),
         lambda f, r: {"texas_tech_head_coach": next(s for s in f["schools"] if s["id"] == tt).get("head_coach")})

    # 7. Player transfer.
    player = cfa_id("person", "demonstration/player/qb")
    step("player_transfer", lambda: life.record_transfer(player, "Demonstration Player (synthetic)", kansas, tt, 2027, "portal_entry"),
         lambda f, r: {"transfers_published": [t for t in f.get("transfers", []) if t["person_id"] == player]})

    # 8. Research finding.
    finding = cfa_id("finding", "demonstration/finding")
    essential_before = {k: v for k, v in _facts(pub).items() if k != "fingerprint"}
    step("research_finding", lambda: life.register_finding(finding, "Demonstration finding (synthetic)",
                                                           "A labeled fixture showing a finding filed once and published.",
                                                           "analytical_conclusion", schools=[tt]),
         lambda f, r: {"finding_published": any(x["ref"].startswith(finding) for x in r["finding"]),
                       "essential_facts_unchanged_by_research":
                           {k: v for k, v in f.items() if k != "fingerprint"} == essential_before})
    return {"schema": "cfa-lifecycle-demonstration/1", "catalog_fingerprint_after": catalog.fingerprint(),
            "verify": catalog.verify()["ok"], "receipts": receipts}


def run_on_copy(backup_dir, out_path=None):
    from .recovery import restore
    with tempfile.TemporaryDirectory() as tmp:
        restore(backup_dir, Path(tmp) / "catalog")
        # A throwaway copy deleted afterwards (as transition.py's rehearsal copy): no per-write fsync needed.
        catalog = Catalog(Path(tmp) / "catalog" / "catalog.sqlite", Path(tmp) / "catalog" / "objects", durable=False)
        result = run(catalog, tmp)
    if out_path:
        Path(out_path).write_text(json.dumps(result, indent=1) + "\n")
    return result


def single_update(catalog: Catalog, event, publish_dir):
    """File exactly one synthetic record change on a scratch catalog and publish one generation (browser propagation test)."""
    ids = Identities(load_registry())
    catalog.register_source(DEMO_SOURCE, GRANTS, "demonstration", description="Synthetic lifecycle demonstration fixtures")
    life = Lifecycle(catalog, DEMO_SOURCE, synthetic=True)
    facts = _facts(publish_dir)
    tt = ids.require("Texas Tech")
    if event == "kickoff":
        gid = facts["by_school"][tt]["next_game"]
        # A different day as well as a different time, so date-only lists show the change too.
        filed = life.change_kickoff(gid, "2026-12-21T17:00:00.000Z", "Demonstration: kickoff moved (synthetic)")
        expected = {"game": gid, "start_date": "2026-12-21T17:00:00.000Z"}
    elif event in {"ap", "cfp"}:
        poll = "AP Top 25" if event == "ap" else "CFP Rankings"
        latest = facts["rankings"]["latest"][poll]
        entries = [dict(e) for e in latest["entries"]]
        first, second = entries[0], entries[1]
        first["rank"], second["rank"] = 2, 1
        entries = [{k: v for k, v in e.items() if k != "points"} for e in entries]
        filed = life.release_ranking(cfa_id("ranking_release", f"demonstration/{poll}/2026/week-{latest['week'] + 1}"), poll, 2026,
                                     latest["week"] + 1, entries, "2026-12-21T01:00:00Z", f"{poll}, 2026 Week {latest['week'] + 1} (synthetic)")
        expected = {"poll": poll, "week": latest["week"] + 1, "new_first": second["team"], "new_second": first["team"]}
    else:
        raise ValueError(event)
    receipt = publish(catalog, publish_dir)
    return {"event": event, "record": f"{filed['record_id']}@{filed['version']}", "generation": receipt["generation"], **expected}
