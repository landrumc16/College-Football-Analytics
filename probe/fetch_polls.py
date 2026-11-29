"""Read-only: robots.txt and page structure of the official AP and Coaches poll publishers (no CFBD, no ESPN).

Fetches a page only when its robots.txt allows this identified user agent; prints robots text for review.
"""
import hashlib, html, json, re, time, urllib.robotparser
from urllib.parse import urlsplit
from urllib.request import Request, urlopen
UA = 'cfb-analytics-research/1.0 (+https://github.com/landrumc16/College-Football-Analytics)'
def get(url):
    try:
        with urlopen(Request(url, headers={'User-Agent': UA}), timeout=30) as r:
            body = r.read().decode('utf-8', 'replace'); time.sleep(2); return r.status, body
    except Exception as e:
        time.sleep(2); return getattr(e, 'code', str(e)), ''
def robots(url):
    p = urlsplit(url); base = f'{p.scheme}://{p.netloc}/robots.txt'
    status, text = get(base)
    rp = urllib.robotparser.RobotFileParser(); rp.parse(text.splitlines())
    ok = rp.can_fetch(UA, url) if status == 200 else (status == 404)
    print('ROBOTS', json.dumps({'url': url, 'status': status, 'allowed': ok,
          'rules': [l for l in text.splitlines() if re.match(r'(?i)\s*(user-agent|disallow|allow|crawl-delay)', l)][:40]}))
    return ok
def text(body):
    body = re.sub(r'(?is)<(script|style|noscript).*?</\1>', ' ', body)
    body = re.sub(r'(?i)<(br|tr|p|li|h\d|td|th|div)[^>]*>', '\n', body)
    t = html.unescape(re.sub(r'<[^>]+>', ' ', body))
    return [l.strip() for l in re.sub(r'[ \t]+', ' ', t).splitlines() if l.strip()]
robots('https://site.api.espn.com/apis/site/v2/sports/football/college-football/rankings')
robots('https://site.api.espn.com/apis/site/v2/sports/football/college-football/scoreboard')
for url in ('https://apnews.com/hub/ap-top-25-college-football-poll',
            'https://sports.usatoday.com/ncaa/rankings/ncaaf/coaches-poll',
            'https://www.collegepollarchive.com/football/coaches/seasons.cfm?seasonid=2026'):
    if not robots(url): continue
    status, body = get(url)
    ls = text(body)
    idx = [i for i, l in enumerate(ls) if re.fullmatch(r'(1|2|3|25)', l)][:8]
    print('PAGE', json.dumps({'url': url, 'status': status, 'bytes': len(body), 'sha256': hashlib.sha256(body.encode()).hexdigest(),
          'jsonld': len(re.findall(r'application/ld\+json', body)), 'next_data': '__NEXT_DATA__' in body,
          'title': next((l for l in ls if 'Poll' in l or 'Top 25' in l), ''), 'sample': [ls[i:i + 6] for i in idx[:4]]}, separators=(',', ':')))
    for m in re.finditer(r'(?i)(week \d+|nov(ember)?\.? \d+, 2026)', body[:200000]):
        print('DATE_HINT', url, m.group(0)); break
