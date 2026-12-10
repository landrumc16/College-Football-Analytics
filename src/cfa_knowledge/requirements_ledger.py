"""One authoritative requirements ledger (ninth pass), reconciling the two records kept across passes one to eight.

Inputs:
  docs/knowledge/requirements-traceability.csv   104 requirements; family-level "Foundation Status" (first to fifth pass)
  data/knowledge/requirement-assessments.json     48 per-requirement assessments (fifth to eighth pass)

Rules (applied in this order; the reason is stored on every row):
  1. A per-requirement assessment is more specific and more recent than the family-level status, so it decides when present.
     feasibility "implemented"                          -> implemented
     "feasible_now"                                      -> partial (engineering remains, nothing blocks it)
     after_owner_decision / after_external_permission /
     after_reviewer, with work already filed             -> partial, remainder blocked_by the decision, permission or reviewer
     the same, where the assessment says nothing is filed -> blocked
     experimental / not_currently_viable                 -> not_started
  2. Without an assessment, "Implemented (nonproduction RC)" -> implemented; "Partially implemented" -> partial;
     "Architecture only" -> not_started.
  3. "implemented" always means implemented and tested in the nonproduction release candidate. Production activation is a
     separate owner approval and is recorded in `activation`, never folded into the status.
Ninth-pass changes are listed in NINTH and recorded on the rows they touch.
"""
from __future__ import annotations

import csv
import json
from collections import Counter

from .importers import ROOT

CSV = ROOT / "docs/knowledge/requirements-traceability.csv"
ASSESSMENTS = ROOT / "data/knowledge/requirement-assessments.json"
OUT = ROOT / "data/knowledge/requirements-ledger.json"
STATUSES = ("implemented", "partial", "blocked", "not_started")
BLOCKERS = {"after_owner_decision": "owner decision", "after_external_permission": "external permission or source",
            "after_reviewer": "named football reviewer"}
DR = {"D-01": "DR-11", "D-02": "DR-11", "D-03": "DR-3", "D-04": "DR-11", "D-05": "DR-6", "D-06": "DR-1", "D-07": "DR-1",
      "D-08": "DR-7", "D-10": "DR-11", "E-01": "DR-1", "E-02": "DR-1", "E-03": "DR-1", "E-04": "DR-11", "E-06": "DR-9",
      "F-01": "DR-1", "F-02": "DR-2", "F-03": "DR-2", "F-05": "DR-1", "F-06": "DR-1", "F-07": "DR-1", "F-08": "DR-1",
      "F-09": "DR-2", "F-10": "DR-2", "F-11": "DR-2", "F-12": "DR-1", "G-01": "DR-5", "G-02": "DR-5", "G-03": "DR-5",
      "G-04": "DR-5", "H-02": "DR-11", "H-03": "DR-6", "H-04": "DR-7", "H-07": "DR-1", "H-11": "DR-4"}
EXPERTISE = "data/knowledge/expertise/*.json; src/cfa_knowledge/expertise.py"
NINTH = {
    "D-01": "Offense department: 67 entries in nine topics (systems, formations and personnel, run and pass concepts, protection, "
            "quarterback reads, motion/tempo/play action, situational football, adjustments), each linked to the catalog "
            "indicators that bear on it (" + EXPERTISE + ").",
    "D-02": "Defense department: 53 entries in eight topics (fronts and personnel, coverages, pressures, run fits, pattern "
            "matching, disguise and rotation, philosophy, responses to offenses) with indicator links.",
    "D-03": "Special teams department: 19 entries (kickoffs, punting, field goals, returns, strategy, rules with dates).",
    "D-04": "Offense and defense entries name their counters in both directions; run-defense, pass-protection and workload "
            "studies connect the interactions to team indicators (src/cfa_knowledge/ninth_studies.py).",
    "D-05": "Position rubrics for 23 positions across offense, defense and special teams: responsibilities, techniques, physical "
            "profile, evaluation, development and interactions.",
    "D-06": "Coaching department: philosophy, innovations, program construction, development and game management entries.",
    "D-07": "Coaching trees filed as public-record entries with sources (Saban, Walsh, Air Raid lineage); individual lineages "
            "beyond public record remain DR-1.",
    "E-05": "Indicator persistence study: year-to-year stability and next-season value of all 42 catalog indicators.",
    "F-03": "Blue-chip ratio versus four-class talent reconciled (Spearman 0.92; four-class explains slightly more of ratings).",
    "H-02": "Scheme intelligence: six expertise departments with statistical indicators kept separate from unverified "
            "tactical readings; multi-department explanations on every program file (src/cfa_knowledge/demonstrations.py).",
    "H-05": "Program files gain six multi-department explanations (run defense, protection, offensive identity, workload, "
            "roster, special teams).",
    "H-07": "Recruiting and talent department (19 entries) and the blue-chip reconciliation study.",
    "H-09": "Six ninth-pass studies registered and filed; weak or null results kept (workload association below the practical "
            "threshold).",
}


TENTH = {
    "D-01": "35 deep concept profiles (nine aspects each: purpose, responsibilities, strengths, weaknesses, situations, opposing "
            "systems, countermeasures, statistical indicators, evaluation and predictive implications).",
    "D-04": "Havoc-matchup interaction measured at game level (study havoc-matchup-residual).",
    "D-06": "Coaching-statement evidence class with intake rules (src/cfa_knowledge/coaching_intelligence.py).",
    "E-03": "Coaching tenure counted per program season; tenure dose-response study.",
    "E-06": "Controlled preseason challenger experiment with identical information cutoffs; no promotion.",
    "F-12": "Team-level talent conversion with coaching-continuity controls (coaching-tenure-dose).",
    "G-03": "Coaching-statement intake built; candidate source types identified; nothing filed pending terms review.",
    "H-02": "Five evidence classes on every program file; scheme claims from statistics alone are refused by check_claim.",
    "H-05": "Program files carry an evidence-class dossier (facts, statements, indicators, observations, interpretations).",
    "H-09": "Five tenth-pass studies registered (coaching tenure, balanced vs lopsided, opponent adjustment, havoc matchups, "
            "preseason challenger).",
}


CLOSURE = {
    "E-06": "Owner decision DR-11: one bounded learning cycle demonstrated end to end and filed (learning_cycle.py); seven "
            "research hosts approved with per-host source-use records; recurring discovery stays disabled.",
    "F-05": "Owner decision: restricted person-level acquisition deferred; player and coaching intelligence remain permanent "
            "objectives.",
    "F-08": "Owner decision: unsupported data declined; unknown stays unknown.",
    "F-10": "Owner decision: permitted aggregate counts approved; waits on a reachable permitted source.",
    "G-01": "Owner decision: public research, independent knowledge and practical references approved; reproduction and "
            "redistribution prohibited.",
    "H-09": "Owner decision DR-12: confirmatory challenger research approved; no model promotion.",
    "H-11": "Owner decision DR-13: Stage 2 activation deferred pending final readiness approval.",
}


def _assessments():
    return {a["id"]: a for a in json.loads(ASSESSMENTS.read_bytes())["assessments"]}


def classify(row, assessment):
    fam = row["Foundation Status"]
    if assessment:
        f = assessment["feasibility"]
        if f == "implemented":
            return "implemented", None, "assessment: implemented"
        if f == "feasible_now":
            return "partial", None, "assessment: feasible now (engineering remains)"
        if f in BLOCKERS:
            if assessment["current_implementation"].lower().startswith("nothing"):
                return "blocked", BLOCKERS[f], f"assessment: {f}; nothing filed yet"
            return "partial", BLOCKERS[f], f"assessment: {f}; filed work exists, remainder blocked"
        return "not_started", None, f"assessment: {f}"
    if fam == "Implemented (nonproduction RC)":
        return "implemented", None, "family status: implemented (nonproduction RC)"
    if fam == "Partially implemented":
        return "partial", None, "family status: partially implemented"
    return "not_started", None, "family status: architecture only"


def build():
    rows = list(csv.DictReader(CSV.open(newline="")))
    assess = _assessments()
    ledger = []
    for r in rows:
        a = assess.get(r["ID"])
        status, blocker, rule = classify(r, a)
        family = r["Foundation Status"]
        disagreement = None
        level = {"Implemented (nonproduction RC)": "implemented", "Partially implemented": "partial"}.get(family, "not_started")
        if a and status != level and not (status == "blocked" and level == "not_started"):
            disagreement = f"family status '{family}' superseded by the per-requirement assessment"
        ledger.append({
            "id": r["ID"], "requirement": r["Requirement"], "classification": r["Classification"], "status": status,
            "blocked_by": blocker, "decision": DR.get(r["ID"]) if blocker else None, "rule": rule,
            "reconciled": disagreement,
            "done": (a or {}).get("current_implementation") or r["Foundation Evidence"],
            "remaining": (a or {}).get("next_action") or r["Foundation Remaining Acceptance"],
            "acceptance": (a or {}).get("acceptance_criteria") or r["Acceptance Method"],
            "activation": r["Foundation Blocking Dependency"] or None,
            "ninth_pass": NINTH.get(r["ID"]), "tenth_pass": TENTH.get(r["ID"]),
            "closure": CLOSURE.get(r["ID"])})
    counts = Counter(x["status"] for x in ledger)
    return {"schema": "cfa.requirements.ledger.v1", "assessed": "2026-12-10", "authoritative": True,
            "statuses": {"implemented": "Implemented and tested in the nonproduction release candidate (production activation "
                                        "is separate; see activation)",
                         "partial": "Some of the requirement is implemented and tested; the rest is listed in remaining and, "
                                    "where it applies, blocked_by",
                         "blocked": "Nothing can be filed until the named decision, permission or reviewer exists",
                         "not_started": "No implementation; experimental or not currently viable, or not yet designed"},
            "rules": __doc__.split("Rules (applied in this order; the reason is stored on every row):")[1].split("Ninth-pass")[0].strip(),
            "counts": {s: counts.get(s, 0) for s in STATUSES}, "total": len(ledger),
            "reconciled_disagreements": sum(1 for x in ledger if x["reconciled"]),
            "requirements": ledger}


def markdown(data):
    lines = ["# Requirements ledger (authoritative)", "",
             f"Assessed {data['assessed']}. One row per requirement across all passes; generated by "
             "`python -m cfa_knowledge.requirements_ledger` from the traceability matrix and the per-requirement assessments. "
             "`data/knowledge/requirements-ledger.json` is the source of truth; this page is a summary.", "",
             "| Status | Count | Meaning |", "|---|---|---|"]
    for s in STATUSES:
        lines.append(f"| {s.replace('_', ' ')} | {data['counts'][s]} | {data['statuses'][s]} |")
    lines += ["", f"{data['reconciled_disagreements']} rows had a family-level status that disagreed with a later per-requirement "
              "assessment; the assessment decides and the row records it.", "",
              "| ID | Requirement | Status | Blocked by | Decision | Changed in passes 9-10 / closure |", "|---|---|---|---|---|---|"]
    for r in data["requirements"]:
        lines.append(f"| {r['id']} | {r['requirement']} | {r['status'].replace('_', ' ')} | {r['blocked_by'] or ''} | "
                     f"{r['decision'] or ''} | {', '.join(k for k, v in (('9', r['ninth_pass']), ('10', r['tenth_pass']), ('closure', r['closure'])) if v)} |")
    lines += ["", "## Owner decisions recorded at foundational closure (2026-12-10)", ""]
    lines += [f"- **{r['id']} {r['requirement']}**: {r['closure']}" for r in data["requirements"] if r["closure"]]
    return "\n".join(lines) + "\n"


def main():
    data = build()
    OUT.write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n")
    (ROOT / "docs/knowledge/REQUIREMENTS-LEDGER.md").write_text(markdown(data))
    print(json.dumps({"counts": data["counts"], "reconciled": data["reconciled_disagreements"]}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
