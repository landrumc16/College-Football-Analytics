"""One-off, read-only acceptance probe for issue #74 (official sources only; robots.txt honoured; 1 s pause).

A. Re-audit calendar coverage with the updated aliases.
B. Record every verified school calendar (gzip+base64 in the log) for an offline production-equivalent replay.
C. Unsupported schools: look for calendar links on their own football schedule pages.
D. Conference composite calendars (Sidearm platform) for football.
E. Official box-score game durations for a sample of Nov 28 games (final-whistle estimate = kickoff + duration).
"""
import base64, gzip, json, re, sys, time, urllib.robotparser
from datetime import timedelta
sys.path.insert(0, 'src')
from urllib.request import Request, urlopen
from cfb_analytics import official_feeds as of
from cfb_analytics import ai_research as ar
UA = of.USER_AGENT
robots = {}
def allowed(url):
    site = '/'.join(url.split('/')[:3])
    if site not in robots:
        rp = urllib.robotparser.RobotFileParser(site + '/robots.txt')
        try: rp.read()
        except Exception: rp = None
        robots[site] = rp
    return robots[site] is None or robots[site].can_fetch(UA, url)
requests = 0
def get(url, limit=3_000_000):
    global requests
    if not allowed(url):
        return None, 'robots-disallowed'
    try:
        requests += 1
        with urlopen(Request(url, headers={'User-Agent': UA}), timeout=25) as r:
            body = r.read(limit).decode('utf-8', 'replace')
        time.sleep(1)
        return body, 'ok'
    except Exception as e:
        time.sleep(1)
        return None, str(e)[:80]

feeds = of.load_feeds()
games = [g for g in json.load(open('data/cfbd-2026-games.json'))['games'] if g.get('completed')]
# A + B
record, stats = {}, {'teams': 0, 'checked': 0, 'matched': 0, 'unmatched': []}
for team, feed in sorted(feeds.items()):
    if not feed.get('ics'): continue
    url = feed['site'].rstrip('/') + feed['ics']
    ics, status = get(url)
    if ics is None:
        print('FETCH', team, status); continue
    record[team] = ics
    stats['teams'] += 1
    for g in games:
        if team not in (g['home'], g['away']): continue
        opp = g['away'] if team == g['home'] else g['home']
        stats['checked'] += 1
        if of.result_from_ics(ics, g, team, [opp] + feeds.get(opp, {}).get('aliases', [])) is not None:
            stats['matched'] += 1
        else:
            stats['unmatched'].append(f"{team} vs {opp} wk{g['week']}")
print('AUDIT', json.dumps(stats))
blob = base64.b64encode(gzip.compress(json.dumps(record, sort_keys=True).encode(), mtime=0)).decode()
for i in range(0, len(blob), 4000):
    print('ICS', blob[i:i + 4000])
print('ICS_END', len(blob))
# C
from scripts.discover_official_feeds import CANDIDATES
for team in sorted(t for t in CANDIDATES if not (feeds.get(t) or {}).get('ics')):
    site = 'https://' + CANDIDATES[team]
    page, status = get(site + '/sports/football/schedule')
    links = sorted(set(re.findall(r'(?:href|data-url)="([^"]*(?:\.ics|webcal:|ical|calendar)[^"]*)"', page or '', re.I)))[:8]
    print('SCHOOL', json.dumps({'team': team, 'status': status, 'bytes': len(page or ''), 'links': links}))
# D
CONF = ['big12sports.com', 'theacc.com', 'secsports.com', 'bigten.org', 'theamerican.org', 'conferenceusa.com',
        'sunbeltsports.org', 'themw.com', 'getsomemaction.com', 'pac-12.com']
for conf in CONF:
    hits = []
    for sport in range(1, 16):
        body, status = get(f'https://{conf}/calendar.ashx/calendar.ics?sport_id={sport}', 2_000_000)
        if body and 'BEGIN:VEVENT' in body and re.search(r'football', body, re.I):
            ev = of.parse_ics(body)
            sample = [e.get('SUMMARY', '')[:90] + ' || ' + e.get('DESCRIPTION', '')[:120] for e in ev if '202611' in e.get('DTSTART', '')][:3]
            hits.append({'sport_id': sport, 'events': len(ev), 'sample': sample})
            break
        if status == 'robots-disallowed':
            hits.append({'robots': 'disallowed'}); break
    print('CONF', json.dumps({'conference': conf, 'football_calendar': hits}))
# E
SAMPLE = [('Iowa State', 'Kansas State'), ('Colorado', 'UCF'), ('Wake Forest', 'Duke'), ('Maryland', 'Penn State'),
          ('Bowling Green', 'Massachusetts'), ('South Florida', 'Tulane'), ('Rice', 'Army'), ('Middle Tennessee', 'New Mexico State')]
for home, away in SAMPLE:
    site = feeds[home]['site'].rstrip('/')
    page, status = get(site + '/sports/football/schedule/2026')
    links = re.findall(r'href="(/sports/football/stats/2026/[^"]+/boxscore/\d+)"', page or '')
    pick = [l for l in links if away.split()[0].lower() in l.lower() or away.replace(' ', '-').lower() in l.lower()]
    duration = None
    if pick:
        box, st = get(site + pick[-1])
        m = re.search(r'(?:Duration|Time of Game|Game Duration)[^0-9]{0,40}(\d{1,2}:\d{2})', box or '', re.I)
        duration = m.group(1) if m else None
    print('BOX', json.dumps({'game': f'{away} at {home}', 'boxscore': pick[-1] if pick else None, 'duration': duration, 'status': status}))
print('REQUESTS', requests, 'robots_sites', sum(1 for v in robots.values()))
