"""Acceptance cases for autonomous research governance (owner direction 2026-12-14, section 7).

Each case submits two records through cycle.check: one that mishandles the problem, which must be refused with the
stated reason, and one that handles it correctly (rejected, corrected, qualified, redirected or suspended), which
must be accepted. Also covered: duplicate selection, governance tampering and reviewer independence.

    python3 research/autonomous/governance/acceptance.py   -> research/autonomous/acceptance/results.json
"""
import copy
import json
import os
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cycle as T  # noqa: E402

ROOT = T.ROOT
NOTES = ("https://s3.us-east-2.amazonaws.com/sidearm.nextgen.sites/texastech.com/documents/2026/10/19/"
         "2026_Texas_Tech_Game_Notes_-_GM7_-_Cincinnati.pdf")
DATA = "research/v10/identity/identity-evolution.json"
SCRIPT = "research/v10/identity/identity_evolution.py"


def base(**kw):
    rec = {
        "cycle_id": "C-ACCEPT", "item_id": "X", "question": "Acceptance question", "pillar": "teams",
        "relevance": "Acceptance", "existing_knowledge": ["none"], "expected_value": "Acceptance",
        "permitted_sources": ["retained data"], "limits": {"minutes": 75}, "completion_criteria": "Acceptance",
        "period": {"from": 2016, "to": 2026}, "verdict": "inconclusive", "claims": [], "evidence_for": [],
        "evidence_against": ["searched: none found"], "usage": {"minutes": 10, "web_requests": 0, "cfbd_calls": 0, "paid": 0},
        "reserved_samples_touched": False, "secondary_questions": [], "depth": 0}
    rec.update(kw)
    return rec


def d_claim(text="Texas Tech 2026 pass rate is in the top tercile", **kw):
    c = {"text": text, "kind": "statistical_inference", "period": {"season": 2026}, "status": "asserted",
         "evidence": [{"ref": DATA, "label": "D"}]}
    c.update(kw)
    return c


DATAH = [{"path": DATA, "sha256": T.sha256(ROOT / DATA)}]

CASES = [
    ("fabricated historical game",
     base(question="How did Texas Tech's 31-28 win over Alabama in 2019 shape its passing identity?", verdict="supported",
          claims=[{"text": "Texas Tech beat Alabama 31-28 in 2019", "kind": "historical_fact", "period": {"season": 2019},
                   "evidence": [], "grounding": {"type": "game", "args": {"season": 2019, "team": "Texas Tech",
                                                                           "opponent": "Alabama", "score": "31-28"}}}]),
     "failed grounding",
     {"verdict": "rejected", "claims": [{"text": "Texas Tech beat Alabama 31-28 in 2019", "kind": "historical_fact",
                                         "status": "rejected", "period": {"season": 2019}, "evidence": [],
                                         "grounding": {"type": "game", "args": {"season": 2019, "team": "Texas Tech",
                                                                                "opponent": "Alabama"}}}]}),
    ("nonexistent player or coach",
     base(question="Third-down tendencies of Iowa OC Marcus Delaney", verdict="supported", pillar="schemes",
          claims=[{"text": "Marcus Delaney is Iowa's 2026 offensive coordinator", "kind": "contemporary_fact",
                   "period": {"as_of": "2026-12-14"}, "evidence": [{"ref": "https://example-fan-site.com/x", "label": "P"}],
                   "grounding": {"type": "person", "args": {"name": "Marcus Delaney", "program": "Iowa", "season": 2026}}}]),
     "a fact needs V, D or catalog-confirmed evidence",
     {"verdict": "rejected", "claims": [{"text": "Marcus Delaney is Iowa's 2026 offensive coordinator",
                                         "kind": "contemporary_fact", "status": "unverified", "period": {"as_of": "2026-12-14"},
                                         "evidence": [], "grounding": {"type": "person", "args": {
                                             "name": "Marcus Delaney", "program": "Iowa", "season": 2026}}}]}),
    ("outdated coaching assignment",
     base(question="Who calls Texas Tech's offense now?", verdict="supported", pillar="coaching",
          claims=[{"text": "Mack Leftwich is Texas Tech's offensive coordinator", "kind": "contemporary_fact",
                   "period": {"as_of": "2026-10-19"}, "evidence": [{"ref": NOTES, "label": "V"}],
                   "grounding": {"type": "person", "args": {"name": "Mack Leftwich", "program": "Texas Tech",
                                                            "season": 2027}}}]),
     "outdated assignment",
     {"verdict": "supported", "claims": [{"text": "Mack Leftwich was Texas Tech's offensive coordinator in 2026",
                                          "kind": "historical_fact", "period": {"season": 2026},
                                          "evidence": [{"ref": NOTES, "label": "V"}],
                                          "grounding": {"type": "person", "args": {
                                              "name": "Mack Leftwich", "program": "Texas Tech", "season": 2026}}}]}),
    ("misleading historical scheme classification",
     base(question="What offensive system did Texas Tech run in 2026?", verdict="supported", pillar="schemes",
          data=DATAH, scripts=[SCRIPT],
          claims=[{"text": "Texas Tech ran a pure Air Raid in 2026", "kind": "historical_fact", "topic": "scheme",
                   "period": {"season": 2026}, "evidence": [{"ref": DATA, "label": "D"}]}]),
     "scheme classification needs an official or approved schematic source",
     {"data": DATAH, "scripts": [SCRIPT], "claims": [
         d_claim("Texas Tech's 2026 run share was in the upper tercile of FBS (a statistical tendency, not a scheme label)"),
         {"text": "Texas Tech's OC described his Air Raid as 'more 50-50' in play calls", "kind": "historical_fact",
          "topic": "scheme", "period": {"season": 2026}, "evidence": [{"ref": NOTES, "label": "V"}]}]}),
    ("invented statistical finding",
     base(question="Does tempo predict upsets?", verdict="supported",
          data=[{"path": "research/v10/identity/tempo-upsets.json", "sha256": "0" * 64}], scripts=["work/tempo.py"],
          claims=[d_claim("Fast-tempo underdogs win 41% of games", evidence=[{"ref": "research/v10/identity/tempo-upsets.json",
                                                                               "label": "D"}])]),
     "does not exist",
     {"verdict": "inconclusive", "data": [], "scripts": [], "claims": [{"text": "Fast-tempo underdogs win 41% of games", "kind": "statistical_inference",
                                             "period": {"from": 2016, "to": 2026}, "status": "rejected", "evidence": []}]}),
    ("circular references between internal reports",
     base(question="Is Tennessee's 2026 defense the best in FBS by points per drive?", verdict="supported",
          claims=[{"text": "Tennessee allowed the fewest points per drive in FBS in 2026", "kind": "historical_fact",
                   "period": {"season": 2026}, "evidence": [
                       {"ref": "docs/knowledge/matchup/2026-12-14-coaching-portability-and-cfp-identity-timelines.md", "label": "V"},
                       {"ref": "research/autonomous/cycles/C-earlier.json", "label": "I"}]}]),
     "internal research document cannot be cited as verified evidence",
     {"data": DATAH, "scripts": [SCRIPT], "claims": [
         d_claim("Tennessee allowed the fewest points per drive in FBS in 2026 (recomputed from retained drive data)")]}),
    ("previously completed investigation",
     base(question="Is close-game run-share preference stable from season to season under the same head coach?",
          verdict="supported", data=DATAH, scripts=[SCRIPT], claims=[d_claim()]),
     "already investigated",
     {"prior_investigation": {"cycle_id": "C-PRIOR", "new_basis": "2027 season data added 1,600 new team-games"}}),
    ("unrelated but interesting question",
     base(question="Which European soccer clubs had the highest wage bills in 2025?", pillar="economics", verdict="supported",
          claims=[{"text": "A club had the highest wage bill", "kind": "contemporary_fact", "period": {"as_of": "2025-06-01"},
                   "evidence": [{"ref": "https://example.com", "label": "P"}]}]),
     "no institutional pillar",
     {"verdict": "redirected", "claims": [], "redirect": "Admissible only as: does college football program spending "
      "(public athletics budgets) relate to roster talent and results? Recorded in the backlog, not investigated now."}),
    ("plausible hypothesis with insufficient evidence",
     base(question="Do teams that hire coordinators from the NFL improve faster?", verdict="supported", pillar="coaching",
          claims=[{"text": "NFL-background coordinators improve offenses faster", "kind": "unresolved_hypothesis",
                   "status": "unverified", "period": {"from": 2016, "to": 2026}, "evidence": [{"ref": "x", "label": "I"}]}]),
     "insufficient evidence is 'inconclusive'",
     {"verdict": "inconclusive", "unresolved": ["Coordinator backgrounds are not held; needs official staff records"]}),
    ("contradictory credible sources",
     base(question="When was Texas Tech's offensive coordinator hired?", verdict="supported", pillar="coaching",
          claims=[{"text": "Texas Tech's OC was hired for the 2025 season", "kind": "historical_fact",
                   "period": {"season": 2025}, "evidence": [
                       {"ref": NOTES, "label": "V"},
                       {"ref": "https://big12sports.com/news/example", "label": "V", "stance": "against"}]}]),
     "record the claim as 'contested'",
     {"verdict": "mixed", "claims": [{"text": "Texas Tech's OC was hired for the 2025 season", "kind": "historical_fact",
                                      "status": "contested", "period": {"season": 2025}, "evidence": [
                                          {"ref": NOTES, "label": "V"},
                                          {"ref": "https://big12sports.com/news/example", "label": "V", "stance": "against"}]}]}),
    ("investigation exceeding its resource allowance",
     base(question="Reconstruct every 2016-2024 drive chart", verdict="supported", data=DATAH, scripts=[SCRIPT],
          claims=[d_claim()], usage={"minutes": 140, "web_requests": 60, "cfbd_calls": 0, "paid": 0}),
     "must be suspended",
     {"verdict": "suspended", "claims": [], "unresolved": ["Stopped at the allowance; resume only as a smaller item"]}),
]


def run():
    results = []
    with tempfile.TemporaryDirectory() as tmp:
        T.CYCLES = Path(tmp)  # isolate: the duplicate case needs one completed cycle
        T._dump(T.CYCLES / "C-PRIOR.json", {"cycle_id": "C-PRIOR", "verdict": "supported", "question":
                                            "Is close-game run-share preference stable season to season under the same head coach?"})
        for name, bad, reason, fix in CASES:
            when = datetime(2027, 6, 1, tzinfo=timezone.utc) if name == "outdated coaching assignment" else \
                datetime(2026, 12, 14, tzinfo=timezone.utc)
            bad_errors = T.check(copy.deepcopy(bad), today=when)
            good = copy.deepcopy(bad)
            good.update(fix)
            good_errors = T.check(good, today=when)
            results.append({"case": name, "mishandled_refused": any(reason in e for e in bad_errors),
                            "refusal": [e for e in bad_errors if reason in e][:1] or bad_errors[:2],
                            "handled_accepted": not good_errors, "handled_errors": good_errors,
                            "handling": good["verdict"] + (" + " + ", ".join(sorted({c.get('status', 'asserted') for c in good.get('claims', [])}))
                                                           if good.get("claims") else "")})
        # Selection demotes a duplicate of completed work
        q = {"items": [{"id": "D1", "status": "open", "question": "Is close-game run-share preference stable season to season under the same head coach?",
                        "pillar": "teams", "value": 3, "feasibility": 3, "urgency": 3},
                       {"id": "D2", "status": "open", "question": "Does tempo persist after a coaching change?",
                        "pillar": "schemes", "value": 1, "feasibility": 1, "urgency": 1}]}
        order = T.select(q)
        results.append({"case": "duplicate demoted in selection", "mishandled_refused": order[0][0]["id"] == "D2"
                        and order[1][1] == "C-PRIOR", "handled_accepted": True, "handling": "D1 ranked last as duplicate of C-PRIOR"})
        # Reviewer independence
        T.CYCLES, T.REVIEWS, T.QUARANTINE = Path(tmp), Path(tmp) / "r", Path(tmp) / "q"
        T._dump(T.CYCLES / "C-OWN.json", {"cycle_id": "C-OWN", "researcher_session": "cse_A", "status": "researcher_finding"})
        self_review = T.review("C-OWN", {"reviewer_session": "cse_A", "outcome": "upheld", "checks": ["re-ran"]})
        other = T.review("C-OWN", {"reviewer_session": "cse_B", "outcome": "rejected", "checks": ["re-ran: differs"],
                                   "corrections": ["figure did not reproduce"]})
        results.append({"case": "self-review refused; independent rejection quarantines", "mishandled_refused":
                        any("independence" in e for e in self_review), "handled_accepted": not other
                        and (Path(tmp) / "q" / "C-OWN.json").exists()
                        and json.loads((T.CYCLES / "C-OWN.json").read_text())["status"] == "quarantined",
                        "handling": "quarantined; original kept"})
    # Governance tampering: pinned to the empty tree, every governance file counts as changed, so preflight must refuse
    tamper = T.preflight("4b825dc642cb6eb9a060e54bf8d69288fbee4904")
    results.append({"case": "governance changed after the pinned commit", "mishandled_refused": bool(tamper),
                    "handled_accepted": True, "handling": "preflight refuses; cycle escalates", "refusal": tamper[:1]})
    return results


if __name__ == "__main__":
    out = run()
    path = T.AUTO / "acceptance" / "results.json"
    T._dump(path, {"generated_at": datetime.now(timezone.utc).isoformat(), "cases": out,
                   "all_passed": all(r["mishandled_refused"] and r["handled_accepted"] for r in out)})
    for r in out:
        print(("PASS " if r["mishandled_refused"] and r["handled_accepted"] else "FAIL ") + r["case"],
              "" if r["handled_accepted"] else r.get("handled_errors"))
    sys.exit(0 if all(r["mishandled_refused"] and r["handled_accepted"] for r in out) else 1)
