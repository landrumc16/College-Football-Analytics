"""Plan A2: durable refresh incidents (refresh_suppression), including the independent review's negative controls."""
from __future__ import annotations

import json
from datetime import datetime, timedelta
from pathlib import Path

from cfb_analytics import refresh_suppression as rs

ROOT = Path(__file__).resolve().parents[1]
HISTORY = json.loads((Path(__file__).parent / "fixtures/refresh-history/january-2027.json").read_text())
VALIDATE = ["Validate exactly the data about to be published"]
T0 = datetime.fromisoformat("2027-01-01T04:00:00+00:00")
BOT = {"fingerprint": "A", "event": "workflow_dispatch", "actor": "github-actions[bot]"}


def at(ts):
    return datetime.fromisoformat(ts.replace("Z", "+00:00"))


def outcome(run_id, fp="A", metered=2, conclusion="failure", steps=VALIDATE, tests=("tests/x.py::test_a",), generated=None):
    return {"run": run_id, "fingerprint": fp, "metered": metered, "conclusion": conclusion,
            "failed_steps": list(steps) if conclusion != "success" else [], "failing_tests": list(tests), "generated_at": generated}


def confirmed(fp="A", now=T0):
    inc, _ = rs.record(None, outcome(1, fp), now)
    inc, _ = rs.record(inc, outcome(2, fp), now + timedelta(minutes=10))
    assert inc["state"] == "confirmed"
    return inc


def test_the_january_replay_spends_far_fewer_acquisitions_and_never_suppresses_a_code_change():
    games = HISTORY["games"]
    events = [{"game_id": g["game_id"], "status": "confirmed"} for g in games if g.get("resolved")]
    inc, acquired, suppressed = None, [], []
    for r in reversed(HISTORY["runs"]):
        if not r["refresh"] or r["refresh"]["conclusion"] == "skipped":
            continue
        now = at(r["created_at"])
        verdict, inc = rs.decide(inc, {"fingerprint": r["fingerprint"], "event": "schedule"}, games, events, now)
        if not verdict["acquire"]:
            suppressed.append(r["id"])
            continue
        acquired.append((r["id"], verdict["reason"]))
        inc, kind = rs.record(inc, outcome(r["id"], r["fingerprint"]), now)
        assert kind == "failed-deterministic"
    # Ten real acquisitions collapse to six. Each of the three code fingerprints gets its failure and one confirming
    # retry. The official finals already due were covered by the first acquisition. The other four are suppressed.
    assert len(acquired) + len(suppressed) == 10
    assert len(acquired) == 6 and len(suppressed) == 4, acquired
    fps = [r["fingerprint"] for r in reversed(HISTORY["runs"]) if r["id"] in dict(acquired)]
    assert [fps.count(f) for f in dict.fromkeys(fps)] == [2, 2, 2]
    assert inc["state"] == "confirmed" and len(inc["history"]) == 2


def test_a_suspected_failure_allows_one_confirming_retry_and_a_transient_failure_never_escalates():
    inc, kind = rs.record(None, outcome(1), T0)
    assert (inc["state"], kind) == ("suspected", "failed-deterministic")
    assert rs.decide(inc, BOT, [], [], T0 + timedelta(minutes=5))[0]["acquire"] is True
    inc, _ = rs.record(inc, outcome(2, steps=["Refresh validated CFBD snapshot"]), T0)      # transient: not the same failure
    assert inc["state"] == "suspected"
    inc, kind = rs.record(None, outcome(3, steps=["Refresh validated CFBD snapshot"]), T0)
    assert (inc["state"], kind) == ("none", "failed-transient")
    assert rs.decide(inc, BOT, [], [], T0)[0]["acquire"] is True


def test_a_different_failure_signature_is_a_new_suspected_incident_not_a_confirmation():
    inc, _ = rs.record(None, outcome(1), T0)
    inc, _ = rs.record(inc, outcome(2, tests=["tests/y.py::test_b"]), T0)
    assert inc["state"] == "suspected" and inc["history"][-1]["closed_because"] == "superseded by a different failure"


def test_the_incident_survives_skipped_runs_and_nonacquiring_successes():
    inc = confirmed()
    for i in range(5):                                   # retained-snapshot and rapid runs: success, nothing metered
        inc, kind = rs.record(inc, outcome(10 + i, metered=0, conclusion="success"), T0 + timedelta(hours=1))
        assert kind == "not-acquired"
    assert inc["state"] == "confirmed"
    assert rs.decide(inc, BOT, [], [], T0 + timedelta(hours=2))[0]["acquire"] is False


def test_recovery_clears_only_after_live_readback():
    inc = confirmed()
    inc, kind = rs.record(inc, outcome(20, conclusion="success", generated=(T0 + timedelta(hours=3)).isoformat()), T0 + timedelta(hours=3))
    assert (kind, inc["state"]) == ("succeeded", "recovering")
    assert rs.decide(inc, BOT, [], [], T0 + timedelta(hours=3))[0]["acquire"] is True        # recovering never suppresses
    same, cleared = rs.readback(inc, (T0 + timedelta(hours=1)).isoformat(), T0 + timedelta(hours=4))  # live still old
    assert not cleared and same["state"] == "recovering"
    done, cleared = rs.readback(inc, (T0 + timedelta(hours=3)).isoformat(), T0 + timedelta(hours=4))
    assert cleared and done["state"] == "none" and done["history"][-1]["closed_because"].startswith("recovery live")
    # A deterministic failure during recovery reopens as confirmed at once.
    again, _ = rs.record(inc, outcome(21), T0 + timedelta(hours=3, minutes=30))
    assert again["state"] == "confirmed"


def test_overdue_provisional_and_correction_games_are_eligible_once_each():
    inc = confirmed()
    now = T0 + timedelta(hours=1)
    games = [{"game_id": 1, "start_date": "2026-12-31T18:00:00Z", "completed": False},           # overdue, nothing filed
             {"game_id": 2, "start_date": "2026-12-31T18:00:00Z", "completed": False},           # provisional only
             {"game_id": 3, "start_date": "2026-12-31T18:00:00Z", "completed": True, "home_score": 21, "away_score": 14},
             {"game_id": 4, "start_date": "2027-01-01T03:00:00Z", "completed": False}]            # not yet due
    events = [{"game_id": 2, "status": "provisional"}, {"game_id": 3, "status": "corrected", "home_score": 24, "away_score": 14}]
    verdict, inc = rs.decide(inc, BOT, games, events, now)
    assert verdict["acquire"] and set(verdict["eligible"]) == {"overdue:1", "provisional:2", "correction:3"}
    verdict, inc = rs.decide(inc, BOT, games, events, now + timedelta(minutes=30))
    assert verdict["acquire"] is False                                                           # each game once per incident
    verdict, _ = rs.decide(inc, BOT, games, events, now + timedelta(hours=3))                    # game 4 becomes overdue
    assert verdict["eligible"] == {"overdue:4": "expected final passed without any final"}


def test_coverage_survives_a_superseding_incident_and_resets_only_after_verified_recovery():
    inc = confirmed()
    games = [{"game_id": 1, "start_date": "2026-12-31T18:00:00Z", "completed": False}]
    _, inc = rs.decide(inc, BOT, games, [], T0)
    inc, _ = rs.record(inc, outcome(5, fp="B"), T0)                       # new code, new incident
    inc, _ = rs.record(inc, outcome(6, fp="B"), T0)
    inc["last_acquired_at"] = T0.isoformat()
    assert rs.decide(inc, {**BOT, "fingerprint": "B"}, games, [], T0 + timedelta(hours=1))[0]["acquire"] is False
    inc, _ = rs.record(inc, outcome(7, fp="B", conclusion="success", generated=T0.isoformat()), T0)
    inc, cleared = rs.readback(inc, T0.isoformat(), T0)
    assert cleared and inc["exceptions_used"] == []


def test_probe_code_change_and_person_each_allow_acquisition():
    inc = confirmed()
    inc["last_acquired_at"] = T0.isoformat()
    assert rs.decide(inc, BOT, [], [], T0 + timedelta(hours=23))[0]["acquire"] is False
    assert rs.decide(inc, BOT, [], [], T0 + timedelta(hours=24))[0]["reason"].startswith("bounded recovery probe")
    assert rs.decide(inc, {**BOT, "fingerprint": "B"}, [], [], T0)[0]["acquire"] is True
    assert rs.decide(inc, {**BOT, "actor": "landrumc16"}, [], [], T0)[0]["acquire"] is True


def test_failing_tests_are_read_from_the_junit_report(tmp_path):
    junit = tmp_path / "v.xml"
    junit.write_text('<testsuites><testsuite><testcase classname="tests.a" name="ok"/><testcase classname="tests.a" name="bad">'
                     '<failure message="x"/></testcase><testcase classname="tests.b" name="err"><error/></testcase></testsuite></testsuites>')
    assert rs.failing_tests(junit) == ["tests.a::bad", "tests.b::err"]
    assert rs.failing_tests(tmp_path / "missing.xml") == []


def test_the_fingerprint_ignores_data_and_follows_code():
    trees = {"data-commit": "100644 blob aaa\tsrc\n", "data-commit-2": "100644 blob aaa\tsrc\n", "code": "100644 blob bbb\tsrc\n"}
    fp = {k: rs.fingerprint(k, git=lambda *a, k=k: trees[k]) for k in trees}
    assert fp["data-commit"] == fp["data-commit-2"] != fp["code"]
    assert set(rs.CODE_PATHS) == {"src", "tests", "scripts", "pyproject.toml", ".github/workflows/refresh-data.yml"}


def _step(flow, name):
    """The text of one workflow step, from its '- name:' line to the next step or job."""
    start = flow.index(f"      - name: {name}\n")
    rest = flow[start + 1:]
    ends = [i for i in (rest.find("\n      - "), rest.find("\n  rapid_publication:"), rest.find("\n  refresh:")) if i >= 0]
    return flow[start:start + 1 + min(ends)]


def test_the_workflow_records_every_refresh_monitors_while_suppressed_and_retains_rejected_candidates():
    flow = (ROOT / ".github/workflows/refresh-data.yml").read_text()
    assert "steps.repeat.outputs.acquire != 'false'" in flow.split("  refresh:\n")[0]
    keep = _step(flow, "Keep monitoring while acquisition is suppressed")
    assert "if: always() && steps.repeat.outputs.acquire == 'false'" in keep and "cfb_analytics.watch_keeper" in keep
    rec = _step(flow, "Record the refresh outcome in the incident record (plan A2)")
    assert "if: always()" in rec and "refresh_suppression record" in rec and "JOB_STATUS: ${{ job.status }}" in rec
    assert 'pytest -q --junitxml "$RUNNER_TEMP/validate.xml"' in _step(flow, "Validate exactly the data about to be published")
    kept = _step(flow, "Retain the rejected candidate for diagnosis (plan A2)")
    assert "if: failure()" in kept and "retention-days: 14" in kept and "knowledge/acquired\n" not in kept.split("path:")[1]
