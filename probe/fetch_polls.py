"""One-off, read-only (issue #74): record the conference football calendars and audit every completed 2026 FBS game
against school calendars plus conference calendars (what the watcher would use). robots.txt honoured; 1 s pause."""
import base64, gzip, json, sys
from collections import Counter
sys.path.insert(0, 'src'); sys.path.insert(0, '.')
from cfb_analytics import official_feeds as of
report = json.load(open('data/season-2026-report.json'))
members = {c: [t['team'] for t in rows] for c, rows in report['conference_standings'].items()}
fbs = {t['team'] for t in report['rankings']}
games = [g for g in json.load(open('data/cfbd-2026-games.json'))['games'] if g.get('completed') and ({g['home'], g['away']} & fbs)]
r = of.OfficialFeedResearcher(members=members, pause=1.0)
cache = {}
fetch = r.fetch
def cached(url):
    if url not in cache:
        cache[url] = fetch(url)
    return cache[url]
r.fetch = cached
tally, missing, wrong = Counter(), [], []
for g in games:
    rep = r([g], None)[str(g['game_id'])]
    sources = {c['publisher'] for c in rep['claims']}
    conf = sum(1 for s in sources if any(s == v['site'] for v in r.conferences.values()))
    tally[f"{min(len(sources), 3)}+" if len(sources) >= 3 else str(len(sources))] += 1
    tally['with_conference'] += conf > 0
    for c in rep['claims']:
        if (c['home_score'], c['away_score']) != (g['home_score'], g['away_score']):
            wrong.append([g['away'], g['home'], c['publisher'], c['home_score'], c['away_score'], g['home_score'], g['away_score']])
    if not sources:
        missing.append(f"{g['away']} at {g['home']} wk{g['week']}")
print('COVERAGE', json.dumps({'games': len(games), 'by_sources': dict(tally), 'requests': r.requests, 'calendars': len(cache)}))
print('WRONG', json.dumps(wrong))
print('MISSING', json.dumps(missing))
conf = {name: cache.get(info['site'].rstrip('/') + info['ics']) for name, info in r.conferences.items()}
blob = base64.b64encode(gzip.compress(json.dumps(conf, sort_keys=True).encode(), mtime=0)).decode()
for i in range(0, len(blob), 4000):
    print('CONFICS', blob[i:i + 4000])
