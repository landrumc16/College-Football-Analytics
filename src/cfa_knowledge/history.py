"""Historical migration: file the retained 2016-2025 record (and 2026 engine inputs) and reconcile it against its sources.

Everything comes from files already in the repository; nothing is fetched. Each step files typed records and adds a
reconciliation line to `self.reconciliation`:

- engine inputs (per-game team statistics 2016-2026, FBS memberships, season records, AP weekly archive, forecast
  ledgers, synchronized forecasts, research studies, configuration documents) through the lossless document layer;
- ESPN-archived games 2016-2025, each FBS-vs-FBS score checked against the independent NCAA schedules with the
  existing V5 reconciliation identities; disagreements become conflict cases, never silent corrections;
- weekly AP/Coaches polls, preseason/final poll history, coaching/roster/recruiting measures, pregame feature
  snapshots, retrospective paired predictions (labelled retrospective), evaluations, current conference projections,
  program context and report cards, and announced postseason venue listings.

The retained repository files hold no 2014-2015 records; this step reports those seasons as a gap, not estimated. The
owner-approved acquisition (backfill.py, sixth pass) files them afterwards and the build marks the gap closed.
"""
from __future__ import annotations

import gzip
import json
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

from .documents import DocumentFiler, rebuild
from .identity import cfa_id

ROOT = Path(__file__).resolve().parents[2]
SEASONS = range(2016, 2026)
ENGINE_INPUTS = ROOT / "docs/knowledge/engine-inputs.json"
EVALUATIONS = ["research/v7/historical-validation.json", "research/v8/challenger-evaluation.json", "research/v6/prediction-research.json",
               "research/v6/challenger-model.json", "research/v6/incumbent-baseline.json", "research/v8/evaluation-protocol.json",
               "research/v6/evaluation-protocol.json"]


def load(rel):
    raw = (ROOT / rel).read_bytes()
    return json.loads(gzip.decompress(raw) if rel.endswith(".gz") else raw)



def snapshot_periods(kind_key, data):
    """The measurement period of each snapshot in a program record, from the published file's own labels."""
    if kind_key == "report-card":
        current = data.get("current_season") or {}
        period = data.get("historical_period")
        # The top level is a composite (independent correction verification, 2026-12-12, LAF-307f2ce6ea): hype and
        # trajectory are measured over the completed seasons, strength is the current incumbent rating (the assembly joins
        # current V4 rankings). Each category states its own period; the season range is an interval, not proof that every
        # program has data in every season (missing categories stay N/A).
        return {"measurement_periods": {
            "top_level": {"label": (current.get("labels") or {}).get("completed")
                          or "Completed seasons {}-{}".format(*(period or ["?", "?"])),
                          "seasons": period, "status": "composite: completed seasons for hype and trajectory; current "
                                                       "incumbent rating for strength",
                          "categories": {"hype": {"period": "completed seasons", "seasons": period},
                                         "trajectory": {"period": "completed seasons", "seasons": period},
                                         "strength": {"period": "current incumbent rating", "as_of": data.get("as_of")}},
                          "season_range": "interval bounds only; per-program coverage varies and a category without "
                                          "verified coverage is N/A"},
            "current": {"label": (current.get("labels") or {}).get("current"), "season": current.get("season"),
                        "status": current.get("status"), "records_as_of": current.get("records_as_of")},
            "note": "Two snapshots: the top level is the completed-season baseline for hype and trajectory, with strength "
                    "from the current incumbent rating; 'current' adds the season in progress. Trajectory direction is a "
                    "descriptive threshold on the mean slope (+/-1 point a year), not a statistical test."}}
    return {"measurement_periods": {"snapshot": {"as_of": data.get("knowledge_as_of") or data.get("as_of"),
                                                 "note": "Source-snapshot indicators; recruiting, roster and coaching aggregates "
                                                         "are not independently reproduced."}}}

class History:
    def __init__(self, importer):
        self.imp = importer
        self.catalog = importer.catalog
        self.ids = importer.ids
        self.documents = DocumentFiler(importer)
        self.reconciliation = {}
        self.season_ids = {}

    def school(self, name):
        return self.ids.school(name)

    def run(self):
        for step in (self.seasons, self.engine_inputs, self.games, self.season_records, self.weekly_polls, self.poll_history,
                     self.foundation, self.features, self.retrospective_predictions, self.evaluations, self.conference_projections,
                     self.program_context, self.venues):
            step()
        self.reconciliation["gaps"] = [
            {"seasons": [2014, 2015], "reason": "no retained game, ranking, membership or statistics records for 2014-2015 in the repository; "
                                                "not estimated. Filling them needs a permitted historical source (see SOURCE-EXPANSION-PLAN.md)."}]
        return self.reconciliation

    # ------------------------------------------------------------------------------------------------ seasons
    def seasons(self):
        for year in SEASONS:
            sid = cfa_id("season", f"football/{year}")
            self._file({"record_id": sid, "kind": "season", "title": f"{year} College Football Season",
                        "payload": {"season": year, "football_season_spans_calendar_years": True, "phase": "complete"},
                        "source_ids": ["cfbd"], "facets": {"season": [str(year)], "subject": ["season"]}, "verification": "verified"})
            self.season_ids[year] = sid
            self._file({"record_id": cfa_id("competition", f"fbs/{year}"), "kind": "competition", "title": f"{year} FBS Season",
                        "payload": {"season": year, "division": "FBS"}, "source_ids": ["cfbd"],
                        "facets": {"season": [str(year)], "competition": [f"fbs-{year}"]}, "verification": "verified",
                        "links": [self.imp.link("belongs_to_season", sid)]})
        self.reconciliation["seasons"] = {"filed": len(SEASONS), "range": [SEASONS[0], SEASONS[-1]]}

    def _file(self, envelope):
        """File, or keep the current version when an identical payload is already filed (rebuilds are idempotent)."""
        existing = self.catalog.resolve(envelope["record_id"])
        if existing["available"]:
            if existing["payload"] == envelope["payload"]:
                self.imp.versions[envelope["record_id"]] = existing["version"]
                return {"record_id": envelope["record_id"], "version": existing["version"]}
            envelope["expected_version"] = existing["version"]
        return self.imp.file(envelope)

    # ------------------------------------------------------------------------------------------------ engine inputs
    def engine_inputs(self):
        if not ENGINE_INPUTS.exists():
            self.reconciliation["engine_inputs"] = {"filed": 0, "note": "run `python -m cfa_knowledge parity` to discover inputs"}
            return
        paths = json.loads(ENGINE_INPUTS.read_bytes())["inputs"]
        identical = 0
        for rel in paths:
            if not (ROOT / rel).exists():
                continue
            self.documents.file(rel)
            identical += rebuild(self.catalog, rel) == (ROOT / rel).read_bytes()
        kinds = Counter()
        for s in self.documents.summary:
            for k in s["record_types"]:
                kinds[k] += s["rows"]
        self.reconciliation["engine_inputs"] = {"documents": len(self.documents.summary), "rebuilt_byte_identical": identical,
                                                "row_records": sum(s["rows"] for s in self.documents.summary),
                                                "rows_by_type": dict(sorted(kinds.items()))}

    # ------------------------------------------------------------------------------------------------ games
    def _ncaa_index(self):
        """Independent NCAA scores keyed by (team pair, date), with the existing V5 reconciliation identities."""
        from scripts.reconcile_v5_historical_sources import ncaa_inputs
        rosters, schedules, _ = ncaa_inputs()
        index = {}
        for year, rows in schedules.items():
            fbs = rosters[year]
            by_pair = defaultdict(set)
            for r in rows:
                if not r["team_score"].isdigit() or not r["opponent_score"].isdigit():
                    continue
                team, opp = fbs.get(r["team_id"]), fbs.get(r["opponent_id"])
                if team and opp:
                    score = tuple(sorted(((team, int(r["team_score"])), (opp, int(r["opponent_score"])))))
                    by_pair[tuple(sorted((team, opp)))].add((score, datetime.strptime(r["date"], "%m/%d/%Y").date()))
            index[year] = by_pair
        return index

    def games(self):
        games = load("research/archive/verified/espn-games.json.gz")
        ev = self.imp.evidence(ROOT / "research/archive/verified/espn-games.json.gz", "ESPN schedules archive 2016-2025")
        nev = self.imp.evidence(ROOT / "research/archive/verified/ncaa/inventory.json", "NCAA schedules inventory 2016-2026")
        comparison = load("research/archive/verified/comparison.json")
        known_exceptions = {e["game_id"] for e in comparison["score_exceptions"]}
        ncaa = self._ncaa_index()
        counts = Counter()
        per_season = []
        self.game_ids = {}
        exceptions = []
        for year in SEASONS:
            rows = games[str(year)]
            matched = fbs_games = 0
            with self.catalog.transaction():
                for g in rows:
                    home, away = self.school(g["home"]), self.school(g["away"])
                    if not home or not away or home == away:
                        counts["unresolved_identity"] += 1
                        continue
                    played = isinstance(g["home_score"], int) and isinstance(g["away_score"], int)
                    corroboration, verification = "single_source", "provisional"
                    ncaa_scores = []
                    if g["fbs_game"]:
                        fbs_games += 1
                        pair = tuple(sorted((g["home"], g["away"])))
                        score = tuple(sorted(((g["home"], g["home_score"]), (g["away"], g["away_score"]))))
                        day = datetime.fromisoformat(g["kickoff"].replace("Z", "+00:00")).date()
                        candidates = [(s, d) for s, d in ncaa[year].get(pair, ()) if abs((d - day).days) <= 1]
                        if any(s == score for s, _ in candidates):
                            corroboration, verification = "ncaa_score_match", "verified"
                            matched += 1
                        else:
                            corroboration, verification = "ncaa_score_conflict", "unresolved"
                            ncaa_scores = [dict(s) for s, _ in candidates]
                    if played and g["home_score"] == g["away_score"]:
                        counts["tie_held"] += 1
                        continue
                    rid = cfa_id("game", f"cfbd-game/{g['game_id']}")
                    payload = {"provider_game_id": g["game_id"], "season": year, "week": g["week"], "season_type": g["season_type"],
                               "home_id": home, "away_id": away, "home": g["home"], "away": g["away"], "neutral_site": bool(g["neutral_site"]),
                               "start_date": g["kickoff"], "completed": played, "home_score": g["home_score"] if played else None,
                               "away_score": g["away_score"] if played else None, "home_division": g["home_division"],
                               "away_division": g["away_division"], "fbs_game": g["fbs_game"], "competition": f"fbs-{year}" if g["season_type"] == "regular" else None,
                               "corroboration": corroboration, "archive_source": g["source"]}
                    result = self._file({"record_id": rid, "kind": "game", "title": f"{g['away']} {'vs.' if g['neutral_site'] else 'at'} {g['home']} ({year})",
                                         "payload": payload, "source_ids": ["cfbd"], "verification": verification, "provenance": "imported_archive",
                                         "facets": {"school": sorted({home, away}), "season": [str(year)], "game": [rid]},
                                         "aliases": [{"namespace": "cfbd-game", "key": str(g["game_id"])}], "event_at": g["kickoff"],
                                         "links": [self.imp.link("documents", ev), self.imp.link("belongs_to_season", self.season_ids[year])]
                                                  + ([self.imp.link("documents", nev)] if g["fbs_game"] else [])})
                    if result:
                        counts["filed"] += 1
                        self.game_ids[g["game_id"]] = rid
                    if corroboration == "ncaa_score_conflict":
                        exceptions.append((g, rid, ncaa_scores, g["game_id"] in known_exceptions))
            per_season.append({"season": year, "games": len(rows), "fbs_vs_fbs": fbs_games, "ncaa_score_matches": matched})
        for g, rid, ncaa_scores, known in exceptions:
            if rid not in self.imp.versions:
                continue
            self._file({"record_id": cfa_id("conflict_case", f"score/{g['game_id']}"), "kind": "conflict_case",
                        "title": f"Score conflict: {g['away']} at {g['home']} ({g['season']})",
                        "payload": {"game_id": rid, "provider_game_id": g["game_id"], "season": g["season"],
                                    "claims": [{"source": "espn-archive", "score": {g["home"]: g["home_score"], g["away"]: g["away_score"]}},
                                               {"source": "ncaa-schedule", "scores": ncaa_scores}],
                                    "status": "open", "disposition": "exact score excluded from the verified cohort; season totals corroborated separately",
                                    "previously_documented": known},
                        "source_ids": ["cfbd"], "facets": {"season": [str(g["season"])], "subject": ["conflict", "score"]},
                        "verification": "unresolved", "provenance": "observed", "links": [self.imp.link("related_to", rid)]})
        found = {g["game_id"] for g, *_ in exceptions}
        self.reconciliation["games"] = {
            "source": "research/archive/verified/espn-games.json.gz (2016-2025)", "independent_check": "NCAA schedules, V5 reconciliation identities",
            "per_season": per_season, "filed": counts["filed"], "held_ties": counts["tie_held"], "unresolved_identities": counts["unresolved_identity"],
            "score_conflicts": sorted(found), "documented_conflicts_reproduced": sorted(found & known_exceptions),
            "undocumented_conflicts": sorted(found - known_exceptions),
            "matches_documented_coverage": per_season == [{"season": c["season"], "games": len(games[str(c["season"])]),
                                                           "fbs_vs_fbs": c["eligible_fbs_games"], "ncaa_score_matches": c["matching_fbs_game_scores"]}
                                                          for c in comparison["game_coverage"]]}

    # ------------------------------------------------------------------------------------------------ season records
    def season_records(self):
        """Retained season records against the filed games and against the accepted (two-source) team-seasons."""
        records = load("research/archive/results/team-season-records-2016-2025.json")
        accepted = {(s["season"], self.school(t["team"])): (t["fbs_wins"], t["fbs_losses"]) for s in load("research/archive/verified/accepted-team-seasons.json")["seasons"]
                    for t in s["teams"]}
        games = load("research/archive/verified/espn-games.json.gz")
        comparison = load("research/archive/verified/comparison.json")
        derived = defaultdict(lambda: [0, 0])  # keyed by (season, canonical team id)
        for year in SEASONS:
            for g in games[str(year)]:
                if g["fbs_game"] and isinstance(g["home_score"], int) and g["home_score"] != g["away_score"]:
                    win, lose = (g["home"], g["away"]) if g["home_score"] > g["away_score"] else (g["away"], g["home"])
                    derived[(year, self.school(win))][0] += 1
                    derived[(year, self.school(lose))][1] += 1
        game_match = game_diff = acc_match = acc_missing = acc_diff = 0
        diffs = []
        for s in records["seasons"]:
            for t in s["teams"]:
                key = (s["season"], t["team"])
                if tuple(derived.get((s["season"], self.school(t["team"])), (0, 0))) == (t["fbs_wins"], t["fbs_losses"]):
                    game_match += 1
                else:
                    game_diff += 1
                    diffs.append({"season": s["season"], "team": t["team"], "record": [t["fbs_wins"], t["fbs_losses"]], "games": derived.get((s["season"], self.school(t["team"])))})
                key = (s["season"], self.school(t["team"]))
                if key not in accepted:
                    acc_missing += 1
                elif accepted[key] == (t["fbs_wins"], t["fbs_losses"]):
                    acc_match += 1
                else:
                    acc_diff += 1
        for e in comparison["season_exceptions"]:
            rid = cfa_id("historical_record", f"team-season-record/{e['season']}/{e['team']}")
            link = [self.imp.link("related_to", rid)] if self.catalog.resolve(rid)["available"] else []
            self._file({"record_id": cfa_id("conflict_case", f"season-record/{e['season']}/{e['team']}"), "kind": "conflict_case",
                        "title": f"Season record conflict: {e['team']} {e['season']}",
                        "payload": {"season": e["season"], "team": e["team"], "team_id": self.school(e["team"]),
                                    "claims": [{"source": "espn-archive", "fbs_record": e["espn"]}, {"source": "ncaa-schedule", "fbs_record": e["ncaa"]}],
                                    "status": "open", "disposition": e["disposition"]},
                        "source_ids": ["cfbd"], "facets": {"season": [str(e["season"])], "subject": ["conflict", "records"]},
                        "verification": "unresolved", "provenance": "observed", "links": link})
        self.reconciliation["season_records"] = {
            "team_seasons": game_match + game_diff, "fbs_record_equals_filed_games": game_match, "differs_from_filed_games": game_diff,
            "differences": diffs[:20], "equals_accepted_two_source": acc_match, "differs_from_accepted": acc_diff,
            "not_in_accepted_cohort": acc_missing, "season_conflicts_filed": len(comparison["season_exceptions"])}

    # ------------------------------------------------------------------------------------------------ rankings
    def weekly_polls(self):
        data = load("research/archive/polls/weekly-polls.json")
        ev = self.imp.evidence(ROOT / "research/archive/polls/weekly-polls.json", "Weekly AP and Coaches polls 2016-2026")
        cpa = load("research/archive/polls/cpa-weekly-ap.json")["seasons"]
        filed = compared = agree = 0
        unresolved = Counter()
        kinds = Counter()
        disagreements = []
        with self.catalog.transaction():
            for year, polls in data["seasons"].items():
                for poll, weeks in polls.items():
                    for w in weeks:
                        teams = {} if w["ranks"] is not None else None  # None: the week's placements are unknown
                        for name, rank in (w["ranks"] or {}).items():
                            team = self.school(name)
                            if not team:
                                unresolved[name] += 1
                            teams[name] = {"rank": rank, "team_id": team}
                        rid = cfa_id("historical_ranking_snapshot", f"weekly-polls/{year}/{poll}/{w['index']}")
                        result = self._file({"record_id": rid, "kind": "historical_ranking_snapshot", "title": f"{poll} Poll, {year} {w['label']}",
                                             "payload": {"season": int(year), "poll": poll, "index": w["index"], "label": w["label"], "teams": teams,
                                                         "status": w["status"], **{k: w.get(k, []) for k in ("excluded", "unconfirmed", "ineligible",
                                                                                                 "administrative_removal", "reinstated")}, "archive_page": w.get("cpa_poll"),
                                                         "policy": data["policy"]},
                                             "source_ids": ["poll-publishers"], "verification": "verified" if w["status"] == "two_source" else "provisional",
                                             "provenance": "imported_archive", "facets": {"season": [year], "subject": ["rankings", poll.lower()]},
                                             "links": [self.imp.link("documents", ev)]})
                        filed += bool(result)
                        if poll == "AP":
                            page = next((p for p in cpa.get(year, []) if p["label"] == w["label"]), None)
                            if page and w["ranks"] is not None:
                                compared += 1
                                listed = {self.school(row[1]) or row[1]: int(row[0]) for row in page["rows"] if row[0].isdigit()}
                                ours = {self.school(n) or n: r for n, r in w["ranks"].items() if isinstance(r, int)}
                                if ours == listed:
                                    agree += 1
                                else:
                                    both = [n for n in set(ours) & set(listed) if ours[n] != listed[n]]
                                    kinds["contradiction"] += len(both)
                                    kinds["held_unknown_in_verified_archive"] += len(set(listed) - set(ours))
                                    kinds["absent_from_archive_page_extract"] += len(set(ours) - set(listed))
                                    disagreements.append({"season": int(year), "label": w["label"], "page_rows_extracted": len(page["rows"]),
                                                          "differences": {self.ids.label(n) if n in self.ids.by_id else n: [ours.get(n), listed.get(n)]
                                                                          for n in set(ours) | set(listed) if ours.get(n) != listed.get(n)}})
        self.reconciliation["weekly_polls"] = {"snapshots_filed": filed, "ap_weeks_compared_with_poll_archive_pages": compared,
                                               "ap_weeks_all_placements_agree": agree, "difference_types": dict(kinds), "disagreements": disagreements[:10],
                                               "unresolved_names": dict(unresolved)}

    def poll_history(self):
        rows = load("research/archive/verified/accepted-poll-history.json.gz")
        weekly = load("research/archive/polls/weekly-polls.json")["seasons"]
        ev = self.imp.evidence(ROOT / "research/archive/verified/accepted-poll-history.json.gz", "Accepted preseason and final poll history")
        grouped = defaultdict(list)
        for r in rows:
            grouped[(r["season"], r["poll"])].append(r)
        checked = agree = 0
        differences = []
        for (season, poll), items in sorted(grouped.items()):
            weeks = [w for w in weekly.get(str(season), {}).get(poll, []) if w["ranks"] is not None]
            if weeks:
                for r in items:
                    for field, week in (("preseason_rank", weeks[0]), ("final_rank", weeks[-1])):
                        if r[field] is None and r["team"] not in week["ranks"]:
                            continue
                        checked += 1
                        if week["ranks"].get(r["team"]) == r[field]:
                            agree += 1
                        else:
                            differences.append({"season": season, "poll": poll, "team": r["team"], field: r[field],
                                                "weekly_archive": week["ranks"].get(r["team"]), "week": week["label"]})
            self._file({"record_id": cfa_id("historical_ranking_snapshot", f"accepted-poll-history/{season}/{poll}"),
                        "kind": "historical_ranking_snapshot", "title": f"{poll} Preseason and Final, {season}",
                        "payload": {"season": season, "poll": poll, "phase": "preseason_and_final",
                                    "teams": [{"team": r["team"], "team_id": self.school(r["team"]), "preseason_rank": r["preseason_rank"],
                                               "final_rank": r["final_rank"]} for r in items],
                                    "source": items[0]["source"], "source_sha256": items[0]["source_sha256"]},
                        "source_ids": ["poll-publishers"], "verification": "verified", "provenance": "imported_archive",
                        "facets": {"season": [str(season)], "subject": ["rankings", poll.lower()]}, "links": [self.imp.link("documents", ev)]})
        self.reconciliation["poll_history"] = {"rows": len(rows), "snapshots_filed": len(grouped), "placements_checked_against_weekly_archive": checked,
                                               "agree": agree, "differences": differences[:20], "difference_count": len(differences)}

    # ------------------------------------------------------------------------------------------------ program measures
    def foundation(self):
        data = load("research/v6/foundation.json.gz")
        ev = self.imp.evidence(ROOT / "research/v6/foundation.json.gz", "Program foundation: coaching, roster and recruiting 2016-2026")
        counts = Counter()
        with self.catalog.transaction():
            for ts in data["team_seasons"]:
                team, season = ts.get("team"), ts.get("season")
                program = self.school(team)
                facets = {"season": [str(season)], **({"school": [program]} if program else {})}
                common = {"season": season, "team": team, "program_id": program, "conference": ts.get("conference"),
                          "historical_pregame_eligible": ts.get("historical_pregame_eligible")}
                for kind, part, subject in (("coaching_measure", "coaching", "coaching"), ("continuity_measure", "roster", "roster"),
                                            ("recruiting_class_snapshot", "recruiting", "recruiting")):
                    if ts.get(part) is None:
                        counts[f"{kind}_unknown"] += 1
                        continue
                    extra = {"four_class_recruits": ts.get("four_class_recruits")} if part == "recruiting" else {}
                    self._file({"record_id": cfa_id(kind, f"foundation/{season}/{team}"), "kind": kind, "title": f"{team} {season}: {subject.title()} Measures",
                                "payload": {**common, part: ts[part], **extra, "scope_note": data.get("eligibility_basis")},
                                "source_ids": ["cfa-research"], "epistemic": "derived_statistic", "verification": "registered", "provenance": "derived",
                                "facets": {**facets, "subject": [subject]}, "links": [self.imp.link("documents", ev)]})
                    counts[kind] += 1
        self.reconciliation["foundation"] = {"team_seasons": len(data["team_seasons"]), **dict(counts),
                                             "named_coaches": 0, "note": "coach identities stay in the private source cache; only measures are filed"}

    def features(self):
        data = load("research/v8/challenger-features.json.gz")
        ev = self.imp.evidence(ROOT / "research/v8/challenger-features.json.gz", "Pregame feature snapshots 2016-2025")
        linked = 0
        with self.catalog.transaction():
            for r in data["records"]:
                game = self.game_ids.get(r["game_id"]) or self.imp.game_ids.get(r["game_id"]) or self.imp.game_ids.get(int(r["game_id"]))
                linked += bool(game)
                schools = sorted(x for x in (self.school(r["home"]), self.school(r["away"])) if x)
                self._file({"record_id": cfa_id("derived_metric", f"v8-pregame-features/{r['game_id']}"), "kind": "derived_metric",
                            "title": f"Pregame Features: {r['away']} at {r['home']} ({r['season']})",
                            "payload": {**r, "home_id": self.school(r["home"]), "away_id": self.school(r["away"]), "game_record": game,
                                        "basis": data["kind"]},
                            "source_ids": ["cfa-research"], "epistemic": "derived_statistic", "verification": "registered", "provenance": "derived",
                            "facets": {"season": [str(r["season"])], "subject": ["features"], **({"school": schools} if schools else {})},
                            "links": [self.imp.link("documents", ev)] + ([self.imp.link("related_to", game)] if game else [])})
        self.reconciliation["features"] = {"records": len(data["records"]), "linked_to_filed_games": linked}

    def retrospective_predictions(self):
        rows = load("research/v6/research-paired-predictions.json.gz")
        ev = self.imp.evidence(ROOT / "research/v6/research-paired-predictions.json.gz", "Retrospective paired predictions 2022-2025")
        by_season = defaultdict(list)
        for r in rows:
            by_season[r["season"]].append(r)
        kinds = Counter(r["prediction_kind"] for r in rows)
        outcomes_checked = outcome_agree = 0
        for season, items in sorted(by_season.items()):
            for r in items:
                rid = self.game_ids.get(r["game_id"])
                if rid:
                    g = self.catalog.resolve(rid)["payload"]
                    if g["completed"]:
                        outcomes_checked += 1
                        outcome_agree += int(g["home_score"] > g["away_score"]) == r["outcome"]
            self._file({"record_id": cfa_id("evaluation", f"v6-paired-retrospective/{season}"), "kind": "evaluation",
                        "title": f"Retrospective Paired Predictions {season} (not authentic pregame forecasts)",
                        "payload": {"season": season, "rows": items, "label": "retrospective: computed after the fact; never an archived pregame prediction"},
                        "source_ids": ["cfa-research"], "epistemic": "derived_statistic", "verification": "registered", "provenance": "derived",
                        "facets": {"season": [str(season)], "subject": ["evaluation", "retrospective"]}, "links": [self.imp.link("documents", ev)]})
        self.reconciliation["retrospective_predictions"] = {"rows": len(rows), "prediction_kind": dict(kinds), "outcomes_checked_against_games": outcomes_checked,
                                                            "outcomes_agree": outcome_agree}

    def evaluations(self):
        filed = []
        for rel in EVALUATIONS:
            if not (ROOT / rel).exists():
                continue
            data = load(rel)
            ev = self.imp.evidence(ROOT / rel)
            self._file({"record_id": cfa_id("evaluation", f"repo/{rel}"), "kind": "evaluation", "title": f"Evaluation: {rel}",
                        "payload": data if len(json.dumps(data)) < 1_500_000 else {"registered_file": rel},
                        "source_ids": ["cfa-research"], "epistemic": "derived_statistic", "verification": "registered", "provenance": "derived",
                        "facets": {"subject": ["evaluation"]}, "links": [self.imp.link("documents", ev)]})
            filed.append(rel)
        self.reconciliation["evaluations"] = {"filed": filed}

    def conference_projections(self):
        data = load("web/public/dual-projections.json")
        ev = self.imp.evidence(ROOT / "web/public/dual-projections.json", "Current three-model projections")
        count = 0
        with self.catalog.transaction():
            for team, row in sorted(data["teams"].items()):
                program = self.school(team)
                if not program:
                    continue
                for model in ("official", "standard", "momentum"):
                    if model not in row:
                        continue
                    self._file({"record_id": cfa_id("conference_projection", f"{model}/{data['season']}/{data['generated_at']}/{team}"),
                                "kind": "conference_projection", "title": f"{team}: {model.title()} Model Projection",
                                "payload": {"season": data["season"], "model": model, "team": team, "program_id": program, "generated_at": data["generated_at"],
                                            "data_retrieved_at": data["data_retrieved_at"], "wins": row.get("wins"), "losses": row.get("losses"),
                                            "remaining": row.get("remaining"), **row[model]},
                                "source_ids": ["cfa-models"], "epistemic": "prediction", "verification": "registered", "provenance": "derived",
                                "facets": {"school": [program], "season": [str(data["season"])], "subject": ["projections", model]},
                                "event_at": data["generated_at"], "links": [self.imp.link("documents", ev)]})
                    count += 1
        self.reconciliation["conference_projections"] = {"filed": count, "generated_at": data["generated_at"]}

    def program_context(self):
        """Program context and report cards. Each snapshot is filed with its own measurement period, so a completed-season
        baseline is never read as the current value (independent audit 2026-12-11)."""
        counts = Counter()
        for rel, kind_key, title in (("web/public/v6-program-context.json", "program-context", "Program Context"),
                                     ("web/public/v5-program-report-cards.json", "report-card", "Program Report Card")):
            data = load(rel)
            ev = self.imp.evidence(ROOT / rel)
            for p in data["programs"]:
                program = self.school(p.get("team"))
                if not program:
                    counts["unresolved"] += 1
                    continue
                self._file({"record_id": cfa_id("program_history", f"{kind_key}/{p['team']}"), "kind": "program_history",
                            "title": f"{p['team']}: {title}", "payload": {"program_id": program, **p, "as_of": data.get("knowledge_as_of") or data.get("as_of"),
                                                                           **snapshot_periods(kind_key, data)},
                            "source_ids": ["cfa-research"], "epistemic": "derived_statistic", "verification": "registered", "provenance": "derived",
                            "facets": {"school": [program], "subject": ["history", kind_key]}, "links": [self.imp.link("documents", ev)]})
                counts[kind_key] += 1
        self.reconciliation["program_context"] = dict(counts)

    def venues(self):
        data = load("data/postseason-announced-2026.json")
        ev = self.imp.evidence(ROOT / "data/postseason-announced-2026.json", "Announced postseason listings")
        listings = Counter(g.get("venue") for g in data["games"] if g.get("venue"))
        for text, games in sorted(listings.items()):
            self._file({"record_id": cfa_id("venue", f"announced-listing/{text}"), "kind": "venue", "title": text[:200],
                        "payload": {"listing": text, "games_listed": games, "normalized_name": None, "city": None,
                                    "note": "free-text listing as published; not normalized or merged (unknown stays unknown)"},
                        "source_ids": ["school-calendars"], "verification": "provisional", "provenance": "official_reported",
                        "facets": {"subject": ["venue"], "season": ["2026"]}, "links": [self.imp.link("documents", ev)]})
        self.reconciliation["venues"] = {"listings": len(listings), "games_without_venue": sum(1 for g in data["games"] if not g.get("venue")),
                                         "note": "the repository has no stadium registry; NCAA schedules carry attendance but no venue"}
