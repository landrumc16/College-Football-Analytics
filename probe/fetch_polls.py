"""One-off, read-only probe (universal ranking acquisition, Nov 30 2026): robots.txt permission and page content for
candidate AP / Coaches / CFP sources. Fetches only what robots.txt allows for our identified user agent, honours
crawl delays, and saves pages as a run artifact for parser development. No CFBD calls."""
import html, json, os, re, time, urllib.robotparser
from urllib.request import Request, urlopen

UA = 'cfb-analytics-polls/1.0 (+https://github.com/landrumc16/College-Football-Analytics)'
CANDIDATES = {
    'usat_story_polls': 'https://www.usatoday.com/sports/ncaaf/polls/',
    'usat_coaches': 'https://www.usatoday.com/sports/ncaaf/polls/coaches-poll/',
    'usat_sportsdata_root': 'https://sportsdata.usatoday.com/ncaa/football/polls',
    'usat_sportsdata_alt': 'https://sportsdata.usatoday.com/football/ncaaf/polls/coaches-poll',
    'yahoo_polls': 'https://sports.yahoo.com/college-football/polls/',
    'fox_coaches': 'https://www.foxsports.com/college-football/rankings?poll=coaches',
    'nbc_rankings': 'https://www.nbcsports.com/college-football/rankings',
    'si_rankings': 'https://www.si.com/college/college-football/rankings',
    'cbs_cfp_alt': 'https://www.cbssports.com/college-football/rankings/college-football-playoff/',
    'cfp_rankings_new': 'https://collegefootballplayoff.com/rankings',
    'cfp_wkxwk': 'https://collegefootballplayoff.com/sports/2026/8/9/wk-x-wk-rankings.aspx',
}
os.makedirs('probe-out', exist_ok=True)
robots, last = {}, {}

def text_of(page):
    page = re.sub(r'(?is)<(script|style)[^>]*>.*?</\1>', ' ', page)
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', page))).strip()

for name, url in CANDIDATES.items():
    site = '/'.join(url.split('/')[:3])
    row = {'source': name, 'url': url}
    if site not in robots:
        rp = urllib.robotparser.RobotFileParser(site + '/robots.txt')
        try:
            rp.read(); robots[site] = (rp, 'read')
        except Exception as e:
            robots[site] = (None, 'unavailable: ' + str(e)[:80])
    rp, status = robots[site]
    row['robots'] = status
    if rp is None:
        row['allowed'] = 'unknown (robots unreadable): not fetched'
        print('PROBE', json.dumps(row)); continue
    row['allowed'] = rp.can_fetch(UA, url)
    delay = max(3, rp.crawl_delay(UA) or 0)
    row['crawl_delay'] = rp.crawl_delay(UA)
    if not row['allowed']:
        print('PROBE', json.dumps(row)); continue
    if site in last:
        time.sleep(max(0, last[site] + delay - time.monotonic()))
    try:
        with urlopen(Request(url, headers={'User-Agent': UA}), timeout=30) as r:
            body = r.read(4_000_000).decode('utf-8', 'replace'); row['status'] = r.status
    except Exception as e:
        row['status'] = 'error: ' + str(e)[:100]; body = ''
    last[site] = time.monotonic()
    open(f'probe-out/{name}.html', 'w').write(body)
    t = text_of(body)
    row['bytes'] = len(body)
    row['title'] = (re.search(r'(?is)<title>(.*?)</title>', body) or [None, ''])[1].strip()[:120]
    for key in ('Coaches', 'Through', 'Week 15', 'Week 14', 'December', 'November 30', 'Nov. 30', 'Rankings', 'Georgia'):
        i = t.find(key)
        if i >= 0:
            row['at_' + key] = t[max(0, i - 80): i + 220]
    if name == 'cpa_home':
        row['links'] = sorted(set(re.findall(r'href="(/football/[^"]+)"', body)))[:80]
    print('PROBE', json.dumps(row))

# ---- second pass: compact extracts ----
for name in CANDIDATES:
    try:
        page = open(f'probe-out/{name}.html').read()
    except OSError:
        continue
    rows = []
    for tr in re.findall(r'(?is)<tr[^>]*>(.*?)</tr>', page):
        cells = [text_of(c) for c in re.findall(r'(?is)<t[dh][^>]*>(.*?)</t[dh]>', tr)]
        if cells:
            rows.append(cells)
    t = text_of(page)
    i = t.find('Coaches')
    print('EXTRACT', name, json.dumps({'tables_rows': rows[:28], 'coaches_ctx': t[max(0, i-100): i+600] if i >= 0 else None,
                                       'through': (re.search(r'(?i)(Through Games|Updated|Released|Week \d+)[^|]{0,60}', t) or [None])[0]}))
