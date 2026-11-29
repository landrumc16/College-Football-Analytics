"""Read-only: capture the current NCAA.com AP page and College Poll Archive AP pages as test fixtures (robots-checked,
10-second crawl delay for College Poll Archive). Prints gzip+base64 bodies; writes nothing."""
import base64, gzip, hashlib, re, time, urllib.robotparser
from urllib.request import Request, urlopen
UA = 'cfb-analytics-research/1.0 (+https://github.com/landrumc16/College-Football-Analytics)'
def get(url, pause):
    site = '/'.join(url.split('/')[:3]); rp = urllib.robotparser.RobotFileParser(site + '/robots.txt'); rp.read()
    assert rp.can_fetch(UA, url), url
    with urlopen(Request(url, headers={'User-Agent': UA}), timeout=30) as r:
        body = r.read()
    time.sleep(pause); return body
def dump(name, body):
    print('FIXTURE', name, hashlib.sha256(body).hexdigest(), base64.b64encode(gzip.compress(body, 9, mtime=0)).decode())
dump('ncaa-ap.html', get('https://www.ncaa.com/rankings/football/fbs/associated-press', 3))
season = get('https://www.collegepollarchive.com/football/ap/seasons.cfm?seasonid=2026', 10)
dump('cpa-season-2026.html', season)
last = re.findall(r'<option[^>]*value="(\d+)"[^>]*>\s*([A-Z][a-z]+ \d+)', season.decode('utf-8', 'replace'))[-1][0]
dump('cpa-ap-latest.html', get(f'https://www.collegepollarchive.com/football/ap/seasons.cfm?appollid={last}', 10))
