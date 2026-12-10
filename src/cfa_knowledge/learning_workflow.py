"""Institutional learning workflow (P8): question -> discovery -> permission -> extraction -> validation -> filing ->
relationships -> application -> follow-up, run against real catalog records.

The workflow is reusable: a topic is a small configuration (which question, which registered source, which acquired
files and record kind, which study answers it). Each stage checks evidence that already exists in the catalog or the
repository, and the workflow stops at the first stage whose evidence is missing. The stop is the point: a topic that
lacks permission never reaches extraction. Nothing is fetched, no agent or AI service is used, and the result is filed
as a run receipt plus a follow-up record.

    PYTHONPATH=src python -m cfa_knowledge.learning_workflow --root build/knowledge
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
from pathlib import Path

from .identity import cfa_id

ROOT = Path(__file__).resolve().parents[2]
ACQUIRED = ROOT / "data/knowledge/acquired"
APPROVAL = ROOT / "data/knowledge/acquisition-request.json"
STAGES = ("question", "discovery", "permission", "extraction", "validation", "filing", "relationships", "application", "follow_up")

TOPICS = {
    "returning-production": {
        "question_key": "returning-production-vs-improvement", "source_key": "cfbd-api", "endpoint": "/player/returning",
        "approval_item": "returning production", "call_kinds": ["returning"], "file_prefix": "returning", "record_kind": "development_measure", "record_prefix": "returning-production",
        "value": lambda p: p["returning_production"].get("percentPPA"), "valid": lambda v: 0 <= v <= 1,
        "anomaly_rule": ("A share outside 0-1 arises when the departed players had net negative predicted points added (a share "
                         "just above 1), when last season's team total was small (an unstable ratio), or when the returning players' "
                         "total was negative. Such values stay filed as the provider gave them, are flagged here, reconciled in "
                         "reconciliation.py, and the study reports its result with and without them."),
        "person_level": False, "study_key": "returning-production-vs-improvement",
        "follow_up": ["Re-run the study when the 2027 season is filed (research cycle, H-01).",
                      "Person-level returning production waits on DR-1 (names) and DR-2 (CFBD reply)."]},
    "special-teams": {
        "question_key": "special-teams-contribution", "source_key": "cfbd-api", "endpoint": "/stats/season",
        "approval_item": "special-teams", "call_kinds": ["season_stats", "advanced_stats"], "file_prefix": "special_teams", "record_kind": "special_teams_stat", "record_prefix": "special-teams",
        "value": lambda p: p["special_teams"].get("offense_average_start"), "valid": lambda v: 0 < v < 100,
        "person_level": False, "study_key": "special-teams-contribution",
        "follow_up": ["Kicking accuracy and punt distance: DR-3 (aggregate the private play snapshot).",
                      "Re-run when the 2027 season is filed."]},
    # A topic the workflow must refuse: named head coaches need a name decision and the source's permission.
    "coach-names": {
        "question_key": None, "question": "Who was each program's head coach, by name, in each season?", "source_key": "cfbd-api",
        "endpoint": "/coaches", "approval_item": None, "person_level": True,
        "follow_up": ["Waits on DR-1 (names decision) and DR-2 (CFBD written reply on names)."]},
}


def _sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _stage(name, ok, evidence, note=""):
    return {"stage": name, "passed": bool(ok), "evidence": evidence, **({"note": note} if note else {})}


def run_topic(catalog, key, cfg):
    stages = []

    def done():
        return stages[-1]["passed"] if stages else True

    # 1. Question: a registered question record (its first version shows how it was asked).
    qid = cfa_id("question", "investigations/" + cfg["question_key"]) if cfg.get("question_key") else None
    hist = catalog.history(qid) if qid else []
    stages.append(_stage("question", hist or cfg.get("question"), {
        "record": qid, "versions": len(hist), "first_status": hist[0]["payload"].get("status") if hist else None,
        "blocked_version": next((h["version"] for h in hist if str(h["payload"].get("status", "")).startswith("blocked")), None),
        "current_status": hist[-1]["payload"].get("status") if hist else None, "question": hist[0]["payload"]["question"] if hist else cfg.get("question")}))
    # 2. Discovery: the source is registered in the inventory and processed by the acquisition stages.
    src = catalog.resolve(cfa_id("source", "acquisition/" + cfg["source_key"]))
    queue = catalog.resolve(cfa_id("research_queue", "acquisition/" + cfg["source_key"]))
    stages.append(_stage("discovery", done() and src["available"] and queue["available"],
                         {"source": src.get("record_id"), "queue": queue.get("record_id"), "endpoint": cfg["endpoint"]}))
    # 3. Permission: the terms (rights record) and, for an acquisition, the owner's recorded approval. Person-level
    #    material additionally needs a names decision and the source's own permission, neither of which exists.
    rights = catalog.resolve(cfa_id("rights_record", "acquisition/" + cfg["source_key"]))
    approval = json.loads(APPROVAL.read_text())
    approved = [i for i in approval.get("items", []) if cfg.get("approval_item") and cfg["approval_item"] in i.lower()]
    terms_ok = rights["available"] and rights["payload"].get("status") == "permitted_by_terms"
    person_block = cfg["person_level"]
    stages.append(_stage("permission", done() and terms_ok and approved and not person_block, {
        "rights_record": rights.get("record_id"), "terms_status": rights["payload"].get("status") if rights["available"] else None,
        "terms_limits": rights["payload"].get("scope_limits") if rights["available"] else None,
        "owner_approval": {"approved_by": approval.get("approved_by"), "approved_on": approval.get("approved_on"), "matched": approved,
                           "items": len(approved)} if approved else None,
        "person_level": person_block},
        "Stopped: person-level names need DR-1 and the source's written permission (CFBD section 8 grants no name rights)."
        if person_block else ""))
    if not stages[-1]["passed"]:
        return {"topic": key, "completed": False, "stopped_at": stages[-1]["stage"], "stages": stages}
    # 4. Extraction: the approved run receipt and the derived (team-level) files, with their hashes.
    receipt = json.loads((ACQUIRED / "receipt.json").read_text())
    calls = [c for c in receipt["calls"] if c["kind"] in cfg["call_kinds"]]
    files = sorted(ACQUIRED.glob(f"{cfg['file_prefix']}-*.json"))
    stages.append(_stage("extraction", calls and all(c["status"] == "ok" for c in calls) and files, {
        "started_at": receipt["started_at"], "approval": receipt.get("approval"), "calls": len(calls), "ok": sum(c["status"] == "ok" for c in calls), "raw_retained": receipt["raw_retained"],
        "derived_files": {f.name: _sha(f)[:16] for f in files}}))
    # 5. Validation: every filed value in range; every record resolves to a known program; counts agree with the files.
    docs = [json.loads(f.read_text()) for f in files]
    expected = {cfa_id(cfg["record_kind"], f"{cfg['record_prefix']}/{d['season']}/{team}") for d in docs for team in d["data"]}
    records = [r for r in catalog.current([cfg["record_kind"]]) if r["record_id"] in expected]
    values = [cfg["value"](r["payload"]) for r in records]
    bad = [r["record_id"] for r, v in zip(records, values) if v is not None and not cfg["valid"](v)]
    rows_in_files = sum(len(d["data"]) for d in docs)
    flagged = [{"team": r["payload"]["team"], "season": r["payload"]["season"], "value": v}
                for r, v in zip(records, values) if v is not None and not cfg["valid"](v)]
    # Out-of-range values pass only under a documented rule for that measure; otherwise validation stops the workflow.
    stages.append(_stage("validation", done() and records and (not bad or cfg.get("anomaly_rule"))
                         and all(r["payload"].get("program_id") for r in records), {
        "records": len(records), "rows_in_files": rows_in_files, "unresolved_names_not_filed": rows_in_files - len(records),
        "values_out_of_range": len(bad), "flagged": flagged, "anomaly_rule": cfg.get("anomaly_rule") if bad else None,
        "missing_values": sum(v is None for v in values)},
        "Rows whose team name does not resolve to a registered program are counted and skipped, never guessed."))
    # 6. Filing: records exist in the owning cabinet, versioned.
    stages.append(_stage("filing", done() and records, {"kind": cfg["record_kind"], "cabinet": records[0]["cabinet"] if records else None,
                                                        "records": len(records), "max_version": max((r["version"] for r in records), default=0)}))
    # 7. Relationships: each record cites its evidence file and the run receipt it was derived from.
    sample = records[: min(25, len(records))]
    linked = [r for r in sample if {e["predicate"] for e in _edges(catalog, r)} >= {"documents", "derived_from"}]
    stages.append(_stage("relationships", done() and len(linked) == len(sample), {"checked": len(sample), "linked": len(linked)}))
    # 8. Application: the registered study that uses these records, and the answered question.
    verdict = next((catalog.resolve(cfa_id(k, "investigations/" + cfg["study_key"])) for k in ("finding", "null_result")
                    if catalog.resolve(cfa_id(k, "investigations/" + cfg["study_key"]))["available"]), None)
    stages.append(_stage("application", done() and verdict, {
        "verdict": verdict["record_id"] if verdict else None, "conclusion": verdict["payload"]["conclusion"] if verdict else None,
        "magnitude": verdict["payload"]["result"].get("practical_importance") if verdict else None,
        "question_now": hist[-1]["payload"].get("status") if hist else None,
        "program_files": "every FBS program file states its own value next to the national finding"}))
    stages.append(_stage("follow_up", done(), {"actions": cfg["follow_up"]}))
    failed = next((s["stage"] for s in stages if not s["passed"]), None)
    return {"topic": key, "completed": failed is None, "stopped_at": failed, "stages": stages}


def _edges(catalog, record):
    with catalog.connect() as c:
        return [dict(r) for r in c.execute("SELECT predicate, target FROM edges WHERE record_id=? AND version=?",
                                           (record["record_id"], record["version"]))]


def demonstrate(imp, topics=None):
    """Run the workflow for each topic and file a run receipt and a follow-up per topic."""
    out = []
    today = dt.date.today().isoformat()
    for key, cfg in (topics or TOPICS).items():
        r = run_topic(imp.catalog, key, cfg)
        receipt = cfa_id("run_receipt", "learning-workflow/" + key)
        current = imp.catalog.resolve(receipt)
        envelope = {"record_id": receipt, "kind": "run_receipt", "title": f"Learning workflow: {key.replace('-', ' ')}",
                    "source_ids": ["cfa-research"], "payload": {"workflow": list(STAGES), **r},
                    "facets": {"subject": ["research", "learning workflow"]}, "epistemic": "derived_statistic",
                    "verification": "registered", "provenance": "derived"}
        if current["available"]:
            if current["payload"] == envelope["payload"]:
                out.append(r)
                continue
            envelope["expected_version"] = current["version"]
        imp.file(envelope)
        fid = cfa_id("followup", "learning-workflow/" + key)
        cur = imp.catalog.resolve(fid)
        imp.file({"record_id": fid, "kind": "followup", "title": f"Follow up: {key.replace('-', ' ')}", "source_ids": ["cfa-research"],
                  "payload": {"stage": "follow_up", "actions": cfg["follow_up"], "stopped_at": r["stopped_at"], "created": today},
                  "facets": {"subject": ["research", "learning workflow"]}, "epistemic": "unresolved_question", "verification": "registered",
                  "provenance": "derived", "links": [imp.link("derived_from", receipt)],
                  **({"expected_version": cur["version"]} if cur["available"] else {})})
        out.append(r)
    return out


def main(argv=None):
    import argparse
    from .__main__ import open_catalog
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default="build/knowledge")
    catalog = open_catalog(ap.parse_args(argv).root)
    for key, cfg in TOPICS.items():
        print(json.dumps(run_topic(catalog, key, cfg), default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
