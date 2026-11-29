"""Build the verified weekly AP and Coaches poll archive, 2016 through the current season (offline replay).

Inputs (all retained or public):
  * SportsDataverse weekly poll files (cfb_poll_analytics_<year>.csv, public GitHub release; hashes recorded).
  * College Poll Archive weekly AP pages, extracted once by a read-only probe into
    research/archive/polls/cpa-weekly-ap.json (AP ranks plus each listed team's Coaches Poll position).
  * The existing two-source verified preseason and final polls (research/archive/verified/independent-polls.json),
    the two-source 2026 preseason archive, and the latest official 2026 poll snapshot.

Rules:
  * A weekly placement is verified when both publishers agree. A team whose placement the sources dispute is
    recorded in that week's `excluded` list: its rank that week is unknown and must never be read as unranked.
  * A week a source does not cover is recorded with status `missing` and no ranks; it is skipped, not unranked.
  * Ties are preserved exactly as published.

Usage: python -m scripts.build_weekly_poll_archive --sdv-dir DIR [--cpa-log probe.log]
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
from collections import defaultdict
from pathlib import Path

from scripts.reconcile_v5_historical_sources import ROOT, canonical, normalized, read

POLLS = ROOT / 'research/archive/polls'
CPA_PATH = POLLS / 'cpa-weekly-ap.json'
OUT = POLLS / 'weekly-polls.json'
SDV_URL = 'https://github.com/sportsdataverse/sportsdataverse-data/releases/download/cfb_poll_analytics/cfb_poll_analytics_{year}.csv'
CPA_URL = 'https://www.collegepollarchive.com/football/ap/seasons.cfm?appollid={id}'
FIRST, CURRENT = 2016, 2026
# CFBD/ESPN team ids not in the reviewed identity mapping, resolved by aligning each id's weekly ranks with College
# Poll Archive's named lists (every id resolved unanimously except single-week tie artifacts).
EXTRA_IDS = {'103': 'Boston College', '120': 'Maryland', '150': 'Duke', '167': 'New Mexico',
             '202': 'Tulsa', '218': 'Temple', '2459': 'Northern Illinois', '25': 'California', '2509': 'Purdue',
             '2636': 'UTSA', '2649': 'Toledo', '276': 'Marshall', '5': 'UAB'}


def cpa_from_log(log_path):
    polls = defaultdict(list)
    for line in Path(log_path).read_text().splitlines():
        if line.startswith('POLL '):
            d = json.loads(line[5:])
            polls[str(d['year'])].append({'id': d['id'], 'label': d['label'], 'page_sha256': d['sha256'], 'rows': d['rows']})
    return {'source': 'College Poll Archive weekly AP pages', 'retrieved_by': 'https://github.com/landrumc16/College-Football-Analytics/actions/runs/46203287139',
            'columns': ['rank (RV = others receiving votes)', 'team', 'Coaches Poll position shown on the page'], 'seasons': polls}


def names():
    roster = {}
    mapping = {k: canonical(v) for k, v in read(ROOT / 'research/v5-national-identity-candidates.json')['mapping'].items()}
    mapping.update(EXTRA_IDS)
    cards = read(ROOT / 'web/public/v5-program-report-cards.json')
    for team in [p['team'] for p in cards['programs']] + list(mapping.values()):
        roster[normalized(team)] = team
    return mapping, roster


def sdv_weeks(path, mapping):
    weeks = defaultdict(lambda: defaultdict(dict))
    for r in csv.DictReader(path.read_text(encoding='utf-8-sig').splitlines()):
        if r['poll'] in ('ap', 'coaches') and r['rank'] and int(r['rank']) <= 25:
            weeks[r['poll']][(int(r['season_type']), int(r['week']))][mapping.get(r['team_id'], 'id:' + r['team_id'])] = int(r['rank'])
    return weeks


def compare(primary, check):
    """Teams whose placement differs between sources (both directions); None when check is unavailable."""
    disputed = {t for t, rk in check.items() if primary.get(t) != rk}
    by_rank = defaultdict(set)
    for t, rk in check.items():
        by_rank[rk].add(t)
    disputed |= {t for t, rk in primary.items() if t not in check and rk in by_rank and t not in by_rank[rk]}
    return disputed


def build(sdv_dir, cpa):
    mapping, roster = names()
    resolve = lambda name: roster.get(normalized(canonical(name)), canonical(name))
    independent = {(s['season'], s['phase'], s['poll']): {resolve(r['team']): r['rank'] for r in s['rows']}
                   for s in read(ROOT / 'research/archive/verified/independent-polls.json')['snapshots']}
    pre26 = read(POLLS / 'poll-2026-preseason.json')
    for label in ('AP', 'Coaches'):
        independent[(CURRENT, 'preseason', label.lower())] = {resolve(r['team']): r['rank'] for r in pre26['polls'][label]['rows']}
    seasons, sources, summary = {}, [], defaultdict(int)
    for year in range(FIRST, CURRENT + 1):
        path = Path(sdv_dir) / f'cfb_poll_analytics_{year}.csv'
        sources.append({'url': SDV_URL.format(year=year), 'sha256': hashlib.sha256(path.read_bytes()).hexdigest()})
        sdv = sdv_weeks(path, mapping)
        keys = sorted(sdv['ap'])
        used = set()
        season = {'AP': [], 'Coaches': []}
        cpa_polls = cpa['seasons'][str(year)]
        for index, page in enumerate(cpa_polls):
            ap_page = {resolve(r[1]): int(r[0]) for r in page['rows'] if r[0] != 'RV'}
            cp_page = {resolve(r[1]): int(r[2]) for r in page['rows'] if r[2].isdigit()}
            phase = 'preseason' if index == 0 else 'final' if page['label'] == 'Final' else 'week'
            # Align by content: the SDV week whose AP ranks agree with this page (week numbering differs by season).
            best = max(((len(set(ap_page.items()) & set(sdv['ap'][k].items())), k) for k in keys if k not in used), default=(0, None))
            key = best[1] if best[0] >= 20 else None
            if key:
                used.add(key)
            for label, poll in (('AP', 'ap'), ('Coaches', 'coaches')):
                verified = independent.get((year, phase, poll)) if phase != 'week' else None
                primary = sdv[poll].get(key) if key else None
                check = ap_page if poll == 'ap' else cp_page
                week = {'index': index, 'label': page['label'], 'cpa_poll': CPA_URL.format(id=page['id'])}
                if verified is not None:
                    # Preseason/final: the reviewed two-source archive is authoritative.
                    week.update(status='verified_archive', ranks=verified, excluded=[])
                    if primary is not None:
                        week['sdv_agrees'] = primary == verified
                elif primary is not None and (len(ap_page) >= 24 or poll == 'coaches'):
                    disputed = compare(primary, check)
                    week.update(status='two_source', ranks={t: r for t, r in primary.items() if t not in disputed},
                                excluded=sorted(disputed))
                    week['unconfirmed'] = sorted(t for t in primary if t not in check and t not in disputed)
                elif poll == 'ap' and len(ap_page) == 25 and primary is None:
                    week.update(status='single_source_cpa', ranks=ap_page, excluded=[])
                else:
                    week.update(status='missing', ranks=None, excluded=[])
                season[label].append(week)
                summary[week['status']] += 1
                summary['excluded_team_weeks'] += len(week['excluded'])
        if year == CURRENT:
            latest = read(ROOT / 'data/poll-2026-snapshot.json')
            for label, key in (('AP', 'ap_top25'), ('Coaches', 'coaches_top25')):
                append_latest(season[label], latest, key, resolve)
        seasons[str(year)] = season
    return {'schema_version': 1, 'first_season': FIRST, 'current_season': CURRENT,
            'policy': 'Weekly placements verified by two publishers; disputed team-weeks excluded (unknown, never unranked); '
                      'missing weeks skipped; preseason and final from the reviewed two-source archives.',
            'sources': sources + [{'url': 'https://www.collegepollarchive.com/football/ap/seasons.cfm', 'extract': str(CPA_PATH.relative_to(ROOT))}],
            'summary': dict(summary), 'seasons': seasons}


def append_latest(weeks, snapshot, key, resolve=lambda n: canonical(n)):
    """Add the latest official poll (CFBD snapshot) as the newest week if it is not already the newest week."""
    ranks = {resolve(r['team']): r['rank'] for r in snapshot[key]}
    week_no = snapshot['poll_weeks'][key]
    newest = next((w for w in reversed(weeks) if w['ranks']), None)
    if newest and newest['ranks'] == ranks:
        newest.setdefault('cfbd_week', week_no)
        return False
    weeks.append({'index': len(weeks), 'label': f'Week {week_no}', 'cfbd_week': week_no, 'status': 'official_latest',
                  'ranks': ranks, 'excluded': [], 'source': 'https://api.collegefootballdata.com/rankings?year=2026&seasonType=regular'})
    return True


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--sdv-dir', required=True)
    ap.add_argument('--cpa-log')
    args = ap.parse_args()
    if args.cpa_log:
        CPA_PATH.write_text(json.dumps(cpa_from_log(args.cpa_log), indent=1, sort_keys=True) + '\n')
    archive = build(args.sdv_dir, read(CPA_PATH))
    OUT.write_text(json.dumps(archive, indent=1, sort_keys=True) + '\n')
    print(json.dumps(archive['summary']))


if __name__ == '__main__':
    main()
