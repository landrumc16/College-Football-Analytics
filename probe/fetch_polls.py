"""One-off: read public 2026 preseason AP poll pages and print ranking text (no data written)."""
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
raw = get('https://en.wikipedia.org/w/index.php?title=2026_NCAA_Division_I_FBS_football_rankings&action=raw')
i = raw.find('AP Poll'); print(raw[:200]); print(raw[i:i+9000])
s = get('https://fbschedules.com/?s=2026+preseason+AP+poll')
print('FBSEARCH', sorted(set(re.findall(r'href="(https://fbschedules\.com/[^"#]*(?:ap-|preseason)[^"#]*)"', s)))[:40])
for u in sorted(set(re.findall(r'href="(https://fbschedules\.com/[^"#]*2026[^"#]*ap-(?:poll|top)[^"#]*)"', s)))[:2]:
    t = text(get(u)); i = t.find('1. '); print(t[max(0, i-400):i+1500])
