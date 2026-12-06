"""V10 Pass E: production-equivalent browser staging and Home two-screen safeguards."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DASHBOARD = (ROOT / ".github/workflows/dashboard.yml").read_text()
ACCEPTANCE = (ROOT / ".github/workflows/v5-acceptance.yml").read_text()
# Operational state written at deploy time from the GitHub API (watcher runs, open alert issue). It is not football
# data, it requires a token, and the app renders it as one collapsed footer line either way.
OPERATIONAL_ONLY = {"monitor-status.json"}


def _frontend_job():
    return ACCEPTANCE.split("\n  frontend:\n", 1)[1]


def _staged_before_browsers():
    job = _frontend_job()
    first_browser = job.index("node web/tests/poll-rankings.mjs")
    staged = job[:first_browser]
    names = set(re.findall(r"(?:--output|>) web/(?:dist|public)/([A-Za-z0-9_.-]+\.json)", staged))
    for line in staged.splitlines():
        parts = line.split()
        if parts[:1] == ["cp"] and parts[-1].rstrip("/") in ("web/dist", "web/public"):
            names |= {Path(src).name for src in parts[1:-1]}
        elif parts[:1] == ["cp"] and parts[-1].startswith(("web/dist/", "web/public/")):
            names.add(Path(parts[-1]).name)
    return names | {p.name for p in (ROOT / "web/public").glob("*.json")}


def test_every_production_published_data_file_is_staged_for_browser_acceptance():
    published = set(re.findall(r"web/dist/([A-Za-z0-9_.-]+\.json)", DASHBOARD)) | {p.name for p in (ROOT / "web/public").glob("*.json")}
    missing = published - _staged_before_browsers() - OPERATIONAL_ONLY
    assert not missing, f"browser journeys would not see production files: {sorted(missing)}"


def test_team_intelligence_is_staged_once_for_all_journeys_not_per_step():
    job = _frontend_job()
    staged = job[:job.index("node web/tests/poll-rankings.mjs")]
    assert "cp /tmp/v9-evidence/team-intelligence.json /tmp/v9-evidence/v9-accountability.json web/dist/" in staged
    assert "rm web/dist/team-intelligence.json" not in job
    assert job.index("node web/tests/editorial-home.mjs") > job.index("Stage production-published V9 evidence")


def test_home_two_screen_rule_is_unchanged():
    home = (ROOT / "web/tests/editorial-home.mjs").read_text()
    assert "assert.ok(dimensions.scrollHeight <= 2*844" in home


# ---- Official CFP selections through the fast lane --------------------------------------------------------------
import hashlib  # noqa: E402
import json  # noqa: E402
import shutil  # noqa: E402

import pytest  # noqa: E402

from cfb_analytics import cfp_selections, contracts, fast_publish, playoff_paths  # noqa: E402

REPORT = json.loads((ROOT / "data/season-2026-report.json").read_text())


def _official(seeds=None):
    seeds = seeds or [{"seed": s["seed"], "team": s["team"]} for s in REPORT["projected_bracket"]["seeds"]]
    return {"season": 2026, "status": "official", "announced": "2026-12-06", "verification": "two_publisher_verified",
            "seeds": seeds, "first_round": [{"higher_seed": h, "lower_seed": l} for h, l in cfp_selections.FIRST_ROUND]}


def _deployment(tmp_path, selections):
    """A deployed artifact (report, paired scenario packet, playoff paths) and a repository with new selections."""
    site, repo = tmp_path / "site", tmp_path / "repo"
    (repo / "data").mkdir(parents=True); site.mkdir()
    (site / "index.html").write_text('<div id="root"></div>')
    report_bytes = (json.dumps(REPORT, indent=2) + "\n").encode()
    (site / "season-report.json").write_bytes(report_bytes)
    (site / "v6-scenario-input.json").write_bytes(fast_publish.scenario_packet(report_bytes, ROOT))
    polls = json.loads((ROOT / "data/poll-2026-snapshot.json").read_text())
    (site / "v10-playoff-paths.json").write_text(json.dumps(playoff_paths.build(REPORT, polls), indent=1) + "\n")
    for name in ("cfbd-2026-games.json", "poll-2026-snapshot.json"):
        shutil.copyfile(ROOT / "data" / name, repo / "data" / name)
    (repo / "data/cfp-selections-2026.json").write_text(json.dumps(selections))
    return site, repo


def _snapshot(site):
    return {p.name: p.read_bytes() for p in site.iterdir()}


def test_official_selections_publish_through_the_fast_lane_exactly_as_the_full_build_applies_them(tmp_path):
    selections = _official()
    site, repo = _deployment(tmp_path, selections)
    changed = ["data/cfp-selections-2026.json", "docs/evidence/cfp-selections-2026.json", "data/poll-2026-snapshot.json"]
    files = fast_publish.apply_selections(site, repo, changed)
    report_bytes = (site / "season-report.json").read_bytes()
    report = json.loads(report_bytes)
    # Identical to the full build's cfp_selections.apply on the same report; the projection is kept for accountability.
    expected = cfp_selections.apply(REPORT, repo / "data/cfp-selections-2026.json")
    assert report == expected and report["official_cfp_selections"]["seeds"] == selections["seeds"]
    assert "projected_bracket" not in report and report["archived_projected_bracket"] == REPORT["projected_bracket"]
    assert report["predictions"] == REPORT["predictions"] and report["rankings"] == REPORT["rankings"]   # no model change
    # The scenario packet stays paired with the new report bytes (the Scenario page refuses a mismatched pair).
    packet = json.loads((site / "v6-scenario-input.json").read_bytes())
    assert packet["report_sha256"] == hashlib.sha256(report_bytes).hexdigest()
    assert [f["path"] for f in files] == ["season-report.json", "v6-scenario-input.json"]
    assert all(f["sha256"] == hashlib.sha256((site / f["path"]).read_bytes()).hexdigest() for f in files)
    # Then the playoff paths are rebuilt from the official field and the new report.
    record = fast_publish.refresh_paths(site, repo, changed)
    paths = json.loads((site / "v10-playoff-paths.json").read_text())
    assert record["path"] == "v10-playoff-paths.json" and paths["status"] == "official"
    assert paths["sources"]["report_sha256"] == hashlib.sha256(json.dumps(report, sort_keys=True).encode()).hexdigest()
    assert not contracts.validate(paths, contracts.for_site("v10-playoff-paths.json"))
    assert not contracts.validate(report, contracts.for_site("season-report.json"))


@pytest.mark.parametrize("bad", [
    {"status": "pending", "seeds": []},                                                   # not an official field
    "unknown-team",                                                                       # a seed that is not FBS
    "eleven-seeds",
])
def test_an_invalid_or_incomplete_field_changes_nothing_and_raises_so_the_full_build_runs(tmp_path, bad):
    seeds = [{"seed": s["seed"], "team": s["team"]} for s in REPORT["projected_bracket"]["seeds"]]
    if bad == "unknown-team":
        selections = _official([*seeds[:11], {"seed": 12, "team": "Not A School"}])
    elif bad == "eleven-seeds":
        selections = _official(seeds[:11])
    else:
        selections = bad
    site, repo = _deployment(tmp_path, selections)
    before = _snapshot(site)
    with pytest.raises(ValueError):
        fast_publish.apply_selections(site, repo, ["data/cfp-selections-2026.json"])
    assert _snapshot(site) == before                                                      # nothing half-replaced


def test_a_scenario_packet_that_cannot_be_built_leaves_the_report_untouched(tmp_path, monkeypatch):
    site, repo = _deployment(tmp_path, _official())
    before = _snapshot(site)
    (repo / "data/cfbd-2026-games.json").write_text('{"truncated": ')
    with pytest.raises(ValueError):
        fast_publish.apply_selections(site, repo, ["data/cfp-selections-2026.json"])
    assert _snapshot(site) == before


def test_selections_are_untouched_when_they_did_not_change(tmp_path):
    site, repo = _deployment(tmp_path, _official())
    before = _snapshot(site)
    assert fast_publish.apply_selections(site, repo, ["web/public/fast-results.json"]) == []
    assert fast_publish.refresh_paths(site, repo, ["web/public/fast-results.json"]) is None
    assert _snapshot(site) == before


def test_rollback_re_pairs_the_scenario_packet_with_the_rolled_forward_report(tmp_path):
    site, repo = _deployment(tmp_path, _official())
    assert fast_publish.refresh_scenario(site, repo) is None                            # already paired: untouched
    rolled = dict(REPORT, generated_at="2026-12-06T18:00:00+00:00")
    (site / "season-report.json").write_text(json.dumps(rolled, indent=2) + "\n")
    record = fast_publish.refresh_scenario(site, repo)
    packet = json.loads((site / "v6-scenario-input.json").read_bytes())
    assert record["path"] == "v6-scenario-input.json"
    assert packet["report_sha256"] == hashlib.sha256((site / "season-report.json").read_bytes()).hexdigest()


def test_the_fast_lane_entry_point_applies_selections_before_rebuilding_the_paths():
    source = (ROOT / "src/cfb_analytics/fast_publish.py").read_text()
    body = source.split("if args.command == 'overlay':", 1)[1].split("if args.command == 'rollback':", 1)[0]
    assert body.index("apply_selections(") < body.index("refresh_paths(")
    rollback = source.split("if args.command == 'rollback':", 1)[1].split("if args.command == 'version':", 1)[0]
    assert "refresh_scenario(" in rollback
