"""One-off: read public 2026 AP/Coaches poll pages and print their ranking text (no data written)."""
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
    body = re.sub(r'(?i)<(br|tr|p|li|h\d|td)[^>]*>', '\n', body)
    t = re.sub(r'[ \t]+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', body)))
    return '\n'.join(l.strip() for l in t.splitlines() if l.strip())
def table(body, n=2600):
    t = text(body); i = t.find('Team (FPV)'); print(t[max(0, i-200):i+n] if i >= 0 else t[:1500])
cpa = 'https://www.collegepollarchive.com'
season = get(cpa + '/football/ap/seasons.cfm?seasonid=2026')
print('OPTIONS', re.findall(r'<option[^>]*value="([^"]*)"[^>]*>\s*([^<]*)', season)[-40:])
print('NAV', sorted(set(re.findall(r'href="(/[^"]*(?:coach|usa|afca)[^"]*)"', season, re.I)))[:30])
for value, label in re.findall(r'<option[^>]*value="([^"]*)"[^>]*>\s*(Preseason)', season):
    u = value if value.startswith('http') else cpa + (value if value.startswith('/') else '/football/ap/seasons.cfm?appollid=' + value)
    table(get(u))
for u in sorted(set(re.findall(r'href="(/[^"]*(?:coach|usa|afca)[^"]*)"', season, re.I)))[:3]:
    page = get(cpa + u); print('COPTIONS', re.findall(r'<option[^>]*value="([^"]*)"[^>]*>\s*([^<]*)', page)[-20:])
fb = get('https://fbschedules.com/college-football-rankings-2026-preseason-coaches-poll-released/')
print('FBLINKS', sorted(set(re.findall(r'href="(https://fbschedules\.com/[^"]*(?:ap-poll|ap-top|preseason)[^"]*)"', fb)))[:30])
for u in sorted(set(re.findall(r'href="(https://fbschedules\.com/[^"]*2026[^"]*(?:ap-poll|ap-top)[^"]*)"', fb)))[:2]:
    t = text(get(u)); i = t.find('1. '); print(t[max(0, i-300):i+1400])
