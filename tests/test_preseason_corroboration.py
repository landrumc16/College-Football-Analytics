"""CFBD's week-1 polls corroborate the two-source 2026 preseason archive (owner option C, 2026-12-29)."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT))
from cfb_analytics import poll_refresh  # noqa: E402
import scripts.reconcile_v5_historical_sources as rec  # noqa: E402

ARCHIVE = ROOT / "research/archive/polls/poll-2026-preseason.json"


def response(change=None):
    archive = json.loads(ARCHIVE.read_text())
    polls = []
    for label, name in (("AP", "AP Top 25"), ("Coaches", "Coaches Poll")):
        ranks = [{"rank": r["rank"], "school": r["team"]} for r in archive["polls"][label]["rows"]]
        if change == label:
            ranks[0]["school"], ranks[1]["school"] = ranks[1]["school"], ranks[0]["school"]
        polls.append({"poll": name, "ranks": ranks})
    later = {"season": 2026, "seasonType": "regular", "week": 2, "polls": []}
    return [{"season": 2026, "seasonType": "regular", "week": 1, "polls": polls}, later]


def test_agreeing_week_one_polls_are_recorded_once_without_touching_the_archive(tmp_path, monkeypatch):
    monkeypatch.chdir(ROOT)
    before = ARCHIVE.read_bytes()
    out = tmp_path / "cfbd.json"
    record = poll_refresh.capture_preseason(response(), out_path=out)
    assert record["publisher"] == "CollegeFootballData" and record["week"] == 1
    assert all(p["agrees_with_archive"] and not p["differences"] for p in record["polls"].values())
    assert ARCHIVE.read_bytes() == before
    assert poll_refresh.capture_preseason(response("AP"), out_path=out) is None      # written once
    assert json.loads(out.read_text())["polls"]["AP"]["agrees_with_archive"] is True


def test_a_differing_poll_is_recorded_as_differing(tmp_path, monkeypatch):
    monkeypatch.chdir(ROOT)
    record = poll_refresh.capture_preseason(response("Coaches"), out_path=tmp_path / "c.json")
    assert record["polls"]["AP"]["agrees_with_archive"] is True
    assert record["polls"]["Coaches"]["agrees_with_archive"] is False and len(record["polls"]["Coaches"]["differences"]) == 2


def test_no_complete_week_one_records_nothing(tmp_path, monkeypatch):
    monkeypatch.chdir(ROOT)
    out = tmp_path / "n.json"
    assert poll_refresh.capture_preseason(response()[1:], out_path=out) is None and not out.exists()


def test_report_cards_cite_cfbd_only_for_an_agreeing_poll(tmp_path, monkeypatch):
    monkeypatch.chdir(ROOT)
    out = tmp_path / "cfbd.json"
    poll_refresh.capture_preseason(response("Coaches"), out_path=out)
    monkeypatch.setattr(rec, "PRESEASON_2026_CFBD", out)
    eligible = {t["team"] for t in json.loads((ROOT / "data/season-2026-report.json").read_text())["rankings"]}
    eligible |= {rec.canonical(r["team"]) for p in json.loads(ARCHIVE.read_text())["polls"].values() for r in p["rows"]}
    _, _, meta, _ = rec.current_season_polls(eligible)
    assert meta["preseason"]["AP"]["sources"][-1] == poll_refresh.RANKINGS_URL
    assert poll_refresh.RANKINGS_URL not in meta["preseason"]["Coaches"]["sources"]
    assert len(meta["preseason"]["Coaches"]["sources"]) == 2
