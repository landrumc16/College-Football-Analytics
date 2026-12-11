"""Program and coaching intelligence (tenth pass): five evidence classes, kept apart in every program file.

1. Established public facts: membership, records, rankings, and team-level coaching continuity (who coached is a fact;
   coaches are not named until the name decision is made).
2. Documented coaching statements: what a coach said in a public, attributable setting (press conference transcript,
   official team publication, published clinic talk). A statement records what was said, never whether it is true.
3. Statistical indicators: team-season measures from the catalog, ranked nationally.
4. Direct tactical observations: what was seen on film or in charting. None are held: they need authorized film or
   charting and a reviewer. Statistics are never promoted into this class.
5. Institutional interpretations and hypotheses: this project's research findings applied to the program, labelled as
   associations or untested hypotheses.

check_claim enforces the boundaries: a scheme or tactic may not rest on statistics alone, tactical observations need an
authorization record, statements need an attributable public source, and person-level evaluations are refused.
"""
from __future__ import annotations

import re

CLASSES = {
    "established_fact": {
        "label": "Established public facts",
        "definition": "Verifiable records: conference membership, results, poll appearances, coaching continuity.",
        "catalog": ("fact", "verified"),
        "sources": ["catalog game, membership and poll records", "official conference and school records"],
    },
    "coaching_statement": {
        "label": "Documented coaching statements",
        "definition": "What a coach said publicly, with date, setting and source. Records the statement, not its truth.",
        "catalog": ("fact", "provisional"),
        "sources": ["official press-conference transcripts (conference media days, weekly pressers)",
                    "official team publications (media and information guides, athletics news releases)",
                    "published coaching-clinic talks and coaching-association articles (free, no login)"],
    },
    "statistical_indicator": {
        "label": "Statistical indicators",
        "definition": "Team-season measures ranked against FBS. Consistent with tactics, never proof of them.",
        "catalog": ("derived_statistic", "registered"),
        "sources": ["catalog season statistics, advanced unit measures, recruiting and roster measures"],
    },
    "tactical_observation": {
        "label": "Direct tactical observations",
        "definition": "What was seen on film or in play charting by a reviewer. Requires authorized footage or charting.",
        "catalog": ("fact", "provisional"),
        "sources": ["authorized film or charting only (none held)"],
    },
    "interpretation": {
        "label": "Interpretations and hypotheses",
        "definition": "This project's research applied to the program: associations and untested hypotheses, labelled.",
        "catalog": ("hypothesis", "registered"),
        "sources": ["registered research studies in the Research section"],
    },
}
# A tactical claim: a verb of doing (runs, uses, relies on...) with a scheme noun. Measure names alone ("explosive-play rate",
# "front-seven havoc") are not claims.
SCHEME_VERBS = re.compile(r"\b(runs?|ran|uses?|employs?|relies on|is an?|built on|favou?rs?|prefers?|plays? (?:a|an|man|zone))\b",
                          re.IGNORECASE)
SCHEME_NOUNS = re.compile(r"\b(scheme|coverage|front|formation|offense|defense|air raid|spread|pro-style|option|quarters|"
                          r"cover[- ]?\d|blitz|zone|man|rpo|tempo|system)\b", re.IGNORECASE)
PERSON_WORDS = re.compile(r"\b(player|quarterback|recruit|prospect|athlete|starter)s?\b.*\b(grade|rating|evaluat|bust|"
                          r"overrated|underrated)", re.IGNORECASE)
STATEMENT_SETTINGS = {"press conference", "media day", "team publication", "clinic", "interview", "news release"}


def check_claim(claim):
    """Problems with one claim before it may be filed in a program file (empty list when it may be filed)."""
    cls, text = claim.get("class"), claim.get("statement", "")
    problems = []
    if cls not in CLASSES:
        return [f"unknown evidence class {cls}"]
    if not text or len(text) > 600:
        problems.append("statement must be 1-600 characters")
    if PERSON_WORDS.search(text):
        problems.append("person-level evaluation: not acquired or published")
    if cls == "statistical_indicator" and SCHEME_VERBS.search(text) and SCHEME_NOUNS.search(text):
        problems.append("a scheme or tactic may not be inferred from statistical indicators alone; state the measure and rank only")
    if cls == "tactical_observation" and not (claim.get("authorization") and claim.get("reviewer") and claim.get("footage")):
        problems.append("tactical observation needs an authorization record, the footage or charting reference and a reviewer")
    if cls == "coaching_statement":
        if not (claim.get("source_url", "").startswith("https://") and claim.get("date") and claim.get("speaker_role")):
            problems.append("statement needs an https source, a date and the speaker's role")
        if claim.get("setting") not in STATEMENT_SETTINGS:
            problems.append(f"setting must be one of {sorted(STATEMENT_SETTINGS)}")
        if len(re.findall(r"[\"“]", text)) and len(text) > 300:
            problems.append("summarize the statement; long quotations are not reproduced")
    if cls == "established_fact" and not claim.get("sources"):
        problems.append("a fact needs at least one source")
    if cls == "interpretation" and not (claim.get("study") or claim.get("test")):
        problems.append("an interpretation names the study it applies or the test that would check it")
    return problems


def tenure(coaching_by_season, season):
    """Seasons the current dominant coach has held the job through `season` (4 means four or more), or None."""
    by = {c["season"]: c for c in coaching_by_season}
    for k in range(4):
        c = by.get(season - k)
        if not c or not c.get("unambiguous") or c.get("same_dominant_coach_as_prior") is None:
            return 4 if k == 3 else None
        if not c["same_dominant_coach_as_prior"]:
            return k + 1
    return 4


def dossier(program, tenure_study=None):
    """The program file's contents sorted into the five evidence classes."""
    seasons = program.get("seasons", [])
    coaching = (program.get("coaching") or {}).get("by_season", [])
    latest = max((c["season"] for c in coaching), default=None)
    ten = tenure(coaching, latest) if latest else None
    s = program.get("summary") or {}
    facts = [{"statement": f"{program['team']} plays in the {program.get('conference') or 'unrecorded'} conference in {program['season']}.",
              "sources": ["membership records"]}]
    moves = [c for i, c in enumerate(program.get("conference_history", [])) if i and c[1] != program["conference_history"][i - 1][1]]
    facts += [{"statement": f"Moved to the {c[1]} in {c[0]}.", "sources": ["membership records"]} for c in moves[-3:]]
    if s.get("wins") is not None:
        facts.append({"statement": f"FBS record 2014-2025: {s['wins']}-{s['losses']} over {s['seasons_2014_2025']} seasons; "
                                   f"{s['ap_final_appearances']} final AP Top 25 appearances.", "sources": ["game and poll records"]})
    if ten:
        facts.append({"statement": (f"{latest}: first season under the program's dominant head coach." if ten == 1 else
                                    f"{latest}: at least the fourth consecutive season under the same dominant head coach."
                                    if ten == 4 else f"{latest}: season {ten} under the same dominant head coach."),
                      "sources": ["team-level coaching continuity records (coach not named)"]})
    rank = lambda x: f"{x['measure']}: ranked {x['rank']} of {x['of']} FBS teams in {x['season']}."
    indicators = [{"statement": rank(x), "direction": "strength"} for x in program.get("strengths", [])[:6]]
    indicators += [{"statement": rank(x), "direction": "weakness"} for x in program.get("weaknesses", [])[:6]]
    interpretations = []
    if program.get("coaching_association"):
        interpretations.append({"statement": program["coaching_association"]["statement"],
                                "study": program["coaching_association"]["study"], "applies": program["coaching_association"]["applies"]})
    if tenure_study and ten:
        group = tenure_study["by_tenure"].get(str(ten) if ten < 4 else "4+", {})
        if "mean_residual_points" in group:
            interpretations.append({
                "statement": (f"Nationally, programs whose coach is in season {'4 or later' if ten == 4 else ten} changed by "
                              f"{group['mean_residual_points']:+.1f} rating points beyond what prior rating and talent predict "
                              f"(95% interval {group['interval_95'][0]:+.1f} to {group['interval_95'][1]:+.1f}). A national "
                              "association, not a judgment of this coach."),
                "study": "coaching-tenure-dose", "applies": True})
    interpretations += [{"statement": h["statement"], "test": h.get("test")} for h in program.get("hypotheses", [])]
    interpretations += [{"statement": f.get("statement") or f.get("conclusion") or "", "study": f.get("study") or f.get("key")}
                        for f in program.get("findings", [])[:4] if isinstance(f, dict)]
    out = {}
    for key, meta in CLASSES.items():
        items = {"established_fact": facts, "coaching_statement": [], "statistical_indicator": indicators,
                 "tactical_observation": [], "interpretation": [i for i in interpretations if i["statement"]]}[key]
        status = {"coaching_statement": "None filed yet. Intake accepts attributable public statements from the listed sources.",
                  "tactical_observation": "None held. Requires authorized film or charting and a reviewer; statistics are never "
                                          "promoted into this class."}.get(key, f"{len(items)} item(s)")
        out[key] = {"label": meta["label"], "definition": meta["definition"], "items": items, "status": status,
                    "sources": meta["sources"]}
    return {"schema": "cfa-program-evidence-classes/1", "classes": out, "current_tenure": ten,
            "rule": "Facts, statements, indicators, observations and interpretations are kept apart; a scheme is never inferred "
                    "from statistics alone."}
