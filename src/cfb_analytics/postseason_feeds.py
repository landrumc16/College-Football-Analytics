"""Bowl and other postseason assignments from official school and conference calendars (no CFBD call).

  python -m cfb_analytics.postseason_feeds            # run by refresh-polls.yml from Selection Sunday to January
  python -m cfb_analytics.postseason_feeds --dry-run --start 2026-12-04 --end 2026-12-13   # print, write nothing

When a school accepts a bowl invitation (or a CFP berth), it adds the game to its public football calendar, the same
ICS feed `official_feeds` already reads for results. This module reads those calendars (robots.txt-checked,
identified, one request per calendar) and records each postseason game listed inside the window.

Verification: a game is published only when at least two independent official publishers list the same two FBS
teams within 36 hours of each other, from two independent original entries: both schools' own calendars. A conference
calendar republishes its member's own entry (source_independence.py), so it stands in for that member but never adds
a second source. A single entry is kept as `pending` and is not published. Facts only: the teams, kickoff, venue and game name, each with the calendar URL.
`postseason.merge_announced` adds verified games the site does not list yet; CFBD reconciles them once it lists
the bowl (it then replaces the calendar row, matched by the two teams).
"""
from __future__ import annotations

import argparse
import json
import re
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from . import official_feeds as of

SEASON = 2026
DATA = Path(f'data/postseason-announced-{SEASON}.json')
REPORT = Path(f'data/season-{SEASON}-report.json')
DEFAULT_START, DEFAULT_END = date(SEASON, 12, 7), date(SEASON + 1, 1, 31)   # after the last conference championship
TOLERANCE = timedelta(hours=36)
TEAM_EVENT = re.compile(r'\bFootball\s+(vs\.?|at)\s+(.+)$', re.I)
LABEL_WORDS = re.compile(r'bowl|playoff|cfp|championship|classic|kickoff', re.I)


def _clean(text):
    return (text or '').replace('\\,', ',').replace('\\;', ';').replace('\\n', ' ').strip()


def _start(event):
    raw = event.get('DTSTART', '')
    parsed = of._ics_time(raw)
    if parsed is None and re.fullmatch(r'\d{8}', raw):
        parsed = datetime.strptime(raw, '%Y%m%d').replace(tzinfo=timezone.utc)
    return parsed


class Resolver:
    """Known FBS team for a calendar spelling: canonical names and the audited calendar aliases, longest match
    first, so "Miami (OH)" never resolves to Miami (FL) and short aliases never match inside other words."""

    def __init__(self, teams, feeds):
        names = {}
        for team in teams:
            names[team] = team
            for alias in feeds.get(team, {}).get('aliases', []):
                names.setdefault(alias, team)
        if 'Miami (FL)' in teams:
            names.setdefault('Miami', 'Miami (FL)')
        self.names = sorted(names.items(), key=lambda item: -len(item[0]))

    def __call__(self, text):
        for name, team in self.names:
            if re.search(r'(?<![A-Za-z0-9])' + re.escape(name) + r'(?![A-Za-z0-9])', text, re.I):
                return team
        return None


def _label(text):
    parts = [p.strip() for p in re.split(r'\s+[-–—|]\s+', text)[1:] if LABEL_WORDS.search(p)]
    return parts[0] if parts else ''


def team_claims(ics, team, resolve, start, end):
    """The school's own listing of each game in the window: opponent, kickoff, venue, game name, home or away."""
    claims = []
    for event in of.parse_ics(ics):
        kickoff = _start(event)
        if kickoff is None or not (start <= kickoff.date() <= end):
            continue
        summary = _clean(event.get('SUMMARY'))
        match = TEAM_EVENT.search(summary)
        if not match:
            continue
        opponent_text = re.split(r'\s+[-–—|]\s+', match.group(2))[0]
        opponent = resolve(opponent_text)
        if not opponent or opponent == team:
            continue
        claims.append({'teams': sorted([team, opponent]), 'kickoff': kickoff, 'venue': _clean(event.get('LOCATION')),
                       'label': _label(match.group(2)), 'away': team if match.group(1).lower() == 'at' else None,
                       'listed_by': team, 'entry': team})
    return claims


def conference_claims(ics, resolve, start, end):
    claims = []
    for event in of.parse_ics(ics):
        kickoff = _start(event)
        match = of.SUMMARY_GAME.match(_clean(event.get('SUMMARY')))
        if kickoff is None or not match or not (start <= kickoff.date() <= end):
            continue
        own, other = resolve(match.group(1)), resolve(re.split(r'\s+[-–—|]\s+', match.group(2))[0])
        if not own or not other or own == other:
            continue
        at = re.search(r'\s+at\s+', _clean(event.get('SUMMARY')), re.I)
        claims.append({'teams': sorted([own, other]), 'kickoff': kickoff, 'venue': _clean(event.get('LOCATION')),
                       'label': _label(match.group(2)), 'away': own if at else None, 'listed_by': None,
                       'entry': own})                          # the member's own entry, republished
    return claims


def combine(claims_by_publisher):
    """Group listings of the same pairing; two or more independent original entries verify it."""
    games = []
    for publisher, url, claims in claims_by_publisher:
        for claim in claims:
            game = next((g for g in games if g['teams'] == claim['teams']
                         and abs(g['kickoff'] - claim['kickoff']) <= TOLERANCE), None)
            if game is None:
                game = {'teams': claim['teams'], 'kickoff': claim['kickoff'], 'venue': '', 'label': '', 'away': None,
                        'sources': []}
                games.append(game)
            game['away'] = game['away'] or claim['away']        # any listing may say who is the visitor
            if any(s['publisher'] == publisher and s.get('entry') == claim.get('entry') for s in game['sources']):
                continue                                        # an entry counts once per publisher, however often listed
            game['sources'].append({'publisher': publisher, 'url': url, **({'entry': claim['entry']} if claim.get('entry') else {})})
            if claim['listed_by'] and claim['kickoff'] != game['kickoff'] and 'T' in claim['kickoff'].isoformat():
                game['kickoff'] = min(game['kickoff'], claim['kickoff'])   # a dated time beats a date-only listing
            game['venue'] = game['venue'] or claim['venue']
            game['label'] = game['label'] or claim['label']
    out = []
    for g in sorted(games, key=lambda g: (g['kickoff'], g['teams'])):
        away = g['away']
        home = next((t for t in g['teams'] if t != away), g['teams'][0]) if away else g['teams'][0]
        out.append({'home': home, 'away': away or g['teams'][1], 'neutral_site': away is None,
                    'start_date': g['kickoff'].isoformat().replace('+00:00', 'Z'), 'venue': g['venue'],
                    'label': g['label'], 'status': 'verified' if len({s.get('entry') or s['publisher'] for s in g['sources']}) >= 2 else 'pending',
                    'sources': g['sources']})
    return out


def collect(teams, *, feeds=None, conferences=None, members=None, fetch=None, start=DEFAULT_START, end=DEFAULT_END):
    """Read every FBS school calendar plus the conference calendars once; return (games, requests, errors)."""
    feeds = of.load_feeds() if feeds is None else feeds
    conferences = of.load_conferences() if conferences is None else conferences
    reader = of.OfficialFeedResearcher(feeds, conferences=conferences, members=members or {}, pause=0.3)
    fetch = fetch or reader._fetch
    resolve, teams = Resolver(teams, feeds), set(teams)
    found, errors = [], []
    for team in sorted(teams):
        feed = feeds.get(team, {})
        if not feed.get('site') or not feed.get('ics'):
            continue
        url = feed['site'].rstrip('/') + feed['ics']
        try:
            found.append((feed['site'], url, team_claims(fetch(url), team, resolve, start, end)))
        except Exception as error:                                   # one unreadable calendar never blocks the rest
            errors.append(f'{team}: {type(error).__name__}')
    for name, info in sorted(conferences.items()):
        if not info.get('site') or not info.get('ics'):
            continue
        url = info['site'].rstrip('/') + info['ics']
        try:
            found.append((info['site'], url, conference_claims(fetch(url), resolve, start, end)))
        except Exception as error:
            errors.append(f'{name}: {type(error).__name__}')
    return combine(found), reader.requests, errors


def known_teams(report):
    return [r['team'] for r in report.get('rankings', [])]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--dry-run', action='store_true')
    parser.add_argument('--start', type=date.fromisoformat, default=DEFAULT_START)
    parser.add_argument('--end', type=date.fromisoformat, default=DEFAULT_END)
    args = parser.parse_args(argv)
    now = datetime.now(timezone.utc)
    if not args.dry_run and not (args.start - timedelta(days=1) <= now.date() <= args.end):
        print('postseason calendars: outside the bowl window; skipped (no requests)')
        return 0
    report = json.loads(REPORT.read_text())
    games, requests, errors = collect(known_teams(report), start=args.start, end=args.end)
    doc = {'season': SEASON, 'retrieved_at': now.isoformat(), 'window': [args.start.isoformat(), args.end.isoformat()],
           'source': 'official school and conference football calendars (ICS)', 'requests': requests,
           'unreadable': errors, 'games': games}
    verified = [g for g in games if g['status'] == 'verified']
    print(f'postseason calendars: {len(games)} games listed, {len(verified)} verified by two official publishers, '
          f'{requests} requests, {len(errors)} unreadable')
    for g in games:
        print(f"  {g['status']:8} {g['start_date']} {g['away']} {'vs' if g['neutral_site'] else 'at'} {g['home']}"
              f" | {g['label'] or '-'} | {g['venue'] or '-'} | {len(g['sources'])} publishers")
    if args.dry_run:
        return 0
    previous = json.loads(DATA.read_text()) if DATA.exists() else {}
    if previous.get('games') and not games:                          # a failed read never erases known assignments
        print('::warning::no postseason games read from calendars; keeping the last good file')
        return 0
    if [g for g in previous.get('games', [])] != games:
        DATA.write_text(json.dumps(doc, indent=1) + '\n')
        from .postseason import write_public_with_official
        from .cfp_selections import official
        write_public_with_official(official())
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
