"""Research Librarian review (2026-12-11): uncitable references, entry corrections and reviewed program-specific claims."""
import copy
import json
from pathlib import Path

from cfa_knowledge import public_knowledge as pk
from cfa_knowledge.discovery import load_all
from cfa_knowledge.library_audit import statement_sha256

ROOT = Path(__file__).resolve().parents[2]
REVIEW = json.loads((ROOT / pk.REVIEW).read_text())
RESTRICTED = {"espn.com": "excluded", "cbssports.com": "excluded", "footballstudyhall.com": "terms pending"}


def ledger(*entries):
    return {"sources": [{"id": "espn", "url": "https://www.espn.com/a"}, {"id": "cbs", "url": "https://www.cbssports.com/b"},
                        {"id": "fsh", "url": "https://www.footballstudyhall.com/c"},
                        {"id": "ncaa", "url": "https://www.ncaa.org/d"}],
            "entries": list(entries)}


def entry(eid, status, sources):
    return {"id": eid, "status": status, "sources": sources, "knowledge": "k", "title": eid}


def test_only_uncitable_references_downgrade_and_record_previous_status():
    data = ledger(entry("a", "established", ["espn", "cbs"]), entry("b", "partially_supported", ["fsh"]),
                  entry("c", "established", ["espn", "ncaa"]), entry("d", "disputed", ["espn", "cbs"]))
    before = copy.deepcopy(data)
    out = {e["id"]: e for e in pk.apply_review(data, None, RESTRICTED)["entries"]}
    assert out["a"]["status"] == "unsupported" and out["a"]["librarian_review"]["previous_status"] == "established"
    assert out["b"]["status"] == "unsupported" and out["b"]["librarian_review"]["rule"] == "uncitable_references"
    assert out["c"]["status"] == "established" and "librarian_review" not in out["c"]
    assert out["d"]["status"] == "disputed"            # disputes keep every position recorded
    assert data == before                               # the input ledger is never modified


def test_entry_correction_sets_status_and_qualification():
    review = {"reviewed_by": "librarian", "reviewed_at": "2026-12-11",
              "entry_corrections": [{"entry": "c", "status": "partially_supported", "decision": "qualified",
                                     "reason": "detail rests on an excluded host", "qualification": "dates unconfirmed"}]}
    out = pk.apply_review(ledger(entry("c", "established", ["espn", "ncaa"])), review, RESTRICTED)["entries"][0]
    assert out["status"] == "partially_supported" and out["qualification"] == "dates unconfirmed"
    assert out["librarian_review"] == {"previous_status": "established", "decision": "qualified",
                                       "reason": "detail rests on an excluded host", "reviewed_by": "librarian",
                                       "reviewed_at": "2026-12-11"}


def test_restricted_hosts_come_from_the_host_register():
    hosts = pk.restricted_hosts()
    assert hosts["espn.com"] == "excluded" and hosts["cbssports.com"] == "excluded"
    assert "en.wikipedia.org" not in hosts and "ncaa.org" not in hosts


def test_reviewed_ledger_has_no_citable_entry_without_a_citable_reference():
    data = pk.apply_review(load_all(ROOT / pk.LEDGER), REVIEW)
    sources = {s["id"]: s for s in data["sources"]}
    hosts = pk.restricted_hosts()
    for e in data["entries"]:
        if e["status"] in pk.CITABLE:
            assert pk.permitted_sources(e, sources, hosts), e["id"]
    assert pk.validate(data, json.loads((ROOT / "data/knowledge/football-concepts.json").read_text())) == []


def test_register_is_complete_and_consistent():
    entries = {e["id"] for e in load_all(ROOT / pk.LEDGER)["entries"]}
    assert all(c["entry"] in entries and c["reason"] for c in REVIEW["entry_corrections"])
    dets = REVIEW["determinations"]
    assert sum(d["check"] == "epistemic_consistency" for d in dets) == 40
    assert sum(d["check"] == "program_specific_claims" for d in dets) == 12
    for d in dets:
        assert d["decision"] in ("confirmed", "qualified", "downgraded")
        if d["check"] == "program_specific_claims" and d["decision"] != "downgraded":
            assert len(d["statement_sha256"]) == 64     # a later change to the statement re-opens the check
    assert "not independent factual verification" in " ".join(REVIEW["limitations"])


def test_statement_hash_tracks_the_assertion_only():
    p = {"definition": "A pass-first system.", "public_knowledge": {"knowledge": "Built at Iowa Wesleyan.", "status": "established"}}
    q = copy.deepcopy(p)
    q["public_knowledge"]["status"] = "partially_supported"
    assert statement_sha256(p) == statement_sha256(q)
    q["public_knowledge"]["knowledge"] = "Built at Valdosta State."
    assert statement_sha256(p) != statement_sha256(q)


def test_re_sourced_entries_cite_official_references():
    data = pk.apply_review(load_all(ROOT / pk.LEDGER), REVIEW)
    sources = {s["id"]: s for s in data["sources"]}
    for eid, sid in (("pk/signing-periods", "ncaa-early-signing-2017"), ("pk/2023-clock", "ncaa-clock-2023")):
        e = next(x for x in data["entries"] if x["id"] == eid)
        assert sid in e["sources"] and sources[sid]["url"].startswith("https://www.ncaa.")
        assert sources[sid]["accessed"] == "2026-12-11" and e["status"] == "partially_supported"
