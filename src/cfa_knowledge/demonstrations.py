"""Multi-department explanations (ninth pass): one program's numbers read through the expertise departments.

Every explanation has three layers and keeps them apart:
  statistical indicators   - the program's team-level values and national percentiles (measured, from the catalog);
  national evidence        - what the registered studies found about how those indicators relate and persist (measured);
  football reading         - which concepts, positions and decisions the numbers are consistent with (expertise, not
                             observed for this team). The tactical layer is always labelled unverified for the program:
                             schemes, coverages, techniques and coaching intent need charting or film.
"""
from __future__ import annotations

from . import expertise
from .identity import cfa_id

LENSES = [
    {"id": "run-defense", "title": "Run defense", "question": "How well does the defense stop the run, and what could explain it?",
     "indicators": ["rush_ypc_allowed", "def_havoc_front_seven", "tfl_per_game", "def_success_rate"],
     "expertise": ["def/run-fit-basics", "def/tite-front-structure", "pos/nose-tackle", "pos/linebacker-mike", "def/two-gap-vs-one-gap",
                   "coach/continuity"],
     "studies": [("run-defense-indicators", "front_seven_havoc_vs_rush_ypc_allowed", "Front-seven havoc vs rushing yards per carry allowed")],
     "strong": "Strong numbers are consistent with interior linemen controlling gaps and linebackers fitting cleanly",
     "weak": "Weak numbers are consistent with missed fits, linemen displaced from gaps or a light box",
     "unknown": "Which front, fit system, box count or players produced these numbers"},
    {"id": "pass-protection", "title": "Pass protection and the passing game",
     "question": "Does the offense keep the quarterback clean, and does it pass efficiently?",
     "indicators": ["sack_rate_allowed", "off_havoc_allowed", "pass_ypa", "interception_rate_thrown"],
     "expertise": ["off/protection-half-slide", "off/protection-identification", "off/qb-timing-and-drops", "pos/tackle", "pos/center",
                   "off/adj-vs-pressure"],
     "studies": [("pass-protection-patterns", "sack_rate_allowed_vs_havoc_allowed", "Sack rate allowed vs havoc allowed")],
     "strong": "Low sack and disruption rates are consistent with sound protection calls, a quick passing game or a quarterback who "
               "avoids pressure",
     "weak": "High rates are consistent with protection breakdowns, a quarterback holding the ball or receivers not separating",
     "unknown": "Pressure rate, time to throw, protection schemes and individual blocking (not in the catalog)"},
    {"id": "offensive-identity", "title": "Offensive efficiency and explosiveness",
     "question": "Does the offense move the ball steadily, create big plays, and finish drives?",
     "indicators": ["off_success_rate", "off_explosiveness", "off_points_per_opportunity", "rush_ypc", "offensive_plays_per_game"],
     "expertise": ["off/situ-standard-passing-downs", "off/complementary-structure", "off/situ-red-zone", "off/philosophy-tempo",
                   "pos/quarterback", "coach/philosophy-identity"],
     "studies": [("indicator-persistence", None, "Year-to-year persistence of offensive measures")],
     "strong": "High success rates are consistent with an offense that stays on schedule; finishing efficiency adds red-zone execution",
     "weak": "Low success rates with high explosiveness are consistent with a boom-or-bust offense; the opposite with a methodical one",
     "unknown": "The offensive system, play-calling and personnel groupings (not observed)"},
    {"id": "workload", "title": "Complementary football and workload",
     "question": "How do the offense's pace and efficiency shape what the defense has to handle?",
     "indicators": ["offensive_plays_per_game", "defensive_plays_per_game", "possession_share", "def_success_rate"],
     "expertise": ["coach/philosophy-complementary", "def/defensive-workload", "off/possession-and-variance", "def/vs-tempo"],
     "studies": [("offense-efficiency-and-defensive-workload", "offensive_tempo_vs_defensive_plays_per_game",
                  "Offensive tempo vs plays the defense faces")],
     "strong": "A high possession share is consistent with a ball-control offense that shortens games and protects its defense",
     "weak": "A low possession share with many defensive plays is consistent with an up-tempo offense or a defense that allows long drives",
     "unknown": "Whether tempo was a deliberate choice; play counts mix pace, efficiency and turnovers"},
    {"id": "roster-development", "title": "Roster construction and development",
     "question": "How experienced and talented is the roster, and how is it being built?",
     "indicators": ["returning_production", "four_class_talent", "portal_net"],
     "expertise": ["coach/roster-construction", "coach/develop-vs-acquire", "rec/portal-strategy", "rec/development-pipeline",
                   "rec/blue-chip-ratio", "rec/house-settlement"],
     "studies": [("returning-production-by-unit", None, "Returning production by unit vs change in the matching unit"),
                 ("blue-chip-vs-four-class", "pearson", "Blue-chip ratio vs four-class talent")],
     "strong": "High returning production and talent are consistent with continuity and a deep pipeline",
     "weak": "Low returning production with a positive portal balance is consistent with rebuilding through transfers",
     "unknown": "Which players returned, how they developed, and the quality of transfers (person-level data excluded)"},
    {"id": "special-teams", "title": "Special teams and field position",
     "question": "Does the third phase help or hurt field position?",
     "indicators": ["off_field_position", "def_field_position", "kick_return_average", "punt_return_average_allowed"],
     "expertise": ["st/field-position-value", "st/punt-formations", "st/kickoff-strategy", "pos/returner", "pos/gunner",
                   "st/third-phase-coaching"],
     "studies": [("indicator-persistence", None, "Return averages persist weakly year to year")],
     "strong": "Good starting field position is consistent with effective coverage, returns and turnovers",
     "weak": "Poor field position is consistent with coverage problems, a weak return game or turnovers deep in its own end",
     "unknown": "Kicking accuracy by distance, punt distance and hang time (not in the catalog)"},
]


def _band(p):
    if p is None:
        return "no national comparison"
    return "top fifth" if p >= 80 else "above average" if p >= 60 else "middle" if p >= 40 else "below average" if p >= 20 else "bottom fifth"


def _study_value(catalog, key, field):
    for kind in ("finding", "null_result"):
        r = catalog.resolve(cfa_id(kind, "investigations/" + key))
        if r["available"]:
            res = (r["payload"].get("result") or {})
            v = res.get(field) if field else None
            return {"study": key, "record_id": r["record_id"], "kind": kind,
                    "statement": res.get("practical_importance"), "value": v.get("r") if isinstance(v, dict) else v}
    return {"study": key, "record_id": None, "kind": None, "statement": "Study not yet run in this catalog.", "value": None}


def explain(catalog, ctx, tid, season, fbs, entries=None):
    """Every lens for one program and season."""
    entries = entries or {e["id"]: (d, e) for d, e in expertise.entries()}
    out = []
    for lens in LENSES:
        prof = expertise.profile(ctx, tid, season, lens["indicators"], fbs)
        measured = [p for p in prof.values() if p["percentile"] is not None]
        mean_pct = round(sum(p["percentile"] for p in measured) / len(measured)) if measured else None
        depts = []
        for eid in lens["expertise"]:
            d, e = entries[eid]
            depts.append({"department": d, "id": eid, "title": e["title"], "definition": e["definition"],
                          "record_id": expertise.record_id(e)})
        level = 50 if mean_pct is None else mean_pct
        reading = (lens["strong"] if level >= 60 else lens["weak"] if level <= 40
                   else "Middle-of-the-pack numbers do not point clearly in either direction") + "."
        out.append({
            "id": lens["id"], "title": lens["title"], "question": lens["question"], "season": season,
            "statistical_indicators": {"kind": "derived_statistic", "values": prof,
                                       "summary": None if mean_pct is None else f"Average national percentile {mean_pct} ({_band(mean_pct)})."},
            "national_evidence": {"kind": "analytical_conclusion",
                                  "studies": [{**_study_value(catalog, k, f), "label": label} for k, f, label in lens["studies"]]},
            "football_reading": {"kind": "expertise", "verified_for_program": False, "departments": sorted({d["department"] for d in depts}),
                                 "concepts": depts, "reading": reading,
                                 "caution": "Expertise describes what such numbers are consistent with in general; it is not an "
                                            "observation of this program's scheme, technique or decisions."},
            "unknown": lens["unknown"] + " - unknown until permitted charting, film or official sources are filed."})
    return out


def lens_catalog():
    """Lens definitions for the Research destination (no team data)."""
    return [{k: lens[k] for k in ("id", "title", "question", "indicators", "expertise", "unknown")} for lens in LENSES]


def validate():
    ids = {e["id"] for _, e in expertise.entries()}
    problems = []
    for lens in LENSES:
        problems += [f"{lens['id']} unknown expertise {e}" for e in lens["expertise"] if e not in ids]
        problems += [f"{lens['id']} unknown indicator {i}" for i in lens["indicators"] if i not in expertise.INDICATORS]
        depts = {d for d, e in expertise.entries() if e["id"] in lens["expertise"]}
        if len(depts) < 2:
            problems.append(f"{lens['id']} draws on fewer than two departments")
    return problems
