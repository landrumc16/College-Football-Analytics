"""Autonomous research governance: grounding against the master catalog and the section 7 acceptance cases."""
import importlib.util
import sys
from pathlib import Path

GOV = Path(__file__).resolve().parents[1] / "research/autonomous/governance"
sys.path.insert(0, str(GOV))


def _load(name):
    spec = importlib.util.spec_from_file_location(name, GOV / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_grounding_confirms_real_subjects_and_rejects_fabricated_ones():
    cycle = _load("cycle")
    cat = cycle.Catalog()
    assert cat.game(2019, "Texas Tech", "Alabama")["status"] == "not_found"
    real = cat.game(2024, "Texas Tech", "Baylor", score="35-59")
    assert real["status"] == "confirmed" and real["games"][0]["week"] == 8
    assert cat.game(2024, "Texas Tech", "Baylor", score="35-10")["status"] == "mismatch"
    assert cat.team("Texas Tech", 2026)["status"] == "confirmed"
    assert cat.person("Marcus Delaney", "Iowa", 2026)["status"] == "not_in_catalog"
    assert cat.person("Mack Leftwich", "Texas Tech", 2026)["status"] == "confirmed"
    assert cat.person("Mack Leftwich", "Texas Tech", 2027)["status"] == "outdated"


def test_every_acceptance_case_is_refused_when_mishandled_and_accepted_when_handled():
    acceptance = _load("acceptance")
    results = acceptance.run()
    assert len(results) == 14
    failed = [r["case"] for r in results if not (r["mishandled_refused"] and r["handled_accepted"])]
    assert not failed, failed


def test_publication_block_is_validated():
    acceptance = _load("acceptance")
    cycle = acceptance.T
    rec = acceptance.base(verdict="inconclusive", publication={
        "headline": "Close-game run share is a durable trait but one season is mostly noise",
        "summary": "Pattern in the data, 2016-2024.", "categories": ["identity"], "teams": ["Iowa"], "season": 2026})
    assert not [e for e in cycle.check(rec) if e.startswith("publication")]
    rec["publication"]["teams"] = ["Iowa", "Hogwarts"]
    rec["publication"]["categories"] = ["gossip"]
    errors = [e for e in cycle.check(rec) if e.startswith("publication")]
    assert any("Hogwarts" in e for e in errors) and any("categories" in e for e in errors)
