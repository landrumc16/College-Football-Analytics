"""Probe 2: find each official site's football RSS/ICS endpoints and the schedule-page result format."""
import json, re, time, urllib.robotparser
from urllib.request import Request, urlopen

UA = 'cfb-analytics-results-probe/1.0 (+https://github.com/landrumc16/College-Football-Analytics)'
SITES = {'Kentucky': ('https://ukathletics.com', 'Louisville'), 'Ohio State': ('https://ohiostatebuckeyes.com', 'Michigan'),
         'North Carolina': ('https://goheels.com', 'NC State'), 'Northwestern': ('https://nusports.com', 'Illinois'),
         'Marshall': ('https://herdzone.com', 'Monroe'), 'UConn': ('https://uconnhuskies.com', 'Wyoming'),
         'Navy': ('https://navysports.com', 'Charlotte'), 'Central Michigan': ('https://cmuchippewas.com', 'Ball State'),
         'Georgia Southern': ('https://gseagles.com', 'Louisiana Tech'), 'East Carolina': ('https://ecupirates.com', 'Florida Atlantic'),
         'Western Kentucky': ('https://wkusports.com', 'Kennesaw')}


def get(url):
    try:
        with urlopen(Request(url, headers={'User-Agent': UA, 'Accept': '*/*'}), timeout=20) as r:
            return r.status, r.geturl(), r.read(3_000_000).decode('utf-8', 'replace')
    except Exception as error:
        return getattr(error, 'code', None) or type(error).__name__, url, ''


out = {}
for team, (site, opp) in SITES.items():
    rp = urllib.robotparser.RobotFileParser(site + '/robots.txt'); rp.read()
    row = {'robots_disallow_sample': [l for l in get(site + '/robots.txt')[2].splitlines() if l.lower().startswith('disallow')][:8]}
    status, final, html = get(site + '/sports/football/schedule')
    i = html.find(opp)
    row['schedule'] = {'status': status, 'final_url': final, 'snippet': re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', html[max(0, i - 2500): i + 1500]))[-1200:] if i >= 0 else None,
                       'ics_links': sorted(set(re.findall(r'calendar\.ashx/calendar\.ics\?sport_id=\d+[^"\' ]*', html)))[:3],
                       'rss_links': sorted(set(re.findall(r'[^"\' ]*rss[^"\' ]*football[^"\' ]*', html, re.I)))[:3]}
    for path in ('/rss?path=football', '/rss.aspx?path=football', '/sports/football/rss'):
        s, f, body = get(site + path)
        items = re.findall(r'<item>.*?<title>(.*?)</title>.*?<pubDate>(.*?)</pubDate>', body, re.S)
        if items:
            row['rss'] = {'path': path, 'status': s, 'items': [(re.sub(r'<!\[CDATA\[|\]\]>', '', t).strip()[:110], d) for t, d in items[:3]]}
            break
        row.setdefault('rss_tried', []).append([path, s, len(body)])
        time.sleep(0.5)
    for sid in range(1, 16):
        url = f'{site}/calendar.ashx/calendar.ics?sport_id={sid}'
        if not rp.can_fetch(UA, url):
            row['ics'] = 'robots disallowed'; break
        s, f, body = get(url)
        if 'Football' in body[:20000] and 'VEVENT' in body:
            j = body.find(opp)
            row['ics'] = {'sport_id': sid, 'event': body[max(0, j - 500): j + 400] if j >= 0 else None}
            break
        time.sleep(0.3)
    out[team] = row
    time.sleep(1)
print(json.dumps(out, indent=1))
