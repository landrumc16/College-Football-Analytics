"""Shareable intelligence cards (1200x630) for school pages and upcoming matchups, from the same published inputs.

    python -m cfb_analytics.share_cards html --site web/dist --out CARD_HTML_DIR
    node scripts/render_share_cards.mjs CARD_HTML_DIR web/dist/cards        # JPEGs with the deploy's Chromium

The deploy renders the cards before writing the school pages, which then reference only the cards that exist. A card
states only figures the school page states: model rank, record, opponent-adjusted unit ranks, the pregame ledger
record, and the published forecast for an upcoming game. Each card carries its data dates, the site name and the
address of the permanent page it belongs to. Nothing is fetched or modelled here.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from . import school_pages as sp

W, H = 1200, 630
STYLE = """*{box-sizing:border-box;margin:0}html,body{width:1200px;height:630px;overflow:hidden}
body{font-family:'DejaVu Sans','Liberation Sans',Arial,sans-serif;background:#0f2340;color:#fff;padding:54px 64px;display:flex;flex-direction:column}
.brand{display:flex;justify-content:space-between;align-items:center;color:#e9d9a0;font-weight:700;font-size:26px;letter-spacing:.02em}
.brand span{color:#c9a227}.bar{height:6px;background:#c9a227;margin:18px 0 26px;width:120px}
h1{font-family:'DejaVu Serif',Georgia,serif;font-size:68px;line-height:1.05}h1.m{font-size:54px}.dek{font-size:26px;color:#cfd8e6;margin-top:8px}
.stats{display:flex;gap:22px;margin-top:34px}.stat{background:#17305a;border-radius:14px;padding:18px 22px;flex:1}
.stat b{display:block;font-size:44px;color:#fff}.stat i{font-style:normal;font-size:20px;color:#cfd8e6;text-transform:uppercase;letter-spacing:.05em}
.foot{margin-top:auto;display:flex;justify-content:space-between;font-size:20px;color:#cfd8e6}.foot b{color:#e9d9a0;font-weight:600}
.prob{display:flex;height:22px;border-radius:11px;overflow:hidden;margin-top:30px}.prob div:first-child{background:#c9a227}.prob div:last-child{background:#5d7299}
.pl{display:flex;justify-content:space-between;font-size:30px;margin-top:12px;font-weight:700}"""


def _page(body, title):
    return (f"<!DOCTYPE html><html lang=\"en\"><head><meta charset=\"utf-8\"><title>{sp.esc(title)}</title>"
            f"<style>{STYLE}</style></head><body>{body}</body></html>")


def _rank(team, report):
    return next((r for r in (report or {}).get("rankings", []) if r["team"] == team), None)


def _dates(report):
    fresh = (report or {}).get("data_freshness") or {}
    return (f"Results {sp._short_date(fresh.get('ratings_inputs_verified_at') or report.get('retrieved_at'))} \u00b7 "
            f"statistics {sp._short_date(fresh.get('retrieved_at') or report.get('retrieved_at'))}")


def school_card(team, inp, base=sp.BASE):
    report = inp["report"] or {}
    rank = _rank(team, report)
    if not rank:
        return None
    outlook = next((t for t in (inp["outlook"] or {}).get("teams", []) if t["team"] == team), None) or {}
    q = outlook.get("quality") or {}
    conf = next((c for c, rows in (report.get("conference_standings") or {}).items() if any(r["team"] == team for r in rows)), "")
    rows = [r for r in ((inp["ledger"] or {}).get("rows") or []) if team in (r["home"], r["away"])]
    hits = sum((r["p"] >= 0.5) == r["won"] if r["home"] == team else (r["p"] < 0.5) == (not r["won"]) for r in rows)
    stats = [(f"No. {rank['rank']}", "model ranking"), (sp._record(rank["wins"], rank["losses"]), "regular season")]
    if q.get("offense_epa") and q.get("defense_epa"):
        stats.append((f"{q['offense_epa']['rank']} / {q['defense_epa']['rank']}", "offense / defense rank"))
    if rows:
        stats.append((f"{hits} of {len(rows)}", "pregame picks right"))
    name = sp.SCHOOL_NAMES.get(team, team)
    body = ("<div class=\"brand\"><div>College Football <span>Analytics</span></div><small>2026 season</small></div><div class=\"bar\"></div>"
            f"<h1>{sp.esc(name)}</h1><p class=\"dek\">{sp.esc(conf)} \u00b7 opponent-adjusted, schedule included</p>"
            "<div class=\"stats\">" + "".join(f"<div class=\"stat\"><b>{sp.esc(v)}</b><i>{sp.esc(k)}</i></div>" for v, k in stats) + "</div>"
            f"<div class=\"foot\"><span>{sp.esc(_dates(report))}</span><b>{sp.esc(_address(base, team))}</b></div>")
    return _page(body, f"{name} football card")


def _address(base, team):
    return base.split("://", 1)[-1] + f"/schools/{sp.slug(team)}.html"


def upcoming_matchups(inp):
    """Upcoming published postseason games with a published forecast, between two ranked programs."""
    report = inp["report"] or {}
    ranked = {r["team"] for r in report.get("rankings", [])}
    out = []
    for g in (inp["postseason"] or {}).get("games", []):
        if g.get("completed") or not g.get("prediction") or g["home"] not in ranked or g["away"] not in ranked:
            continue
        out.append(g)
    return out


def matchup_name(game):
    return f"{sp.slug(game['away'])}-vs-{sp.slug(game['home'])}"


def matchup_card(game, inp, base=sp.BASE):
    report = inp["report"] or {}
    home, away, pr = game["home"], game["away"], game["prediction"]
    p_home = float(pr["home_win_probability"])
    margin = pr.get("home_margin")
    fav, fav_margin = (home, margin) if p_home >= 0.5 else (away, -margin if margin is not None else None)
    label = game.get("label") or "Postseason"
    label = label if "official school calendars" not in label else "Postseason game"
    rh, ra = _rank(home, report), _rank(away, report)
    title = f"{sp.SCHOOL_NAMES.get(away, away)} vs. {sp.SCHOOL_NAMES.get(home, home)}"
    body = ("<div class=\"brand\"><div>College Football <span>Analytics</span></div><small>Matchup</small></div><div class=\"bar\"></div>"
            f"<h1 class=\"m\">{sp.esc(title)}</h1><p class=\"dek\">{sp.esc(label)} \u00b7 {sp.esc(sp._date(game.get('start_date')))}</p>"
            f"<div class=\"prob\"><div style=\"width:{(1 - p_home) * 100:.1f}%\"></div><div style=\"width:{p_home * 100:.1f}%\"></div></div>"
            f"<div class=\"pl\"><span>{sp.esc(sp.SCHOOL_NAMES.get(away, away))} {sp._pct(1 - p_home)}</span>"
            f"<span>{sp.esc(sp.SCHOOL_NAMES.get(home, home))} {sp._pct(p_home)}</span></div>"
            "<div class=\"stats\">"
            + f"<div class=\"stat\"><b>{sp.esc(sp.SCHOOL_NAMES.get(fav, fav))}" + (f" by {abs(fav_margin):.1f}" if fav_margin is not None else "")
            + "</b><i>our forecast</i></div>"
            + (f"<div class=\"stat\"><b>No. {ra['rank']} \u00b7 No. {rh['rank']}</b><i>model ranking, "
               f"{sp.esc(sp.SCHOOL_NAMES.get(away, away))} \u00b7 {sp.esc(sp.SCHOOL_NAMES.get(home, home))}</i></div>" if ra and rh else "")
            + "</div>"
            f"<div class=\"foot\"><span>Forecast from ratings of {sp.esc(sp._short_date((inp['postseason'] or {}).get('ratings_from')))} \u00b7 "
            f"a probability, not a guarantee</span><b>{sp.esc(base.split('://', 1)[-1])}/schools.html</b></div>")
    return _page(body, title + " card")


def write_html(site, out, base=sp.BASE, schools=None):
    inp = sp.load_inputs(site)
    if not (inp["report"] or {}).get("rankings"):
        raise SystemExit("share cards: no season report rankings in the site; nothing written")
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    written = []
    for team in schools or sp.all_schools(inp):
        card = school_card(team, inp, base)
        if card:
            (out / f"{sp.slug(team)}.html").write_text(card)
            written.append(sp.slug(team))
    for game in upcoming_matchups(inp):
        (out / f"{matchup_name(game)}.html").write_text(matchup_card(game, inp, base))
        written.append(matchup_name(game))
    return {"cards": len(written)}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    h = sub.add_parser("html")
    h.add_argument("--site", type=Path, required=True)
    h.add_argument("--out", type=Path, required=True)
    h.add_argument("--base", default=sp.BASE)
    args = ap.parse_args(argv)
    print(json.dumps(write_html(args.site, args.out, args.base)))


if __name__ == "__main__":
    main()
