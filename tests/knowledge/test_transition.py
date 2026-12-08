"""Staged operational transition (fast checks): stages fail closed; the objective needs representative actual chains.

Catalog-building checks (dormant, validation, parallel/observation cycles, ledger rehearsal) are in
transition_acceptance.py, run by the Records Room acceptance workflow so the fast suite stays within its time guard.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from cfa_knowledge.transition import REPRESENTATIVE, STAGES, current_stage, gate, report


def test_stage_defaults_to_dormant_and_fails_closed():
    assert current_stage({}) == "dormant"
    assert current_stage({"RECORDS_ROOM_STAGE": "Observation "}) == "observation"
    assert current_stage({"RECORDS_ROOM_STAGE": "publish-everything"}) == "dormant"
    assert [s for s, f in STAGES.items() if f["publishes_site"]] == ["active"]


def _actual(key, start, delay):
    s = start + timedelta(hours=4)
    at = lambda x: {"at": (s + timedelta(seconds=x)).isoformat(), "origin": "production"}
    return {"key": key, "chain": {"event": {"at": start.isoformat(), "origin": "artifact"}, "source_available": at(0),
                                  "detected": at(30), "validated": at(31), "filed": at(32), "published": at(delay - 10),
                                  "readback": at(delay)}}


def _season(slow=0):
    first = datetime(2026, 9, 5, 16, tzinfo=timezone.utc)  # a Saturday
    days = [first + timedelta(days=d) for d in (0, 1, 7, 8, 14, 15)]
    items = [_actual(f"game:{i}", days[0] if i < 40 else days[1 + i % 5], 400 if i < slow else 120) for i in range(100)]
    return items + [_actual(f"poll:ap:{w}", days[w % 6], 90) for w in range(6)]


def test_objective_needs_representative_complete_actual_chains():
    met = report(_season())
    assert met["representative"] and met["coverage"]["busiest_day_games"] == 40 and met["coverage"]["saturdays"] == 3
    assert met["objective"]["status"] == "met" and met["objective"]["share_within"] == 1.0
    assert report(_season(slow=10))["objective"]["status"] == "not met"
    few = report(_season()[:60])
    assert not few["representative"] and few["objective"]["status"] == "unknown"
    assert gate(met, android_passed=True, owner_approved_sha="abc", stage="observation") == []
    blockers = gate(few, stage="parallel")
    assert len(blockers) == 5 and any("not representative" in b for b in blockers)
    assert set(REPRESENTATIVE) <= set(few["coverage"])
