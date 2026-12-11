"""Research cycle (H-01, H-06, H-08, H-09, H-12): register, run, re-run and version every study from catalog records.

Each study is filed as question -> study run -> finding or null result. When new seasons are filed the registered
studies run again; a result that differs is filed as a new version of the same record, linked to the version it
supersedes, with the difference stated. A run that raises an error is filed as a failed run, never dropped. Accountability
evaluations are filed as study runs linked to the exact forecasts they score.
"""
import json
import traceback

from .identity import cfa_id

RESPONSIBLE = "Project owner (study steward role; no individual assigned)"
PROTOCOL_KEY = "v10-research/protocol"
SEEDING = {"seed": 2026, "resamples": 2000}  # the resampling settings every registered study uses


def _registration(r):
    reg = (r.get("protocol") or {}).get("registration") or {}
    return reg.get("type") or r.get("registration") or "exploratory"


def _put(imp, envelope):
    """File, or re-file as a new version. Returns (outcome, previous_version, previous_payload)."""
    current = imp.catalog.resolve(envelope["record_id"])
    if current["available"]:
        if current["payload"] == envelope["payload"]:
            imp.versions[envelope["record_id"]] = current["version"]
            return "unchanged", current["version"], current["payload"]
        envelope["expected_version"] = current["version"]
        envelope.setdefault("links", []).append({"predicate": "supersedes", "target": envelope["record_id"],
                                                 "version": current["version"], "dependency": False})
        imp.file(envelope)
        return "new version", current["version"], current["payload"]
    imp.file(envelope)
    return "filed", None, None


def _difference(old, new):
    """Fields of the result that changed between two versions (scalars and short lists only)."""
    out = {}
    for k in sorted(set(old or {}) | set(new or {}), key=str):
        a, b = (old or {}).get(k), (new or {}).get(k)
        if a == b:
            continue
        if isinstance(a, dict) or isinstance(b, dict):
            out[k] = {"changed_fields": sorted((str(f) for f in set(a or {}) | set(b or {}) if (a or {}).get(f) != (b or {}).get(f)))}
        else:
            out[k] = {"before": a, "after": b}
    return out


def file_study(imp, r, cycle, depends_on=(), reason="initial registration", extra_run=None):
    """File one study result (H-08 registry fields, H-09 registration label, H-01 versioning). Returns a summary row."""
    base = "investigations/" + r["key"]
    q = cfa_id("question", base)
    protocol = cfa_id("protocol", PROTOCOL_KEY)
    facets = {"subject": ["research", "investigation"], "discipline": ["Institutional Research"]}
    _put(imp, {"record_id": q, "kind": "question", "title": r["question"][:140], "source_ids": ["cfa-research"],
               "payload": {"question": r["question"], "status": "investigated", "origin": "cross-cabinet investigation"},
               "facets": facets, "epistemic": "unresolved_question", "verification": "registered", "provenance": "derived"})
    registry = {"responsible": RESPONSIBLE, "depends_on": sorted(set(depends_on) | set(r["inputs"].get("by_cabinet", {}))),
                "registration": _registration(r), "status": "completed"}
    run = cfa_id("study_run", base)
    _put(imp, {"record_id": run, "kind": "study_run", "title": f"Investigation run: {r['key'].replace('-', ' ')}",
               "source_ids": ["cfa-research"],
               "payload": {"method": r["method"], "inputs": r["inputs"], "relation": r.get("relation", "original study"),
                           "protocol": r.get("protocol"), "registry": registry, "cycle": cycle, "reason": reason,
                           "reproduce": "PYTHONPATH=src python -m cfa_knowledge.research_cycle --root <catalog>", **(extra_run or {})},
               "facets": facets, "epistemic": "derived_statistic", "verification": "registered", "provenance": "derived",
               "links": [imp.link("derived_from", q), imp.link("uses_methodology", protocol)]})
    kind = "finding" if r["supported"] else "null_result"
    other = "null_result" if r["supported"] else "finding"
    result_id, other_id = cfa_id(kind, base), cfa_id(other, base)
    payload = {"question": r["question"], "result": r["result"], "conclusion": "supported" if r["supported"] else "not supported",
               "registration": registry["registration"], "contradictions": r["contradictions"], "limitations": r["limitations"],
               "predictive_implication": ("Possible input for a future registered challenger study only. The protected "
                                          "prediction engine is not changed."), "inputs": r["inputs"],
               **({"implication_basis": r["implication_basis"]} if "implication_basis" in r else {})}
    links = [imp.link("derived_from", run)]
    prior = imp.catalog.resolve(other_id)
    flipped = prior["available"] and prior["payload"].get("status") != "superseded"
    if flipped:  # the verdict changed kind: link the new verdict to the old one, then mark the old one superseded
        links.append(imp.link("supersedes", other_id))
    outcome, old_version, old_payload = _put(imp, {"record_id": result_id, "kind": kind,
                                                   "title": ("Finding: " if r["supported"] else "Null result: ") + r["key"].replace("-", " "),
                                                   "source_ids": ["cfa-research"], "payload": payload, "facets": facets,
                                                   "epistemic": "analytical_conclusion", "verification": "registered",
                                                   "provenance": "derived", "links": links})
    if flipped:
        _put(imp, {"record_id": other_id, "kind": other, "title": prior["title"], "source_ids": ["cfa-research"],
                   "payload": {**prior["payload"], "status": "superseded", "superseded_by": result_id, "superseded_in_cycle": cycle},
                   "facets": facets, "epistemic": "analytical_conclusion", "verification": "registered", "provenance": "derived",
                   "links": [imp.link("derived_from", run)]})
        outcome = "verdict changed"
        old_payload = prior["payload"]
    return {"key": r["key"], "kind": kind, "outcome": outcome, "previous_version": old_version,
            "difference": _difference((old_payload or {}).get("result"), r["result"]) if old_payload else {},
            "registration": registry["registration"], "result": r["result"], "inputs": r["inputs"]["by_cabinet"],
            "relation": r.get("relation", "original study")}


def file_failed(imp, key, error, cycle, reason):
    """H-12: a run that raised is kept as a failed study run with its error; no verdict is filed for it."""
    run = cfa_id("study_run", "investigations/" + key)
    _put(imp, {"record_id": run, "kind": "study_run", "title": f"Investigation run (failed): {key.replace('-', ' ')}",
               "source_ids": ["cfa-research"],
               "payload": {"registry": {"responsible": RESPONSIBLE, "status": "failed"}, "cycle": cycle, "reason": reason,
                           "error": {"type": type(error).__name__, "message": str(error)[:500],
                                     "trace_tail": traceback.format_exception(error)[-1][:500]}},
               "facets": {"subject": ["research", "investigation", "failed run"], "discipline": ["Institutional Research"]},
               "epistemic": "derived_statistic", "verification": "registered", "provenance": "derived"})
    return {"key": key, "kind": "failed", "outcome": "failed", "error": f"{type(error).__name__}: {error}"[:300]}


def run_studies(imp, studies, cycle, reason, depends_on=()):
    rows = []
    for study in studies:
        key = getattr(study, "__name__", "study").replace("_", "-")
        try:
            r = study(imp.catalog)
        except Exception as error:  # noqa: BLE001 - H-12 files every failure, it never hides one
            rows.append(file_failed(imp, key, error, cycle, reason))
            continue
        if r.get("blocked"):  # the data a study needs is absent: keep it as a blocked question, never a null result
            _put(imp, {"record_id": cfa_id("question", "investigations/" + r["key"]), "kind": "question", "title": r["question"][:140],
                       "source_ids": ["cfa-research"],
                       "payload": {"question": r["question"], "status": "blocked: required data not in the catalog",
                                   "data_requirement": r["limitations"][0], "cycle": cycle},
                       "facets": {"subject": ["research", "investigation", "blocked"], "discipline": ["Institutional Research"]},
                       "epistemic": "unresolved_question", "verification": "registered", "provenance": "derived"})
            rows.append({"key": r["key"], "kind": "blocked", "outcome": "blocked", "requirement": r["limitations"][0]})
            continue
        rows.append(file_study(imp, r, cycle, depends_on, reason, extra_run=SEEDING))
    return rows


def answer_blocked(imp, rows, blocked, cycle):
    """A blocked question whose data has since been filed is re-filed as answered, linked to its verdict."""
    done = {r["key"]: r for r in rows if r["kind"] in ("finding", "null_result")}
    answered = []
    for b in blocked:
        r = done.get(b["key"])
        if not r:
            continue
        q = cfa_id("question", "investigations/" + b["key"])
        verdict = cfa_id(r["kind"], "investigations/" + b["key"])
        current = imp.catalog.resolve(q)
        _put(imp, {"record_id": q, "kind": "question", "title": b["question"][:140], "source_ids": ["cfa-research"],
                   "payload": {"question": b["question"], "topic": b["topic"], "status": "answered after data acquisition",
                               "previous_status": (current["payload"] or {}).get("status") if current["available"] else None,
                               "previous_data_requirement": b["requirement"], "answered_in_cycle": cycle,
                               "answered_by": verdict, "origin": "owner priority topic (fifth pass)"},
                   "facets": {"subject": ["research", "investigation"], "discipline": ["Institutional Research"]},
                   "epistemic": "unresolved_question", "verification": "registered", "provenance": "derived",
                   "links": [imp.link("related_to", verdict)]})
        answered.append(b["key"])
    return answered


# ------------------------------------------------------------------------------------- H-06 accountability as studies
def _score(s):
    hits = [x["hit"] for x in s if x["hit"] is not None]
    return {"forecasts_scored": len(s), "straight_up_hit_rate": round(sum(hits) / len(hits), 4) if hits else None,
            "brier_score": round(sum(x["brier"] for x in s) / len(s), 4) if s else None,
            "margin_mae_points": round(sum(x["abs_error"] for x in s) / len(s), 3) if s else None}


def accountability_study(imp, cycle):
    """Score every authentic archived pregame forecast against its completed game, from catalog records alone."""
    groups = {}
    fbs = {(m["payload"].get("team_id") or m["payload"].get("program_id"), m["payload"].get("season"))
           for m in imp.catalog.current(["membership"]) if m["payload"].get("level") == "FBS"}
    for f in imp.catalog.current(["forecast"]):
        p = f["payload"]
        if not p.get("game_id"):
            continue
        mode = p["archive_mode"]
        if mode.startswith("recorded after kickoff"):
            continue  # never scored as a pregame forecast (library audit: forecast chronology)
        game = imp.catalog.resolve(p["game_id"])
        g = game["payload"] if game["available"] else {}
        bucket = groups.setdefault((p["model"], mode), {"scored": [], "unscored": 0, "mismatched": 0, "refs": []})
        if g and (p.get("home_id"), p.get("away_id")) != (g.get("home_id"), g.get("away_id")):
            # Production rule (pipeline: forecast teams must match the game). The provider re-paired these fixtures after
            # the forecast was issued; the forecast is kept unchanged and is not scored against a different matchup.
            bucket["mismatched"] += 1
            continue
        if not g.get("completed") or g.get("home_score") is None:
            bucket["unscored"] += 1
            continue
        margin = g["home_score"] - g["away_score"]
        prob = p["home_win_probability"]
        won = 1.0 if margin > 0 else 0.0 if margin < 0 else 0.5
        hit = (p["home_margin"] > 0) == (margin > 0) if margin != 0 else None
        both_fbs = all((t, g.get("season")) in fbs for t in (g.get("home_id"), g.get("away_id")))
        bucket["scored"].append({"hit": hit, "brier": (prob - won) ** 2, "abs_error": abs(p["home_margin"] - margin), "fbs": both_fbs})
        bucket["refs"].append((f["record_id"], f["version"], game["record_id"], game["version"]))
    rows = []
    for (model, mode), b in sorted(groups.items()):
        authentic = mode.startswith("archived")
        result = {"unscored_not_completed": b["unscored"], "unscored_teams_differ_from_game": b["mismatched"],
                  **_score(b["scored"]),
                  "fbs_vs_fbs": _score([x for x in b["scored"] if x["fbs"]]),
                  "involving_non_fbs": _score([x for x in b["scored"] if not x["fbs"]]),
                  "forecast_label": ("authentic archived pregame forecast (issued before kickoff, append-only archive)" if authentic
                                     else "currently published forecast (not yet an archived pregame record)")}
        key = f"accountability-{model}-{'archived' if authentic else 'published'}"
        base = "accountability/" + key
        run = cfa_id("study_run", base)
        links = [{"predicate": "evaluated_against", "target": fid, "version": fv, "dependency": False} for fid, fv, _, _ in b["refs"]]
        links += [{"predicate": "related_to", "target": gid, "version": gv, "dependency": False} for _, _, gid, gv in b["refs"]]
        envelope = {"record_id": run, "kind": "study_run", "title": f"Accountability evaluation: {model} ({result['forecast_label'].split(' (')[0]})",
                    "source_ids": ["cfa-research"],
                    "payload": {"method": "Each forecast is paired with its completed game record; straight-up hits exclude ties, "
                                          "Brier uses the issued home-win probability, margin error uses the issued home margin.",
                                "result": result, "model": model, "archive_mode": mode, "cycle": cycle,
                                "registry": {"responsible": RESPONSIBLE, "depends_on": ["FC", "SE"], "registration": "confirmatory",
                                             "status": "completed"},
                                "reproduce": "PYTHONPATH=src python -m cfa_knowledge.research_cycle --root <catalog>",
                                "retrospective_note": "Retrospective backtests (historical forecast accuracy 2022-2025) are separate "
                                                      "accountability results and are never labelled as authentic pregame forecasts."},
                    "facets": {"subject": ["research", "accountability"], "discipline": ["Institutional Research"]},
                    "epistemic": "derived_statistic", "verification": "registered", "provenance": "derived", "links": links}
        outcome, *_ = _put(imp, envelope)
        rows.append({"key": key, "kind": "accountability", "outcome": outcome, "result": result, "forecasts_linked": len(b["refs"])})
    return rows


# ------------------------------------------------------------------------------------------------ the full cycle
def rerun(imp, reason, cycle=2):
    """H-01: re-run every registered study after new seasons are filed, then run the newly registered studies."""
    from .investigations import STUDIES as BASE
    from .priority_studies import BLOCKED, STUDIES as PRIORITY
    from .sixth_studies import STUDIES as SIXTH
    from .seventh_studies import STUDIES as SEVENTH, link_principles
    from .eighth_studies import STUDIES as EIGHTH
    from .ninth_studies import STUDIES as NINTH
    from .tenth_studies import STUDIES as TENTH
    rows = run_studies(imp, BASE + PRIORITY + SIXTH + SEVENTH + EIGHTH + NINTH + TENTH, cycle, reason)
    answered = answer_blocked(imp, rows, BLOCKED, cycle)
    principles = link_principles(imp, rows)
    accountability = accountability_study(imp, cycle)
    report = {"cycle": cycle, "reason": reason, "studies": rows, "answered_blocked_questions": answered, "principles": principles,
              "accountability": accountability,
              "outcomes": {o: sum(1 for r in rows if r["outcome"] == o) for o in sorted({r["outcome"] for r in rows})}}
    receipt = cfa_id("run_receipt", f"research-cycle/{cycle}")
    _put(imp, {"record_id": receipt, "kind": "run_receipt", "title": f"Research cycle {cycle}", "source_ids": ["cfa-research"],
               "payload": {"cycle": cycle, "reason": reason, "outcomes": report["outcomes"],
                           "studies": [{k: r.get(k) for k in ("key", "kind", "outcome", "previous_version", "difference", "error")}
                                       for r in rows],
                           "answered_blocked_questions": answered,
                           "accountability": [{k: a[k] for k in ("key", "outcome", "forecasts_linked")} for a in accountability]},
               "facets": {"subject": ["research", "run-receipt"]}, "epistemic": "derived_statistic", "verification": "registered",
               "provenance": "derived"})
    return report


def main(argv=None):
    """Print every registered study's verdict from a catalog without filing anything."""
    import argparse
    from .__main__ import open_catalog
    from .investigations import STUDIES as BASE
    from .priority_studies import STUDIES as PRIORITY
    from .sixth_studies import STUDIES as SIXTH
    from .seventh_studies import STUDIES as SEVENTH
    from .eighth_studies import STUDIES as EIGHTH
    from .ninth_studies import STUDIES as NINTH
    from .tenth_studies import STUDIES as TENTH
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default="build/knowledge")
    catalog = open_catalog(ap.parse_args(argv).root)
    for study in BASE + PRIORITY + SIXTH + SEVENTH + EIGHTH + NINTH + TENTH:
        r = study(catalog)
        print(json.dumps({"key": r["key"], "supported": r["supported"], "registration": _registration(r),
                          "result": {k: v for k, v in r["result"].items() if not isinstance(v, (dict, list)) or k == "interval_95"}},
                         default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
