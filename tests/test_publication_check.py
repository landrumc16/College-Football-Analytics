"""Live publication confirmation, latency against the 5-minute objective, one redeployment and alerting."""
import json
from datetime import datetime, timedelta, timezone

from cfb_analytics import publication_check as pc

GAMES = [{"game_id": 401874412, "home": "Jacksonville State", "away": "Louisiana", "home_score": 25, "away_score": 31,
          "detected_at": "2026-12-23T22:20:14+00:00"}]
T0 = datetime(2026, 12, 23, 22, 20, 30, tzinfo=timezone.utc)


class Site:
    """The live site: the app's scores file and the library appear at given times."""
    def __init__(self, clock, app_at, library_at):
        self.clock, self.app_at, self.library_at = clock, app_at, library_at

    def __call__(self, url):
        now = self.clock()
        if url.endswith("fast-results.json"):
            return {"events": [{"game_id": 401874412, "home_score": 25, "away_score": 31}] if now >= self.app_at else []}
        return {"games": [{"provider_game_id": 401874412, "completed": True, "home_score": 25, "away_score": 31}] if now >= self.library_at else []}


class Clock:
    def __init__(self, t):
        self.t = t

    def __call__(self):
        return self.t

    def sleep(self, seconds):
        self.t += timedelta(seconds=seconds)


def test_publication_means_live_in_the_app_and_the_library_and_latency_is_measured():
    clock = Clock(T0)
    site = Site(clock, T0 + timedelta(minutes=2), T0 + timedelta(minutes=3))
    result = pc.confirm(GAMES, fetch=site, clock=clock, sleep=clock.sleep, timeout=600, interval=20)
    assert result["missing"] == []
    ledger = {"items": {"game:401874412": {"available_after": "2026-12-23T22:18:11+00:00", "detected_at": "2026-12-23T22:20:14+00:00",
                                           "published_at": None}}}
    row = pc.latency(GAMES, result, ledger)[0]
    assert row["minutes_to_app"] == 4.3 and row["within_objective"] is True      # 22:18:11 -> 22:22:30
    pc.record(ledger, "b1", GAMES, result)
    assert ledger["items"]["game:401874412"]["published_at"] == row["app_live_at"]
    assert ledger["batches_live"]["b1"]["games"][0]["library_live_at"] > row["app_live_at"]
    first = json.dumps(ledger, sort_keys=True)
    pc.record(ledger, "b1", GAMES, {**result, "checked_at": "2026-12-24T00:00:00+00:00"})
    assert json.dumps(ledger, sort_keys=True) == first                            # idempotent


def test_a_score_missing_from_the_library_is_not_published_and_one_redeploy_is_requested():
    clock = Clock(T0)
    site = Site(clock, T0, T0 + timedelta(days=1))                               # library never catches up
    redeploys = []
    result = pc.confirm(GAMES, fetch=site, clock=clock, sleep=clock.sleep, timeout=120, interval=20,
                        redeploy=lambda: redeploys.append(clock()), log=lambda *_: None)
    assert result["missing"] == ["401874412 library"] and len(redeploys) == 1


def test_a_wrong_score_or_an_unreachable_file_is_not_live():
    wrong = lambda url: ({"events": [{"game_id": 401874412, "home_score": 31, "away_score": 25}]} if "fast" in url
                         else (_ for _ in ()).throw(OSError("down")))
    state = pc.live_state(wrong)
    assert pc.missing(GAMES, state) == ["401874412 app", "401874412 library"] and "library_error" in state


def test_alerts_are_added_and_cleared_per_batch_without_touching_other_alerts():
    issues = {}

    def github(path, method="GET", body=None):
        if path.startswith("issues?"):
            return [dict(i) for i in issues.values() if i["state"] == "open"]
        if path == "issues" and method == "POST":
            issues[1] = {"number": 1, "title": body["title"], "body": body["body"], "state": "open"}
            return issues[1]
        if path == "issues/1" and method == "PATCH":
            issues[1].update(body)
        return {}

    from cfb_analytics import freshness_monitor as fm
    fm.sync_issue(github, [fm._alert("watcher:stopped", "Live monitoring", "critical", "stopped")], T0)
    pc.set_alert(github, "b1", "not live", now=T0)
    assert sorted(a["key"] for a in fm.issue_alerts(issues[1])) == ["publication:b1", "watcher:stopped"]
    pc.set_alert(github, "b1", None, now=T0)
    assert [a["key"] for a in fm.issue_alerts(issues[1])] == ["watcher:stopped"]


def test_workflows_confirm_publication_separately_retry_once_and_alert():
    refresh = open(".github/workflows/refresh-data.yml").read()
    assert "gh workflow run publication-check.yml" in refresh
    assert "if: failure() && inputs.rapid_retry != true" in refresh and "-f rapid_retry=true" in refresh
    assert "if: failure() && inputs.rapid_retry == true" in refresh and "publication_check alert" in refresh
    check = open(".github/workflows/publication-check.yml").read()
    assert "publication_check confirm" in check and "publication_check record" in check and "publication_check alert" in check
    monitor = open("src/cfb_analytics/freshness_monitor.py").read()
    assert 'keep = ("publication:",)' in monitor
