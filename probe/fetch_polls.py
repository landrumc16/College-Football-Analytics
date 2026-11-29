"""One-off, read-only (issue #74 activation): robots.txt permission and crawl-delay for every calendar URL used."""
import json, sys, urllib.robotparser
sys.path.insert(0, 'src'); sys.path.insert(0, '.')
from cfb_analytics import official_feeds as of
urls = {t: f['site'].rstrip('/') + f['ics'] for t, f in of.load_feeds().items() if f.get('ics')}
urls.update({'conference:' + c: f['site'].rstrip('/') + f['ics'] for c, f in of.load_conferences().items()})
rows, sites = [], {}
for name, url in sorted(urls.items()):
    site = '/'.join(url.split('/')[:3])
    if site not in sites:
        rp = urllib.robotparser.RobotFileParser(site + '/robots.txt')
        try:
            rp.read(); status = 'read'
        except Exception as e:
            rp, status = None, 'unavailable: ' + str(e)[:60]
        sites[site] = (rp, status)
    rp, status = sites[site]
    allowed = True if rp is None else rp.can_fetch(of.USER_AGENT, url)
    delay = rp.crawl_delay(of.USER_AGENT) if rp else None
    rows.append({'source': name, 'allowed': allowed, 'crawl_delay': delay, 'robots': status})
print('ROBOTS', json.dumps({'calendars': len(rows), 'allowed': sum(r['allowed'] for r in rows),
                            'disallowed': [r['source'] for r in rows if not r['allowed']],
                            'crawl_delays': sorted({r['crawl_delay'] for r in rows if r['crawl_delay']}),
                            'robots_unavailable': [r['source'] for r in rows if r['robots'] != 'read']}))
