"""Populate the records room from the repository's existing, authorized knowledge.

Every importer files through FilingService, with explicit sources and rights, deterministic canonical IDs and
links to the evidence it came from. Original bytes stay where they are; the catalog registers them by hash.
Nothing is estimated: an unresolvable name becomes an identity case, an incomplete release a provenance gap.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from .catalog import Catalog, digest
from .filing import FilingService
from .identity import Identities, build_registry, cfa_id, load_registry, REGISTRY_PATH

ROOT = Path(__file__).resolve().parents[2]
SEASON = 2026

# Explicit source grants. Facts the production app already publishes (schedules, scores, official rankings,
# official selections, head coaches) are publishable; raw provider corpora are not imported at all.
SOURCES = {
    "cfbd": ({"facts": ["store", "read", "analyze", "publish"], "metadata": ["store", "read", "analyze", "publish"]}, "collegefootballdata",
             "CollegeFootballData API snapshots retained in data/ (schedules, results, postseason listing)."),
    "official-cfp": ({"facts": ["store", "read", "analyze", "publish"], "metadata": ["store", "read", "analyze", "publish"]}, "cfp-committee",
                     "College Football Playoff selection committee releases and official selections."),
    "poll-publishers": ({"facts": ["store", "read", "analyze", "publish"], "metadata": ["store", "read", "analyze", "publish"]}, "ap-coaches-publishers",
                        "AP Top 25 and Coaches Poll releases as retained by the verified poll acquisition."),
    "school-calendars": ({"facts": ["store", "read", "analyze", "publish"], "metadata": ["store", "read", "analyze", "publish"]}, "official-athletics-calendars",
                         "Official athletics calendar listings for announced postseason games."),
    "personnel-sources": ({"facts": ["store", "read", "analyze", "publish"], "metadata": ["store", "read", "analyze", "publish"]}, "personnel-public-sources",
                          "Head-coach and roster-continuity facts as published in v10-personnel.json."),
    "cfa-models": ({"facts": ["store", "read", "analyze", "publish"], "metadata": ["store", "read", "analyze", "publish"]}, "cfa-first-party",
                   "First-party analytical outputs: Official, Standard and Momentum models (methodology unchanged)."),
    "cfa-research": ({"facts": ["store", "read", "analyze", "publish"], "metadata": ["store", "read", "analyze", "publish"]}, "cfa-first-party",
                     "First-party research registry, findings and evaluations."),
    "repo-evidence": ({"metadata": ["store", "read", "analyze", "publish"], "facts": ["store", "read", "analyze"]}, "cfa-repository",
                      "Evidence and archive files in the public repository, registered by hash (metadata only)."),
    "cfa-operations": ({"metadata": ["store", "read", "analyze", "publish"], "facts": ["store", "read", "analyze", "publish"]}, "cfa-first-party",
                       "Operational records: failures, incidents and recovery evidence."),
    "cfa-editorial": ({"facts": ["store", "read", "analyze", "publish"], "metadata": ["store", "read", "analyze", "publish"]}, "cfa-first-party",
                      "First-party football reference written for this project (general definitions; dated claims await citation)."),
    "public-web-references": ({"facts": ["store", "read", "analyze", "publish"], "metadata": ["store", "read", "analyze", "publish"]}, "public-web",
                              "Public website references: general football knowledge learned from them and written independently (links, no copied text)."),
}

# Football concept library: evidence status -> (epistemic class, verification). Definitions are provisional until reviewed;
# dated claims stay unresolved until cited; tactical interactions and hypotheses are never filed as facts.
CONCEPT_EVIDENCE = {"general_definition": ("fact", "provisional"), "pending_citation": ("fact", "unresolved"),
                    "commonly_described_interaction": ("hypothesis", "unresolved"), "hypothesis": ("hypothesis", "registered")}

HISTORY_SCOPE = ("Games against FBS opponents only (FCS games excluded). Window keys 3, 5 and 10 are calendar spans ending with "
                 "{latest}; excluded seasons ({excluded}) are skipped, so a window can list fewer seasons than its key. Reproduced "
                 "exactly from the verified team-season archive (independent audit reconciliation 2026-12-11).")
PRACTICAL_REFERENCE = ("Verified under the practical public-knowledge standard: an established public entry with at least one "
                       "citable reference covers it. A formal record-book citation is optional for ordinary football knowledge.")

# Round is decided once, here, as a structured field. Pages never parse labels.
ROUNDS = [("national_championship", r"\b(National Championship)\b"), ("semifinal", r"\bSemifinal\b"),
          ("quarterfinal", r"\bQuarterfinal\b"), ("first_round", r"\bFirst Round\b")]
CFP_LABEL = re.compile(r"\b(CFP|College Football Playoff)\b", re.I)


def cfp_round(label):
    if not label or not CFP_LABEL.search(label):
        return None
    for name, pattern in ROUNDS:
        if re.search(pattern, label, re.I):
            return name
    return None


def overlay_dir():
    """Test fixtures only: CFA_OVERLAY names a directory whose files replace the repository files at the same paths."""
    value = os.environ.get("CFA_OVERLAY")
    return Path(value).resolve() if value else None


def source(rel):
    overlay = overlay_dir()
    if overlay and (overlay / rel).exists():
        return overlay / rel
    return ROOT / rel


def read_json(path):
    path = source(path)
    return json.loads(path.read_bytes()), path


class Importer:
    def __init__(self, catalog: Catalog, identities: Identities):
        self.catalog = catalog
        self.filing = FilingService(catalog)
        self.ids = identities
        self.versions = {}
        self.report = Counter()
        self.gaps = []

    # ---------------------------------------------------------------- helpers
    def file(self, envelope):
        outcome = self.filing.file(envelope)
        if outcome["outcome"] == "review_required":
            self.report["rejected"] += 1
            self.gaps.append({"record_id": envelope.get("record_id"), "kind": envelope.get("kind"), "reason": outcome["receipt"]["error"]})
            return None
        result = outcome["result"]
        self.versions[result["record_id"]] = result["version"]
        self.report[envelope["kind"]] += 1
        return result

    def link(self, predicate, target, dependency=False):
        if target not in self.versions:  # filed by an earlier run: pin the current version
            current = self.catalog.resolve(target)
            if not current["available"]:
                raise KeyError(target)
            self.versions[target] = current["version"]
        return {"predicate": predicate, "target": target, "version": self.versions[target], "dependency": dependency}

    def evidence(self, path, title=None):
        """Register a repository file as an EV evidence object (metadata and hash only; bytes stay in Git)."""
        path = Path(path)
        overlay = overlay_dir()
        rel = str(path.relative_to(overlay)) if overlay and path.is_relative_to(overlay) else str(path.relative_to(ROOT))
        rid = cfa_id("evidence_object", "repo-path/" + rel)
        if rid in self.versions:
            return rid
        raw = path.read_bytes()
        payload = {"repository_path": rel, "sha256": digest(raw), "bytes": len(raw),
                   "media_type": "application/json" if rel.endswith(".json") else "text/plain",
                   "custody": "public Git repository; bytes not copied into the catalog"}
        existing = self.catalog.resolve(rid)
        if existing["available"] and existing["payload"] == payload:
            self.versions[rid] = existing["version"]
            return rid
        self.file({"record_id": rid, "kind": "evidence_object", "title": title or rel, "scope": "metadata",
                   "expected_version": existing["version"] if existing["available"] else 0, "payload": payload,
                   "source_ids": ["repo-evidence"], "facets": {"subject": ["evidence"]}, "verification": "verified",
                   "provenance": "imported_archive"})
        return rid

    def school(self, name):
        return self.ids.school(name)

    # ---------------------------------------------------------------- EV: sources
    def sources(self):
        for sid, (grants, group, description) in SOURCES.items():
            self.catalog.register_source(sid, grants, group, description=description)
        for sid, (grants, group, description) in SOURCES.items():
            self.file({"record_id": cfa_id("source", sid), "kind": "source", "title": description.split(":")[0].split(" (")[0],
                       "payload": {"source_id": sid, "grants": grants, "independence_group": group, "description": description},
                       "source_ids": ["cfa-operations"], "facets": {"subject": ["sources", "rights"]}, "scope": "metadata",
                       "verification": "verified", "provenance": "derived"})

    # ---------------------------------------------------------------- ID / SE
    def organizations(self):
        for org in self.ids.registry["organizations"]:
            aliases = [{"namespace": k["namespace"], "key": k["key"], "basis": k.get("basis", "registry")} for k in org["provider_keys"]]
            payload = {k: v for k, v in org.items() if k not in {"id", "provider_keys"}}
            self.file({"record_id": org["id"], "kind": "organization", "title": org["name"], "payload": payload,
                       "source_ids": ["cfbd"], "aliases": aliases, "verification": "registered", "provenance": "observed",
                       "facets": {"school": [org["id"]]} if org["entity_kind"] == "program" else {"conference": [org["id"]]},
                       "scope": "facts"})

    def season(self):
        report, path = read_json("data/season-2026-report.json")
        selections, spath = read_json("data/cfp-selections-2026.json")
        ev = self.evidence(path, "2026 season report")
        sev = self.evidence(spath, "Official 2026 CFP selections")
        self.season_id = cfa_id("season", f"football/{SEASON}")
        self.file({"record_id": self.season_id, "kind": "season", "title": f"{SEASON} College Football Season",
                   "payload": {"season": SEASON, "football_season_spans_calendar_years": True, "phase": "postseason",
                               "note": "January bowl and CFP games belong to the 2026 football season."},
                   "source_ids": ["cfbd"], "facets": {"season": [str(SEASON)], "subject": ["season"]}, "verification": "verified",
                   "links": [self.link("documents", ev)]})
        self.fbs_competition = cfa_id("competition", f"fbs/{SEASON}")
        self.file({"record_id": self.fbs_competition, "kind": "competition", "title": f"{SEASON} FBS Season",
                   "payload": {"season": SEASON, "division": "FBS", "teams": report["summary"]["teams"]},
                   "source_ids": ["cfbd"], "facets": {"season": [str(SEASON)], "competition": [f"fbs-{SEASON}"]},
                   "verification": "verified", "links": [self.link("belongs_to_season", self.season_id)]})
        self.cfp_competition = cfa_id("competition", f"cfp/{SEASON}")
        self.file({"record_id": self.cfp_competition, "kind": "competition", "title": f"{SEASON} College Football Playoff",
                   "payload": {"season": SEASON, "field_size": len(selections["seeds"]), "format": selections["format"]},
                   "source_ids": ["official-cfp"], "facets": {"season": [str(SEASON)], "competition": [f"cfp-{SEASON}"]},
                   "verification": "verified", "links": [self.link("belongs_to_season", self.season_id)]})
        self.cfp_format = cfa_id("format_version", f"cfp/{SEASON}")
        self.file({"record_id": self.cfp_format, "kind": "format_version", "title": f"{SEASON} CFP Format and Rules",
                   "payload": {"season": SEASON, "format": selections["format"], "rules": selections["rules"]},
                   "source_ids": ["official-cfp"], "facets": {"season": [str(SEASON)], "competition": [f"cfp-{SEASON}"]},
                   "verification": "verified", "links": [self.link("documents", sev), self.link("related_to", self.cfp_competition)]})
        for conference, rows in report["conference_standings"].items():
            conf_id = self.school(conference) or self.school("FBS Independents" if conference == "Independent" else conference)
            for row in rows:
                team = self.school(row["team"])
                if not team or not conf_id:
                    self.gaps.append({"kind": "membership", "reason": f"unresolved {row['team']} / {conference}"})
                    continue
                self.file({"record_id": cfa_id("membership", f"{SEASON}/{row['team']}"), "kind": "membership",
                           "title": f"{row['team']} in {conference}, {SEASON}",
                           "payload": {"season": SEASON, "program_id": team, "conference_id": conf_id, "conference": conference},
                           "source_ids": ["cfbd"], "facets": {"school": [team], "conference": [conf_id], "season": [str(SEASON)]},
                           "verification": "verified", "links": [self.link("member_of", conf_id), self.link("belongs_to_season", self.season_id)]})

    # ---------------------------------------------------------------- GE
    def games(self):
        snapshot, path = read_json("data/cfbd-2026-games.json")
        ev = self.evidence(path, "CFBD 2026 games snapshot")
        observed = snapshot["retrieved_at"]
        self.game_ids = {}
        held = []
        with self.catalog.transaction():
            for g in snapshot["games"]:
                if not self._game(g, ev, observed, "cfbd", "regular" if g.get("week", 0) <= 16 else "postseason"):
                    held.append(g)
        self._run_receipt("cfbd", "CFBD 2026 games snapshot", snapshot, ev, held)
        post, ppath = read_json("data/cfbd-2026-postseason.json")
        pev = self.evidence(ppath, "CFBD 2026 postseason listing")
        selections, _ = read_json("data/cfp-selections-2026.json")
        self.slots = {}
        for fr in selections["first_round"]:
            slot = cfa_id("postseason_slot", f"cfp/{SEASON}/first_round/{fr['home_seed']}v{fr['away_seed']}")
            self.slots[(fr["home"], fr["away"])] = slot
            self.file({"record_id": slot, "kind": "postseason_slot", "title": f"CFP First Round: No. {fr['home_seed']} vs No. {fr['away_seed']}",
                       "payload": {"season": SEASON, "round": "first_round", "home_seed": fr["home_seed"], "away_seed": fr["away_seed"],
                                   "home_id": self.school(fr["home"]), "away_id": self.school(fr["away"]), "site": "home field of the higher seed"},
                       "source_ids": ["official-cfp"], "facets": {"season": [str(SEASON)], "competition": [f"cfp-{SEASON}"], "round": ["first_round"],
                                                                  "school": [self.school(fr["home"]), self.school(fr["away"])]},
                       "verification": "verified", "links": [self.link("related_to", self.cfp_competition)]})
        for g in post["games"]:
            self._game(g, pev, post["retrieved_at"], "cfbd", "postseason")
        announced, apath = read_json("data/postseason-announced-2026.json")
        aev = self.evidence(apath, "Official athletics calendar postseason listings")
        for g in announced["games"]:
            if g.get("status") != "verified":
                # Production's rule: a listing needs two official calendars. Pending listings are not games yet.
                self.report["announced_pending_not_filed"] += 1
                continue
            self._announced(g, aev, announced["retrieved_at"])

    def _run_receipt(self, source, title, snapshot, ev, held):
        """EV run receipt for one acquisition snapshot: its retrieval metadata, the order rule, and every provider row
        that failed validation. A held row is retained as the source's observation awaiting review, never as a game
        fact; it is what lets the catalog reproduce the engine's input file exactly."""
        meta = {k: v for k, v in snapshot.items() if k != "games"}
        rid = cfa_id("run_receipt", f"{source}/{SEASON}/{snapshot.get('retrieved_at')}")
        self.file({"record_id": rid, "kind": "run_receipt", "title": f"{title}, retrieved {snapshot.get('retrieved_at')}",
                   "payload": {"source_id": source, "snapshot_metadata": meta, "rows": len(snapshot["games"]),
                               "row_order": "week, then provider game id", "filed": len(snapshot["games"]) - len(held),
                               "provider_game_ids": [g["game_id"] for g in snapshot["games"] if g not in held],
                               # Catalog payloads are canonical (sorted keys); the producer's field order is kept here.
                               "field_order": {"document": list(snapshot), "nested": {k: list(v) for k, v in meta.items() if isinstance(v, dict)},
                                               "row": list(snapshot["games"][0]) if snapshot["games"] else []},
                               "held_for_review": held},
                   "source_ids": [source], "facets": {"subject": ["acquisition", "run-receipt"], "season": [str(SEASON)]},
                   "links": [self.link("documents", ev)], "verification": "verified", "provenance": "observed",
                   "observed_at": snapshot.get("retrieved_at")})
        self.snapshot_receipt = rid

    def _game_payload(self, g, season_type):
        home, away = self.school(g["home"]), self.school(g["away"])
        label = g.get("label") or None
        rnd = cfp_round(label)
        return home, away, {
            "provider_game_id": g.get("game_id"), "season": SEASON, "week": g.get("week"), "season_type": season_type,
            "home_id": home, "away_id": away, "home": g["home"], "away": g["away"], "neutral_site": bool(g.get("neutral_site")),
            "start_date": g.get("start_date"), "completed": bool(g.get("completed")),
            "home_score": g.get("home_score") if g.get("completed") else None,
            "away_score": g.get("away_score") if g.get("completed") else None,
            "label": label, "competition": f"cfp-{SEASON}" if rnd else ("bowl" if label else f"fbs-{SEASON}" if season_type == "regular" else None),
            "round": rnd, "venue": g.get("venue")}

    def _game(self, g, ev, observed, source, season_type):
        home, away, payload = self._game_payload(g, season_type)
        if not home or not away:
            self.gaps.append({"kind": "game", "provider_game_id": g.get("game_id"), "reason": f"unresolved team {g['home']} / {g['away']}"})
            return None
        rid = cfa_id("game", f"cfbd-game/{g['game_id']}")
        links = [self.link("documents", ev), self.link("belongs_to_season", self.season_id)]
        slot = self.slots.get((g["home"], g["away"])) if payload["round"] == "first_round" else None
        if payload["round"] == "first_round":
            if not slot:
                self.gaps.append({"kind": "game", "record_id": rid, "reason": "CFP first-round listing matches no official slot"})
            else:
                links.append(self.link("fills_slot", slot))
                slot_rec = self.catalog.resolve(slot)["payload"]
                payload.update(home_seed=slot_rec["home_seed"], away_seed=slot_rec["away_seed"])
        facets = {"school": [home, away], "game": [rid], "season": [str(SEASON)]}
        if payload["competition"]:
            facets["competition"] = [payload["competition"]]
        if payload["round"]:
            facets["round"] = [payload["round"]]
        title = f"{g['away']} at {g['home']}" if not payload["neutral_site"] else f"{g['away']} vs. {g['home']}"
        existing = self.versions.get(rid, 0)
        result = self.file({"record_id": rid, "kind": "game", "title": (payload["label"] + ": " if payload["label"] else "") + title,
                            "payload": payload, "source_ids": [source], "facets": facets, "links": links,
                            "aliases": [{"namespace": "cfbd-game", "key": str(g["game_id"])}],
                            "verification": "verified" if payload["completed"] else "provisional",
                            "provenance": "observed", "observed_at": observed, "event_at": payload["start_date"],
                            "expected_version": existing})
        if result:
            self.game_ids[g["game_id"]] = rid
        return result

    def _announced(self, g, ev, observed):
        """A calendar listing of a game CFBD already lists adds corroboration (alias), not a second game."""
        home, away = self.school(g["home"]), self.school(g["away"])
        if not home or not away:
            self.gaps.append({"kind": "game", "reason": f"announced listing with unresolved team {g['home']} / {g['away']}"})
            return
        day = (g.get("start_date") or "")[:10]
        for rec in self.catalog.current(["game"], facet=("school", home)):
            p = rec["payload"]
            if {p["home_id"], p["away_id"]} == {home, away} and (p.get("start_date") or "")[:10] == day:
                self.report["announced_matched_existing_game"] += 1
                with self.catalog.connect() as c:
                    c.execute("INSERT OR IGNORE INTO aliases VALUES(?,?,?,?,?)",
                              ("school-calendar", f"{SEASON}/{g['home']}|{g['away']}|{day}", rec["record_id"], "same teams and date", rec["known_at"]))
                return
        rid = cfa_id("game", f"school-calendar/{SEASON}/{g['home']}|{g['away']}|{day}")
        bracket = self._quarterfinal(g["home"], g["away"])
        # Every listing in the announcement window is a postseason game: same-day regular-season games (Army-Navy)
        # matched the existing CFBD record above and never reach this point.
        payload = {"provider_game_id": None, "season": SEASON, "week": None, "season_type": "postseason",
                   "home_id": home, "away_id": away, "home": g["home"], "away": g["away"], "neutral_site": bool(g.get("neutral_site")),
                   "start_date": g.get("start_date"), "completed": False, "home_score": None, "away_score": None,
                   "label": g.get("label") or None, "competition": f"cfp-{SEASON}" if bracket else None,
                   "round": "quarterfinal" if bracket else cfp_round(g.get("label")), "venue": g.get("venue"), **(bracket or {})}
        self.file({"record_id": rid, "kind": "game", "title": f"{g['away']} vs. {g['home']}" + (f" ({g['label']})" if g.get("label") else ""),
                   "payload": payload, "source_ids": ["school-calendars"], "facets": {"school": [home, away], "game": [rid], "season": [str(SEASON)]},
                   "links": [self.link("documents", ev), self.link("belongs_to_season", self.season_id)], "verification": "verified",
                   "provenance": "official_reported", "observed_at": observed, "event_at": g.get("start_date"),
                   "aliases": [{"namespace": "school-calendar", "key": f"{SEASON}/{g['home']}|{g['away']}|{day}"}]})

    def _quarterfinal(self, home, away):
        if not hasattr(self, "_official"):
            self._official = read_json("data/cfp-selections-2026.json")[0]
        return quarterfinal_bracket(self._official, home, away)

    # ---------------------------------------------------------------- RA
    def _release(self, poll, week, rows, published_at, verification_note, evidence, extra=None):
        names = [r["team"] for r in sorted(rows, key=lambda r: r["rank"])]
        ids = [self.school(n) for n in names]
        rid = cfa_id("ranking_release", f"{poll}/{SEASON}/week-{week}")
        if not all(ids):
            missing = [n for n, i in zip(names, ids) if not i]
            gap = cfa_id("provenance_gap", f"{poll}/{SEASON}/week-{week}")
            self.file({"record_id": gap, "kind": "provenance_gap", "title": f"{poll} week {week}: unresolved names",
                       "payload": {"poll": poll, "week": week, "unresolved_names": missing, "reason": "whole release cannot be filed"},
                       "source_ids": ["poll-publishers"], "facets": {"season": [str(SEASON)], "subject": ["rankings", "identity-case"]},
                       "epistemic": "unresolved_question", "verification": "unresolved", "links": [self.link("documents", evidence)]})
            return None
        if rid in self.versions:
            current = self.catalog.resolve(rid)["payload"]
            if current["ordered_teams"] == ids:
                self.report["ranking_release_corroborated"] += 1
                return rid
        payload = {"poll": poll, "season": SEASON, "week": week, "ordered_teams": ids, "expected_size": len(ids),
                   "entries": [{"rank": r["rank"], "team_id": self.school(r["team"]), "team": r["team"],
                                **{k: r[k] for k in ("points", "record") if k in r}} for r in sorted(rows, key=lambda r: r["rank"])],
                   "published_at": published_at, "verification_note": verification_note, **(extra or {})}
        self.file({"record_id": rid, "kind": "ranking_release", "title": f"{poll}, {SEASON} Week {week}", "payload": payload,
                   "source_ids": ["official-cfp" if poll == "CFP Rankings" else "poll-publishers"],
                   "facets": {"season": [str(SEASON)], "subject": ["rankings", poll], "school": list(dict.fromkeys(ids))},
                   "links": [self.link("documents", evidence)], "verification": "verified", "provenance": "official_reported",
                   "event_at": f"{published_at}T00:00:00Z" if published_at and len(published_at) == 10 else published_at,
                   "expected_version": self.versions.get(rid, 0)})
        return rid

    def rankings(self):
        for path in sorted((ROOT / "docs/evidence").glob("*cfp-publication-2026-*.json")):
            d = json.loads(path.read_bytes())
            self._release("CFP Rankings", d["week"], d["rankings"], d["published_at"], d.get("verification"), self.evidence(path))
        for path in sorted((ROOT / "docs/evidence/polls").glob("*.json")):
            d = json.loads(path.read_bytes())
            poll = "AP Top 25" if d["poll"].startswith("AP") else "Coaches Poll"
            self._release(poll, d["week"], d["rows"], d.get("released"), d.get("verification"), self.evidence(path))
        snap, path = read_json("data/poll-2026-snapshot.json")
        ev = self.evidence(path, "Current verified poll snapshot")
        self._release("AP Top 25", snap["poll_weeks"]["ap_top25"], snap["ap_top25"], snap.get("ap_published_at"), "current snapshot", ev)
        self._release("Coaches Poll", snap["poll_weeks"]["coaches_top25"], snap["coaches_top25"], None, "current snapshot", ev)
        self._release("CFP Rankings", snap["cfp_week"], snap["cfp_top25"], snap.get("cfp_published_at"), "current snapshot", ev)

    def selection(self):
        sel, path = read_json("data/cfp-selections-2026.json")
        ev = self.evidence(path, "Official 2026 CFP selections")
        seeds = [{"seed": s["seed"], "team_id": self.school(s["team"]), "team": s["team"], "cfp_rank": s["cfp_rank"],
                  "bye": s["bye"], "bid": s["bid"]} for s in sorted(sel["seeds"], key=lambda s: s["seed"])]
        self.selection_id = cfa_id("selection", f"cfp/{SEASON}/official-field")
        self.file({"record_id": self.selection_id, "kind": "selection", "title": f"{SEASON} CFP Official Field and Seeds",
                   "payload": {"season": SEASON, "seeds": seeds, "announced_at": sel["announced"], "status": sel["status"],
                               "verification_note": sel["verification"], "first_round": sel["first_round"]},
                   "source_ids": ["official-cfp"], "facets": {"season": [str(SEASON)], "competition": [f"cfp-{SEASON}"],
                                                              "subject": ["cfp", "official-selection"], "school": [s["team_id"] for s in seeds]},
                   "links": [self.link("documents", ev), self.link("selected_in", self.cfp_competition)],
                   "verification": "verified", "provenance": "official_reported", "event_at": sel["announced"] if "T" in sel["announced"] else sel["announced"] + "T00:00:00Z"})

    def championships(self):
        report, path = read_json("data/season-2026-report.json")
        ev = self.evidence(path)
        for conference, game in report["cfp"]["title_games"].items():
            winner = self.school(game.get("winner") or "")
            conf = self.school(conference)
            if not winner or not conf:
                continue
            links = [self.link("documents", ev)]
            gid = self.game_ids.get(game.get("game_id"))
            if gid:
                links.append(self.link("related_to", gid))
            self.file({"record_id": cfa_id("championship", f"{conference}/{SEASON}"), "kind": "championship",
                       "title": f"{SEASON} {conference} Champion: {game['winner']}",
                       "payload": {"season": SEASON, "conference_id": conf, "conference": conference, "champion_id": winner,
                                   "champion": game["winner"], "title_game": {"home": game["home"], "away": game["away"]}},
                       "source_ids": ["cfbd"], "facets": {"season": [str(SEASON)], "school": [winner], "conference": [conf],
                                                          "subject": ["championships"]},
                       "links": links, "verification": "verified", "provenance": "observed"})

    # ---------------------------------------------------------------- CO / ST / RE / HI
    def coaches(self):
        personnel, path = read_json("web/public/v10-personnel.json")
        ev = self.evidence(path, "2026 personnel (head-coach continuity)")
        # The source states head-coach *continuity* ("continuing" / "new" / "unknown"), not names. No person
        # identities are minted from it: a coach's name stays unknown until a source names them.
        for team, row in sorted(personnel["teams"].items()):
            program = self.school(team)
            status = row.get("head_coach")
            if not program or status is None:
                continue
            self.file({"record_id": cfa_id("staff_context", f"head-coach-continuity/{SEASON}/{team}"), "kind": "staff_context",
                       "title": f"{team} head-coach continuity, {SEASON}: {status}",
                       "payload": {"program_id": program, "season": SEASON, "role": "Head Coach", "continuity": status,
                                   "coach_name": None, "roster_retention": row.get("roster_retention"),
                                   "note": "Source reports continuity only; the coach is not named."},
                       "source_ids": ["personnel-sources"], "facets": {"school": [program], "season": [str(SEASON)],
                                                                       "subject": ["coaching"]},
                       "links": [self.link("related_to", program), self.link("documents", ev)],
                       "verification": "registered", "provenance": "observed"})

    def statistics(self):
        stats, path = read_json("web/public/v8-team-stats.json")
        ev = self.evidence(path, "2026 team offense/defense statistics")
        definitions = cfa_id("stat_definition", f"v8-team-stats/{SEASON}")
        self.file({"record_id": definitions, "kind": "stat_definition", "title": "Team Efficiency Statistic Definitions",
                   "payload": {"definitions": stats["definitions"], "fields": stats.get("fields"), "method": stats.get("method")},
                   "source_ids": ["cfa-models"], "facets": {"season": [str(SEASON)], "subject": ["statistics"]},
                   "epistemic": "derived_statistic", "verification": "registered", "provenance": "derived", "links": [self.link("documents", ev)]})
        for team, row in sorted(stats["teams"].items()):
            program = self.school(team)
            if not program:
                continue
            self.file({"record_id": cfa_id("season_stat", f"team/{SEASON}/{team}"), "kind": "season_stat",
                       "title": f"{team} {SEASON} Team Statistics", "payload": {"season": SEASON, "program_id": program, **row},
                       "source_ids": ["cfa-models"], "facets": {"school": [program], "season": [str(SEASON)], "subject": ["statistics"]},
                       "epistemic": "derived_statistic", "verification": "registered", "provenance": "derived",
                       "links": [self.link("derived_from", definitions), self.link("documents", ev)]})

    def recruiting_and_history(self):
        rec, path = read_json("web/public/v34-recruiting-research.json")
        ev = self.evidence(path, "Recruiting baseline research")
        for row in rec["program_recruiting_residuals"]["programs"]:
            program = self.school(row["team"])
            if not program:
                continue
            self.file({"record_id": cfa_id("acquisition_cohort", f"recruiting-residual/{row['team']}"), "kind": "acquisition_cohort",
                       "title": f"{row['team']}: Wins Above Recruiting Baseline", "payload": {"program_id": program, **row,
                       "scope": rec["program_recruiting_residuals"]["scope"]},
                       "source_ids": ["cfa-research"], "facets": {"school": [program], "subject": ["recruiting"]},
                       "epistemic": "derived_statistic", "verification": "registered", "provenance": "derived", "links": [self.link("documents", ev)]})
        hist, hpath = read_json("web/public/v5-historical-results.json")
        hev = self.evidence(hpath, "Historical program results 2016-2025")
        for row in hist["programs"]:
            program = self.school(row["team"])
            if not program:
                continue
            self.file({"record_id": cfa_id("program_history", f"results/{row['team']}"), "kind": "program_history",
                       "title": f"{row['team']}: Historical Results", "payload": {"program_id": program, "windows": row["windows"],
                       "source": hist["source"], "latest_completed_season": hist["latest_completed_season"],
                       "scope": HISTORY_SCOPE.format(latest=hist["latest_completed_season"],
                                                     excluded=", ".join(map(str, hist.get("excluded_seasons", []))) or "none")},
                       "source_ids": ["cfbd"], "facets": {"school": [program], "subject": ["history"], "period": ["2016-2025"]},
                       "epistemic": "derived_statistic", "verification": "registered", "provenance": "derived", "links": [self.link("documents", hev)]})

    # ---------------------------------------------------------------- AN
    def models(self):
        report, path = read_json("data/season-2026-report.json")
        ev = self.evidence(path)
        code = {name: hashlib.sha256((ROOT / "src/cfb_analytics" / name).read_bytes()).hexdigest()
                for name in ("model.py", "pipeline.py", "predictions.py", "dual_projection.py", "dual_publish.py", "cfp.py")}
        self.models_ids = {}
        for key, title, files, extra in [
                ("official", "Official Model (Incumbent)", ["model.py", "pipeline.py", "predictions.py"], report["model_metadata"]),
                ("standard", "Standard Model", ["dual_projection.py", "dual_publish.py"], {"variant": "standard"}),
                ("momentum", "Momentum Model", ["dual_projection.py", "dual_publish.py"], {"variant": "momentum"})]:
            rid = cfa_id("model_version", f"{key}/{SEASON}")
            self.models_ids[key] = rid
            self.file({"record_id": rid, "kind": "model_version", "title": title,
                       "payload": {"model": key, "code_sha256": {f: code[f] for f in files}, "methodology_changed": False,
                                   "validated_runtime": "CPython 3.11", "metadata": extra},
                       "source_ids": ["cfa-models"], "facets": {"subject": ["models", key], "season": [str(SEASON)]},
                       "epistemic": "analytical_conclusion", "verification": "registered", "provenance": "derived",
                       "links": [self.link("documents", ev)]})
        cfp = report["cfp"]
        self.simulation_id = cfa_id("cfp_simulation", f"official/{SEASON}/{report['generated_at']}")
        self.file({"record_id": self.simulation_id, "kind": "cfp_simulation", "title": f"{SEASON} CFP Simulation (Official Model)",
                   "payload": {"generated_at": report["generated_at"], "simulations": cfp["simulations"], "seed": cfp["seed"],
                               "scenario": cfp["scenario"], "field_source": cfp["field_source"], "methodology": cfp["methodology"],
                               "teams": [dict(t, team_id=self.school(t["team"])) for t in cfp["teams"]]},
                   "source_ids": ["cfa-models"], "facets": {"season": [str(SEASON)], "subject": ["cfp", "simulation"], "competition": [f"cfp-{SEASON}"]},
                   "epistemic": "prediction", "verification": "registered", "provenance": "derived",
                   "links": [self.link("uses_methodology", self.models_ids["official"]), self.link("derived_from", self.selection_id, True),
                             self.link("documents", ev)]})

    def forecasts(self):
        history, path = read_json("data/pregame-2026-history.json")
        ev = self.evidence(path, "Official 2026 pregame forecast archive")
        report, _ = read_json("data/season-2026-report.json")
        model = self.models_ids["official"]
        with self.catalog.transaction():
            for key, f in sorted(history.items()):
                self._forecast(f, f.get("forecast_recorded_at"), model, ev, "archived pregame forecast")
            for f in report["predictions"]:
                self._forecast(f, report["generated_at"], model, ev, "currently published forecast")
        post, ppath = read_json("web/public/postseason-2026.json")
        pev = self.evidence(ppath, "Published postseason forecasts")
        for g in post["games"]:
            if g.get("prediction"):
                f = dict(g["prediction"], game_id=g["game_id"], home=g["home"], away=g["away"], confidence=None)
                self._forecast(f, post["ratings_from"], model, pev, "currently published forecast", pin_game=True)

    def _forecast(self, f, issued_at, model, ev, mode, pin_game=False):
        game = self.game_ids.get(f["game_id"])
        home, away = self.school(f["home"]), self.school(f["away"])
        rid = cfa_id("forecast", f"official/{f['game_id']}/{issued_at}")
        if rid in self.versions:
            return
        links = [self.link("uses_methodology", model), self.link("documents", ev)]
        if game and mode.startswith("archived") and not _before_kickoff(issued_at, self.catalog.resolve(game)):
            # Library audit finding (forecast chronology): a forecast recorded at or after kickoff is never a pregame
            # forecast. Production already excludes these (pipeline: published < kickoff); the catalog now says so too.
            mode = AFTER_KICKOFF
        if game:
            # Upcoming-game forecasts depend on the exact game version they were computed for, so a later kickoff
            # or result marks them Update Pending; archived pregame forecasts only cite the game.
            links.append(self.link("forecasts", game, dependency=pin_game))
        self.file({"record_id": rid, "kind": "forecast", "title": f"Official Forecast: {f['away']} at {f['home']}",
                   "payload": {"model": "official", "provider_game_id": f["game_id"], "game_id": game, "home_id": home, "away_id": away,
                               "home": f["home"], "away": f["away"], "predicted_winner": f["predicted_winner"],
                               "home_margin": f["home_margin"], "home_win_probability": f["home_win_probability"],
                               "confidence": f.get("confidence"), "issued_at": issued_at, "archive_mode": mode},
                   "source_ids": ["cfa-models"], "facets": {"school": [x for x in (home, away) if x], "season": [str(SEASON)],
                                                            "subject": ["forecasts", "official"], **({"game": [game]} if game else {})},
                   "epistemic": "prediction", "verification": "registered", "provenance": "imported_archive" if mode.startswith("archived") else "derived",
                   "event_at": issued_at, "links": links})

    def accountability_and_archives(self):
        for rel, title in [("web/public/v5-forecast-evaluation.json", "Forecast Evaluation"),
                           ("data/v2-research-summary.json", "Historical Forecast Accuracy 2022-2025")]:
            data, path = read_json(rel)
            ev = self.evidence(path)
            self.file({"record_id": cfa_id("accountability_result", rel), "kind": "accountability_result", "title": title,
                       "payload": data if len(json.dumps(data)) < 1_500_000 else {"registered_file": rel},
                       "source_ids": ["cfa-models"], "facets": {"subject": ["accountability"]}, "epistemic": "derived_statistic",
                       "verification": "registered", "provenance": "derived", "links": [self.link("documents", ev)]})
        for folder, title in [("docs/evidence/v9/pregame", "V9 Pregame Forecast Archive"),
                              ("docs/evidence/v10/synchronized", "Synchronized Three-Model Pregame Archive"),
                              ("docs/evidence/v9/strength-history", "Strength History Archive")]:
            base = ROOT / folder
            files = sorted(p for p in base.rglob("*") if p.is_file()) if base.exists() else []
            if not files:
                continue
            members = [{"path": str(p.relative_to(ROOT)), "sha256": digest(p.read_bytes()), "bytes": p.stat().st_size} for p in files]
            self.file({"record_id": cfa_id("forecast_archive", folder), "kind": "forecast_archive", "title": title,
                       "payload": {"folder": folder, "files": members, "policy": "append-only; authentic issued forecasts are never rewritten"},
                       "source_ids": ["cfa-models"], "facets": {"subject": ["forecasts", "archive"], "season": [str(SEASON)]},
                       "epistemic": "prediction", "verification": "registered", "provenance": "imported_archive", "scope": "metadata"})

    # ---------------------------------------------------------------- RS
    def research(self):
        data, path = read_json("web/public/v10-research.json")
        ev = self.evidence(path, "Research lab registry and findings")
        protocol = cfa_id("protocol", "v10-research/protocol")
        self.file({"record_id": protocol, "kind": "protocol", "title": "Research Lab Protocol", "payload": data["protocol"],
                   "source_ids": ["cfa-research"], "facets": {"subject": ["research", "protocol"]}, "epistemic": "analytical_conclusion",
                   "verification": "registered", "provenance": "derived", "links": [self.link("documents", ev)]})
        kinds = {"supported": ("finding", "analytical_conclusion"), "not supported": ("null_result", "analytical_conclusion"),
                 "descriptive": ("finding", "derived_statistic"), "awaiting data": ("question", "unresolved_question")}
        for study in data["studies"]:
            kind, epistemic = kinds.get(study["conclusion"], ("finding", "hypothesis"))
            self.file({"record_id": cfa_id("study", "v10-research/" + study["id"]), "kind": kind, "title": f"{study['id']}: {study['title']}",
                       "payload": study, "source_ids": ["cfa-research"],
                       "facets": {"subject": ["research", study["kind"]], "discipline": ["Predictive Research"]},
                       "epistemic": epistemic, "verification": "registered", "provenance": "derived",
                       "links": [self.link("derived_from", protocol), self.link("documents", ev)]})
        for item in data["agenda"]["items"]:
            self.file({"record_id": cfa_id("question", "v10-agenda/" + item["id"]), "kind": "question", "title": item["question"][:140],
                       "payload": item, "source_ids": ["cfa-research"], "facets": {"subject": ["research", "agenda"]},
                       "epistemic": "unresolved_question", "verification": "registered", "provenance": "derived", "links": [self.link("documents", ev)]})

    # ---------------------------------------------------------------- SC / HI: football expertise
    def expertise(self):
        """File the first-party concept library (data/knowledge/football-concepts.json) with its relationships."""
        data, path = read_json("data/knowledge/football-concepts.json")
        ev = self.evidence(path, "Football concept library (first-party reference)")
        # Owner direction 2026-12-09: dated claims are re-evaluated against the practical public-knowledge ledger.
        from . import public_knowledge
        from .discovery import load_all
        ledger = load_all(source(public_knowledge.LEDGER))   # base ledger plus accepted discovery batches
        review_path = source(public_knowledge.REVIEW)
        review = json.loads(Path(review_path).read_bytes()) if Path(review_path).exists() else None
        # Librarian corrections to concept-library entries (independent audit reconciliation 2026-12-11) keep their history.
        entries = {e["id"]: e for e in public_knowledge.apply_record_corrections(data["entries"], review)}
        rid = {key: cfa_id(e["kind"], "football-concepts/" + key) for key, e in entries.items()}
        ledger = public_knowledge.apply_review(ledger, review, public_knowledge.restricted_hosts(source(public_knowledge.HOST_REGISTER)))
        done = set()

        def file_entry(key, trail=()):
            if key in done:
                return
            if key in trail:
                raise ValueError(f"concept relation cycle: {' -> '.join(trail + (key,))}")
            e = entries[key]
            for rel in e.get("relations", []):
                file_entry(rel["target"], trail + (key,))
            epistemic, verification = CONCEPT_EVIDENCE[e["evidence_status"]]
            public = public_knowledge.reevaluate(e, ledger)
            relabel = {}
            if public:
                epistemic, verification, entry = public
                if e["evidence_status"] == "pending_citation" and verification == "verified":
                    # Verified under the practical standard: the payload says so instead of keeping the filing-time label.
                    relabel = {"evidence_status": "practical_reference", "evidence_status_at_filing": "pending_citation"}
            payload = {**{k: v for k, v in e.items() if k != "relations"}, **relabel,
                       **({"public_knowledge": {"entry": entry["id"], "status": entry["status"], "knowledge": entry["knowledge"],
                                                "sources": entry["sources"]}} if public else {}),
                       "evidence_meaning": PRACTICAL_REFERENCE if relabel else data["evidence_statuses"][e["evidence_status"]],
                       "relations": [{"type": r["type"], "meaning": data["relation_types"][r["type"]], "target": rid[r["target"]],
                                      "target_key": r["target"]} for r in e.get("relations", [])],
                       "authorship": data["authorship"]}
            facets = {"subject": ["football knowledge", e["domain"]], "discipline": ["Football Expertise"], "scheme": [key]}
            if e.get("year"):
                facets["period"] = [str(e["year"])]
            self.file({"record_id": rid[key], "kind": e["kind"], "title": e["title"], "payload": payload, "source_ids": ["cfa-editorial"],
                       "facets": facets, "epistemic": epistemic, "verification": verification, "provenance": "derived",
                       "links": [self.link("documents", ev)] + [self.link("related_to", rid[r["target"]]) for r in e.get("relations", [])]})
            done.add(key)

        for key in entries:
            file_entry(key)
        self.public_knowledge = public_knowledge.file_all(self, ledger, data)
        # Ninth pass: the six expertise departments deepen the library and name the indicators that bear on each entry.
        from . import expertise as departments
        self.expertise_departments = departments.file_all(self, concepts=data)

    def acquisition(self):
        """Run the committed source inventory and expertise review through the ten-stage acquisition process."""
        from .acquisition import run
        self.acquisition_report = run(self)

    # ---------------------------------------------------------------- EV: operations and evidence
    def operations(self):
        record = ROOT / "docs/knowledge/operational-failure-register.json"
        if not record.exists():
            return
        data = json.loads(record.read_bytes())
        ev = self.evidence(record, "Operational failure register")
        for item in data["incidents"]:
            self.file({"record_id": cfa_id("incident", item["id"]), "kind": "incident", "title": item["title"], "payload": item,
                       "source_ids": ["cfa-operations"], "facets": {"subject": ["operations", "incident"], "season": [str(SEASON)]},
                       "verification": "verified", "provenance": "observed", "links": [self.link("documents", ev)]})

    def evidence_archive(self):
        count = 0
        with self.catalog.transaction():
            for path in sorted((ROOT / "docs/evidence").rglob("*")):
                if path.is_file():
                    self.evidence(path)
                    count += 1
        self.report["evidence_files_scanned"] = count

    def handoff(self):
        manifest = ROOT / "handoff/chatgpt-work/PRESERVATION-MANIFEST.json"
        data = json.loads(manifest.read_bytes())
        ev = self.evidence(manifest, "ChatGPT Work handoff preservation manifest")
        self.file({"record_id": cfa_id("study_run", "chatgpt-work/master-knowledge-architecture"), "kind": "study_run",
                   "title": "Master Knowledge Architecture Proof (ChatGPT Work)",
                   "payload": {"packages": data["package_archives_sha256"], "status_counts": data["status_counts"],
                               "reproduced": {"contract_tests": 28, "http_checks": 18, "records": 187, "versions": 188,
                                              "runtime": "CPython 3.11.18", "date": "2026-12-07"}},
                   "source_ids": ["cfa-research"], "facets": {"subject": ["architecture", "research"], "discipline": ["Statistical Data Research"]},
                   "epistemic": "analytical_conclusion", "verification": "registered", "provenance": "imported_archive",
                   "links": [self.link("documents", ev)]})


def organization_registry(write=True):
    """Create/extend the committed organization registry from repository data (append-only)."""
    report = read_json("data/season-2026-report.json")[0]
    games = read_json("data/cfbd-2026-games.json")[0]["games"]
    post = read_json("data/cfbd-2026-postseason.json")[0]["games"]
    announced = read_json("data/postseason-announced-2026.json")[0]["games"]
    fbs = [(row["team"], conf) for conf, rows in report["conference_standings"].items() for row in rows]
    conferences = [c if c != "Independent" else "FBS Independents" for c in report["conference_standings"]]
    fbs_names = {n for n, _ in fbs}
    others = {g[s] for g in games + post + announced for s in ("home", "away")} - fbs_names
    previous = load_registry()
    registry = build_registry(fbs, conferences, others, previous)
    for o in registry["organizations"]:
        if o["name"] == "FBS Independents" and "Independent" not in o["aliases"]:
            o["aliases"].append("Independent")
            o["provider_keys"].append({"namespace": "cfbd-conference-name", "key": "Independent"})
    if write:
        REGISTRY_PATH.parent.mkdir(parents=True, exist_ok=True)
        REGISTRY_PATH.write_text(json.dumps(registry, indent=1, ensure_ascii=False) + "\n")
    return registry


AFTER_KICKOFF = "recorded after kickoff (not a pregame forecast; excluded from pregame accountability)"


def _before_kickoff(issued_at, game):
    """The production rule (cfb_analytics.pipeline): a forecast counts as pregame only if recorded before kickoff."""
    def aware(value):
        try:
            t = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        except (TypeError, ValueError):
            return None
        return t.astimezone(timezone.utc) if t.tzinfo else None
    kickoff = aware((game.get("payload") or {}).get("start_date")) if game.get("available") else None
    recorded = aware(issued_at)
    return recorded is not None and kickoff is not None and recorded < kickoff


def populate(catalog: Catalog, history: bool = True, identities: Identities | None = None):
    """Current-season knowledge, then (history=True) the retained 2016-2025 record and every engine input."""
    identities = identities or Identities(load_registry())
    imp = Importer(catalog, identities)
    for step in (imp.sources, imp.organizations, imp.season, imp.games, imp.rankings, imp.selection, imp.championships,
                 imp.coaches, imp.statistics, imp.recruiting_and_history, imp.models, imp.forecasts,
                 imp.accountability_and_archives, imp.research, imp.expertise, imp.acquisition, imp.operations, imp.evidence_archive, imp.handoff):
        step()
    imp.history_report = None
    if history:
        from .history import History
        imp.history_report = History(imp).run()
        # Cross-cabinet investigations need the 2016-2025 record, so they run after the history is filed.
        from .investigations import file_all
        imp.investigations = file_all(imp)
        # Owner-approved team-level acquisition (2014-2015 backfill, returning production, special teams, portal counts),
        # then research cycle 2: every registered study re-runs on the enlarged record and changed results are versioned.
        from .backfill import file_acquired
        from .research_cycle import rerun
        imp.acquired = file_acquired(imp)
        if imp.acquired.get("status") == "filed":
            for gap in imp.history_report.get("gaps", []):
                if gap["seasons"] == [2014, 2015]:
                    gap["status"] = "closed"
                    gap["closed_by"] = ("owner-approved team-level acquisition (CollegeFootballData, existing terms); "
                                        f"{sum(imp.acquired.get(str(y), {}).get('games_filed', 0) for y in (2014, 2015))} games filed, "
                                        "provider season records reconciled")
        imp.research_cycle = rerun(imp, reason="Approved team-level acquisition filed: 2014-2015 seasons, returning "
                                                "production, special teams and transfer-portal counts") if imp.acquired.get("status") == "filed" else None
        # P8: the institutional learning workflow, demonstrated on the acquired topics and refused for person-level names.
        from .learning_workflow import demonstrate
        imp.learning = demonstrate(imp) if imp.research_cycle else None
        # Seventh pass: data-quality reconciliation of the acquired shares, then the public discovery cycle (agenda,
        # batches, connections, next gaps) on the final state of the catalog.
        from . import discovery, reconciliation
        imp.reconciliation = reconciliation.file(imp) if imp.acquired.get("status") == "filed" else None
        imp.discovery = discovery.file_cycle(imp)
        # Tenth pass: candidate references from approved public discovery runs (DR-11; none until the owner runs it).
        from . import public_discovery
        imp.discovery["approved_discovery_items"] = public_discovery.file_candidates(imp)
        # Owner decision DR-11 (2026-12-10): learning cycles turn a gap into studied, validated, filed knowledge.
        from . import learning_cycle
        imp.discovery["learning_cycles"] = learning_cycle.file_cycles(imp)
        # Research contributor intake (operational transition): accepted contributions file through the same path.
        from . import research_intake
        imp.discovery["contributions"] = learning_cycle.file_cycles(imp, research_intake.CONTRIBUTIONS, research_intake.validate,
                                                                    "Research contribution")
    # Library Administration: records the librarians quarantined stay withdrawn from public retrieval on every rebuild
    # (reversible control events; history is kept).
    from . import library
    imp.quarantine = library.apply_quarantine(catalog)
    return imp


def quarterfinal_bracket(official, home, away):
    """Classify a calendar listing against the official 12-team bracket: bye seed s meets the winner of the
    first-round game hosted by seed 9 - s (1 v 8/9, 2 v 7/10, 3 v 6/11, 4 v 5/12). A listing that names a
    first-round team is conditional on that team winning; nothing is inferred for any other pairing."""
    seeds = {s["team"]: s["seed"] for s in official["seeds"]}
    if home not in seeds or away not in seeds:
        return None
    bye, other = sorted((home, away), key=lambda t: seeds[t])
    if seeds[bye] > 4 or seeds[other] <= 4:
        return None
    game = next((f for f in official["first_round"] if f["home_seed"] == 9 - seeds[bye]), None)
    if not game or other not in (game["home"], game["away"]):
        return None
    return {"home_seed": seeds[home], "away_seed": seeds[away], "participation": "conditional",
            "condition": f"{other} must win the CFP First Round game {game['away']} at {game['home']}",
            "bracket_basis": "official 12-team format: seed s hosts the winner of seed 9-s's first-round game"}
