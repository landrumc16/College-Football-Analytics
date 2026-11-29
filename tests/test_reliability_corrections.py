"""Final reliability corrections (Nov 29, 2026): ESPN stays inactive, the watcher chain heals itself, and a provisional
secondary result can never present or override an already-confirmed final."""
import json
import re
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIX = ROOT / 'tests/fixtures/rapid_production_2026-11-29'


def test_espn_acquisition_is_inactive_and_nothing_else_reaches_espn(monkeypatch):
    for wf in (ROOT / '.github/workflows').glob('*.yml'):
        assert 'ESPN_FINAL_SIGNALS_AUTHORIZED' not in wf.read_text(), wf.name   # never enabled by a workflow
    fetchers = [p for p in (ROOT / 'src').rglob('*.py') if re.search(r'https?://[a-z.]*espn\.com', p.read_text())]
    assert [p.name for p in fetchers] == ['event_watcher.py']                    # the single, gated adapter (preserved)
    from cfb_analytics.event_watcher import Providers
    monkeypatch.delenv('ESPN_FINAL_SIGNALS_AUTHORIZED', raising=False)
    monkeypatch.setattr('cfb_analytics.event_watcher._get_json', lambda *a, **k: (_ for _ in ()).throw(AssertionError('ESPN fetched')))
    assert Providers('', '').final_signals([{'game_id': 1, 'start_date': '2026-11-28T17:00:00Z'}]) == set()


def test_official_and_cfbd_sources_do_not_depend_on_espn():
    feeds = json.loads((ROOT / 'operations/official-feeds.json').read_text())
    registry = json.loads((ROOT / 'operations/rapid-sources.json').read_text())
    assert 'espn' not in json.dumps(feeds).lower() and 'espn' not in json.dumps(registry.get('sources', {})).lower()
    assert registry['adapters'] == {'official_feeds': True, 'ai_research': False}


def test_cancelled_successor_is_requeued_by_the_running_watcher():
    from cfb_analytics.event_watcher import Watcher, RECHAIN_INTERVAL
    now = [datetime(2026, 11, 29, 16, 0, tzinfo=timezone.utc)]
    w = Watcher.__new__(Watcher)
    w.clock, w.alerts, logs = (lambda: now[0]), [], []
    w.log, w._alert = logs.append, w.alerts.append
    answers = iter([('queued', 'successor queued'), ('already queued', ''), ('rate-limited', '5 starts')])
    calls = []
    w.rechain, w._next_rechain = (lambda: calls.append(now[0]) or next(answers)), None
    assert w.check_chain() == 'queued' and 'successor was missing' in logs[-1]
    assert w.check_chain() is None and len(calls) == 1                         # paced: once per interval
    now[0] += RECHAIN_INTERVAL
    assert w.check_chain() == 'already queued'
    now[0] += RECHAIN_INTERVAL
    assert w.check_chain() == 'rate-limited' and w.alerts                       # a crash loop is reported, not fed


def cli(tmp, schedule, *extra):
    subprocess.run([sys.executable, '-m', 'cfb_analytics.rapid_results_cli', '--schedule', str(schedule),
                    '--sources', str(ROOT / 'operations/rapid-sources.json'), '--state', str(tmp / 'state.json'),
                    '--output', str(tmp / 'fast-results.json'), '--archive', str(tmp / 'archive'), *extra],
                   cwd=ROOT, check=True, capture_output=True, text=True)


def test_backlog_batch_for_an_already_confirmed_game_publishes_as_verified(tmp_path):
    """Nov 29: five batches queued while CFBD confirmed their games at 08:45. Published afterwards, they must not show
    'Provisional Final' for results the published schedule already holds as CFBD-confirmed."""
    cfbd = {str(g['game_id']): g for g in json.loads((FIX / 'cfbd-snapshot-0845.json').read_text())['games']}
    rows = json.loads((FIX / 'schedule-before-finals.json').read_text())['schedule']
    confirmed = [dict(r, completed=True, home_score=cfbd[str(r['game_id'])]['home_score'],
                      away_score=cfbd[str(r['game_id'])]['away_score']) for r in rows]
    (tmp_path / 'schedule.json').write_text(json.dumps({'schedule': confirmed}))
    for batch in json.loads((FIX / 'rapid-inbox.json').read_text())['batch_ids']:
        cli(tmp_path, tmp_path / 'schedule.json', '--inbox', str(FIX / f'{batch}.json'), '--expected-batch', batch)
    events = json.loads((tmp_path / 'fast-results.json').read_text())['events']
    assert len(events) == 6 and {e['status'] for e in events} == {'confirmed'}
    assert all(e['confirmed_by'] == 'retained CFBD schedule' and e['display']['label'] == 'Verified Final' for e in events)
    records = json.loads((tmp_path / 'fast-results.json').read_text())['records']
    assert all(r['provisional_games'] == 0 for r in records.values())


def test_provisional_or_stale_input_never_overrides_a_confirmed_final(tmp_path):
    from cfb_analytics.rapid_results import transition
    rows = json.loads((FIX / 'schedule-before-finals.json').read_text())['schedule']
    batch = json.loads((FIX / 'rapid-inbox.json').read_text())['batch_ids'][0]
    obs = json.loads((FIX / f'{batch}.json').read_text())['observations'][0]['observation']
    registry = json.loads((ROOT / 'operations/rapid-sources.json').read_text())
    from cfb_analytics.ai_research import authorized_sources
    sources = authorized_sources(registry, [obs])
    cfbd = dict(obs, source='https://api.collegefootballdata.com/games', observed_at='2026-11-29T08:45:23+00:00',
                published_at='2026-11-29T08:45:23+00:00')
    for k in ('adapter', 'confirmation_tier', 'conflicts', 'evidence', 'independent_families', 'overtime', 'status'):
        cfbd.pop(k, None)
    cfbd.update(kind='game_final', status='final')
    state = transition(None, obs, rows, sources)
    state = transition(state, cfbd, rows, sources, authoritative=True)
    assert state['events'][0]['status'] == 'confirmed'
    import pytest
    assert transition(state, obs, rows, sources) == state                     # the same provisional report again: no change
    earlier = dict(obs, observed_at='2026-11-29T06:30:00+00:00', published_at='2026-11-29T06:30:00+00:00')
    with pytest.raises(ValueError, match='stale'):
        transition(state, earlier, rows, sources)                              # an older report is refused
    later = dict(obs, observed_at='2026-11-29T09:00:00+00:00', published_at='2026-11-29T09:00:00+00:00')
    assert transition(state, later, rows, sources)['events'][0]['status'] == 'confirmed'   # newer secondary: still verified


def test_deployments_finish_instead_of_cancelling_each_other():
    """Nov 29 production: rapid publications every ~7 minutes cancelled each ~8-minute deployment in turn."""
    text = (ROOT / '.github/workflows/dashboard.yml').read_text()
    block = text.split('\nconcurrency:\n', 1)[1].split('\n\n', 1)[0]
    assert 'group: github-pages' in block and 'cancel-in-progress: false' in block


def test_rapid_only_deploys_skip_the_duplicate_suite_but_nothing_else():
    text = (ROOT / '.github/workflows/dashboard.yml').read_text()
    step = text.split('- name: Build frozen-data demo if live report absent', 1)[1].split('\n      - name:', 1)[0]
    rule = step.split('elif', 1)[1].split('else', 1)[0]
    assert 'workflow_dispatch' in rule and 'github-actions[bot]' in rule and 'Refresh CFBD season snapshot' in rule
    # Only a commit limited to the rapid results files qualifies; any other path runs the full suite.
    assert "grep -qvE '^(operations/rapid-state\\.json|web/public/fast-results\\.json|research/archive/rapid-confirmed/)'" in rule
    assert '[ -n "$changed" ]' in rule                                         # an unreadable or empty diff runs the suite
    assert 'PYTHONPATH=. python -m pytest -q' in step.split('else', 2)[-1]
    assert '- name: Browser smoke at mobile widths' in text


def test_watcher_redispatches_a_missing_released_poll_without_relying_on_github_cron():
    """No scheduled poll run started Nov 25-29 (GitHub drops scheduled runs): the always-running watcher recovers."""
    from cfb_analytics.event_watcher import Watcher, POLL_RECOVERY_INTERVAL
    now = [datetime(2026, 11, 29, 19, 40, tzinfo=timezone.utc)]
    class P:
        def __init__(self): self.live, self.runs, self.sent = {'poll_weeks': {'ap_top25': 13, 'coaches_top25': 13}}, [], []
        def live_polls(self): return self.live
        def workflow_runs(self, wf, n): return self.runs
        def dispatch(self, wf, inputs=None): self.sent.append(wf)
    w = Watcher.__new__(Watcher)
    w.p, w.clock, w.dry_run, w.log, w._next_poll_recovery = P(), (lambda: now[0]), False, (lambda *_: None), None
    w.snapshot = {'games': [{'week': 13, 'start_date': '2026-11-28T03:00:00Z'}]}
    assert w.recover_polls() == 'dispatched' and w.p.sent == ['refresh-polls.yml']
    assert w.recover_polls() is None                                          # paced: once per 30 minutes
    now[0] += POLL_RECOVERY_INTERVAL
    w.p.runs = [{'status': 'in_progress'}]
    assert w.recover_polls() == 'running' and len(w.p.sent) == 1               # never stacks poll runs
    now[0] += POLL_RECOVERY_INTERVAL
    w.p.runs, w.p.live = [], {'poll_weeks': {'ap_top25': 14, 'coaches_top25': 14}}
    assert w.recover_polls() == 'current' and len(w.p.sent) == 1               # nothing missing: nothing dispatched
