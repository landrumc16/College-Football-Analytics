"""Research cycle (H-01, H-08, H-09, H-12): versioned re-runs, verdict changes, failed and blocked runs, on a small catalog."""
import pytest

from cfa_knowledge import Catalog
from cfa_knowledge.identity import Identities, cfa_id, load_registry
from cfa_knowledge.importers import Importer
from cfa_knowledge.research_cycle import RESPONSIBLE, answer_blocked, run_studies

STATE = {"effect": 0.30}


def toy_study(catalog):
    e = STATE["effect"]
    return {"key": "toy-study", "question": "Does the toy effect exist?", "method": "toy", "supported": e > 0,
            "inputs": {"by_cabinet": {"SE": 3}, "records": 3, "input_digest": "x"},
            "protocol": {"registration": {"type": "confirmatory"}},
            "result": {"effect": e, "interval_95": [e - 0.1, e + 0.1]}, "contradictions": [], "limitations": ["toy"]}


def broken_study(catalog):
    raise ZeroDivisionError("no rows")


def blocked_study(catalog):
    return {"key": "toy-blocked", "blocked": True, "question": "(blocked) toy", "method": "needs data", "supported": False,
            "inputs": {"by_cabinet": {}}, "result": {"usable_rows": 0}, "contradictions": [], "limitations": ["toy records are not in this catalog."]}


@pytest.fixture()
def imp(tmp_path):
    catalog = Catalog(tmp_path / "catalog.sqlite", tmp_path / "objects")
    imp = Importer(catalog, Identities(load_registry()))
    imp.sources()
    imp.research()  # files the research protocol every run links to
    return imp


def test_rerun_versions_changes_keeps_failures_and_blocks(imp):
    c = imp.catalog
    first = run_studies(imp, [toy_study, broken_study, blocked_study], 1, "initial")
    assert [r["outcome"] for r in first] == ["filed", "failed", "blocked"]
    finding = cfa_id("finding", "investigations/toy-study")
    run = c.resolve(cfa_id("study_run", "investigations/toy-study"))["payload"]
    assert run["registry"] == {"responsible": RESPONSIBLE, "depends_on": ["SE"], "registration": "confirmatory", "status": "completed"}
    failed = c.resolve(cfa_id("study_run", "investigations/broken-study"))["payload"]
    assert failed["registry"]["status"] == "failed" and failed["error"]["type"] == "ZeroDivisionError"
    assert not c.resolve(cfa_id("null_result", "investigations/toy-blocked"))["available"]  # blocked is never a null result
    assert c.resolve(cfa_id("question", "investigations/toy-blocked"))["payload"]["status"].startswith("blocked")

    # Same inputs, same result: the verdict is not re-versioned.
    again = run_studies(imp, [toy_study], 2, "re-run")
    assert again[0]["outcome"] == "unchanged" and c.resolve(finding)["version"] == 1

    # New data changes the estimate: a new version that supersedes the old one, with the difference stated.
    STATE["effect"] = 0.25
    changed = run_studies(imp, [toy_study], 3, "new season")
    assert changed[0]["outcome"] == "new version" and changed[0]["difference"]["effect"] == {"before": 0.30, "after": 0.25}
    current = c.resolve(finding)
    assert current["version"] == 2
    assert {"record_id": finding, "version": 2, "predicate": "supersedes", "target_version": 1} in c.dependents(finding)
    assert [h["payload"]["result"]["effect"] for h in c.history(finding)] == [0.30, 0.25]  # history is kept

    # The verdict flips: a null result is filed and the earlier finding is kept but marked superseded.
    STATE["effect"] = -0.05
    flipped = run_studies(imp, [toy_study], 4, "new season")
    assert flipped[0]["outcome"] == "verdict changed" and flipped[0]["kind"] == "null_result"
    old = c.resolve(finding)["payload"]
    assert old["status"] == "superseded" and old["superseded_by"] == cfa_id("null_result", "investigations/toy-study")
    STATE["effect"] = 0.30


def test_a_blocked_question_is_answered_once_its_data_is_filed(imp):
    blocked = [{"key": "toy-study", "topic": "Toy", "question": "Does the toy effect exist?", "requirement": "toy data", "next_action": "acquire"}]
    rows = run_studies(imp, [toy_study], 2, "data acquired")
    assert answer_blocked(imp, rows, blocked, 2) == ["toy-study"]
    q = imp.catalog.resolve(cfa_id("question", "investigations/toy-study"))
    assert q["payload"]["status"] == "answered after data acquisition"
    assert q["payload"]["answered_by"] == cfa_id("finding", "investigations/toy-study")


def test_difference_handles_nested_results_with_mixed_keys():
    from cfa_knowledge.research_cycle import _difference
    old = {"r": 0.1, "by_season": {2015: 1.0, "all": 2.0}, "same": [1, 2]}
    new = {"r": 0.2, "by_season": {2015: 1.5, "all": 2.0}, "same": [1, 2]}
    assert _difference(old, new) == {"r": {"before": 0.1, "after": 0.2}, "by_season": {"changed_fields": ["2015"]}}
