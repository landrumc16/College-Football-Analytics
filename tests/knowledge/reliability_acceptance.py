"""Operational reliability: acquisition → detection → filing → publication → independent readback (nonproduction).

Acceptance module, run explicitly (about 90 s, beyond the default per-test budget):

    CFB_TEST_LIMIT_SECONDS=600 PYTHONPATH=src python -m pytest -q tests/knowledge/reliability_acceptance.py

Not named test_*.py, so the default `pytest` run does not collect it. `python -m cfa_knowledge.reliability run <dir>
docs/knowledge/operational-reliability.json` writes the committed evidence from the same harness.
"""
from __future__ import annotations

import pytest

from cfa_knowledge.reliability import OBJECTIVE_SECONDS, OBJECTIVE_SHARE, run_harness


@pytest.fixture(scope="module")
def report(tmp_path_factory):
    return run_harness(tmp_path_factory.mktemp("reliability"))


def test_every_event_is_handled_correctly_and_the_final_state_holds(report):
    assert report["correct"] == report["events"] >= 20
    assert report["final_state_ok"], report["final_state_failures"]
    assert report["catalog_verify"]


def test_the_objective_holds_inside_the_harness(report):
    assert report["share_within_objective"] >= OBJECTIVE_SHARE
    assert report["latency_seconds"]["max"] <= OBJECTIVE_SECONDS
    assert report["objective_met_in_harness"]


def test_the_scenario_covers_the_operational_failure_modes(report):
    assert {"result", "rapid_result", "kickoff_change", "correction", "stale", "conflict", "poll_release", "poll_revision",
            "retry", "interruption", "missed_run", "season_transition"} <= set(report["categories"])
    by = {e["category"]: e for e in report["ledger"]}
    assert by["interruption"]["interrupted_first_cycle"] and by["interruption"]["cycles"] == 2
    assert by["conflict"]["conflict_cases_open"] >= 1
    assert any("stale_refused" in o for e in report["ledger"] if e["category"] == "stale" for o in e["outcomes"].values())


def test_each_event_is_timed_from_its_own_write(report):
    for e in report["ledger"]:
        assert e["acquired_at"] <= e["detected_at"] <= (e["published_at"] or e["detected_at"])
