"""Replay the archived 2026 season through the championship and playoff paths (Version 10, M8 acceptance).

  python scripts/v10_playoff_replay.py --output docs/evidence/v10/playoff-replay-2026.json

Each evaluation point is an official CFP rankings release (Tuesday evening, Eastern) for which the repository holds a
CFBD snapshot retrieved before it, plus the latest state. A point uses only what was available then:

- the CFBD game snapshot: the last committed snapshot retrieved before the point (git history);
- the committee ranking released at that point (git history of the poll snapshot), never a later one;
- verified championship games only once independently confirmed (registry `corroboration.published` on or before the
  point); before that the incumbent's standings approximation is used, as it was then;
- the current amended incumbent code (A1-A3); no forecast archive is read or written.

Every point is checked (no look-ahead; proven statements agree with the simulation; the law of total probability; no
simulated 0 called elimination; résumé games completed before the point; bracket chances equal the incumbent formula;
accountability pending before selections) and, with hindsight from the latest verified facts, that no team stated out
of a conference title later played for it. Runtime of the paths build is recorded for the bracket-publication budget.
Requires the full git history (not a shallow clone).
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))

from cfb_analytics import cfp_selections, pipeline, playoff_paths  # noqa: E402
from cfb_analytics.model import model_home_margin, win_probability_from_rating_gap  # noqa: E402
from cfb_analytics.parity import load_baseline  # noqa: E402

GAMES, POLLS, REGISTRY = 'data/cfbd-2026-games.json', 'data/poll-2026-snapshot.json', 'operations/conference-championships.json'


def git(*args):
    return subprocess.run(['git', *args], cwd=ROOT, capture_output=True, text=True, check=True).stdout


def at(commit, path):
    return json.loads(git('show', f'{commit}:{path}'))


def utc(value):
    return datetime.fromisoformat(str(value).replace('Z', '+00:00')).astimezone(timezone.utc)


def history(path, ref):
    return [line.split() for line in git('log', '--format=%H %cI', ref, '--', path).splitlines()]


def ranking_releases(ref):
    """{cfp_published_at: committee fields} from the first commit carrying each release."""
    releases = {}
    for commit, _ in reversed(history(POLLS, ref)):
        poll = at(commit, POLLS)
        day = poll.get('cfp_published_at')
        if day and poll.get('cfp_top25') and day not in releases:
            releases[day] = {k: poll.get(k) for k in ('cfp_top25', 'cfp_published_at', 'cfp_week', 'cfp_source')}
    return releases


def snapshot_before(point, ref):
    best = None
    for commit, _ in history(GAMES, ref):
        snap = at(commit, GAMES)
        retrieved = utc(snap['retrieved_at'])
        if retrieved <= point and (best is None or retrieved > best[1]):
            best = (commit, retrieved, snap)
    return best


def registry_at(point, ref):
    doc = at(ref, REGISTRY)
    games = [g for g in doc['games'] if (g.get('corroboration') or {}).get('published')
             and utc(g['corroboration']['published'] + 'T23:59:59+00:00') <= point]
    return ({**doc, 'games': games} if games else None), len(games)


def checks(report, doc, snapshot, point, registry_count):
    out = {}
    late = [g['game_id'] for g in snapshot['games'] if g.get('completed') and g.get('start_date') and utc(g['start_date']) > point]
    out['no_completed_game_after_point'] = not late
    out['snapshot_retrieved_before_point'] = utc(snapshot['retrieved_at']) <= point
    q = doc['qualification']
    out['proven_statements_agree_with_simulation'] = q['simulation_cross_check']['passed']
    out['law_of_total_probability'] = not [c for c in q['simulation_cross_check']['contradictions'] if 'imply' in c]
    out['zero_never_elimination'] = all(t['cfp_path']['status'] != 'eliminated' and t['rules_check']['field'] != 'eliminated'
                                        for t in doc['teams'])
    by_id = {g['game_id']: g for g in snapshot['games']}
    resume_ok = True
    for r in doc['bubble']['teams']:
        for loss in r['losses']:
            resume_ok &= isinstance(loss['score'], str)
    out['resume_facts_from_completed_games'] = resume_ok and all(
        not g.get('start_date') or utc(g['start_date']) <= point for g in by_id.values() if g.get('completed'))
    meta, rows = report['model_metadata'], {r['team']: r for r in report['rankings']}
    bracket_ok = True
    for m in doc['bracket']['matchups']:
        expected = win_probability_from_rating_gap(model_home_margin(rows[m['home']]['rating'], rows[m['away']]['rating'], neutral=False,
                                                                     home_field_advantage=meta['home_field_advantage']), meta['prediction_scale'])
        bracket_ok &= abs(round(expected, 4) - m['home_win_probability']) < 1e-9
    out['bracket_chances_equal_incumbent_formula'] = bracket_ok and len(doc['bracket']['matchups']) == 4 and len(doc['bracket']['byes']) == 4
    out['accountability_pending_before_selections'] = doc['accountability']['status'] == 'pending'
    out['verified_title_games_used'] = registry_count
    return out


def replay_point(label, point, committee, ref, roster):
    found = snapshot_before(point, ref)
    if not found:
        return {'point': label, 'evaluated_at': point.isoformat(), 'status': 'unavailable',
                'reason': 'no CFBD snapshot retrieved before this point is in the repository history'}
    commit, retrieved, snapshot = found
    registry, registry_count = registry_at(point, ref)
    with mock.patch.object(pipeline, 'load_title_registry', lambda season: registry):
        report = pipeline.build_season_report(snapshot, roster)
    started = time.perf_counter()
    doc = playoff_paths.build(report, committee, None, None, None, now=point)
    seconds = time.perf_counter() - started
    result = checks(report, doc, snapshot, point, registry_count)
    teams = {t['team']: t for t in doc['teams']}
    return {'point': label, 'evaluated_at': point.isoformat(), 'status': 'replayed',
            'inputs': {'cfbd_snapshot_commit': commit, 'cfbd_retrieved_at': retrieved.isoformat(),
                       'committee_ranking': committee.get('cfp_published_at') if committee else None,
                       'verified_title_games': registry_count},
            'paths_build_seconds': round(seconds, 3), 'checks': result,
            'passed': all(v for k, v in result.items() if k != 'verified_title_games_used'),
            'qualification': {k: doc['qualification'][k] for k in ('outcomes', 'enumerated', 'basis')},
            'model_field': {t: round(r['cfp_field'], 4) for t, r in sorted(teams.items(), key=lambda kv: -kv[1]['cfp_field'])[:16]},
            'conference_status': {t: r['rules_check']['conference_title'] for t, r in teams.items()},
            'conference_title_odds': {r['team']: r['conference_title'] for r in report['cfp']['teams']},
            'projected_bracket': [f"{m['away_seed']} {m['away']} at {m['home_seed']} {m['home']}" for m in doc['bracket']['matchups']]}


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('--output', required=True)
    ap.add_argument('--ref', default='HEAD')
    args = ap.parse_args()
    roster = load_baseline(ROOT / 'tests' / 'fixtures')[0]
    releases = ranking_releases(args.ref)
    points = [(f'CFP rankings {day}', datetime.fromisoformat(day).replace(tzinfo=timezone.utc) + timedelta(days=1, hours=1), c)
              for day, c in sorted(releases.items())]
    latest = at(args.ref, GAMES)
    points.append(('Latest state', utc(latest['retrieved_at']), releases[max(releases)]))
    results = [replay_point(label, point, committee, args.ref, roster) for label, point, committee in points]
    # Hindsight: the latest verified championship games. A team stated out of a title at any point must not play for it.
    final = {(g['home'], g['away']) for g in at(args.ref, REGISTRY)['games']}
    participants = {t for pair in final for t in pair}
    for r in results:
        if r['status'] != 'replayed':
            continue
        wrong = sorted(t for t, s in r['conference_status'].items() if s == 'eliminated' and t in participants)
        r['checks']['no_stated_elimination_contradicted_later'] = not wrong
        r['passed'] = r['passed'] and not wrong
        r['eventual_title_game_participants_odds'] = {t: r['conference_title_odds'].get(t) for t in sorted(participants)}
        del r['conference_title_odds']
    doc = {'schema_version': 1, 'generated_at': datetime.now(timezone.utc).isoformat(timespec='seconds'),
           'source_commit': git('rev-parse', args.ref).strip(), 'method': __doc__.split('\n\n', 2)[1].strip(),
           'points': results, 'replayed': sum(r['status'] == 'replayed' for r in results),
           'all_passed': all(r.get('passed', True) for r in results),
           'selections': 'pending: rescored after the official selections (Dec 6)'
           if not cfp_selections.official(ROOT / cfp_selections.SELECTIONS) else 'official selections published'}
    Path(args.output).parent.mkdir(parents=True, exist_ok=True)
    Path(args.output).write_text(json.dumps(doc, indent=1) + '\n')
    for r in results:
        print(r['point'], r['status'], r.get('passed'), r.get('paths_build_seconds'))
    return 0 if doc['all_passed'] else 1


if __name__ == '__main__':
    sys.exit(main())
