"""Live test of the free official-feed adapter on today's completed or due FBS games (no API key, no LLM)."""
import json, time
from datetime import datetime, timezone, timedelta
from pathlib import Path
from cfb_analytics import ai_research as ar, official_feeds as of

now = datetime.now(timezone.utc)
report = json.loads(Path('data/season-2026-report.json').read_text())['schedule']
games = json.loads(Path('data/cfbd-2026-games.json').read_text())['games']
sched = ar.research_schedule(report, games)
due = [g for g in sched if g.get('start_date') and not g.get('completed')
       and now - timedelta(hours=14) <= ar._parse(g['start_date']) <= now - timedelta(hours=3)]
researcher = of.OfficialFeedResearcher(pause=0.3)
started = time.monotonic()
reports = researcher(due, now)
out = []
for g in due:
    r = reports[str(g['game_id'])]
    d = ar.verify(g, r)
    out.append({'game': f"{g['away']} at {g['home']}", 'kickoff': g['start_date'], 'decision': d['decision'], 'tier': d.get('tier'),
                'score': f"{g['away']} {d.get('away_score')} - {g['home']} {d.get('home_score')}" if d.get('home_score') is not None else None,
                'official_sources': len(r['claims'])})
print(json.dumps({'checked_at': now.isoformat(), 'games_due': len(due), 'requests': researcher.requests,
                  'seconds': round(time.monotonic() - started, 1),
                  'published': sum(o['decision'] == 'publish' for o in out), 'results': out}, indent=1))
