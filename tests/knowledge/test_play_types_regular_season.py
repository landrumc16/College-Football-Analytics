"""Owner decision D4 (2026-12-23): special-teams counts use regular-season games only and skip reserved weeks."""
import gzip
import json

from cfa_knowledge import play_types as pt


def _gz(path, rows):
    path.write_bytes(gzip.compress(json.dumps(rows).encode()))


def _punt(pid):
    return {"id": pid, "playType": "Punt", "offense": "Texas Tech", "defense": "Baylor", "playText": "punt for 40 yds"}


def test_only_regular_season_plays_are_counted_and_reserved_weeks_are_skipped(tmp_path):
    store, out = tmp_path / "store", tmp_path / "out"
    store.mkdir(); out.mkdir()
    for season in (2024, 2025):
        _gz(store / f"teams-fbs-year{season}.json.gz", [{"school": "Texas Tech"}, {"school": "Baylor"}])
        _gz(store / f"plays-seasonTyperegular-week3-year{season}.json.gz", [_punt(f"{season}-3")])
        _gz(store / f"plays-seasonTyperegular-week8-year{season}.json.gz", [_punt(f"{season}-8")])
        _gz(store / f"plays-seasonTypepostseason-week1-year{season}.json.gz", [_punt(f"{season}-bowl")])
    receipt = pt.extract(store, [2024, 2025], out)
    d24 = json.loads((out / "special_teams_plays-2024.json").read_text())
    d25 = json.loads((out / "special_teams_plays-2025.json").read_text())
    assert d24["data"]["Texas Tech"]["punts"] == 2                       # weeks 3 and 8; the bowl is never read
    assert d25["data"]["Texas Tech"]["punts"] == 1                       # week 8 is in R-2025-W6-14
    assert d24["weeks_included"] == [3, 8] and d25["weeks_included"] == [3]
    assert d25["reserved_weeks_excluded"] == [6, 14] and "reserved_weeks_excluded" not in d24
    assert "regular-season games only" in d24["scope"] and d24["season_types"] == ["regular"]
    assert not any("postseason" in name for name in receipt["inputs_sha256"])
    assert receipt["approval"]["regeneration"]["decision"] == "D4" and receipt["season_types"] == ["regular"]


def test_committed_counts_carry_the_regular_season_scope():
    for season in range(2016, 2027):
        doc = json.loads((pt.OUT / f"special_teams_plays-{season}.json").read_text())
        assert doc["season_types"] == ["regular"] and "no bowl or CFP games" in doc["scope"]
        assert ("reserved_weeks_excluded" in doc) == (season == 2025)
        assert not set(range(6, 15)) & set(doc["weeks_included"]) if season == 2025 else doc["weeks_included"]
    receipt = json.loads((pt.OUT / "special_teams_plays-receipt.json").read_text())
    assert not any("postseason" in name for name in receipt["inputs_sha256"])
    assert not any(f"week{w}-year2025" in name for name in receipt["inputs_sha256"] for w in range(6, 15))
