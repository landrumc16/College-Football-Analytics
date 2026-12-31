"""Free, deterministic results acquisition from official athletics feeds (issue #74).

Schools publish football schedules as public ICS calendar subscriptions (most FBS sites run on the same platform)
and post recaps to public RSS feeds. After a game the calendar event's description carries the result line, for
example ``W 24-21`` or ``L 21-40 (OT)``, from that school's perspective. This module reads only those publicly
offered feeds, honours robots.txt, identifies itself, and makes at most a few small requests per due game. It needs
no API key and no language model, and runs inside the existing GitHub Actions watcher at no additional cost.

Each school's site is an independent official publisher, so matching results from both schools confirm a game; one
official final is the official tier of ``ai_research.verify``. Output claims feed the same verification, inbox and
PR #79 lifecycle as the optional AI research adapter. CFBD remains the authoritative reconciliation source.
"""
from __future__ import annotations

import json
import re
import time
import urllib.robotparser
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.request import Request, urlopen

from . import ai_research as ar

USER_AGENT = 'cfb-analytics-results/1.0 (+https://github.com/landrumc16/College-Football-Analytics)'
FEEDS_PATH = Path(__file__).resolve().parents[2] / 'operations' / 'official-feeds.json'
RESULT_LINE = re.compile(r'(?:^|\\n|\n)\s*\[?([WLT])\]?\s*,?\s*(\d{1,3})\s*-\s*(\d{1,3})\s*(\((?:\d)?OT\))?', re.I)


def load_feeds(path=FEEDS_PATH):
    try:
        return json.loads(Path(path).read_text()).get('teams', {})
    except (OSError, ValueError):
        return {}


def load_conferences(path=FEEDS_PATH):
    """Conference composite football calendars (official conference offices; members' games from both sides)."""
    try:
        return json.loads(Path(path).read_text()).get('conferences', {})
    except (OSError, ValueError):
        return {}


def _unfold(ics):
    """RFC 5545 line unfolding."""
    return re.sub(r'\r?\n[ \t]', '', ics)


def parse_ics(ics):
    events, current = [], None
    for line in _unfold(ics).splitlines():
        if line == 'BEGIN:VEVENT':
            current = {}
        elif line == 'END:VEVENT' and current is not None:
            events.append(current); current = None
        elif current is not None and ':' in line:
            key, value = line.split(':', 1)
            current[key.split(';', 1)[0]] = value
    return events


def _ics_time(value):
    try:
        return datetime.strptime(value.rstrip('Z'), '%Y%m%dT%H%M%S').replace(tzinfo=timezone.utc)
    except (ValueError, AttributeError):
        return None


def names_opponent(text, names):
    """Whole-word, case-insensitive match, so short aliases ("Cal", "ECU") never match inside other words."""
    return any(re.search(r'(?<![A-Za-z0-9])' + re.escape(n) + r'(?![A-Za-z0-9])', text, re.I) for n in names if n)


def result_from_ics(ics, game, team, opponent_names, *, tolerance=timedelta(hours=36)):
    """The school's own result line for this game, oriented to the scheduled home/away teams, or None."""
    kickoff = ar._parse(game.get('start_date') or '')
    if kickoff is None:
        return None
    for event in parse_ics(ics):
        start = _ics_time(event.get('DTSTART', ''))
        text = (event.get('SUMMARY', '') + ' ' + event.get('DESCRIPTION', '')).replace('\\,', ',')
        if not start or abs(start - kickoff) > tolerance or not names_opponent(text, opponent_names):
            continue
        match = RESULT_LINE.search(event.get('DESCRIPTION', '').replace('\\,', ','))
        if not match:
            return {'status': 'no_result_yet'}
        outcome, a, b, overtime = match.group(1).upper(), int(match.group(2)), int(match.group(3)), bool(match.group(4))
        own, other = (max(a, b), min(a, b)) if outcome == 'W' else (min(a, b), max(a, b)) if outcome == 'L' else (a, b)
        home = team == game['home']
        return {'status': 'final', 'home_score': own if home else other, 'away_score': other if home else own,
                'overtime': overtime, 'game_date': (kickoff - timedelta(hours=6)).date().isoformat()}
    return None


SUMMARY_GAME = re.compile(r'^(?:\[[WLT]\]\s*)?Football\s+(.+?)\s+(?:vs\.?|at)\s+(.+?)\s*$', re.I)


def conference_result(ics, game, home_names, away_names, *, tolerance=timedelta(hours=36)):
    """A conference calendar lists each member's view ("[W] Football Arizona vs TCU" / "W 29-28"); orient it to the
    scheduled home/away teams. Returns the same shape as result_from_ics, or None."""
    kickoff = ar._parse(game.get('start_date') or '')
    if kickoff is None:
        return None
    for event in parse_ics(ics):
        start = _ics_time(event.get('DTSTART', ''))
        match = SUMMARY_GAME.match(event.get('SUMMARY', '').replace('\\,', ',').strip())
        if not start or abs(start - kickoff) > tolerance or not match:
            continue
        own, other = match.group(1), match.group(2)
        if names_opponent(own, home_names) and names_opponent(other, away_names):
            team = game['home']
        elif names_opponent(own, away_names) and names_opponent(other, home_names):
            team = game['away']
        else:
            continue
        line = RESULT_LINE.search(event.get('DESCRIPTION', '').replace('\\,', ','))
        if not line:
            return {'status': 'no_result_yet'}
        outcome, a, b, overtime = line.group(1).upper(), int(line.group(2)), int(line.group(3)), bool(line.group(4))
        mine, theirs = (max(a, b), min(a, b)) if outcome == 'W' else (min(a, b), max(a, b)) if outcome == 'L' else (a, b)
        home = team == game['home']
        return {'status': 'final', 'home_score': mine if home else theirs, 'away_score': theirs if home else mine,
                'overtime': overtime, 'game_date': (kickoff - timedelta(hours=6)).date().isoformat(), 'member': team}
    return None


class OfficialFeedResearcher:
    """Drop-in ``researcher`` for ai_research.research_round / ResearchStep: free, deterministic, no LLM."""

    def __init__(self, feeds=None, *, fetch=None, pause=0.5, conferences=None, members=None):
        """``members`` maps conference -> member teams (from the season report); conference calendars are consulted
        for games involving a member, fetched at most once per research call."""
        self.feeds = load_feeds() if feeds is None else feeds
        self.conferences = load_conferences() if conferences is None else conferences
        self.members = {c: set(t) for c, t in (members or {}).items()}
        self.fetch = fetch or self._fetch
        self.pause, self.requests, self._robots, self._last = pause, 0, {}, {}
        self._round, self._cache = None, {}

    def _allowed(self, url):
        site = '/'.join(url.split('/')[:3])
        if site not in self._robots:
            parser = urllib.robotparser.RobotFileParser(site + '/robots.txt')
            try:
                parser.read()
            except Exception:
                parser = None
            self._robots[site] = parser
        parser = self._robots[site]
        return parser is None or parser.can_fetch(USER_AGENT, url)

    def crawl_delay(self, url):
        """The host's robots.txt Crawl-delay in seconds (Sidearm sites ask for 5), or 0."""
        parser = self._robots.get('/'.join(url.split('/')[:3]))
        try:
            delay = parser.crawl_delay(USER_AGENT) if parser else None
        except Exception:
            delay = None
        return float(delay) if delay else 0.0

    def _fetch(self, url, clock=time.monotonic, sleep=time.sleep):
        if not self._allowed(url):
            raise PermissionError('robots.txt disallows ' + url)
        site = '/'.join(url.split('/')[:3])
        wait = self._last[site] + self.crawl_delay(url) - clock() if site in self._last else 0
        if wait > 0:                                    # honour Crawl-delay between requests to the same host
            sleep(wait)
        self._last[site] = clock()
        self.requests += 1
        with urlopen(Request(url, headers={'User-Agent': USER_AGENT}), timeout=20) as response:
            body = response.read(2_000_000).decode('utf-8', 'replace')
        time.sleep(self.pause)
        return body

    def __call__(self, games, now):
        reports = {}
        if now is None or now != self._round:          # one request per calendar per research round (all batches)
            self._round, self._cache = now, {}
        cache = self._cache

        def calendar(url):                              # one request per calendar per research call
            if url not in cache:
                try:
                    cache[url] = self.fetch(url)
                except Exception:
                    cache[url] = None
            return cache[url]
        for game in games:
            claims = []
            for team, opponent in ((game['home'], game['away']), (game['away'], game['home'])):
                feed = self.feeds.get(team)
                if not feed or not feed.get('ics'):
                    continue
                names = [opponent] + self.feeds.get(opponent, {}).get('aliases', [])
                url = feed['site'].rstrip('/') + feed['ics']
                ics = calendar(url)
                if ics is None:
                    continue
                try:
                    found = result_from_ics(ics, game, team, names)
                except Exception:
                    continue
                if found and found['status'] == 'final':
                    # upstream: the original entry (source_independence.py); a school's calendar is its own entry.
                    claims.append({'url': url, 'publisher': feed['site'], 'home_score': found['home_score'],
                                   'away_score': found['away_score'], 'published_at': None, 'attribution': None,
                                   'overtime': found['overtime'], 'final_stated': True, 'game_date': found['game_date'],
                                   'upstream': team})
            names = {side: [game[side]] + self.feeds.get(game[side], {}).get('aliases', []) for side in ('home', 'away')}
            for conference, info in sorted(self.conferences.items()):
                if not ({game['home'], game['away']} & self.members.get(conference, set())) or not info.get('ics'):
                    continue
                url = info['site'].rstrip('/') + info['ics']
                ics = calendar(url)
                try:
                    found = conference_result(ics, game, names['home'], names['away']) if ics else None
                except Exception:
                    found = None
                if found and found['status'] == 'final':
                    # A conference calendar republishes its member's own entry: same upstream as that school.
                    claims.append({'url': url, 'publisher': info['site'], 'home_score': found['home_score'],
                                   'away_score': found['away_score'], 'published_at': None, 'attribution': None,
                                   'overtime': found['overtime'], 'final_stated': True, 'game_date': found['game_date'],
                                   'upstream': found['member']})
            reports[str(game['game_id'])] = {'status': 'final' if claims else 'unknown', 'claims': claims}
        return reports
