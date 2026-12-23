"""Isolated research calculation (issue #230): how verified postseason finals would move one published forecast.

  PYTHONPATH=src python scripts/postseason_impact_research.py --game 401874298 \
      --finals docs/evidence/postseason-impact/verified-finals-2026-12-20T0030Z.json \
      --output docs/evidence/postseason-impact/ttu-miami-401874298.json

Research only. The incumbent's published forecast is frozen and is never replaced: postseason results are not fed into
the ratings (postseason.py). This script re-runs the unchanged rating function (ratings.calculate_ratings) on the
retained regular-season results plus the listed verified postseason finals, and reports the forecast both ways. It
first reproduces the published ratings exactly and refuses to report anything if it cannot. Promotion of an
outcome-updated rating would need separate owner approval.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))

from cfb_analytics.model import ModelSettings, model_home_margin, win_probability_from_rating_gap  # noqa: E402
from cfb_analytics.ratings import Game, Team, calculate_ratings  # noqa: E402
from cfb_analytics.report import load_baseline  # noqa: E402

ALIASES = {"Miami": "Miami (FL)", "App State": "Appalachian State", "Sam Houston": "Sam Houston State", "UL Monroe": "ULM"}


def build(game_id, finals, snapshot, report, postseason):
    settings = ModelSettings()
    roster, _ = load_baseline()
    teams = [Team(t["name"], t["conference"], t["prior"]) for t in roster]
    base = [Game(ALIASES.get(g['home'], g['home']), ALIASES.get(g['away'], g['away']), g['home_score'], g['away_score'], g['week'])
            for g in snapshot['games'] if g['completed']]
    target = next(g for g in postseason['games'] if g['game_id'] == game_id)
    kickoff = target['start_date']
    eligible = [f for f in finals if f['game_id'] != game_id]
    if any(f['completed_before'] > kickoff for f in eligible):
        raise SystemExit('Every final used must be complete before the forecast game kicks off')
    added = [Game(f['home'], f['away'], f['home_score'], f['away_score'], 17) for f in eligible]

    def ratings(games):
        r = calculate_ratings(teams, games, settings)
        return {n: r[n].adaptive_rating for n in r}

    def forecast(r):
        m = model_home_margin(r[target['home']], r[target['away']], neutral=target['neutral_site'],
                              home_field_advantage=settings.home_field_advantage)
        return m, win_probability_from_rating_gap(m, settings.win_probability_scale)

    frozen = ratings(base)
    published = {row['team']: row['rating'] for row in report['rankings']}
    drift = max(abs(frozen[n] - published[n]) for n in published)
    if drift > 1e-9:
        raise SystemExit(f'Could not reproduce the published ratings (max drift {drift}); nothing reported')
    m0, p0 = forecast(frozen)
    published_forecast = target.get('prediction') or {}
    if published_forecast and abs(round(m0, 2) - published_forecast['home_margin']) > 0.005:
        raise SystemExit('Could not reproduce the published forecast; nothing reported')
    updated = ratings(base + added)
    m1, p1 = forecast(updated)
    opponents = lambda t: {g.away if g.home == t else g.home for g in base if t in (g.home, g.away)}
    home, away = target['home'], target['away']
    played = {t for f in eligible for t in (f['home'], f['away'])}
    per_game = []
    for f, g in zip(eligible, added):
        m, _ = forecast(ratings(base + [g]))
        per_game.append({'game': f"{f['away']} {f['away_score']} at {f['home']} {f['home_score']}", 'label': f.get('label'),
                         'sources': f['sources'], 'forecast_margin_change_points': round(m - m0, 3),
                         'connection': ('opponent of ' + home if {f['home'], f['away']} & opponents(home) else
                                        'opponent of ' + away if {f['home'], f['away']} & opponents(away) else
                                        'indirect (through the rating network)')})
    movers = sorted(((n, updated[n] - frozen[n]) for n in frozen), key=lambda x: -abs(x[1]))[:12]
    accuracy = report.get('prediction_accuracy', {})
    side = home if m0 >= 0 else away
    return {
        'label': 'RESEARCH ONLY: outcome-updated calculation. The published forecast below is unchanged and authoritative.',
        'game': {'game_id': game_id, 'home': home, 'away': away, 'neutral_site': target['neutral_site'], 'kickoff': kickoff,
                 'label': target.get('label')},
        'published_forecast_frozen': {'favorite': side, 'margin_points': round(abs(m0), 2),
                                      'favorite_win_probability': round(p0 if m0 >= 0 else 1 - p0, 4),
                                      'home_margin': round(m0, 4), 'ratings': {home: round(frozen[home], 3), away: round(frozen[away], 3)}},
        'research_outcome_updated': {'favorite': home if m1 >= 0 else away, 'margin_points': round(abs(m1), 2),
                                     'favorite_win_probability': round(p1 if m1 >= 0 else 1 - p1, 4),
                                     'home_margin': round(m1, 4), 'ratings': {home: round(updated[home], 3), away: round(updated[away], 3)}},
        'change': {'home_margin_points': round(m1 - m0, 3),
                   'favorite_win_probability_points': round(100 * ((p1 if m1 >= 0 else 1 - p1) - (p0 if m0 >= 0 else 1 - p0)), 2),
                   'relative_to_margin_mae': round(abs(m1 - m0) / accuracy['margin_mae'], 3) if accuracy.get('margin_mae') else None},
        'verified_finals_used': len(added),
        'per_final_influence': per_game,
        'common_opponents': sorted(opponents(home) & opponents(away)),
        'direct_opponents_with_postseason_results': {home: sorted(opponents(home) & played), away: sorted(opponents(away) & played)},
        'largest_rating_changes': [{'team': n, 'change': round(d, 3)} for n, d in movers],
        'methodology': ('Unchanged incumbent: ratings.calculate_ratings with ModelSettings defaults on the retained CFBD '
                        'regular-season results (reproduced to within 1e-9 of the published ratings), plus the listed '
                        'verified postseason finals as ordinary completed games; forecast = home rating - away rating + '
                        '3.0 home edge (not neutral), win probability by the workbook logistic, scale 18. Each final is '
                        'also added alone to measure its own influence.'),
        'uncertainty': (f"Incumbent archived-forecast margin MAE {accuracy.get('margin_mae')} points over "
                        f"{accuracy.get('margin_games')} games and winner accuracy {accuracy.get('winner_accuracy')}; "
                        'the change here is a small fraction of ordinary game-to-game error. No interval is published for a '
                        'single re-fit, and the incumbent has no validated rule for weighting postseason games.'),
        'limitations': [
            'Postseason games are treated exactly like regular-season games (same home edge in the adjusted margin, '
            'including neutral sites, as the workbook does); whether bowls should count differently is not validated.',
            'Only final scores are used; no box scores, injuries, opt-outs or depth-chart information.',
            'Finals not yet played before kickoff are excluded; nothing is projected or assumed for them.',
            'Not a promoted model: the published forecast stays authoritative unless the owner approves otherwise.',
        ],
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--game', type=int, required=True)
    p.add_argument('--finals', type=Path, required=True)
    p.add_argument('--output', type=Path)
    a = p.parse_args()
    load = lambda rel: json.loads((ROOT / rel).read_text())
    out = build(a.game, json.loads(a.finals.read_text()), load('data/cfbd-2026-games.json'), load('data/season-2026-report.json'),
                load('web/public/postseason-2026.json'))
    text = json.dumps(out, indent=1) + '\n'
    if a.output:
        a.output.parent.mkdir(parents=True, exist_ok=True)
        a.output.write_text(text)
    print(text)


if __name__ == '__main__':
    main()
