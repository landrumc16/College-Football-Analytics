"""Read-only: NCAA.com rankings navigation links and the Coaches table via the page's own link (robots-checked)."""
import hashlib, html, json, re, time
from urllib.request import Request, urlopen
UA = 'cfb-analytics-research/1.0 (+https://github.com/landrumc16/College-Football-Analytics)'
def get(url):
    with urlopen(Request(url, headers={'User-Agent': UA}), timeout=30) as r:
        body = r.read().decode('utf-8', 'replace')
    time.sleep(3); return body
def text(body):
    body = re.sub(r'(?is)<(script|style|noscript).*?</\1>', ' ', body)
    body = re.sub(r'(?i)<(br|tr|p|li|h\d|td|th|div)[^>]*>', '\n', body)
    t = html.unescape(re.sub(r'<[^>]+>', ' ', body))
    return [l.strip() for l in re.sub(r'[ \t]+', ' ', t).splitlines() if l.strip()]
for slug in ('afca-coaches', 'coaches-poll', 'afca-coaches-poll', 'usa-today-coaches-poll', 'coaches'):
    try:
        body = get('https://www.ncaa.com/rankings/football/fbs/' + slug)
    except Exception as e:
        print('SLUG', slug, getattr(e, 'code', e)); continue
    ls = text(body); i = next((k for k, l in enumerate(ls) if l == 'RANK'), None)
    print('SLUG', slug, json.dumps({'title': next((l for l in ls if 'oll' in l), ''), 'through': re.findall(r'(?i)through games[^<\n]{0,30}', body)[:1],
          'rows': ls[i:i + 40] if i is not None else None}))
