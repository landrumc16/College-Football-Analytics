"""Institute-first commercial architecture: the commercial copy holds only commercially eligible information."""
import hashlib
import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from cfb_analytics import commercial_mode  # noqa: E402

spec = importlib.util.spec_from_file_location("gateway", ROOT / "scripts/commercial_gateway.py")
gw = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gw)
RIGHTS = gw.load_rights()
BLOCKED = gw.ineligible_publishers(RIGHTS)
ROWS = [{"team": "Georgia", "rank": 1}, {"team": "Utah", "rank": 2}]


def snapshot(verification):
    return {"season": 2026, "poll_weeks": {"ap_top25": 15, "coaches_top25": 15}, "ap_top25": list(ROWS), "ap_publisher": "NCAA.com",
            "ap_verification": verification, "ap_source": "CFBD rankings endpoint (reconciled the free publishers)",
            "coaches_top25": list(ROWS), "cfp_top25": list(ROWS), "cfp_publisher": "College Football Playoff",
            "cfp_source": "https://collegefootballplayoff.com/rankings"}


def test_registry_classes_and_the_guard_restrictions_agree():
    assert set(RIGHTS["classes"]) == {"unrestricted_fact", "commercially_authorized", "research_only", "unresolved"}
    for name in commercial_mode.RESTRICTED:                       # the registry can never loosen the guard
        assert RIGHTS["publishers"][name]["class"] not in gw.ELIGIBLE and name in BLOCKED
    questions = {e.get("legal_question") for e in [*RIGHTS["publishers"].values(), *RIGHTS["products"].values()]} - {None}
    assert questions <= set(RIGHTS["legal_questions"])
    for entry in RIGHTS["publishers"].values():                   # the six questions are answered for every publisher
        assert {"facts", "expression", "automated_acquisition", "contract", "database_redistribution", "internal_policy"} <= set(entry)
    assert "goairforcefalcons.com" in RIGHTS["publishers"]["Official athletics calendars"]["domains"]


def test_unread_terms_are_never_recorded_as_verified_permission():
    for name, entry in RIGHTS["publishers"].items():
        assert entry["eligibility_basis"] in RIGHTS["eligibility_bases"], name
        if entry["terms"]["status"] != "read":                   # inaccessible terms or silence are not permission
            assert entry["eligibility_basis"] != "verified_terms" and entry.get("legal_question"), name
        if entry["eligibility_basis"] == "verified_terms":
            assert entry["class"] == "commercially_authorized", name


def test_a_cfbd_reconciled_poll_is_credited_to_cfbd_and_institute_data_is_unchanged():
    doc = snapshot("cfbd_reconciled")
    out, actions = gw.transform(doc, BLOCKED)
    assert out["ap_publisher"] == "CollegeFootballData" and out["ap_top25"] == ROWS
    assert actions[0]["action"] == "recredit" and gw.findings(out, BLOCKED) == []
    assert doc["ap_publisher"] == "NCAA.com"                       # the Institute record keeps its provenance
    assert out["cfp_top25"] == ROWS and out["cfp_publisher"] == "College Football Playoff"   # eligible: untouched


def test_a_poll_only_a_restricted_publisher_supplied_is_withheld_not_the_site():
    out, actions = gw.transform(snapshot("alternate_source_pending"), BLOCKED)
    assert out["ap_top25"] == [] and "ap_publisher" not in out and out["ap_withheld"]
    assert out["coaches_top25"] == ROWS and out["cfp_top25"] == ROWS        # one restricted source delays nothing else
    assert gw.findings(out, BLOCKED) == [] and actions[0]["action"] == "withhold"


def test_corroborating_links_drop_only_while_an_eligible_registered_source_remains():
    doc = {"preseason": {"AP": {"sources": ["https://www.collegepollarchive.com/x", "https://collegefootballdata.com/y"]},
                         "Coaches": {"sources": ["https://www.collegepollarchive.com/z", "https://fbschedules.com/w"]}}}
    out, actions = gw.transform(doc, BLOCKED, gw.eligible_domains(RIGHTS))
    assert out["preseason"]["AP"]["sources"] == ["https://collegefootballdata.com/y"]
    # An unassessed host never becomes the commercial authority by elimination: the list stays and is unhandled.
    assert out["preseason"]["Coaches"]["sources"] == doc["preseason"]["Coaches"]["sources"]
    assert [p for p, _ in gw.findings(out, BLOCKED)] == [".preseason.Coaches.sources[0]"]


def test_a_withheld_poll_leaves_no_restricted_description():
    doc = snapshot("two_publisher_verified")
    doc["source"] = "AP Top 25 week 15: NCAA.com and College Poll Archive (two-publisher verified); Coaches Poll week 15: CFBD"
    doc["coaches_source"] = "CFBD rankings endpoint"
    out, _ = gw.transform(doc, BLOCKED)
    assert out["ap_top25"] == [] and gw.findings(out, BLOCKED) == []
    assert out["source"] == "AP Top 25: not shown; Coaches Poll week 15: CFBD rankings endpoint"


def test_recorded_permission_makes_a_publisher_eligible(monkeypatch):
    monkeypatch.setenv("NCAA_COM_AUTHORIZED", "true")
    assert "NCAA.com" not in gw.ineligible_publishers(RIGHTS)


def test_apply_rewrites_only_the_commercial_package_and_its_hashes(tmp_path):
    site = tmp_path / "site"
    site.mkdir()
    (site / "poll-snapshot.json").write_text(json.dumps(snapshot("cfbd_reconciled")))
    (site / "other.json").write_text(json.dumps({"source": "CollegeFootballData"}))
    report_file = tmp_path / "package-report.json"
    report_file.write_text(json.dumps({"sha256": {"poll-snapshot.json": "old", "other.json": "keep"}}))
    report = gw.run(site, apply=True, package_report=report_file)
    assert report["clean"] and list(report["files"]) == ["poll-snapshot.json"]
    package = json.loads(report_file.read_text())
    assert package["sha256"]["poll-snapshot.json"] == hashlib.sha256((site / "poll-snapshot.json").read_bytes()).hexdigest()
    assert package["sha256"]["other.json"] == "keep" and "commercial_gateway" in package
    assert json.loads((site / "poll-snapshot.json").read_text())["ap_publisher"] == "CollegeFootballData"


def test_parallel_commercial_copy_of_the_committed_institute_snapshot():
    doc = json.loads((ROOT / "data/poll-2026-snapshot.json").read_text())
    out, _ = gw.transform(doc, BLOCKED)
    assert gw.findings(out, BLOCKED) == []
    for poll in ("ap", "coaches", "cfp"):                          # no figure is lost or changed
        assert out[f"{poll}_top25"] == doc[f"{poll}_top25"]


def _switch(tmp_path, active):
    path = tmp_path / "mode.json"
    path.write_text(json.dumps({"advertising_active": active}))
    return dict(os.environ, CFB_COMMERCIAL_MODE=str(path))


def test_unhandled_provenance_fails_only_once_advertising_is_active(tmp_path):
    site = tmp_path / "site"
    site.mkdir()
    (site / "x.json").write_text(json.dumps({"publisher": "College Poll Archive"}))
    run = lambda active: subprocess.run([sys.executable, str(ROOT / "scripts/commercial_gateway.py"), "--site", str(site)],
                                        capture_output=True, text=True, env=_switch(tmp_path, active))
    assert run(False).returncode == 0                              # inactive: a report, never an interruption
    assert run(True).returncode == 1


def test_active_guard_judges_the_commercial_copy_of_institute_data(tmp_path):
    run = subprocess.run([sys.executable, str(ROOT / "scripts/commercial_guard.py"), str(ROOT / "data")],
                         capture_output=True, text=True, env=_switch(tmp_path, True))
    report = json.loads(run.stdout)
    assert run.returncode == 0 and report["judged"] == "commercial copy" and report["restricted_provenance"] == 0
    assert report["register_problems"] == [] and report["registered_citations"] == 6 and report["gateway_unhandled"] == []


def test_active_guard_checks_published_knowledge_files_with_the_registry(tmp_path):
    site = tmp_path / "public"
    (site / "knowledge").mkdir(parents=True)
    (site / "knowledge" / "facts.json").write_text(json.dumps({"source": "College Poll Archive"}))
    run = subprocess.run([sys.executable, str(ROOT / "scripts/commercial_guard.py"), str(site)],
                         capture_output=True, text=True, env=_switch(tmp_path, True))
    assert run.returncode == 1 and json.loads(run.stdout)["gateway_unhandled"][0]["file"] == "knowledge/facts.json"


def _cards(sources):
    return {"current_season": {"season": 2026, "preseason": {"AP": {"sources": sources}, "Coaches": {"sources": sources}}},
            "programs": [{"team": "Utah", "overall_grade": "B", "current": {"overall_grade": "A"}}]}


def test_uncorroborated_preseason_withholds_only_the_current_season_views(tmp_path):
    site = tmp_path / "site"
    site.mkdir()
    (site / "v5-program-report-cards.json").write_text(json.dumps(_cards(["https://www.collegepollarchive.com/a", "https://fbschedules.com/b"])))
    (site / "hype-ranking-depth.json").write_text(json.dumps({"views": {"completed": {"p": 1}, "current": {"p": 2}}}))
    (site / "v10-national.json").write_text(json.dumps({"history": {"ranking_movement": {"teams": []}, "other": {"teams": []}}}))
    (site / "season-report.json").write_text(json.dumps({"rankings": [1]}))
    report = gw.run(site, apply=True)
    assert report["current_season_withheld"]
    # The views derived from the College Poll Archive history fail closed until corroborated (derived provenance).
    assert {x["file"] for x in report["unhandled"]} == {"hype-ranking-depth.json", "v5-program-report-cards.json"}
    cards = json.loads((site / "v5-program-report-cards.json").read_text())
    assert "current_season" not in cards and "current" not in cards["programs"][0] and cards["current_season_withheld"]
    assert cards["programs"][0]["overall_grade"] == "B"                         # completed seasons stay
    depth = json.loads((site / "hype-ranking-depth.json").read_text())
    assert list(depth["views"]) == ["completed"]
    national = json.loads((site / "v10-national.json").read_text())
    assert "ranking_movement" not in national["history"] and "other" in national["history"]    # derived provenance
    assert "season-report.json" not in report["files"]


def test_an_eligible_preseason_source_keeps_the_current_season():
    out, actions = gw.transform(_cards(["https://www.collegepollarchive.com/a",
                                        "https://api.collegefootballdata.com/rankings?year=2026&seasonType=regular"]),
                                BLOCKED, gw.eligible_domains(RIGHTS))
    assert "current_season" in out and out["current_season"]["preseason"]["AP"]["sources"][-1].startswith("https://api.")
    assert all(a["rule"] != "uncorroborated-preseason" for a in actions)


def test_views_derived_from_an_unresolved_archive_are_withheld_or_fail_closed(tmp_path):
    site = tmp_path / "site"
    site.mkdir()
    (site / "v10-national.json").write_text(json.dumps({"history": {"ranking_movement": {}, "comparisons": {}, "conference_strength": {}}}))
    (site / "hype-ranking-depth.json").write_text(json.dumps({"views": {"completed": {}}}))
    report = gw.run(site, apply=True)
    national = json.loads((site / "v10-national.json").read_text())["history"]
    assert set(national) == {"conference_strength", "ranking_movement_withheld", "comparisons_withheld"}
    assert [u["file"] for u in report["unhandled"]] == ["hype-ranking-depth.json"] and not report["clean"]


def test_a_corroboration_releases_only_archives_it_matched_byte_for_byte(tmp_path):
    registry = json.loads((ROOT / "operations/derived-provenance.json").read_text())
    assert {v["archive"] for v in registry["views"]} <= set(registry["archives"])
    record = tmp_path / "corroboration.json"
    registry["corroboration"]["record"] = str(record)
    (tmp_path / "registry.json").write_text(json.dumps(registry))
    load = lambda: {v["archive"] for v in gw.load_derived(tmp_path / "registry.json")}
    assert load() == {"cpa-weekly-ap", "independent-polls"}
    digest = hashlib.sha256((ROOT / registry["archives"]["cpa-weekly-ap"]["path"]).read_bytes()).hexdigest()
    record.write_text(json.dumps({"archives": {"cpa-weekly-ap": {"sha256": "0" * 64, "agrees": True}}}))
    assert load() == {"cpa-weekly-ap", "independent-polls"}                 # a stale hash releases nothing
    record.write_text(json.dumps({"archives": {"cpa-weekly-ap": {"sha256": digest, "agrees": False}}}))
    assert load() == {"cpa-weekly-ap", "independent-polls"}                 # disagreement releases nothing
    record.write_text(json.dumps({"archives": {"cpa-weekly-ap": {"sha256": digest, "agrees": True}}}))
    assert load() == {"independent-polls"}                                  # only the matched archive is released


def test_knowledge_releases_verified_from_ncaa_are_withheld_so_the_app_uses_the_credited_snapshot():
    facts = {"rankings": {"latest": {
        "AP Top 25": {"verification_note": "authoritative_secondary_pending", "entries": []},
        "CFP Rankings": {"verification_note": "Published from NCAA.com while the official page was unavailable", "entries": []},
        "Coaches Poll": {"verification_note": "current snapshot", "entries": []}}, "history": []}}
    out, actions = gw.transform(facts, BLOCKED)
    assert list(out["rankings"]["latest"]) == ["Coaches Poll"]
    assert out["rankings"]["latest_withheld"] == ["AP Top 25", "CFP Rankings"] and gw.findings(out, BLOCKED) == []


# Sidearm terms read 2026-12-31: noncommercial-use clauses, so official calendars are research_only.
def test_official_calendars_are_research_only_after_the_terms_reading():
    entry = RIGHTS["publishers"]["Official athletics calendars"]
    assert entry["terms"]["status"] == "read" and entry["class"] == "research_only"
    assert "Official athletics calendars" in BLOCKED
    assert any(r["id"] == "official-result-confirmed-by-cfbd" for r in RIGHTS["publication_rules"])


def test_official_only_results_are_withheld_and_cfbd_confirmed_results_credited():
    official = "https://goairforcefalcons.com/calendar.ashx/calendar.ics?sport_id=4"
    cfbd = "https://api.collegefootballdata.com/games"
    fast = {"events": [
        {"game_id": 1, "source": cfbd, "statistics_source": official, "status": "confirmed", "model_ingestion_allowed": True,
         "basic_stats": {}, "home_score": 21, "away_score": 14},
        {"game_id": 2, "source": official, "statistics_source": official, "status": "confirmed",
         "verified_by": "two_official_sources", "model_ingestion_allowed": True, "basic_stats": {}},
        {"game_id": 3, "source": cfbd, "statistics_source": cfbd, "status": "confirmed", "model_ingestion_allowed": True}]}
    before = json.dumps(fast, sort_keys=True)
    out, actions = gw.transform(fast, BLOCKED)
    assert json.dumps(fast, sort_keys=True) == before                      # Institute data is never changed
    assert [e["game_id"] for e in out["events"]] == [1, 3] and out["events"][0]["statistics_source"] == cfbd
    assert out["results_withheld"]["games"] == [2] and gw.findings(out, BLOCKED) == []
    post = {"games": [{"game_id": 9, "home_score": 29, "away_score": 23, "completed": True,
                       "result": {"status": "confirmed", "source": official}},
                      {"game_id": 8, "home_score": 30, "away_score": 3, "completed": True}]}
    out, actions = gw.transform(post, BLOCKED)
    assert "result" not in out["games"][0] and out["games"][0]["home_score"] is None and out["games"][0]["result_withheld"]
    assert out["games"][1]["home_score"] == 30 and gw.findings(out, BLOCKED) == []


def test_official_only_pairings_are_withheld_from_the_commercial_copy():
    official = "https://meangreensports.com/calendar.ashx/calendar.ics?sport_id=2"
    post = {"games": [{"game_id": "calendar-2026-Utah-Miami-(FL)-2026-12-31", "home": "Miami (FL)", "away": "Utah"},
                      {"game_id": 401, "home": "Tulsa", "away": "Kennesaw State"}]}
    out, _ = gw.transform(post, BLOCKED)
    assert [g["game_id"] for g in out["games"]] == [401] and out["pairings_withheld"]["games"]
    announced = {"window": {}, "games": [{"home": "Buffalo", "away": "North Texas", "sources": [{"url": official}]},
                                         {"home": "A", "away": "B", "sources": [{"url": official},
                                                                                 {"url": "https://api.collegefootballdata.com/games"}]}]}
    out, _ = gw.transform(announced, BLOCKED)
    assert [g["home"] for g in out["games"]] == ["A"]


OFFICIAL = "https://big12sports.com/calendar.ashx/calendar.ics?sport_id=2"


def _cfp_site(tmp_path):
    """A small commercial package: a catalog with an official-only CFP result and the game it decides, the postseason
    file, and three derived products that restate the result without a source key."""
    site = tmp_path / "site"
    (site / "knowledge").mkdir(parents=True)
    (site / "season-recaps").mkdir()
    first = {"id": "g1", "home": "Miami (FL)", "away": "Texas Tech", "home_score": 35, "away_score": 33, "completed": True,
             "competition": "cfp-2026", "round": "first_round", "start_date": "2026-12-20T00:30:00Z", "result_source": OFFICIAL}
    later = {"id": "g2", "home": "Miami (FL)", "away": "Utah", "home_score": None, "away_score": None, "completed": False,
             "competition": "cfp-2026", "round": "quarterfinal", "start_date": "2026-12-31T00:30:00Z", "result_source": None}
    other = {"id": "g3", "home": "Indiana", "away": "UCLA", "home_score": 31, "away_score": 21, "completed": True,
             "competition": "fbs-2026", "start_date": "2026-10-01T00:00:00Z", "result_source": "https://api.collegefootballdata.com/games"}
    facts = {"games": [first, later, other], "by_school": {"miami": {"next_game": "g2", "next_game_label": "Next Game"}}}
    raw = json.dumps(facts).encode()
    (site / "knowledge/facts.json").write_bytes(raw)
    (site / "knowledge/manifest.json").write_text(json.dumps(
        {"files": {"facts.json": {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}}}))
    (site / "postseason-2026.json").write_text(json.dumps({"games": [
        {"game_id": 7, "home": "Miami (FL)", "away": "Texas Tech", "label": "CFP First Round", "completed": True,
         "home_score": 35, "away_score": 33, "start_date": "2026-12-20T00:30:00Z", "result": {"source": OFFICIAL, "status": "confirmed"}}],
        "cfp_advancement": {"results_applied": 1, "teams": {"Texas Tech": {"status": "out"}}}}))
    (site / "v10-playoff-paths.json").write_text(json.dumps({"bracket": {"matchups": [
        {"home": "Miami (FL)", "away": "Texas Tech", "result": {"winner": "Miami (FL)", "home": "Miami (FL)", "away": "Texas Tech",
                                                                "home_score": 35, "away_score": 33}}]},
        "bubble": {"teams": [{"team": "UCLA", "losses": [{"opponent": "Indiana", "score": "21-31"}]}]}}))
    (site / "season-recaps/2026.json").write_text(json.dumps({"schools": {"Miami (FL)": {"team": "Miami (FL)",
        "postseason": {"games": [{"opponent": "Texas Tech", "result": "W", "score": "35-33"}], "wins": 1, "losses": 0, "pending": 1},
        "summary": ["The 11-2 regular season.", "Postseason, counted separately: 1-0 (W 35-33 vs. Texas Tech)."]}}}))
    (site / "research-knowledge.json").write_text(json.dumps({"notes": [
        {"id": "n1", "claims": [{"text": "Final scores: Miami (FL) 35, Texas Tech 33."}]}, {"id": "n2", "claims": [{"text": "Unrelated."}]}]}))
    return site


def test_a_withheld_playoff_result_takes_everything_it_decides_with_it(tmp_path):
    site = _cfp_site(tmp_path)
    institute = {p: p.read_bytes() for p in site.rglob("*.json")}
    report = gw.run(site, apply=False)
    assert report["clean"] and all(p.read_bytes() == b for p, b in institute.items())   # receipt only; nothing changed
    report = gw.run(site, apply=True)
    assert report["clean"], report["unhandled"]
    facts = json.loads((site / "knowledge/facts.json").read_text())
    first = next(g for g in facts["games"] if g["id"] == "g1")
    assert first["completed"] and first["home_score"] is None and first["result_withheld"] and first["result_source"] is None
    assert [g["id"] for g in facts["games"]] == ["g1", "g3"]          # the quarterfinal it decides is withheld
    assert facts["by_school"]["miami"]["next_game"] is None
    manifest = json.loads((site / "knowledge/manifest.json").read_text())["files"]["facts.json"]   # the app still loads it
    body = (site / "knowledge/facts.json").read_bytes()
    assert manifest == {"bytes": len(body), "sha256": hashlib.sha256(body).hexdigest()}
    post = json.loads((site / "postseason-2026.json").read_text())
    assert post["cfp_advancement"] is None and post["cfp_advancement_withheld"]
    paths = json.loads((site / "v10-playoff-paths.json").read_text())
    assert paths["bracket"]["matchups"][0]["result"] is None and paths["bracket"]["matchups"][0]["result_withheld"]
    assert paths["bubble"]["teams"][0]["losses"][0]["score"] == "21-31"   # another game with the same score stays
    recap = json.loads((site / "season-recaps/2026.json").read_text())["schools"]["Miami (FL)"]
    assert recap["postseason"]["withheld"] and recap["postseason"]["games"] == []
    assert recap["summary"] == ["The 11-2 regular season."]
    notes = json.loads((site / "research-knowledge.json").read_text())
    assert [n["id"] for n in notes["notes"]] == ["n2"] and notes["notes_withheld"]["notes"] == ["n1"]


def test_a_withheld_result_restated_in_an_unknown_form_fails_closed(tmp_path):
    site = _cfp_site(tmp_path)
    (site / "new-packet.json").write_text(json.dumps({"items": [{"team": "Miami (FL)", "line": "beat Texas Tech 35-33"}]}))
    report = gw.run(site, apply=True)
    assert not report["clean"]
    assert [(u["file"], u["publisher"]) for u in report["unhandled"]] == [("new-packet.json", "withheld result restated")]


def test_the_commercial_copy_keeps_a_pending_score_review():
    """A1 dispute propagation: a Records Room game under review stays marked under review in the commercial copy, and a
    withheld official-only result stays withheld (the review carries no competing scores)."""
    rights = gw.load_rights()
    blocked = gw.ineligible_publishers(rights)
    review = {"status": "under_review", "cases": ["urn:cfa:conflict_case:y@1"]}
    doc = {"games": [{"id": "urn:cfa:game:x", "provider_game_id": 1, "home": "A", "away": "B", "completed": True, "home_score": 29,
                      "away_score": 23, "result_status": "confirmed", "result_source": "https://api.collegefootballdata.com/games",
                      "verification": "verified", "review": review}]}
    out = gw.transform(doc, blocked, gw.eligible_domains(rights))
    out = out[0] if isinstance(out, tuple) else out
    assert out["games"][0]["review"] == review and out["games"][0]["home_score"] == 29
    assert set(review) == {"status", "cases"}
