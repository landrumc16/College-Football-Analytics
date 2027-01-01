"""Replay of the real Nov 29, 2026 production window through the corrected lifecycle, with no network and no CFBD call.

Inputs are the five immutable inbox batches the watcher committed from free official calendars (06:10-07:30 UTC),
the retained schedule as published before the finals, and the CFBD snapshot already retained by the 08:45 refresh.
The watcher's RapidInboxMonitor (the gate that refused official_feeds batches in production) drives the same
publication command the rapid_publication job runs, acknowledges publication only from the published artifact,
and the retained CFBD snapshot then confirms, archives and releases every result to the models.
"""
import json
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

from cfb_analytics.rapid_monitor import RapidInboxMonitor

ROOT = Path(__file__).resolve().parents[1]
FIX = ROOT / 'tests/fixtures/rapid_production_2026-11-29'
EXPECTED = {  # CFBD-verified finals (away, away_score, home, home_score)
    'Arizona': ('Arizona State', 21, 42), 'Houston': ('Baylor', 27, 30), 'UNLV': ('Nevada', 14, 34),
    'Fresno State': ('Oregon State', 38, 10), 'Utah State': ('Texas State', 31, 37), "Hawai'i": ('Sacramento State', 13, 16)}


def cli(tmp, *extra):
    """The rapid_publication job's command (refresh-data.yml), pointed at temporary state."""
    args = [sys.executable, '-m', 'cfb_analytics.rapid_results_cli', '--schedule', str(FIX / 'schedule-before-finals.json'),
            '--sources', str(ROOT / 'operations/rapid-sources.json'), '--state', str(tmp / 'rapid-state.json'),
            '--output', str(tmp / 'fast-results.json'), '--archive', str(tmp / 'archive'), *extra]
    subprocess.run(args, cwd=ROOT, check=True, capture_output=True, text=True)


class ReplayProvider:
    """Watcher provider: the committed inbox, the published artifact, and dispatch = the publication job."""
    def __init__(self, tmp):
        self.tmp, self.dispatched = tmp, []
        self.registry = json.loads((ROOT / 'operations/rapid-sources.json').read_text())
        self.batch_ids = json.loads((FIX / 'rapid-inbox.json').read_text())['batch_ids']

    def rapid_inbox(self, published=()):
        batch = next((b for b in self.batch_ids if b not in published), None)
        return self.registry, (json.loads((FIX / f'{batch}.json').read_text()) if batch else {})

    def live_fast_results(self):
        out = self.tmp / 'fast-results.json'
        return json.loads(out.read_text()) if out.exists() else {}

    def dispatch(self, workflow, inputs):
        assert workflow == 'refresh-data.yml' and inputs['rapid_only'] == 'true'
        self.dispatched.append(inputs['rapid_batch'])
        cli(self.tmp, '--inbox', str(FIX / f"{inputs['rapid_batch']}.json"), '--expected-batch', inputs['rapid_batch'])


def test_nov29_window_publishes_provisionally_then_reconciles_from_retained_cfbd(tmp_path):
    now = [datetime(2026, 11, 29, 6, 10, tzinfo=timezone.utc)]
    provider = ReplayProvider(tmp_path)
    monitor = RapidInboxMonitor(provider, lambda: now[0], enabled=True)
    for _ in range(12):            # watcher steps every 2 minutes: detect -> dispatch -> acknowledge -> next batch
        monitor.step()
        now[0] += timedelta(minutes=2)
    assert not monitor.alerts, monitor.alerts
    assert provider.dispatched == provider.batch_ids                       # all five batches, once each, in order
    assert [e['status'] for e in monitor.events] == ['published'] * 5      # acknowledged from the artifact itself

    public = provider.live_fast_results()
    assert public['processed_batch_ids'] == provider.batch_ids
    events = {e['home']: e for e in public['events']}
    assert set(events) == set(EXPECTED)
    for home, (away, away_score, home_score) in EXPECTED.items():
        e = events[home]
        assert (e['away'], e['away_score'], e['home_score']) == (away, away_score, home_score)
        # Finals both a school and a conference calendar stated are independently verified (authoritative without
        # CFBD; statistics pending); finals with one official publisher stay provisional.
        confirmation = e.get('score_confirmation')
        assert (confirmation is None and e['status'] == 'provisional' and e['model_ingestion_allowed'] is False
                and e['display']['label'] == 'Provisional Final') or (
            len(confirmation['publishers']) >= 2 and e['status'] == 'confirmed' and e['model_ingestion_allowed'] is True
            and e['verified_by'] == 'two_official_sources' and e['statistics_pending'] is True
            and e['display']['label'] == 'Verified Final — Two Official Sources')

    # Re-dispatching a published batch changes nothing (idempotent recovery).
    before = provider.live_fast_results()
    provider.dispatch('refresh-data.yml', {'rapid_only': 'true', 'rapid_batch': provider.batch_ids[0]})
    assert provider.live_fast_results() == before

    # Reconciliation from the snapshot the 08:45 refresh already retained: no CFBD request.
    cli(tmp_path, '--inbox', str(tmp_path / 'none.json'), '--reconcile-only', '--cfbd-snapshot', str(FIX / 'cfbd-snapshot-0845.json'))
    final = json.loads((tmp_path / 'fast-results.json').read_text())
    assert {e['status'] for e in final['events']} == {'confirmed'}
    assert all(e['model_ingestion_allowed'] for e in final['events'])
    assert all(e['display']['label'] == 'Verified Final' for e in final['events'])
    assert len(list((tmp_path / 'archive').rglob('*.json'))) >= 6        # content-addressed confirmed archive

