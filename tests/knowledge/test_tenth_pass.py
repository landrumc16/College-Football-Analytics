"""Tenth pass: deep concept profiles, coaching-tenure counting, and the information cutoff of the challenger experiment."""
from __future__ import annotations

import copy
from types import SimpleNamespace

from cfa_knowledge import expertise, tenth_studies as ts


def test_deep_profiles_cover_nine_aspects_and_link_opposing_systems():
    data = expertise.load()
    profiled = [(d, e) for d, e in expertise.entries(data) if "profile" in e]
    assert len(profiled) >= 30
    assert {d for d, _ in profiled} >= {"offense", "defense", "special_teams", "coaching", "recruiting"}
    ids = {e["id"] for _, e in expertise.entries(data)}
    for _, e in profiled:
        assert set(e["profile"]) == set(expertise.PROFILE_FIELDS)
        assert e["profile"]["versus"] and all(v["entry"] in ids and v["dynamic"] for v in e["profile"]["versus"])
    # A statistics paragraph never claims a statistic identifies a scheme.
    for _, e in profiled:
        text = e["profile"]["statistics"].lower()
        assert "identif" not in text or any(w in text for w in ("not", "n't", "neither", "no ", "cannot", "only"))


def test_profile_validation_rejects_missing_aspects_and_unknown_opponents():
    data = copy.deepcopy(expertise.load())
    entry = next(e for _, e in expertise.entries(data) if "profile" in e)
    del entry["profile"]["predictive"]
    entry["profile"]["versus"].append({"entry": "def/no-such-entry", "dynamic": "x"})
    problems = expertise.validate(data)
    assert any("profile missing predictive" in p for p in problems)
    assert any("profile versus unknown def/no-such-entry" in p for p in problems)


def _coach(same, unambiguous=True):
    return {"payload": {"coaching": {"unambiguous_dominant_coach": unambiguous, "same_dominant_coach_as_prior_season": same}}}


def test_tenure_counts_consecutive_seasons_and_refuses_unknown_chains():
    coach = {("a", 2020): _coach(False), ("a", 2021): _coach(True), ("a", 2022): _coach(True),
             ("a", 2023): _coach(True), ("a", 2024): _coach(True),
             ("b", 2022): _coach(True), ("b", 2023): _coach(True),            # chain starts before the archive
             ("c", 2023): _coach(None)}
    assert [ts._tenure(coach, "a", s) for s in range(2020, 2025)] == [1, 2, 3, 4, 4]
    assert ts._tenure(coach, "b", 2023) is None                            # at least 3, unknown beyond
    assert ts._tenure(coach, "c", 2023) is None and ts._tenure(coach, "z", 2023) is None


def test_challenger_features_use_only_information_before_kickoff():
    reads = []

    class Ctx(SimpleNamespace):
        def rating(self, t, s):
            reads.append(s)
            return 10.0

        def talent(self, t, s):
            return 85.0, [{"id": "rec"}]

    ctx = Ctx(tables={"development_measure": {("t", 2024): {"payload": {"returning_production": {"percentPPA": 0.6}}}}})
    used = []
    f = ts._features(ctx, "t", 2024, used)
    assert f == {"prior": 10.0, "talent": 85.0, "returning": 0.6} and reads == [2023]
    assert set(ts.MODELS["baseline: prior rating"]) < set(ts.MODELS["challenger B: + talent + returning production"])
    assert "promot" in ts.CHALLENGER_LIMIT.lower()


def test_evidence_classes_keep_facts_statements_indicators_observations_and_interpretations_apart():
    from cfa_knowledge import coaching_intelligence as ci
    assert set(ci.CLASSES) == {"established_fact", "coaching_statement", "statistical_indicator", "tactical_observation",
                               "interpretation"}
    # A scheme may not be inferred from statistics alone.
    assert any("inferred from statistical indicators" in p for p in ci.check_claim(
        {"class": "statistical_indicator", "statement": "They run a quarters coverage defense, given the low explosive rate."}))
    assert ci.check_claim({"class": "statistical_indicator", "statement": "Defense: explosive-play rate ranked 13 of 136."}) == []
    # Tactical observations need authorized footage and a reviewer; statements need an attributable source.
    assert ci.check_claim({"class": "tactical_observation", "statement": "Single-high safety on 70% of first downs."})
    assert ci.check_claim({"class": "coaching_statement", "statement": "The coordinator said tempo would increase.",
                           "source_url": "https://example.edu/transcript", "date": "2026-07-15", "speaker_role": "Offensive coordinator",
                           "setting": "media day"}) == []
    assert any("person-level" in p for p in ci.check_claim({"class": "interpretation", "statement": "The quarterback is overrated.",
                                                            "study": "x"}))
    program = {"team": "Example", "season": 2026, "conference": "Big 12", "conference_history": [[2022, "MWC"], [2023, "Big 12"]],
               "summary": {"wins": 70, "losses": 60, "seasons_2014_2025": 12, "ap_final_appearances": 2},
               "coaching": {"by_season": [{"season": 2025, "unambiguous": True, "same_dominant_coach_as_prior": False},
                                          {"season": 2026, "unambiguous": True, "same_dominant_coach_as_prior": True}]},
               "strengths": [{"measure": "Defense: Explosive-play rate", "rank": 13, "of": 136, "season": 2025}], "weaknesses": [],
               "hypotheses": [{"statement": "Early results carry information.", "test": "registered"}], "findings": []}
    study = {"by_tenure": {"2": {"mean_residual_points": 0.9, "interval_95": [-0.3, 2.1]}}}
    d = ci.dossier(program, study)
    assert d["current_tenure"] == 2
    c = d["classes"]
    assert c["tactical_observation"]["items"] == [] and "None held" in c["tactical_observation"]["status"]
    assert c["coaching_statement"]["items"] == []
    assert any("Moved to the Big 12 in 2023" in f["statement"] for f in c["established_fact"]["items"])
    assert c["statistical_indicator"]["items"][0]["statement"].startswith("Defense: Explosive-play rate: ranked 13 of 136")
    assert any(i.get("study") == "coaching-tenure-dose" and "not a judgment" in i["statement"] for i in c["interpretation"]["items"])


def test_stage2_package_is_backed_by_tested_code_and_not_activated(monkeypatch):
    from pathlib import Path
    from cfa_knowledge import stage2
    monkeypatch.delenv("RECORDS_ROOM_STAGE", raising=False)
    r = stage2.readiness()
    assert set(r["capabilities"]) == {"intake", "filing", "independent_publication", "source_validation", "automated_recovery",
                                      "research_execution", "knowledge_discovery", "data_correction", "monitoring", "accountability",
                                      "parallel_cycle", "contributor_intake"}
    assert r["ready"] and r["stage_now"] == "dormant" and not r["stage2_flags"]["publishes_site"]
    assert r["activation"] and r["rollback"] and r["acceptance"] and "not activated" in r["status"]
    root = Path(__file__).resolve().parents[2]
    for wf in (root / ".github/workflows").glob("*.yml"):
        text = wf.read_text()
        assert "RECORDS_ROOM_STAGE: parallel" not in text and "RECORDS_ROOM_STAGE=parallel" not in text


def test_study_function_names_match_their_filed_keys():
    """publish.build_expertise finds filed studies by function name, so each name must equal its study key."""
    import inspect
    import re
    from cfa_knowledge import ninth_studies
    for f in ninth_studies.STUDIES + ts.STUDIES:
        key = re.search(r'_base\(\s*"([a-z0-9-]+)"', inspect.getsource(f)).group(1)
        assert key == f.__name__.replace("_", "-"), f.__name__
