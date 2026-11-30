"""One-off, read-only probe (universal ranking acquisition, Nov 30 2026): robots.txt permission and page content for
candidate AP / Coaches / CFP sources. Fetches only what robots.txt allows for our identified user agent, honours
crawl delays, and saves pages as a run artifact for parser development. No CFBD calls."""
import html, json, os, re, time, urllib.robotparser
from urllib.request import Request, urlopen

UA = 'cfb-analytics-polls/1.0 (+https://github.com/landrumc16/College-Football-Analytics)'
CANDIDATES = {
    'coaches_usatoday': 'https://sportsdata.usatoday.com/ncaa/football/polls/coaches-poll',
    'coaches_cpa_usa': 'https://www.collegepollarchive.com/football/usa/seasons.cfm?seasonid=2026',
    'coaches_cpa_coaches': 'https://www.collegepollarchive.com/football/coaches/seasons.cfm?seasonid=2026',
    'cpa_home': 'https://www.collegepollarchive.com/football/',
    'wiki_rankings': 'https://en.wikipedia.org/wiki/2026_NCAA_Division_I_FBS_football_rankings',
    'wiki_api_rankings': 'https://en.wikipedia.org/w/api.php?action=parse&page=2026_NCAA_Division_I_FBS_football_rankings&prop=wikitext&format=json',
    'coaches_cbs': 'https://www.cbssports.com/college-football/rankings/coaches/',
    'coaches_fox': 'https://www.foxsports.com/college-football/rankings',
    'coaches_sportsref': 'https://www.sports-reference.com/cfb/years/2026-polls.html',
    'coaches_ncaa': 'https://www.ncaa.com/rankings/football/fbs/usa-today-coaches',
    'cfp_official_rankings': 'https://collegefootballplayoff.com/rankings.aspx',
    'cfp_official_nov24': 'https://collegefootballplayoff.com/news/2026/11/24/rankings',
    'cfp_official_home': 'https://collegefootballplayoff.com/',
    'cfp_ncaa': 'https://www.ncaa.com/rankings/football/fbs/college-football-playoff',
    'cfp_wiki': 'https://en.wikipedia.org/wiki/2026%E2%80%9327_College_Football_Playoff',
    'cfp_cbs': 'https://www.cbssports.com/college-football/rankings/cfp/',
    'cfp_cpa': 'https://www.collegepollarchive.com/football/cfp/seasons.cfm?seasonid=2026',
    'ap_cbs': 'https://www.cbssports.com/college-football/rankings/ap/',
    'ncaa_rankings_index': 'https://www.ncaa.com/rankings/football/fbs',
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
