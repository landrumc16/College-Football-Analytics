"""One-off, read-only (Nov 30, 2026): terms-of-use review for the permitted ranking sources. Fetches each publisher's
terms page (robots.txt checked) and prints the clauses about automated access, scraping and reuse."""
import html, json, re, time, urllib.robotparser
from urllib.request import Request, urlopen
UA = 'cfb-analytics-polls/1.0 (+https://github.com/landrumc16/College-Football-Analytics)'
PAGES = {
    'cbs_terms': 'https://www.paramount.com/terms-of-use',
    'cbs_terms_alt': 'https://www.cbssports.com/terms-of-use/',
    'ncaa_terms': 'https://www.ncaa.com/tos',
    'ncaa_terms_alt': 'https://www.ncaa.com/terms-of-service',
    'cpa_about': 'https://www.collegepollarchive.com/about.cfm',
    'cpa_terms': 'https://www.collegepollarchive.com/terms.cfm',
    'cfp_terms': 'https://collegefootballplayoff.com/terms-of-service',
    'cfp_terms_alt': 'https://collegefootballplayoff.com/sports/2015/2/10/terms.aspx',
}
KEYS = r'(robot|spider|scrap|crawl|automat|data min|harvest|extract|bot\b|commercial|non-?commercial|reproduc|redistribut|personal use)'
def text(p):
    p = re.sub(r'(?is)<(script|style)[^>]*>.*?</\1>', ' ', p)
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', p))).strip()
for name, url in PAGES.items():
    site = '/'.join(url.split('/')[:3]); rp = urllib.robotparser.RobotFileParser(site + '/robots.txt')
    try: rp.read(); allowed = rp.can_fetch(UA, url)
    except Exception as e: allowed = f'robots unreadable: {e}'
    row = {'page': name, 'url': url, 'robots_allowed': allowed}
    if allowed is True:
        try:
            with urlopen(Request(url, headers={'User-Agent': UA}), timeout=30) as r:
                t = text(r.read(3_000_000).decode('utf-8', 'replace')); row['status'] = r.status; row['chars'] = len(t)
                row['title'] = t[:100]
                sents = re.split(r'(?<=[.;])\s+', t)
                row['clauses'] = [s[:400] for s in sents if re.search(KEYS, s, re.I)][:14]
        except Exception as e:
            row['status'] = 'error: ' + str(e)[:100]
        time.sleep(5)
    print('TERMS', json.dumps(row))
