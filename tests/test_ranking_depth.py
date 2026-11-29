"""Ranking depth, consistency and expectation measures from the verified weekly poll archive."""
import copy
import json

import pytest

from cfb_analytics import ranking_depth as rd
from cfb_analytics.v5_program_hype import hype_measurements
from cfb_analytics.v5_program_report_card import letter_grade
from scripts import build_ranking_depth as depth_cli
from scripts import build_weekly_poll_archive as weekly
from scripts.reconcile_v5_historical_sources import canonical, read

ARCHIVE = read(weekly.OUT)
CPA = read(weekly.CPA_PATH)
PUBLISHED = read(depth_cli.PUBLISHED)


def test_every_season_and_poll_is_covered_and_verified():
    assert sorted(ARCHIVE['seasons']) == [str(y) for y in range(2016, 2027)]
    allowed = {'two_source', 'verified_archive', 'single_source_cpa', 'missing', 'official_latest'}
    for year, season in ARCHIVE['seasons'].items():
        for poll in ('AP', 'Coaches'):
            weeks = season[poll]
            assert len(weeks) >= 13 and weeks[0]['status'] == 'verified_archive'      # preseason from reviewed archive
            assert {w['status'] for w in weeks} <= allowed
            for w in weeks:
                if w['ranks'] is not None:
                    assert all(1 <= r <= 25 for r in w['ranks'].values())
                    assert not any(t.startswith('id:') for t in w['ranks'])
                    assert not set(w['excluded']) & set(w['ranks'])                  # disputed never published
            if int(year) < 2026:
                assert weeks[-1]['label'] == 'Final' and weeks[-1]['status'] == 'verified_archive'
    assert ARCHIVE['summary']['missing'] == 1 and ARCHIVE['summary']['single_source_cpa'] == 1


def test_weekly_ap_placements_agree_with_the_independent_archive_pages():
    """Offline replay of the two-source check: every two-source AP week equals College Poll Archive's page."""
    checked = 0
    for year, season in ARCHIVE['seasons'].items():
        for week, page in zip(season['AP'], CPA['seasons'][year]):
            if week['status'] != 'two_source':
                continue
            page_ranks = {canonical(r[1]): int(r[0]) for r in page['rows'] if r[0] != 'RV'}
            for team, rank in week['ranks'].items():
                if team in week.get('unconfirmed', []):
                    continue                                    # page row not parseable; single-source, flagged
                assert rd_norm(page_ranks).get(rd_norm_name(team)) == rank, (year, week['label'], team)
                checked += 1
    assert checked > 3800                              # 155 two-source AP weeks x 25 places
    unconfirmed = sum(len(w.get('unconfirmed', [])) for s in ARCHIVE['seasons'].values() for w in s['AP'])
    assert unconfirmed <= 2


def rd_norm_name(name):
    from scripts.reconcile_v5_historical_sources import normalized
    return normalized(name)


def rd_norm(ranks):
    return {rd_norm_name(t): r for t, r in ranks.items()}


def _season(weeks):
    return {'first_season': 2016, 'seasons': {'2016': {'AP': weeks, 'Coaches': copy.deepcopy(weeks)}}}


def test_missing_and_disputed_weeks_are_never_unranked():
    weeks = [{'ranks': {'A': 10}, 'excluded': []}, {'ranks': None, 'excluded': []},
             {'ranks': {'B': 1}, 'excluded': ['A']}, {'ranks': {'A': 12}, 'excluded': []}]
    m, rows = rd.program_poll_metrics(_season(weeks), 'A', 'AP', [2016])
    assert m['weeks'] == 2 and m['weeks_ranked'] == 2 and m['pct_weeks_ranked'] == 1
    assert m['exits'] == m['entries'] == 0 and m['volatility'] == 2
    assert rows == [[2016, 10, 12, 10, 12, 2, 2]]


def test_depth_counts_extremes_churn_and_elite_tiers():
    ranks = [3, 6, None, 22, 4]
    weeks = [{'ranks': ({'A': r} if r else {}), 'excluded': []} for r in ranks]
    m, _ = rd.program_poll_metrics(_season(weeks), 'A', 'AP', [2016])
    assert (m['top5'], m['top10'], m['top25'], m['weeks']) == (2, 3, 4, 5)
    assert m['best'] == [3, 2016] and m['worst'] == [22, 2016]
    assert (m['entries'], m['exits']) == (1, 1)
    assert m['elite_seasons'] == 1 and m['elite_met'] == 1          # preseason No. 3 finishing No. 4: same tier
    assert m['movement'] == -1


def test_movement_reproduces_the_existing_hype_values():
    polls = read(weekly.ROOT / 'research/archive/verified/accepted-poll-history.json.gz')
    hype = hype_measurements(polls, reviewed=True)
    programs = PUBLISHED['views']['completed']['programs']
    for team, h in hype.items():
        if team not in programs:
            continue
        p = programs[team]
        assert (p['AP']['movement'] + p['Coaches']['movement']) / 20 == pytest.approx(h['value']), team


def test_expectation_does_not_penalize_elite_programs():
    archive = {'first_season': 2016, 'seasons': {}}
    for y in range(2016, 2019):
        weeks = [{'ranks': {'Elite': 1, 'Other': 2, 'Riser': 20, 'Faller': 6, 'Steady': 7}, 'excluded': []},
                 {'ranks': {'Elite': 3, 'Other': 15, 'Riser': 9, 'Steady': 8}, 'excluded': []}]
        archive['seasons'][str(y)] = {'AP': weeks, 'Coaches': copy.deepcopy(weeks)}
    teams = ['Elite', 'Other', 'Riser', 'Faller', 'Steady', 'Never']
    result = rd.build(archive, teams, completed_through=2018, current_season=2018,
                      letter_grade=letter_grade, graded=set(teams))
    g = {t: p.get('grades', {}) for t, p in result['views']['completed']['programs'].items()}
    # Preseason No. 1 finishing No. 3 beats what top-5 starts usually achieve: positive, not a ceiling penalty.
    assert g['Elite']['expectation']['value'] > 0 > g['Other']['expectation']['value']
    assert g['Faller']['expectation']['value'] < 0 < g['Steady']['expectation']['value']
    assert g['Elite']['expectation']['grade'] != 'F'
    assert 'expectation' not in g['Never']                         # no preseason rankings: N/A, not a low grade
    assert g['Never']['standing']['value'] == 0


def test_published_file_replays_and_covers_focus_programs():
    archive = read(weekly.OUT)
    cards = read(weekly.ROOT / 'web/public/v5-program-report-cards.json')
    graded = {p['team'] for p in cards['programs'] if p['categories']['hype']['score'] is not None}
    rebuilt = rd.build(archive, [p['team'] for p in cards['programs']], completed_through=2025, current_season=2026,
                       letter_grade=letter_grade, graded=graded)
    assert json.loads(json.dumps(rebuilt['views'])) == PUBLISHED['views']
    for view in ('completed', 'current'):
        for team in depth_cli.FOCUS:
            entry = PUBLISHED['views'][view]['programs'][team]
            assert 'standing' in entry['grades'] and entry['AP']['seasons'] == PUBLISHED['views'][view]['period'][1] - 2015
    tech = {r[0]: r for r in PUBLISHED['views']['current']['programs']['Texas Tech']['rows']['AP']}
    assert tech[2025][1:3] == [23, 7] and tech[2026][1] == 12
    ev = PUBLISHED['evaluation']['completed']
    assert ev['hype_vs_standing_preseason_ranked_programs'] < 0 < ev['expectation_vs_standing']


def test_latest_official_poll_is_appended_once():
    season = copy.deepcopy(ARCHIVE['seasons']['2026']['AP'])
    snapshot = read(weekly.ROOT / 'data/poll-2026-snapshot.json')
    assert weekly.append_latest(season, snapshot, 'ap_top25') is False          # already the newest week
    newer = copy.deepcopy(snapshot)
    newer['poll_weeks']['ap_top25'] += 1
    newer['ap_top25'][0], newer['ap_top25'][1] = newer['ap_top25'][1], newer['ap_top25'][0]
    newer['ap_top25'][0]['rank'], newer['ap_top25'][1]['rank'] = 1, 2
    assert weekly.append_latest(season, newer, 'ap_top25') is True
    assert season[-1]['status'] == 'official_latest' and weekly.append_latest(season, newer, 'ap_top25') is False
