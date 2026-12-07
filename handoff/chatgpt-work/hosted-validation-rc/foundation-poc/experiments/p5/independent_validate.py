"""Independent R5 count/correlation check, using stdlib statistics, not project loaders/statistics.

This checks the reported point estimates and eligible sample only. It is not fresh-data
confirmation and does not independently reproduce the bootstrap intervals.
"""
import argparse
from collections import defaultdict
import gzip
import json
from pathlib import Path
import statistics


def validate(upstream, result):
    samples = {name: [] for name in ('turnover margin', 'one-score win rate', 'point margin (benchmark)')}
    for season in (2016, 2017, 2018, 2019, 2021, 2022, 2023, 2024, 2025):
        path = Path(upstream) / f'research/v8/team-games/{season}.json.gz'
        rows = json.loads(gzip.decompress(path.read_bytes()))['rows']
        opponent_index = {(x['game_id'], x['team']): x for x in rows}
        groups = defaultdict(lambda: {0: [], 1: []})
        for row in rows:
            if row['season_type'] == 'regular' and row['team_fbs'] and row.get('off'):
                groups[row['team']][int(row['week'] > 7)].append(row)
        for team, halves in groups.items():
            summaries = []
            for half in (0, 1):
                turnovers, close, margins = [], [], []
                for row in halves[half]:
                    other = opponent_index.get((row['game_id'], row['opp']))
                    if other and other.get('off') and 'turnovers' in row['off'] and 'turnovers' in other['off']:
                        turnovers.append(other['off']['turnovers'] - row['off']['turnovers'])
                    margin = row['pf'] - row['pa']
                    margins.append(margin)
                    if 0 < abs(margin) <= 8:
                        close.append(int(margin > 0))
                # Use ordinary sum/count to preserve the original measurement definition;
                # correlation calculation is independent stdlib statistics.correlation.
                avg = lambda a: sum(a) / len(a) if a else None
                summaries.append((avg(turnovers), avg(close) if len(close) >= 2 else None, avg(margins)))
            for i, name in enumerate(samples):
                a, b = summaries[0][i], summaries[1][i]
                if a is not None and b is not None:
                    samples[name].append((a, b))
    checks = {}
    for name, pairs in samples.items():
        expected = result['persistence'][name]
        correlation = round(statistics.correlation([p[0] for p in pairs], [p[1] for p in pairs]), 5)
        checks[name] = {'n': len(pairs), 'correlation': correlation,
                        'count_equal': len(pairs) == expected['team_seasons'],
                        'rounded_point_estimate_equal': correlation == expected['first_to_second_half_correlation']}
    return {'method': 'separate raw-file grouping + statistics.correlation',
            'project_code_imported': False, 'fresh_data_confirmation': False,
            'bootstrap_intervals_independently_reproduced': False,
            'checks': checks,
            'passed': all(c['count_equal'] and c['rounded_point_estimate_equal'] for c in checks.values())}


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--upstream', type=Path, required=True)
    p.add_argument('--result', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    out = validate(a.upstream, json.loads(a.result.read_text()))
    a.output.write_text(json.dumps(out, indent=2) + '\n')
    print(json.dumps(out))
    raise SystemExit(0 if out['passed'] else 1)
