"""The universal filing entry point. Every acquisition path files through here.

FilingService.file() is ChatGPT Work's proof contract (classification by registered type, rejection receipts
that never retain unauthorized payload bytes). The lifecycle helpers below are the typed operations for the
events the institution must handle: announced game, kickoff change, completed game, ranking release,
official playoff selection, coaching change, player transfer and research finding. Each files one
authoritative record version; publication and every page read that same version.
"""
from __future__ import annotations

from .catalog import KINDS, canonical, digest
from .identity import cfa_id


class FilingService:
    def __init__(self, catalog):
        self.catalog = catalog

    def file(self, envelope):
        e = dict(envelope)
        kind = e.get("kind")
        expected = KINDS.get(kind)
        if expected is not None and "cabinet" not in e:
            e["cabinet"] = expected
        try:
            if not expected:
                raise ValueError("unknown record type requires classification review")
            result = self.catalog.put(**e)
            return {"outcome": "duplicate" if result.get("duplicate") else "filed", "route": expected, "result": result,
                    "known_at_is_server_assigned": True}
        except (ValueError, RuntimeError) as error:
            # Metadata-only rejection receipt: never retain unauthorized source payload bytes.
            receipt = {"input_sha256": digest(canonical(envelope)), "error": str(error), "kind": kind, "raw_payload_retained": False}
            self.catalog.record_control(e.get("record_id"), "filing_rejected", canonical(receipt).decode())
            return {"outcome": "review_required", "receipt": receipt}


class Lifecycle:
    """Typed filing operations for the eight demonstrated event types."""

    def __init__(self, catalog, source_id, observed_at=None, synthetic=False):
        """synthetic=True files every record as a labeled demonstration fixture (provenance 'synthetic')."""
        self.catalog = catalog
        self.filing = FilingService(catalog)
        self.source_id = source_id
        self.observed_at = observed_at
        self.synthetic = synthetic

    def _file(self, envelope):
        envelope.setdefault("source_ids", [self.source_id])
        if self.synthetic:
            envelope["synthetic"], envelope["provenance"] = True, "synthetic"
        if "expected_version" not in envelope:
            # Whole-record official releases (a corrected selection, a re-issued ranking) supersede the version that
            # was current when the operation read it; edits of a field pass their own expected_version.
            existing = self.catalog.resolve(envelope["record_id"])
            envelope["expected_version"] = existing["version"] if existing["available"] else 0
        if self.observed_at and "observed_at" not in envelope:
            envelope["observed_at"] = self.observed_at
        outcome = self.filing.file(envelope)
        if outcome["outcome"] == "review_required":
            raise ValueError(outcome["receipt"]["error"])
        return outcome["result"]

    def _current(self, record_id):
        record = self.catalog.resolve(record_id)
        if not record["available"]:
            raise ValueError("unknown or withheld record " + record_id)
        return record

    # GE --------------------------------------------------------------------------------------------
    def announce_game(self, record_id, payload, facets, title, aliases=None, links=None):
        return self._file({"record_id": record_id, "kind": "game", "title": title, "payload": dict(payload, completed=False),
                           "facets": facets, "aliases": aliases or [], "links": links or [], "verification": "verified",
                           "provenance": "official_reported"})

    def change_kickoff(self, record_id, start_date, reason):
        game = self._current(record_id)
        payload = dict(game["payload"], start_date=start_date, schedule_note=reason)
        return self._file({"record_id": record_id, "kind": "game", "title": game["title"], "payload": payload,
                           "facets": _own_facets(game),
                           "expected_version": game["version"], "verification": game["verification"],
                           "provenance": "official_reported"})

    def record_result(self, record_id, home_score, away_score):
        game = self._current(record_id)
        payload = dict(game["payload"], completed=True, home_score=home_score, away_score=away_score)
        return self._file({"record_id": record_id, "kind": "game", "title": game["title"], "payload": payload,
                           "facets": _own_facets(game), "expected_version": game["version"], "verification": "verified",
                           "provenance": "official_reported"})

    # RA --------------------------------------------------------------------------------------------
    def release_ranking(self, record_id, poll, season, week, entries, published_at, title, extra=None):
        """entries: [{"rank", "team_id", "team", ...}] in rank order (the same payload shape the importers file)."""
        entries = sorted(entries, key=lambda e: e["rank"])
        ordered_team_ids = [e["team_id"] for e in entries]
        payload = {"poll": poll, "season": season, "week": week, "ordered_teams": ordered_team_ids, "entries": entries,
                   "expected_size": len(ordered_team_ids), "published_at": published_at, **(extra or {})}
        return self._file({"record_id": record_id, "kind": "ranking_release", "title": title, "payload": payload,
                           "facets": {"season": [str(season)], "subject": ["rankings", poll], "school": list(dict.fromkeys(ordered_team_ids))},
                           "verification": "verified", "provenance": "official_reported", "event_at": published_at})

    def select_playoff_field(self, record_id, season, seeds, announced_at, title, extra=None):
        payload = {"season": season, "seeds": seeds, "announced_at": announced_at, **(extra or {})}
        return self._file({"record_id": record_id, "kind": "selection", "title": title, "payload": payload,
                           "facets": {"season": [str(season)], "subject": ["cfp", "official-selection"],
                                      "school": [s["team_id"] for s in seeds], "competition": ["cfp-" + str(season)]},
                           "verification": "verified", "provenance": "official_reported",
                           "event_at": announced_at if "T" in announced_at else announced_at + "T00:00:00Z"})

    # CO / RE / RS ------------------------------------------------------------------------------------
    def appoint_coach(self, person_id, person_label, program_id, role, season, effective_at=None, synthetic=False, source_note=None):
        if not self.catalog.resolve(person_id)["available"]:
            self._file({"record_id": person_id, "kind": "person", "title": person_label,
                        "payload": {"entity_kind": "person", "label": person_label}, "facets": {"coach": [person_id]},
                        "verification": "registered", "synthetic": synthetic, "provenance": "synthetic" if synthetic else "observed"})
        rid = cfa_id("appointment", f"{person_id}|{program_id}|{role}|{season}")
        return self._file({"record_id": rid, "kind": "appointment", "title": f"{person_label}: {role}",
                           "payload": {"person_id": person_id, "program_id": program_id, "role": role, "season": season,
                                       "effective_at": effective_at, "departure_motivation": None, "note": source_note},
                           "facets": {"school": [program_id], "coach": [person_id], "season": [str(season)], "subject": ["coaching"]},
                           "links": [{"predicate": "employed_by", "target": program_id, "version": self._current(program_id)["version"], "dependency": False},
                                     {"predicate": "related_to", "target": person_id, "version": self._current(person_id)["version"], "dependency": False}],
                           "verification": "registered", "synthetic": synthetic, "provenance": "synthetic" if synthetic else "observed"})

    def record_transfer(self, person_id, person_label, from_program, to_program, season, stage, synthetic=False):
        if not self.catalog.resolve(person_id)["available"]:
            self._file({"record_id": person_id, "kind": "person", "title": person_label,
                        "payload": {"entity_kind": "person", "label": person_label}, "facets": {"player": [person_id]},
                        "verification": "registered", "synthetic": synthetic, "provenance": "synthetic" if synthetic else "observed"})
        rid = cfa_id("transfer", f"{person_id}|{from_program}|{to_program}|{season}")
        return self._file({"record_id": rid, "kind": "transfer_event", "title": f"{person_label}: transfer",
                           "payload": {"person_id": person_id, "from_program": from_program, "to_program": to_program,
                                       "season": season, "transaction_stage": stage, "enrollment_confirmed": False, "reason": None},
                           "facets": {"school": [from_program, to_program], "player": [person_id], "season": [str(season)], "subject": ["transfer"]},
                           "links": [{"predicate": "transferred_from", "target": from_program, "version": self._current(from_program)["version"], "dependency": False},
                                     {"predicate": "transferred_to", "target": to_program, "version": self._current(to_program)["version"], "dependency": False}],
                           "verification": "registered", "synthetic": synthetic, "provenance": "synthetic" if synthetic else "observed"})

    def register_finding(self, record_id, title, claim, epistemic, study_id=None, schools=(), discipline="Predictive Research",
                         synthetic=False, extra=None):
        links = []
        if study_id:
            links.append({"predicate": "derived_from", "target": study_id, "version": self._current(study_id)["version"], "dependency": True})
        return self._file({"record_id": record_id, "kind": "finding", "title": title,
                           "payload": {"claim": claim, **(extra or {})}, "epistemic": epistemic, "verification": "registered",
                           "facets": {"school": list(schools), "discipline": [discipline], "subject": ["research"]} if schools
                           else {"discipline": [discipline], "subject": ["research"]},
                           "links": links, "synthetic": synthetic, "provenance": "synthetic" if synthetic else "derived"})


def _own_facets(record):
    """The filed facets of a record, without the two the catalog derives (information_type, source)."""
    return {k: v for k, v in record["facets"].items() if k not in {"information_type", "source"}}
