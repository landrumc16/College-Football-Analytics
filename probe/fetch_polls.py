"""Read-only: run the free AP acquisition (feature/free-poll-sources) live; prints the verified poll or the reason."""
import json, sys
sys.path.insert(0, '.'); sys.path.insert(0, 'src')
from scripts.reconcile_v5_historical_sources import canonical
from cfb_analytics import poll_sources as ps
games = json.load(open('data/cfbd-2026-games.json'))['games']
known = {t['team'] for t in json.load(open('data/season-2026-report.json'))['rankings']}
f = ps.Fetcher()
try:
    found = ps.acquire_ap(games, ps.resolver(canonical, known), fetch=f.get)
    print('VERIFIED', json.dumps({k: v for k, v in found['evidence'].items() if k != 'rows'}), 'requests', f.requests)
    print('ROWS', json.dumps(found['rows']))
except Exception as e:
    print('NOT_VERIFIED', type(e).__name__, e, 'requests', f.requests)
