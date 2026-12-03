"""Personnel and coaching intelligence (Version 10, M7). Descriptive context only; nothing here enters predictions.

  python -m cfb_analytics.personnel publish          # web/public/v10-personnel.json (coverage + 2026 team context)
  python -m cfb_analytics.personnel acquire --remaining R --days-to-reset D   # after Selection Sunday, within budget

Retained now (V6 foundation, CollegeFootballData coach-seasons and SportsDataverse rosters): head-coach continuity by
season (dominant season attribution, not hire dates) and observed roster retention (membership, not playing production).
Not retained and therefore unknown: verified starting quarterbacks, returning production, transfers and availability.

Rules (owner, 2026-12-03):
- Passing attempts alone never establish a starting quarterback; a QB change is "confirmed" only from an official team
  announcement or official depth chart/game notes, and is otherwise unknown.
- Unknown stays unknown: ambiguous coach attribution and missing domains are reported as unknown, never imputed.
- No personnel adjustment enters any model without a study (R14) and explicit owner approval.
- Historical acquisition begins only after Selection Sunday and only within the background budget (intelligence.allow).
"""
from __future__ import annotations

import argparse
import gzip
import json
import sys
from datetime import date, datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FOUNDATION = ROOT / 'research' / 'v6' / 'foundation.json.gz'
ACQUIRED = ROOT / 'research' / 'v10' / 'personnel'
PUBLIC = ROOT / 'web' / 'public' / 'v10-personnel.json'
ACQUISITION_OPENS = date(2026, 12, 7)              # the day after Selection Sunday (2026-12-06)
SPECIALIST_ID = 'research.personnel_acquisition'                # operations/specialists.json (priority, budget)
# Permitted acquisition (CollegeFootballData API under the existing key; one call per season and endpoint).
ENDPOINTS = {'coaches': '/coaches?year={season}', 'returning': '/player/returning?year={season}',
             'portal': '/player/portal?year={season}'}
ACQUISITION_SEASONS = {'coaches': range(2016, 2027), 'returning': range(2016, 2027), 'portal': range(2021, 2027)}
UNAVAILABLE = {
    'starting_quarterback': 'No verified source retained. Passing attempts alone do not establish a starter; only official '
                            'team announcements or official depth charts/game notes will be accepted.',
    'availability': 'No official availability reports are retained; injuries and suspensions stay unknown.',
}


def _foundation():
    return json.loads(gzip.decompress(FOUNDATION.read_bytes()))


def _acquired(kind):
    return sorted(ACQUIRED.glob(f'{kind}-*.json.gz'))


def coach_status(row):
    """'continuing', 'new' or 'unknown' head coach for a team-season (dominant attribution)."""
    c = row.get('coaching') or {}
    if not c.get('unambiguous_dominant_coach') or c.get('same_dominant_coach_as_prior_season') is None:
        return 'unknown'
    return 'continuing' if c['same_dominant_coach_as_prior_season'] else 'new'


def coverage():
    f = _foundation()
    by = {}
    for r in f['team_seasons']:
        s = by.setdefault(r['season'], {'season': r['season'], 'programs': 0, 'head_coach_known': 0, 'new_head_coach': 0,
                                        'roster_retention_known': 0})
        s['programs'] += 1
        status = coach_status(r)
        s['head_coach_known'] += status != 'unknown'
        s['new_head_coach'] += status == 'new'
        s['roster_retention_known'] += (r.get('roster') or {}).get('retained_share_of_prior_roster') is not None
    seasons = [by[k] for k in sorted(by)]
    return {'head_coach_seasons': sum(s['head_coach_known'] for s in seasons), 'by_season': seasons,
            'domains': {
                'head_coach_continuity': {'status': 'retained', 'source': 'CollegeFootballData coach-seasons (V6 foundation)',
                                          'scope': 'dominant season attribution; not hire dates, interim splits or coordinators'},
                'roster_retention': {'status': 'retained', 'source': 'SportsDataverse rosters (V6 foundation)',
                                     'scope': 'observed roster membership; not snaps or returning production'},
                'returning_production': {'status': 'acquired' if _acquired('returning') else 'planned after Selection Sunday',
                                         'source': 'CollegeFootballData /player/returning'},
                'transfers': {'status': 'acquired' if _acquired('portal') else 'planned after Selection Sunday',
                              'source': 'CollegeFootballData /player/portal (2021+)'},
                'coaching_changes_detail': {'status': 'acquired' if _acquired('coaches') else 'planned after Selection Sunday',
                                            'source': 'CollegeFootballData /coaches'},
                'starting_quarterback': {'status': 'unknown', 'note': UNAVAILABLE['starting_quarterback']},
                'availability': {'status': 'unknown', 'note': UNAVAILABLE['availability']}},
            'historical_pregame_eligible': False,
            'limitations': f['limitations']}


def team_context(season=2026):
    """Per-team descriptive personnel context for the app; unknown values stay None."""
    out = {}
    for r in _foundation()['team_seasons']:
        if r['season'] != season:
            continue
        roster = r.get('roster') or {}
        out[r['team']] = {'head_coach': coach_status(r),
                          'roster_retention': roster.get('retained_share_of_prior_roster'),
                          'starting_quarterback': None, 'availability': None}
    return out


def coach_change_study(reg):
    """R14: change in win rate for first-season head coaches versus continuing coaches, beyond regression to the mean
    (fit on training seasons, tested on the reused holdout). Retrospective: season labels are not publication times."""
    from .lab import data as D, stats as S
    status = {(r['season'], r['team']): coach_status(r) for r in _foundation()['team_seasons']}
    retention = {(r['season'], r['team']): (r.get('roster') or {}).get('retained_share_of_prior_roster')
                 for r in _foundation()['team_seasons']}
    recs = D.records()
    pairs, unknown = [], 0
    for season in range(2017, 2026):
        if season in D.ATYPICAL or season - 1 in D.ATYPICAL:
            continue
        for team, t in recs.get(season, {}).items():
            prev = recs.get(season - 1, {}).get(team)
            if not prev:
                continue
            st = status.get((season, team), 'unknown')
            if st == 'unknown':
                unknown += 1
                continue
            g0 = prev['wins'] + prev['losses'] + prev.get('ties', 0)
            g1 = t['wins'] + t['losses'] + t.get('ties', 0)
            if not g0 or not g1:
                continue
            w0, w1 = prev['wins'] / g0, t['wins'] / g1
            pairs.append({'season': season, 'team': team, 'w0': w0, 'change': w1 - w0, 'new': 1.0 if st == 'new' else 0.0,
                          'retention': retention.get((season, team))})
    train = [p for p in pairs if p['season'] in D.TRAIN_SEASONS]
    test = [p for p in pairs if p['season'] in D.HOLDOUT_SEASONS]
    b0 = S.ols([[p['w0']] for p in train], [p['change'] for p in train])
    b1 = S.ols([[p['w0'], p['new']] for p in train], [p['change'] for p in train])
    resid = [(p, p['change'] - S.predict(b0, [p['w0']])) for p in pairs]
    new = [r for p, r in resid if p['new']]
    cont = [r for p, r in resid if not p['new']]
    e0 = [(p['change'] - S.predict(b0, [p['w0']])) ** 2 for p in test]
    e1 = [(p['change'] - S.predict(b1, [p['w0'], p['new']])) ** 2 for p in test]
    d = S.paired_difference(e1, e0, clusters=[p['season'] for p in test])
    effect = S.mean(new) - S.mean(cont)
    effect_ci = _diff_ci([(p['season'], p['new'], r) for p, r in resid], S)
    practical = reg.get('practical', {}).get('win_rate', 0.03)
    supported = effect_ci[0] > 0 or effect_ci[1] < 0
    return {'pairs': len(pairs), 'unknown_coach_status_excluded': unknown, 'new_coach_team_seasons': len(new),
            'coefficient_new_coach': b1[2], 'new_minus_continuing_residual': effect, 'ci95': effect_ci, 'holdout': d,
            'by_prior_win_rate': _by_prior(resid, S),
            'conclusion': 'supported' if supported and abs(effect) >= practical else 'not supported',
            'finding': (f"After accounting for regression to the mean, first-season head coaches changed win rate by "
                        f"{effect:+.3f} relative to continuing coaches (95% interval {effect_ci[0]:+.3f} to {effect_ci[1]:+.3f}; "
                        f"{len(new)} new-coach team-seasons, {unknown} with unknown attribution excluded). "
                        + ('A detectable difference.' if supported else 'No detectable difference beyond regression.')
                        + ' Quarterback changes are not studied: no verified starter source is retained.'),
            'alternatives': ['New coaches are hired after bad seasons, so regression and the coaching change are entangled; '
                             'the baseline removes regression on prior win rate only.',
                             'Mid-season and interim changes are attributed to the dominant coach, so a season in which a '
                             'coach was replaced can itself be labelled a new-coach season (reverse causation).'],
            'next_research': ['Add returning production and transfers once acquired after Selection Sunday.',
                              'Study verified starting-quarterback changes once an official source is retained.']}


def _diff_ci(rows, S):
    import random
    from collections import defaultdict
    by = defaultdict(list)
    for s, flag, r in rows:
        by[s].append((flag, r))
    seasons = sorted(by)
    rng = random.Random(S.SEED)
    draws = []
    for _ in range(S.RESAMPLES):
        a, b = [], []
        for _ in seasons:
            for flag, r in by[seasons[rng.randrange(len(seasons))]]:
                (a if flag else b).append(r)
        if a and b:
            draws.append(S.mean(a) - S.mean(b))
    draws.sort()
    return [draws[int(.025 * len(draws))], draws[int(.975 * len(draws)) - 1]]


def _by_prior(resid, S):
    out = []
    for lo, hi, label in ((0, .34, 'prior win rate under 34%'), (.34, .67, '34-66%'), (.67, 1.01, '67%+')):
        group = [(p, r) for p, r in resid if lo <= p['w0'] < hi]
        new = [r for p, r in group if p['new']]
        cont = [r for p, r in group if not p['new']]
        out.append({'group': label, 'new_coach': len(new), 'continuing': len(cont),
                    'new_mean_residual': S.mean(new) if new else None, 'continuing_mean_residual': S.mean(cont) if cont else None})
    return out


def publish():
    cov = coverage()
    payload = {'schema': 'v10-personnel/1', 'season': 2026, 'coverage': cov, 'teams': team_context(2026),
               'policy': 'Descriptive context. Personnel never adjusts predictions without a study and owner approval. '
                         'Unknown values are shown as unknown.'}
    PUBLIC.write_text(json.dumps(payload, indent=1, ensure_ascii=False) + '\n')
    return payload


def acquisition_plan(now, *, remaining, days_to_reset, event_window=False, spent_this_month=0):
    """Which calls may run now: none before ACQUISITION_OPENS, none in an event window, and only within the background
    share of the unprotected CFBD headroom (intelligence.allow)."""
    from . import intelligence
    if now.date() < ACQUISITION_OPENS:
        return [], f'historical acquisition opens {ACQUISITION_OPENS.isoformat()} (after Selection Sunday)'
    todo = [(k, s) for k, seasons in ACQUISITION_SEASONS.items() for s in seasons
            if not (ACQUIRED / f'{k}-{s}.json.gz').exists()]
    granted = []
    for item in todo:
        ok, reason = intelligence.allow(intelligence.specialists()[SPECIALIST_ID], cfbd_calls=len(granted) + 1, remaining=remaining,
                                        days_to_reset=days_to_reset, event_window=event_window,
                                        spent_this_month=spent_this_month)
        if not ok:
            return granted, reason
        granted.append(item)
    return granted, 'within budget'


def acquire(items, fetch):
    """Fetch and store each granted (kind, season). `fetch(path)` returns parsed JSON (the caller supplies the
    authenticated CFBD client); identities are kept as published by the source."""
    ACQUIRED.mkdir(parents=True, exist_ok=True)
    stored = []
    for kind, season in items:
        rows = fetch(ENDPOINTS[kind].format(season=season))
        payload = {'kind': kind, 'season': season, 'source': 'CollegeFootballData ' + ENDPOINTS[kind].split('?')[0],
                   'retrieved_at': datetime.now(timezone.utc).isoformat(timespec='seconds'), 'rows': rows}
        (ACQUIRED / f'{kind}-{season}.json.gz').write_bytes(gzip.compress(json.dumps(payload).encode(), mtime=0))
        stored.append(f'{kind}-{season}')
    return stored


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('command', choices=['publish', 'coverage', 'acquire'])
    ap.add_argument('--remaining', type=int)
    ap.add_argument('--days-to-reset', type=int, default=0)
    ap.add_argument('--window', action='store_true')
    args = ap.parse_args(argv)
    if args.command == 'publish':
        publish()
        return 0
    if args.command == 'coverage':
        print(json.dumps(coverage(), indent=1))
        return 0
    import math
    import os
    import urllib.request
    now = datetime.now(timezone.utc)
    if now.date() < ACQUISITION_OPENS:
        print(json.dumps({'granted': [], 'reason': f'historical acquisition opens {ACQUISITION_OPENS.isoformat()}'}))
        return 0
    key = os.environ.get('CFBD_API_KEY')
    if not key:
        print('CFBD_API_KEY not set; nothing acquired')
        return 0
    remaining, days = args.remaining, args.days_to_reset
    if remaining is None:                            # /info reports the shared monthly quota
        try:
            req = urllib.request.Request('https://api.collegefootballdata.com/info', headers={'Authorization': f'Bearer {key}'})
            with urllib.request.urlopen(req, timeout=15) as resp:
                info = json.loads(resp.read())
            remaining = info.get('remainingCalls')
            reset = datetime.fromisoformat(info['resetAt'].replace('Z', '+00:00'))
            days = max(1, math.ceil((reset - now).total_seconds() / 86400))
        except Exception as error:
            print(f'quota unknown ({str(error)[:80]}); nothing acquired')
            return 0
    granted, reason = acquisition_plan(now, remaining=remaining, days_to_reset=days, event_window=args.window)
    print(json.dumps({'granted': granted, 'reason': reason}))
    if not granted:
        return 0

    def fetch(path):
        req = urllib.request.Request('https://api.collegefootballdata.com' + path, headers={'Authorization': f'Bearer {key}'})
        with urllib.request.urlopen(req, timeout=60) as resp:
            return json.loads(resp.read())
    print(json.dumps({'stored': acquire(granted, fetch)}))
    return 0


if __name__ == '__main__':
    sys.exit(main())
