"""Read-only: which AP publisher shows which week (robots-checked via poll_sources.Fetcher)."""
import json, sys
sys.path.insert(0, '.'); sys.path.insert(0, 'src')
from cfb_analytics import poll_sources as ps
f = ps.Fetcher()
n = ps.parse_ncaa(f.get(ps.NCAA_AP)); c = ps.parse_cpa(f.get(ps.CPA_AP + '?seasonid=2026'))
print('NCAA', n['through'], n['rows'][:3]); print('CPA', c['released'], c['rows'][:3], c['polls'][-2:])
