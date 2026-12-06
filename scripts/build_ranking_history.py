"""Build the historical CFP committee ranking archive and the weekly poll reconciliation (offline replay).

V10-6.2 -> research/archive/polls/cfp-rankings-history.json (2014-2025)
V10-6.1 -> research/archive/polls/weekly-poll-reconciliation.json (residual gaps in weekly-polls.json)

Inputs (all public or retained):
  * SportsDataverse weekly poll files (cfb_poll_analytics_<year>.csv, public GitHub release; SHA-256 recorded);
  * CollegeFootballData rankings acquired by cfb_analytics.ranking_history (research/v10/rankings, after Dec 7).

Rules:
  * A CFP release is accepted only when both sources list the same 25 teams in the same order ("two_source"). A release
    found in one source is "single_source"; different lists are "disputed". Neither is accepted or repaired.
  * A list repeated under a postseason label is recorded as a duplicate label, not as another release.
  * The official committee site cannot be read by this pipeline outside the release-day path (bot protection), and its
    historical release pages are not catalogued, so no release is labelled officially confirmed here.
  * weekly-polls.json is never modified (registered studies hash it). The reconciliation file records, for every
    disputed team-week and single-source week, what the reconciliation source lists; it decides nothing silently.

Usage: python -m scripts.build_ranking_history --sdv-dir DIR [--download]
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import urllib.request
from collections import defaultdict
from pathlib import Path

from cfb_analytics import ranking_history
from scripts.build_weekly_poll_archive import SDV_URL, names
from scripts.reconcile_v5_historical_sources import ROOT, canonical, normalized

POLLS = ROOT / 'research/archive/polls'
CFP_OUT = POLLS / 'cfp-rankings-history.json'
RECON_OUT = POLLS / 'weekly-poll-reconciliation.json'
WEEKLY = POLLS / 'weekly-polls.json'
SEASONS = list(ranking_history.SEASONS)
MIN_ALIGN = 20          # teams in common needed to align a list across sources whose week labels differ


def download(sdv_dir):
    sdv_dir = Path(sdv_dir)
    sdv_dir.mkdir(parents=True, exist_ok=True)
    for year in SEASONS:
        path = sdv_dir / f'cfb_poll_analytics_{year}.csv'
        if not path.exists():
            with urllib.request.urlopen(SDV_URL.format(year=year), timeout=60) as resp:
                path.write_bytes(resp.read())


def sdv_lists(path, poll):
    """{(season_type, week): [(rank, team_id)]} for ranked rows (rank 1-25) of one poll."""
    weeks = defaultdict(list)
    for r in csv.DictReader(path.read_text(encoding='utf-8-sig').splitlines()):
        if r['poll'] == poll and r['rank'] and int(r['rank']) <= 25:
            weeks[(int(r['season_type']), int(r['week']))].append((int(r['rank']), r['team_id']))
    return {k: sorted(v) for k, v in weeks.items()}


def cfbd_lists(acquired, season, poll):
    out = {}
    for kind in ('regular', 'postseason'):
        data = acquired.get((season, kind))
        for w in (data or {}).get('weeks', []):
            rows = w['polls'].get(poll)
            if rows:
                out[(2 if kind == 'regular' else 3, w['week'])] = [(r[0], str(r[2]) if r[2] is not None else None, r[1]) for r in rows]
    return out


def resolver():
    mapping, roster = names()
    by_name = lambda name: roster.get(normalized(canonical(name)), canonical(name))
    return mapping, by_name


def _complete(ranks):
    return ranks == list(range(1, 26))


def compare_cfp(sdv, cfbd, mapping, by_name):
    """(status, differences). Compares by CollegeFootballData/ESPN team id when CFBD supplies ids, else by name."""
    if [r for r, *_ in sdv] != [r for r, *_ in cfbd]:
        return 'disputed', [{'issue': 'rank sequences differ', 'sportsdataverse': [r for r, *_ in sdv],
                             'collegefootballdata': [r for r, *_ in cfbd]}]
    diffs = []
    for (rank, sid), (_, cid, school) in zip(sdv, cfbd):
        same = sid == cid if cid is not None else mapping.get(sid) == by_name(school)
        if not same:
            diffs.append({'rank': rank, 'sportsdataverse': mapping.get(sid, 'id:' + sid), 'collegefootballdata': by_name(school)})
    return ('two_source' if not diffs else 'disputed'), diffs


def build_cfp(sdv_dir, acquired):
    mapping, by_name = resolver()
    seasons, sources, summary = {}, [], defaultdict(int)
    for season in SEASONS:
        path = Path(sdv_dir) / f'cfb_poll_analytics_{season}.csv'
        sources.append({'url': SDV_URL.format(year=season), 'sha256': hashlib.sha256(path.read_bytes()).hexdigest()})
        sdv = sdv_lists(path, 'cfp')
        cfbd = cfbd_lists(acquired, season, 'cfp')
        releases, used = [], set()
        last_regular = None
        for key in sorted(sdv):
            rows = sdv[key]
            if key[0] == 3 and last_regular is not None and rows == last_regular[1]:
                releases.append({'season_type': 'postseason', 'week': key[1], 'status': 'duplicate_label',
                                 'note': f'identical to the regular-season week {last_regular[0][1]} release; not a separate release'})
                summary['duplicate_label'] += 1
                if key in cfbd:
                    used.add(key)
                continue
            if key[0] == 2:
                last_regular = (key, rows)
            match = key if key in cfbd else None
            if match is None:          # week labels can differ between sources: align by content
                ids = {t for _, t in rows}
                best = max(((len(ids & {c for _, c, _ in cfbd[k]}), k) for k in cfbd if k not in used), default=(0, None))
                match = best[1] if best[0] >= MIN_ALIGN else None
            release = {'season_type': 'regular' if key[0] == 2 else 'postseason', 'week': key[1]}
            if match is not None:
                used.add(match)
                status, diffs = compare_cfp(rows, cfbd[match], mapping, by_name)
                release.update(status=status, collegefootballdata_week=list(match))
                if diffs:
                    release['differences'] = diffs
                if status == 'two_source':
                    release['rows'] = [{'rank': r, 'team': by_name(school), 'team_id': cid} for r, cid, school in cfbd[match]]
            else:
                release['status'] = 'single_source'
                release['source'] = 'sportsdataverse'
                release['unresolved_team_ids'] = sorted({t for _, t in rows if t not in mapping})
            if not _complete([r for r, _ in rows]):
                release['incomplete_in_sportsdataverse'] = True
            releases.append(release)
            summary[release['status']] += 1
        for key in sorted(k for k in cfbd if k not in used):
            releases.append({'season_type': 'regular' if key[0] == 2 else 'postseason', 'week': key[1],
                             'status': 'single_source', 'source': 'collegefootballdata'})
            summary['single_source'] += 1
        accepted = sum(r['status'] == 'two_source' for r in releases)
        seasons[str(season)] = {'releases': releases, 'accepted_releases': accepted,
                                'collegefootballdata_acquired': any(s == season for s, _ in acquired)}
    acquired_seasons = sorted({s for s, _ in acquired})
    return {'schema_version': 1, 'requirement': 'V10-6.2', 'first_season': SEASONS[0], 'last_season': SEASONS[-1],
            'policy': 'A CFP committee release is accepted only when SportsDataverse and CollegeFootballData list the same '
                      '25 teams in the same order. Single-source and disputed releases are recorded, never accepted or '
                      'repaired. No release is labelled officially confirmed: the committee site is not readable by this '
                      'pipeline outside the release-day path, and its historical release pages are not catalogued.',
            'independence': 'SportsDataverse and CollegeFootballData are both aggregators that use the same team ids; '
                            'their independence is not established, so agreement is two-source corroboration, not '
                            'official confirmation.',
            'sources': sources + [{'collegefootballdata_seasons_acquired': acquired_seasons,
                                   'path': str(ranking_history.DERIVED.relative_to(ROOT))}],
            'summary': dict(sorted(summary.items())), 'seasons': seasons}


def _align(target, lists, by_name):
    """CollegeFootballData key whose list best matches `target` ({team: rank}), or None."""
    best = max(((len({(by_name(s), r) for r, _, s in rows} & set(target.items())), k) for k, rows in lists.items()), default=(0, None))
    return best[1] if best[0] >= MIN_ALIGN else None


def build_reconciliation(acquired):
    _, by_name = resolver()
    weekly = json.loads(WEEKLY.read_text())
    items, summary = [], defaultdict(int)
    for season in [s for s in SEASONS if str(s) in weekly['seasons']]:
        lists = {p: cfbd_lists(acquired, season, p) for p in ('ap', 'coaches')}
        have = bool(lists['ap'] or lists['coaches'])
        for label, poll in (('AP', 'ap'), ('Coaches', 'coaches')):
            for index, entry in enumerate(weekly['seasons'][str(season)][label]):
                gap = entry['status'] in ('single_source_cpa', 'missing') or entry.get('excluded')
                if not gap:
                    continue
                item = {'season': season, 'poll': label, 'label': entry['label'], 'archive_status': entry['status'],
                        'excluded': entry.get('excluded', [])}
                key = None
                if have:
                    anchor = entry['ranks'] or weekly['seasons'][str(season)]['AP'][index].get('ranks')
                    anchor_lists = lists[poll] if entry['ranks'] else lists['ap']
                    key = _align(anchor or {}, anchor_lists, by_name)
                if key is None:
                    item['status'] = 'awaiting_reconciliation' if not have else 'no_matching_week'
                else:
                    cfbd = {by_name(s): r for r, _, s in lists[poll].get(key, [])}
                    item['collegefootballdata_week'] = list(key)
                    if entry['status'] == 'single_source_cpa':
                        same = cfbd == entry['ranks']
                        item['status'] = 'two_source' if same else 'disputed'
                    elif entry['status'] == 'missing':
                        item['status'] = 'single_source_collegefootballdata' if cfbd else 'no_matching_week'
                    else:
                        item['status'] = 'reconciliation_listed'
                    item['collegefootballdata_ranks'] = {t: cfbd.get(t) for t in entry.get('excluded', [])}
                items.append(item)
                summary[item['status']] += 1
    return {'schema_version': 1, 'requirement': 'V10-6.1',
            'policy': 'Records what the reconciliation source (CollegeFootballData) lists for every residual gap in the '
                      'verified weekly archive. weekly-polls.json is unchanged: a disputed team-week stays unknown there, '
                      'and a CollegeFootballData value is shown here as that source\'s listing, not as a verified rank, '
                      'because its independence from SportsDataverse is not established.',
            'summary': dict(sorted(summary.items())), 'items': items}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('--sdv-dir', required=True)
    ap.add_argument('--download', action='store_true')
    args = ap.parse_args(argv)
    if args.download:
        download(args.sdv_dir)
    acquired = ranking_history.acquired()
    cfp = build_cfp(args.sdv_dir, acquired)
    CFP_OUT.write_text(json.dumps(cfp, indent=1, ensure_ascii=False) + '\n')
    recon = build_reconciliation(acquired)
    RECON_OUT.write_text(json.dumps(recon, indent=1, ensure_ascii=False) + '\n')
    print(json.dumps({'cfp': cfp['summary'], 'reconciliation': recon['summary']}))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
