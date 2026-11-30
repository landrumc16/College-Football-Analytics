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
CARDS = read(weekly.ROOT / 'web/public/v5-program-report-cards.json')
FULL = depth_cli.compute(read(weekly.OUT), CARDS)            # raw measures, rebuilt offline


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
    programs = FULL['views']['completed']['programs']
    for team, h in hype.items():
        if team not in programs:
            continue
        p = programs[team]
        assert (p['AP']['movement'] + p['Coaches']['movement']) / 20 == pytest.approx(h['value']), team


def test_expectation_does_not_penalize_elite_programs():
    archive = {'first_season': 2016, 'seasons': {}}
    for y in range(2016, 2019):
        weeks = [{'ranks': {'Elite': 1, 'Other': 2, 'Riser': 20, 'Faller': 6, 'Steady': 7}, 'excluded': []},
                 {'ranks': {'Elite': 3, 'Other': 15, 'Riser': 9, 'Steady': 8, 'Climber': 9}, 'excluded': []}]
        archive['seasons'][str(y)] = {'AP': weeks, 'Coaches': copy.deepcopy(weeks)}
    teams = ['Elite', 'Other', 'Riser', 'Faller', 'Steady', 'Climber', 'Never']
    result = rd.build(archive, teams, completed_through=2018, current_season=2018,
                      letter_grade=letter_grade, graded=set(teams))
    g = {t: p.get('grades', {}) for t, p in result['views']['completed']['programs'].items()}
    # Preseason No. 1 finishing No. 3 beats what top-5 starts usually achieve: positive, not a ceiling penalty.
    assert g['Elite']['expectation']['value'] > 0 > g['Other']['expectation']['value']
    assert g['Faller']['expectation']['value'] < 0 < g['Steady']['expectation']['value']
    assert g['Elite']['expectation']['grade'] != 'F'
    # Began unranked and finished No. 9: credited 26 - 9 = 17 places a season; staying unranked is neutral (0).
    assert g['Climber']['expectation']['value'] == pytest.approx(17) and g['Climber']['expectation']['grade'] == 'A+'
    assert g['Never']['expectation']['value'] == 0 and g['Never']['standing']['value'] == 0


def test_published_file_replays_and_covers_focus_programs():
    published = PUBLISHED
    if published.get('update_pending'):
        # Older analytics beside a newer verified poll (derived_freshness): only with the matching snapshot marker,
        # and the file must otherwise be exactly the one built from the retained archive.
        from cfb_analytics import derived_freshness
        from scripts.reconcile_v5_historical_sources import LATEST_POLLS
        assert read(LATEST_POLLS).get('derived_analytics') == published['update_pending']
        published = derived_freshness.unmark_depth(published)
    assert json.loads(json.dumps(depth_cli.published(FULL))) == published
    for view in ('completed', 'current'):
        for team in depth_cli.FOCUS:
            entry = FULL['views'][view]['programs'][team]
            assert {'standing', 'expectation'} <= set(entry['grades'])
            assert entry['AP']['seasons'] == FULL['views'][view]['period'][1] - 2015
            assert set(PUBLISHED['views'][view]['programs'][team]['show']) == {'AP', 'Coaches'}
    tech = {r[0]: r for r in FULL['views']['current']['programs']['Texas Tech']['rows']['AP']}
    assert tech[2025][1:3] == [23, 7] and tech[2026][1] == 12
    ev = PUBLISHED['evaluation']['completed']
    assert ev['hype_vs_standing_preseason_ranked_programs'] < 0 < ev['expectation_vs_standing']
    assert ev['expectation_programs'] == ev['programs'] == 127            # every graded program, no N/A


def test_every_program_is_graded_consistently_in_both_views():
    for view in ('completed', 'current'):
        programs = FULL['views'][view]['programs']
        graded = [t for t, e in programs.items() if 'grades' in e]
        assert len(graded) == 127
        for name in ('expectation', 'standing'):
            scores = sorted(programs[t]['grades'][name]['score'] for t in graded)
            assert scores[0] >= 0 and scores[-1] <= 100


def test_dropout_entry_and_streak_measures():
    # Week ranks: 4, 9, NR, 18, 3, missing, disputed, 7, NR
    weeks = [{'ranks': {'A': 4}, 'excluded': []}, {'ranks': {'A': 9}, 'excluded': []}, {'ranks': {}, 'excluded': []},
             {'ranks': {'A': 18}, 'excluded': []}, {'ranks': {'A': 3}, 'excluded': []}, {'ranks': None, 'excluded': []},
             {'ranks': {'B': 1}, 'excluded': ['A']}, {'ranks': {'A': 7}, 'excluded': []}, {'ranks': {}, 'excluded': []}]
    m, _ = rd.program_poll_metrics(_season(weeks), 'A', 'AP', [2016])
    assert m['exits'] == 2 and m['dropout_avg'] == pytest.approx(((26 - 9) + (26 - 7)) / 2)
    assert m['dropout_max'] == [19, 2016, 7] and m['dropouts_top10'] == 2 and m['dropouts_top5'] == 0
    assert m['entries'] == 1 and m['entry_avg'] == 8 and m['entry_max'] == [8, 2016, 18]
    assert m['largest_weekly_rise'] == [15, 2016, 18, 3] and m['largest_weekly_drop'] == [19, 2016, 7, None]
    # A missing or disputed poll ends the confirmed run (18, 3 = 2 releases); the possible run (18, 3, ?, ?, 7 = 3
    # ranked releases with 2 unconfirmed polls) is reported separately, never as confirmed.
    assert m['streak'] == [2, 2016, 2016]
    assert m['streak_unconfirmed'] == [3, 2016, 2016, 2]
    assert m['weeks'] == 7 and m['weeks_ranked'] == 5


def test_breakthroughs_and_current_season_are_reported():
    tech = FULL['views']['current']['programs']['Texas Tech']
    now = tech['season_now']['AP']
    # Derived from the archive itself: each new official poll adds a week (Nov 29: a fixed 13 blocked the week-14
    # Report Card recalculation in production).
    season = ARCHIVE['seasons']['2026']['AP']
    published = [w for w in season if w['ranks']]
    assert now['seasons'] == 1 and now['weeks'] == len(published) >= 13
    assert now['weeks_ranked'] == sum('Texas Tech' in w['ranks'] for w in published)
    assert 'so far' in PUBLISHED['views']['current']['programs']['Texas Tech']['show']['AP']['now']
    assert 'season_now' not in FULL['views']['completed']['programs']['Texas Tech']
    indiana = FULL['views']['completed']['programs']['Indiana']['AP']
    assert indiana['breakthroughs'] >= 1 and indiana['best_breakthrough'][0] == 2024


def test_latest_official_poll_is_appended_once():
    season = copy.deepcopy(ARCHIVE['seasons']['2026']['AP'])
    snapshot = read(weekly.ROOT / 'data/poll-2026-snapshot.json')
    # The published snapshot may be one poll ahead of the archive until the recalculation commits (Nov 29: the AP
    # week-14 snapshot landed first). Either way, appending is idempotent: never a duplicate week.
    weekly.append_latest(season, snapshot, 'ap_top25')
    assert weekly.append_latest(season, snapshot, 'ap_top25') is False          # already the newest week
    newer = copy.deepcopy(snapshot)
    newer['poll_weeks']['ap_top25'] += 1
    newer['ap_top25'][0], newer['ap_top25'][1] = newer['ap_top25'][1], newer['ap_top25'][0]
    newer['ap_top25'][0]['rank'], newer['ap_top25'][1]['rank'] = 1, 2
    assert weekly.append_latest(season, newer, 'ap_top25') is True
    assert season[-1]['status'] == 'official_latest' and weekly.append_latest(season, newer, 'ap_top25') is False


def test_administrative_removals_are_not_performance_dropouts():
    weeks = [{'ranks': {'A': 2}, 'excluded': []}, {'ranks': {}, 'excluded': [], 'ineligible': ['A']},
             {'ranks': {}, 'excluded': [], 'ineligible': ['A']}, {'ranks': {'A': 6}, 'excluded': []},
             {'ranks': {}, 'excluded': []}]
    m, _ = rd.program_poll_metrics(_season(weeks), 'A', 'AP', [2016])
    assert m['administrative_removals'] == [[2016, 2]] and m['reinstatements'] == 1
    assert m['exits'] == 1 and m['dropout_max'] == [20, 2016, 6]          # only the later, real dropout
    assert m['entries'] == 0 and m['weeks'] == 3                           # ineligible weeks are not unranked
    assert m['streak'] == [1, 2016, 2016]                                  # removal breaks the run


def test_2020_postponement_removals_are_detected_from_the_archive_only():
    removed = {(y, poll, w['label']): w['administrative_removal'] for y, s in ARCHIVE['seasons'].items()
               for poll, weeks in s.items() for w in weeks if w.get('administrative_removal')}
    assert set(removed) == {('2020', 'AP', 'September 13'), ('2020', 'Coaches', 'September 13')}
    assert 'Ohio State' in removed[('2020', 'AP', 'September 13')] and len(removed[('2020', 'AP', 'September 13')]) == 9
    osu = FULL['views']['completed']['programs']['Ohio State']['AP']
    assert osu['administrative_removals'] == [[2020, 2]] and osu['exits'] == 0


def test_streak_uncertainty_is_preserved_across_a_missing_poll():
    bama = FULL['views']['current']['programs']['Alabama']['Coaches']
    assert bama['streak_unconfirmed'][3] == 1 and bama['streak_unconfirmed'][0] > bama['streak'][0]
    assert 'unconfirmed poll' in PUBLISHED['views']['current']['programs']['Alabama']['show']['Coaches']['tiles'][2]
