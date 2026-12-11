"""Research contributor intake: the template is a valid contribution; restrictions and reproduction are refused."""
from __future__ import annotations

import copy
import json
from pathlib import Path

from cfa_knowledge import expertise, research_intake

TEMPLATE = Path(__file__).resolve().parents[2] / "docs/knowledge/contribution-template.json"


def _template():
    return json.loads(TEMPLATE.read_text())


def test_template_is_a_valid_contribution_and_accepts_without_touching_files(tmp_path):
    data = expertise.load()
    before = copy.deepcopy(data)
    assert research_intake.validate(_template(), data) == []
    result = research_intake.accept(TEMPLATE, data=copy.deepcopy(data), directory=tmp_path, write=False)
    assert result["accepted"] and result["departments"] == ["defense"]
    assert result["sources_added"] == ["example-cover-2-article"]
    assert data == before and not list(tmp_path.iterdir())


def _problems(change):
    c = _template()
    change(c)
    return research_intake.validate(c)


def test_restricted_hosts_reproduction_and_missing_statements_are_refused():
    def host(url):
        return lambda c: c["new_sources"][0].update(url=url)
    pending = _problems(host("https://www.footballstudyhall.com/x"))
    assert any("terms pending" in p and "cannot be cited" in p for p in pending)
    assert any("excluded" in p for p in _problems(host("https://www.espn.com/x")))
    assert any("https" in p for p in _problems(host("http://www.example.org/x")))
    long_quote = '"' + " ".join(["word"] * 30) + '"'
    assert any("quotation" in p for p in _problems(lambda c: c["study"][1]["notes"].append(long_quote)))
    assert any("independently" in p for p in _problems(lambda c: c["contributor"].pop("independently_written")))
    assert any("evidence_quality" in p for p in _problems(lambda c: c["validation"]["claims"][0].pop("evidence_quality")))
    assert any("differences" in p for p in _problems(lambda c: c["validation"].pop("differences")))
    assert any("restriction" in p for p in _problems(lambda c: c["new_sources"][0].update(restriction="PAYWALL")))
    assert any("already used" in p for p in _problems(lambda c: c.update(cycle="2026-12-10-two-high-coverage")))
    assert any("corroborated" in p for p in _problems(lambda c: c["validation"]["claims"][1].update(status="corroborated")))
