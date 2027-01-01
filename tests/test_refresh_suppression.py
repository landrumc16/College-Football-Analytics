"""Plan A2: a refresh that failed a deterministic stage is not re-acquired for unchanged code (refresh_suppression)."""
from __future__ import annotations

import json
from datetime import datetime, timedelta
from pathlib import Path

from cfb_analytics import refresh_suppression as rs

HISTORY = json.loads((Path(__file__).parent / "fixtures/refresh-history/january-2027.json").read_text())
FAIL = {"conclusion": "failure", "failed_steps": ["Validate exactly the data about to be published"]}


def at(ts):
    return datetime.fromisoformat(ts.replace("Z", "+00:00"))


def run(i, ts, fp="A", refresh=FAIL, sha=None):
    return {"id": i, "created_at": ts, "head_sha": sha or f"sha{i}", "fingerprint": fp, "refresh": refresh}


BOT = {"fingerprint": "A", "event": "workflow_dispatch", "actor": "github-actions[bot]"}


def test_the_january_pattern_acquires_once_per_code_change_instead_of_every_time():
    """The actual history: ten acquisitions that failed validation, each with its own run ID and SHA, where the code
    fingerprint changed only twice. Replayed in order, with suppressed runs recorded as not acquiring, only the first
    run of each fingerprint acquires."""
    runs = sorted(HISTORY["runs"], key=lambda r: r["created_at"])
    seen, decisions = [], {}
    for r in runs:
        if r["refresh"] is None or r["refresh"]["conclusion"] == "skipped":
            seen.insert(0, r)          # the game-day gate already skipped it: no acquisition in either world
            continue
        v = rs.decide(seen, {"fingerprint": r["fingerprint"], "event": r["event"], "actor": r["actor"]},
                      HISTORY["games"], at(r["created_at"]))
        decisions[r["id"]] = v
        seen.insert(0, r if v["acquire"] else {**r, "refresh": None})
    acquired = [i for i, v in decisions.items() if v["acquire"]]
    assert len(decisions) == 10
    assert acquired == [53085026995, 53121054012, 53159427629]
    assert len({r["head_sha"] for r in runs if r["id"] in decisions}) == 10         # ten different SHAs...
    assert len({r["fingerprint"] for r in runs if r["id"] in decisions}) == 3       # ...three code states
    assert decisions[53183738270]["acquire"] is False                               # the scheduled run, too (no probe yet)
    assert all("unrelated data commits" in v["reason"] for i, v in decisions.items() if not v["acquire"])


def test_code_change_person_probe_transient_and_success_each_allow_acquisition():
    last = [run(1, "2027-01-01T10:00:00Z")]
    soon = at("2027-01-01T12:00:00Z")
    assert rs.decide(last, BOT, [], soon)["acquire"] is False
    assert rs.decide(last, {**BOT, "fingerprint": "B"}, [], soon)["acquire"] is True
    assert rs.decide(last, {**BOT, "actor": "landrumc16"}, [], soon)["acquire"] is True
    assert rs.decide(last, BOT, [], soon + timedelta(hours=22))["reason"].startswith("bounded recovery probe")
    transient = [run(1, "2027-01-01T10:00:00Z", refresh={"conclusion": "failure", "failed_steps": ["Refresh validated CFBD snapshot"]})]
    assert rs.decide(transient, BOT, [], soon)["acquire"] is True
    assert rs.decide([run(1, "2027-01-01T10:00:00Z", refresh={"conclusion": "success"})], BOT, [], soon)["acquire"] is True


def test_a_newly_due_unresolved_game_is_an_essential_exception_but_a_resolved_one_is_not():
    last = [run(1, "2027-01-01T10:00:00Z")]
    soon = at("2027-01-01T15:00:00Z")
    due = {"game_id": 7, "start_date": "2027-01-01T11:00:00.000Z", "completed": False}
    v = rs.decide(last, BOT, [due], soon)
    assert v["acquire"] and v["due"] == [7]
    assert rs.decide(last, BOT, [{**due, "resolved": True}], soon)["acquire"] is False
    assert rs.decide(last, BOT, [{**due, "start_date": "2027-01-01T05:00:00.000Z"}], soon)["acquire"] is False  # due before the failure


def test_runs_that_did_not_acquire_are_looked_past():
    history = [run(3, "2027-01-01T12:00:00Z", refresh={"conclusion": "skipped"}), run(2, "2027-01-01T11:00:00Z", refresh=None),
               run(1, "2027-01-01T10:00:00Z")]
    v = rs.decide(history, BOT, [], at("2027-01-01T13:00:00Z"))
    assert v["acquire"] is False and v["last_run"] == 1


def test_the_fingerprint_ignores_data_and_follows_code():
    trees = {"data-commit": "100644 blob aaa\tsrc\n", "data-commit-2": "100644 blob aaa\tsrc\n", "code": "100644 blob bbb\tsrc\n"}
    fp = {k: rs.fingerprint(k, git=lambda *a, k=k: trees[k]) for k in trees}
    assert fp["data-commit"] == fp["data-commit-2"] != fp["code"]
    assert set(rs.CODE_PATHS) == {"src", "tests", "scripts", "pyproject.toml", ".github/workflows/refresh-data.yml"}
