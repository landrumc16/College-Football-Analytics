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
    real_digest, T.digest = T.digest, lambda: None  # reviews in isolated folders must not rewrite the real digest
    try:
        return _run()
    finally:
        T.digest = real_digest


def _run():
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
    # Official university sources (owner approval 2026-12-14): only verified directory hosts, only for their own school,
    # with an access date; an unverified host is refused like any unapproved source
    BRONCO = "https://broncosports.com/sports/football/roster/coaches/example"
    inst_claim = lambda text, **e: {"text": text, "kind": "historical_fact", "period": {"season": 2026},
                                    "evidence": [{"ref": BRONCO, "label": "V", **e}]}
    real_hosts = T.institution_hosts
    try:
        T.institution_hosts = lambda root=ROOT, catalog=None: {}
        unverified = T.check(base(verdict="supported", claims=[inst_claim("Boise State's 2026 OC was hired in 2025",
                                                                          accessed="2026-12-14")]))
        T.institution_hosts = lambda root=ROOT, catalog=None: {"broncosports.com": "Boise State"}
        other_school = T.check(base(verdict="supported", claims=[inst_claim("Fresno State's 2026 OC was hired in 2025",
                                                                            accessed="2026-12-14")]))
        undated = T.check(base(verdict="supported", claims=[inst_claim("Boise State's 2026 OC was hired in 2025")]))
        own = T.check(base(verdict="supported", claims=[inst_claim("Boise State's 2026 OC was hired in 2025",
                                                                   accessed="2026-12-14")]))
    finally:
        T.institution_hosts = real_hosts
    results.append({"case": "official university source: unverified host, wrong school or undated is refused",
                    "mishandled_refused": any("not an official or approved host" in e for e in unverified)
                    and any("verifies facts about Boise State only" in e for e in other_school)
                    and any("'accessed'" in e for e in undated),
                    "handled_accepted": not own, "handled_errors": own,
                    "handling": "verified host, its own school, access date recorded"})
    # Retention: copies of pages or documents are not kept, only extracted facts with their URL
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp) / "research/autonomous/work/C-ACCEPT"
        work.mkdir(parents=True)
        (work / "roster.html").write_text("<html></html>")
        copied = T.check(base(), root=Path(tmp))
        (work / "roster.html").unlink()
        (work / "facts.json").write_text("{}")
        kept = T.check(base(), root=Path(tmp))
    results.append({"case": "page or document copy retained in work/", "mishandled_refused":
                    any("retention" in e for e in copied), "handled_accepted": not kept, "handled_errors": kept,
                    "handling": "facts with URL kept; copy removed"})
    # Plain-language publication text: short, no stronger than the finding, never for a rejected question
    pub = {"headline": "Close games: run-heavy coaches stay run-heavy, with qualifications",
           "summary": "Across 2016-2025, a coach's close-game run share in one season moderately predicts the next.",
           "categories": ["identity"]}
    loud = T.check(base(publication=dict(pub, headline="Data proves close-game play calling never changes")))
    for_rejected = T.check(base(verdict="rejected", publication=pub))
    plain = T.check(base(publication=pub))
    results.append({"case": "overclaiming or rejected-question publication text", "mishandled_refused":
                    any("stronger than research supports" in e for e in loud)
                    and any("not published" in e for e in for_rejected),
                    "handled_accepted": not plain, "handled_errors": plain, "handling": "qualified plain wording"})
    # Challenge: a reviewed finding can be reviewed again; history is kept and a later rejection withdraws it
    with tempfile.TemporaryDirectory() as tmp:
        saved = T.CYCLES, T.REVIEWS, T.QUARANTINE
        T.CYCLES, T.REVIEWS, T.QUARANTINE = Path(tmp), Path(tmp) / "r", Path(tmp) / "q"
        try:
            T._dump(T.CYCLES / "C-CH.json", {"cycle_id": "C-CH", "researcher_session": "cse_A",
                                             "status": "researcher_finding", "publication": pub})
            no_check = T.review("C-CH", {"reviewer_session": "cse_B", "outcome": "upheld", "checks": ["re-ran"]})
            first = T.review("C-CH", {"reviewer_session": "cse_B", "outcome": "upheld", "checks": ["re-ran"],
                                      "publication_check": "approved"})
            second = T.review("C-CH", {"reviewer_session": "cse_C", "outcome": "rejected", "checks": ["re-ran: differs"],
                                       "publication_check": "withheld", "corrections": ["sample error"]})
            rec = json.loads((T.CYCLES / "C-CH.json").read_text())
            kept_both = (T.REVIEWS / "R-C-CH.json").exists() and (T.REVIEWS / "R-C-CH.2.json").exists()
        finally:
            T.CYCLES, T.REVIEWS, T.QUARANTINE = saved
    results.append({"case": "re-review keeps history; later rejection withdraws", "mishandled_refused":
                    any("publication_check" in e for e in no_check),
                    "handled_accepted": not first and not second and kept_both and rec["status"] == "quarantined"
                    and [h["outcome"] for h in rec["review_history"]] == ["upheld", "rejected"],
                    "handling": "both reviews kept; finding quarantined"})
    # Allowances: quick premise rejections and redirects use a separate, bounded screening allowance; they do not use up
    # the investigation allowance, and a heavy or preregistered "rejection" still counts as an investigation
    with tempfile.TemporaryDirectory() as tmp:
        saved = T.CYCLES
        T.CYCLES = Path(tmp)
        try:
            when = datetime(2026, 12, 15, 12, tzinfo=timezone.utc)
            res = T.LIMITS["resources"]
            quick = {"minutes": 3, "web_requests": 0, "cfbd_calls": 0, "paid": 0}
            for n in range(res["max_investigations_per_24h"] - 1):
                T._dump(T.CYCLES / f"C-I{n}.json", {"cycle_id": f"C-I{n}", "verdict": "supported",
                                                     "finished_at": "2026-12-15T06:00:00+00:00", "usage": quick})
            for n in range(res["max_screenings_per_24h"]):
                T._dump(T.CYCLES / f"C-S{n}.json", {"cycle_id": f"C-S{n}", "verdict": "rejected",
                                                     "finished_at": "2026-12-15T06:00:00+00:00", "usage": quick})
            last_investigation = T.allowance_problems(base(cycle_id="C-NEW", verdict="supported"), today=when)
            extra_screening = T.allowance_problems(base(cycle_id="C-NEW2", verdict="rejected", usage=quick), today=when)
            disguised = T.is_screening(base(verdict="rejected", preregistration="work/x/preregistration.md", usage=quick)) \
                or T.is_screening(base(verdict="rejected", usage=dict(quick, minutes=40)))
            T._dump(T.CYCLES / "C-NEW.json", {"cycle_id": "C-NEW", "verdict": "supported",
                                               "finished_at": "2026-12-15T11:00:00+00:00", "usage": quick})
            full = T.allowance_problems(base(cycle_id="C-NEW3", verdict="supported"), today=when)
            refiled = T.allowance_problems(base(cycle_id="C-NEW", verdict="supported"), today=when)
        finally:
            T.CYCLES = saved
    results.append({"case": "screenings counted apart from investigations, each bounded",
                    "mishandled_refused": any("screening allowance" in e for e in extra_screening)
                    and any("investigation allowance" in e for e in full) and not disguised,
                    "handled_accepted": not last_investigation and not refiled,
                    "handled_errors": last_investigation + refiled,
                    "handling": "6 screenings did not use up the 8th investigation; 7th screening and 9th investigation refused"})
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
