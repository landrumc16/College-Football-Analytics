"""One-off, read-only: print the UTEP and Northern Illinois football calendar entries around Nov 28 (issue #74)."""
import re
from urllib.request import Request, urlopen
UA = 'cfb-analytics-results/1.0 (+https://github.com/landrumc16/College-Football-Analytics)'
for url in ('https://niuhuskies.com/calendar.ashx/calendar.ics?sport_id=2', 'https://utepminers.com/calendar.ashx/calendar.ics?sport_id=2'):
    try:
        body = urlopen(Request(url, headers={'User-Agent': UA}), timeout=30).read().decode('utf-8', 'replace')
    except Exception as e:
        print('FAILED', url, e); continue
    body = re.sub(r'\r?\n[ \t]', '', body)
    print('#####', url, len(body))
    for ev in body.split('BEGIN:VEVENT')[1:]:
        if '202611' in ev and ('UTEP' in ev or 'Northern Illinois' in ev or 'NIU' in ev):
            print('\n'.join(l for l in ev.splitlines() if l.split(':')[0].split(';')[0] in ('DTSTART', 'SUMMARY', 'DESCRIPTION', 'LOCATION'))[:900])
            print('---')
