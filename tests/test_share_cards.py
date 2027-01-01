"""Share cards state only published figures, with dates, branding and the permanent page address."""
import json
import shutil
from pathlib import Path

import pytest

from cfb_analytics import school_pages as sp
from cfb_analytics import share_cards as sc

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    d = tmp_path_factory.mktemp("site")
    shutil.copy(ROOT / "data/season-2026-report.json", d / "season-report.json")
    for name in ("postseason-2026.json", "v5-program-report-cards.json", "v6-program-context.json"):
        shutil.copy(ROOT / "web/public" / name, d / name)
    return d


def test_school_card_states_published_figures_dates_and_address(site, tmp_path):
    result = sc.write_html(site, tmp_path / "cards", schools=["Texas Tech"])
    html = (tmp_path / "cards" / "texas-tech.html").read_text()
    report = json.loads((site / "season-report.json").read_text())
    rank = next(r for r in report["rankings"] if r["team"] == "Texas Tech")
    assert f"No. {rank['rank']}" in html and sp._record(rank["wins"], rank["losses"]) in html
    assert "College Football <span>Analytics</span>" in html
    assert "collegefbanalytics.com/schools/texas-tech.html" in html
    assert "Results " in html and "statistics " in html
    assert "<script" not in html and "http" not in html.split("<body>")[1]      # self-contained: nothing to fetch
    assert result["cards"] >= 1


def test_matchup_cards_only_for_upcoming_games_with_a_published_forecast(site, tmp_path):
    inp = sp.load_inputs(site)
    games = sc.upcoming_matchups(inp)
    assert all(not g.get("completed") and g.get("prediction") for g in games)
    for g in games:
        html = sc.matchup_card(g, inp)
        p = g["prediction"]["home_win_probability"]
        assert sp._pct(p) in html and sp._pct(1 - p) in html
        assert "a probability, not a guarantee" in html


def test_no_cards_without_a_report(tmp_path):
    with pytest.raises(SystemExit):
        sc.write_html(tmp_path, tmp_path / "cards")
