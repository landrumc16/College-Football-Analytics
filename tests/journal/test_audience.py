import io
import json
import urllib.error

from cfb_journal import audience


class Response(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


def opener_for(views):
    def opener(request, timeout):
        assert request.get_header("User-agent") == audience.AGENT and "@" not in audience.AGENT
        title = request.full_url.split("/user/")[1].split("/")[0]
        if title not in views:
            raise urllib.error.HTTPError(request.full_url, 404, "not found", {}, None)
        items = [{"timestamp": f"{m}0100", "views": v} for m, v in views[title].items()]
        return Response(json.dumps({"items": items}).encode())
    return opener


def test_every_2026_fbs_program_has_exactly_one_article_title():
    titles = json.loads(audience.TITLES.read_text())["titles"]
    members = json.loads((audience.ROOT / "research/v8/fbs-membership.json").read_text())["2026"]
    assert set(titles) == set(members) and len(set(titles.values())) == len(titles)


def test_ranking_orders_by_total_and_keeps_missing_programs_unknown(monkeypatch, tmp_path):
    (tmp_path / "t.json").write_text(json.dumps({"titles": {"A": "A football", "B": "B football", "C": "C football"}}))
    monkeypatch.setattr(audience, "TITLES", tmp_path / "t.json")
    months = {"202609": 50, "202610": 50, "202611": 50, "202603": 10}
    doc = audience.collect(opener_for({"A_football": months, "B_football": {k: v * 2 for k, v in months.items()}}), pause=0)
    ranked = audience.rank(doc)
    assert [(r["school"], r.get("rank")) for r in ranked] == [("B", 1), ("A", 2), ("C", None)]
    assert ranked[0]["total"] == 320 and ranked[0]["in_season"] == 300 and ranked[2]["total"] is None
    assert doc["programs"]["C"]["status"] == 404 and len(doc["programs"]["A"]["sha256"]) == 64


def test_history_collects_long_run_views_and_non_bot_edits(monkeypatch, tmp_path):
    (tmp_path / "t.json").write_text(json.dumps({"titles": {"A": "A football"}}))
    monkeypatch.setattr(audience, "TITLES", tmp_path / "t.json")
    seen = []

    def opener(request, timeout):
        assert request.get_header("User-agent") == audience.AGENT
        seen.append(request.full_url)
        if "/edits/" in request.full_url:
            n = 2 if "/anonymous/" in request.full_url else 3
            return Response(json.dumps({"items": [{"results": [{"timestamp": "2017-05-01T00:00:00.000Z", "edits": n}]}]}).encode())
        return Response(json.dumps({"items": [{"timestamp": "2015070100", "views": 9}]}).encode())

    doc = audience.history(opener, pause=0)
    row = doc["programs"]["A"]
    assert row["views"]["months"] == {"201507": 9} and row["edits"]["months"] == {"201705": 5}
    assert any("/2015070100/" in u for u in seen) and not any("/bot" in u for u in seen)


def _history(programs):
    out = {}
    for school, per_year in programs.items():
        months = {f"{y}06": v for y, v in per_year.items()}
        out[school] = {"views": {"months": months}, "edits": {"months": {f"{y}06": 10 for y in per_year}}}
    return {"programs": out}


def test_durability_separates_standing_rising_event_driven_and_fading():
    years = [str(y) for y in range(2016, 2027)]
    programs = {f"P{i}": {y: 1000 - i for y in years} for i in range(60)}          # a stable field
    programs["Standing"] = {y: 5000 for y in years}
    programs["Rising"] = {y: (1 if int(y) < 2024 else 4000) for y in years}
    programs["Fading"] = {y: (3000 if int(y) < 2024 else 1) for y in years}
    programs["Spike"] = {y: (900 if y != "2020" else 90000) for y in years}
    members = {s: "X" for s in programs}
    result = audience.durability(_history(programs), members)["programs"]
    assert result["Standing"]["class"] == "standing" and result["Standing"]["median_rank_2016_2025"] == 1
    assert result["Rising"]["class"] == "rising" and result["Fading"]["class"] == "fading"
    assert result["Spike"]["best_year"] == "2020" and result["Spike"]["best_year_share"] >= 0.25
    assert result["Spike"]["class"] == "event_driven"
    assert result["P0"]["median_annual_edits"] == 10 and result["Standing"]["conference_programs"] == len(programs)


def test_durability_leaves_short_histories_unknown():
    result = audience.durability(_history({"New": {"2025": 10, "2026": 10}}), {"New": "X"})["programs"]
    assert result["New"]["status"] == "insufficient history"


def test_rate_limited_requests_are_retried_then_reported(monkeypatch):
    monkeypatch.setattr(audience.time, "sleep", lambda s: None)
    calls = []

    def opener(request, timeout):
        calls.append(1)
        if len(calls) < 3:
            raise urllib.error.HTTPError(request.full_url, 429, "slow down", {}, None)
        return Response(b"ok")

    assert audience._get("https://x", opener) == (200, b"ok") and len(calls) == 3

    def gone(request, timeout):
        raise urllib.error.HTTPError(request.full_url, 404, "missing", {}, None)

    assert audience._get("https://x", gone) == (404, None)


def test_clickstream_counts_search_arrivals_and_next_articles():
    rows = ["other-search\tTexas_Tech_Red_Raiders_football\texternal\t600\n",
            "other-empty\tTexas_Tech_Red_Raiders_football\texternal\t300\n",
            "Big_12_Conference\tTexas_Tech_Red_Raiders_football\tlink\t100\n",
            "Texas_Tech_Red_Raiders_football\tMasked_Rider\tlink\t40\n",
            "Texas_Tech_Red_Raiders_football\tJones_AT&T_Stadium\tlink\t55\n",
            "malformed line\n"]
    out = audience.clickstream_counts(rows, {"Texas Tech": "Texas Tech Red Raiders football", "Utah": "Utah Utes football"})
    tt = out["Texas Tech"]
    assert tt["arrivals_total"] == 1000 and tt["search_share"] == 0.6
    assert list(tt["next"]) == ["Jones_AT&T_Stadium", "Masked_Rider"] and tt["from"] == {"Big_12_Conference": 100}
    assert out["Utah"]["arrivals_total"] == 0 and out["Utah"]["search_share"] is None
