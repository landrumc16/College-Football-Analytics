"""Permanent school intelligence pages: one crawlable page per program, built from data the site already publishes.

    python -m cfb_analytics.school_pages --site web/dist [--base https://collegefbanalytics.com]

Writes `schools.html` (the index), `schools/<slug>.html` and `schools/schools.css` into the site, and adds the pages
to its `sitemap.xml`. Pages are plain files at exact paths because the Cloudflare mirror serves exact paths only
(`html_handling: none`; scripts/package_static_site.py), so a directory URL would not resolve there. Nothing is collected or modelled here: every figure is read from the deployed season report, team
outlook, program report cards, program context, postseason file and verified 2016-2025 season records, and every
forecast shown is one recorded before kickoff in the official ledger (`model_accountability.ledger_rows`, the same
population as the site's prediction accountability). Forecasts are never reconstructed and games are never selected by
outcome. A missing input leaves its section out with a note; it never invents a value.

The app itself remains the interactive product; these pages are the search-friendly, linkable summary of each program.
"""
from __future__ import annotations

import argparse
import html
import json
import re
import unicodedata
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASE = "https://collegefbanalytics.com"
# Featured programs (listed first, and the priority for original editorial work): Texas Tech, the founding audience,
# then the first twenty brands of the audience research (research/journal/audience/brand-opportunity-2026.json).
# Every other program in the season report is published too (all_schools).
SCHOOLS = ["Texas Tech", "Alabama", "Notre Dame", "Ohio State", "Michigan", "Texas", "Georgia", "Florida", "Miami (FL)",
           "Oklahoma", "LSU", "Clemson", "Auburn", "Tennessee", "Nebraska", "Florida State", "USC", "Penn State",
           "North Dakota State", "Texas A&M", "Oregon"]
SCHOOL_NAMES = {"Miami (FL)": "Miami", "USC": "USC", "LSU": "LSU"}


def slug(team):
    # Accents fold to ASCII (San José -> san-jose); apostrophes and the okina join (Hawaiʻi -> hawaii).
    text = unicodedata.normalize("NFKD", team).encode("ascii", "ignore").decode().lower()
    text = re.sub(r"['\u2019]", "", text.replace("&", "").replace("(fl)", ""))
    return re.sub(r"[^a-z0-9]+", "-", text).strip("-")


def esc(value):
    return html.escape(str(value), quote=True)


def _load(directory, name):
    path = Path(directory) / name
    try:
        return json.loads(path.read_text()) if path.exists() else None
    except ValueError:
        return None


def _date(iso):
    if not iso:
        return "unknown"
    try:
        d = datetime.fromisoformat(str(iso).replace("Z", "+00:00"))
    except ValueError:
        return "unknown"
    return f"{d:%B} {d.day}, {d.year}"


def _short_date(iso):
    try:
        d = datetime.fromisoformat(str(iso).replace("Z", "+00:00"))
    except ValueError:
        return "TBD"
    return f"{d:%b} {d.day}"


def _pct(x, digits=0):
    return f"{x * 100:.{digits}f}%"


def _record(w, l):
    return f"{w}\u2013{l}"


def load_inputs(site, root=ROOT):
    """Everything the pages read: the site's own published files (the exact deployed bytes) and the forecast ledger.
    Each value may be None; the page then leaves the section out or says it is unavailable."""
    site = Path(site)
    inputs = {
        "report": _load(site, "season-report.json"),
        "outlook": _load(site, "v10-team-outlook.json"),
        "accountability": _load(site, "v10-model-accountability.json"),
        "cards": _load(site, "v5-program-report-cards.json"),
        "context": _load(site, "v6-program-context.json"),
        "postseason": _load(site, "postseason-2026.json"),
        "seasons": _load(root / "research/archive/results", "team-season-records-2016-2025.json"),
        "ledger": None,
    }
    try:
        from .forecast_ledger import ALIASES
        from .model_accountability import ledger_rows
        from .parity import load_baseline
        history = json.loads((root / "data" / "pregame-2026-history.json").read_text())
        snapshot = json.loads((root / "data" / "cfbd-2026-games.json").read_text())
        fbs = {t["name"] for t in load_baseline()[0]}
        rows, eligible = ledger_rows(history, snapshot, fbs)
        kickoffs = {str(g["game_id"]): g.get("start_date") for g in snapshot["games"]}
        inputs["ledger"] = {"rows": rows, "eligible": eligible, "aliases": ALIASES, "kickoffs": kickoffs,
                            "recorded": {gid: f.get("forecast_recorded_at") for gid, f in history.items()}}
    except Exception as exc:  # accountability is one section; its absence never blocks the page
        inputs["ledger_error"] = f"{type(exc).__name__}: {exc}"
    return inputs


# --- sections ------------------------------------------------------------------------------------------------
def _glance(team, inp):
    report = inp["report"] or {}
    rank = next((r for r in report.get("rankings", []) if r["team"] == team), None)
    if not rank:
        return None, ""
    teams = len(report.get("rankings", []))
    conf = next((c for c, rows in (report.get("conference_standings") or {}).items() if any(r["team"] == team for r in rows)), None)
    standing = None
    if conf:
        rows = report["conference_standings"][conf]
        standing = next(((i + 1, r) for i, r in enumerate(rows) if r["team"] == team), None)
    ex = rank.get("ranking_explanation") or {}
    lead = ("rating" if ex.get("rating_contribution", 0) > ex.get("wins_contribution", 0) else "projected wins")
    facts = [("Model ranking", f"No. {rank['rank']} of {teams}"),
             ("Regular-season record", _record(rank["wins"], rank["losses"])),
             ("Team rating", f"{rank['rating']:+.1f} points vs. an average FBS team")]
    if standing:
        facts.append(("Conference", f"{esc(conf)}: {standing[0]}{_ordinal(standing[0])} in the standings"))
    dl = "".join(f"<div><dt>{esc(k)}</dt><dd>{v if k == 'Conference' else esc(v)}</dd></div>" for k, v in facts)
    why = (f"<p class=\"why\"><strong>Why No. {rank['rank']}:</strong> the ranking combines projected wins "
           f"({ex.get('projected_wins', rank.get('projected_wins'))}) and the team rating, each standardized against "
           f"every FBS team. Here {lead} carried more weight (projected wins {ex.get('wins_contribution', 0):+.2f}, "
           f"rating {ex.get('rating_contribution', 0):+.2f} standard units). There is no separate "
           f"strength-of-schedule term; schedule enters through the rating, which adjusts every result for the "
           f"opponent.</p>")
    return conf, f"<section id=\"glance\"><h2>At a glance</h2><dl class=\"facts\">{dl}</dl>{why}</section>"


def _ordinal(n):
    return "th" if 10 <= n % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")


def _analysis(team, inp):
    outlook = next((t for t in (inp["outlook"] or {}).get("teams", []) if t["team"] == team), None)
    if not outlook:
        return "<section id=\"analysis\"><h2>How good, and why</h2><p class=\"note\">The team analysis is not available in this build.</p></section>"
    a, q = outlook.get("answers", {}), outlook.get("quality", {})
    rows = [("How good", a.get("how_good")), ("Record in context", a.get("record")), ("Strengths", a.get("strengths")),
            ("Weaknesses", a.get("weaknesses")), ("Recent direction", a.get("direction")), ("Outlook", a.get("outlook"))]
    body = "".join(f"<div><dt>{esc(k)}</dt><dd>{esc(v)}</dd></div>" for k, v in rows if v)
    units = ""
    if q.get("offense_epa") and q.get("defense_epa"):
        units = (f"<p class=\"note\">Opponent-adjusted efficiency (expected points added per play): offense "
                 f"{q['offense_epa']['rank']}{_ordinal(q['offense_epa']['rank'])}, defense "
                 f"{q['defense_epa']['rank']}{_ordinal(q['defense_epa']['rank'])} of {q.get('teams', 138)}; schedule faced "
                 f"{q.get('schedule_rank')}{_ordinal(q.get('schedule_rank') or 0)} toughest. Ranks carry sampling "
                 f"uncertainty; neighbouring ranks are often statistically indistinguishable.</p>")
    return f"<section id=\"analysis\"><h2>How good, and why</h2><dl class=\"answers\">{body}</dl>{units}</section>"


def _games(team, inp):
    """Every game, in order, with the forecast recorded before kickoff where the ledger has one. Never filtered."""
    report, post, ledger = inp["report"] or {}, inp["postseason"] or {}, inp["ledger"]
    by_id = {}
    for r in (ledger or {}).get("rows", []):
        by_id[str(r["game_id"])] = r
    aliases = (ledger or {}).get("aliases", {})
    kickoffs = (ledger or {}).get("kickoffs", {})
    rows, scored = [], []
    ranked = {r["team"] for r in report.get("rankings", [])}
    games = [g for g in report.get("schedule", []) if team in (g["home"], g["away"])]
    games.sort(key=lambda g: (kickoffs.get(str(g["game_id"])) or "", g.get("week") or 0))
    seen = {str(g["game_id"]) for g in games}
    pgames = [g for g in post.get("games", []) if team in (g["home"], g["away"]) and str(g["game_id"]) not in seen]
    for g in games + pgames:
        home = g["home"] == team
        opp = g["away"] if home else g["home"]
        where = "vs." if g.get("neutral_site") else ("vs." if home else "at")
        label = g.get("label") if g in pgames else None
        when = _short_date(g.get("start_date") or kickoffs.get(str(g["game_id"])))
        if g.get("completed"):
            us, them = (g["home_score"], g["away_score"]) if home else (g["away_score"], g["home_score"])
            result = f"{'W' if us > them else 'L'} {us}\u2013{them}"
            res = g.get("result") or {}
            if res.get("status") == "provisional":
                result += " <span class=\"tag\">provisional</span>"
            elif res.get("status") == "confirmed" and res.get("verified_by") == "two_official_sources":
                result += " <span class=\"tag verified\">verified by two official sources</span>"   # not a forecast hit
        else:
            result = "Upcoming"
        f = by_id.get(str(g["game_id"]))
        forecast = "<span title=\"No forecast recorded before kickoff\">\u2014</span>"
        if f:
            p = f["p"] if aliases.get(team, team) == f["home"] else 1 - f["p"]
            m = f["margin"] if f["margin"] is not None else None
            m = (m if aliases.get(team, team) == f["home"] else -m) if m is not None else None
            forecast = f"{_pct(p)} to win" + (f", {m:+.1f} margin" if m is not None else "")
            if g.get("completed"):
                won = (us > them)
                hit = (p >= 0.5) == won
                err = abs((m or 0) - (us - them)) if m is not None else None
                scored.append({"hit": hit, "err": err, "p": p, "won": won})
                forecast += f" <span class=\"tag {'ok' if hit else 'miss'}\">{'called it' if hit else 'missed'}</span>"
        elif not g.get("completed") and g in pgames and g.get("prediction"):
            pr = g["prediction"]
            p = pr["home_win_probability"] if home else 1 - pr["home_win_probability"]
            forecast = f"{_pct(p)} to win (published forecast; scored once final)"
        linked = ranked is not None and opp in ranked
        opp_name = ((f"<a href=\"{slug(opp)}.html\">{esc(opp)}</a>" if linked else esc(opp))
                    + (f"<br><small>{esc(label)}</small>" if label else ""))
        rows.append(f"<tr><td>{esc(when)}</td><td>{where} {opp_name}</td><td>{result}</td><td>{forecast}</td></tr>")
    if not rows:
        return "", []
    table = ("<div class=\"table\"><table><caption>Every 2026 game, in date order</caption><thead><tr><th scope=\"col\">Date</th>"
             "<th scope=\"col\">Opponent</th><th scope=\"col\">Result</th><th scope=\"col\">Our pregame forecast</th></tr></thead>"
             f"<tbody>{''.join(rows)}</tbody></table></div><p class=\"note\">\u2014 No forecast was recorded before kickoff "
             f"(the public forecast ledger began {_date(_ledger_began(ledger))}). Probabilities and margins are this team's.</p>")
    return f"<section id=\"games\"><h2>Game by game</h2>{table}</section>", scored


def _ledger_began(ledger):
    return min((v for v in (ledger or {}).get("recorded", {}).values() if v), default=None)


def _accountability(team, inp, scored):
    acc = (inp["accountability"] or {}).get("incumbent_baseline")
    ledger = inp["ledger"]
    if ledger is None:
        return ("<section id=\"accountability\"><h2>How our forecasts did</h2><p class=\"note\">The forecast ledger is not "
                "available in this build, so no forecast is scored here.</p></section>")
    began = _ledger_began(ledger)
    n = len(scored)
    parts = []
    if n:
        hits = sum(s["hit"] for s in scored)
        errs = [s["err"] for s in scored if s["err"] is not None]
        parts.append(f"<p>For {esc(SCHOOL_NAMES.get(team, team))}'s games, the official model's forecasts recorded before kickoff "
                     f"picked the winner in <strong>{hits} of {n}</strong>"
                     + (f", missing the final margin by {sum(errs) / len(errs):.1f} points on average" if errs else "")
                     + ". That is a small sample: one team's season cannot show whether the model is well calibrated.</p>")
    else:
        parts.append("<p>None of this team's completed games has a forecast recorded before kickoff in the ledger yet.</p>")
    if acc:
        parts.append(f"<p>Across all {acc['games']} completed FBS games with a recorded pregame forecast, the model picked "
                     f"{_pct(acc['winner_accuracy'], 1)} of winners, with a Brier score of {acc['brier']:.3f} "
                     f"(0.25 is a coin flip) and an average margin error of {acc['margin_mae']:.1f} points. Its stated "
                     f"probabilities differ from observed win rates by {_pct(acc['expected_calibration_error'], 1)} on "
                     f"average.</p>")
    parts.append(f"<p class=\"note\">What counts: only forecasts written to the public ledger before kickoff, for every such "
                 f"game, wins and misses alike; the ledger began {_date(began)}, so earlier games show no forecast. "
                 f"Retrospective replays of past seasons are research results and are reported separately in the app's "
                 f"Research section, never mixed in here.</p>")
    return f"<section id=\"accountability\"><h2>How our forecasts did</h2>{''.join(parts)}</section>"


def _history(team, inp):
    seasons = (inp["seasons"] or {}).get("seasons", [])
    rows = []
    for s in seasons:
        t = next((x for x in s.get("teams", []) if x.get("team") == team), None)
        if not t:
            continue
        note = " <span class=\"tag\">shortened season; excluded from grades</span>" if s["season"] == 2020 else ""
        rows.append(f"<tr><th scope=\"row\">{s['season']}</th><td>{_record(t['wins'], t['losses'])}{note}</td>"
                    f"<td>{_record(t['fbs_wins'], t['fbs_losses'])}</td><td>{t['points_for']}\u2013{t['points_against']}</td></tr>")
    card = next((p for p in (inp["cards"] or {}).get("programs", []) if p["team"] == team), None)
    ctx = next((p for p in (inp["context"] or {}).get("programs", []) if p["team"] == team), None)
    out = []
    if card:
        cur = card.get("current") or card
        cats = cur.get("categories") or {}
        traj = cur.get("trajectory") or card.get("trajectory") or {}
        win = traj.get("windows") or {}
        out.append("<dl class=\"facts\">"
                   + f"<div><dt>Program grade</dt><dd>{esc(cur.get('overall_grade') or 'N/A')}</dd></div>"
                   + "".join(f"<div><dt>{esc(k.title())}</dt><dd>{esc((v or {}).get('grade') or 'N/A')}</dd></div>" for k, v in cats.items())
                   + "</dl>")
        if win:
            out.append(f"<p>Win rate against FBS opponents: {_pct(win.get('3', 0))} over the last three seasons, "
                       f"{_pct(win.get('5', 0))} over five and {_pct(win.get('10', 0))} over ten; the program is "
                       f"<strong>{esc(traj.get('direction', 'unrated'))}</strong> on the slope of those windows.</p>")
        out.append("<p class=\"note\">Grades compare every eligible FBS program on three equally weighted measures: "
                   "strength (the model rating), hype (poll history) and trajectory (the direction of win rates), from "
                   "verified 2016\u20132025 results; 2020 is excluded.</p>")
    if ctx:
        bits = []
        co = ctx.get("coaching") or {}
        if co.get("unambiguous_dominant_coach"):
            bits.append(("the same head coach for " if co.get("same_dominant_coach_as_prior_season") else "a coaching change after ")
                        + (f"{co['consecutive_observed_seasons']} consecutive seasons" if co.get("same_dominant_coach_as_prior_season")
                           else "the prior season"))
        if all(isinstance((ctx.get(k) or {}).get("blue_chip_share"), (int, float)) for k in ("recent", "prior")):
            bits.append(f"blue-chip recruits rose from {_pct(ctx['prior']['blue_chip_share'])} to "
                        f"{_pct(ctx['recent']['blue_chip_share'])} of signees"
                        if ctx['recent']['blue_chip_share'] >= ctx['prior']['blue_chip_share'] else
                        f"blue-chip recruits fell from {_pct(ctx['prior']['blue_chip_share'])} to "
                        f"{_pct(ctx['recent']['blue_chip_share'])} of signees")
        roster = ctx.get("roster") or {}
        if roster.get("returning_share_of_current_roster") is not None:
            bits.append(f"{_pct(roster['returning_share_of_current_roster'])} of the 2026 roster returned from 2025")
        if bits:
            span = lambda k: (ctx.get(k) or {}).get("seasons") or []
            when = (f" Recruiting compares {span('prior')[0]}\u2013{span('prior')[-1]} with {span('recent')[0]}\u2013"
                    f"{span('recent')[-1]} signing classes;" if span("prior") and span("recent") else "")
            out.append(f"<p>Program context: {esc('; '.join(bits))}.{when} roster figures describe listed players, "
                       "not playing time.</p>")
    if rows:
        out.append("<div class=\"table\"><table><caption>Season by season, 2016\u20132025 (verified final results)</caption>"
                   "<thead><tr><th scope=\"col\">Season</th><th scope=\"col\">Record</th><th scope=\"col\">vs. FBS</th>"
                   f"<th scope=\"col\">Points for\u2013against</th></tr></thead><tbody>{''.join(reversed(rows))}</tbody></table></div>")
    if not out:
        return ""
    return f"<section id=\"history\"><h2>Program health, 2016\u20132026</h2>{''.join(out)}</section>"


CSS = """*{box-sizing:border-box}body{margin:0;font:16px/1.55 system-ui,-apple-system,Segoe UI,Roboto,sans-serif;color:#18233a;background:#f6f4ee}
a{color:#0f2340}header.site{background:#0f2340;color:#fff;border-bottom:4px solid #c9a227}header.site .in{max-width:880px;margin:0 auto;padding:12px 16px;display:flex;justify-content:space-between;gap:12px;flex-wrap:wrap}
header.site a{color:#fff;text-decoration:none;font-weight:700}header.site nav a{font-weight:500;margin-left:14px;color:#e9d9a0}
main{max-width:880px;margin:0 auto;padding:8px 16px 48px}h1{font:700 2rem/1.2 Georgia,serif;margin:20px 0 4px}.dek{color:#4a5568;margin:0 0 6px}
.stamp{font-size:.85rem;color:#4a5568;border-left:3px solid #c9a227;padding:4px 10px;background:#fff}
section{background:#fff;border:1px solid #e4dfd0;border-radius:10px;padding:16px;margin:18px 0}h2{font:700 1.25rem Georgia,serif;margin:0 0 10px;color:#0f2340}
dl.facts{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px;margin:0}dl.facts div{background:#f6f4ee;border-radius:8px;padding:10px}
dt{font-size:.78rem;text-transform:uppercase;letter-spacing:.04em;color:#5a6473}dd{margin:2px 0 0;font-weight:600}
dl.answers div{padding:8px 0;border-top:1px solid #eee}dl.answers dd{font-weight:400}.why,.note{font-size:.92rem;color:#3d4757}.note{color:#5a6473}
.table{overflow-x:auto;max-height:70vh;overflow-y:auto;border:1px solid #eee;border-radius:8px}table{border-collapse:collapse;width:100%;font-size:.92rem}
caption{text-align:left;font-weight:600;padding:8px}td:first-child{white-space:nowrap}th,td{padding:8px;border-top:1px solid #eee;text-align:left;vertical-align:top}thead th{position:sticky;top:0;background:#0f2340;color:#fff}
.tag{display:inline-block;font-size:.72rem;padding:1px 6px;border-radius:9px;background:#eee;color:#333;white-space:nowrap}.tag.ok{background:#e3f1e6;color:#1d5b2c}.tag.verified{background:#e6ecf5;color:#0f2340}.tag.miss{background:#f8e5e3;color:#8a2a1f}
.cta{display:inline-block;background:#0f2340;color:#fff;padding:10px 14px;border-radius:8px;text-decoration:none;font-weight:600;margin:4px 8px 4px 0}
ul.schools{columns:2;padding-left:18px}footer{max-width:880px;margin:0 auto;padding:0 16px 40px;font-size:.85rem;color:#5a6473}
figure{display:inline-block;margin:6px 12px 12px 0;max-width:100%}figure img{max-width:100%;height:auto;border-radius:8px;border:1px solid #e4dfd0}
figcaption{font-size:.85rem}h3{font:700 1rem Georgia,serif;margin:14px 0 4px}
@media(min-width:700px){ul.schools{columns:3}}"""


def _app_link(team, view):
    """Into the app with this school selected; `from` lets the app's consented analytics attribute the visit."""
    from urllib.parse import quote
    return f"../?from=school_page&amp;school={quote(team)}#/{view}"


def _share(team, inp, base, canonical):
    cards = inp.get("share_cards", set())
    if slug(team) not in cards:
        return ""
    from .share_cards import matchup_name, upcoming_matchups
    games = [g for g in upcoming_matchups(inp) if team in (g["home"], g["away"]) and matchup_name(g) in cards]
    figs = [(f"../cards/{slug(team)}.jpg", f"{SCHOOL_NAMES.get(team, team)} 2026 intelligence card")]
    figs += [(f"../cards/{matchup_name(g)}.jpg", f"{g['away']} vs. {g['home']} forecast card") for g in games]
    imgs = "".join(f"<figure><a href=\"{src}\"><img src=\"{src}\" alt=\"{esc(alt)}\" width=\"600\" height=\"315\" loading=\"lazy\"></a>"
                   f"<figcaption><a href=\"{src}\" download>Download</a></figcaption></figure>" for src, alt in figs)
    return (f"<section id=\"share\"><h2>Share</h2><p>Link: <a href=\"{esc(canonical)}\">{esc(canonical.split('://', 1)[-1])}</a>. "
            "Shared links show the first card as their preview.</p>" + imgs + "</section>")


def _shell(title, description, canonical, body, depth, ld, image=None):
    up = "../" * depth
    preview = (f"<meta property=\"og:image\" content=\"{esc(image)}\"><meta property=\"og:image:width\" content=\"1200\">"
               "<meta property=\"og:image:height\" content=\"630\"><meta name=\"twitter:card\" content=\"summary_large_image\">"
               f"<meta name=\"twitter:image\" content=\"{esc(image)}\">" if image else "")
    return ("<!DOCTYPE html><html lang=\"en\"><head><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">"
            f"<title>{esc(title)}</title><meta name=\"description\" content=\"{esc(description)}\">"
            f"<link rel=\"canonical\" href=\"{esc(canonical)}\"><meta property=\"og:title\" content=\"{esc(title)}\">"
            f"<meta property=\"og:description\" content=\"{esc(description)}\"><meta property=\"og:url\" content=\"{esc(canonical)}\">"
            "<meta property=\"og:type\" content=\"website\"><meta name=\"theme-color\" content=\"#0f2340\">" + preview +
            f"<link rel=\"stylesheet\" href=\"{up}schools/schools.css\"><link rel=\"icon\" href=\"{up}icons/icon-192.png\">"
            f"<script type=\"application/ld+json\">{json.dumps(ld, ensure_ascii=False).replace('</', '<' + chr(92) + '/')}</script></head><body>"
            f"<header class=\"site\"><div class=\"in\"><a href=\"{up}\">College Football Analytics</a><nav aria-label=\"Site\">"
            f"<a href=\"{up}schools.html\">Schools</a><a href=\"{up}#/rankings\">Rankings</a><a href=\"{up}#/research\">Research</a></nav></div></header>"
            f"<main id=\"main\">{body}</main><footer><p>Model estimates are probabilistic, not guarantees. Rankings are our model; "
            "historical figures are descriptive. Data: the site's published season report (collegefootballdata.com, with "
            "official school and conference calendars for recent finals) and verified 2016\u20132025 results. "
            f"<a href=\"{up}privacy.html\">Privacy</a> \u00b7 <a href=\"{up}contact.html\">Contact</a></p></footer></body></html>")


def school_page(team, inp, base=BASE):
    report = inp["report"] or {}
    fresh = report.get("data_freshness") or {}
    name = SCHOOL_NAMES.get(team, team)
    conf, glance = _glance(team, inp)
    if not glance:
        return None
    games, scored = _games(team, inp)
    post = inp["postseason"] or {}
    stamp = (f"<p class=\"stamp\">Season data: regular-season results verified {esc(_date(fresh.get('ratings_inputs_verified_at') or report.get('retrieved_at')))}; "
             f"detailed statistics behind the ratings checked {esc(_date(fresh.get('retrieved_at') or report.get('retrieved_at')))}"
             + ("; postseason finals marked provisional await independent verification" if any(
                 (g.get('result') or {}).get('status') == 'provisional'
                 and team in (g['home'], g['away']) for g in post.get('games', [])) else "")
             + f". Page built {esc(_date(report.get('generated_at')))}.</p>")
    rank = next(r for r in report["rankings"] if r["team"] == team)
    description = (f"{name} football 2026: No. {rank['rank']} in the College Football Analytics model, "
                   f"{_record(rank['wins'], rank['losses'])} regular season, strengths, every game with our pregame "
                   f"forecast and how it did, and program history since 2016.")
    canonical = f"{base}/schools/{slug(team)}.html"
    body = (f"<h1>{esc(name)} football</h1><p class=\"dek\">{esc(conf or '')} \u00b7 2026 season intelligence</p>{stamp}"
            + glance + _analysis(team, inp) + games + _accountability(team, inp, scored) + _history(team, inp)
            + _share(team, inp, base, canonical)
            + f"<section id=\"explore\"><h2>Explore further</h2><p><a class=\"cta\" href=\"{_app_link(team, 'profile')}\">{esc(name)} in the app</a>"
            f"<a class=\"cta\" href=\"{_app_link(team, 'compare')}\">Compare {esc(name)} with any school</a>"
            f"<a class=\"cta\" href=\"{_app_link(team, 'predictions')}\">Upcoming forecasts</a></p></section>")
    ld = {"@context": "https://schema.org", "@type": "WebPage", "name": f"{name} football 2026", "url": canonical,
          "description": description, "dateModified": report.get("generated_at"),
          "about": {"@type": "SportsTeam", "name": f"{name} football", "sport": "American football",
                    **({"memberOf": {"@type": "SportsOrganization", "name": conf}} if conf else {})},
          "isPartOf": {"@type": "WebSite", "name": "College Football Analytics", "url": base + "/"}}
    image = f"{base}/cards/{slug(team)}.jpg" if slug(team) in inp.get("share_cards", set()) else None
    return _shell(f"{name} Football 2026: Ranking, Forecasts and Program History | College Football Analytics",
                  description, canonical, body, 1, ld, image=image)


def index_page(teams, inp, base=BASE):
    report = inp["report"] or {}
    ranks = {r["team"]: r for r in report.get("rankings", [])}
    item = lambda t: (f"<li><a href=\"schools/{slug(t)}.html\">{esc(SCHOOL_NAMES.get(t, t))}</a> <small>No. {ranks[t]['rank']}, "
                      f"{_record(ranks[t]['wins'], ranks[t]['losses'])}</small></li>")
    published = set(teams)
    featured = "".join(item(t) for t in SCHOOLS if t in published)
    groups = []
    for conf, rows in sorted((report.get("conference_standings") or {}).items()):
        members = sorted((r["team"] for r in rows if r["team"] in published), key=lambda t: SCHOOL_NAMES.get(t, t))
        if members:
            groups.append(f"<h3>{esc(conf)}</h3><ul class=\"schools\">{''.join(item(t) for t in members)}</ul>")
    body = ("<h1>School intelligence</h1><p class=\"dek\">A permanent page for each program: where it ranks and why, every "
            "game with our pregame forecast, how those forecasts did, and program history since 2016.</p>"
            f"<section><h2>Featured programs</h2><ul class=\"schools\">{featured}</ul></section>"
            f"<section><h2>Every program, by conference</h2>{''.join(groups)}</section>")
    canonical = f"{base}/schools.html"
    ld = {"@context": "https://schema.org", "@type": "CollectionPage", "name": "School intelligence", "url": canonical}
    return _shell("School Intelligence: College Football Program Pages | College Football Analytics",
                  "Permanent pages for college football programs: model ranking explained, pregame forecasts and their "
                  "record, and program history since 2016.", canonical, body, 0, ld)


def add_to_sitemap(path, urls):
    path = Path(path)
    if not path.exists():
        return 0
    text = path.read_text()
    new = [u for u in urls if f"<loc>{u}</loc>" not in text]
    entries = "".join(f"  <url><loc>{u}</loc><changefreq>weekly</changefreq><priority>0.7</priority></url>\n" for u in new)
    path.write_text(text.replace("</urlset>", entries + "</urlset>"))
    return len(new)


def all_schools(inp):
    """Featured programs first, then every other program in the season report's rankings (every FBS team)."""
    ranked = [r["team"] for r in (inp["report"] or {}).get("rankings", [])]
    return [t for t in SCHOOLS if t in ranked] + sorted(t for t in ranked if t not in SCHOOLS)


def build(site, base=BASE, root=ROOT, schools=None):
    site = Path(site)
    inp = load_inputs(site, root)
    inp["share_cards"] = {p.stem for p in (site / "cards").glob("*.jpg")} if (site / "cards").is_dir() else set()
    if not (inp["report"] or {}).get("rankings"):
        raise SystemExit("school pages: no season report rankings in the site; nothing written")
    out = site / "schools"
    out.mkdir(parents=True, exist_ok=True)
    (out / "schools.css").write_text(CSS)
    written = []
    for team in schools or all_schools(inp):
        page = school_page(team, inp, base)
        if page is None:
            continue
        (out / f"{slug(team)}.html").write_text(page)
        written.append(team)
    (site / "schools.html").write_text(index_page(written, inp, base))
    added = add_to_sitemap(site / "sitemap.xml", [f"{base}/schools.html"] + [f"{base}/schools/{slug(t)}.html" for t in written])
    return {"pages": len(written), "schools": written, "sitemap_added": added, "share_cards": len(inp["share_cards"]),
            "ledger": inp["ledger"] is not None,
            "ledger_error": inp.get("ledger_error")}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--site", type=Path, required=True)
    ap.add_argument("--base", default=BASE)
    args = ap.parse_args(argv)
    print(json.dumps(build(args.site, args.base)))


if __name__ == "__main__":
    main()
