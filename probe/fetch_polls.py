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
ap = get('https://www.ncaa.com/rankings/football/fbs/associated-press')
links = sorted(set(re.findall(r'href="([^"]*rankings[^"]*)"', ap)))
print('LINKS', json.dumps(links[:60]))
links = [re.sub(r'^https://www\.ncaa\.com', '', l) for l in links if 'football' in l]
for path in links:
    if 'coach' not in path: continue
    body = get('https://www.ncaa.com' + path); ls = text(body)
    i = next((k for k, l in enumerate(ls) if l == 'RANK'), None)
    print('COACHES', json.dumps({'path': path, 'sha256': hashlib.sha256(body.encode()).hexdigest(),
        'through': re.findall(r'(?i)through games[^<\n]{0,30}', body)[:2], 'rows': ls[i:i + 135] if i is not None else ls[100:160]}, separators=(',', ':')))
