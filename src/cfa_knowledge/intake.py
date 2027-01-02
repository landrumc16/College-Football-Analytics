"""Universal intake: the existing acquisition mechanisms, connected to the filing service.

The mechanisms keep their own acquisition code and write the artifacts they always write (CFBD refresh:
data/cfbd-<season>-games.json and -postseason.json; poll_refresh: data/poll-<season>-snapshot.json; cfp_selections:
data/cfp-selections-<season>.json; rapid results / event watcher: web/public/fast-results.json). Intake reads one
artifact, classifies every row against the catalog, files what changed through FilingService, and records a run
receipt. There is no page-specific processing: every destination reads the published generation.

Classification (per row): new, unchanged, kickoff_change, result, correction, update, stale_refused, conflict,
held_for_review, identity_case. The catalog's own rules decide stale and conflicting claims; intake records them.
A whole artifact files atomically: an interruption leaves the catalog exactly as it was, and a rerun completes it.
"""
from __future__ import annotations

import hashlib
import json
import time
from collections import Counter
from datetime import datetime
from pathlib import Path
from urllib.parse import urlsplit

from .catalog import Catalog
from .filing import FilingService
from .identity import Identities, cfa_id, load_registry
from .importers import ROOT, cfp_round, quarterfinal_bracket

GAME_FIELDS = ("home", "away", "neutral_site", "start_date", "completed", "home_score", "away_score", "week")
CFBD_HOST = "api.collegefootballdata.com"
ADJUDICATORS = {"owner", "librarian"}


def _host(url):
    try:
        return (urlsplit(str(url or "")).hostname or "").lower()
    except ValueError:
        return ""


def correction_evidence(event, home_score, away_score):
    """Whether a rapid-results event carries the evidence rapid_results.review records when it closes a dispute as
    corrected: the reconciliation outcome "official_sources_agree_with_cfbd", a CFBD report of this score from the
    provider's host, and an official report of this score from at least two distinct publishers. The status label is
    never evidence on its own."""
    if not isinstance(event, dict) or (event.get("reconciliation") or {}).get("status") != "official_sources_agree_with_cfbd":
        return False
    score = (home_score, away_score)
    ev = [x for x in event.get("competing_evidence") or [] if isinstance(x, dict) and (x.get("home_score"), x.get("away_score")) == score]
    provider = any(x.get("source") == "cfbd" and _host(x.get("url")) == CFBD_HOST for x in ev)
    publishers = {str(p).strip().lower() for x in ev if x.get("source") == "official"
                  for p in (x.get("publishers") or []) if isinstance(p, str) and p.strip()}
    return provider and len(publishers) >= 2


class Interrupted(RuntimeError):
    """Raised by the fault-injection hook to simulate a crash part-way through an artifact."""


class Intake:
    def __init__(self, catalog: Catalog, identities: Identities | None = None, fail_after: int | None = None):
        self.catalog = catalog
        self.filing = FilingService(catalog)
        self.ids = identities or Identities(load_registry())
        self.fail_after = fail_after  # tests: raise after this many filings inside one artifact

    # ------------------------------------------------------------------------------------------------ shared
    def _file(self, envelope):
        outcome = self.filing.file(envelope)
        if outcome["outcome"] == "review_required":
            return None, outcome["receipt"]["error"]
        return outcome["result"], None

    def _season(self, season):
        """Season transition: a new season gets its season and FBS competition records on first sight."""
        sid = cfa_id("season", f"football/{season}")
        if not self.catalog.resolve(sid)["available"]:
            self._file({"record_id": sid, "kind": "season", "title": f"{season} College Football Season",
                        "payload": {"season": season, "football_season_spans_calendar_years": True, "phase": "opened by intake"},
                        "source_ids": ["cfbd"], "facets": {"season": [str(season)], "subject": ["season"]}, "verification": "verified"})
            self._file({"record_id": cfa_id("competition", f"fbs/{season}"), "kind": "competition", "title": f"{season} FBS Season",
                        "payload": {"season": season, "division": "FBS"}, "source_ids": ["cfbd"],
                        "facets": {"season": [str(season)], "competition": [f"fbs-{season}"]}, "verification": "verified",
                        "links": [{"predicate": "belongs_to_season", "target": sid, "version": 1, "dependency": False}]})
        return sid

    def _known(self, record_id):
        """Filed before, whether or not it is current: a retired listing is never filed again as new."""
        with self.catalog.connect() as c:
            return c.execute("SELECT 1 FROM records WHERE id=?", (record_id,)).fetchone() is not None

    def _receipt(self, mechanism, source, artifact, observed, outcomes, rows, seconds, extra=None):
        rid = cfa_id("run_receipt", f"intake/{mechanism}/{observed}")
        existing = self.catalog.resolve(rid)
        if existing["available"]:
            return rid  # the same artifact again (a retry): the first receipt stands
        self._file({"record_id": rid, "kind": "run_receipt", "title": f"Intake: {mechanism}, observed {observed}",
                    "payload": {"mechanism": mechanism, "source_id": source, "artifact": artifact, "observed_at": observed,
                                "rows": rows, "outcomes": dict(outcomes), "seconds": seconds, **(extra or {})},
                    "source_ids": [source], "facets": {"subject": ["acquisition", "run-receipt", mechanism]},
                    "verification": "verified", "provenance": "observed"})  # the artifact's claimed time stays in the payload
        return rid

    def _tick(self, count):
        if self.fail_after is not None and count >= self.fail_after:
            raise Interrupted(f"simulated interruption after {count} filings")

    # ------------------------------------------------------------------------------------------------ games
    def _classify(self, old, new):
        if old is None:
            return "result" if new["completed"] else "new"
        if all(old.get(k) == new.get(k) for k in GAME_FIELDS):
            # Same score, newer standing: an official-source provisional final later confirmed (or the reverse never
            # happens: a confirmed final is not downgraded, see _game).
            standing = old.get("result_status") or ("confirmed" if old.get("completed") else None)
            if new.get("completed") and "result_status" in new and new["result_status"] != standing:
                return "confirmation"
            return "unchanged"
        if old.get("completed") and new["completed"]:
            return "correction"
        if new["completed"] and not old.get("completed"):
            return "result"
        if old.get("start_date") != new.get("start_date"):
            return "kickoff_change"
        return "update"

    def games(self, snapshot, mechanism="cfbd_refresh", source="cfbd", artifact=None):
        """A CFBD games or postseason snapshot, or any artifact with the same row contract."""
        started = time.monotonic()
        observed, season = snapshot["retrieved_at"], snapshot["season"]
        outcomes, filed, events = Counter(), 0, []
        self.held = []
        season_id = self._season(season)  # its own commit: reads inside the artifact transaction must see it
        with self.catalog.transaction():
            for g in snapshot["games"]:
                outcome = self._game(g, season, observed, source, season_id, snapshot.get("season_type"), provider=source == "cfbd")
                outcomes[outcome] += 1
                if outcome not in {"unchanged", "stale_refused", "conflict", "held_for_review", "identity_case"}:
                    filed += 1
                    events.append({"provider_game_id": g["game_id"], "outcome": outcome})
                    self._tick(filed)
            receipt = self._receipt(mechanism, source, artifact, observed, outcomes, len(snapshot["games"]),
                                    round(time.monotonic() - started, 3), {"season": season, "changes": events[:200], "held": self.held[:200]})
        return {"mechanism": mechanism, "observed_at": observed, "outcomes": dict(outcomes), "receipt": receipt}

    def _game(self, g, season, observed, source, season_id, season_type, result_status=None, result_source=None, provider=False,
              evidence=None):
        """One game row. provider: the row comes from a provider snapshot acquisition (Intake.games with the CFBD source),
        the only path that can carry the provider's own authority. evidence: the rapid-results event, for corrections."""
        home, away = self.ids.school(g["home"]), self.ids.school(g["away"])
        if not home or not away:
            return "identity_case"
        rid = cfa_id("game", f"cfbd-game/{g['game_id']}")
        current = self.catalog.resolve(rid)
        old = current["payload"] if current["available"] else None
        completed = bool(g.get("completed"))
        core = {"provider_game_id": g["game_id"], "season": season, "week": g.get("week"), "home_id": home, "away_id": away,
                "home": g["home"], "away": g["away"], "neutral_site": bool(g.get("neutral_site")), "start_date": g.get("start_date"),
                "completed": completed, "home_score": g.get("home_score") if completed else None,
                "away_score": g.get("away_score") if completed else None}
        if completed and result_status:
            core.update(result_status=result_status, result_source=result_source)
        elif completed and old and old.get("result_status") and provider:
            # The provider's own final for a game first filed from official sources: confirmed when scores agree. A
            # different score against an accepted official final is a conflict case (_correction_authorized); against a
            # provisional single-publisher final it is a correction, filed as a new version with the earlier one kept.
            core.update(result_status="confirmed", result_source="https://api.collegefootballdata.com/games")
        if old and old.get("completed") and core.get("result_status") == "provisional" \
                and (old.get("home_score"), old.get("away_score")) == (core["home_score"], core["away_score"]):
            # A stronger standing is never downgraded by a single publisher's matching final: a confirmed or corrected
            # official final, or the provider's own final (no result_status), keeps its standing.
            if old.get("result_status") in {"confirmed", "corrected"}:
                core["result_status"], core["result_source"] = old["result_status"], old.get("result_source")
            elif old.get("result_status") is None:
                core.pop("result_status", None)
                core.pop("result_source", None)
        label = g.get("label") or None
        payload = dict(old or {"season_type": season_type or ("regular" if (g.get("week") or 0) <= 16 else "postseason"),
                               "label": label, "round": cfp_round(label), "venue": g.get("venue"),
                               "competition": f"fbs-{season}" if (season_type or "regular") == "regular" else None}, **core)
        outcome = self._classify(old, payload)
        if outcome == "unchanged":
            return outcome
        if outcome == "correction" and not self._correction_authorized(rid, old, core, provider, evidence):
            newest = self.catalog.newest_observation(rid)
            if newest and observed and observed < newest:
                return "stale_refused"           # an older different final: refused as before, no case opened
            # A different final against an accepted one is never an automatic replacement (docs/SCORE-CONFIRMATION.md:
            # "A later different report against a verified final marks it disputed and never replaces it"). It opens a
            # conflict case; the accepted record stands until adjudication.
            self._conflict(rid, g, observed, source, old)
            return "conflict"
        if old and old.get("completed") and not completed:
            # A snapshot that has not caught up (e.g. CFBD after a rapid result) never withdraws a filed final.
            getattr(self, "held", []).append({"provider_game_id": g["game_id"], "reason": "filed final not withdrawn by a snapshot that lacks it"})
            return "held_for_review"
        facets = current["facets"] if old else {"school": sorted({home, away}), "game": [rid], "season": [str(season)]}
        facets = {k: v for k, v in facets.items() if k not in {"information_type", "source"}}
        title = current["title"] if old else f"{g['away']} {'vs.' if core['neutral_site'] else 'at'} {g['home']}"
        envelope = {"record_id": rid, "kind": "game", "title": title, "payload": payload, "source_ids": [source],
                                    "facets": facets, "aliases": [] if old else [{"namespace": "cfbd-game", "key": str(g["game_id"])}],
                                    "links": [] if old else [{"predicate": "belongs_to_season", "target": season_id,
                                                              "version": self.catalog.resolve(season_id)["version"], "dependency": False}],
                                    "verification": ("provisional" if core.get("result_status") == "provisional" else "verified")
                                                    if completed else "provisional",
                                    # "observed" only for a provider snapshot: result_origin reads it as the provider's own filing.
                                    "provenance": "official_reported" if source == "school-calendars" else "observed" if provider else "derived",
                                    "observed_at": observed, "event_at": core["start_date"],
                                    "expected_version": current["version"] if old else 0}
        result, error = self._file(envelope)
        if not result and "stale observation" in error and completed and old and not old.get("completed"):
            # An older final for a game the current version, retrieved later, still shows unplayed: retrieval time alone is
            # not superior evidence (owner decision 2027-01-01). Only the result is taken from the older observation; the
            # current schedule information is kept. The catalog checks the exception itself (Catalog.put).
            result, error = self._file({**envelope, "reports_absent_state": True,
                                        "payload": {**old, **{k: payload.get(k) for k in Catalog.RESULT_FIELDS if k in payload}}})
        if result:
            if completed and outcome in ("correction", "confirmation", "result"):
                self._close_cases(rid, payload, {"authority": "provider" if provider else "rapid_evidence" if evidence else source,
                                                 "observed_at": observed, "source": result_source or source})
            return outcome
        if "stale observation" in error:
            return "stale_refused"
        if "same-time conflicting" in error:
            self._conflict(rid, g, observed, source, old)
            return "conflict"
        getattr(self, "held", []).append({"provider_game_id": g["game_id"], "reason": error})
        return "held_for_review"

    def _correction_authorized(self, rid, old, new, provider, evidence):
        """Whether a different final may replace the accepted one without adjudication. Authority comes from evidence
        and filed provenance, never from a status label:
          * a rapid-results correction carrying its evidence (correction_evidence: CFBD plus two official publishers);
          * the provider revising its own final: this row is a provider snapshot, and the stored version that filed the
            current score was itself a provider snapshot filing (Catalog.result_origin), with no official standing;
          * a provisional (single-publisher) final superseded by the provider's snapshot.
        Everything else, including any uncertainty about who filed the standing result, is a conflict (adjudication)."""
        if new.get("result_status") == "corrected" and correction_evidence(evidence, new.get("home_score"), new.get("away_score")):
            return True
        standing = old.get("result_status")
        if standing == "provisional":
            return provider
        if standing is None and provider and new.get("result_status") is None:
            origin = self.catalog.result_origin(rid)
            return bool(origin) and origin["sources"] == ["cfbd"] and origin["provenance"] == "observed"
        return False

    def _open_cases(self, rid):
        return [c for c in self.catalog.current(["conflict_case"]) if c["payload"].get("game_id") == rid
                and c["payload"].get("status") == "open"]

    def _close_cases(self, rid, payload, resolution):
        """Close the open conflict cases of a game whose claims the accepted result now matches, recording the authority
        and evidence. A case whose claims the accepted result does not match stays open."""
        score = (payload.get("home_score"), payload.get("away_score"))
        for case in self._open_cases(rid):
            p = case["payload"]
            if not any((c.get("home_score"), c.get("away_score")) == score for c in p.get("claims", [])):
                continue
            self._file({"record_id": case["record_id"], "kind": "conflict_case", "title": case["title"],
                        "payload": {**p, "status": "resolved", "resolution": {**resolution, "accepted": list(score)}},
                        "source_ids": self.catalog.source_ids(case["record_id"]), "facets": case["facets"], "verification": "verified",
                        "observed_at": resolution.get("observed_at"), "expected_version": case["version"]})

    # ------------------------------------------------------------------------------------------------ adjudication
    def adjudications(self, doc, mechanism="score_adjudication"):
        """Apply reviewed adjudication decisions (operations/score-adjudications.json): the only path by which a person
        resolves a conflict case. Each decision must name an open case, choose one of its claims, be made by an
        authorized adjudicator (owner or librarian) at a timezone-aware time not older than the game's newest observation,
        and cite at least one https evidence URL. Applying a decision files the chosen result (corrected when it differs
        from the accepted one), closes the case with the decision and evidence, and keeps every earlier version.
        Reapplying is idempotent. Returns per-decision outcomes."""
        out = {}
        with self.catalog.transaction():
            for d in (doc or {}).get("decisions", []):
                out[d.get("case_id")] = self._adjudicate(d)
        return out

    def _adjudicate(self, d):
        case = self.catalog.resolve(d.get("case_id") or "")
        if not case["available"] or case["kind"] != "conflict_case":
            return "refused: unknown case"
        p = case["payload"]
        if p.get("status") != "open":
            return "already_resolved" if (p.get("resolution") or {}).get("decision_id") == d.get("decision_id") else "refused: case not open"
        if d.get("authority") not in ADJUDICATORS or not str(d.get("decided_by") or "").strip() or not str(d.get("decision_id") or "").strip():
            return "refused: authority"
        try:
            at = datetime.fromisoformat(str(d.get("decided_at")).replace("Z", "+00:00"))
        except ValueError:
            return "refused: decided_at"
        if at.tzinfo is None:
            return "refused: decided_at"
        evidence = d.get("evidence")
        if not isinstance(evidence, list) or not evidence or not all(
                isinstance(e, dict) and _host(e.get("url")) and str(e.get("url")).startswith("https://") for e in evidence):
            return "refused: evidence"
        score = d.get("accepted") or {}
        accepted = (score.get("home_score"), score.get("away_score"))
        if not any((c.get("home_score"), c.get("away_score")) == accepted for c in p.get("claims", [])):
            return "refused: accepted score is not one of the case's claims"
        rid = p["game_id"]
        game = self.catalog.resolve(rid)
        newest = self.catalog.newest_observation(rid)
        if newest and datetime.fromisoformat(newest.replace("Z", "+00:00")) > at:
            return "refused: newer observations since the decision (re-adjudicate)"
        g = game["payload"]
        resolution = {"authority": d["authority"], "decided_by": d["decided_by"], "decision_id": d["decision_id"],
                      "evidence": evidence, "observed_at": at.isoformat()}
        if (g.get("home_score"), g.get("away_score")) != accepted:
            result, error = self._file({
                "record_id": rid, "kind": "game", "title": game["title"], "source_ids": self.catalog.source_ids(rid), "facets": game["facets"],
                "payload": {**g, "completed": True, "home_score": accepted[0], "away_score": accepted[1],
                            "result_status": "corrected", "result_source": f"adjudication:{d['decision_id']}"},
                "verification": "verified", "provenance": "derived", "observed_at": at.isoformat(), "event_at": g.get("start_date"),
                "expected_version": game["version"]})
            if not result:
                return f"refused: {error}"
        self._file({"record_id": case["record_id"], "kind": "conflict_case", "title": case["title"],
                    "payload": {**p, "status": "resolved", "resolution": {**resolution, "accepted": list(accepted)}},
                    "source_ids": self.catalog.source_ids(case["record_id"]), "facets": case["facets"], "verification": "verified",
                    "observed_at": at.isoformat(), "expected_version": case["version"]})
        return "applied"

    def _conflict(self, rid, g, observed, source, old):
        cid = cfa_id("conflict_case", f"intake/{g['game_id']}/{observed}/{source}")
        if self.catalog.resolve(cid)["available"]:
            return
        self._file({"record_id": cid, "kind": "conflict_case", "title": f"Conflicting result claim: {g['away']} at {g['home']}",
                    "payload": {"game_id": rid, "observed_at": observed, "status": "open",
                                "claims": [{"source": "catalog (current)", "home_score": old.get("home_score"), "away_score": old.get("away_score")},
                                           {"source": source, "home_score": g.get("home_score"), "away_score": g.get("away_score")}],
                                "disposition": "canonical state preserved until review"},
                    "source_ids": [source], "facets": {"subject": ["conflict", "score"]}, "verification": "unresolved",
                    "links": [{"predicate": "related_to", "target": rid, "version": self.catalog.resolve(rid)["version"], "dependency": False}]})

    # ------------------------------------------------------------------------------------------------ calendar listings
    def announced(self, doc, mechanism="postseason_announced", season=2026, official=None):
        """Postseason games named by official athletics calendars (data/postseason-announced-{season}.json), filed on
        every cycle so a newly confirmed pairing reaches the library without a rebuild. Only listings production marks
        verified (two official calendars) are filed. A listing of a game the library already holds (same two teams, same
        day) is recorded as corroboration, never as a second game. Identifiers and bracket classification are those of
        the importer, so a rebuild and an incremental cycle file the same records."""
        started, observed = time.monotonic(), doc["retrieved_at"]
        season_id = self._season(season)
        if official is None:
            path = ROOT / f"data/cfp-selections-{season}.json"
            official = json.loads(path.read_bytes()) if path.exists() else None
        outcomes, events = Counter(), []
        with self.catalog.transaction():
            for g in doc.get("games", []):
                if g.get("status") != "verified":
                    outcomes["pending_not_filed"] += 1
                    continue
                home, away = self.ids.school(g["home"]), self.ids.school(g["away"])
                if not home or not away:
                    outcomes["identity_case"] += 1
                    continue
                day = (g.get("start_date") or "")[:10]
                key = f"{season}/{g['home']}|{g['away']}|{day}"
                rid = cfa_id("game", f"school-calendar/{key}")
                if self._known(rid) or any(
                        {r["payload"]["home_id"], r["payload"]["away_id"]} == {home, away} and (r["payload"].get("start_date") or "")[:10] == day
                        for r in self.catalog.current(["game"], facet=("school", home))):
                    outcomes["unchanged"] += 1
                    continue
                bracket = quarterfinal_bracket(official, g["home"], g["away"]) if official else None
                payload = {"provider_game_id": None, "season": season, "week": None, "season_type": "postseason",
                           "home_id": home, "away_id": away, "home": g["home"], "away": g["away"],
                           "neutral_site": bool(g.get("neutral_site")), "start_date": g.get("start_date"), "completed": False,
                           "home_score": None, "away_score": None, "label": g.get("label") or None,
                           "competition": f"cfp-{season}" if bracket else None,
                           "round": "quarterfinal" if bracket else cfp_round(g.get("label")), "venue": g.get("venue"), **(bracket or {})}
                result, error = self._file({
                    "record_id": rid, "kind": "game", "payload": payload, "source_ids": ["school-calendars"],
                    "title": f"{g['away']} vs. {g['home']}" + (f" ({g['label']})" if g.get("label") else ""),
                    "facets": {"school": [home, away], "game": [rid], "season": [str(season)]},
                    "links": [{"predicate": "belongs_to_season", "target": season_id,
                               "version": self.catalog.resolve(season_id)["version"], "dependency": False}],
                    "verification": "verified", "provenance": "official_reported", "observed_at": observed,
                    "event_at": g.get("start_date"), "aliases": [{"namespace": "school-calendar", "key": key}], "expected_version": 0})
                outcomes["filed" if result else "held_for_review"] += 1
                if result:
                    events.append({"record_id": rid, "outcome": "new"})
            receipt = self._receipt(mechanism, "school-calendars", None, observed, outcomes, len(doc.get("games", [])),
                                    round(time.monotonic() - started, 3), {"season": season, "changes": events[:200]})
        return {"mechanism": mechanism, "observed_at": observed, "outcomes": dict(outcomes), "receipt": receipt}

    # ------------------------------------------------------------------------------------------------ fast results
    # Rapid-result standings the library files as game results. Provisional finals are verified by the official-source
    # policy (an official school/conference calendar, or two independent sources) without CFBD; confirmed and corrected
    # finals match the provider. Disputed results are never filed (two sources disagree: they wait for review).
    RESULT_STATUSES = {"confirmed": "confirmed", "corrected": "corrected", "provisional": "provisional"}

    def fast_results(self, doc, mechanism="rapid_results", season=2026):
        """Verified events from the rapid-results artifact (web/public/fast-results.json), filed as results on the games
        the library already knows, independently of CFBD availability. A result for a game the library does not list is
        held (never a new game: phantom games are not created from a score), and an observation older than the filed
        version is refused by the catalog (stale), so older information never replaces a newer verified record."""
        rows, outcomes, per_event = [], Counter(), {}
        for e in doc.get("events", []):
            status = self.RESULT_STATUSES.get(e.get("status"))
            if status == "corrected" and not correction_evidence(e, e.get("home_score"), e.get("away_score")):
                # A "corrected" label without the review's evidence is a single claim: filed (or refused) as provisional.
                outcomes["corrected_without_evidence"] += 1
                status = "provisional"
            if not status:
                outcomes["not_filed_" + str(e.get("status"))] += 1
                per_event[e.get("game_id")] = "not_filed_" + str(e.get("status"))
                continue
            rid = cfa_id("game", f"cfbd-game/{e['game_id']}")
            current = self.catalog.resolve(rid)
            if not current["available"]:
                outcomes["unknown_game_held"] += 1
                per_event[e["game_id"]] = "unknown_game_held"
                continue
            p = current["payload"]
            if (e.get("home") or e.get("away")) and \
                    (self.ids.school(e.get("home") or ""), self.ids.school(e.get("away") or "")) != (p.get("home_id"), p.get("away_id")):
                outcomes["identity_mismatch_held"] += 1
                per_event[e["game_id"]] = "identity_mismatch_held"
                continue
            rows.append(({**{k: p.get(k) for k in GAME_FIELDS}, "game_id": e["game_id"], "completed": True, "label": p.get("label"),
                          "home": p.get("home"), "away": p.get("away"),
                          "home_score": e["home_score"], "away_score": e["away_score"], "observed_at": e.get("observed_at")},
                         status, e.get("source"), e))
        observed = doc.get("generated_at")
        self.held = []
        with self.catalog.transaction():
            for row, status, url, event in rows:
                # Attribution by exact provider host, never a substring. A rapid event never carries provider authority
                # (provider=False): it is a first-party reconciliation, filed as derived.
                source = "cfbd" if _host(url) == CFBD_HOST else "school-calendars"
                outcome = self._game(row, season, row["observed_at"] or observed, source, cfa_id("season", f"football/{season}"), None,
                                     result_status=status, result_source=url, evidence=event if status == "corrected" else None)
                outcomes[outcome] += 1
                per_event[row["game_id"]] = outcome
            receipt = self._receipt(mechanism, "cfa-operations", "web/public/fast-results.json", observed, outcomes, len(rows), 0.0,
                                    {"revision": doc.get("revision"), "held": self.held[:200]})
        return {"mechanism": mechanism, "observed_at": observed, "outcomes": dict(outcomes), "events": per_event, "receipt": receipt}

    # ------------------------------------------------------------------------------------------------ rankings / selection
    def polls(self, snap, mechanism="poll_refresh"):
        season, outcomes = snap["season"], Counter()
        releases = [("AP Top 25", snap["poll_weeks"]["ap_top25"], snap["ap_top25"], snap.get("ap_published_at"), snap.get("ap_retrieved_at")),
                    ("Coaches Poll", snap["poll_weeks"]["coaches_top25"], snap["coaches_top25"], None, snap.get("retrieved_at")),
                    ("CFP Rankings", snap.get("cfp_week"), snap.get("cfp_top25") or [], snap.get("cfp_published_at"), snap.get("retrieved_at"))]
        self._season(season)
        with self.catalog.transaction():
            for poll, week, rows, published, observed in releases:
                if not rows or week is None:
                    outcomes["not_released"] += 1
                    continue
                outcomes[self._release(poll, season, week, rows, published, observed or snap["retrieved_at"])] += 1
            receipt = self._receipt(mechanism, "poll-publishers", "data/poll-snapshot", snap["retrieved_at"], outcomes, len(releases), 0.0)
        return {"mechanism": mechanism, "observed_at": snap["retrieved_at"], "outcomes": dict(outcomes), "receipt": receipt}

    def _release(self, poll, season, week, rows, published, observed):
        ordered = sorted(rows, key=lambda r: r["rank"])
        ids = [self.ids.school(r["team"]) for r in ordered]
        if not all(ids):
            return "identity_case"
        rid = cfa_id("ranking_release", f"{poll}/{season}/week-{week}")
        current = self.catalog.resolve(rid)
        if current["available"] and current["payload"]["ordered_teams"] == ids:
            return "unchanged"
        payload = {"poll": poll, "season": season, "week": week, "ordered_teams": ids, "expected_size": len(ids),
                   "entries": [{"rank": r["rank"], "team_id": i, "team": r["team"], **{k: r[k] for k in ("points", "record") if k in r}}
                               for r, i in zip(ordered, ids)], "published_at": published, "verification_note": "intake"}
        result, error = self._file({"record_id": rid, "kind": "ranking_release", "title": f"{poll}, {season} Week {week}", "payload": payload,
                                    "source_ids": ["official-cfp" if poll == "CFP Rankings" else "poll-publishers"],
                                    "facets": {"season": [str(season)], "subject": ["rankings", poll], "school": list(dict.fromkeys(ids))},
                                    "verification": "verified", "provenance": "official_reported", "observed_at": observed,
                                    "event_at": f"{published}T00:00:00Z" if published and len(published) == 10 else published,
                                    "expected_version": current["version"] if current["available"] else 0})
        if result:
            return "revised" if current["available"] else "new"
        return "stale_refused" if "stale observation" in error else "held_for_review"

    def selection(self, sel, mechanism="cfp_selections"):
        season = sel["season"]
        seeds = [{"seed": s["seed"], "team_id": self.ids.school(s["team"]), "team": s["team"], "cfp_rank": s.get("cfp_rank"),
                  "bye": s.get("bye"), "bid": s.get("bid")} for s in sorted(sel["seeds"], key=lambda s: s["seed"])]
        rid = cfa_id("selection", f"cfp/{season}/official-field")
        current = self.catalog.resolve(rid)
        outcome = "unchanged"
        with self.catalog.transaction():
            if not current["available"] or [s["team_id"] for s in current["payload"]["seeds"]] != [s["team_id"] for s in seeds]:
                result, error = self._file({"record_id": rid, "kind": "selection", "title": f"{season} CFP Official Field and Seeds",
                                            "payload": {"season": season, "seeds": seeds, "announced_at": sel["announced"], "status": sel.get("status"),
                                                        "verification_note": sel.get("verification"), "first_round": sel.get("first_round", [])},
                                            "source_ids": ["official-cfp"], "facets": {"season": [str(season)], "competition": [f"cfp-{season}"],
                                                                                        "subject": ["cfp", "official-selection"],
                                                                                        "school": [s["team_id"] for s in seeds if s["team_id"]]},
                                            "verification": "verified", "provenance": "official_reported", "observed_at": sel.get("retrieved_at"),
                                            "event_at": sel["announced"] if "T" in sel["announced"] else sel["announced"] + "T00:00:00Z",
                                            "expected_version": current["version"] if current["available"] else 0})
                outcome = ("revised" if current["available"] else "new") if result else (
                    "stale_refused" if "stale observation" in error else "held_for_review")
            receipt = self._receipt(mechanism, "official-cfp", "data/cfp-selections", sel.get("retrieved_at") or sel["announced"], {outcome: 1}, 1, 0.0)
        return {"mechanism": mechanism, "outcomes": {outcome: 1}, "receipt": receipt}


    # ------------------------------------------------------------------------------------------------ forecasts
    def forecasts(self, history, mechanism="pregame_archive", season=2026):
        """The immutable pregame forecast ledger (data/pregame-<season>-history.json). A forecast is identified by its game
        and recording time, exactly as the importer files it; a filed forecast is never revised. A ledger row that differs
        from the filed original is held for review and the original stands."""
        from .importers import AFTER_KICKOFF, _before_kickoff
        outcomes, held = Counter(), []
        keys = ("predicted_winner", "home_margin", "home_win_probability")
        with self.catalog.transaction():
            for _, f in sorted(history.items()):
                issued = f.get("forecast_recorded_at")
                rid = cfa_id("forecast", f"official/{f['game_id']}/{issued}")
                current = self.catalog.resolve(rid)
                if current["available"]:
                    same = all(current["payload"].get(k) == f.get(k) for k in keys)
                    outcomes["unchanged" if same else "held_for_review"] += 1
                    if not same:
                        held.append({"record_id": rid, "reason": "ledger row differs from the filed original; original kept"})
                        self._forecast_rewrite(rid, current, f, keys, mechanism)
                    continue
                game = cfa_id("game", f"cfbd-game/{f['game_id']}")
                game_rec = self.catalog.resolve(game)
                home, away = self.ids.school(f["home"]), self.ids.school(f["away"])
                if not game_rec["available"] or not home or not away:
                    outcomes["identity_case"] += 1
                    continue
                game_season = game_rec["payload"].get("season") or season  # the model of the game's own season
                model = cfa_id("model_version", f"official/{game_season}")
                if not self.catalog.resolve(model)["available"]:
                    outcomes["model_missing"] += 1
                    continue
                mode = "archived pregame forecast" if _before_kickoff(issued, game_rec) else AFTER_KICKOFF
                result, error = self._file({
                    "record_id": rid, "kind": "forecast", "title": f"Official Forecast: {f['away']} at {f['home']}",
                    "payload": {"model": "official", "provider_game_id": f["game_id"], "game_id": game, "home_id": home,
                                "away_id": away, "home": f["home"], "away": f["away"],
                                "predicted_winner": f["predicted_winner"], "home_margin": f["home_margin"],
                                "home_win_probability": f["home_win_probability"], "confidence": f.get("confidence"),
                                "issued_at": issued, "archive_mode": mode},
                    "source_ids": ["cfa-models"], "facets": {"school": [home, away], "season": [str(game_season)],
                                                             "subject": ["forecasts", "official"], "game": [game]},
                    "epistemic": "prediction", "verification": "registered", "provenance": "imported_archive",
                    "event_at": issued,
                    "links": [{"predicate": "uses_methodology", "target": model,
                               "version": self.catalog.resolve(model)["version"], "dependency": False},
                              {"predicate": "forecasts", "target": game, "version": game_rec["version"], "dependency": False}]})
                outcomes["new" if result else "held_for_review"] += 1
                if error:
                    held.append({"record_id": rid, "reason": error})
            observed = max((f.get("forecast_recorded_at") or "" for f in history.values()), default="") or None
            receipt = self._receipt(mechanism, "cfa-models", "data/pregame-history", observed, outcomes, len(history), 0.0,
                                    {"held": held[:200]}) if observed else None
        return {"mechanism": mechanism, "observed_at": observed, "outcomes": dict(outcomes), "receipt": receipt}


    def _forecast_rewrite(self, rid, current, row, keys, mechanism):
        """A rewritten ledger row never revises an issued forecast: it opens one conflict case per distinct rewrite."""
        claimed = {k: row.get(k) for k in keys}
        digest = hashlib.sha256(json.dumps(claimed, sort_keys=True).encode()).hexdigest()[:16]
        cid = cfa_id("conflict_case", f"forecast-rewrite/{rid}/{digest}")
        if self.catalog.resolve(cid)["available"]:
            return
        self._file({"record_id": cid, "kind": "conflict_case", "title": f"Rewritten forecast ledger row: {row.get('away')} at {row.get('home')}",
                    "payload": {"forecast_id": rid, "status": "open", "mechanism": mechanism,
                                "claims": [{"source": "catalog (issued original)", **{k: current["payload"].get(k) for k in keys}},
                                           {"source": "ledger (rewritten)", **claimed}],
                                "disposition": "issued forecast preserved; a forecast is never revised after issue"},
                    "source_ids": ["cfa-models"], "facets": {"subject": ["conflict", "forecasts"]}, "verification": "unresolved",
                    "links": [{"predicate": "related_to", "target": rid, "version": current["version"], "dependency": False}]})


ARTIFACTS = {  # mechanism -> (artifact path template, intake method)
    "cfbd_refresh": ("data/cfbd-{season}-games.json", "games"),
    "cfbd_postseason": ("data/cfbd-{season}-postseason.json", "games"),
    "poll_refresh": ("data/poll-{season}-snapshot.json", "polls"),
    "cfp_selections": ("data/cfp-selections-{season}.json", "selection"),
    "rapid_results": ("web/public/fast-results.json", "fast_results"),
    "pregame_archive": ("data/pregame-{season}-history.json", "forecasts"),
    "postseason_announced": ("data/postseason-announced-{season}.json", "announced"),
}


def run(catalog: Catalog, root: Path, season=2026, publish_dir=None, programs=False):
    """One intake cycle over every mechanism's current artifact, then one essential publication with readback."""
    intake, receipts = Intake(catalog), []
    for mechanism, (template, method) in ARTIFACTS.items():
        path = Path(root) / template.format(season=season)
        if not path.exists():
            receipts.append({"mechanism": mechanism, "outcomes": {"artifact_missing": 1}})
            continue
        doc = json.loads(path.read_bytes())
        receipts.append(getattr(intake, method)(doc, mechanism=mechanism) if method != "games"
                        else intake.games(doc, mechanism=mechanism, artifact=str(path)))
    decisions = Path(root) / "operations/score-adjudications.json"
    if decisions.exists():       # reviewed adjudications of open conflict cases (the only human resolution path)
        applied = intake.adjudications(json.loads(decisions.read_bytes()))
        receipts.append({"mechanism": "score_adjudication", "outcomes": dict(Counter(applied.values())), "decisions": applied})
    from .conditionals import resolve as resolve_conditionals
    conditionals = resolve_conditionals(catalog, season)
    publication = None
    if publish_dir:
        from .publish import publish
        publication = publish(catalog, publish_dir, season=season, programs=programs)
    return {"receipts": receipts, "conditionals": conditionals, "publication": publication}
