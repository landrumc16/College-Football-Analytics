"""Historical ranking acquisition (Version 10, M6 data preparation: V10-6.1 and V10-6.2).

  python -m cfb_analytics.ranking_history acquire     # after Selection Sunday, background budget only
  python -m cfb_analytics.ranking_history plan        # what would be fetched now, without fetching

Acquires CollegeFootballData's published weekly rankings (AP, Coaches and the CFP committee) for 2014-2025, one call
per season and season type, the planned reconciliation source for:

- V10-6.2, the CFP committee ranking archive 2014-2025 (scripts/build_ranking_history.py compares it with the public
  SportsDataverse poll files; a release is accepted only when both list the same 25 teams in the same order);
- V10-6.1, the residual gaps in the verified weekly poll archive (disputed team-weeks and single-source weeks).

Only factual rows are kept (poll, week, rank, team, CFBD team id) with the SHA-256 of the response; nothing is inferred.
Rules: nothing runs before ACQUISITION_OPENS, during an event window, or beyond the background share of the CFBD quota
(intelligence.allow); a season already acquired is never fetched again.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DERIVED = ROOT / 'research' / 'v10' / 'rankings'                 # factual rows per season and season type (committed)
ACQUISITION_OPENS = date(2026, 12, 7)                             # the day after Selection Sunday (2026-12-06)
SPECIALIST_ID = 'research.ranking_history'
SEASONS = range(2014, 2026)
# The committee published a ranking labelled as a postseason week in these seasons' public files (2014: a duplicate of
# the final release; 2020: the December 20 final ranking). Only these need the postseason call.
POSTSEASON_SEASONS = (2014, 2020)
ENDPOINT = '/rankings?year={season}&seasonType={kind}'
POLLS = {'ap top 25': 'ap', 'coaches poll': 'coaches', 'playoff committee rankings': 'cfp'}


def path_for(season, kind):
    return DERIVED / f'cfbd-rankings-{season}-{kind}.json'


def todo():
    items = [(s, 'regular') for s in SEASONS] + [(s, 'postseason') for s in POSTSEASON_SEASONS]
    return [item for item in sorted(items) if not path_for(*item).exists()]


def acquisition_plan(now, *, remaining, days_to_reset, event_window=False, spent_this_month=0, event_days=0):
    """(granted items, reason): none before ACQUISITION_OPENS; otherwise each call must pass intelligence.allow."""
    from . import intelligence
    if now.date() < ACQUISITION_OPENS:
        return [], f'historical acquisition opens {ACQUISITION_OPENS.isoformat()} (after Selection Sunday)'
    granted = []
    spec = intelligence.specialists()[SPECIALIST_ID]
    for item in todo():
        ok, reason = intelligence.allow(spec, cfbd_calls=len(granted) + 1, remaining=remaining, days_to_reset=days_to_reset,
                                        event_window=event_window, spent_this_month=spent_this_month, event_days=event_days)
        if not ok:
            return granted, reason
        granted.append(item)
    return granted, 'within budget' if granted else 'all seasons acquired'


def derive(season, kind, response, raw):
    """Factual rows only. A poll entry whose ranks are not a whole number sequence is kept as published (ties)."""
    weeks = []
    for entry in response or []:
        polls = {}
        for poll in entry.get('polls') or []:
            key = POLLS.get(str(poll.get('poll', '')).strip().lower())
            if not key:
                continue
            polls[key] = sorted(([r.get('rank'), r.get('school'), r.get('teamId', r.get('team_id'))]
                                 for r in poll.get('ranks') or [] if r.get('rank') is not None and r.get('school')),
                                key=lambda row: (row[0], str(row[1])))
        weeks.append({'season_type': entry.get('seasonType', kind), 'week': entry.get('week'), 'polls': polls})
    weeks.sort(key=lambda w: (str(w['season_type']), w['week'] if w['week'] is not None else -1))
    return {'season': season, 'season_type': kind, 'source': 'CollegeFootballData ' + ENDPOINT.format(season=season, kind=kind),
            'response_sha256': hashlib.sha256(raw).hexdigest(),
            'retrieved_at': datetime.now(timezone.utc).isoformat(timespec='seconds'),
            'columns': ['rank', 'team (CollegeFootballData name)', 'CollegeFootballData team id'], 'weeks': weeks}


def acquire(items, fetch_raw):
    """Fetch each granted (season, kind) and write its derived file. `fetch_raw(path)` returns the response bytes."""
    DERIVED.mkdir(parents=True, exist_ok=True)
    stored = []
    for season, kind in items:
        raw = fetch_raw(ENDPOINT.format(season=season, kind=kind))
        payload = derive(season, kind, json.loads(raw), raw)
        path_for(season, kind).write_text(json.dumps(payload, indent=1, ensure_ascii=False) + '\n')
        stored.append(f'{season}-{kind}')
    return stored


def acquired():
    """{(season, kind): derived payload} for everything acquired so far."""
    out = {}
    for path in sorted(DERIVED.glob('cfbd-rankings-*.json')):
        data = json.loads(path.read_text())
        out[(data['season'], data['season_type'])] = data
    return out


def _quota(key, now):
    import math
    import urllib.request
    req = urllib.request.Request('https://api.collegefootballdata.com/info', headers={'Authorization': f'Bearer {key}'})
    with urllib.request.urlopen(req, timeout=15) as resp:
        info = json.loads(resp.read())
    reset = datetime.fromisoformat(info['resetAt'].replace('Z', '+00:00'))
    return info.get('remainingCalls'), max(1, math.ceil((reset - now).total_seconds() / 86400)), reset


def main(argv=None):
    from . import intelligence
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('command', choices=['acquire', 'plan'])
    ap.add_argument('--remaining', type=int)
    ap.add_argument('--days-to-reset', type=int, default=0)
    ap.add_argument('--window', action='store_true')
    args = ap.parse_args(argv)
    import os
    import urllib.request
    now = datetime.now(timezone.utc)
    if args.command == 'plan' and args.remaining is None:
        print(json.dumps({'todo': [f'{s}-{k}' for s, k in todo()], 'opens': ACQUISITION_OPENS.isoformat()}))
        return 0
    if now.date() < ACQUISITION_OPENS:
        print(json.dumps({'granted': [], 'reason': f'historical acquisition opens {ACQUISITION_OPENS.isoformat()}'}))
        return 0
    key = os.environ.get('CFBD_API_KEY')
    if not key and args.remaining is None:
        print('CFBD_API_KEY not set; nothing acquired')
        return 0
    remaining, days, reset = args.remaining, args.days_to_reset, None
    if remaining is None:
        try:
            remaining, days, reset = _quota(key, now)
        except Exception as error:
            print(f'quota unknown ({str(error)[:80]}); nothing acquired')
            return 0
    from .personnel import remaining_event_days
    event_days = remaining_event_days(now, reset or now + timedelta(days=max(1, days)))
    if event_days is None:
        print('production calendar unavailable; nothing acquired')
        return 0
    granted, reason = acquisition_plan(now, remaining=remaining, days_to_reset=days, event_window=args.window,
                                       event_days=event_days)
    intelligence.record(SPECIALIST_ID, 'allowed' if granted else 'deferred',
                        {'cfbd_calls': len(granted), 'reason': reason, 'remaining': remaining, 'event_days': event_days})
    print(json.dumps({'granted': [f'{s}-{k}' for s, k in granted], 'reason': reason}))
    if not granted or args.command == 'plan':
        return 0

    def fetch_raw(path):
        req = urllib.request.Request('https://api.collegefootballdata.com' + path, headers={'Authorization': f'Bearer {key}'})
        with urllib.request.urlopen(req, timeout=60) as resp:
            return resp.read()
    print(json.dumps({'stored': acquire(granted, fetch_raw)}))
    return 0


if __name__ == '__main__':
    sys.exit(main())
