"""One-off probe: can free, publicly offered official sources (school schedule pages, RSS and ICS calendar feeds)
report final scores deterministically? Respects robots.txt; a handful of requests per site; no credentials."""
import json, re, sys, time, urllib.robotparser
from urllib.request import Request, urlopen
from urllib.parse import urljoin

UA = 'cfb-analytics-results-probe/1.0 (+https://github.com/landrumc16/College-Football-Analytics)'
SITES = {  # team: (official site, opponent keyword) for games finished on 2026-11-28
    'Kentucky': ('https://ukathletics.com', 'Louisville'), 'Ohio State': ('https://ohiostatebuckeyes.com', 'Michigan'),
    'Miami (FL)': ('https://miamihurricanes.com', 'Boston College'), 'Notre Dame': ('https://und.com', 'Syracuse'),
    'North Carolina': ('https://goheels.com', 'NC State'), 'LSU': ('https://lsusports.net', 'Arkansas'),
    'Northwestern': ('https://nusports.com', 'Illinois'), 'Marshall': ('https://herdzone.com', 'Monroe'),
    'UConn': ('https://uconnhuskies.com', 'Wyoming'), 'Navy': ('https://navysports.com', 'Charlotte'),
    'Central Michigan': ('https://cmuchippewas.com', 'Ball State'), 'Georgia Southern': ('https://gseagles.com', 'Louisiana Tech'),
    'East Carolina': ('https://ecupirates.com', 'Florida Atlantic'), 'Western Kentucky': ('https://wkusports.com', 'Kennesaw'),
    'Old Dominion': ('https://odusports.com', 'Southern Miss'),
}
RESULT = re.compile(r'\b([WLT])\s*,?\s*(\d{1,3})\s*-\s*(\d{1,3})(\s*\(\d?OT\))?')


def get(url):
    started = time.monotonic()
    try:
        with urlopen(Request(url, headers={'User-Agent': UA}), timeout=20) as r:
            body = r.read(3_000_000).decode('utf-8', 'replace')
            return r.status, body, round(time.monotonic() - started, 2)
    except Exception as error:
        return getattr(error, 'code', None) or type(error).__name__, '', round(time.monotonic() - started, 2)


def near(text, keyword, width=400):
    i = text.find(keyword)
    return text[max(0, i - width): i + width] if i >= 0 else ''


out = {}
for team, (site, opponent) in SITES.items():
    rp = urllib.robotparser.RobotFileParser(site + '/robots.txt')
    try:
        rp.read()
    except Exception as error:
        rp = None
    row = {}
    for kind, path in (('schedule', '/sports/football/schedule/2026'), ('rss', '/rss.aspx?path=football'),
                       ('schedule_text', '/sports/football/schedule/2026?print=true')):
        url = site + path
        if rp is not None and not rp.can_fetch(UA, url):
            row[kind] = {'robots': 'disallowed'}; continue
        status, body, secs = get(url)
        info = {'status': status, 'seconds': secs, 'bytes': len(body)}
        if kind != 'rss':
            window = near(body, opponent, 1500)
            info['result_near_opponent'] = [''.join(m) for m in RESULT.findall(window)][:3]
            ids = re.findall(r'calendar\.ashx/calendar\.ics\?sport_id=(\d+)', body) or re.findall(r'sport_id=(\d+)', body)
            info['sport_ids'] = sorted(set(ids))[:5]
        else:
            items = re.findall(r'<item>.*?<title>(.*?)</title>.*?<pubDate>(.*?)</pubDate>', body, re.S)
            info['latest_items'] = [(t.strip()[:120], d.strip()) for t, d in items[:3]]
        row[kind] = info
        time.sleep(1)
    ids = (row.get('schedule') or {}).get('sport_ids') or []
    if ids:
        url = f"{site}/calendar.ashx/calendar.ics?sport_id={ids[0]}"
        if rp is None or rp.can_fetch(UA, url):
            status, body, secs = get(url)
            ev = near(body, opponent, 900)
            row['ics'] = {'status': status, 'seconds': secs, 'bytes': len(body),
                          'result_near_opponent': [''.join(m) for m in RESULT.findall(ev)][:3], 'snippet': ev[:500]}
    out[team] = row
print(json.dumps(out, indent=1))
