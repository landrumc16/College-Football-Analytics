"""Data-only fast publication (fast_publish): lane choice, file checks, newer-information guard, live confirmation."""
import hashlib
import json

import pytest

from cfb_analytics import fast_publish as fp

LIVE = {'commit': 'a' * 40, 'run_id': '42', 'artifact': 'github-pages'}


def test_only_upstream_validated_data_takes_the_fast_lane():
    assert fp.classify(['web/public/fast-results.json', 'operations/rapid-state.json',
                        'research/archive/rapid-confirmed/2026-11-28.json']) == 'fast'          # provisional results
    assert fp.classify(['data/poll-2026-snapshot.json', 'docs/evidence/cfp-publication-2026-12-01.json',
                        'docs/evidence/polls/ap-2026-14.json', 'research/archive/polls/weekly-polls.json',
                        'web/public/v5-program-report-cards.json', 'web/public/hype-ranking-depth.json']) == 'fast'
    assert fp.classify(['web/public/postseason-2026.json', 'data/postseason-announced-2026.json']) == 'fast'
    assert fp.classify(['operations/rapid-inbox.json', 'operations/rapid-inbox/ai-1.json']) == 'fast'
    for full in (['data/season-2026-report.json'], ['data/cfp-selections-2026.json'],   # these change the report
                 ['src/cfb_analytics/model.py'], ['web/src/App.tsx'], ['web/public/poll-snapshot.json'],
                 ['web/public/fast-results.json', 'tests/test_x.py'], ['.github/workflows/dashboard.yml'], []):
        assert fp.classify(full) == 'full', full


def test_route_requires_a_recorded_ancestor_deployment():
    assert fp.route(None, 'b' * 40)['lane'] == 'full'
    assert fp.route(LIVE, 'a' * 40)['lane'] == 'full'                                        # same commit: rebuild
    assert fp.route(LIVE, 'b' * 40, ancestor_fn=lambda a, b: False)['lane'] == 'full'
    fast = fp.route(LIVE, 'b' * 40, changed_fn=lambda a, b: ['web/public/fast-results.json'], ancestor_fn=lambda a, b: True)
    assert fast['lane'] == 'fast' and fast['base_run_id'] == '42' and fast['base_artifact'] == 'github-pages'
    code = fp.route(LIVE, 'b' * 40, changed_fn=lambda a, b: ['web/public/fast-results.json', 'src/x.py'],
                    ancestor_fn=lambda a, b: True)
    assert code['lane'] == 'full' and 'src/x.py' in code['reason']
    broken = fp.route(LIVE, 'b' * 40, changed_fn=lambda a, b: (_ for _ in ()).throw(OSError('api down')),
                      ancestor_fn=lambda a, b: True)
    assert broken['lane'] == 'full'                                                          # any doubt: full build


def _site(tmp_path):
    site = tmp_path / 'site'; site.mkdir()
    (site / 'index.html').write_text('<div id="root"></div>')
    (site / 'fast-results.json').write_text('{"old": true}')
    return site


def _repo(tmp_path, fast_results):
    repo = tmp_path / 'repo'; (repo / 'web/public').mkdir(parents=True)
    (repo / 'web/public/fast-results.json').write_text(fast_results)
    return repo


def test_overlay_replaces_only_changed_files_after_checking_them(tmp_path):
    site = _site(tmp_path)
    good = json.dumps({'schema_version': 1, 'records': [], 'events': [], 'generated_at': '2026-12-05T01:00:00Z'})
    files = fp.overlay(site, _repo(tmp_path, good), changed=['web/public/fast-results.json'])
    assert (site / 'fast-results.json').read_text() == good
    assert files == [{'path': 'fast-results.json', 'sha256': hashlib.sha256(good.encode()).hexdigest(), 'bytes': len(good)}]


@pytest.mark.parametrize('bad', ['{"schema_version": 1', '{}', '{"records": []}', '[]'])
def test_overlay_refuses_truncated_or_wrong_files(tmp_path, bad):
    site = _site(tmp_path)
    with pytest.raises(ValueError):
        fp.overlay(site, _repo(tmp_path, bad), changed=['web/public/fast-results.json'])
    assert (site / 'fast-results.json').read_text() == '{"old": true}'                        # nothing replaced


def test_overlay_needs_a_real_base_artifact(tmp_path):
    (tmp_path / 'empty').mkdir()
    with pytest.raises(ValueError):
        fp.overlay(tmp_path / 'empty', tmp_path, changed=[])


def test_guard_never_replaces_newer_information():
    assert fp.guard(None, 'b' * 40)                                                           # first deployment
    assert fp.guard(LIVE, 'a' * 40)                                                           # same commit
    assert fp.guard(LIVE, 'b' * 40, ancestor_fn=lambda older, newer: False)                   # newer than live
    assert not fp.guard(LIVE, 'b' * 40, ancestor_fn=lambda older, newer: older == 'b' * 40)   # old re-run: skip


def test_confirm_waits_for_live_bytes_and_measures(monkeypatch):
    monkeypatch.setattr(fp.time, 'sleep', lambda s: None)
    served = iter([b'old', b'new', b'new'])
    receipt = fp.confirm('https://site/', [{'path': 'fast-results.json', 'sha256': hashlib.sha256(b'new').hexdigest()}],
                         '2026-12-06T03:59:20+00:00', fetch=lambda url: next(served), clock=lambda: 1796529600.0)   # 04:00:00Z
    assert receipt['confirmed'] and receipt['commit_to_live_seconds'] == 40.0
    never = fp.confirm('https://site/', [{'path': 'x.json', 'sha256': '0'}], '2026-12-06T03:59:20+00:00',
                       fetch=lambda url: b'old', attempts=2, clock=lambda: 1796529600.0)
    assert not never['confirmed'] and never['unconfirmed'] == ['x.json']


def test_version_record_names_the_artifact_the_next_fast_lane_reuses():
    v = fp.version('c' * 40, 99, 'github-pages-fast', 'fast', [{'path': 'fast-results.json'}])
    assert v['commit'] == 'c' * 40 and v['run_id'] == '99' and v['artifact'] == 'github-pages-fast' and v['lane'] == 'fast'


def test_dashboard_wires_the_fast_lane_with_full_build_fallback_and_guards():
    import yaml
    from pathlib import Path
    flow = yaml.safe_load((Path(__file__).resolve().parents[1] / '.github/workflows/dashboard.yml').read_text())
    jobs = flow['jobs']
    assert flow['concurrency'] == {'group': 'github-pages', 'cancel-in-progress': False}        # one deployment at a time
    fast = jobs['fast']
    steps = {s.get('name') or s.get('uses') or s.get('id'): s for s in fast['steps']}
    assert fast['environment']['name'] == 'github-pages'
    assert 'fast_publish route' in next(s['run'] for s in fast['steps'] if s.get('id') == 'route')
    assert any('fast_publish guard' in s.get('run', '') for s in fast['steps'])
    deploy = next(s for s in fast['steps'] if s.get('id') == 'deployment')
    assert deploy['if'] == "steps.guard.outputs.deploy == 'true'"
    assert any('fast_publish confirm' in s.get('run', '') for s in fast['steps'])                 # measured, not estimated
    # Full build (all tests and browser smoke) for anything else, and as the fallback when the fast lane fails.
    build = jobs['build']
    assert build['needs'] == 'fast' and "needs.fast.outputs.lane != 'fast' || needs.fast.result == 'failure'" in build['if']
    assert any('pytest -q' in s.get('run', '') for s in build['steps'])
    assert any(s.get('name') == 'Browser smoke at mobile widths' for s in build['steps'])
    full_deploy = jobs['deploy']['steps']
    guard = next(i for i, s in enumerate(full_deploy) if s.get('id') == 'guard')
    pages = next(i for i, s in enumerate(full_deploy) if s.get('id') == 'deployment')
    assert guard < pages and full_deploy[pages]['if'] == "steps.guard.outputs.deploy == 'true'"
    # Post-deployment verification is kept for both lanes.
    assert any(s.get('name') == 'Verify live desktop, mobile and PWA journeys' for s in jobs['fast-verify']['steps'])
    assert any(s.get('name') == 'Verify live desktop, mobile and PWA journeys' for s in full_deploy)
    assert set(jobs['freshness-keeper']['needs']) == {'deploy', 'fast'}
