"""Do coordinators carry an identity between schools? Descriptive case series [D] on documented moves [V/P].

For each move: the coordinator's last season at the previous FBS school, the new school's season before arrival,
and the new school's first and (when played) second seasons. Style measures (run share, seconds per play, plays per game) are the closest box-data
proxies for philosophy; efficiency outcomes mostly reflect personnel and are shown only for context. Percentiles are
within season. "Pull" = share of the gap between the predecessor season and the coordinator's prior identity that the
new team closed (1 = became the coordinator's old team, 0 = unchanged, negative = moved away). Few cases; no inference.
Usage: coordinator_portability.py   (writes coordinator-portability.json)
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
EV = json.loads((HERE / 'identity-evolution.json').read_text())['teams']

# (coordinator, side, from_team, from_season, to_team, first_season, evidence)
MOVES = [
    ('Zach Kittley', 'off', 'Western Kentucky', 2021, 'Texas Tech', 2022, 'V: Texas Tech game notes and search reports; WKU 2021 OC [P]'),
    ('Mack Leftwich', 'off', 'Texas State', 2024, 'Texas Tech', 2025, 'V: Texas Tech game notes 2026 GM7 (Texas State 2023-24)'),
    ('Rob Ezell', 'off', 'South Alabama', 2024, 'Wake Forest', 2025, 'V: Wake Forest game notes 2025 (South Alabama OC 2024)'),
    ('Corey Hetherman', 'def', 'Minnesota', 2024, 'Miami', 2025, 'V: Miami game notes 2025 (Minnesota DC 2024, hired January 2025)'),
    ('Shiel Wood', 'def', 'Houston', 2024, 'Texas Tech', 2025, 'V: Texas Tech game notes 2026 GM7 (Houston 2024; role there [P])'),
]
STYLE = {'off': ['run_share', 'secs_per_play', 'pace'], 'def': ['sack_rate', 'run_share']}
OUTCOME = {'off': ['rush_sr', 'pass_sr', 'pass_expl', 'ppd'], 'def': ['rush_sr', 'pass_sr', 'pass_expl', 'ppd']}


def season(team, s):
    return next((r for r in EV.get(team, []) if r['season'] == s), None)


def main():
    out = []
    for coach, side, frm, fs, to, ts, ev in MOVES:
        prior, before = season(frm, fs), season(to, ts - 1)
        years = [season(to, ts), season(to, ts + 1)]
        rec = {'coordinator': coach, 'side': side, 'from': f'{frm} {fs}', 'to': to, 'first_season': ts, 'evidence': ev,
               'measures': {}}
        for m in STYLE[side] + OUTCOME[side]:
            row = {'coordinator_prior_pct': prior[side + '_pct'][m], 'new_team_before_pct': before[side + '_pct'][m]}
            for i, y in enumerate(years, 1):
                if y:
                    row[f'year{i}_pct'] = y[side + '_pct'][m]
                    gap = row['coordinator_prior_pct'] - row['new_team_before_pct']
                    row[f'year{i}_pull'] = round((y[side + '_pct'][m] - row['new_team_before_pct']) / gap, 2) if abs(gap) >= 15 else None
            rec['measures'][m] = row
        out.append(rec)
    doc = {'kind': 'coordinator_portability', 'evidence': 'D for identity; V/P for moves as labelled',
           'note': 'Percentile 0-100 within season; defensive percentiles rank the value allowed (low = fewer allowed). '
                   'Pull shown only when the predecessor and prior identities differ by at least 15 percentile points.',
           'moves': out}
    (HERE / 'coordinator-portability.json').write_text(json.dumps(doc, indent=1))
    for r in out:
        print('==', r['coordinator'], r['from'], '->', r['to'], r['first_season'])
        for m, v in r['measures'].items():
            print('  ', m, v)


if __name__ == '__main__':
    main()
