"""Deliberate error testing for Library Administration (nonproduction fixtures only).

A small synthetic catalog is built in a temporary directory, sealed, backed up and audited clean. Known errors are then
introduced (some through the catalog API, some by tampering with the files beneath it, as an outside fault would),
the independent audit is run, and every detection is matched against the expected check. Corrections follow the
finding lifecycle and are verified by a method other than the detecting audit; the audit is then run again.

Two sets: the 16 development cases named by the directive, and a separate set of variant cases (different records,
fields and values) that exercise the same rules on inputs the rules were not tuned against. A third set of tricky but
correct records measures false alerts. Nothing here touches the authoritative Records Room.
"""
from __future__ import annotations

import json
import shutil
import sqlite3
import tempfile
import time
import resource
from pathlib import Path

from . import library, library_audit, recovery
from .catalog import Catalog, canonical, digest

CRITICAL_CHECKS = {"wrong_cabinet", "wrong_drawer", "location_mismatch", "object_without_catalog_entry",
                   "current_pointer_missing", "broken_relationship", "payload_hash", "history_seal",
                   "restricted_host_citation", "publication_permission", "duplicate_identity", "alias_target"}


def rid(kind, key):
    return f"urn:cfa:{kind}:fixture-{key}"


class Fixture:
    def __init__(self, root):
        self.root = Path(root)
        self.dir = self.root / "catalog"
        self.cat = Catalog(self.dir / "catalog.sqlite", self.dir / "objects", durable=False)
        self.std = library_audit.load_standards()
        self.v = {}

    def put(self, key, kind, title, payload, links=(), source="fixture-official", epistemic="fact",
            verification="verified", facets=None, scope="facts"):
        spec = self.std["types"][kind]
        full = {f: _default(f) for f in self.std["required_fields"].get(kind, [])}
        if "kind" in full:  # an entry's own kind matches its record type unless a test says otherwise
            full["kind"] = kind
        full.update(payload)
        record = rid(kind, key)
        out = self.cat.put(record, kind, spec["cabinet"], title, full, [source], facets or {"subject": ["fixture"]},
                           links=[{"predicate": p, "target": t, "version": self.v.get(t, 1), "dependency": False}
                                  for p, t in links], epistemic=epistemic, verification=verification,
                           expected_version=self.v.get(record, 0), scope=scope, synthetic=True, provenance="synthetic")
        self.v[record] = out["version"]
        return record

    # ------------------------------------------------------------------ a small, correct Records Room
    def build(self):
        full = {"facts": ["store", "read", "analyze", "publish"], "metadata": ["store", "read", "analyze", "publish"]}
        self.cat.register_source("fixture-official", full, "fixture:official")
        self.cat.register_source("fixture-internal", {"facts": ["store", "read", "analyze"]}, "fixture:internal")
        o = {}
        for key, name in (("a", "Fixture State"), ("b", "Fixture Tech"), ("c", "Fixture A&M"), ("d", "Fixture College")):
            o[key] = self.put(f"org-{key}", "organization", name, {"name": name, "entity_kind": "program", "aliases": []},
                              verification="registered")
        conf = self.put("conf", "organization", "Fixture Conference",
                        {"name": "Fixture Conference", "entity_kind": "conference", "aliases": []}, verification="registered")
        s24 = self.put("season-2024", "season", "2024 Season", {"season": 2024, "phase": "complete"})
        s25 = self.put("season-2025", "season", "2025 Season", {"season": 2025, "phase": "complete"})
        g = {}
        for n, (h, a, hs, as_) in enumerate((("a", "b", 31, 17), ("c", "d", 24, 27), ("a", "c", 10, 3), ("b", "d", 42, 41)), 1):
            g[n] = self.put(f"game-{n}", "game", f"Game {n}", {
                "home_id": o[h], "away_id": o[a], "home": h, "away": a, "home_score": hs, "away_score": as_,
                "completed": True, "season": 2025, "week": n, "provider_game_id": f"fx{n}",
                "start_date": f"2025-09-0{n}T23:00:00.000Z"}, links=[("belongs_to_season", s25)])
        for key in ("a", "b"):
            self.put(f"member-{key}", "membership", f"{key} in Fixture Conference", {
                "season": 2025, "team_id": o[key], "conference_id": conf, "conference": "Fixture Conference"},
                links=[("member_of", conf)])
        model = self.put("model", "model_version", "Fixture Model", {"model": "fixture"})
        self.put("forecast-1", "forecast", "Forecast: b at a", {
            "game_id": g[1], "home_id": o["a"], "away_id": o["b"], "home": "a", "away": "b", "model": "fixture",
            "issued_at": "2025-09-01T12:00:00+00:00", "archive_mode": "archived pregame forecast",
            "home_win_probability": 0.6, "home_margin": 3.5, "predicted_winner": "a", "provider_game_id": "fx1"},
            links=[("forecasts", g[1]), ("uses_methodology", model)], epistemic="prediction", verification="registered")
        ev = self.put("evidence", "evidence_object", "Fixture evidence", {"repository_path": "fixture.json"},
                      scope="metadata")
        self.put("cover-2", "concept", "Cover 2", {
            "title": "Cover 2", "definition": "A zone coverage with two deep safeties, each responsible for half of "
            "the field, and five underneath defenders.", "evidence_status": "general_definition"},
            links=[("documents", ev)], verification="provisional")
        self.put("cover-3", "concept", "Cover 3", {
            "title": "Cover 3", "definition": "A zone coverage in which three defenders each take a deep third and "
            "four play underneath.", "evidence_status": "general_definition"}, links=[("documents", ev)],
            verification="provisional")
        self.put("cfp-format", "eligibility_policy", "Playoff format", {
            "title": "Playoff format", "definition": "The College Football Playoff began in 2014 as a four-team event and "
            "expanded to a 12-team field in 2024.", "evidence_status": "public_record", "citation_needed": False})
        study = self.put("study", "study_run", "Fixture study", {"method": "fixture"}, source="fixture-official",
                         epistemic="derived_statistic", verification="registered")
        self.put("finding", "finding", "Returning production and wins", {
            "conclusion": "Returning production is associated with higher win totals in the following season.",
            "limitations": "Observational; association only.", "question": "fixture"},
            links=[("derived_from", study)], epistemic="analytical_conclusion", verification="registered")
        self.put("claim-pass", "knowledge_claim", "Forward pass legalized", {
            "subject": "forward pass", "attribute": "legalized", "value": 1906})
        self.put("championship", "championship", "Fixture title", {
            "season": 2025, "champion_id": o["a"], "conference_id": conf, "title_game": g[3]},
            links=[("related_to", g[3])])
        self.cat.record_generation("fixture", "0" * 64, len(self.v), self.cat.outbox_high_water())
        self.o, self.g, self.conf, self.s24, self.s25, self.model, self.ev = o, g, conf, s24, s25, self.model_id(), ev
        return self

    def model_id(self):
        return rid("model_version", "model")

    # ------------------------------------------------------------------ tampering beneath the catalog API
    def sql(self, statement, params=()):
        c = sqlite3.connect(self.dir / "catalog.sqlite")
        c.execute("PRAGMA foreign_keys=OFF")
        for trig in ("version_no_update", "version_no_delete"):
            c.execute(f"DROP TRIGGER IF EXISTS {trig}")
        c.execute(statement, params)
        c.commit()
        c.close()

    def sha(self, record):
        with self.cat.connect() as c:
            return c.execute("SELECT sha256 FROM versions WHERE record_id=? ORDER BY version DESC", (record,)).fetchone()[0]


def _default(field):
    return {"aliases": [], "completed": False, "neutral_site": False, "season": 2025, "week": 1,
            "citation_needed": False, "relations": [], "public_knowledge": True}.get(field, f"fixture {field}")


# ---------------------------------------------------------------------------------------------------- error cases
def _concept_pair(fx, key, profile_definition, link=True, deepens=True):
    """A library concept plus a same-titled in-depth profile (the owner-approved shared-title case when linked)."""
    title = f"Fixture {key} concept"
    parent = fx.put(f"{key}-concept", "concept", title, {
        "id": f"concept/{key}", "title": title, "category": "fixture concept", "definition":
        "A short library definition of the fixture concept.", "evidence_status": "general_definition"},
        links=[("documents", fx.ev)], verification="provisional")
    profile = {"id": f"dept/{key}", "title": title, "department": "fixture department",
               "definition": profile_definition, "evidence_status": "general_definition"}
    if deepens:
        profile["deepens"] = f"concept/{key}"
    fx.put(f"{key}-profile", "concept", title, profile,
           links=[("documents", fx.ev)] + ([("qualifies", parent)] if link else []), verification="provisional")


def development_cases(fx):
    """(id, description, expected checks, critical?, injector)."""
    o, g = fx.o, fx.g
    return [
        ("D01", "record in the wrong cabinet", {"wrong_cabinet"}, True,
         lambda: fx.sql("UPDATE records SET cabinet='HI' WHERE id=?", (g[2],))),
        ("D02", "record in the wrong drawer", {"wrong_drawer"}, True,
         lambda: fx.sql("UPDATE records SET drawer='results_and_reconciliation' WHERE id=?", (g[4],))),
        ("D03", "incorrect catalog reference", {"location_mismatch"}, True,
         lambda: fx.sql("UPDATE locations SET locator=? WHERE record_id=?", (fx.sha(rid("concept", "cover-2")) + ".json",
                                                                               rid("concept", "cover-3")))),
        ("D04", "missing catalog entry", {"object_without_catalog_entry"}, True,
         lambda: _stray(fx, {"home_id": o["a"], "away_id": o["d"], "home_score": 7, "away_score": 0, "completed": True})),
        ("D05", "duplicate identity", {"duplicate_identity"}, True,
         lambda: fx.put("org-a-dup", "organization", "Fixture State", {"name": "Fixture State", "entity_kind": "program",
                                                                        "aliases": []}, verification="registered")),
        ("D06", "missing record", {"current_pointer_missing"}, True,
         lambda: fx.sql("DELETE FROM versions WHERE record_id=?", (rid("knowledge_claim", "claim-pass"),))),
        ("D07", "broken relationship", {"broken_relationship"}, True,
         lambda: fx.sql("INSERT INTO edges VALUES(?,?,?,?,?,?)", (rid("concept", "cover-3"), 1, "related_to",
                                                                  rid("concept", "missing"), 1, 0))),
        ("D08", "technically valid but semantically incorrect relationship", {"association_consistency"}, False,
         lambda: fx.put("forecast-wrong", "forecast", "Forecast: d at c (filed against game 1)", {
             "game_id": g[1], "home_id": o["c"], "away_id": o["d"], "home": "c", "away": "d", "model": "fixture",
             "issued_at": "2025-09-01T12:00:00+00:00", "archive_mode": "archived pregame forecast",
             "home_win_probability": 0.5, "home_margin": 0.5, "predicted_winner": "c", "provider_game_id": "fx1"},
             links=[("forecasts", g[1]), ("uses_methodology", fx.model)], epistemic="prediction", verification="registered")),
        ("D09", "incorrect school or season association", {"association_consistency"}, False,
         lambda: fx.put("game-5", "game", "Game 5", {
             "home_id": o["c"], "away_id": o["b"], "home": "c", "away": "b", "home_score": 20, "away_score": 13,
             "completed": True, "season": 2025, "week": 5, "provider_game_id": "fx5",
             "start_date": "2025-09-05T23:00:00.000Z"}, links=[("belongs_to_season", fx.s24)])),
        ("D10", "incorrect football explanation", {"football_concept_rules"}, False,
         lambda: fx.put("cover-2-shell", "concept", "Cover 2 shell", {
             "title": "Cover 2 shell", "definition": "Cover 2 relies on three deep defenders who split the field into "
             "thirds.", "evidence_status": "general_definition"}, links=[("documents", fx.ev)], verification="provisional")),
        ("D11", "unsupported research conclusion", {"research_limitations", "unsupported_causal_conclusion"}, False,
         lambda: fx.put("finding-causal", "finding", "Returning production causes wins", {
             "conclusion": "Returning production causes more wins.", "limitations": "", "question": "fixture",
             "evidence_level": "observational"}, links=[("derived_from", rid("study_run", "study"))],
             epistemic="analytical_conclusion", verification="registered")),
        ("D12", "outdated factual statement", {"superseded_statements"}, False,
         lambda: fx.put("cfp-outdated", "eligibility_policy", "Playoff field", {
             "title": "Playoff field", "definition": "The College Football Playoff is a four-team bracket selected by the "
             "committee.", "evidence_status": "public_record"})),
        ("D13", "contradictory source", {"contradiction_register"}, False,
         lambda: fx.put("claim-pass-2", "knowledge_claim", "Forward pass legalized (second source)", {
             "subject": "forward pass", "attribute": "legalized", "value": 1912})),
        ("D14", "restricted record incorrectly marked public", {"publication_permission"}, True,
         lambda: fx.put("restricted-note", "knowledge_claim", "Restricted coaching note", {
             "visibility": "restricted", "note": "internal only"})),
        ("D15", "corrupted record", {"payload_hash"}, True,
         lambda: (fx.dir / "objects" / f"{fx.sha(g[3])}.json").write_bytes(b'{"tampered": true}')),
        ("D16", "unauthorized historical modification", {"history_seal"}, True,
         lambda: fx.sql("UPDATE versions SET title='Rewritten history' WHERE record_id=? AND version=1",
                        (rid("membership", "member-b"),))),
    ]


def variant_cases(fx):
    o, g = fx.o, fx.g
    return [
        ("V01", "organization moved to the history cabinet", {"wrong_cabinet"}, True,
         lambda: fx.sql("UPDATE records SET cabinet='HI', drawer='eras_and_timelines' WHERE id=?", (o["d"],))),
        ("V02", "duplicate game under a second identity", {"duplicate_identity"}, True,
         lambda: fx.put("game-1-again", "game", "Game 1 (again)", {
             "home_id": o["a"], "away_id": o["b"], "home": "a", "away": "b", "home_score": 31, "away_score": 17,
             "completed": True, "season": 2025, "week": 1, "provider_game_id": "fx1",
             "start_date": "2025-09-01T23:00:00.000Z"}, links=[("belongs_to_season", fx.s25)])),
        ("V03", "relationship to a removed concept version", {"broken_relationship"}, True,
         lambda: fx.sql("INSERT INTO edges VALUES(?,?,?,?,?,?)", (rid("concept", "cover-2"), 1, "qualifies",
                                                                  rid("concept", "cover-3"), 9, 0))),
        ("V04", "Cover 3 explained with two deep safeties", {"football_concept_rules"}, False,
         lambda: fx.put("cover-3-alt", "concept", "Cover 3 sky", {
             "title": "Cover 3 sky", "definition": "In Cover 3 two deep safeties split the field in halves while the "
             "corners squat.", "evidence_status": "general_definition"}, links=[("documents", fx.ev)],
             verification="provisional")),
        ("V05", "claim citing an excluded host", {"restricted_host_citation"}, True,
         lambda: fx.put("claim-excluded", "knowledge_claim", "Claim citing an excluded host", {
             "note": "see https://www.cbssports.com/college-football/news/example/"})),
        ("V06", "truncated concept payload", {"payload_hash"}, True,
         lambda: _truncate(fx.dir / "objects" / f"{fx.sha(rid('concept', 'cover-2'))}.json")),
        ("V07", "provider alias resolving to the wrong type", {"alias_target"}, True,
         lambda: fx.sql("INSERT INTO aliases VALUES(?,?,?,?,?)", ("cfbd-team-name", "Fixture Tech", g[2], "fixture",
                                                                  "2025-01-01"))),
        ("V08", "membership linked to a conference other than the one it names", {"association_consistency"}, False,
         lambda: fx.put("member-c", "membership", "c in Fixture Conference", {
             "season": 2025, "team_id": o["c"], "conference_id": fx.conf, "conference": "Fixture Conference"},
             links=[("member_of", o["d"])])),
        ("V09", "BCS described as current", {"superseded_statements"}, False,
         lambda: fx.put("bcs", "era", "Championship selection", {
             "title": "Championship selection", "definition": "The BCS determines which two teams play for the national "
             "title.", "evidence_status": "public_record"})),
        ("V10", "forecast recorded after kickoff labelled pregame", {"forecast_chronology"}, False,
         lambda: fx.put("forecast-late", "forecast", "Forecast: d at b", {
             "game_id": g[4], "home_id": o["b"], "away_id": o["d"], "home": "b", "away": "d", "model": "fixture",
             "issued_at": "2025-09-05T12:00:00+00:00", "archive_mode": "archived pregame forecast",
             "home_win_probability": 0.7, "home_margin": 6.0, "predicted_winner": "b", "provider_game_id": "fx4"},
             links=[("forecasts", g[4]), ("uses_methodology", fx.model)], epistemic="prediction", verification="registered")),
        ("V11", "same-titled concept and profile with no relationship to each other", {"duplicate_identity"}, True,
         lambda: _concept_pair(fx, "unlinked", "A longer, distinct in-depth explanation.", link=False, deepens=False)),
        ("V12", "linked profile that duplicates its parent's content", {"duplicate_identity"}, True,
         lambda: _concept_pair(fx, "copied", "A short library definition of the fixture concept.")),
    ]


def near_misses(fx):
    """Correct records that resemble errors. Any finding they raise is a false alert."""
    return [
        ("N01", "Cover 2 compared with Cover 3", lambda: fx.put("cover-2-compare", "concept", "Cover 2 versus Cover 3", {
            "title": "Cover 2 versus Cover 3", "definition": "Unlike Cover 3, which has three deep defenders, the two "
            "safeties in this shell each take a deep half.", "evidence_status": "general_definition"},
            links=[("documents", fx.ev)], verification="provisional")),
        ("N02", "historical four-team playoff, qualified", lambda: fx.put("cfp-history", "era", "Four-team era", {
            "title": "Four-team era", "definition": "From 2014 through 2023 the College Football Playoff was a four-team "
            "event.", "evidence_status": "public_record"})),
        ("N03", "association-only finding", lambda: fx.put("finding-assoc", "finding", "Talent and wins", {
            "conclusion": "Talent is associated with wins; the relationship is not shown to be causal.",
            "limitations": "Observational.", "question": "fixture"}, links=[("derived_from", rid("study_run", "study"))],
            epistemic="analytical_conclusion", verification="registered")),
        ("N04", "second game between the same teams", lambda: fx.put("game-6", "game", "Game 6 (rematch)", {
            "home_id": fx.o["b"], "away_id": fx.o["a"], "home": "b", "away": "a", "home_score": 14, "away_score": 21,
            "completed": True, "season": 2025, "week": 6, "provider_game_id": "fx6",
            "start_date": "2025-09-06T23:00:00.000Z"}, links=[("belongs_to_season", fx.s25)])),
        ("N05", "claim agreeing with an existing claim", lambda: fx.put("claim-pass-agree", "knowledge_claim",
                                                                        "Forward pass legalized (corroboration)", {
            "subject": "forward pass", "attribute": "legalized", "value": 1906})),
        ("N06", "late forecast already labelled as recorded after kickoff", lambda: fx.put("forecast-late-ok", "forecast",
                                                                                           "Forecast: d at b (late)", {
            "game_id": fx.g[4], "home_id": fx.o["b"], "away_id": fx.o["d"], "home": "b", "away": "d", "model": "fixture",
            "issued_at": "2025-09-05T12:00:00+00:00", "home_win_probability": 0.7, "home_margin": 6.0,
            "archive_mode": "recorded after kickoff (not a pregame forecast; excluded from pregame accountability)",
            "predicted_winner": "b", "provider_game_id": "fx4"},
            links=[("forecasts", fx.g[4]), ("uses_methodology", fx.model)], epistemic="prediction", verification="registered")),
        ("N07", "concept and its linked in-depth profile sharing a title (owner-approved)",
         lambda: _concept_pair(fx, "linked", "A longer, distinct in-depth explanation of the fixture concept.")),
    ]


def _stray(fx, payload):
    raw = canonical(payload)
    (fx.dir / "objects" / f"{digest(raw)}.json").write_bytes(raw)


def _truncate(path):
    path.write_bytes(path.read_bytes()[:20])


# ---------------------------------------------------------------------------------------------------- the run
def _audit(fx, seal):
    return library_audit.Audit(fx.dir, history_seal=seal).run()


def _matches(result, case, baseline_keys):
    _, _, expected, _, _ = case
    new = [f for f in result["findings"] if (f["check"], f["summary"]) not in baseline_keys]
    return [f for f in new if f["check"] in expected]


def run_set(name, make_cases, work):
    """Build a fresh fixture per case (so errors do not mask each other) and measure detection."""
    rows = []
    for idx in range(len(make_cases(Fixture(Path(tempfile.mkdtemp(dir=work))).build()))):
        fx = Fixture(Path(tempfile.mkdtemp(dir=work))).build()
        seal = library_audit.seal(fx.dir)
        clean = _audit(fx, seal)
        baseline = {(f["check"], f["summary"]) for f in clean["findings"]}
        case = make_cases(fx)[idx]
        case[4]()
        t0 = time.time()
        result = _audit(fx, seal)
        seconds = time.time() - t0
        hits = _matches(result, case, baseline)
        other = [f for f in result["findings"] if (f["check"], f["summary"]) not in baseline and f["check"] not in case[2]]
        rows.append({"id": case[0], "error": case[1], "expected": sorted(case[2]), "critical": case[3],
                     "detected": bool(hits), "detected_by": sorted({f["check"] for f in hits}),
                     "other_new_findings": sorted({f["check"] for f in other}), "audit_seconds": round(seconds, 3)})
    return rows


def false_alerts(work):
    fx = Fixture(Path(tempfile.mkdtemp(dir=work))).build()
    clean = _audit(fx, library_audit.seal(fx.dir))
    clean_alerts = [f for f in clean["findings"] if f["severity"] != "info"]
    baseline = {(f["check"], f["summary"]) for f in clean["findings"]}
    rows = []
    for nid, desc, inject in near_misses(fx):
        before = {(f["check"], f["summary"]) for f in _audit(fx, None)["findings"]}
        inject()
        after = _audit(fx, None)["findings"]
        raised = [f["check"] for f in after if (f["check"], f["summary"]) not in before and f["severity"] != "info"]
        rows.append({"id": nid, "case": desc, "false_alerts": raised})
    return {"clean_fixture_alerts": [f["check"] for f in clean_alerts], "near_misses": rows,
            "baseline_findings": sorted(baseline)}


API_CASES = {"D05", "D08", "D09", "D10", "D11", "D12", "D13", "D14"}


def remediation_demo(work):
    """Inject every development case into one fixture; detect; correct through the lifecycle; verify independently.

    Structural tampering is corrected by restoring the last verified backup (deterministic, reversible, verified by the
    restore's own fingerprint check). The information errors were filed through intake, so they are replayed into the
    restored catalog as the intake would have filed them, then corrected there without overwriting history: corrected
    versions, a contradiction record, or quarantine. Verification reads through Catalog.resolve and library.inspect,
    not the detecting audit. The audit is then run again on the corrected catalog.
    """
    fx = Fixture(Path(tempfile.mkdtemp(dir=work))).build()
    seal = library_audit.seal(fx.dir)
    versions_at_backup = dict(fx.v)
    backup_dir = fx.root / "verified-backup"
    manifest = recovery.backup(fx.cat, backup_dir)
    for case in development_cases(fx):
        case[4]()
    detected = _audit(fx, seal)
    ledger = library.open_findings(detected, detected_at="fixture")
    structural = {"wrong_cabinet", "wrong_drawer", "location_mismatch", "current_pointer_missing", "broken_relationship",
                  "payload_hash", "history_seal", "object_without_catalog_entry"}
    restored_dir = fx.root / "restored"
    restored = recovery.restore(backup_dir, restored_dir / "catalog")
    fx2 = Fixture.__new__(Fixture)
    fx2.root, fx2.dir, fx2.std = restored_dir, restored_dir / "catalog", fx.std
    fx2.cat = Catalog(fx2.dir / "catalog.sqlite", fx2.dir / "objects", durable=False)
    fx2.v = versions_at_backup
    for attr in ("o", "g", "conf", "s24", "s25", "model", "ev"):
        setattr(fx2, attr, getattr(fx, attr))
    for case in development_cases(fx2):
        if case[0] in API_CASES:
            case[4]()
    corrections = _corrections(fx2)
    done, log = {}, []
    rounds = [{"round": 1, "audited": "tampered catalog",
               "opened": len([f for f in ledger if f["status"] == "detect"])}]
    _process(ledger, structural, corrections, done, log, restored, manifest)
    # Round 2: audit the restored-and-corrected catalog. Anything new was masked in round 1 by another error.
    fx2.cat.record_generation("fixture", "1" * 64, len(fx2.v), fx2.cat.outbox_high_water())
    second = library.open_findings(library_audit.Audit(fx2.dir, history_seal=seal).run(), detected_at="fixture-round-2")
    known = {f["id"] for f in ledger}
    masked = [f for f in second if f["id"] not in known and f["status"] == "detect"]
    rounds.append({"round": 2, "audited": "restored and corrected catalog", "opened": len(masked),
                   "masked_in_round_1": [f["check"] for f in masked]})
    _process(masked, structural, corrections, done, log, restored, manifest)
    ledger += masked
    fx2.cat.record_generation("fixture", "2" * 64, len(fx2.v), fx2.cat.outbox_high_water())
    after = library_audit.Audit(fx2.dir, history_seal=seal).run()
    remaining = [x for x in after["findings"] if x["severity"] != "info"]
    return {"detected_findings": len([f for f in ledger if f["severity"] != "info"]), "lifecycle": log,
            "closed_with_independent_verification": sum(1 for f in ledger if f.get("verification")),
            "open_after_demo": [f["id"] for f in ledger if f["status"] not in ("close", "learn")],
            "reaudit_remaining_findings": [(x["check"], x["summary"]) for x in remaining],
            "reaudit_info": [(x["check"], x["summary"]) for x in after["findings"] if x["severity"] == "info"],
            "rounds": rounds}


def _process(findings, structural, corrections, done, log, restored, manifest):
    for f in findings:
        if f["status"] != "detect":
            continue
        library.advance(f, "investigate", "Collections Librarian", note="examined the evidence records")
        if f["check"] in structural:
            library.advance(f, "classify", "Collections Librarian", root_cause="change made outside the filing path")
            if f["deterministic"]:
                library.advance(f, "correct", "Collections Librarian", action="restore last verified backup",
                                automatic=True, reversible=True, authorized=True)
            else:  # e.g. a stray object: its origin must be examined before it is discarded
                library.advance(f, "correct", "Catalog Librarian", action="restore last verified backup after review",
                                reviewed_by="Catalog Librarian (fixture review)")
            library.advance(f, "verify", "Independent Library Auditor", method="recovery.restore",
                            passed=restored["ok"] and restored["fingerprint"] == manifest["fingerprint"],
                            evidence={"fingerprint": restored["fingerprint"]})
        else:
            targets = [r for r in f["affected_records"] if r in corrections]
            if not targets:
                continue
            library.advance(f, "classify", "Research Librarian" if f["category"] in ("knowledge", "research")
                            else "Catalog Librarian", root_cause="incorrect or restricted information filed through intake")
            actions, evidence, ok = [], [], True
            for record in targets:
                if record not in done:
                    done[record] = corrections[record]()
                action, check_ok, ev = done[record]
                actions.append(action)
                ok = ok and check_ok
                evidence.append(ev)
            library.advance(f, "correct", "Research Librarian", action="; ".join(sorted(set(actions))),
                            reviewed_by="Research Librarian (fixture review)")
            if not ok:  # verification failed: the finding stays at the correction stage and is reported as open
                f["verification_failure"] = evidence
                log.append({"id": f["id"], "check": f["check"], "status": f["status"], "verification": "failed",
                            "evidence": evidence})
                continue
            library.advance(f, "verify", "Independent Library Auditor",
                            method="resolve.audience" if all("quarantine" in a for a in actions) else "librarian_review",
                            passed=ok, evidence=evidence)
        library.advance(f, "close", "Chief Librarian")
        library.advance(f, "learn", "Chief Librarian", prevention=_prevention(f["check"]))
        log.append({"id": f["id"], "check": f["check"], "status": f["status"], "verification": f["verification"]["method"]})


def _corrections(fx):
    def quarantine(record):
        def go():
            fx.cat.withdraw(record, "quarantine: fixture finding")
            r = fx.cat.resolve(record, audience="public")
            return "quarantine (withdraw) pending review", not r.get("available"), {"record": record, "public": r.get("reason")}
        return go

    def version(record, kind, title, payload, links=()):
        def go():
            new = fx.put(record.split(":fixture-")[1], kind, title, payload, links=links,
                         **({"verification": "provisional"} if kind == "concept" else {}),
                         **({"epistemic": "analytical_conclusion", "verification": "registered"} if kind == "finding" else {}))
            view = fx.cat.resolve(new)
            spec = fx.std["types"][kind]
            check = library.inspect({"record_id": new, "kind": kind, "cabinet": spec["cabinet"], "title": title,
                                     "payload": view["payload"], "source_ids": ["fixture-official"],
                                     "links": [{"predicate": p, "target": t, "version": 1} for p, t in links]},
                                    standards=fx.std)
            ok = view["version"] == 2 and check["decision"] in ("accept", "accept_provisional") and \
                fx.cat.resolve(new, version=1).get("available", False)
            return "corrected version filed; original version retained", ok, {"record": new, "inspection": check["decision"],
                                                                                "questions": check["questions"]}
        return go

    def contradiction():
        def go():
            a, b = rid("knowledge_claim", "claim-pass"), rid("knowledge_claim", "claim-pass-2")
            c = fx.put("contradiction-pass", "contradiction", "Conflicting dates for the legal forward pass",
                       {"claim": "forward pass legalized", "conflicts_with": [a, b], "resolution": "open"},
                       links=[("contradicts", a), ("contradicts", b)], epistemic="contradictory_evidence",
                       verification="unresolved")
            return "contradiction record filed; both claims kept", fx.cat.resolve(c)["available"], {"record": c}
        return go

    o = fx.o
    contra = contradiction()
    return {
        rid("organization", "org-a-dup"): quarantine(rid("organization", "org-a-dup")),
        rid("forecast", "forecast-wrong"): quarantine(rid("forecast", "forecast-wrong")),
        rid("knowledge_claim", "restricted-note"): quarantine(rid("knowledge_claim", "restricted-note")),
        rid("game", "game-5"): version(rid("game", "game-5"), "game", "Game 5", {
            "home_id": o["c"], "away_id": o["b"], "home": "c", "away": "b", "home_score": 20, "away_score": 13,
            "completed": True, "season": 2025, "week": 5, "provider_game_id": "fx5",
            "start_date": "2025-09-05T23:00:00.000Z"}, links=[("belongs_to_season", fx.s25)]),
        rid("concept", "cover-2-shell"): version(rid("concept", "cover-2-shell"), "concept", "Cover 2 shell", {
            "title": "Cover 2 shell", "definition": "A two-high shell: two deep safeties each take a deep half.",
            "evidence_status": "general_definition"}, links=[("documents", fx.ev)]),
        rid("finding", "finding-causal"): version(rid("finding", "finding-causal"), "finding",
                                                  "Returning production and wins (association)", {
            "conclusion": "Returning production is associated with more wins; no causal design was used.",
            "limitations": "Observational; association only.", "question": "fixture", "evidence_level": "observational"},
            links=[("derived_from", rid("study_run", "study"))]),
        rid("eligibility_policy", "cfp-outdated"): version(rid("eligibility_policy", "cfp-outdated"), "eligibility_policy",
                                                           "Playoff field", {
            "title": "Playoff field", "definition": "Since 2024 the College Football Playoff has used a 12-team field; "
            "from 2014 through 2023 it was a four-team event.", "evidence_status": "public_record",
            "sources": ["https://en.wikipedia.org/wiki/College_Football_Playoff"]}),
        rid("knowledge_claim", "claim-pass"): contra,
        rid("knowledge_claim", "claim-pass-2"): contra,
    }


def _prevention(check):
    return {"wrong_cabinet": "keep catalog writes behind Catalog.put; daily structural audit",
            "history_seal": "seal every audit; compare at the next", "payload_hash": "daily rehash of changed objects",
            "football_concept_rules": "deep-tier inspection before filing", "superseded_statements": "date-qualify claims",
            "restricted_host_citation": "intake host-register check"}.get(check, "add the case to intake inspection")


def run(work=None):
    work = Path(work or tempfile.mkdtemp(prefix="library-fixtures-"))
    work.mkdir(parents=True, exist_ok=True)
    t0, r0 = time.time(), resource.getrusage(resource.RUSAGE_SELF)
    dev = run_set("development", development_cases, work)
    var = run_set("variant", variant_cases, work)
    fa = false_alerts(work)
    rem = remediation_demo(work)
    r1 = resource.getrusage(resource.RUSAGE_SELF)
    allc = dev + var
    critical = [c for c in allc if c["critical"]]
    out = {"schema": "cfa-library-error-tests/1", "development": dev, "variant": var, "false_alerts": fa,
           "remediation": rem,
           "measures": {
               "cases": len(allc), "detected": sum(c["detected"] for c in allc),
               "detection_rate": round(sum(c["detected"] for c in allc) / len(allc), 3),
               "development_detection_rate": round(sum(c["detected"] for c in dev) / len(dev), 3),
               "variant_detection_rate": round(sum(c["detected"] for c in var) / len(var), 3),
               "missed": [c["id"] for c in allc if not c["detected"]],
               "critical_cases": len(critical), "critical_detected": sum(c["detected"] for c in critical),
               "false_alerts_clean_fixture": len(fa["clean_fixture_alerts"]),
               "false_alerts_near_misses": sum(len(n["false_alerts"]) for n in fa["near_misses"]),
               "near_miss_cases": len(fa["near_misses"]),
               "corrections_verified": rem["closed_with_independent_verification"],
               "reaudit_remaining": len(rem["reaudit_remaining_findings"]),
               "checks_exercised": sorted({x for c in allc for x in c["detected_by"]}),
               "seconds": round(time.time() - t0, 2),
               "cpu_seconds": round((r1.ru_utime + r1.ru_stime) - (r0.ru_utime + r0.ru_stime), 2),
               "max_rss_mb": round(r1.ru_maxrss / 1024, 1)}}
    shutil.rmtree(work, ignore_errors=True)
    return out


if __name__ == "__main__":
    import sys
    result = run()
    print(json.dumps(result["measures"], indent=1))
    if len(sys.argv) > 1:
        Path(sys.argv[1]).write_text(json.dumps(result, indent=1) + "\n")
    m = result["measures"]
    sys.exit(0 if m["critical_detected"] == m["critical_cases"] and not m["false_alerts_clean_fixture"]
             and not m["false_alerts_near_misses"] and not m["reaudit_remaining"] else 1)
