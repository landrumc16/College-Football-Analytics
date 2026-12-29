import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))
from scripts.reconcile_v5_historical_sources import canonical  # noqa: E402
from cfb_analytics import commercial_mode, poll_sources as ps  # noqa: E402

FIX = ROOT / "tests/fixtures/polls_free_sources"
NCAA = (FIX / "ncaa-ap-2026-week13.html").read_text()
CPA = (FIX / "cpa-ap-2026-11-22.html").read_text()
KNOWN = {t["team"] for t in json.loads((ROOT / "data/season-2026-report.json").read_text())["rankings"]}
RESOLVE = ps.resolver(canonical, KNOWN)
GAMES = json.loads((ROOT / "data/cfbd-2026-games.json").read_text())["games"]
PAGES = {ps.NCAA_AP: NCAA, ps.CPA_AP + "?seasonid=2026": CPA, ps.CPA_AP + "?appollid=1280": CPA}
NOW = datetime(2026, 11, 22, 20, tzinfo=timezone.utc)


def switch(monkeypatch, tmp_path, active):
    path = tmp_path / "commercial-mode.json"
    path.write_text(json.dumps({"advertising_active": active}))
    monkeypatch.setattr(commercial_mode, "SWITCH", path)


def test_the_committed_switch_is_off_and_no_workflow_records_permission():
    assert json.loads((ROOT / "operations/commercial-mode.json").read_text())["advertising_active"] is False
    for wf in (ROOT / ".github/workflows").glob("*.yml"):
        assert "NCAA_COM_AUTHORIZED" not in wf.read_text(), wf.name


def test_inactive_keeps_every_source_and_records_the_parallel_commercial_path(monkeypatch, tmp_path):
    switch(monkeypatch, tmp_path, False)
    calls = []
    found = ps.acquire_ap(GAMES, RESOLVE, fetch=lambda u: calls.append(u) or PAGES[u], now=NOW)
    assert ps.NCAA_AP in calls and found["publisher"] == "NCAA.com" and found["verification"] == "two_publisher_verified"
    alt = found["evidence"]["commercial_alternative"]
    assert alt == {"restricted_used": True, "available": True, "publisher": "College Poll Archive", "week": 13, "same_release": True}


def test_active_never_reads_ncaa_and_publishes_from_the_permitted_publisher(monkeypatch, tmp_path):
    switch(monkeypatch, tmp_path, True)
    monkeypatch.delenv("NCAA_COM_AUTHORIZED", raising=False)
    calls = []
    found = ps.acquire_ap(GAMES, RESOLVE, fetch=lambda u: calls.append(u) or PAGES[u], now=NOW)
    assert ps.NCAA_AP not in calls
    assert found["publisher"] == "College Poll Archive" and found["week"] == 13
    assert "NCAA.com" not in [s["publisher"] for s in found["evidence"]["sources"]]
    assert any("not authorized for commercial use" in u["problem"] for u in found["evidence"]["unavailable"])
    assert found["evidence"]["commercial_alternative"] == {"restricted_used": False}


def test_written_permission_restores_ncaa_when_active(monkeypatch, tmp_path):
    switch(monkeypatch, tmp_path, True)
    monkeypatch.setenv("NCAA_COM_AUTHORIZED", "true")
    assert commercial_mode.permitted("NCAA.com")
    found = ps.acquire_ap(GAMES, RESOLVE, fetch=lambda u: PAGES[u], now=NOW)
    assert found["publisher"] == "NCAA.com"


def test_cfp_selections_skip_ncaa_when_active(monkeypatch, tmp_path):
    from cfb_analytics import cfp_selections as cs
    switch(monkeypatch, tmp_path, True)
    monkeypatch.delenv("NCAA_COM_AUTHORIZED", raising=False)
    fetched = []

    def fetch(url):
        fetched.append(url)
        raise OSError("offline in test")
    try:
        cs.acquire([], lambda n: n, fetch)
    except Exception as error:
        assert "not authorized for commercial use" in str(error)
    assert cs.NCAA_BRACKET not in fetched and cs.OFFICIAL_BRACKET in fetched


def test_guard_finds_restricted_provenance_and_ignores_citations(tmp_path):
    (tmp_path / "a.json").write_text(json.dumps({"ap_publisher": "NCAA.com", "rows": [{"source": "College Poll Archive"}]}))
    (tmp_path / "b.json").write_text(json.dumps({"citations": [{"url": "https://www.ncaa.com/news/x"}], "publisher": "CFBD"}))
    run = lambda *a: subprocess.run([sys.executable, str(ROOT / "scripts/commercial_guard.py"), *a, str(tmp_path)],
                                    capture_output=True, text=True)
    report = run()
    assert report.returncode == 0 and json.loads(report.stdout)["restricted_provenance"] == 1
    assert json.loads(report.stdout)["citations"] == 1
    assert run("--require-clean").returncode == 1
    (tmp_path / "a.json").write_text(json.dumps({"ap_publisher": "College Poll Archive"}))
    assert run("--require-clean").returncode == 0


def test_guard_catches_lists_prose_subdomains_other_keys_and_capitals(tmp_path):
    import importlib.util
    spec = importlib.util.spec_from_file_location("guard", ROOT / "scripts/commercial_guard.py")
    g = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(g)
    cases = [{"confirmed_by": ["NCAA.com"]}, {"sources": ["College Poll Archive", "NCAA.com"]},
             {"ap_source": "NCAA.com (authoritative; College Poll Archive agrees)"},
             {"feed": "https://data.ncaa.com/casablanca/x.json"}, {"link": "https://www.ncaa.com/rankings"},
             {"record_url": "HTTPS://WWW.NCAA.COM/x", "publisher": "HTTPS://WWW.NCAA.COM/y"}]
    for case in cases:
        found = []
        g.walk(case, "", found)
        assert [f for f in found if not f["citation"]], case
    clean = [{"publisher": "College Poll Archive"}, {"note": "NCAA.com is not used"}, {"url": "https://notncaa.com/x"},
             {"source": "ncaa.org"}]
    for case in clean:
        found = []
        g.walk(case, "", found)
        assert not found, case


def test_guard_fails_whenever_advertising_is_active(tmp_path):
    (tmp_path / "a.json").write_text(json.dumps({"ap_publisher": "NCAA.com"}))
    on = tmp_path / "switch.json"
    on.write_text(json.dumps({"advertising_active": True}))
    env = {**__import__("os").environ, "CFB_COMMERCIAL_MODE": str(on)}
    env.pop("NCAA_COM_AUTHORIZED", None)
    run = subprocess.run([sys.executable, str(ROOT / "scripts/commercial_guard.py"), str(tmp_path)], capture_output=True, text=True, env=env)
    assert run.returncode == 1 and json.loads(run.stdout)["advertising_active"] is True
    env["CFB_COMMERCIAL_MODE"] = str(tmp_path / "missing.json")
    run = subprocess.run([sys.executable, str(ROOT / "scripts/commercial_guard.py"), "--require-clean", str(tmp_path)], capture_output=True, text=True, env=env)
    assert run.returncode == 1 and "missing" in run.stderr


def test_watcher_never_reads_ncaa_in_commercial_mode(monkeypatch, tmp_path):
    from cfb_analytics import event_watcher
    switch(monkeypatch, tmp_path, True)
    monkeypatch.delenv("NCAA_COM_AUTHORIZED", raising=False)
    src = (ROOT / "src/cfb_analytics/event_watcher.py").read_text()
    assert src.count('commercial_mode.permitted("NCAA.com")') == 2
    providers = [v for v in vars(event_watcher).values() if isinstance(v, type) and hasattr(v, "ap_page")]
    assert providers
    for cls in providers:
        obj = cls.__new__(cls)
        try:
            obj.ap_page()
            raise AssertionError("fetched")
        except PermissionError as error:
            assert "commercial use" in str(error)


def test_citation_register_only_covers_research_records_and_never_goes_stale(tmp_path):
    import importlib.util
    spec = importlib.util.spec_from_file_location("guard_register", ROOT / "scripts/commercial_guard.py")
    guard = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(guard)
    finding = lambda file, path, value="https://www.ncaa.com/a": {"file": file, "path": path, "publisher": "NCAA.com",
                                                                   "citation": False, "value": value}
    register = tmp_path / "register.json"
    entry = {"file": "data/knowledge/x.json", "path": ".sources[0].url", "publisher": "NCAA.com", "reason": "cited fact",
             "value": "https://www.ncaa.com/a"}
    register.write_text(json.dumps({"entries": [entry]}))
    found, problems = guard.apply_register([finding("data/knowledge/x.json", ".sources[0].url"),
                                            finding("data/poll-2026-snapshot.json", ".cfp_publisher")], register)
    assert problems == [] and found[0]["citation"] and not found[1]["citation"]
    assert guard.blocking(found) == [found[1]]                       # published data is never covered
    _, problems = guard.apply_register([], register)
    assert problems and "stale" in problems[0]                       # entry without a finding fails
    _, problems = guard.apply_register([finding("data/knowledge/x.json", ".sources[0].url", "https://www.ncaa.com/b")], register)
    assert problems and "stale" in problems[0]                       # same path, different citation: not covered
    for bad in ({k: v for k, v in entry.items() if k != "path"}, dict(entry, file="data/knowledge/../poll-2026-snapshot.json")):
        register.write_text(json.dumps({"entries": [bad]}))
        assert guard.apply_register([], register)[1]                 # reported, never a crash or an exemption
    register.write_text(json.dumps({"entries": [entry]}))
    register.write_text(json.dumps({"entries": [dict(entry, file="data/poll-2026-snapshot.json", path=".cfp_publisher")]}))
    found, problems = guard.apply_register([finding("data/poll-2026-snapshot.json", ".cfp_publisher")], register)
    assert problems and "outside data/knowledge/" in problems[0] and not found[0]["citation"]


def test_committed_register_matches_the_repository():
    run = subprocess.run([sys.executable, str(ROOT / "scripts/commercial_guard.py"), str(ROOT / "data")],
                         capture_output=True, text=True)
    report = json.loads(run.stdout)
    assert run.returncode == 0 and report["register_problems"] == [] and report["registered_citations"] == 6


def test_verified_cfp_attribution_keeps_its_original_provenance():
    evidence = json.loads((ROOT / "operations/commercial-alternatives/cfp-2026-final.json").read_text())
    snap = json.loads((ROOT / "data/poll-2026-snapshot.json").read_text())
    assert snap["cfp_publisher"] == "College Football Playoff" and evidence["rankings"]["matched_positions"] == 25
    assert evidence["selections"]["matched_seeds"] == 12
    assert evidence["original_provenance"]["data/poll-2026-snapshot.json"]["cfp_publisher"] == "NCAA.com"
