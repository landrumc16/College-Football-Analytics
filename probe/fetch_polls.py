"""One-off, read-only alias audit (issue #74): for every completed 2026 FBS game, does each school's own calendar
event match the opponent names we use? Prints unmatched events so missing aliases can be added. ~110 requests."""
import json, sys, time
from datetime import timedelta
sys.path.insert(0, 'src')
from cfb_analytics import official_feeds as of
from cfb_analytics import ai_research as ar
feeds = of.load_feeds()
games = [g for g in json.load(open('data/cfbd-2026-games.json'))['games'] if g.get('completed')]
r = of.OfficialFeedResearcher(feeds, pause=1.0)
stats = {'teams': 0, 'checked': 0, 'matched': 0, 'final_matched': 0, 'unmatched': 0}
for team, feed in sorted(feeds.items()):
    if not feed.get('ics'):
        continue
    url = feed['site'].rstrip('/') + feed['ics']
    try:
        ics = r.fetch(url)
    except Exception as e:
        print('FETCH_FAIL', team, e); continue
    stats['teams'] += 1
    events = of.parse_ics(ics)
    for g in games:
        if team not in (g['home'], g['away']):
            continue
        opp = g['away'] if team == g['home'] else g['home']
        names = [opp] + feeds.get(opp, {}).get('aliases', [])
        stats['checked'] += 1
        found = of.result_from_ics(ics, g, team, names)
        if found is not None:
            stats['matched'] += 1
            stats['final_matched'] += found['status'] == 'final'
            continue
        kickoff = ar._parse(g['start_date'])
        near = [e for e in events if (t := of._ics_time(e.get('DTSTART', ''))) and abs(t - kickoff) <= timedelta(hours=36)]
        stats['unmatched'] += 1
        print('UNMATCHED', json.dumps({'team': team, 'opponent': opp, 'week': g['week'],
                                       'event': near[0].get('SUMMARY', '')[:140] if near else None}))
print('STATS', json.dumps(stats))
