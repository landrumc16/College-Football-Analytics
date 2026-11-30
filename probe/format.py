"""One-off, read-only (Nov 30, 2026): the official 2026-27 CFP format page, for selection-rule validation."""
import html, json, re, urllib.robotparser
from urllib.request import Request, urlopen
UA = 'cfb-analytics-polls/1.0 (+https://github.com/landrumc16/College-Football-Analytics)'
def get(url):
    with urlopen(Request(url, headers={'User-Agent': UA}), timeout=30) as r:
        return r.read(3_000_000).decode('utf-8', 'replace')
def text(p):
    p = re.sub(r'(?is)<(script|style)[^>]*>.*?</\1>', ' ', p)
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', p))).strip()
rp = urllib.robotparser.RobotFileParser('https://collegefootballplayoff.com/robots.txt'); rp.read()
home = get('https://collegefootballplayoff.com/')
links = sorted({l for l in re.findall(r'href="([^"]+)"', home) if re.search(r'format|12-team|about', l, re.I)})
print('FORMAT-LINKS', json.dumps(links))
import time
for l in links[:4]:
    url = l if l.startswith('http') else 'https://collegefootballplayoff.com' + l
    if not rp.can_fetch(UA, url): print('FORMAT-DISALLOWED', url); continue
    time.sleep(31)
    t = text(get(url))
    i = t.find('12-Team')
    print('FORMAT', json.dumps({'url': url, 'text': t[max(0, i - 200): i + 4000]}))
