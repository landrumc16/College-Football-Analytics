"""Read-only: find the 2026 Coaches Poll on the AFCA site and College Poll Archive (robots-checked)."""
import hashlib, html, json, re, time, urllib.robotparser
from urllib.parse import urlsplit, urljoin
from urllib.request import Request, urlopen
UA = 'cfb-analytics-research/1.0 (+https://github.com/landrumc16/College-Football-Analytics)'
RP = {}
def allowed(url):
    p = urlsplit(url); site = f'{p.scheme}://{p.netloc}'
    if site not in RP:
        rp = urllib.robotparser.RobotFileParser(site + '/robots.txt')
        try: rp.read()
        except Exception: rp = None
        RP[site] = rp
        print('ROBOTS', site, None if rp is None else (rp.disallow_all, rp.crawl_delay(UA)))
    return RP[site] is None or RP[site].can_fetch(UA, url)
def get(url, pause=10):
    if not allowed(url): print('DISALLOWED', url); return ''
    try:
        with urlopen(Request(url, headers={'User-Agent': UA}), timeout=30) as r:
            body = r.read().decode('utf-8', 'replace')
    except Exception as e:
        print('ERR', url, getattr(e, 'code', e)); body = ''
    time.sleep(pause); return body
def text(body):
    body = re.sub(r'(?is)<(script|style|noscript).*?</\1>', ' ', body)
    body = re.sub(r'(?i)<(br|tr|p|li|h\d|td|th|div)[^>]*>', '\n', body)
    t = html.unescape(re.sub(r'<[^>]+>', ' ', body))
    return [l.strip() for l in re.sub(r'[ \t]+', ' ', t).splitlines() if l.strip()]
home = get('https://www.collegepollarchive.com/football/')
print('CPA_LINKS', json.dumps(sorted(set(l for l in re.findall(r'href="([^"]+)"', home) if 'coach' in l.lower() or 'poll' in l.lower()))[:40]))
for url in ('https://www.afca.com/', 'https://www.afca.com/polls/'):
    body = get(url, 3)
    print('AFCA', url, len(body), json.dumps(sorted(set(l for l in re.findall(r'href="([^"]+)"', body) if 'poll' in l.lower() or 'rank' in l.lower()))[:30]))
