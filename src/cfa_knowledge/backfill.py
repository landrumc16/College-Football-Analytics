"""File the owner-approved team-level acquisition (data/knowledge/acquired, sixth pass) into the catalog.

Seasons 2014-2015 receive the same record shapes as 2016-2025 (season, competition, game, FBS membership, season record,
poll snapshots) so every reader treats them alike. Team-level returning production, special-teams statistics, season
statistics and transfer-portal counts are filed for 2014-2025 (portal 2021-2026). Every record links to the derived file
it came from (EV evidence object) and to one run receipt carrying each raw response's SHA-256.

Checks, reported in `reconciliation`, never silent corrections:
- each 2014-2015 team's win-loss record derived from the filed games against CollegeFootballData's own season records;
- 2014-2015 poll placements resolve to known programs (unknown names are held, not guessed);
- team names that do not resolve to an audited identity are counted and skipped, never matched by similarity.
Games are single-source (no second source for 2014-2015 is retained), so they are filed as provisional.
"""
from __future__ import annotations

import json
from collections import Counter, defaultdict
from pathlib import Path

from .identity import cfa_id

ROOT = Path(__file__).resolve().parents[2]
ACQUIRED = ROOT / "data/knowledge/acquired"
BACKFILL = (2014, 2015)
POLLS = {"AP Top 25": "AP", "Coaches Poll": "Coaches", "Playoff Committee Rankings": "CFP"}


def _load(name):
    path = ACQUIRED / name
    return json.loads(path.read_text()) if path.exists() else None


class Backfill:
    def __init__(self, imp):
        self.imp, self.catalog = imp, imp.catalog
        self.report = {"status": "not acquired", "skipped_unresolved": Counter()}

    def school(self, name):
        return self.imp.school(name) if name else None

    def _file(self, envelope):
        existing = self.catalog.resolve(envelope["record_id"])
        if existing["available"]:
            if existing["payload"] == envelope["payload"]:
                self.imp.versions[envelope["record_id"]] = existing["version"]
                return {"record_id": envelope["record_id"], "version": existing["version"]}
            envelope["expected_version"] = existing["version"]
        return self.imp.file(envelope)

    def run(self):
        receipt = _load("receipt.json")
        if not receipt:
            return self.report
        self.report["status"] = "filed"
        rev = self.imp.evidence(ACQUIRED / "receipt.json", "Approved team-level acquisition receipt (sixth pass)")
        self.receipt_id = cfa_id("run_receipt", "team-acquisition/" + receipt["started_at"])
        self._file({"record_id": self.receipt_id, "kind": "run_receipt", "title": "Approved team-level acquisition run (CollegeFootballData)",
                    "payload": {"source": receipt["source"], "approval": receipt["approval"], "started_at": receipt["started_at"],
                                "raw_retained": receipt["raw_retained"], "calls": receipt["calls"], "ok_calls": receipt["ok_calls"],
                                "failed_calls": receipt["failed_calls"]},
                    "source_ids": ["cfbd"], "facets": {"subject": ["acquisition", "run-receipt"]}, "verification": "verified",
                    "provenance": "observed", "links": [self.imp.link("documents", rev)]})
        self.report["calls"] = {"ok": receipt["ok_calls"], "failed": receipt["failed_calls"],
                                "failed_items": [f"{c['kind']} {c['season']}" for c in receipt["calls"] if c["status"] != "ok"]}
        for season in BACKFILL:
            self.season(season)
        for step in (self.season_stats, self.returning, self.portal, self.special_teams_plays, self.draft):
            step()
        self.report["skipped_unresolved"] = dict(self.report["skipped_unresolved"].most_common(25))
        return self.report

    def _ev(self, name):
        return self.imp.evidence(ACQUIRED / name, f"Acquired {name} (team-level derived)")

    def _common_links(self, ev):
        return [self.imp.link("documents", ev), self.imp.link("derived_from", self.receipt_id)]

    # ------------------------------------------------------------------------------------------ 2014-2015 seasons
    def season(self, year):
        games = [*(_load(f"games-{year}.json") or {}).get("data", []), *(_load(f"games_post-{year}.json") or {}).get("data", [])]
        fbs = (_load(f"fbs_teams-{year}.json") or {}).get("data", [])
        if not games or not fbs:
            self.report[str(year)] = {"status": "incomplete: games or membership not acquired"}
            return
        sid = cfa_id("season", f"football/{year}")
        self._file({"record_id": sid, "kind": "season", "title": f"{year} College Football Season",
                    "payload": {"season": year, "football_season_spans_calendar_years": True, "phase": "complete"},
                    "source_ids": ["cfbd"], "facets": {"season": [str(year)], "subject": ["season"]}, "verification": "verified"})
        self._file({"record_id": cfa_id("competition", f"fbs/{year}"), "kind": "competition", "title": f"{year} FBS Season",
                    "payload": {"season": year, "division": "FBS"}, "source_ids": ["cfbd"],
                    "facets": {"season": [str(year)], "competition": [f"fbs-{year}"]}, "verification": "verified",
                    "links": [self.imp.link("belongs_to_season", sid)]})
        mev = self._ev(f"fbs_teams-{year}.json")
        members = {}
        with self.catalog.transaction():
            for row in fbs:
                tid, cid = self.school(row["team"]), self.school(row["conference"])
                if not tid:
                    self.report["skipped_unresolved"][row["team"]] += 1
                    continue
                members[row["team"]] = tid
                self._file({"record_id": cfa_id("membership", f"fbs-membership/{year}/{row['team']}"), "kind": "membership",
                            "title": f"{row['team']}: {row['conference']} ({year})",
                            "payload": {"season": year, "team": row["team"], "team_id": tid, "conference": row["conference"],
                                        "conference_id": cid, "level": "FBS", "entry": row["conference"], "entry_key": row["team"]},
                            "source_ids": ["cfbd"], "facets": {"season": [str(year)], "school": [tid]}, "verification": "verified",
                            "provenance": "observed",
                            "links": self._common_links(mev) + ([self.imp.link("member_of", cid)] if cid else [])})
        gev = self._ev(f"games-{year}.json")
        derived = defaultdict(lambda: {"wins": 0, "losses": 0, "ties": 0, "fbs_wins": 0, "fbs_losses": 0, "fbs_ties": 0,
                                       "points_for": 0, "points_against": 0})
        counts = Counter()
        with self.catalog.transaction():
            for g in games:
                home, away = self.school(g["home"]), self.school(g["away"])
                if not home or not away or home == away:
                    counts["unresolved_identity"] += 1
                    for n, t in ((g["home"], home), (g["away"], away)):
                        if not t:
                            self.report["skipped_unresolved"][n] += 1
                    continue
                played = g["completed"] and isinstance(g["home_score"], int) and isinstance(g["away_score"], int)
                hd = "FBS" if g["home"] in members else (g["home_division"] or "").upper() or None
                ad = "FBS" if g["away"] in members else (g["away_division"] or "").upper() or None
                fbs_game = hd == "FBS" and ad == "FBS"
                rid = cfa_id("game", f"cfbd-game/{g['provider_game_id']}")
                payload = {"provider_game_id": g["provider_game_id"], "season": year, "week": g["week"], "season_type": g["season_type"],
                           "home_id": home, "away_id": away, "home": g["home"], "away": g["away"], "neutral_site": g["neutral_site"],
                           "start_date": g["start_date"], "completed": played, "home_score": g["home_score"] if played else None,
                           "away_score": g["away_score"] if played else None, "home_division": hd, "away_division": ad,
                           "fbs_game": fbs_game, "competition": f"fbs-{year}" if g["season_type"] == "regular" else None,
                           "corroboration": "single_source", "archive_source": "CollegeFootballData /games (approved 2014-2015 backfill)"}
                self._file({"record_id": rid, "kind": "game", "title": f"{g['away']} {'vs.' if g['neutral_site'] else 'at'} {g['home']} ({year})",
                            "payload": payload, "source_ids": ["cfbd"], "verification": "provisional", "provenance": "observed",
                            "facets": {"school": sorted({home, away}), "season": [str(year)], "game": [rid]},
                            "aliases": [{"namespace": "cfbd-game", "key": str(g["provider_game_id"])}], "event_at": g["start_date"],
                            "links": self._common_links(gev) + [self.imp.link("belongs_to_season", sid)]})
                counts["filed"] += 1
                if not played:
                    continue
                for name, pf, pa, opp_fbs in ((g["home"], g["home_score"], g["away_score"], ad == "FBS"),
                                              (g["away"], g["away_score"], g["home_score"], hd == "FBS")):
                    if name not in members:
                        continue
                    d = derived[name]
                    outcome = "wins" if pf > pa else "losses" if pf < pa else "ties"
                    d[outcome] += 1
                    if opp_fbs:
                        d["fbs_" + outcome] += 1
                    d["points_for"] += pf; d["points_against"] += pa
        # Season records: derived from the filed games, checked against the provider's own season records.
        official = {r["team"]: r for r in (_load(f"records-{year}.json") or {}).get("data", [])}
        rev = self._ev(f"records-{year}.json") if official else None
        agree = differ = 0
        differences = []
        with self.catalog.transaction():
            for name, tid in sorted(members.items()):
                d = derived.get(name)
                if not d:
                    continue
                o = official.get(name)
                same = bool(o) and (o["wins"], o["losses"]) == (d["wins"], d["losses"])
                agree += same
                if o and not same:
                    differ += 1
                    differences.append({"team": name, "from_games": [d["wins"], d["losses"]], "provider_record": [o["wins"], o["losses"]]})
                self._file({"record_id": cfa_id("historical_record", f"team-season-record/{year}/{name}"), "kind": "historical_record",
                            "title": f"{name} {year}: {d['wins']}-{d['losses']}" + (f"-{d['ties']}" if d["ties"] else ""),
                            "payload": {"season": year, "team_id": tid, "entry": {"team": name, **d,
                                        "other_wins": d["wins"] - d["fbs_wins"], "other_losses": d["losses"] - d["fbs_losses"],
                                        "other_ties": d["ties"] - d["fbs_ties"]},
                                        "provider_record_agrees": same if o else None},
                            "source_ids": ["cfbd"], "epistemic": "derived_statistic", "verification": "verified" if same else "provisional",
                            "provenance": "derived", "facets": {"season": [str(year)], "subject": ["records"], "school": [tid]},
                            "links": self._common_links(gev) + ([self.imp.link("documents", rev)] if rev else [])})
        polls = self.rankings(year, sid)
        self.report[str(year)] = {"games_filed": counts["filed"], "unresolved_game_identities": counts["unresolved_identity"],
                                  "fbs_members": len(members), "records_agree_with_provider": agree, "records_differ": differ,
                                  "differences": differences[:20], **polls}

    def rankings(self, year, sid):
        rows = [*(_load(f"rankings-{year}.json") or {}).get("data", []), *(_load(f"rankings_post-{year}.json") or {}).get("data", [])]
        if not rows:
            return {"poll_snapshots": 0, "polls_note": "rankings not acquired"}
        ev = self._ev(f"rankings-{year}.json") if (ACQUIRED / f"rankings-{year}.json").exists() else self._ev(f"rankings_post-{year}.json")
        filed, unresolved = 0, Counter()
        with self.catalog.transaction():
            for i, r in enumerate(rows):
                poll = POLLS.get(r["poll"])
                if not poll:
                    continue
                post = r["season_type"] == "postseason"
                label = "Final" if post else ("Preseason" if r["week"] == 1 and poll != "CFP" else f"Week {r['week']}")
                teams = {}
                for x in r["ranks"]:
                    tid = self.school(x["team"])
                    if not tid:
                        unresolved[x["team"]] += 1
                    teams[x["team"]] = {"rank": x["rank"], "team_id": tid}
                index = (99 if post else r["week"])
                self._file({"record_id": cfa_id("historical_ranking_snapshot", f"cfbd-polls/{year}/{poll}/{index}"),
                            "kind": "historical_ranking_snapshot", "title": f"{poll} Poll, {year} {label}",
                            "payload": {"season": year, "poll": poll, "index": index, "label": label, "teams": teams, "status": "single_source",
                                        "policy": "CollegeFootballData /rankings, approved 2014-2015 backfill; single source, provisional"},
                            "source_ids": ["poll-publishers"], "verification": "provisional", "provenance": "imported_archive",
                            "facets": {"season": [str(year)], "subject": ["rankings", poll.lower()]},
                            "links": self._common_links(ev) + [self.imp.link("belongs_to_season", sid)]})
                filed += 1
        return {"poll_snapshots": filed, "poll_names_unresolved": dict(unresolved)}

    # ------------------------------------------------------------------------------------------ team-level measures
    def _team_season(self, kind, prefix, title, file_kind, payload_fn, seasons, subject):
        filed = 0
        for season in seasons:
            doc = _load(f"{prefix}-{season}.json")
            if not doc:
                continue
            ev = self._ev(f"{prefix}-{season}.json")
            with self.catalog.transaction():
                for team, row in doc["data"].items():
                    tid = self.school(team)
                    if not tid:
                        self.report["skipped_unresolved"][team] += 1
                        continue
                    self._file({"record_id": cfa_id(file_kind, f"{kind}/{season}/{team}"), "kind": file_kind,
                                "title": f"{team} {season}: {title}",
                                "payload": {"season": season, "team": team, "program_id": tid, "scope": "team-level", **payload_fn(row)},
                                "source_ids": ["cfbd"], "epistemic": "derived_statistic", "verification": "registered", "provenance": "derived",
                                "facets": {"season": [str(season)], "school": [tid], "subject": subject},
                                "links": self._common_links(ev)})
                    filed += 1
        self.report[kind] = filed

    def season_stats(self):
        self._team_season("season-stats", "season_stats", "Season Statistics", "season_stat", lambda r: {"statistics": r},
                          range(2014, 2026), ["statistics"])
        self._team_season("special-teams", "special_teams", "Special Teams", "special_teams_stat", lambda r: {"special_teams": r},
                          range(2014, 2026), ["special teams"])
        self._team_season("advanced-stats", "advanced_stats", "Advanced Unit Measures", "derived_metric", lambda r: {"advanced": r},
                          range(2014, 2026), ["advanced statistics"])

    def returning(self):
        self._team_season("returning-production", "returning", "Returning Production", "development_measure",
                          lambda r: {"returning_production": r}, range(2014, 2026), ["returning production"])

    def portal(self):
        self._team_season("portal-counts", "portal", "Transfer Portal Counts", "retention_cohort",
                          lambda r: {"portal_counts": r, "note": "counts only; no player identities are filed"}, range(2021, 2027),
                          ["transfers"])


    def special_teams_plays(self):
        """DR-3 (owner-approved 2026-12-09): team-season special-teams play counts derived from the permitted private play
        snapshot. Filed as `statistics` with their own receipt; one record per team-season, beside (not replacing) the
        provider's special_teams_stat."""
        receipt = _load("special_teams_plays-receipt.json")
        if not receipt:
            return
        rev = self.imp.evidence(ACQUIRED / "special_teams_plays-receipt.json", "DR-3 special-teams play extraction receipt")
        rid = cfa_id("run_receipt", "special-teams-plays/" + receipt["extracted_at"])
        self._file({"record_id": rid, "kind": "run_receipt", "title": "DR-3 special-teams play extraction (private snapshot)",
                    "payload": {k: receipt[k] for k in ("approval", "source", "snapshot_commit", "extracted_at", "raw_retained",
                                                        "person_level_records_filed")},
                    "source_ids": ["cfbd"], "facets": {"subject": ["acquisition", "run-receipt", "special teams"]}, "verification": "verified",
                    "provenance": "observed", "links": [self.imp.link("documents", rev)]})
        filed = 0
        for season in range(2016, 2026):
            name = f"special_teams_plays-{season}.json"
            doc = _load(name)
            if not doc:
                continue
            ev = self._ev(name)
            with self.catalog.transaction():
                for team, row in doc["data"].items():
                    tid = self.school(team)
                    if not tid:
                        self.report["skipped_unresolved"][team] += 1
                        continue
                    self._file({"record_id": cfa_id("statistics", f"special-teams-plays/{season}/{team}"), "kind": "statistics",
                                "title": f"{team} {season}: Special-Teams Play Counts",
                                "payload": {"season": season, "team": team, "program_id": tid, "scope": "team-level",
                                            "special_teams_plays": row, "fields_note": doc["fields_note"]},
                                "source_ids": ["cfbd"], "epistemic": "derived_statistic", "verification": "registered", "provenance": "derived",
                                "facets": {"season": [str(season)], "school": [tid], "subject": ["special teams", "play counts"]},
                                "links": [self.imp.link("documents", ev), self.imp.link("derived_from", rid)]})
                    filed += 1
        self.report["special-teams-plays"] = filed


    def draft(self):
        """Stage 2 item 24 (owner-approved 2026-12-11): program-level NFL draft counts per draft year. No individual
        player record exists in these files or is filed; each record carries the interpretation limitation."""
        folder = ACQUIRED / "draft"
        if not (folder / "receipt.json").exists():
            return
        receipt = json.loads((folder / "receipt.json").read_text())
        rev = self.imp.evidence(folder / "receipt.json", "Approved NFL draft acquisition receipt (program-level aggregates)")
        rid = cfa_id("run_receipt", "draft-acquisition/" + receipt["started_at"])
        self._file({"record_id": rid, "kind": "run_receipt", "title": "Approved NFL draft acquisition run (CollegeFootballData)",
                    "payload": {k: receipt[k] for k in ("source", "terms", "approval", "started_at", "raw_retained", "calls",
                                                        "ok_calls", "failed_calls")},
                    "source_ids": ["cfbd"], "facets": {"subject": ["acquisition", "run-receipt", "nfl draft"]},
                    "verification": "verified", "provenance": "observed", "links": [self.imp.link("documents", rev)]})
        filed = 0
        for path in sorted(folder.glob("draft-20*.json")):
            doc = json.loads(path.read_text())
            year = doc["draft_year"]
            ev = self.imp.evidence(path, f"NFL draft {year}: program-level counts")
            with self.catalog.transaction():
                for team, row in doc["programs"].items():
                    tid = self.school(team)
                    if not tid:
                        self.report["skipped_unresolved"][team] += 1
                        continue
                    self._file({"record_id": cfa_id("professional_outcome", f"draft/{year}/{team}"), "kind": "professional_outcome",
                                "title": f"{team}: NFL draft selections, {year} draft",
                                "payload": {"draft_year": year, "team": team, "program_id": tid, "scope": "program-level aggregate",
                                            "selections": {k: row[k] for k in ("total", "round_1", "rounds_2_3", "rounds_4_7")},
                                            "limitations": doc["limitation"]},
                                "source_ids": ["cfbd"], "epistemic": "derived_statistic", "verification": "registered",
                                "provenance": "derived",
                                "facets": {"season": [str(year)], "school": [tid], "subject": ["nfl draft", "professional outcomes"]},
                                "links": [self.imp.link("documents", ev), self.imp.link("derived_from", rid)]})
                    filed += 1
        self.report["draft"] = filed


def file_acquired(imp):
    return Backfill(imp).run()
