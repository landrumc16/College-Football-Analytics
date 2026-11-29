"""Read-only: current AP and Coaches polls from free sources already used by this project (no CFBD call).

ESPN's public site API (already used by the event watcher) and College Poll Archive (the weekly poll archive's
second source). Checks robots.txt first, identifies itself, pauses between requests, writes nothing.
"""
import hashlib, html, json, re, time, urllib.robotparser
from urllib.request import Request, urlopen
UA = 'cfb-analytics-research/1.0 (+https://github.com/landrumc16/College-Football-Analytics)'
def get(url):
    for attempt in range(3):
        try:
            with urlopen(Request(url, headers={'User-Agent': UA}), timeout=30) as r:
                body = r.read().decode('utf-8', 'replace')
            time.sleep(2); return body
        except Exception as e:
            print('RETRY', url, e); time.sleep(5)
    return ''
def allowed(url):
    from urllib.parse import urlsplit
    p = urlsplit(url); rp = urllib.robotparser.RobotFileParser(f'{p.scheme}://{p.netloc}/robots.txt')
    try: rp.read()
    except Exception as e: return f'robots unreadable: {e}'
    return rp.can_fetch(UA, url)
ESPN = 'https://site.api.espn.com/apis/site/v2/sports/football/college-football/rankings'
print('ROBOTS', json.dumps({'espn': allowed(ESPN), 'cpa': allowed('https://www.collegepollarchive.com/football/ap/seasons.cfm?seasonid=2026')}))
body = get(ESPN)
d = json.loads(body) if body else {}
for r in d.get('rankings', []):
    rows = [[x.get('current'), (x.get('team') or {}).get('location'), (x.get('team') or {}).get('nickname'), x.get('points'),
             x.get('firstPlaceVotes'), x.get('recordSummary')] for x in r.get('ranks', [])]
    print('ESPN', json.dumps({'name': r.get('name'), 'short': r.get('shortName'), 'type': r.get('type'),
          'occurrence': (r.get('occurrence') or {}).get('displayValue'), 'date': r.get('date'), 'lastUpdated': r.get('lastUpdated'),
          'headline': r.get('headline'), 'rows': rows, 'sha256': hashlib.sha256(body.encode()).hexdigest()}, separators=(',', ':')))
def lines(body):
    body = re.sub(r'(?is)<(script|style).*?</\1>', ' ', body)
    body = re.sub(r'(?i)<(br|tr|p|li|h\d|td|th)[^>]*>', '\n', body)
    t = html.unescape(re.sub(r'<[^>]+>', ' ', body))
    return [l.strip() for l in re.sub(r'[ \t]+', ' ', t).splitlines() if l.strip()]
def parse(body):
    ls = lines(body)
    if 'Team (FPV)' not in ls: return None, []
    i = ls.index('Team (FPV)'); title = next((l for l in reversed(ls[:i]) if 'Poll' in l), '')
    j = i
    while ls[j] != 'Last Week' and j < i + 12: j += 1
    hdr = ls[i - 1:j]; has_cfp = 'CFP' in hdr; k = j + 1; rows = []
    while k + 8 < len(ls) and (re.fullmatch(r'\d+', ls[k]) or ls[k] == 'RV') and ls[k + 1] == '<':
        rank, team, cp = ls[k], re.sub(r'\s*\(\d+\)$', '', ls[k + 3]), ls[k + 7]
        rows.append([rank, team, cp.lstrip('*')])
        k += 8 + (1 if has_cfp else 0) + 1
    return title, rows
CPA = 'https://www.collegepollarchive.com/football/ap/seasons.cfm'
season = get(f'{CPA}?seasonid=2026')
opts = re.findall(r'<option[^>]*value="(\d+)"[^>]*>\s*([^<]*)', season)
polls = [(v, l.strip()) for v, l in opts if not re.fullmatch(r'\d{4}', l.strip())]
print('CPA_SEASON', json.dumps(polls[-4:]))
for value, label in polls[-2:]:
    page = get(f'{CPA}?appollid={value}')
    title, rows = parse(page)
    print('CPA', json.dumps({'id': value, 'label': label, 'title': title, 'rows': rows,
                             'sha256': hashlib.sha256(page.encode()).hexdigest()}, separators=(',', ':')))
