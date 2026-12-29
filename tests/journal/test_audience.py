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
