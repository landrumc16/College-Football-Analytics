"""Replay the bounded V5 independent-source review entirely offline.

Original research inputs remain unchanged. Only corroborated records enter the
accepted snapshot; disputed scores and 2020 season totals remain explicit.
"""
from __future__ import annotations

import csv
import gzip
import hashlib
import json
import re
import unicodedata
from collections import defaultdict
from datetime import datetime
from pathlib import Path

from cfb_analytics.v4_team_season_records import team_season_records
from cfb_analytics.v5_program_report_card_pipeline import assemble_report_cards
from scripts.fetch_v5_historical_polls import valid_top25

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = ROOT / 'research/archive/verified'
SOURCE = 'https://github.com/landrumc16/College-Football-Analytics/tree/v5-development/research/archive/verified'
ALIASES = {
    'Miami': 'Miami (FL)', 'Mississippi': 'Ole Miss', 'App State': 'Appalachian State',
    'UL Monroe': 'ULM', 'Sam Houston': 'Sam Houston State',
    'Army West Point': 'Army', 'FIU': 'Florida International',
    'Fla. Atlantic': 'Florida Atlantic', 'Ga. Southern': 'Georgia Southern',
    'Middle Tenn.': 'Middle Tennessee', 'NIU': 'Northern Illinois',
    'South Fla.': 'South Florida', 'Southern California': 'USC',
    'Southern Miss.': 'Southern Miss', 'Western Ky.': 'Western Kentucky',
    'Central Mich.': 'Central Michigan', 'Eastern Mich.': 'Eastern Michigan',
    'Western Mich.': 'Western Michigan', 'North Carolina St.': 'NC State',
    'Appalachian St.': 'Appalachian State', 'Louisiana-Lafayette': 'Louisiana',
    'La.-Monroe': 'ULM', 'Connecticut': 'UConn', 'Hawaii': "Hawai'i",
}


def read(path):
    return json.loads(gzip.decompress(path.read_bytes()) if path.suffix == '.gz' else path.read_text())


def write(path, value):
    raw = (json.dumps(value, indent=2, sort_keys=True) + '\n').encode()
    if path.suffix == '.gz':
        path.write_bytes(gzip.compress(raw, mtime=0))
    else:
        path.write_bytes(raw)


def canonical(name):
    return ALIASES.get(name, name)


def normalized(name):
    return re.sub('[^a-z0-9]', '', unicodedata.normalize('NFKD', name).encode('ascii', 'ignore').decode().lower())


def ncaa_inputs():
    report = read(ROOT / 'data/season-2026-report.json')
    historical = read(ROOT / 'research/archive/results/team-season-records-2016-2025.json')
    names = {canonical(t['team']) for s in historical['seasons'] for t in s['teams']} | {r['team'] for r in report['rankings']}
    lookup = {normalized(t): t for t in names}

    def resolve(name):
        name = canonical(name)
        if name.endswith(' St.'):
            name = name[:-4] + ' State'
        return lookup.get(normalized(name))

    def rows(year, dataset):
        path = ARCHIVE / 'ncaa' / f'ncaa_mfb_{dataset}_{year}.csv.gz'
        return list(csv.DictReader(gzip.decompress(path.read_bytes()).decode('utf-8-sig').splitlines()))

    rosters, schedules = {}, {}
    for year in range(2016, 2027):
        teams = rows(year, 'teams')
        fbs = {r['team_id']: resolve(r['team_name']) for r in teams if r['division'] == '11'}
        if any(t is None for t in fbs.values()) or len(set(fbs.values())) != len(fbs):
            raise ValueError(f'{year}: unresolved or duplicate FBS identities')
        rosters[year] = fbs
        if year <= 2025:
            schedules[year] = rows(year, 'schedule')
    return rosters, schedules, resolve


def reconcile():
    # Check retained source bytes before interpreting them.
    inventory = read(ARCHIVE / 'ncaa/inventory.json')
    for item in inventory['seasons']:
        if hashlib.sha256((ARCHIVE / 'ncaa' / item['path']).read_bytes()).hexdigest() != item['sha256']:
            raise ValueError('NCAA source hash mismatch: ' + item['path'])
    rosters, schedules, resolve = ncaa_inputs()
    games = json.loads(gzip.decompress((ARCHIVE / 'espn-games.json.gz').read_bytes()))
    original = read(ROOT / 'research/archive/results/team-season-records-2016-2025.json')
    accepted_seasons, season_exceptions, score_exceptions, game_counts = [], [], [], []
    for season in original['seasons']:
        year = season['season']
        # Reproduce the retained summary using the actual retained game inputs.
        replay = team_season_records(games[str(year)], year)
        expected = {canonical(r['team']): (r['fbs_wins'], r['fbs_losses']) for r in season['teams']}
        actual = {r['team']: (r['fbs_wins'], r['fbs_losses']) for r in replay['teams']}
        if actual != expected:
            raise ValueError(f'{year}: retained season totals differ from source games')
        fbs = rosters[year]
        totals = {t: [0, 0] for t in fbs.values() if t in expected}
        seen = set()
        game_index = defaultdict(set)
        for r in schedules[year]:
            if not r['team_score'].isdigit() or not r['opponent_score'].isdigit():
                continue  # Cancellations and unplayed fixtures have no result.
            team, opponent = fbs.get(r['team_id']), fbs.get(r['opponent_id'])
            if not team or not opponent or opponent not in expected or team not in totals:
                continue
            key = (r['team_id'], r['contest_id'] or r['date'] + '-' + r['opponent_id'])
            if key in seen:
                raise ValueError(f'{year}: duplicate NCAA team-contest')
            seen.add(key)
            us, them = int(r['team_score']), int(r['opponent_score'])
            if us == them:
                raise ValueError('Unexpected tied modern game')
            totals[team][0 if us > them else 1] += 1
            pair = tuple(sorted((team, opponent)))
            score = tuple(sorted(((team, us), (opponent, them))))
            day = datetime.strptime(r['date'], '%m/%d/%Y').date()
            game_index[pair].add((score, day))
        accepted = []
        for team, counts in sorted(expected.items()):
            if totals.get(team) == list(counts):
                accepted.append({'team': team, 'fbs_wins': counts[0], 'fbs_losses': counts[1]})
            else:
                season_exceptions.append({'season': year, 'team': team, 'espn': list(counts), 'ncaa': totals.get(team), 'disposition': 'exclude disputed team-season; 2020 excluded from trajectories'})
        matched = 0
        for g in games[str(year)]:
            if not g['fbs_game']:
                continue
            pair = tuple(sorted((g['home'], g['away'])))
            score = tuple(sorted(((g['home'], g['home_score']), (g['away'], g['away_score']))))
            day = datetime.fromisoformat(g['kickoff'].replace('Z', '+00:00')).date()
            candidates = [(s, d) for s, d in game_index[pair] if abs((d - day).days) <= 1]
            if any(s == score for s, _ in candidates):
                matched += 1
            else:
                score_exceptions.append({'season': year, 'game_id': g['game_id'], 'espn': dict(score), 'ncaa': [dict(s) for s, _ in candidates], 'disposition': 'exact score excluded from verified cohort; season win/loss totals independently corroborated'})
        game_counts.append({'season': year, 'matching_fbs_game_scores': matched, 'eligible_fbs_games': sum(g['fbs_game'] for g in games[str(year)])})
        accepted_seasons.append({'season': year, 'teams': accepted})
    # Compare all 40 snapshots, including complete ranked membership, not anchors.
    mapping = {k: canonical(v) for k, v in read(ROOT / 'research/v5-national-identity-candidates.json')['mapping'].items()}
    independent = read(ARCHIVE / 'independent-polls.json')
    poll_history = []
    primary_rosters = {s['season']: {canonical(r['team']) for r in s['teams']} for s in original['seasons']}
    full_history = set.intersection(*(set(rosters[y].values()) & (primary_rosters[y] if y != 2020 else set(rosters[y].values())) for y in range(2016, 2026)))
    for year in range(2016, 2026):
        primary = read(ROOT / f'research/archive/polls/poll-snapshots-{year}.json')
        for poll, label in [('ap', 'AP'), ('coaches', 'Coaches')]:
            ranks = {}
            for phase in ['preseason', 'final']:
                left = {mapping[str(r['team_id'])]: r['rank'] for r in primary['snapshots'][f'{poll}_{phase}']}
                right = next(p for p in independent['snapshots'] if (p['season'], p['phase'], p['poll']) == (year, phase, poll))
                rows = right['rows']
                if not valid_top25([r['rank'] for r in rows], [r['team'] for r in rows]):
                    raise ValueError(f'{year} {poll} {phase}: invalid independent top 25')
                if left != {r['team']: r['rank'] for r in rows}:
                    raise ValueError(f'{year} {poll} {phase}: independent poll mismatch')
                ranks[phase] = left
            for team in sorted(full_history):
                poll_history.append({'team': team, 'season': year, 'poll': label, 'preseason_rank': ranks['preseason'].get(team), 'final_rank': ranks['final'].get(team), 'source': primary['source_url'] if year != 2025 else '; '.join(primary['preseason_provenance'][poll]['source_urls'] + [primary['source_url']]), 'source_sha256': primary['source_sha256']})
    report = read(ROOT / 'data/season-2026-report.json')
    eligible = sorted(rosters[2026].values())
    if set(eligible) != {r['team'] for r in report['rankings']}:
        raise ValueError('Current incumbent roster differs from independent NCAA FBS roster')
    records = {'seasons': accepted_seasons}
    cards = assemble_report_cards(poll_rows=poll_history, season_records=records,
        current_rankings=report['rankings'], eligible_fbs=eligible,
        as_of=report['retrieved_at'], latest_completed_season=2025,
        poll_reviewed=True, results_reviewed=True, strength_reviewed=True,
        strength_source='https://github.com/landrumc16/College-Football-Analytics/blob/v5-development/data/season-2026-report.json', results_source=SOURCE)
    cards['publication_status'] = 'complete'
    cards['historical_period'] = [2016, 2025]
    cards['eligible_fbs_source'] = 'https://github.com/sportsdataverse/sportsdataverse-data/releases/download/ncaa_mfb_teams/ncaa_mfb_teams_2026.csv.gz'
    from cfb_analytics.v5_program_trajectory import trajectory_measurements
    trajectory = trajectory_measurements(records, latest_completed_season=2025, source=SOURCE, source_reviewed=True)
    for card in cards['programs']:
        team = card['team']
        card['trajectory'] = trajectory.get(team)
        card['hype'] = hype_counts(poll_history, team, 10)
    cards['sources'] = [SOURCE, cards['eligible_fbs_source']]
    add_current_season(cards, poll_history, records, report, eligible, full_history)
    summary = {'schema_version': 1, 'policy': 'two independent sources; exception review only',
        'poll_snapshots_compared': 40, 'ranked_placements_compared': 1000,
        'accepted_team_seasons': sum(len(s['teams']) for s in accepted_seasons),
        'season_exceptions': season_exceptions, 'score_exceptions': score_exceptions,
        'game_coverage': game_counts, 'coverage': cards['coverage'],
        'excluded_from_trajectory': [2020], 'identity_mapping_version': 1}
    return records, poll_history, cards, summary


def hype_counts(poll_history, team, seasons):
    """Season counts per poll; published only when every season is covered (the same rule as the grade)."""
    counts = {}
    for poll in ['AP', 'Coaches']:
        rows = [r for r in poll_history if r['team'] == team and r['poll'] == poll]
        if len(rows) == seasons:
            counts[poll] = {
                'seasons': seasons, 'preseason_top25': sum(r['preseason_rank'] is not None for r in rows),
                'retained_top25': sum(r['preseason_rank'] is not None and r['final_rank'] is not None for r in rows),
                'dropped_out': sum(r['preseason_rank'] is not None and r['final_rank'] is None for r in rows),
                'entered_top25': sum(r['preseason_rank'] is None and r['final_rank'] is not None for r in rows),
                'ranked_to_ranked_movement': sum(r['preseason_rank']-r['final_rank'] for r in rows if r['preseason_rank'] is not None and r['final_rank'] is not None),
            }
    return counts


CURRENT_SEASON = 2026
PRESEASON_2026 = ROOT / 'research/archive/polls/poll-2026-preseason.json'
FINAL_2026 = ROOT / 'research/archive/polls/poll-snapshots-2026.json'
# CFBD's week-1 polls, recorded by poll_refresh.capture_preseason: cited only for a poll that agrees on every rank.
PRESEASON_2026_CFBD = ROOT / 'research/archive/polls/poll-2026-preseason-cfbd.json'
LATEST_POLLS = ROOT / 'data/poll-2026-snapshot.json'
LATEST_POLLS_SOURCE = 'https://api.collegefootballdata.com/rankings?year=2026&seasonType=regular'
REPORT_SOURCE = 'https://github.com/landrumc16/College-Football-Analytics/blob/main/data/season-2026-report.json'


def _top25(rows, eligible, label):
    ranks = {canonical(r['team']): r['rank'] for r in rows}
    if not valid_top25(list(ranks.values()), list(ranks)):
        raise ValueError(f'{label}: invalid top 25')
    unknown = set(ranks) - set(eligible)
    if unknown:
        raise ValueError(f'{label}: teams outside the FBS roster {sorted(unknown)}')
    return ranks


def current_season_polls(eligible):
    """2026 preseason (two-source archive) and season-ending ranks.

    Until official final polls are archived, the latest official regular-season AP and Coaches polls stand in as
    provisional season-ending ranks; they are labelled provisional and never written into the historical archive.
    """
    archive = read(PRESEASON_2026)
    if archive['season'] != CURRENT_SEASON or archive['status'] != 'two_source_verified':
        raise ValueError('2026 preseason polls require a two-source verified archive')
    preseason = {label: _top25(archive['polls'][label]['rows'], eligible, f'2026 {label} preseason') for label in ('AP', 'Coaches')}
    if FINAL_2026.exists():
        final = read(FINAL_2026)['snapshots']
        ending = {'AP': final['ap_final'], 'Coaches': final['coaches_final']}
        status, latest = 'final', {label: {'week': 'final'} for label in ending}
        ending_source, digest_path = read(FINAL_2026)['source_url'], FINAL_2026
    else:
        snapshot = read(LATEST_POLLS)
        if snapshot['season'] != CURRENT_SEASON:
            raise ValueError('Latest poll snapshot is not the 2026 season')
        ending = {'AP': snapshot['ap_top25'], 'Coaches': snapshot['coaches_top25']}
        status = 'provisional'
        latest = {label: {'week': snapshot['poll_weeks'][key], 'retrieved_at': snapshot['retrieved_at']}
                  for label, key in (('AP', 'ap_top25'), ('Coaches', 'coaches_top25'))}
        ending_source, digest_path = LATEST_POLLS_SOURCE, LATEST_POLLS
    ending = {label: _top25(rows, eligible, f'2026 {label} {status}') for label, rows in ending.items()}
    digest = hashlib.sha256(PRESEASON_2026.read_bytes() + digest_path.read_bytes()).hexdigest()
    corroboration = read(PRESEASON_2026_CFBD) if PRESEASON_2026_CFBD.exists() else {'polls': {}}
    if corroboration['polls']:
        digest = hashlib.sha256(digest.encode() + PRESEASON_2026_CFBD.read_bytes()).hexdigest()
    def preseason_sources(label):
        urls = [s['url'] for s in archive['polls'][label]['sources']]
        agreed = (corroboration['polls'].get(label) or {}).get('agrees_with_archive') is True
        return urls + [corroboration['source_url']] if agreed else urls
    meta = {'season': CURRENT_SEASON, 'status': status, 'hype_period': [2016, CURRENT_SEASON],
            'preseason': {label: {'released': archive['polls'][label]['released'],
                                  'sources': preseason_sources(label)} for label in ('AP', 'Coaches')},
            'season_ending': latest, 'season_ending_source': ending_source}
    # Reporting-period labels shown above the tables (data, not page code).
    meta['labels'] = {'completed': f'Completed seasons 2016–{CURRENT_SEASON - 1}.',
                      'current': f'Seasons 2016–{CURRENT_SEASON}.' if status == 'final' else
                      f"Seasons 2016–{CURRENT_SEASON}; {CURRENT_SEASON} is provisional, using the latest AP and Coaches polls "
                      f"(week {latest['AP']['week']}) until final polls are released."}
    return preseason, ending, meta, digest


def current_season_records(report, eligible):
    """Provisional 2026 FBS-versus-FBS records from the published season results (completed games only)."""
    eligible = set(eligible)
    totals = {}
    for g in report['schedule']:
        if not g.get('completed') or g['home'] not in eligible or g['away'] not in eligible:
            continue
        if g['home_score'] == g['away_score']:
            raise ValueError('Unexpected tied modern game')
        home_won = g['home_score'] > g['away_score']
        for team, won in ((g['home'], home_won), (g['away'], not home_won)):
            totals.setdefault(team, [0, 0])[0 if won else 1] += 1
    return {'season': CURRENT_SEASON, 'teams': [{'team': t, 'fbs_wins': w, 'fbs_losses': l} for t, (w, l) in sorted(totals.items())]}


def add_current_season(cards, poll_history, records, report, eligible, full_history):
    """Add the default 'including 2026' view beside the unchanged completed-season grades.

    Same methods, same peer universe and the same grading as the completed view; only the season range differs.
    """
    from cfb_analytics.v5_program_hype import hype_measurements
    from cfb_analytics.v5_program_report_card import build_report_cards
    from cfb_analytics.v5_program_trajectory import trajectory_measurements
    preseason, ending, meta, digest = current_season_polls(eligible)
    source = '; '.join(meta['preseason']['AP']['sources'] + meta['preseason']['Coaches']['sources'] + [meta['season_ending_source']])
    rows = [{'team': team, 'season': CURRENT_SEASON, 'poll': label, 'preseason_rank': preseason[label].get(team),
             'final_rank': ending[label].get(team), 'source': source, 'source_sha256': digest}
            for team in sorted(set(full_history) & set(eligible)) for label in ('AP', 'Coaches')]
    history = poll_history + rows
    hype = hype_measurements(history, seasons=range(2016, CURRENT_SEASON + 1), reviewed=True)
    with_current = {'seasons': records['seasons'] + [current_season_records(report, eligible)]}
    trajectory = trajectory_measurements(with_current, latest_completed_season=CURRENT_SEASON,
                                         source=SOURCE + '; ' + REPORT_SOURCE, source_reviewed=True)
    strength = {r['team']: {'value': r['rating'], 'source': REPORT_SOURCE, 'verified': True} for r in report['rankings']}
    measurements = {team: {k: v[team] for k, v in (('hype', hype), ('trajectory', trajectory), ('strength', strength)) if team in v}
                    for team in eligible}
    graded = build_report_cards(measurements, eligible_fbs=eligible, as_of=cards['as_of'], minimum_coverage=cards['minimum_coverage'])
    by_team = {p['team']: p for p in graded['programs']}
    for card in cards['programs']:
        team = card['team']
        current = by_team[team]
        card['current'] = {'categories': current['categories'], 'overall_score': current['overall_score'],
                           'overall_grade': current['overall_grade'], 'trajectory': trajectory.get(team),
                           'hype': hype_counts(history, team, CURRENT_SEASON - 2015)}
    meta['trajectory_latest_season'] = CURRENT_SEASON
    meta['records_as_of'] = report['retrieved_at']
    meta['coverage'] = graded['coverage']
    cards['current_season'] = meta


def main():
    records, polls, cards, summary = reconcile()
    write(ARCHIVE / 'accepted-team-seasons.json', records)
    write(ARCHIVE / 'accepted-poll-history.json.gz', polls)
    write(ARCHIVE / 'comparison.json', summary)
    write(ROOT / 'web/public/v5-program-report-cards.json', cards)
    by_year = {s['season']: {r['team']: r for r in s['teams']} for s in records['seasons']}
    results = []
    eligible = {p['team'] for p in cards['programs']}
    for team in sorted({r['team'] for s in records['seasons'] for r in s['teams']} & eligible):
        windows = {}
        for span in [3, 5, 10]:
            years = [y for y in range(2026-span, 2026) if y != 2020]
            if all(team in by_year[y] for y in years):
                wins = sum(by_year[y][team]['fbs_wins'] for y in years)
                losses = sum(by_year[y][team]['fbs_losses'] for y in years)
                windows[str(span)] = {'wins': wins, 'losses': losses, 'win_pct': wins/(wins+losses), 'seasons': years}
        results.append({'team': team, 'windows': windows})
    write(ROOT / 'web/public/v5-historical-results.json', {
        'schema_version': 1, 'status': 'independently_corroborated_results',
        'source_review_attested': True, 'national_grades_available': False,
        'latest_completed_season': 2025, 'excluded_seasons': [2020],
        'source': SOURCE, 'programs': results})
    print(json.dumps({k: summary[k] for k in ['accepted_team_seasons', 'poll_snapshots_compared', 'coverage']}))


if __name__ == '__main__':
    main()
