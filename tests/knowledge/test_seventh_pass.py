"""Seventh pass: principle studies, returning-production reconciliation, the discovery cycle and football answers."""
import json
import random
from types import SimpleNamespace

import pytest

from cfa_knowledge import discovery, reconciliation, seventh_studies as ss
from cfa_knowledge import public_knowledge as pk


# ------------------------------------------------------------------ principle studies on a synthetic league
def _record(payload):
    return {"record_id": "urn:cfa:x:" + str(id(payload)), "version": 1, "payload": payload}


def _league(seed=7, teams=60, seasons=range(2014, 2026)):
    rng = random.Random(seed)
    derived, stats, margins, recruiting, ratings = {}, {}, {}, {}, {}
    for s in seasons:
        ratings[s] = {}
        for i in range(teams):
            t = f"t{i}"
            o_sr, d_sr = rng.gauss(0.42, 0.03), rng.gauss(0.42, 0.03)
            o_ex, d_ex = rng.gauss(1.25, 0.08), rng.gauss(1.25, 0.08)
            o_ppo, d_ppo = rng.gauss(4.0, 0.4), rng.gauss(4.0, 0.4)
            havoc = rng.gauss(0.16, 0.02)
            margin = 300 * (o_sr - d_sr) + 10 * (o_ex - d_ex) + 4 * (o_ppo - d_ppo) + rng.gauss(0, 3)
            o_plays, d_plays = rng.randint(780, 1000), rng.randint(780, 1000)
            derived[(t, s)] = _record({"advanced": {
                "offense": {"successRate": o_sr, "explosiveness": o_ex, "pointsPerOpportunity": o_ppo, "plays": o_plays},
                "defense": {"successRate": d_sr, "explosiveness": d_ex, "pointsPerOpportunity": d_ppo, "plays": d_plays + o_plays // 4,
                            "havoc": {"total": havoc}, "ppa": 0.4 - 2 * havoc + rng.gauss(0, 0.02)}}})
            stats[(t, s)] = _record({"statistics": {"games": 12, "totalYardsOpponent": 5.5 * (d_plays + o_plays // 4)}})
            margins[(t, s)] = [margin + rng.gauss(0, 1) for _ in range(12)]
            ratings[s][t] = margin
            blue = 0.8 if i < 4 else 0.1
            recruiting[(t, s)] = _record({"recruiting": {"blue_chip_share": blue, "star_rated": 20}})
    ctx = SimpleNamespace(tables={"derived_metric": derived, "season_stat": stats, "recruiting_class_snapshot": recruiting},
                          raw_margin=margins, ratings=ratings)
    return ctx


@pytest.fixture()
def league(monkeypatch):
    ctx = _league()
    monkeypatch.setattr(ss, "context", lambda catalog: ctx)
    monkeypatch.setattr(ss, "_inputs", lambda catalog, ctx, used: SimpleNamespace(summary=lambda: {"records": len(used)}))
    return ctx


def test_efficiency_outweighs_explosiveness_when_the_record_says_so(league):
    r = ss.efficiency_vs_explosiveness(None)
    res = r["result"]
    assert res["points_per_sd_success_rate"] > res["points_per_sd_explosiveness"] > 0
    assert r["supported"] and res["interval_95"][0] > 0
    assert r["principle"]["entry"] == "pk/success-rate"


def test_havoc_and_finishing_studies_report_direction_and_persistence(league):
    hv = ss.havoc_vs_defensive_efficiency(None)
    assert hv["result"]["r"] < 0 and hv["supported"]
    assert "havoc_year_to_year_r" in hv["result"]
    fd = ss.finishing_drives(None)
    assert fd["result"]["points_per_1pt_per_opportunity"] > 0 and fd["result"]["r2_added"] > 0


def test_blue_chip_rule_keeps_champions_that_contradict_it(league, monkeypatch):
    games = []
    for s in range(2017, 2026):  # t0 (80% blue-chip) wins every year except 2025, when t30 (10%) wins
        winner = "t30" if s == 2025 else "t0"
        games.append({"payload": {"season": s, "season_type": "postseason", "completed": True, "home_division": "FBS",
                                  "away_division": "FBS", "home_score": 30, "away_score": 20, "start_date": f"{s + 1}-01-10",
                                  "home_id": winner, "away_id": "t1", "home": winner.upper(), "away": "T1"}})
    catalog = SimpleNamespace(current=lambda kinds: games if kinds == ["game"] else [])
    r = ss.blue_chip_ratio_threshold(catalog)
    assert not r["supported"]
    assert r["contradictions"] == [{"champion": "T30", "season": 2025, "ratio": 0.1}]
    assert r["result"]["champions_meeting_50pct"] == len(r["result"]["champions"]) - 1


# ------------------------------------------------------------------ returning-production reconciliation
def test_reconciliation_classifies_every_out_of_range_share(tmp_path):
    data = {"A": {"percentPPA": 1.05, "totalPPA": 105}, "B": {"percentPPA": 3.2, "totalPPA": 32},
            "C": {"percentPPA": -0.4, "totalPPA": -4}, "D": {"percentPPA": 0.6, "totalPPA": 60, "percentPassingPPA": 1.4}}
    (tmp_path / "returning-2019.json").write_text(json.dumps({"season": 2019, "data": data}))
    base = reconciliation.returning_anomalies(tmp_path)
    assert base["team_seasons"] == 4 and base["component_shares_out_of_range"] == 1
    causes = {r["team"]: r["cause"] for r in base["out_of_range"]}
    assert causes == {"A": "departed_negative", "B": "small_prior_total", "C": "negative_returning"}
    assert {r["team"]: r["implied_prior_total"] for r in base["out_of_range"]}["B"] == 10.0
    report = reconciliation.reconcile(None, tmp_path)
    assert report["out_of_range_filed"] == 3 and sum(report["by_cause"].values()) == 3


# ------------------------------------------------------------------ discovery cycle
def _batch(**entry):
    e = {"slug": "tempo", "domain": "analytics", "title": "Tempo and play volume",
         "knowledge": "Faster offenses run more plays per game, which also adds plays for their own defense.",
         "status": "partially_supported", "sources": ["s1"], **entry}
    return {"batch": "2026-12-test", "accessed": "2026-12-09",
            "sources": [{"id": "s1", "title": "Reference", "publisher": "Example", "url": "https://example.org/a", "restriction": "WIKI"}],
            "entries": [e]}


def test_discovery_batches_are_validated_before_merging():
    assert discovery.check_batch(_batch()) == []
    bad = _batch(player_evaluation=True, status="disputed", knowledge='"' + "x" * 70 + '"')
    bad["sources"][0]["url"] = "http://www.gutenberg.org/a"
    problems = " | ".join(discovery.check_batch(bad))
    for expected in ("https", "not used", "player evaluations", "contradiction", "long quotation"):
        assert expected in problems
    base = {"sources": [], "entries": [{"title": "Tempo and play volume"}]}
    assert any("duplicates" in p for p in discovery.check_batch(_batch(), base))


def test_merge_files_batches_in_the_ledger_shape_and_rejects_invalid_ones():
    base = pk.load()
    merged = discovery.merge(base, [_batch()])
    new = merged["entries"][-1]
    assert new["id"] == "pk/2026-12-test/tempo" and new["batch"] == "2026-12-test"
    assert merged["sources"][-1]["restrictions"] == discovery.RESTRICTIONS["WIKI"]
    assert len(merged["entries"]) == len(base["entries"]) + 1
    with pytest.raises(ValueError):
        discovery.merge(base, [_batch(status="maybe")])


def test_cycle_connects_entries_and_builds_the_next_agenda_without_fetching():
    report = discovery.cycle()
    assert report["connections"] > 0 and report["agenda"] == len(report["items"]) > 0
    assert {"corroborate", "principle"} <= set(report["agenda_by_origin"])
    assert all(i["manual"] and i["automated"] for i in report["items"])
    assert "reading public pages" in report["manual"]
    runs = {r["id"]: r for r in report["runs"]}
    blocked = [r for r in runs.values() if r["outcome"] == "blocked"]
    assert all(r.get("pages_read", 0) == 0 for r in blocked)  # an unsuccessful run never carries invented content


def test_connect_matches_programs_on_word_boundaries():
    data = {"entries": [{"id": "pk/x", "title": "Texas Tech offense", "knowledge": "Texas Tech ran the Air Raid; Texas did not."}]}
    orgs = [{"name": "Texas Tech", "id": "tt", "entity_kind": "program"}, {"name": "Texas", "id": "tx", "entity_kind": "program"},
            {"name": "Tech", "id": "no", "entity_kind": "program"}]
    links = discovery.connect(data, {"entries": [{"id": "c/air-raid", "title": "Air Raid"}]}, orgs)
    assert links == [{"entry": "pk/x", "concepts": ["c/air-raid"], "programs": ["no", "tt", "tx"]}]


# ------------------------------------------------------------------ football answers from several departments
def test_answers_combine_program_data_with_filed_national_studies(league):
    from cfa_knowledge.football_questions import Analyst
    verdicts = {}
    for study in (ss.efficiency_vs_explosiveness, ss.havoc_vs_defensive_efficiency, ss.tempo_defense_interaction,
                  ss.finishing_drives):
        r = study(None)
        verdicts[r["key"]] = {"record_id": "urn:cfa:finding:" + r["key"], "version": 1, "kind": "finding", "payload": r}
    fake = SimpleNamespace(ctx=league, conference={f"t{i}": {s: ("C", "m") for s in range(2014, 2026)} for i in range(60)},
                           study=lambda key: verdicts.get(key), ret_pop={})
    ledger = {"entries": [{"id": "pk/success-rate", "title": "Success rate", "status": "established", "knowledge": "k"}]}
    a = Analyst(fake, ledger)
    used = set()
    out = a.offense_defense("t3", {}, used)
    text = " ".join(out["answer"])
    assert "points of average margin" in text and "stronger unit" in text and "havoc rate" in text
    assert {f["study"] for f in out["national_findings"]} == {"efficiency-vs-explosiveness", "havoc-vs-defensive-efficiency",
                                                              "tempo-defense-interaction"}
    assert "urn:cfa:finding:efficiency-vs-explosiveness@1" in used
    assert any("not in the catalog" in u for u in out["unknowns"])  # scheme stays unknown, never inferred
    fin = a.finishing("t3", {"units": {}}, set())
    assert any("points per scoring opportunity" in t for t in fin["answer"]) and fin["national_findings"]
    assert [p["id"] for p in a.public("offense-defense")] == ["pk/success-rate"]


def test_a_missing_study_is_reported_unknown_not_estimated(league):
    from cfa_knowledge.football_questions import Analyst
    fake = SimpleNamespace(ctx=league, conference={f"t{i}": {2025: ("C", "m")} for i in range(60)}, study=lambda key: None, ret_pop={})
    out = Analyst(fake).offense_defense("t3", {}, set())
    assert out["national_findings"] == []
    assert any("has not been filed" in u for u in out["unknowns"])
    assert not any("points of average margin" in t for t in out["answer"])


def test_tied_values_share_a_rank():
    from cfa_knowledge.football_questions import _rank
    pop = {"a": 0.233, "b": 0.233, "c": 0.2}
    assert _rank(pop, "a") == _rank(pop, "b") == (1, 3) and _rank(pop, "c") == (3, 3)
    assert _rank(pop, "c", higher=False) == (1, 3) and _rank(pop, "z") == (None, 3)
