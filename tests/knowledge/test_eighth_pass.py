"""Eighth pass: summary-only discovery evidence, the blue-chip cross-check and the committed discovery batches."""
from __future__ import annotations

import json
from pathlib import Path

from cfa_knowledge import discovery, seventh_studies as ss

from .test_seventh_pass import league  # noqa: F401  (shared synthetic league fixture)

ROOT = Path(__file__).resolve().parents[2]


def _batch(confidence=None, review="search summary"):
    e = {"slug": "tempo", "domain": "analytics", "title": "Tempo and play volume", "status": "partially_supported",
         "knowledge": "Faster offenses run more plays per game, which also adds plays for their own defense.", "sources": ["s1"]}
    if confidence:
        e["confidence"] = confidence
    return {"batch": "2026-12-test8", "accessed": "2026-12-09",
            "sources": [{"id": "s1", "title": "Reference", "publisher": "Example", "url": "https://example.org/a",
                         "restriction": "WIKI", "review": review}],
            "entries": [e]}


def test_summary_only_sources_cap_confidence_and_carry_their_review_level():
    assert discovery.check_batch(_batch()) == []
    assert any("at most moderate" in p for p in discovery.check_batch(_batch(confidence="high")))
    assert discovery.check_batch(_batch(confidence="high", review="page read")) == []
    assert any("review must be" in p for p in discovery.check_batch(_batch(review="skimmed")))
    base = {"sources": [], "entries": [], "connections": []}
    merged = discovery.merge(base, [_batch()])
    assert merged["sources"][-1]["review"] == "search summary"


def test_committed_discovery_batches_are_valid_and_honest_about_review():
    batches = sorted((ROOT / "data/knowledge/public/batches").glob("*.json"))
    assert batches, "at least one discovery cycle is committed"
    data = discovery.load_all()
    for path in batches:
        b = json.loads(path.read_text())
        prior = discovery.prior_batches(path)
        assert discovery.check_batch(b, discovery.merge(discovery.pk.load(), prior)) == [], path.name
        assert all(s.get("review") in discovery.REVIEW_LEVELS for s in b["sources"]), path.name
    assert len(data["entries"]) > 83


def _champ_catalog(winners):
    games = [{"payload": {"season": s, "season_type": "postseason", "completed": True, "home_division": "FBS",
                          "away_division": "FBS", "home_score": 30, "away_score": 20, "start_date": f"{s + 1}-01-10",
                          "home_id": tid, "away_id": "t1", "home": name, "away": "T1"}} for s, (tid, name) in winners.items()]
    return type("C", (), {"current": staticmethod(lambda kinds: games if kinds == ["game"] else [])})()


def test_blue_chip_exceptions_are_checked_against_the_published_ratio(league, monkeypatch):
    # t30 (10% in our record) wins 2023 under Michigan's name, whose published ratio meets the line, and 2025 under
    # Indiana's, whose published ratio does not: only the second is a contradiction.
    winners = {s: ("t0", "T0") for s in range(2017, 2026)}
    winners[2023], winners[2025] = ("t30", "Michigan"), ("t30", "Indiana")
    r = ss.blue_chip_ratio_threshold(_champ_catalog(winners))
    assert [c["champion"] for c in r["contradictions"]] == ["Indiana"]
    assert r["contradictions"][0]["public_ratio"] == 0.08
    assert [w["champion"] for w in r["crosscheck"]["withdrawn"]] == ["Michigan"]
    assert r["crosscheck"]["unverified"] == []
    assert not r["supported"]
    assert any("in-house stars" in d for d in r["data_quality"])
    assert all(p["url"].startswith("https://") for p in ss.PUBLIC_BLUE_CHIP)


def test_a_later_cycle_can_only_revisit_entries_that_exist():
    b = _batch()
    b["entries"][0]["revisits"] = ["pk/c1/odd-stack-335"]
    assert any("revisits unknown entry" in p for p in discovery.check_batch(b))
    existing = {"sources": [], "entries": [{"id": "pk/c1/odd-stack-335", "title": "3-3-5 odd stack"}]}
    assert discovery.check_batch(b, existing) == []
    merged = discovery.merge({"sources": [], "entries": [{"id": "pk/c1/odd-stack-335", "title": "x", "domain": "defense"}],
                              "connections": []}, [b])
    assert merged["entries"][-1]["revisits"] == ["pk/c1/odd-stack-335"]


def test_discovery_run_log_records_every_cycle_and_its_review_level():
    log = discovery.runs()
    ids = [r["id"] for r in log["runs"]]
    assert ids[:2] == ["2026-12-09-r1", "2026-12-09-r2"]          # the blocked run stays recorded
    summary_runs = [r for r in log["runs"] if r.get("pages_read") == 0 and r["outcome"].startswith("completed")]
    assert len(summary_runs) >= 2 and all("search" in r["method"] for r in summary_runs)
    assert any(r.get("revisits") for r in summary_runs)            # later cycles revisit earlier conclusions


# ------------------------------------------------------------------ validation studies on a synthetic league
from types import SimpleNamespace  # noqa: E402

import pytest  # noqa: E402

from cfa_knowledge import eighth_studies as es  # noqa: E402

from .test_seventh_pass import _league, _record  # noqa: E402


def test_trajectory_classification_separates_steady_from_inconclusive():
    assert es.classify_trajectory([0.2, 3.0]) == "rising" and es.classify_trajectory([-4.0, -0.1]) == "falling"
    assert es.classify_trajectory([-1.0, 1.2]) == "steady"            # the whole interval sits inside the margin
    assert es.classify_trajectory([-6.0, 5.0]) == "inconclusive"      # includes zero but also large movement
    assert es.classify_trajectory([-1.4, 1.4], margin=1.0) == "inconclusive"
    assert es.classify_trajectory(None) is None


@pytest.fixture()
def dev_league(monkeypatch):
    """A league where teams returning most of their production improve against their talent, plus portal moves."""
    import random
    from cfa_knowledge import investigations
    # Fewer bootstrap resamples on the synthetic league keep the suite inside its time budget; the filed studies keep 2,000.
    monkeypatch.setattr(investigations, "RESAMPLES", 400)
    ctx = _league()
    rng = random.Random(3)
    talent = {(t, s): rng.gauss(0, 1) for s in ctx.ratings for t in ctx.ratings[s]}
    dev, ret, prev = {}, {}, {}
    for s in sorted(ctx.ratings):
        for t in list(ctx.ratings[s]):
            rp = rng.random()
            dev[(t, s)] = _record({"returning_production": {"percentPPA": rp}})
            ret[(t, s)] = _record({"portal_counts": {"net": rng.randint(-5, 5)}})
            ctx.ratings[s][t] = 6 * talent[(t, s)] + 0.5 * prev.get(t, 0) + 8 * rp + rng.gauss(0, 3)
            prev[t] = ctx.ratings[s][t] - 6 * talent[(t, s)]
    ctx.tables.update({"development_measure": dev, "retention_cohort": ret,
                       "membership": {(t, s): 1 for s in ctx.ratings for t in ctx.ratings[s]}})
    ctx.rating = lambda t, s: ctx.ratings.get(s, {}).get(t)
    ctx.talent = lambda t, s: (talent.get((t, s)), [])
    monkeypatch.setattr(es, "context", lambda catalog: ctx)
    monkeypatch.setattr(es, "_inputs", lambda catalog, ctx, used=(): SimpleNamespace(summary=lambda: {"records": 0}))
    return ctx


def test_development_signature_is_measured_but_player_development_stays_unknown(dev_league):
    r = es.talent_adjusted_vs_development(None)
    assert r["key"] == "talent-adjusted-vs-development"
    sig = r["result"]["development_signature"]
    assert sig["difference"] > 0 and sig["interval_95"][0] > 0           # high returning production improves the residual
    assert "controlling_prior_residual" in sig
    assert "not measurable" in json.dumps(r["result"]).lower() or any("person-level" in x for x in r["limitations"])


def test_trajectory_study_reports_every_margin_and_refuses_small_validation_groups(dev_league):
    r = es.trajectory_steadiness(None)
    res = r["result"]
    assert {str(m) for m in es.MARGINS} == set(res["by_margin"])
    assert all(sum(c.values()) == res["programs"] for c in res["by_margin"].values())
    v = res["validation"]
    assert v["sufficient"] == (v["counts"]["steady"] >= es.MIN_GROUP)
    if not v["sufficient"]:
        assert r["supported"] is False                     # too few steady windows: direction reported, not support


def test_out_of_sample_contributions_are_scored_on_held_out_seasons(dev_league):
    r = es.out_of_sample_contributions(None)
    m = r["result"]["models"]
    assert m["success_rate"]["out_of_sample_r2"] > m["explosiveness"]["out_of_sample_r2"]   # synthetic margins weight efficiency
    assert set(r["result"]["standardised_points_per_sd"]) == {"2014-2020", "2021-2025"}
    assert set(r["result"]["next_season_r"]) >= {"eff", "exp", "fin"}


# ------------------------------------------------------------------ the seven new program questions
EIGHTH_KEYS = ["success-factors", "unit-interaction", "talent-outperformance", "multi-season-development",
               "exploitable-weaknesses", "sustainable-measures", "future-changes"]


def test_new_questions_are_registered_with_public_knowledge_links():
    from cfa_knowledge import football_questions as fq
    ids = {e["id"] for e in discovery.load_all()["entries"]}
    for key in EIGHTH_KEYS:
        assert key in fq.QUESTIONS and fq.PUBLIC[key]
        assert set(fq.PUBLIC[key]) <= ids, key


def _season_stats(league):
    import random
    rng = random.Random(5)
    for (t, s), r in league.tables["season_stat"].items():
        r["payload"]["statistics"].update({
            "turnovers": rng.randint(8, 25), "turnoversOpponent": rng.randint(8, 25), "thirdDowns": 160,
            "thirdDownConversions": rng.randint(50, 80), "thirdDownsOpponent": 160, "thirdDownConversionsOpponent": rng.randint(50, 80),
            "rushingYardsOpponent": rng.randint(1200, 2400), "rushingAttemptsOpponent": 450, "netPassingYardsOpponent": rng.randint(2200, 3600),
            "passAttemptsOpponent": 420, "sacksOpponent": rng.randint(10, 40), "passAttempts": 420, "rushingYards": rng.randint(1200, 2400),
            "rushingAttempts": 450, "netPassingYards": rng.randint(2200, 3600), "possessionTime": rng.randint(1700, 1900) * 12})
        league.tables["derived_metric"][(t, s)]["payload"]["advanced"]["offense"]["fieldPosition"] = {"averageStart": rng.uniform(68, 75)}
        league.tables["derived_metric"][(t, s)]["payload"]["advanced"]["defense"]["fieldPosition"] = {"averageStart": rng.uniform(68, 75)}


def test_new_questions_answer_from_statistics_and_never_claim_tactical_observation(league):
    from cfa_knowledge.football_questions import STATISTICAL_ONLY, Analyst
    _season_stats(league)
    fake = SimpleNamespace(ctx=league, conference={f"t{i}": {s: ("C", "m") for s in range(2014, 2026)} for i in range(60)},
                           study=lambda key: None, ret_pop={})
    a = Analyst(fake)
    prog = {"seasons": [{"season": 2025, "research_rating": 4.0}],
            "recruiting_effectiveness": {"by_season": [{"season": 2024, "rating_minus_talent_expectation": -1.0, "rank": 70, "of": 120},
                                                       {"season": 2025, "rating_minus_talent_expectation": 5.0, "rank": 20, "of": 120}],
                                         "mean": 2.0},
            "roster": {"by_season": [{"season": 2025, "returning_ppa_share": 0.7, "returning_rank": 10, "of": 120,
                                      "portal_in": 9, "portal_out": 6, "portal_net": 3}]},
            "development": {"summary": {}}, "coaching": {"by_season": [{"season": 2025, "consecutive_observed_seasons": 4}]},
            "recruiting": {"by_season": [{"mean_grade_rank": r} for r in (40, 38, 20, 22)]},
            "conference_history": [(2023, "A"), (2024, "B")], "implications": [], "units": {}}
    sf = a.success_factors("t3", prog, set())
    assert any("Best national ranks" in t for t in sf["answer"])
    assert any("not filed" in u for u in sf["unknowns"])              # no study filed: attribution is unknown, not estimated
    tal = a.talent_outperformance("t3", prog, set())
    assert any("+5.0 points" in t for t in tal["answer"]) and any("not measurable" in u for u in tal["unknowns"])
    ms = a.multi_season_development("t3", prog, set())
    assert any("season-to-season steps" in t for t in ms["answer"])
    ex = a.exploitable_weaknesses("t3", prog, set())
    assert ex["answer"] and any("not a scouting report" in u for u in ex["unknowns"])
    su = a.sustainable_measures("t3", prog, set())
    assert all("national_year_to_year_r" in e for e in su["evidence"])
    fc = a.future_changes("t3", prog, set())
    joined = " ".join(fc["answer"])
    assert "4 consecutive observed seasons through 2025" in joined and "net +3" in joined and "improving" in joined
    assert "2024" in joined                                                  # the conference move is reported
    ui = a.unit_interaction("t3", prog, set())
    assert any("plays per game" in t for t in ui["answer"])
    assert "no verified tactical observations" in STATISTICAL_ONLY
