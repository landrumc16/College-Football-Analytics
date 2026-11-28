"""One-off: read public 2026 AP/Coaches poll pages and print their ranking text (no data written)."""
import hashlib, html, re, time
from urllib.request import Request, urlopen

UA = 'cfb-analytics-research/1.0 (+https://github.com/landrumc16/College-Football-Analytics)'

def get(url):
    try:
        with urlopen(Request(url, headers={'User-Agent': UA}), timeout=30) as r:
            body = r.read().decode('utf-8', 'replace')
        print(f'\n##### {url} -> {len(body)} bytes sha256={hashlib.sha256(body.encode()).hexdigest()}')
        time.sleep(2)
        return body
    except Exception as e:
        print(f'\n##### {url} -> FAILED {e}')
        return ''

def text(body):
    body = re.sub(r'(?is)<(script|style).*?</\1>', ' ', body)
    body = re.sub(r'(?i)<(br|tr|p|li|h\d)[^>]*>', '\n', body)
    return re.sub(r'[ \t]+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', body)))

def show(body, start_pat=r'(?i)\b1\b', limit=4000):
    t = text(body)
    lines = [l.strip() for l in t.splitlines() if l.strip()]
    joined = '\n'.join(lines)
    i = joined.find('Rank')
    print(joined[max(0, i - 300):max(0, i - 300) + limit] if i >= 0 else joined[:limit])

base = 'https://www.collegepollarchive.com/football'
for poll, path in (('ap', 'ap/seasons.cfm?seasonid=2026'), ('coaches', 'coaches/seasons.cfm?seasonid=2026')):
    page = get(f'{base}/{path}')
    links = list(dict.fromkeys(re.findall(r'href="([^"]*(?:pollid|appollid|cpollid|seasons\.cfm)[^"]*)"', page)))
    print('LINKS', poll, links[:60])
    show(page)
    polls = [l for l in links if re.search(r'pollid=\d+', l)]
    for link in polls[:1] + polls[-1:]:
        url = link if link.startswith('http') else f'{base}/{poll}/{link.lstrip("/")}' if not link.startswith('/') else 'https://www.collegepollarchive.com' + link
        show(get(url))
for url in ('https://fbschedules.com/college-football-rankings-2026-preseason-ap-poll-released/',
            'https://fbschedules.com/college-football-rankings-2026-preseason-coaches-poll-released/'):
    b = get(url)
    t = text(b); i = t.find('1.'); print(re.sub(r'\n\s*\n+', '\n', t[i - 200:i + 3500]) if b else '')
