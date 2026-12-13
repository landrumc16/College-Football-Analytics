"""Dual projection engine: weights, shared opponent fit, clipping, recency response and record distributions."""
import itertools
import math

from cfb_analytics import dual_projection as dp


def row(gid, date, team, opp, pf, pa, site, fbs=True, opp_fbs=True):
    return {"game_id": str(gid), "date": date, "team": team, "opp": opp, "pf": pf, "pa": pa, "site": site,
            "team_fbs": fbs, "opp_fbs": opp_fbs}


def game(gid, date, home, away, hp, ap, neutral=False):
    return [row(gid, date, home, away, hp, ap, "neutral" if neutral else "home"),
            row(gid, date, away, home, ap, hp, "neutral" if neutral else "away")]


def test_weights_are_stair_steps_with_mean_one():
    for kind in (None, "linear", 0.8):
        w = dp.weights(5, kind)
        assert abs(sum(w) - 5) < 1e-12
    lin = dp.weights(4, "linear")
    assert lin == sorted(lin) and lin[-1] > lin[0]           # newest (last) highest
    assert [round(x, 6) for x in lin] == [0.4, 0.8, 1.2, 1.6]
    assert dp.weights(3, None) == [1.0, 1.0, 1.0] and dp.weights(0, "linear") == []


def league(off, dfn, sched, mean=27.0, home=1.5):
    rows = []
    for gid, (date, h, a) in enumerate(sched, 1):
        rows += game(gid, date, h, a, mean + off[h] + dfn[a] + home, mean + off[a] + dfn[h] - home)
    return rows


def test_stage1_recovers_offense_defense_and_home_field():
    teams = list("ABCDEF")
    off = dict(zip(teams, [8, 4, 0, 0, -4, -8]))
    dfn = dict(zip(teams, [-6, 0, 3, -3, 0, 6]))
    sched = [(f"2025-09-{i % 28 + 1:02d}", h, a) for i, (h, a) in enumerate(list(itertools.permutations(teams, 2)) * 2)]
    fit = dp.stage1(league(off, dfn, sched), {t: (0.0, 0.0) for t in teams}, iterations=300)
    assert abs(fit["home"] - 1.5) < 0.05 and abs(fit["mean"] - 27) < 0.3
    for t in teams:   # shrinkage toward 0 priors is small with 20 games each
        assert abs(fit["off"][t] - off[t]) < 1.0 and abs(fit["def"][t] - dfn[t]) < 1.0


def test_clip_limits_a_single_blowout():
    rows = game(1, "2025-09-01", "A", "B", 98, 0) + game(2, "2025-09-08", "A", "C", 28, 27)
    fit = {"mean": 27.0, "home": 0.0, "off": {"B": 0.0, "C": 0.0}, "def": {"B": 0.0, "C": 0.0}, "prior": {"A": (0, 0)}}
    values = dp.game_values(rows, fit)
    assert max(v[2] for v in values["A"]) == dp.CLIP


def test_momentum_reacts_to_recent_change_and_standard_does_not_favor_order():
    # Team A: four poor games then four strong ones (adjusted offense -10 then +10); average opponent.
    values = {"A": [(f"2025-09-{i + 1:02d}", str(i), (-10 if i < 4 else 10), 0.0) for i in range(8)]}
    fit = {"prior": {"A": (0.0, 0.0)}, "off": {}, "def": {}}
    std = dp.model_ratings(values, fit, None)["A"][0]
    mom = dp.model_ratings(values, fit, "linear")["A"][0]
    assert abs(std) < 1e-9 and mom > 3     # equal weights cancel; stair-step tilts toward the recent form
    reversed_values = {"A": [(d, g, -o, 0.0) for d, g, o, _ in values["A"]]}
    assert dp.model_ratings(reversed_values, fit, "linear")["A"][0] < -3


def test_opponent_strength_enters_once():
    # A scores exactly what an average offense would against each opponent: adjusted value 0 regardless of schedule.
    fit = {"mean": 27.0, "home": 0.0, "off": {"S": 0.0, "W": 0.0}, "def": {"S": -10.0, "W": 10.0}, "prior": {"A": (0.0, 0.0)}}
    rows = game(1, "2025-09-01", "A", "S", 17, 27, neutral=True) + game(2, "2025-09-08", "A", "W", 37, 27, neutral=True)
    values = dp.game_values(rows, fit)
    assert [v[2] for v in values["A"]] == [0.0, 0.0]
    assert dp.model_ratings(values, fit, None)["A"] == (0.0, 0.0)


def test_projection_symmetry_and_probability():
    fit = {"mean": 27.0, "home": 1.5}
    ratings = {"A": (5.0, -2.0), "B": (5.0, -2.0), dp.FCS: (-10.0, 10.0)}
    hp, ap, m = dp.project("A", "B", True, ratings, fit)
    assert hp == ap and m == 0
    hp, ap, m = dp.project("A", "B", False, ratings, fit)
    assert abs(m - 3.0) < 1e-12 and abs(dp.probability(0, 12) - 0.5) < 1e-12
    assert dp.project("A", "Some FCS", False, ratings, fit)[2] > 20


def test_win_distribution_is_exact():
    dist = dp.win_distribution([0.5, 0.5])
    assert [round(x, 12) for x in dist] == [0.25, 0.5, 0.25]
    ps = [0.9, 0.3, 0.65, 0.5]
    d = dp.win_distribution(ps)
    assert abs(sum(d) - 1) < 1e-12 and abs(sum(k * q for k, q in enumerate(d)) - sum(ps)) < 1e-12


def test_fit_scale_recovers_known_scale():
    import random
    rng = random.Random(4)
    ms = [rng.uniform(-30, 30) for _ in range(3000)]
    ys = [int(rng.random() < 1 / (1 + math.exp(-m / 9))) for m in ms]
    assert abs(dp.fit_scale(ms, ys) - 9) < 1.2


def test_priors_regress_and_cover_new_teams():
    priors = dp.next_priors({"A": (10.0, -5.0), dp.FCS: (-10.0, 10.0)})
    assert priors == {"A": (6.0, -3.0)}
    fit = dp.stage1([], {"A": (6.0, -3.0), "New": dp.NEW_TEAM})
    assert dp.model_ratings({}, fit, "linear")["New"] == dp.NEW_TEAM     # no games: the prior


def test_published_projections_are_internally_consistent():
    import json
    from pathlib import Path
    data = json.loads(Path("web/public/dual-projections.json").read_text())
    assert len(data["teams"]) >= 130
    # Every unplayed FBS game in the season snapshot is projected, so the list is empty once the regular season is over.
    snapshot = json.loads(Path("data/cfbd-2026-games.json").read_text())
    fbs = set(json.loads(Path("research/v8/fbs-membership.json").read_text())[str(snapshot["season"])])
    pending = {g["game_id"] for g in snapshot["games"] if not g["completed"] and (g["home"] in fbs or g["away"] in fbs)}
    assert {g["game_id"] for g in data["games"]} == pending
    for g in data["games"]:
        for k in ("standard", "momentum"):
            m = g[k]
            assert abs(m["home_points"] - m["away_points"] - m["home_margin"]) < 0.11
            assert 0 < m["home_win_probability"] < 1 and (m["home_margin"] > 0) == (m["home_win_probability"] > 0.5)
    for name, t in data["teams"].items():
        mine = [g for g in data["games"] if name in (g["home"], g["away"])]
        assert t["remaining"] == len(mine)
        for k in ("standard", "momentum"):
            ps = [g[k]["home_win_probability"] if g["home"] == name else 1 - g[k]["home_win_probability"] for g in mine]
            assert abs(t[k]["expected_wins"] - (t["wins"] + sum(ps))) < 0.02            # records follow the model's own games
            assert abs(sum(t[k]["win_distribution"]) - 1) < 1e-3
            assert len(t[k]["win_distribution"]) == len(mine) + 1


def test_cfp_inputs_map_every_report_team_to_a_model_team():
    """Regression: report names ("Miami (FL)") differ from CFBD names ("Miami"); none may be dropped from the simulation."""
    import json
    from pathlib import Path
    from cfb_analytics.dual_publish import report_names
    from cfb_analytics.v6_scenarios import scenario_input
    report = json.loads(Path("data/season-2026-report.json").read_text())
    base = scenario_input(report, json.loads(Path("data/cfbd-2026-games.json").read_text()))
    fbs = set(json.loads(Path("research/v8/fbs-membership.json").read_text())["2026"])
    to_model = {v: k for k, v in report_names(fbs).items()}
    assert {to_model.get(t, t) for t in base["teams"]} <= fbs
    assert to_model["Miami (FL)"] == "Miami" and to_model["Appalachian State"] == "App State"


def test_published_playoff_odds_are_complete_and_use_each_models_own_probabilities():
    import json
    from pathlib import Path
    data = json.loads(Path("web/public/dual-projections.json").read_text())
    conferences = len(json.loads(Path("data/season-2026-report.json").read_text())["conference_standings"])
    for k in ("standard", "momentum"):
        rows = [t[k] for t in data["teams"].values()]
        assert all(r["cfp_field"] is not None and r["conference_title"] is not None and r["national_title"] is not None for r in rows)
        assert abs(sum(r["cfp_field"] for r in rows) - 12) < 1e-6            # every simulated field has 12 teams
        assert abs(sum(r["national_title"] for r in rows) - 1) < 1e-6
        assert sum(r["conference_title"] for r in rows) <= conferences + 1e-6
    assert all(t["official"] is not None for t in data["teams"].values())    # official odds found for every team
    # The simulation's game probabilities (rating gap + home field, same scale) equal the published game probabilities,
    # so records, conference odds and CFP odds rest on the same assumptions within each model.
    home = data["home_field_points"]
    for g in data["games"]:
        if not (g["home_fbs"] and g["away_fbs"]):
            continue
        for k in ("standard", "momentum"):
            gap = data["teams"][g["home"]][k]["rating"] - data["teams"][g["away"]][k]["rating"] + (0 if g["neutral_site"] else home)
            assert abs(dp.probability(gap, data["scales"][k]) - g[k]["home_win_probability"]) < 0.002


def test_tiebreak_swaps_name_contenders_whose_order_flips():
    from cfb_analytics.dual_publish import tiebreak_swaps
    conf = {"A": "X", "B": "X", "C": "X", "D": "Y"}
    std = {"A": 11.8, "B": 12.7, "C": 5.0, "D": 12.0}
    mom = {"A": 13.2, "B": 13.0, "C": 5.5, "D": 14.0}
    swaps = tiebreak_swaps(conf, std, mom, {"A", "B", "C", "D"})
    assert swaps == {"A": [{"rival": "B", "standard_gap": -0.9, "momentum_gap": 0.2}],
                     "B": [{"rival": "A", "standard_gap": 0.9, "momentum_gap": -0.2}]}
    assert tiebreak_swaps(conf, std, mom, {"A", "C"}) == {}                  # non-contenders are not named


def test_cfp_simulation_is_paired_and_identical_ratings_give_identical_odds():
    """Common random numbers: the same seed and inputs reproduce exactly, so model differences are not simulation noise."""
    from cfb_analytics.cfp import simulate_cfp
    teams = {f"T{i}": {"conference": f"C{i % 4}", "rating": 20 - i, "wins": 9 - i % 5, "conference_wins": 6 - i % 4} for i in range(16)}
    games = [{"home": f"T{i}", "away": f"T{i + 4}", "neutral_site": False} for i in range(12)]
    a = simulate_cfp(teams, games, simulations=2000, seed=7, scale=22.0, home_edge=3.3, fcs_rating=-30)
    b = simulate_cfp(teams, games, simulations=2000, seed=7, scale=22.0, home_edge=3.3, fcs_rating=-30)
    assert a["teams"] == b["teams"]


def test_postseason_projections_use_the_same_projection_and_skip_unrated_or_completed_games():
    from cfb_analytics.dual_publish import postseason_projections
    fit = {"mean": 27.0, "home": 1.5}
    base = {"Miami": (8.0, -3.0), "Texas Tech": (4.0, -1.0), "Duke": (0.0, 0.0), dp.FCS: (-10.0, 10.0)}
    ratings = {"standard": base, "momentum": {**base, "Texas Tech": (6.0, -1.0)}}
    scales = {"standard": 12.0, "momentum": 11.0}
    post = {"games": [
        {"game_id": "cfp-1", "label": "CFP First Round (official) · No. 10 at No. 7", "start_date": None, "home": "Miami (FL)", "away": "Texas Tech",
         "neutral_site": False, "completed": False, "prediction": {"home_margin": 6.87, "home_win_probability": 0.7066, "predicted_winner": "Miami (FL)"}},
        {"game_id": "bowl-x", "label": "Bowl", "home": "Duke", "away": "Unrated U", "neutral_site": True, "completed": False},
        {"game_id": "done", "label": "Bowl", "home": "Duke", "away": "Miami (FL)", "neutral_site": True, "completed": True}]}
    out = postseason_projections(post, {"Miami (FL)": "Miami"}, ratings, fit, scales, ("standard", "momentum"))
    assert [g["game_id"] for g in out] == ["cfp-1"]                        # unrated and completed games are omitted
    g = out[0]
    assert g["home"] == "Miami (FL)" and g["away"] == "Texas Tech"           # published (report) names are kept
    for k in ("standard", "momentum"):
        hp, ap, m = dp.project("Miami", "Texas Tech", False, ratings[k], fit)
        assert g[k] == {"home_points": round(hp, 1), "away_points": round(ap, 1), "home_margin": round(m, 2),
                        "home_win_probability": round(dp.probability(m, scales[k]), 4)}
    assert g["momentum"]["home_win_probability"] < g["standard"]["home_win_probability"]
    assert g["official"] == {"home_win_probability": 0.7066, "home_margin": 6.87}
    assert postseason_projections(None, {}, ratings, fit, scales, ("standard",)) == []
