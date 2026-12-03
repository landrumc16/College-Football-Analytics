"""Synchronized three-model pregame retention (Version 10, owner instruction 2026-12-03).

  python -m cfb_analytics.forecast_sync retain     # run by refresh-data after the V9 first-retention step

The V9 archive keeps only each model's *first* forecast per game, so the three models are rarely retained from the same
data. This archive adds, at every eligible refresh, one synchronized set per scheduled game: the Official, Standard and
Momentum forecasts built from the same data snapshot. It is append-only (one JSON line per refresh, never rewritten),
records nothing after kickoff, and never reconstructs a forecast. Model comparisons that can support a decision use the
last synchronized set retained before each kickoff (model_accountability).
"""
from __future__ import annotations

import argparse
import json
import math
import os
from datetime import datetime, timezone
from pathlib import Path

from .forecast_ledger import ALIASES, aware_utc

ARCHIVE = Path('docs/evidence/v10/synchronized')
MODELS = ('official', 'standard', 'momentum')


def _probability(v):
    return not isinstance(v, bool) and isinstance(v, (int, float)) and math.isfinite(v) and 0 <= v <= 1


def sets(report, dual, snapshot, now):
    """Synchronized sets eligible at `now`: all three models present, valid and built from one data snapshot."""
    clock = aware_utc(now.isoformat() if isinstance(now, datetime) else now)
    source, dual_source = report.get('retrieved_at'), dual.get('data_retrieved_at')
    if clock is None or not source or aware_utc(source) != aware_utc(dual_source):
        return []
    created = [aware_utc(report.get('generated_at')), aware_utc(dual.get('generated_at'))]
    if None in created or not all(aware_utc(source) <= c <= clock for c in created):
        return []
    games = {str(g['game_id']): g for g in snapshot['games']}
    official = {str(p['game_id']): p for p in report.get('predictions', [])}
    out = []
    for d in dual.get('games', []):
        gid = str(d.get('game_id'))
        g, o = games.get(gid), official.get(gid)
        kickoff = aware_utc((g or {}).get('start_date'))
        if not g or not o or g.get('completed') or kickoff is None or not clock < kickoff:
            continue
        home, away = ALIASES.get(g['home'], g['home']), ALIASES.get(g['away'], g['away'])
        if (o.get('home'), o.get('away')) != (home, away) or (ALIASES.get(d.get('home'), d.get('home')), ALIASES.get(d.get('away'), d.get('away'))) != (home, away):
            continue
        models = {'official': {'home_win_probability': o.get('home_win_probability'), 'home_margin': o.get('home_margin'),
                               'model_version': (report.get('model_metadata') or {}).get('model_id')}}
        for m in ('standard', 'momentum'):
            p = d.get(m) or {}
            models[m] = {'home_win_probability': p.get('home_win_probability'), 'home_margin': p.get('home_margin'),
                         'model_version': 'released_dual_' + m}
        if not all(_probability(models[m]['home_win_probability']) and models[m]['model_version'] for m in MODELS):
            continue
        out.append({'schema_version': 1, 'season': report['season'], 'game_id': gid, 'home': home, 'away': away,
                    'kickoff_time': g['start_date'], 'source_retrieved_at': source,
                    'prediction_times': {'official': report.get('generated_at'), 'dual': dual.get('generated_at')},
                    'retained_at': clock.isoformat(), 'models': models})
    return out


def retain(archive, report, dual, snapshot, now):
    """Append each eligible set to <season>-<game>.jsonl unless that game already holds a set from this snapshot."""
    archive.mkdir(parents=True, exist_ok=True)
    added = 0
    for row in sets(report, dual, snapshot, now):
        path = archive / f"{row['season']}-{row['game_id']}.jsonl"
        existing = load_file(path)
        if any(e['source_retrieved_at'] == row['source_retrieved_at'] for e in existing):
            continue
        if existing and any((e['home'], e['away']) != (row['home'], row['away']) for e in existing):
            raise ValueError(f'Archive identity conflict for game {row["game_id"]}')
        with path.open('a') as handle:
            handle.write(json.dumps(row, sort_keys=True, allow_nan=False) + '\n')
            handle.flush()
            os.fsync(handle.fileno())
        added += 1
    return added


def load_file(path):
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()] if path.exists() else []


def load(archive=ARCHIVE):
    return {p.stem.split('-', 1)[1]: load_file(p) for p in sorted(archive.glob('*.jsonl'))} if archive.exists() else {}


def last_before_kickoff(rows, kickoff):
    """The most-informed synchronized set retained and built strictly before kickoff (None if there is none)."""
    k = aware_utc(kickoff)
    eligible = [r for r in rows if k and aware_utc(r['retained_at']) and aware_utc(r['retained_at']) < k
                and aware_utc(r['source_retrieved_at']) < k]
    return max(eligible, key=lambda r: aware_utc(r['source_retrieved_at'])) if eligible else None


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('command', choices=['retain'])
    ap.add_argument('--archive', type=Path, default=ARCHIVE)
    args = ap.parse_args(argv)
    report = json.loads(Path('data/season-2026-report.json').read_text())
    dual = json.loads(Path('web/public/dual-projections.json').read_text())
    snapshot = json.loads(Path('data/cfbd-2026-games.json').read_text())
    added = retain(args.archive, report, dual, snapshot, datetime.now(timezone.utc))
    print(f'synchronized forecasts: {added} new three-model sets retained')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
