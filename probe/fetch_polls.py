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
for url in ('https://www.ncaa.com/rankings/football/fbs/associated-press',
            'https://www.ncaa.com/rankings/football/fbs/usa-today-coaches',
            'https://sportsdata.usatoday.com/ncaa/football/polls/coaches-poll',
            'https://sports.usatoday.com/ncaa/football/polls/coaches-poll'):
    if not robots(url): continue
    status, body = get(url)
    ls = text(body)
    start = next((i for i, l in enumerate(ls) if l in ('RANK', 'Rank')), None)
    print('PAGE', json.dumps({'url': url, 'status': status, 'bytes': len(body), 'sha256': hashlib.sha256(body.encode()).hexdigest(),
          'title': next((l for l in ls if 'Poll' in l or 'Top 25' in l), ''),
          'dates': re.findall(r'(?i)(?:through|week|released|updated)[^\n<]{0,40}2026', body)[:3],
          'head': ls[start:start + 60] if start is not None else ls[:40]}, separators=(',', ':')))
