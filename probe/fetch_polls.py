"""One-off: read the public 2026 preseason AP/Coaches poll articles and print ranking text and dates."""
import hashlib, html, re, time
from urllib.request import Request, urlopen
UA = 'cfb-analytics-research/1.0 (+https://github.com/landrumc16/College-Football-Analytics)'
def get(url):
    try:
        with urlopen(Request(url, headers={'User-Agent': UA}), timeout=30) as r:
            body = r.read().decode('utf-8', 'replace')
        print(f'\n##### {url} -> {len(body)} bytes sha256={hashlib.sha256(body.encode()).hexdigest()}'); time.sleep(2); return body
    except Exception as e:
        print(f'\n##### {url} -> FAILED {e}'); return ''
def text(body):
    body = re.sub(r'(?is)<(script|style).*?</\1>', ' ', body)
    body = re.sub(r'(?i)<(br|tr|p|li|h\d|td|th)[^>]*>', '\n', body)
    t = re.sub(r'[ \t]+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', body)))
    return '\n'.join(l.strip() for l in t.splitlines() if l.strip())
for u in ('https://fbschedules.com/ap-top-25-poll-released-ahead-of-2026-college-football-season/',
          'https://fbschedules.com/college-football-rankings-2026-preseason-coaches-poll-released/'):
    b = get(u)
    print('DATES', re.findall(r'(?:article:published_time|datePublished)"?\s*(?:content=|:)\s*"([^"]+)"', b)[:3])
    t = text(b); i = t.find('1. '); print(t[max(0, i-700):i+1500])
