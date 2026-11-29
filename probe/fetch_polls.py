"""Read-only: NCAA.com Coaches poll page structure around the table (robots-checked, no CFBD, no ESPN)."""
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
for url in ('https://www.ncaa.com/rankings/football/fbs/usa-today-coaches', 'https://www.ncaa.com/rankings/football/fbs/associated-press'):
    body = get(url); ls = text(body)
    i = next((k for k, l in enumerate(ls) if re.match(r'Georgia', l)), None)
    print('NCAA', json.dumps({'url': url, 'sha256': hashlib.sha256(body.encode()).hexdigest(),
        'through': re.findall(r'(?i)through games[^<]{0,30}', body)[:2], 'around': ls[max(0, (i or 0) - 25):(i or 0) + 140]}, separators=(',', ':')))
