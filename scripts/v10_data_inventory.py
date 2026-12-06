"""Version 10 data preparation (DP): inventory and coverage of the historical data already in the repository.

  PYTHONPATH=src python -m scripts.v10_data_inventory      # writes research/v10/data-inventory.json (offline, no requests)

Reads only retained artifacts; it makes no network request and spends no CFBD quota. Every dataset is listed with its
seasons, size, verification status and source restrictions, so studies (M5) and ranking intelligence (M6) start from
known coverage, and the acquisition plan in docs/V10-DATA-PREPARATION.md targets only real gaps. Backfill itself runs
only when `cfb_analytics.intelligence.allow` permits it (outside event windows, never below protected CFBD capacity).
"""
from __future__ import annotations

import glob
import gzip
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'research' / 'v10' / 'data-inventory.json'


def _json(rel):
    path = ROOT / rel
    opener = gzip.open if rel.endswith('.gz') else open
    with opener(path, 'rt') as handle:
        return json.load(handle)


def inventory():
    items = []

    pregame = _json('data/pregame-2026-history.json')
    report = _json('data/season-2026-report.json')
    acc = report.get('prediction_accuracy') or {}
    items.append({'dataset': 'Authentic first-observed pregame forecasts', 'path': 'data/pregame-2026-history.json',
                  'seasons': [2026], 'size': {'games': len(pregame), 'scored_fbs_games': acc.get('games_evaluated'),
                                               'eligible_completed_games': acc.get('eligible_completed_games')},
                  'status': 'authentic (immutable)', 'source': 'own model, first observation',
                  'restrictions': 'never mixed with retrospective replays'})

    records = _json('research/archive/results/team-season-records-2016-2025.json')
    items.append({'dataset': 'FBS team-season records', 'path': 'research/archive/results/team-season-records-2016-2025.json',
                  'seasons': [s['season'] for s in records['seasons']],
                  'size': {'team_seasons': sum(s['team_count'] for s in records['seasons']),
                           'games': sum(s['game_count'] for s in records['seasons'])},
                  'status': records['status'], 'source': 'retained schedule archive', 'restrictions': 'derived results'})

    polls = _json('research/archive/verified/accepted-poll-history.json.gz')
    seasons = sorted({r['season'] for r in polls})
    ranked = Counter((r['season'], r['poll']) for r in polls if r.get('preseason_rank') or r.get('final_rank'))
    items.append({'dataset': 'AP and Coaches preseason/final ranks (accepted)', 'path': 'research/archive/verified/accepted-poll-history.json.gz',
                  'seasons': seasons, 'size': {'rows': len(polls), 'ranked_rows': sum(ranked.values())},
                  'status': 'accepted (verified archive)', 'source': 'sportsdataverse poll analytics (hashed)',
                  'restrictions': 'preseason and final only (weekly history: weekly-polls.json)'})

    manifest = _json('research/archive/polls/manifest.json')
    items.append({'dataset': 'AP and Coaches poll snapshots (preseason and final, by season)', 'path': 'research/archive/polls/',
                  'seasons': [s['season'] for s in manifest['seasons']], 'excluded_seasons': manifest.get('excluded_seasons'),
                  'size': {'seasons': len(manifest['seasons'])}, 'status': manifest['status'],
                  'source': 'sportsdataverse releases (hashed)', 'restrictions': manifest.get('exclusion_reason')})

    weekly = _json('research/archive/polls/weekly-polls.json')
    items.append({'dataset': 'Weekly AP/Coaches archive (verified)', 'path': 'research/archive/polls/weekly-polls.json',
                  'seasons': [int(s) for s in weekly['seasons']], 'size': {'statuses': weekly['summary']},
                  'status': 'two-publisher verified weekly placements (College Poll Archive with SportsDataverse); '
                            'preseason and final from the reviewed archives; 2026 from the poll workflow',
                  'source': 'College Poll Archive, SportsDataverse (hashed), NCAA.com, CFBD',
                  'restrictions': 'disputed team-weeks are unknown, never unranked; facts only, attributed'})

    recon = _json('research/archive/polls/weekly-poll-reconciliation.json')
    items.append({'dataset': 'Weekly poll archive: residual gaps and reconciliation', 'path': 'research/archive/polls/weekly-poll-reconciliation.json',
                  'seasons': sorted({i['season'] for i in recon['items']}), 'size': {'gaps': len(recon['items']), 'statuses': recon['summary']},
                  'status': 'reconciliation listing (weekly-polls.json unchanged)', 'source': 'CollegeFootballData rankings',
                  'restrictions': 'a reconciliation listing is not a verified rank'})

    cfp = sorted(glob.glob(str(ROOT / 'docs/evidence/cfp-publication-*.json')))
    items.append({'dataset': 'CFP committee rankings (2026 official releases)', 'path': 'docs/evidence/cfp-publication-*.json',
                  'seasons': [2026], 'size': {'releases': len(cfp)}, 'status': 'official releases with evidence',
                  'source': 'collegefootballplayoff.com (30 s crawl delay), NCAA.com confirmation',
                  'restrictions': 'facts only, attributed'})

    history = _json('research/archive/polls/cfp-rankings-history.json')
    items.append({'dataset': 'CFP committee rankings 2014-2025 (archive)', 'path': 'research/archive/polls/cfp-rankings-history.json',
                  'seasons': [int(s) for s in history['seasons']], 'size': {'statuses': history['summary'],
                  'accepted_releases': sum(v['accepted_releases'] for v in history['seasons'].values())},
                  'status': 'accepted only when two sources list the same order', 'source': 'SportsDataverse (hashed), CollegeFootballData',
                  'restrictions': 'no release labelled officially confirmed; source independence not established'})

    team_games = sorted(glob.glob(str(ROOT / 'research/v8/team-games/*.json.gz')))
    rows = {Path(p).name.split('.')[0]: len(json.load(gzip.open(p, 'rt'))['rows']) for p in team_games}
    items.append({'dataset': 'Per team-game offense/defense counts (V8)', 'path': 'research/v8/team-games/',
                  'seasons': sorted(int(s) for s in rows), 'size': {'team_games': sum(rows.values()), 'by_season': rows},
                  'status': 'derived from CFBD (receipted)', 'source': 'CFBD games, drives, plays (research/v8/sources-receipt.json)',
                  'restrictions': 'CFBD raw data never redistributed; derived aggregates only'})

    market = _json('web/public/v7-team-market-history.json')
    items.append({'dataset': 'Closing spreads and totals (V7)', 'path': 'web/public/v7-team-market-history.json',
                  'seasons': market['seasons'], 'size': {'games': sum(v.get('archive_games', 0) for v in market['coverage'].values()
                                                                      if isinstance(v, dict))},
                  'status': 'derived market archive', 'source': 'CFBD lines',
                  'restrictions': 'derived only; betting lines shown only on team and game pages'})

    recruiting = _json('web/public/v34-recruiting-research.json')
    items.append({'dataset': 'Recruiting classes vs results (V3.4)', 'path': 'web/public/v34-recruiting-research.json',
                  'seasons': [], 'size': {'joined_team_seasons': recruiting.get('joined_team_seasons')},
                  'status': 'research-only', 'source': 'CFBD recruiting teams', 'restrictions': 'derived only'})

    gaps = [
        {'requirement': 'V10-6.1', 'gap': 'Weekly AP/Coaches archive 2016-2026 is two-publisher verified (built Dec 1); 2025 '
                                         'preseason ingested from the cross-checked archive. Residual: disputed Coaches team-weeks '
                                         'and the December 20, 2020 week (AP single-source, Coaches missing)',
         'plan': 'List the reconciliation source for each residual gap (cfb_analytics.ranking_history, after Selection Sunday, '
                 'background budget); the verified archive itself is not altered',
         'cost': {'cfbd_calls': 'shared with V10-6.2 (same responses)', 'requests': 0}},
        {'requirement': 'V10-6.2', 'gap': 'CFP rankings 2014-2025 are single-source (SportsDataverse) until reconciled',
         'plan': 'CollegeFootballData rankings per season (cfb_analytics.ranking_history) compared with SportsDataverse '
                 '(scripts/build_ranking_history.py). The official committee site is behind bot protection for automated '
                 'clients and its historical release pages are not catalogued, so official confirmation is not attempted',
         'cost': {'cfbd_calls': '14 (12 regular seasons, 2014 and 2020 postseason)', 'requests': '12 public SportsDataverse files'}},
        {'requirement': 'V10-6.6', 'gap': 'Opponent-adjusted season aggregates for studies are not materialized',
         'plan': 'Compute from the existing V8 team-game counts 2016-2026 (offline; no new acquisition)',
         'cost': {'cfbd_calls': 0, 'requests': 0}},
        {'requirement': 'V10-7.5', 'gap': 'No verified head-coach history dataset',
         'plan': 'CFBD coaches endpoint (one call per season) within the background budget; official announcements going forward',
         'cost': {'cfbd_calls': 'about 11', 'requests': 0}},
        {'requirement': 'V10-7.3/7.4', 'gap': 'Returning production and transfers are research inputs only',
         'plan': 'CFBD returning production and portal data per season within the background budget; coverage tables',
         'cost': {'cfbd_calls': 'about 22', 'requests': 0}},
        {'requirement': 'V10-7.1/7.2', 'gap': 'Starting quarterbacks and official availability are not recorded',
         'plan': 'Official announcements only (announcement discovery); post-game starters only where an official source names them. Passing attempts alone never establish a starter.',
         'cost': {'cfbd_calls': 0, 'requests': 'within announcement discovery'}},
    ]
    return {'schema_version': 1, 'generated_by': 'scripts/v10_data_inventory.py', 'datasets': items, 'gaps': gaps,
            'background_cfbd_budget_per_month': 150}


def main():
    doc = inventory()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(doc, indent=1) + '\n')
    for d in doc['datasets']:
        print(f"{d['dataset']}: seasons {d['seasons'][0] if d['seasons'] else '-'}-{d['seasons'][-1] if d['seasons'] else '-'}; {d['status']}")
    print(f"{len(doc['gaps'])} gaps with acquisition plans")


if __name__ == '__main__':
    main()
