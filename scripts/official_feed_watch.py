"""Measure official-feed publication timing: poll due games every 3 minutes, log the first final per game."""
import json, sys, time
from datetime import datetime, timezone, timedelta
from pathlib import Path
from cfb_analytics import ai_research as ar, official_feeds as of

until = datetime.fromisoformat(sys.argv[1])
report = json.loads(Path('data/season-2026-report.json').read_text())['schedule']
games = json.loads(Path('data/cfbd-2026-games.json').read_text())['games']
sched = ar.research_schedule(report, games)
first, polls, requests = {}, 0, 0
while datetime.now(timezone.utc) < until:
    now = datetime.now(timezone.utc)
    due = [g for g in sched if g.get('start_date') and not g.get('completed') and str(g['game_id']) not in first
           and now - timedelta(hours=7) <= ar._parse(g['start_date']) <= now - timedelta(minutes=165)]
    if due:
        r = of.OfficialFeedResearcher(pause=0.2)
        reports = r(due, now); requests += r.requests; polls += 1
        for g in due:
            d = ar.verify(g, reports[str(g['game_id'])])
            if d['decision'] == 'publish':
                k = ar._parse(g['start_date'])
                first[str(g['game_id'])] = {'game': f"{g['away']} at {g['home']}", 'kickoff': g['start_date'],
                    'first_final_utc': now.strftime('%H:%M:%S'), 'minutes_after_kickoff': round((now - k).total_seconds() / 60),
                    'score': f"{g['away']} {d['away_score']} - {g['home']} {d['home_score']}", 'tier': d['tier'],
                    'official_sources': len(reports[str(g['game_id'])]['claims'])}
                print('FINAL', json.dumps(first[str(g['game_id'])]), flush=True)
        print(f"{now:%H:%M:%S} poll {polls}: {len(due)} due, {len(first)} final so far, {requests} requests", flush=True)
    time.sleep(180)
print('SUMMARY', json.dumps({'polls': polls, 'requests': requests, 'finals': list(first.values())}, indent=1))
