"""One-off, read-only: every weekly AP poll page on College Poll Archive, 2016-2026, printed as compact JSON.

Each line 'POLL {...}' holds the poll label and rows (rank, team, Coaches column) for independent verification of
weekly poll coverage. Two-second pause between requests; identifies itself; writes nothing.
"""
import hashlib, html, json, re, time
from urllib.request import Request, urlopen
UA = 'cfb-analytics-research/1.0 (+https://github.com/landrumc16/College-Football-Analytics)'
CPA = 'https://www.collegepollarchive.com/football/ap/seasons.cfm'
def get(url):
    for attempt in range(3):
        try:
            with urlopen(Request(url, headers={'User-Agent': UA}), timeout=30) as r:
                body = r.read().decode('utf-8', 'replace')
            time.sleep(2); return body
        except Exception as e:
            print('RETRY', url, e); time.sleep(5)
    return ''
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
for year in range(2016, 2027):
    season = get(f'{CPA}?seasonid={year}')
    opts = re.findall(r'<option[^>]*value="(\d+)"[^>]*>\s*([^<]*)', season)
    polls = [(v, l.strip()) for v, l in opts if not re.fullmatch(r'\d{4}', l.strip())]
    print('SEASON', json.dumps({'year': year, 'polls': polls}))
    for value, label in polls:
        body = get(f'{CPA}?appollid={value}')
        title, rows = parse(body)
        print('POLL', json.dumps({'year': year, 'id': value, 'label': label, 'title': title,
                                  'sha256': hashlib.sha256(body.encode()).hexdigest(), 'rows': rows}, separators=(',', ':')))
