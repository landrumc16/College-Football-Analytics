"""Independent ranking acquisition for the AP Top 25, the Coaches Poll and the CFP Rankings (no CFBD call).

One registry (SOURCES) lists, per ranking system, a preferred authoritative publisher and permitted alternatives; one
engine (`acquire`) reads them in order, validates each release, and decides publication and verification:

- Every release must be complete and internally consistent (ranks 1-25 in order, known and distinct teams, point
  totals that never rise with rank) and current (games through within 8 days). Win-loss records printed beside the
  teams must match the site's own published results as of that release, which independently checks the release date
  and team identities.
- The newest valid release is published at once from the most authoritative publisher that has it. An outdated
  authoritative page never blocks a newer release that a permitted alternative already shows.
- A second, different publisher listing the same release identically makes it two-publisher verified; one listing it
  differently makes it disputed (never silently kept). CFBD, when it has calls, reconciles pending and disputed releases
  afterwards (poll_refresh, cfp_publish); it is never required to publish.

Every site's robots.txt is honoured for this identified user agent, with its crawl delay between requests to the same
site. Paywalled or disallowed publishers are not used: the Coaches Poll's official publishers (USA TODAY, paywalled;
AFCA, robots.txt disallows) are replaced by CBS Sports' republication, and Wikipedia disallows this agent.
"""
import hashlib
import html
import re
import time
import urllib.robotparser
from datetime import date, datetime, timedelta, timezone
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

EASTERN = ZoneInfo('America/New_York')

USER_AGENT = 'cfb-analytics-polls/1.0 (+https://github.com/landrumc16/College-Football-Analytics)'
NCAA_AP = 'https://www.ncaa.com/rankings/football/fbs/associated-press'
CPA_AP = 'https://www.collegepollarchive.com/football/ap/seasons.cfm'
NCAA_CFP = 'https://www.ncaa.com/rankings/football/fbs/college-football-playoff'
CBS_AP = 'https://www.cbssports.com/college-football/rankings/ap/'
CBS_COACHES = 'https://www.cbssports.com/college-football/rankings/coaches/'
MONTHS = {m: i for i, m in enumerate(('JAN', 'FEB', 'MAR', 'APR', 'MAY', 'JUN', 'JUL', 'AUG', 'SEP', 'OCT', 'NOV', 'DEC'), 1)}


def _text(fragment):
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', fragment))).strip()


def _cells(row):
    return [_text(c) for c in re.findall(r'(?is)<td[^>]*>(.*?)</td>', row)]


def _team(cell):
    return re.sub(r'\s*\(\d+\)$', '', cell).strip()


def _table(fragment):
    """(headers, rows) of the first table in `fragment`, as plain text cells."""
    table = re.search(r'(?is)<table[^>]*>.*?</table>', fragment)
    if not table:
        return [], []
    headers = [_text(h).upper() for h in re.findall(r'(?is)<th[^>]*>(.*?)</th>', table.group(0))]
    return headers, [_cells(tr) for tr in re.findall(r'(?is)<tr[^>]*>(.*?)</tr>', table.group(0))]


def _ranked(headers, rows, team_col, points_col=None, record_col=None, name=lambda n: n):
    """[(rank, team, points or None)] and {team: 'W-L'} from table rows, by named columns."""
    col = lambda label: headers.index(label) if label in headers else None
    t, p, w = col(team_col), col(points_col) if points_col else None, col(record_col) if record_col else None
    out, records = [], {}
    for cells in rows:
        if t is None or len(cells) <= t or not re.fullmatch(r'T?-?\d+', cells[0] if cells else ''):
            continue
        team = name(_team(cells[t]))
        points = int(cells[p].replace(',', '')) if p is not None and len(cells) > p and cells[p].replace(',', '').isdigit() else None
        out.append((int(cells[0].lstrip('T-')), team, points))
        if w is not None and len(cells) > w and re.fullmatch(r'\d+-\d+', cells[w]):
            records[team] = cells[w]
    return out, records


def parse_ncaa(page):
    """NCAA.com rankings page (AP Top 25 or CFP) -> {'through': date, 'rows': [(rank, team, points or None)], 'records'}."""
    m = re.search(r'(?i)Through Games\s+([A-Z]{3})[A-Z]*\.?\s+(\d{1,2}),\s+(\d{4})', page)
    if not m:
        raise ValueError('NCAA.com page has no "Through Games" date')
    through = date(int(m.group(3)), MONTHS[m.group(1).upper()], int(m.group(2)))
    rows, records = _ranked(*_table(page[m.end():]), 'SCHOOL', 'POINTS', 'RECORD')
    return {'through': through, 'rows': rows, 'records': records}


CBS_NAMES = {'Miami (Fla.)': 'Miami (FL)', 'Miami (Ohio)': 'Miami (OH)'}


def cbs_name(name):
    name = CBS_NAMES.get(name, name)
    return re.sub(r' St\.$', ' State', name)


def parse_cbs(page):
    """CBS Sports poll page -> {'released': date (its "Updated" date), 'rows': [(rank, team, points)], 'records'}."""
    m = re.search(r'Updated\s+([A-Z][a-z]{2})[a-z]*\.?\s+(\d{1,2}),\s+(\d{4})', _text(page))
    if not m:
        raise ValueError('CBS Sports page has no "Updated" date')
    released = date(int(m.group(3)), MONTHS[m.group(1).upper()], int(m.group(2)))
    rows, records = _ranked(*_table(page), 'TEAM', 'POINTS', 'RECORD', name=cbs_name)
    return {'released': released, 'rows': rows, 'records': records}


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


def validate(release, canonical, publisher='NCAA.com'):
    """A release must be complete and internally consistent before it is published: ranks 1..25 in order (ties
    allowed), every team known, distinct teams, and (when listed) point totals that never rise with rank."""
    rows = release['rows']
    ranks = [r for r, _, _ in rows]
    if len(rows) != 25 or ranks != sorted(ranks) or ranks[0] != 1 or max(ranks) > 25:
        raise ValueError(f'{publisher} does not list a complete Top 25')
    teams = [canonical(t) for _, t, _ in rows]            # raises on an unknown team
    if len(set(teams)) != 25:
        raise ValueError(f'{publisher} lists a team twice')
    points = [p for _, _, p in rows]
    if all(p is not None for p in points) and (any(b > a for a, b in zip(points, points[1:])) or any(
            (r1 == r2) != (p1 == p2) for (r1, _, p1), (r2, _, p2) in zip(rows, rows[1:]))):
        raise ValueError(f'{publisher} point totals are inconsistent with the ranks')
    return [{'team': t, 'rank': r} for (r, _, _), t in zip(rows, teams)]


def validate_authoritative(ncaa, canonical):
    return validate(ncaa, canonical, 'NCAA.com')


def records_as_of(games, cutoff, extra=()):
    """{team: 'W-L'} from the site's published results for games kicked off before `cutoff` (a date): retained CFBD
    finals plus published rapid results (`extra`, game rows with scores) for games CFBD has not completed."""
    done = {g['game_id']: g for g in games if g.get('completed') and g.get('home_score') is not None}
    for g in extra:
        if g.get('game_id') not in done and g.get('home_score') is not None and g.get('away_score') is not None:
            done[g['game_id']] = g
    wins, losses = {}, {}
    for g in done.values():
        kick = g.get('start_date') or g.get('kickoff')
        # Local (US Eastern) game date: a Saturday-night kickoff is 00:00 UTC on Sunday.
        if not kick or datetime.fromisoformat(str(kick).replace('Z', '+00:00')).astimezone(EASTERN).date() >= cutoff:
            continue
        home_won = g['home_score'] > g['away_score']
        for team, won in ((g['home'], home_won), (g['away'], not home_won)):
            (wins if won else losses)[team] = (wins if won else losses).get(team, 0) + 1
    return {t: f"{wins.get(t, 0)}-{losses.get(t, 0)}" for t in set(wins) | set(losses)}


def check_records(release, canonical, published, publisher):
    """Every win-loss record a publisher prints must match the site's results as of the release (identity check)."""
    def name(team):
        try:
            return canonical(team)
        except ValueError:
            return team
    published = {name(t): r for t, r in published.items()}
    for team, record in release.get('records', {}).items():
        mine = published.get(canonical(team))
        if mine != record:
            raise ValueError(f'{publisher} lists {team} at {record}; published results show {mine or "no games"}')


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


LABELS = {'ap': 'AP Top 25', 'coaches': 'Coaches Poll', 'cfp': 'CFP Rankings'}
ROLE_ORDER = {'authoritative': 0, 'secondary': 1, 'alternative': 2}


def _single(url, parse):
    def load(fetch, ctx):
        page = fetch(url)
        return url, page, parse(page)
    return load


def _cpa(fetch, ctx):
    season_page = fetch(CPA_AP + '?seasonid=2026')
    latest = parse_cpa(season_page)
    # The season page shows the latest poll; fetch it by its own ID so the evidence names an immutable page.
    poll_id = latest['polls'][-1][0] if latest['polls'] else None
    url = f'{CPA_AP}?appollid={poll_id}' if poll_id else CPA_AP + '?seasonid=2026'
    page = fetch(url) if poll_id else season_page
    return url, page, parse_cpa(page)


def _cfp_official(fetch, ctx):
    from . import cfp_publish
    day = ctx.get('cfp_day')
    if day is None:
        raise ValueError('no CFP release is due')
    first = None
    for url in cfp_publish.official_urls(day):
        try:
            page = fetch(url)
            rows = cfp_publish.parse_official(page, day, ctx.get('known_teams') or set())
            break
        except Exception as error:          # the dated page can redirect to itself; the standing page then has it
            first = first or error
    else:
        raise first                         # report the dated release's failure, as before
    return url, page, {'released': day, 'rows': [(r['rank'], r['team'], None) for r in rows],
                       'records': {r['team']: r['record'] for r in rows}}


class Source:
    def __init__(self, name, publisher, role, load, authorization=None):
        self.name, self.publisher, self.role, self.load = name, publisher, role, load
        self.authorization = authorization        # env var that must be "true" (written permission on file)

    def authorized(self):
        import os
        from .commercial_mode import permitted
        return (self.authorization is None or os.environ.get(self.authorization) == 'true') and permitted(self.publisher)

    def refusal(self):
        from .commercial_mode import permitted, refusal
        if not permitted(self.publisher):
            return refusal(self.publisher)
        return f'not authorized (terms of use; {self.authorization} not set)'


# CBS Sports' terms of use limit its pages to "noncommercial ... personal use" and prohibit republishing without written
# consent (reviewed Nov 30, 2026), although robots.txt allows the crawl. Its adapters stay inactive unless the owner
# records written permission by setting CBS_POLLS_AUTHORIZED=true (no workflow sets it; a test checks).
CBS_AUTHORIZATION = 'CBS_POLLS_AUTHORIZED'


# Preferred authoritative publisher first, then permitted alternatives, per ranking system.
SOURCES = {
    'ap': [Source('ncaa_ap', 'NCAA.com', 'authoritative', _single(NCAA_AP, parse_ncaa)),
           Source('cpa_ap', 'College Poll Archive', 'secondary', _cpa),
           Source('cbs_ap', 'CBS Sports', 'alternative', _single(CBS_AP, parse_cbs), CBS_AUTHORIZATION)],
    'coaches': [Source('cbs_coaches', 'CBS Sports', 'alternative', _single(CBS_COACHES, parse_cbs), CBS_AUTHORIZATION)],
    'cfp': [Source('cfp_official', 'College Football Playoff', 'authoritative', _cfp_official),
            Source('ncaa_cfp', 'NCAA.com', 'secondary', _single(NCAA_CFP, parse_ncaa))],
}
POLICY = {
    'ap': 'Published from the most authoritative publisher with the newest complete, consistent release; confirmed when '
          'an independent publisher lists the same release identically; disputes go to CFBD.',
    'coaches': 'The official publishers are unavailable to automation (USA TODAY paywalled; AFCA robots.txt disallows). '
               'CBS Sports republishes the full poll with points and records; it is published once complete, consistent '
               'and matching the published results, then reconciled with CFBD.',
    'cfp': "Published from the committee's dated official release; confirmed when NCAA.com lists the same release "
           'identically; if the official page is unavailable, from NCAA.com pending confirmation.',
}


def _through(parsed):
    return parsed['through'] if 'through' in parsed else parsed['released'] - timedelta(days=1)


def _release(src, url, page, parsed, games, canonical, now, results):
    through = _through(parsed)
    rows = validate(parsed, canonical, src.publisher)
    if not 0 <= (now.date() - through).days <= 8:
        raise ValueError(f'{src.publisher} page covers games through {through}, not a current release')
    week = poll_week(games, through)
    if week is None:
        raise ValueError('No played week precedes the poll')
    if results is not None:
        check_records(parsed, canonical, records_as_of(games, through + timedelta(days=1), results), src.publisher)
    return {'source': src.name, 'publisher': src.publisher, 'role': src.role, 'url': url, 'week': week,
            'through': through, 'released': parsed.get('released'), 'rows': rows, 'raw': parsed['rows'],
            'records': parsed.get('records', {}),
            'sha256': hashlib.sha256(page.encode()).hexdigest()}


def _key(release):
    return sorted((r['rank'], r['team']) for r in release['rows'])


def _settled(found, expected):
    if not found:
        return False
    week = max(r['week'] for r in found)
    agreeing = {r['publisher'] for r in found if r['week'] == week}
    return len(agreeing) >= 2 and (expected is None or week >= expected)


def commercial_alternative(found, primary):
    """Parallel test of the commercial-only path: what publishing would have been without publishers restricted for
    commercial use. Recorded on every acquisition while they are still used, so their replacement's reliability is
    measured before it is relied on (none is retired until it matches)."""
    from .commercial_mode import RESTRICTED
    allowed = [r for r in found if r['publisher'] not in RESTRICTED]
    if not any(r['publisher'] in RESTRICTED for r in found):
        return {'restricted_used': False}
    if not allowed:
        return {'restricted_used': True, 'available': False}
    week = max(r['week'] for r in allowed)
    best = sorted((r for r in allowed if r['week'] == week), key=lambda r: ROLE_ORDER[r['role']])[0]
    return {'restricted_used': True, 'available': True, 'publisher': best['publisher'], 'week': week,
            'same_release': week == primary['week'] and _key(best) == _key(primary)}


def acquire(system, games, canonical, fetch=None, now=None, expected=None, results=None, ctx=None):
    """The newest release of `system` ('ap', 'coaches' or 'cfp'): {'week', 'rows', 'released', 'verification',
    'publisher', 'evidence'}.

    Sources are read in registry order until two different publishers agree on a release at least as new as
    `expected`. verification is 'two_publisher_verified', 'authoritative_secondary_pending' (only the authoritative
    publisher has it) or 'alternate_source_pending' (only a permitted alternative has it). Raises Disputed when two
    publishers list the same release differently, and ValueError when no source has a valid current release.
    `results` (published rapid results) enables the win-loss identity check."""
    fetch = fetch or Fetcher().get
    now = now or datetime.now(timezone.utc)
    found, unavailable = [], []
    for src in SOURCES[system]:
        if _settled(found, expected):
            break
        if not src.authorized():
            unavailable.append({'publisher': src.publisher, 'role': src.role, 'problem': src.refusal()})
            continue
        try:
            url, page, parsed = src.load(fetch, ctx or {})
            found.append(_release(src, url, page, parsed, games, canonical, now, results))
        except Exception as error:
            unavailable.append({'publisher': src.publisher, 'role': src.role, 'problem': str(error)[:200]})
    if not found:
        raise ValueError(f'No current {LABELS[system]} release: '
                         + '; '.join(f"{u['publisher']}: {u['problem']}" for u in unavailable))
    week = max(r['week'] for r in found)
    newest = sorted((r for r in found if r['week'] == week), key=lambda r: ROLE_ORDER[r['role']])
    primary = newest[0]
    confirming = [r for r in newest[1:] if r['publisher'] != primary['publisher']]
    for other in confirming:
        a = sorted((r, canonical(t), p) for r, t, p in primary['raw'])
        b = sorted((r, canonical(t), p) for r, t, p in other['raw'])
        if _key(primary) != _key(other) or any(x[2] is not None and y[2] is not None and x != y for x, y in zip(a, b)):
            diff = sorted(set(map(tuple, a)) ^ set(map(tuple, b)))[:6]
            raise Disputed(f"Publishers disagree ({primary['publisher']} vs {other['publisher']}): {diff}")
    if confirming:
        verification = 'two_publisher_verified'
    else:
        verification = 'authoritative_secondary_pending' if primary['role'] == 'authoritative' else 'alternate_source_pending'
    dated = [r['released'] for r in [primary, *confirming] if r['released']]
    released = (min(dated).isoformat() if dated and (confirming or primary['released']) else None)
    sources = [{'publisher': r['publisher'], 'role': r['role'], 'url': r['url'], 'sha256': r['sha256'], 'week': r['week'],
                **({'latest_release': r['released'].isoformat()} if r['released'] else {'games_through': r['through'].isoformat()})}
               for r in found]
    evidence = {'poll': LABELS[system], 'season': 2026, 'week': week, 'verification': verification,
                'released': released, 'games_through': primary['through'].isoformat(),
                'retrieved_at': now.isoformat(timespec='seconds'), 'policy': POLICY[system],
                'sources': sources, 'unavailable': unavailable,
                'rows': [dict(r, points=p, **({'record': primary['records'][t]} if t in primary['records'] else {}))
                         for r, (_, t, p) in zip(primary['rows'], primary['raw'])]}
    evidence['commercial_alternative'] = commercial_alternative(found, primary)
    return {'week': week, 'rows': primary['rows'], 'released': released, 'verification': verification,
            'publisher': primary['publisher'], 'confirmed_by': [r['publisher'] for r in confirming], 'evidence': evidence}


def acquire_ap(games, canonical, fetch=None, now=None, **options):
    """The newest AP Top 25 (see `acquire`)."""
    return acquire('ap', games, canonical, fetch, now, **options)
