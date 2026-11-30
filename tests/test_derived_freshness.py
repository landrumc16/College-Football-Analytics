"""Recalculation-failure scenario (owner acceptance, Nov 30, 2026).

A verified newer poll still publishes when its derived analytics fail to recalculate; the older analytics are then
marked "update pending" on the page and in the served snapshot, retried automatically and never shown as current.
"""
import copy
import json
import shutil
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from cfb_analytics import derived_freshness as df
from cfb_analytics import freshness_monitor as fm

ROOT = Path(__file__).resolve().parents[1]
NOW = datetime(2026, 12, 6, 19, 30, tzinfo=timezone.utc)


def published():
    """The published files, with any production update-pending marker removed from the snapshot copy, so every
    scenario below builds its own state (these tests must pass whether production is current or marked)."""
    read = lambda p: json.loads((ROOT / p).read_text())
    snapshot = read(df.SNAPSHOT)
    snapshot.pop('derived_analytics', None)
    return snapshot, read(df.CARDS), read(df.DEPTH)


def caught_up(snapshot, cards):
    """The snapshot at exactly the analytics' poll weeks."""
    weeks = df.analytics_weeks(cards)
    return dict(snapshot, poll_weeks={key: weeks[label] for label, key in df.POLLS})


def newer_poll(snapshot, cards):
    """The published snapshot one AP release ahead of the analytics (same rows; only the week matters here)."""
    newer = copy.deepcopy(caught_up(snapshot, cards))
    newer['poll_weeks']['ap_top25'] = df.analytics_weeks(cards)['AP'] + 1
    return newer


def test_published_analytics_are_current_or_consistently_marked():
    read = lambda p: json.loads((ROOT / p).read_text())
    snapshot, cards, depth = read(df.SNAPSHOT), read(df.CARDS), read(df.DEPTH)
    if 'derived_analytics' not in snapshot:
        assert df.lagging(snapshot, cards) == {} and not df.needs_recalculation(snapshot, cards)
        assert 'update_pending' not in cards['current_season'] and 'update_pending' not in depth
    else:                                                               # a failed recalculation awaiting its retry
        assert snapshot['derived_analytics'] == cards['current_season']['update_pending'] == depth['update_pending']
        assert snapshot['derived_analytics']['polls'] == df.lagging(snapshot, cards) != {}


def test_failed_recalculation_marks_older_analytics_update_pending_and_never_current():
    snapshot, cards, depth = published()
    snapshot = newer_poll(snapshot, cards)
    week = df.analytics_weeks(cards)['AP']
    assert df.mark(snapshot, cards, depth, NOW) == 'pending'
    record = snapshot['derived_analytics']
    assert record == {'status': 'update_pending', 'since': NOW.isoformat(timespec='seconds'),
                      'polls': {'AP': {'analytics_week': week, 'published_week': week + 1}}}
    assert cards['current_season']['update_pending'] == record == depth['update_pending']
    label = cards['current_season']['labels']['current']
    assert 'Update pending' in label and f'AP week {week}' in label and f'AP week {week + 1}' in label
    assert 'latest' not in label                                        # never presented as the latest polls
    text = json.dumps(depth)
    assert df.SO_FAR not in text and text.count(df.SO_FAR_PENDING) > 100
    # Idempotent: a retry that fails again keeps the first time it was seen and changes nothing else.
    before = copy.deepcopy((snapshot, cards, depth))
    assert df.mark(snapshot, cards, depth, NOW + timedelta(minutes=30)) == 'pending'
    assert (snapshot, cards, depth) == before
    assert df.needs_recalculation(snapshot, cards)                      # each poll run retries


def test_successful_retry_clears_the_marker():
    snapshot, cards, depth = published()
    snapshot = caught_up(snapshot, cards)
    snapshot['derived_analytics'] = {'status': 'update_pending', 'since': '2026-12-06T19:00:00+00:00', 'polls': {}}
    assert df.needs_recalculation(snapshot, cards)                      # the marker alone triggers a retry
    assert df.mark(snapshot, cards, depth, NOW) == 'current' and 'derived_analytics' not in snapshot


def test_replay_contract_accepts_lagging_analytics_only_with_a_matching_marker(tmp_path, monkeypatch):
    """The deployment's offline replay must let the verified poll publish beside explicitly marked older analytics,
    and must still fail for unmarked lagging analytics; completed-season history replays exactly either way."""
    from scripts import reconcile_v5_historical_sources as historical
    import test_v5_verified_publication as replay_test
    snapshot, cards, depth = published()
    snapshot = newer_poll(snapshot, cards)
    for name in ('data', 'research', 'docs'):                          # the replay's other inputs, unchanged
        (tmp_path / name).symlink_to(ROOT / name, target_is_directory=True)
    (tmp_path / 'web/public').mkdir(parents=True)
    shutil.copy(ROOT / 'web/public/v5-historical-results.json', tmp_path / 'web/public/')
    monkeypatch.setattr(historical, 'ROOT', tmp_path)
    monkeypatch.setattr(historical, 'LATEST_POLLS', tmp_path / 'snapshot.json')
    write = lambda: ((tmp_path / 'snapshot.json').write_text(json.dumps(snapshot)),
                     (tmp_path / 'web/public/v5-program-report-cards.json').write_text(json.dumps(cards)))
    write()
    with pytest.raises(AssertionError):
        replay_test.test_real_historical_publication_replays_offline(monkeypatch)
    df.mark(snapshot, cards, depth, NOW)
    write()
    replay_test.test_real_historical_publication_replays_offline(monkeypatch)
    cards['current_season']['update_pending'] = dict(cards['current_season']['update_pending'], since='forged')
    write()
    with pytest.raises(AssertionError):                                 # the page and snapshot markers must agree
        replay_test.test_real_historical_publication_replays_offline(monkeypatch)


def test_command_line_never_blocks_publication(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)                                         # no files: a warning, never an error
    assert df.main(['mark']) == 0 and df.main(['check']) == 0


def test_workflow_retries_and_marks_in_the_single_publication_commit():
    wf = (ROOT / '.github/workflows/refresh-polls.yml').read_text()
    assert wf.count('git commit') == 1
    assert 'python -m cfb_analytics.derived_freshness check' in wf        # unchanged poll + lagging analytics: retry
    mark = wf.index('python -m cfb_analytics.derived_freshness mark')
    assert wf.index('python -m pytest -q tests/test_v5_verified_publication.py') < mark < wf.index('git commit')


def test_watcher_retries_pending_analytics_in_the_background():
    from test_reliability_corrections import _poll_watcher
    now = [datetime(2026, 12, 1, 3, 0, tzinfo=timezone.utc)]
    live = {'poll_weeks': {'ap_top25': 14, 'coaches_top25': 14}, 'ap_verification': 'two_publisher_verified',
            'derived_analytics': {'status': 'update_pending'}}
    w = _poll_watcher(now, live)
    assert w.recover_polls() == 'dispatched' and w.p.sent == ['refresh-polls.yml']


def test_monitor_alerts_on_long_pending_analytics_and_slow_deployments():
    def run(minutes, conclusion='success'):
        start = NOW - timedelta(minutes=minutes + 1)
        return {'status': 'completed', 'conclusion': conclusion, 'head_branch': 'main', 'id': 1,
                'created_at': start.isoformat(), 'run_started_at': start.isoformat(),
                'updated_at': (start + timedelta(minutes=minutes)).isoformat()}
    keys = lambda **k: {a['key'] for a in fm.assess(NOW, crons={}, snapshot={'games': []}, **k)}
    pending = {'derived_analytics': {'status': 'update_pending', 'polls': {}, 'since': (NOW - timedelta(hours=2)).isoformat()}}
    assert 'analytics-pending' in keys(runs={}, live_polls=pending)
    fresh = {'derived_analytics': dict(pending['derived_analytics'], since=(NOW - timedelta(minutes=30)).isoformat())}
    assert 'analytics-pending' not in keys(runs={}, live_polls=fresh)  # retries still in progress
    assert 'deploy-slow' in keys(runs={'dashboard.yml': [run(25)]})
    assert 'deploy-slow' not in keys(runs={'dashboard.yml': [run(6)]})
