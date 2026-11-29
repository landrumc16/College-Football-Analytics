"""Production-equivalent replay of the free official-calendar results lifecycle on the real Nov 28, 2026 slate.

Runs scripts/rapid_acceptance.py (production modules plus the production publication CLI in a subprocess) with the
network blocked. See the script for the stages; this test pins the acceptance criteria for issue #74.
"""
import urllib.request
from pathlib import Path

import pytest

from scripts import rapid_acceptance as ra


@pytest.fixture(scope='module')
def result(tmp_path_factory):
    blocked = urllib.request.urlopen
    urllib.request.urlopen = lambda *a, **k: pytest.fail('network access during the offline replay')
    try:
        return ra.replay(Path(tmp_path_factory.mktemp('replay')))
    finally:
        urllib.request.urlopen = blocked


def test_shipped_registry_enables_only_the_free_official_sources(result):
    # Owner-authorized activation (issue #74): free official calendars on, paid AI research off.
    assert result['shipped_registry'] == {'enabled': True, 'adapters': {'official_feeds': True, 'ai_research': False}}


def test_free_calendars_research_due_games_with_bounded_requests(result):
    r = result['research']
    assert r['due_games'] >= 30 and r['published_rows'] >= 30 and r['publisher_rejected'] == 0
    assert r['calendar_requests'] <= 2 * r['due_games'] + 9   # each school and conference calendar once per round
    assert sum(r['official_sources_per_game'].values()) == r['published_rows']
    assert set(r['tiers']) <= {'official', 'two_source'}


def test_provisional_results_match_cfbd_and_update_records_without_model_ingestion(result):
    p = result['provisional']
    assert p['disagree_with_cfbd'] == 0 and p['agree_with_cfbd'] == p['events']
    assert p['statuses'] == ['provisional'] and p['model_ingestion_allowed'] == 0
    assert p['fbs_records_updated_provisionally'] >= p['events']


def test_cfbd_reconciliation_confirms_and_archives_every_final(result):
    r = result['reconciled']
    assert r['statuses'] == {'confirmed': result['provisional']['events']} and not r['still_provisional']
    assert r['model_ingestion_allowed'] == r['archive_files'] == result['provisional']['events']


def test_duplicates_recovery_conflicts_and_corrections(result):
    assert result['duplicates'] == {'same_batch_id': True, 'index_entries': 1, 'state_unchanged': True, 'archive_unchanged': True}
    assert result['recovery'] == {'public_file_restored_identically': True}
    assert result['conflict']['decision'] == 'conflict' and result['conflict']['published'] == 0
    assert result['correction'] in ({'status': 'corrected', 'score_is_cfbd': True}, {'status': 'rejected_at_intake', 'score_is_cfbd': None})
