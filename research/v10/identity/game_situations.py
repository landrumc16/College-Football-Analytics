"""Preference, game state and opponent: what teams choose to do versus what games push them to do (descriptive).

Game-level only: the retained boxes have no play-by-play, so scoring margin is the FINAL margin of each game, not the
margin when each play was called, and possession and time remaining are not observable [U]. Final margin is partly a
result of the play mix itself (teams that lead late run more), so the splits below describe association, not cause.

Per FBS-vs-FBS game (2016-2026, plays available):
  run share = designed rushes / (rushes + dropbacks)
  state     = close (final margin within 8), led (won by 9+), trailed (lost by 9+)
  opponent  = the opponent's season rushing-success-allowed percentile (identity-evolution.json): strong run defense
              in the best third, weak in the worst third. Season-end values: description, not pregame knowledge.

League effects are deviations from each team-season's own mean, so they isolate the situation from the team.
A team's "preference" is its close-game run share, ranked against every FBS team-season's close-game run share.

Output: research/v10/identity/game-situations.json
"""
import gzip
import json
import statistics as st
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
FOCUS = {'Texas Tech': range(2019, 2027), 'Tennessee': range(2019, 2027), 'Iowa': range(2019, 2027)}


def state(margin):
    return 'close' if abs(margin) <= 8 else 'led' if margin > 0 else 'trailed'


def main():
    evo = json.load(open(HERE / 'identity-evolution.json'))['teams']
    run_def = {(t, r['season']): (r.get('def_pct') or {}).get('rush_sr') for t, rows in evo.items() for r in rows}
    games = []
    for season in range(2016, 2027):
        for g in json.load(gzip.open(ROOT / f'research/v8/team-games/{season}.json.gz'))['rows']:
            o = g.get('off') or {}
            n = (o.get('rush') or 0) + (o.get('db') or 0)
            if not (g.get('team_fbs') and g.get('opp_fbs') and g.get('has_plays')) or n < 30:
                continue
            d = run_def.get((g['opp'], season))
            games.append({'team': g['team'], 'season': season, 'run': o['rush'] / n, 'margin': g['pf'] - g['pa'],
                          'opp_run_def': None if d is None else 'strong' if d <= 33 else 'weak' if d >= 67 else 'middle'})
    by_ts = {}
    for g in games:
        by_ts.setdefault((g['team'], g['season']), []).append(g)
    league = {'state': {}, 'opponent_run_defense': {}}
    for rows in by_ts.values():
        mean = st.mean(r['run'] for r in rows)
        for r in rows:
            league['state'].setdefault(state(r['margin']), []).append(100 * (r['run'] - mean))
            if r['opp_run_def']:
                league['opponent_run_defense'].setdefault(r['opp_run_def'], []).append(100 * (r['run'] - mean))
    league = {k: {b: {'n': len(v), 'pp_vs_own_mean': round(st.mean(v), 1)} for b, v in sorted(d.items())}
              for k, d in league.items()}
    close_shares = sorted(st.mean(r['run'] for r in rows if state(r['margin']) == 'close')
                          for rows in by_ts.values() if sum(state(r['margin']) == 'close' for r in rows) >= 3)

    def pct(x):
        return round(100 * sum(v < x for v in close_shares) / len(close_shares))

    focus = {}
    for team, seasons in FOCUS.items():
        for season in seasons:
            rows = by_ts.get((team, season))
            if not rows:
                continue
            cell = lambda sel: (lambda v: {'n': len(v), 'run_share': round(100 * st.mean(v), 1) if v else None})(
                [r['run'] for r in rows if sel(r)])
            close = cell(lambda r: state(r['margin']) == 'close')
            focus.setdefault(team, {})[season] = {
                'all': cell(lambda r: True), 'close': close, 'led': cell(lambda r: state(r['margin']) == 'led'),
                'trailed': cell(lambda r: state(r['margin']) == 'trailed'),
                'vs_strong_run_defense': cell(lambda r: r['opp_run_def'] == 'strong'),
                'vs_weak_run_defense': cell(lambda r: r['opp_run_def'] == 'weak'),
                'close_game_preference_pct': pct(close['run_share'] / 100) if close['n'] >= 3 else None}
    doc = {'kind': 'game_situation_identity', 'status': 'exploratory description; game-level final margins only',
           'evidence': 'D: team-game boxes 2016-2026 (FBS vs FBS, play data available)',
           'games': len(games), 'team_seasons_with_3plus_close_games': len(close_shares),
           'league_effects': league, 'focus': focus,
           'not_observable': ['margin, down, distance and time remaining when each play was called (no play-by-play held)',
                              'personnel availability by game (injury reports not acquired)', 'possession-level context']}
    (HERE / 'game-situations.json').write_text(json.dumps(doc, indent=1) + '\n')
    return doc


if __name__ == '__main__':
    d = main()
    print(d['games'], d['team_seasons_with_3plus_close_games'], json.dumps(d['league_effects']))
    for team, seasons in d['focus'].items():
        for season, v in seasons.items():
            print(team, season, 'all', v['all']['run_share'], '| close', v['close']['run_share'], f"(n{v['close']['n']}, pref pct {v['close_game_preference_pct']})",
                  '| led', v['led']['run_share'], '| trailed', v['trailed']['run_share'], '| vs strong runD', v['vs_strong_run_defense']['run_share'],
                  '| vs weak runD', v['vs_weak_run_defense']['run_share'])
