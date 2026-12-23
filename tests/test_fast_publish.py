"""Data-only fast publication (fast_publish): lane choice, file checks, newer-information guard, live confirmation."""
import hashlib
import json
import re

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


BOT_POLL = [{'author': 'github-actions[bot]', 'message': 'Refresh verified official poll snapshot and current-season intelligence'}]


def test_route_requires_a_recorded_ancestor_deployment():
    data = lambda a, b: ['web/public/fast-results.json']
    assert fp.route(None, 'b' * 40)['lane'] == 'full'
    same = fp.route(LIVE, 'a' * 40)                                                          # automated re-run, same commit
    assert same['lane'] == 'fast' and same['changed'] == [] and 'status refresh' in same['reason']
    assert fp.route(LIVE, 'b' * 40, ancestor_fn=lambda a, b: False)['lane'] == 'full'
    fast = fp.route(LIVE, 'b' * 40, changed_fn=data, ancestor_fn=lambda a, b: True, commits_fn=lambda a, b: BOT_POLL)
    assert fast['lane'] == 'fast' and fast['base_run_id'] == '42' and fast['base_artifact'] == 'github-pages'
    code = fp.route(LIVE, 'b' * 40, changed_fn=lambda a, b: ['web/public/fast-results.json', 'src/x.py'],
                    ancestor_fn=lambda a, b: True, commits_fn=lambda a, b: BOT_POLL)
    assert code['lane'] == 'full' and 'src/x.py' in code['reason']
    broken = fp.route(LIVE, 'b' * 40, changed_fn=lambda a, b: (_ for _ in ()).throw(OSError('api down')),
                      ancestor_fn=lambda a, b: True, commits_fn=lambda a, b: BOT_POLL)
    assert broken['lane'] == 'full'                                                          # any doubt: full build


def test_fast_lane_requires_data_validated_by_its_publishing_workflow_not_just_valid_json():
    """A data file edited by hand (or merged in a pull request) is valid JSON but was never validated by the workflow
    that publishes it, so it always takes the full build."""
    data, anc = (lambda a, b: ['web/public/fast-results.json']), (lambda a, b: True)
    for commits in ([{'author': 'landrumc16', 'message': 'Refresh verified official poll snapshot'}],          # a person
                    [{'author': 'github-actions[bot]', 'message': 'Update fast results by hand'}],          # unknown job
                    BOT_POLL + [{'author': 'landrumc16', 'message': 'Merge pull request #200'}],           # mixed range
                    []):
        decision = fp.route(LIVE, 'b' * 40, changed_fn=data, ancestor_fn=anc, commits_fn=lambda a, b, c=commits: c)
        assert decision['lane'] == 'full', commits
    for message in ('Refresh verified official poll snapshot', 'Retry current-season intelligence for the published polls',
                    'Refresh CFBD season snapshot', 'Queue AI research rapid batch ai-20261205T010000Z-abc'):
        assert fp.provenance([{'author': 'github-actions[bot]', 'message': message}]) is None, message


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


def _job(text, name):
    """The text of one top-level job in a workflow (jobs are two-space indented keys)."""
    body = text.split(f'\n  {name}:\n', 1)[1]
    return re.split(r'\n  [a-z0-9-]+:\n', body, maxsplit=1)[0]


def test_dashboard_wires_the_fast_lane_with_full_build_fallback_and_guards():
    from pathlib import Path
    text = (Path(__file__).resolve().parents[1] / '.github/workflows/dashboard.yml').read_text()
    fast = _job(text, 'fast')
    for job in (fast, _job(text, 'deploy')):                                              # one deployment at a time
        assert 'group: github-pages' in job and 'cancel-in-progress: false' in job
    for job in ('fast-verify', 'freshness-keeper', 'build'):                              # never hold the queue
        assert 'group: github-pages' not in _job(text, job), job
    assert 'name: github-pages' in fast and 'fast_publish route' in fast and 'fast_publish guard' in fast
    deploy = fast.split('- id: deployment', 1)[1].split('- name:', 1)[0]
    assert "if: steps.guard.outputs.deploy == 'true'" in deploy and 'actions/deploy-pages@v4' in deploy
    assert 'fast_publish confirm' in fast                                                     # measured, not estimated
    # Full build (all tests and browser smoke) for anything else, and as the fallback when the fast lane fails.
    build = _job(text, 'build')
    assert 'needs: fast' in build and "(needs.fast.outputs.lane == 'fast' && needs.fast.result == 'failure')" in build
    assert "needs.fast.outputs.lane != 'rollback'" in build             # a failed rollback never rebuilds current code
    assert 'python -m pytest -q' in build and '- name: Browser smoke at mobile widths' in build
    full = _job(text, 'deploy')
    assert full.index('fast_publish guard') < full.index('actions/deploy-pages@v4')
    pages = full.split('- id: deployment', 1)[1].split('- name:', 1)[0]
    assert "if: steps.guard.outputs.deploy == 'true'" in pages
    # Post-deployment verification is kept for both lanes.
    assert '- name: Verify live desktop, mobile and PWA journeys' in _job(text, 'fast-verify')
    assert '- name: Verify live desktop, mobile and PWA journeys' in full
    assert 'needs: [deploy, fast]' in _job(text, 'freshness-keeper')
    # Same-commit automated runs refresh only the footer (no 5-minute rebuild holding the queue); manual runs rebuild.
    assert 'freshness_monitor --site-status site/monitor-status.json' in fast
    assert "needs.fast.outputs.replaced != '0'" in _job(text, 'fast-verify')
    assert 'fast_publish rollback' in fast and 'rollback_application_run' in text
    assert '"$(git log -1 --format=%an)" != "github-actions[bot]"' in fast and 'lane=full' in fast


def test_status_refresh_receipts_never_report_a_publication_latency(tmp_path, monkeypatch):
    """Dec 2 08:14 production: a status-only refresh of a 3-hour-old commit reported 12,180 s commit-to-live."""
    import json
    monkeypatch.chdir(tmp_path)
    site = tmp_path / 'site'; site.mkdir()
    (site / fp.VERSION_FILE).write_text('{}')
    (tmp_path / 'fast-files.json').write_text('[]')
    monkeypatch.setattr(fp, 'confirm', lambda url, files, t: {'confirmed': True, 'unconfirmed': [], 'commit_to_live_seconds': 12180.3})
    assert fp.main(['confirm', '--site', 'site', '--commit-time', '2026-12-02T04:51:43+00:00', '--head', 'a' * 40]) == 0
    receipt = json.loads((tmp_path / 'fast-publication-receipt.json').read_text())
    assert receipt['status_only'] is True and receipt['commit_to_live_seconds'] is None


def test_confirm_outlasts_a_slow_cdn_purge_and_reports_what_was_served(monkeypatch):
    """13 December: a status refresh's deploy-version.json was still the previous deployment's after the 60 s limit."""
    monkeypatch.setattr(fp.time, 'sleep', lambda s: None)
    previous = json.dumps({'commit': 'c' * 40, 'run_id': '1', 'lane': 'fast', 'deployed_at': 'x'}).encode()
    ours = json.dumps({'commit': 'c' * 40, 'run_id': '2', 'lane': 'fast', 'deployed_at': 'y'}).encode()
    files = [{'path': fp.VERSION_FILE, 'sha256': hashlib.sha256(ours).hexdigest()}]
    served = iter([previous] * 25 + [ours])                    # live only after more than 20 reads (the old limit)
    receipt = fp.confirm('https://site/', files, '2026-12-13T22:08:31+00:00', fetch=lambda url: next(served),
                         clock=lambda: 1796529600.0)
    assert receipt['confirmed'] and 'live_seen' not in receipt
    never = fp.confirm('https://site/', files, '2026-12-13T22:08:31+00:00', fetch=lambda url: previous, attempts=3,
                       clock=lambda: 1796529600.0)
    assert not never['confirmed'] and never['live_seen'][fp.VERSION_FILE]['run_id'] == '1'   # still a failure, explained
    ticks = iter(range(0, 10_000, 100))                         # the wait is bounded by time as well as attempts
    bounded = fp.confirm('https://site/', files, '2026-12-13T22:08:31+00:00', fetch=lambda url: previous,
                         clock=lambda: 1796529600.0 + next(ticks))
    assert not bounded['confirmed'] and bounded['waited_seconds'] <= 400
