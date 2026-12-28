"""Official CFP selections (Selection Sunday): the 12-team field, seeding and first-round matchups, without CFBD.

  python -m cfb_analytics.cfp_selections     # run by refresh-polls.yml after cfp_publish; a no-op before selection day

Reuses the ranking acquisition machinery (poll_sources: robots-checked Fetcher, site-name resolver, win-loss identity
check, Disputed): the committee's official bracket page is the authoritative source and NCAA.com's bracket the
independent confirmation. A field is published only when it is complete and consistent with the official final CFP
rankings of the same day:

- seeds 1-12, twelve distinct known FBS programs;
- seeding follows the final committee rankings (the 2026-27 format seeds the field in ranking order; the official
  Nov. 24 page's top four seeds are its top four ranked teams, including an independent), with at most five selected
  teams outside the Top 25 (automatic qualifiers);
- printed win-loss records match the published results.

Two publishers listing different fields publish nothing. First-round matchups follow the official format (No. 5 hosts
No. 12, 6-11, 7-10, 8-9; seeds 1-4 receive byes). Once published, the field replaces the model's projected bracket in
the report (`apply`), the last projection is archived permanently for accountability, and the first-round games join the
postseason page (`postseason.merge_official`). Projections are never labelled official, and official selections are
never inferred from projections.
"""
import hashlib
import html as htmllib
import json
import re
from datetime import date, datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

SEASON = 2026
SELECTION_DAY = date(2026, 12, 6)
ANNOUNCED_HOUR_CT = 11                    # selection show: noon Eastern
SELECTIONS = Path(f"data/cfp-selections-{SEASON}.json")
EVIDENCE = Path(f"docs/evidence/cfp-selections-{SEASON}.json")
PROJECTION_ARCHIVE = Path(f"research/archive/cfp-projections/{SEASON}-final-projected-bracket.json")
OFFICIAL_BRACKET = "https://collegefootballplayoff.com/bracket"
NCAA_BRACKET = f"https://www.ncaa.com/brackets/football/fbs/{SEASON}"
FIRST_ROUND = ((5, 12), (6, 11), (7, 10), (8, 9))
SOURCES = (("College Football Playoff", "authoritative", OFFICIAL_BRACKET), ("NCAA.com", "secondary", NCAA_BRACKET))
SEED_PATTERNS = (
    re.compile(r"#\s?(\d{1,2})\s+Seed\s+([A-Z][\w.&'()\- ]+?)\s+\(?(\d{1,2}-\d{1,2})\)?(?=\s|$)"),
    re.compile(r"(?:No\.\s?|\(|\b)(\d{1,2})\)?\s+(?:seed\s+)?([A-Z][\w.&'()\- ]+?)\s+\((\d{1,2}-\d{1,2})\)"),
)
# NCAA.com's bracket (Selection Sunday 2026) marks each slot up as <span class="seed">10</span><span class="name">Texas Tech</span>
# and prints no records; its visible text ("10 Texas Tech 7 Miami (FL)") has no unambiguous separator, so the markup is read.
NCAA_SEED_MARKUP = re.compile(r'<span class="seed"[^>]*>\s*(\d{1,2})\s*</span>\s*<span class="name"[^>]*>([^<]+)</span>')


# Official 2026-27 field rules: the ACC, Big Ten, Big 12 and SEC champions; one bid for the American, Conference USA,
# MAC, Mountain West, Pac-12 and Sun Belt; Notre Dame if ranked in the Top 12; the rest at-large "best remaining
# teams"; all twelve seeded strictly by the committee's final rankings, the top four receiving byes.
# Source conflict on the group bid (recorded Dec 3, 2026): an earlier reading of collegefootballplayoff.com ("About the
# 12-Team CFP Format", Nov 30) says the highest-ranked *champion*; NCAA.com ("How the College Football Playoff works",
# Aug 11, fetched Dec 3) and the CFP selection guide excerpt say the highest-ranked *team*, champion or not. Until the
# official text is re-read, validation accepts a field produced by either reading (and records which), never another.
# Dec 3: NCAA.com (2026-27, updated Aug 27) states "regardless of whether its a conference champion or not"; the CFP
# protocol page is behind bot protection. The simulation's sensitivity to the reading is published (cfp.GROUP_BID_SOURCE).
POWER_CONFERENCES = ("ACC", "Big Ten", "Big 12", "SEC")
GROUP_CONFERENCES = ("American", "Conference USA", "MAC", "Mountain West", "Pac-12", "Sun Belt")
CHAMPIONSHIP_WEEKEND = (date(2026, 12, 4), date(2026, 12, 6))


def conference_champions(games, conference_of, registry=None):
    """{conference: champion} from completed championship-weekend games between two members of the same conference
    (published results only; a conference without a published title game is simply absent). With the verified
    registry (operations/conference-championships.json) only its named championship games count."""
    champions = {}
    verified = {frozenset((e["home"], e["away"])): e["conference"] for e in (registry or {}).get("games", [])}
    for g in games:
        if verified and verified.get(frozenset((g["home"], g["away"]))) != conference_of.get(g["home"]):
            continue
        kick = g.get("start_date")
        if not kick or g.get("home_score") is None or g.get("away_score") is None or g["home_score"] == g["away_score"]:
            continue
        day = datetime.fromisoformat(str(kick).replace("Z", "+00:00")).astimezone(ZoneInfo("America/New_York")).date()
        conference = conference_of.get(g["home"])
        if not (CHAMPIONSHIP_WEEKEND[0] <= day <= CHAMPIONSHIP_WEEKEND[1]) or conference in (None, "Independent") \
                or conference_of.get(g["away"]) != conference:
            continue
        champions[conference] = g["home"] if g["home_score"] > g["away_score"] else g["away"]
    return champions


def rules_field(final_rows, champions, conference_of=None, group_rule="champion"):
    """(field in seed order, automatic qualifiers) under the official rules, or None while a champion is unknown.
    group_rule "champion": the highest-ranked group champion; "team": the highest-ranked group team (needs
    conference_of)."""
    if any(c not in champions for c in POWER_CONFERENCES) or not any(c in champions for c in GROUP_CONFERENCES):
        return None
    rank = {r["team"]: r["rank"] for r in final_rows}
    by_rank = lambda team: (rank.get(team, 99), team)
    automatic = [champions[c] for c in POWER_CONFERENCES]
    if group_rule == "team":
        if not conference_of:
            return None
        group = [r["team"] for r in final_rows if conference_of.get(r["team"]) in GROUP_CONFERENCES]
        group += [champions[c] for c in GROUP_CONFERENCES if c in champions]
    else:
        group = [champions[c] for c in GROUP_CONFERENCES if c in champions]
    automatic.append(min(group, key=by_rank))
    if rank.get("Notre Dame", 99) <= 12:
        automatic.append("Notre Dame")
    at_large = [r["team"] for r in sorted(final_rows, key=lambda r: r["rank"]) if r["team"] not in automatic]
    field = sorted(dict.fromkeys(automatic + at_large[:12 - len(set(automatic))]), key=by_rank)
    return field, set(automatic)


class NotSelected(ValueError):
    """No complete, consistent official field is available yet."""


def due(now):
    local = now.astimezone(ZoneInfo("America/Chicago"))
    return (local.date(), local.hour) >= (SELECTION_DAY, ANNOUNCED_HOUR_CT)


def parse_seeds(page, resolve):
    """{seed: (team, record)} for seeds 1-12 from a bracket page's text; names resolve to the site's names or are
    skipped (fail closed: an incomplete parse is never published)."""
    from .cfp_publish import page_text
    text = page_text(page)
    seeds = {}
    for pattern in SEED_PATTERNS:
        for m in pattern.finditer(text):
            seed = int(m.group(1))
            if not 1 <= seed <= 12 or seed in seeds:
                continue
            name = re.sub(r"\s+", " ", m.group(2)).strip()
            for candidate in (name, *(" ".join(name.split()[:n]) for n in range(len(name.split()) - 1, 0, -1))):
                try:
                    seeds[seed] = (resolve(candidate), m.group(3))
                    break
                except ValueError:
                    continue
        if len(seeds) == 12:
            break
    if len(seeds) < 12:
        markup = {}
        for m in NCAA_SEED_MARKUP.finditer(page):
            seed, name = int(m.group(1)), re.sub(r"\s+", " ", htmllib.unescape(m.group(2))).strip()
            if 1 <= seed <= 12 and seed not in markup:
                # NCAA.com abbreviates "State" as "St." ("Boise St."), the rule its rankings reader also applies.
                for candidate in (name, name[:-4] + " State") if name.endswith(" St.") else (name,):
                    try:
                        markup[seed] = (resolve(candidate), None)     # no record printed: nothing to check
                        break
                    except ValueError:
                        continue
        if len(markup) > len(seeds):
            seeds = markup
    return seeds


def validate(seeds, final_rows, results, resolve, publisher, champions=None, conference_of=None):
    """Seeds -> [{seed, team, cfp_rank, bye[, bid]}] when complete, consistent with the final rankings and, once every
    required champion is known from published results, exactly the field the official rules produce; else NotSelected."""
    from . import poll_sources
    if sorted(seeds) != list(range(1, 13)):
        raise NotSelected(f"{publisher} lists {len(seeds)} of 12 seeds")
    teams = [seeds[s][0] for s in range(1, 13)]
    if len(set(teams)) != 12:
        raise NotSelected(f"{publisher} lists a team twice")
    rank = {r["team"]: r["rank"] for r in final_rows}
    ranks = [rank.get(t, 99) for t in teams]
    if ranks != sorted(ranks):
        raise NotSelected(f"{publisher} seeding does not follow the final committee rankings: {list(zip(teams, ranks))}")
    if sum(r == 99 for r in ranks) > 5:
        raise NotSelected(f"{publisher} lists more than five teams outside the final Top 25")
    if results is not None:
        records = {seeds[s][0]: seeds[s][1] for s in seeds if seeds[s][1] is not None}   # only records the publisher prints
        poll_sources.check_records({"records": records}, resolve, results, publisher)
    readings = [(rule, rules_field(final_rows, champions or {}, conference_of, rule)) for rule in ("team", "champion")]
    readings = [(rule, field) for rule, field in readings if field]
    rules = next((field for _, field in readings if teams == field[0]), None)
    if readings and rules is None:
        raise NotSelected(f"{publisher} field differs from the official selection rules: {teams} vs "
                          + " or ".join(f"{field[0]} ({rule} reading)" for rule, field in readings))
    out = [{"seed": s, "team": seeds[s][0], "cfp_rank": rank.get(seeds[s][0]), "bye": s <= 4} for s in range(1, 13)]
    if rules:
        matched = [rule for rule, field in readings if teams == field[0]]
        for entry in out:
            entry["bid"] = "automatic" if entry["team"] in rules[1] else "at_large"
            if entry["team"] in rules[1] and conference_of and conference_of.get(entry["team"]) in GROUP_CONFERENCES:
                entry["group_bid_reading"] = " and ".join(f"highest-ranked {rule}" for rule in matched)
    return out


def acquire(final_rows, resolve, fetch, results=None, champions=None, conference_of=None):
    """{'seeds', 'first_round', 'verification', 'sources', 'unavailable'}; raises NotSelected or poll_sources.Disputed."""
    from . import poll_sources
    found, unavailable = [], []
    from .commercial_mode import permitted, refusal
    for publisher, role, url in SOURCES:
        if not permitted(publisher):
            unavailable.append({"publisher": publisher, "role": role, "problem": refusal(publisher)})
            continue
        try:
            page = fetch(url)
            seeds = validate(parse_seeds(page, resolve), final_rows, results, resolve, publisher, champions, conference_of)
            found.append((publisher, role, url, seeds, hashlib.sha256(page.encode()).hexdigest()))
        except Exception as error:
            unavailable.append({"publisher": publisher, "role": role, "problem": str(error)[:200]})
    if not found:
        raise NotSelected("No complete official field yet: " + "; ".join(f"{u['publisher']}: {u['problem']}" for u in unavailable))
    primary = found[0]
    for other in found[1:]:
        if [s["team"] for s in other[3]] != [s["team"] for s in primary[3]]:
            raise poll_sources.Disputed(f"{primary[0]} and {other[0]} list different fields")
    verification = ("two_publisher_verified" if len(found) > 1 else
                    "authoritative_secondary_pending" if primary[1] == "authoritative" else "alternate_source_pending")
    seeds = primary[3]
    by_seed = {s["seed"]: s["team"] for s in seeds}
    return {"seeds": seeds, "verification": verification,
            "first_round": [{"home_seed": h, "away_seed": a, "home": by_seed[h], "away": by_seed[a]} for h, a in FIRST_ROUND],
            "sources": [{"publisher": p, "role": r, "url": u, "sha256": h} for p, r, u, _, h in found],
            "unavailable": unavailable}


def official(path=SELECTIONS):
    data = json.loads(path.read_text()) if path.exists() else {}
    return data if data.get("status") == "official" and len(data.get("seeds", [])) == 12 else None


def apply(report, path=SELECTIONS):
    """The report with official selections in place of the projected bracket (kept as archived_projected_bracket)."""
    selections = official(path)
    if not selections:
        return report
    report = dict(report)
    report["official_cfp_selections"] = selections
    if report.get("projected_bracket") is not None:
        report["archived_projected_bracket"] = report.pop("projected_bracket")
    return report


def official_bracket_odds(report, snapshot):
    """The report with its CFP probabilities simulated on the official bracket, once announced.

    The frozen incumbent pipeline simulates a model-selected field. After Selection Sunday the committee's field and
    seeds are facts, so the same simulation is replayed from the report's own validated inputs (v6_scenarios.scenario_input,
    the packet the production report is reproduced from) with the official field fixed: the same game model, draws,
    seed, scale, home edge and title games. Before the announcement, or if a selected team is not modeled, the report is
    returned unchanged."""
    selections = report.get("official_cfp_selections")
    if not selections or not report.get("cfp"):
        return report
    from .cfp import simulate_cfp
    from .v6_scenarios import scenario_input
    data = scenario_input(report, snapshot)
    ordered = sorted(selections["seeds"], key=lambda s: s["seed"])
    if any(s["team"] not in data["teams"] for s in ordered):
        return report
    official_field = {"seeds": [s["team"] for s in ordered],
                      "automatic": [s["team"] for s in ordered if s.get("bid") == "automatic"]}
    base = report["cfp"]
    cfp = simulate_cfp(data["teams"], data["games"], simulations=base["simulations"], seed=base["seed"],
                       scale=data["scale"], home_edge=data["home_edge"], fcs_rating=data["fcs_rating"],
                       title_games=data["title_games"], selection_rules=data.get("selection_rules"),
                       official_field=official_field)
    if "title_game_verification" in base:
        cfp["title_game_verification"] = base["title_game_verification"]
    return dict(report, cfp=cfp)


def archive_projection(report_path, now, path=PROJECTION_ARCHIVE):
    """Permanently keep the last model projection made before the official field (written once, never replaced)."""
    if path.exists() or not report_path.exists():
        return False
    report = json.loads(report_path.read_text())
    if not report.get("projected_bracket"):
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"season": SEASON, "archived_at": now.isoformat(timespec="seconds"),
                                "report_retrieved_at": report.get("retrieved_at"),
                                "label": "Model projection made before the official CFP selections (not official)",
                                "projected_bracket": report["projected_bracket"],
                                "cfp_odds": [{k: t.get(k) for k in ("team", "cfp_field", "first_round_bye", "most_likely_seed")}
                                             for t in (report.get("cfp") or {}).get("teams", [])]}, indent=1) + "\n")
    return True


def run(now, snapshot, resolve, fetch, results=None, path=SELECTIONS, champions=None, conference_of=None):
    """(selections or None, message). Requires the official final rankings of selection day to be published."""
    from . import poll_sources
    if not due(now):
        return None, "selection day has not arrived"
    existing = official(path)
    if existing and existing.get("verification") == "two_publisher_verified":
        return None, "official selections already published and verified"
    if snapshot.get("cfp_published_at") != SELECTION_DAY.isoformat():
        return None, "waiting for the official final CFP rankings of selection day"
    try:
        found = acquire(snapshot.get("cfp_top25") or [], resolve, fetch, results, champions, conference_of)
    except poll_sources.Disputed as reason:
        return None, f"NOT PUBLISHED: {reason}"
    except NotSelected as reason:
        return None, f"official selections not available yet ({str(reason)[:240]})"
    if existing and [s["team"] for s in existing["seeds"]] == [s["team"] for s in found["seeds"]] \
            and found["verification"] != "two_publisher_verified":
        return None, "official selections already published; independent confirmation pending"
    selections = {"season": SEASON, "status": "official", "announced": SELECTION_DAY.isoformat(),
                  "verification": found["verification"], "retrieved_at": now.isoformat(timespec="seconds"),
                  "format": "12-team: seeds 1-4 receive first-round byes; No. 5-8 host No. 12-9 on campus",
                  "rules": "validated against the official field rules" if champions and rules_field(snapshot.get("cfp_top25") or [], champions)
                           else "structural checks only (a conference champion is not yet in the published results)",
                  "seeds": found["seeds"], "first_round": found["first_round"], "sources": found["sources"],
                  "unavailable": found["unavailable"]}
    return selections, f"official selections published ({found['verification']})"


def main():
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from scripts.reconcile_v5_historical_sources import canonical
    from . import poll_sources, postseason
    now = datetime.now(timezone.utc)
    snapshot_path = Path(f"data/poll-{SEASON}-snapshot.json")
    snapshot = json.loads(snapshot_path.read_text()) if snapshot_path.exists() else {}
    report_path = Path(f"data/season-{SEASON}-report.json")
    known = {t["team"] for t in json.loads(report_path.read_text())["rankings"]} if report_path.exists() else set()
    results_path = Path("web/public/fast-results.json")
    games_path = Path(f"data/cfbd-{SEASON}-games.json")
    games = json.loads(games_path.read_text()).get("games", []) if games_path.exists() else []
    events = json.loads(results_path.read_text()).get("events", []) if results_path.exists() else []
    results = poll_sources.records_as_of(games, SELECTION_DAY, events) if games else None
    resolve = poll_sources.resolver(canonical, known, known)
    standings = json.loads(report_path.read_text()).get("conference_standings", {}) if report_path.exists() else {}
    conference_of = {row["team"]: conference for conference, rows in standings.items() for row in rows}
    published = {g["game_id"]: g for g in games if g.get("completed")}
    published.update({e["game_id"]: e for e in events if e.get("game_id") not in published and e.get("home_score") is not None})
    starts = {g["game_id"]: g.get("start_date") for g in games}
    from .cfp import load_title_registry
    # Canonical names (CFBD "Miami" is "Miami (FL)" in the report), so every champion is recognised.
    champions = conference_champions([dict(g, home=canonical(g["home"]), away=canonical(g["away"]),
                                           start_date=g.get("start_date") or starts.get(g["game_id"])) for g in published.values()],
                                     conference_of, load_title_registry(SEASON))
    selections, message = run(now, snapshot, resolve, poll_sources.Fetcher().get, results, champions=champions,
                              conference_of=conference_of)
    print(message)
    if message.startswith("NOT PUBLISHED"):
        print(f"::warning::CFP selections {message}")
    status = "official" if (selections or official()) else ("pending" if due(now) else None)
    if status and snapshot.get("cfp_selections_status") != status:
        snapshot["cfp_selections_status"] = status          # the watcher retries every 30 minutes while pending
        snapshot_path.write_text(json.dumps(snapshot, indent=2) + "\n")
    if selections:
        archive_projection(report_path, now)
        SELECTIONS.write_text(json.dumps(selections, indent=2) + "\n")
        EVIDENCE.write_text(json.dumps(selections, indent=1) + "\n")
        postseason.write_public_with_official(selections)


if __name__ == "__main__":
    main()
