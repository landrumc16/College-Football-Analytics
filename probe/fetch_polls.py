"""One-off, read-only live dry run (Nov 30, 2026): the universal ranking acquisition release candidate against the live
permitted sources, with no CFBD key and no writes. Prints what would be published."""
import json, os, sys
from datetime import datetime, timezone
sys.path.insert(0, 'src'); sys.path.insert(0, '.')
assert not os.environ.get('CFBD_API_KEY')
from scripts.reconcile_v5_historical_sources import canonical
from cfb_analytics import poll_sources as ps, cfp_publish, cfp_selections, poll_refresh
games = json.load(open('data/cfbd-2026-games.json'))['games']
results = json.load(open('web/public/fast-results.json'))['events']
known = {t['team'] for t in json.load(open('data/season-2026-report.json'))['rankings']}
resolve = ps.resolver(canonical, {g[s] for g in games for s in ('home', 'away')}, known)
now = datetime.now(timezone.utc)
fetcher = ps.Fetcher()
expected = poll_refresh.expected_poll_week(now, {'games': games})
for system in ('ap', 'coaches'):
    try:
        f = ps.acquire(system, games, resolve, fetch=fetcher.get, now=now, expected=expected, results=results)
        print('LIVE', system, json.dumps({'week': f['week'], 'verification': f['verification'], 'publisher': f['publisher'],
              'confirmed_by': f['confirmed_by'], 'top8': [r['team'] for r in f['rows'][:8]],
              'sources': [(s['publisher'], s['week']) for s in f['evidence']['sources']], 'unavailable': f['evidence']['unavailable']}))
    except Exception as e:
        print('LIVE', system, 'FAILED', type(e).__name__, str(e)[:300])
snap = {'cfp_published_at': '2026-11-17', 'cfp_week': 12, 'cfp_source': 'https://collegefootballplayoff.com/news/2026/11/17/rankings'}
updated, evidence, message = cfp_publish.run(now, snap, known, fetch=fetcher.get, games=games, results=results, resolve=resolve)
print('LIVE cfp', message)
if updated:
    print('LIVE cfp-top8', [r['team'] for r in updated['cfp_top25'][:8]], updated['cfp_verification'],
          [(s['publisher'], s['week']) for s in evidence['acquisition']['sources']])
print('LIVE selections', cfp_selections.run(now, {'cfp_published_at': '2026-11-24', 'cfp_top25': []}, resolve, fetcher.get)[1])
print('LIVE requests', fetcher.requests, 'CFBD calls 0 (no key present)')
