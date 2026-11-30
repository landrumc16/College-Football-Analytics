"""Free, permitted AP Top 25 acquisition: authoritative first, then independent reconciliation (no CFBD call).

- NCAA.com's AP Top 25 page (the NCAA's own republication, with a "Through Games" date) is the authoritative source.
  A complete, internally consistent new release is published at once, marked "secondary confirmation pending".
- College Poll Archive's weekly AP page (the weekly poll archive's established second source, release-dated) then
  confirms it. When it posts the same release the status becomes two-publisher verified, or, if the two disagree,
  the poll is marked disputed (never silently kept) until CFBD, the authoritative reconciliation source, decides.
Both sites' robots.txt allow this identified user agent; College Poll Archive asks for a 10-second crawl delay, which
is honoured between requests to that site. Each run makes three small requests. The Coaches Poll has no second permitted same-day publisher (AFCA's
robots.txt disallows automated access and NCAA.com no longer carries it), so it stays on the existing CFBD path.
"""
import hashlib
import html
import re
import time
import urllib.robotparser
from datetime import date, datetime, timedelta, timezone
from urllib.request import Request, urlopen

USER_AGENT = 'cfb-analytics-polls/1.0 (+https://github.com/landrumc16/College-Football-Analytics)'
NCAA_AP = 'https://www.ncaa.com/rankings/football/fbs/associated-press'
CPA_AP = 'https://www.collegepollarchive.com/football/ap/seasons.cfm'
MONTHS = {m: i for i, m in enumerate(('JAN', 'FEB', 'MAR', 'APR', 'MAY', 'JUN', 'JUL', 'AUG', 'SEP', 'OCT', 'NOV', 'DEC'), 1)}


def _text(fragment):
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', fragment))).strip()


def _cells(row):
    return [_text(c) for c in re.findall(r'(?is)<td[^>]*>(.*?)</td>', row)]


def _team(cell):
    return re.sub(r'\s*\(\d+\)$', '', cell).strip()


def parse_ncaa(page):
    """NCAA.com AP page -> {'through': date, 'rows': [(rank, team, points)]}."""
    m = re.search(r'(?i)Through Games\s+([A-Z]{3})[A-Z]*\.?\s+(\d{1,2}),\s+(\d{4})', page)
    if not m:
        raise ValueError('NCAA.com page has no "Through Games" date')
    through = date(int(m.group(3)), MONTHS[m.group(1).upper()], int(m.group(2)))
    table = re.search(r'(?is)<table[^>]*>.*?</table>', page[m.end():])
    rows = []
    for tr in re.findall(r'(?is)<tr[^>]*>(.*?)</tr>', table.group(0) if table else ''):
        cells = _cells(tr)
        if len(cells) >= 3 and re.fullmatch(r'T?-?\d+', cells[0]):
            rows.append((int(cells[0].lstrip('T-')), _team(cells[1]), int(cells[2].replace(',', ''))))
    return {'through': through, 'rows': rows}


def parse_cpa(page):
    """College Poll Archive AP page -> {'released': date, 'rows': [(rank, team, points)], 'polls': [(id, label)]}."""
    m = re.search(r'<h2>\s*([A-Z][a-z]+ \d{1,2}, \d{4}) AP Football Poll\s*</h2>', page)
    if not m:
        raise ValueError('College Poll Archive page has no dated AP poll heading')
    released = datetime.strptime(m.group(1), '%B %d, %Y').date()
    table = re.search(r'(?is)<table[^>]*>.*?</table>', page[m.end():])
    rows = []
    for tr in re.findall(r'(?is)<tr[^>]*>(.*?)</tr>', table.group(0) if table else ''):
        cells = _cells(tr)
        if len(cells) >= 7 and re.fullmatch(r'\d+', cells[0]):
            rows.append((int(cells[0]), _team(cells[3]), int(cells[6].replace(',', ''))))
    polls = re.findall(r'<option[^>]*value="(\d+)"[^>]*>\s*([A-Z][a-z]+ \d{1,2}|Preseason|Final)\s*<', page)
    return {'released': released, 'rows': rows, 'polls': polls}


ALIASES = {'Southern Cal': 'USC'}   # College Poll Archive spelling not covered by the shared canonical names


def resolver(canonical, known, preferred=()):
    """Map a publisher's team name to the report's own team name; unknown names fail closed. `preferred` names (the
    report's own, e.g. "Miami (FL)") win over other spellings of the same school (CFBD's "Miami")."""
    by_canonical = {canonical(n): n for n in known}
    by_canonical.update({canonical(n): n for n in preferred})
    def resolve(name):
        team = by_canonical.get(canonical(ALIASES.get(name, name)))
        if team is None:
            raise ValueError(f'Unrecognised team name: {name}')
        return team
    return resolve


def validate_authoritative(ncaa, canonical):
    """A single authoritative release must be complete and internally consistent before it is published alone:
    ranks 1..25 in order (ties allowed), every team known, distinct teams, and point totals that never rise with rank."""
    rows = ncaa['rows']
    ranks = [r for r, _, _ in rows]
    if len(rows) != 25 or ranks != sorted(ranks) or ranks[0] != 1 or max(ranks) > 25:
        raise ValueError('NCAA.com does not list a complete Top 25')
    teams = [canonical(t) for _, t, _ in rows]            # raises on an unknown team
    if len(set(teams)) != 25:
        raise ValueError('NCAA.com lists a team twice')
    points = [p for _, _, p in rows]
    if any(b > a for a, b in zip(points, points[1:])) or any(
            (r1 == r2) != (p1 == p2) for (r1, _, p1), (r2, _, p2) in zip(rows, rows[1:])):
        raise ValueError('NCAA.com point totals are inconsistent with the ranks')
    return [{'team': t, 'rank': r} for (r, _, _), t in zip(rows, teams)]


def verify(ncaa, cpa, canonical):
    """Both publishers must list the same 25 ranked positions (rank, team and points) for the same release."""
    for name, src in (('NCAA.com', ncaa), ('College Poll Archive', cpa)):
        ranks = [r for r, _, _ in src['rows']]
        if len(src['rows']) != 25 or ranks != sorted(ranks) or ranks[0] != 1 or max(ranks) > 25:
            raise ValueError(f'{name} does not list a complete Top 25')
    key = lambda src: sorted((r, canonical(t), p) for r, t, p in src['rows'])
    if key(ncaa) != key(cpa):
        diff = sorted(set(key(ncaa)) ^ set(key(cpa)))[:6]
        raise ValueError(f'Publishers disagree: {diff}')
    lag = (cpa['released'] - ncaa['through']).days
    if not 1 <= lag <= 3:
        raise ValueError(f'Release {cpa["released"]} does not follow the games through {ncaa["through"]}')
    return [{'team': canonical(t), 'rank': r} for r, t, _ in sorted(ncaa['rows'], key=lambda x: (x[0], x[1]))]


def poll_week(games, through):
    """CFBD numbering: the poll released after week N's games is week N + 1."""
    played = [g['week'] for g in games if g.get('season_type', 'regular') == 'regular' and isinstance(g.get('week'), int)
              and g.get('start_date') and datetime.fromisoformat(str(g['start_date']).replace('Z', '+00:00')).date() <= through]
    return max(played) + 1 if played else None


class Fetcher:
    """robots.txt-checked GET. Requests to the same site are spaced by its crawl delay (at least `pause` seconds);
    the wait happens before the next request to that site, so a run never sleeps after its last request or between
    two different sites."""
    def __init__(self, pause=3, clock=time.monotonic, sleep=time.sleep):
        self.pause, self.robots, self.requests, self.last = pause, {}, 0, {}
        self.clock, self.sleep = clock, sleep

    def get(self, url):
        site = '/'.join(url.split('/')[:3])
        if site not in self.robots:
            parser = urllib.robotparser.RobotFileParser(site + '/robots.txt')
            parser.read()                      # an unreadable robots.txt raises: never fetch without permission
            self.robots[site] = parser
        parser = self.robots[site]
        if not parser.can_fetch(USER_AGENT, url):
            raise PermissionError('robots.txt disallows ' + url)
        delay = max(self.pause, parser.crawl_delay(USER_AGENT) or 0)
        if site in self.last:
            wait = self.last[site] + delay - self.clock()
            if wait > 0:
                self.sleep(wait)
        self.requests += 1
        try:
            with urlopen(Request(url, headers={'User-Agent': USER_AGENT}), timeout=30) as response:
                return response.read(3_000_000).decode('utf-8', 'replace')
        finally:
            self.last[site] = self.clock()     # spacing counts from the end of each request, failed ones included


class Disputed(ValueError):
    """The secondary publisher lists the same release differently; nothing is published or upgraded."""


def acquire_ap(games, canonical, fetch=None, now=None):
    """The newest AP poll {'week', 'rows', 'released', 'verification', 'evidence'}.

    verification is 'two_publisher_verified' when College Poll Archive lists the same release identically, or
    'authoritative_secondary_pending' when it has not posted that release yet. Raises Disputed when it lists the same
    release differently, and ValueError when the authoritative page is incomplete or inconsistent."""
    fetch = fetch or Fetcher().get
    now = now or datetime.now(timezone.utc)
    ncaa_page = fetch(NCAA_AP)
    ncaa = parse_ncaa(ncaa_page)
    rows = validate_authoritative(ncaa, canonical)
    week = poll_week(games, ncaa['through'])
    if week is None:
        raise ValueError('No played week precedes the poll')
    if not 0 <= (now.date() - ncaa['through']).days <= 8:
        raise ValueError(f'NCAA.com page covers games through {ncaa["through"]}, not a current release')
    season_page = fetch(CPA_AP + '?seasonid=2026')
    latest = parse_cpa(season_page)
    # The season page shows the latest poll; fetch it by its own ID so the evidence names an immutable page.
    poll_id = latest['polls'][-1][0] if latest['polls'] else None
    cpa_page = fetch(f'{CPA_AP}?appollid={poll_id}') if poll_id else season_page
    cpa = parse_cpa(cpa_page)
    same_release = 1 <= (cpa['released'] - ncaa['through']).days <= 3
    sources = [{'publisher': 'NCAA.com', 'role': 'authoritative', 'url': NCAA_AP,
                'sha256': hashlib.sha256(ncaa_page.encode()).hexdigest()},
               {'publisher': 'College Poll Archive', 'role': 'secondary', 'url': f'{CPA_AP}?appollid={poll_id}',
                'sha256': hashlib.sha256(cpa_page.encode()).hexdigest(), 'latest_release': cpa['released'].isoformat()}]
    if same_release:
        try:
            verify(ncaa, cpa, canonical)
        except ValueError as error:
            raise Disputed(str(error)) from error
        verification, released = 'two_publisher_verified', cpa['released'].isoformat()
    else:
        verification = 'authoritative_secondary_pending'
        released = None                    # the page gives no release date; the retrieval time is recorded instead
    evidence = {'poll': 'AP Top 25', 'season': 2026, 'week': week, 'verification': verification,
                'released': released, 'games_through': ncaa['through'].isoformat(),
                'retrieved_at': now.isoformat(timespec='seconds'),
                'policy': 'Published from the authoritative publisher once complete and consistent; confirmed when an '
                          'independent publisher lists the same release identically; disputes go to CFBD.',
                'sources': sources, 'rows': [dict(r, points=p) for r, (_, _, p) in zip(rows, ncaa['rows'])]}
    return {'week': week, 'rows': rows, 'released': released, 'verification': verification, 'evidence': evidence}
