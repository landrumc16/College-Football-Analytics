"""Read-only: current AP poll on NCAA.com (and College Poll Archive) with full rows, points and page hashes."""
import hashlib, json, sys
from datetime import datetime, timezone
sys.path.insert(0, '.'); sys.path.insert(0, 'src')
from cfb_analytics import poll_sources as ps
f = ps.Fetcher()
page = f.get(ps.NCAA_AP); n = ps.parse_ncaa(page)
print('NCAA_EVIDENCE', json.dumps({'url': ps.NCAA_AP, 'retrieved_at': datetime.now(timezone.utc).isoformat(timespec='seconds'),
      'sha256': hashlib.sha256(page.encode()).hexdigest(), 'through': n['through'].isoformat(), 'rows': n['rows']}))
c = ps.parse_cpa(f.get(ps.CPA_AP + '?seasonid=2026'))
print('CPA_STATE', c['released'], c['polls'][-1], c['rows'][:2])
