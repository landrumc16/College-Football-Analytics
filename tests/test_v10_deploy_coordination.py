"""Deployment coordination (V10 recovery authorization A, December 5 2026).

The December 5 championship night deployed the same commit up to nine times. Of 32 deployments between 00:00 and 07:00
UTC, 22 were status-only redeployments of the live commit, and two fast-lane runs reported failure only because the
next deployment replaced the version record they were reading back. These tests pin each correction.
"""
import hashlib
import json
import re
import subprocess
from pathlib import Path

import pytest

from cfb_analytics import fast_publish as fp
from cfb_analytics import freshness_monitor as fm
from cfb_analytics import watch_keeper as wk

ROOT = Path(__file__).resolve().parents[1]
OURS, NEWER, OLDER = 'a' * 40, 'b' * 40, 'c' * 40
DATA = b'{"events": []}\n'


def live(commit=NEWER, run_id='200', files=None, **extra):
    return {'commit': commit, 'run_id': run_id, 'artifact': 'github-pages-fast', 'lane': 'fast',
            'deployed_at': '2026-12-05T04:37:00+00:00', 'files': files or [], **extra}


descends = lambda older, newer: (older, newer) in {(OURS, NEWER), (OLDER, OURS), (OLDER, NEWER)}


# ---- 1. Read-back after a later deployment replaced our files -----------------------------------------------------

def test_version_record_replaced_by_a_later_verified_descendant_is_superseded():
    ok, detail = fp.superseded(live(), OURS, '100', ['deploy-version.json'], lambda p: b'', ancestor_fn=descends)
    assert ok and 'run 200' in detail


def test_a_redeployment_of_the_same_commit_by_another_run_supersedes_the_version_record():
    assert fp.superseded(live(commit=OURS), OURS, '100', ['deploy-version.json'], lambda p: b'', ancestor_fn=descends)[0]


def test_data_file_superseded_only_with_a_recorded_and_matching_hash():
    record = [{'path': 'fast-results.json', 'sha256': hashlib.sha256(DATA).hexdigest()}]
    files = ['deploy-version.json', 'fast-results.json']
    assert fp.superseded(live(files=record), OURS, '100', files, lambda p: DATA, ancestor_fn=descends)[0]
    ok, detail = fp.superseded(live(files=record), OURS, '100', files, lambda p: b'tampered', ancestor_fn=descends)
    assert not ok and 'does not match' in detail                                                   # integrity
    ok, detail = fp.superseded(live(), OURS, '100', files, lambda p: DATA, ancestor_fn=descends)
    assert not ok and 'not recorded' in detail                                                     # unverifiable


@pytest.mark.parametrize('record,why', [
    (None, 'unreadable'),
    ({k: v for k, v in live().items() if k != 'lane'}, 'incomplete'),                              # completeness
    (live(run_id='100'), 'this deployment'),                                                       # it is ours
    (live(commit=OLDER), 'does not contain'),                                                      # older information
])
def test_older_incomplete_or_own_records_never_supersede(record, why):
    ok, detail = fp.superseded(record, OURS, '100', ['deploy-version.json'], lambda p: b'', ancestor_fn=descends)
    assert not ok and why in detail


def test_ancestry_that_cannot_be_checked_is_not_accepted():
    def unavailable(older, newer):
        raise OSError('compare API unavailable')
    ok, detail = fp.superseded(live(), OURS, '100', ['deploy-version.json'], lambda p: b'', ancestor_fn=unavailable)
    assert not ok and 'ancestry unavailable' in detail


def test_latency_is_measured_when_the_data_went_live_not_when_read_back_gave_up(monkeypatch):
    monkeypatch.setattr(fp.time, 'sleep', lambda s: None)
    ticks = iter(range(1796529600, 1796529700))                                  # one second per clock read
    files = [{'path': 'fast-results.json', 'sha256': hashlib.sha256(DATA).hexdigest()},
             {'path': 'deploy-version.json', 'sha256': '0'}]                     # replaced by a successor: never matches
    receipt = fp.confirm('https://site/', files, '2026-12-06T03:59:20+00:00', fetch=lambda url: DATA, attempts=5,
                         clock=lambda: float(next(ticks)))
    assert receipt['unconfirmed'] == ['deploy-version.json']
    assert receipt['commit_to_live_seconds'] == 40.0                             # first pass, not after five attempts


def test_confirm_command_accepts_only_a_verified_supersession(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(fp.time, 'sleep', lambda s: None)
    (tmp_path / 'site').mkdir()
    (tmp_path / 'site' / 'deploy-version.json').write_text(json.dumps(fp.version(OURS, '100', 'github-pages-fast', 'fast')))
    (tmp_path / 'fast-files.json').write_text(json.dumps([{'path': 'fast-results.json', 'sha256': hashlib.sha256(DATA).hexdigest()}]))

    class Body:
        def __init__(self, data): self.data = data
        def read(self): return self.data
        def __enter__(self): return self
        def __exit__(self, *a): return False
    successor = live()
    monkeypatch.setattr(fp, 'urlopen', lambda req, timeout=0: Body(
        json.dumps(successor).encode() if 'deploy-version' in req.full_url else DATA))
    monkeypatch.setattr(fp, 'is_ancestor', descends)
    monkeypatch.setattr(fp.superseded, '__defaults__', (descends,))
    args = ['confirm', '--site', 'site', '--head', OURS, '--run-id', '100', '--lane', 'fast',
            '--commit-time', '2026-12-05T04:36:00+00:00']
    assert fp.main(args) == 0
    receipt = json.loads((tmp_path / 'fast-publication-receipt.json').read_text())
    assert receipt['confirmed'] and receipt['superseded'] == ['deploy-version.json'] and 'run 200' in receipt['supersession']
    successor = live(commit=OLDER)                                              # an older deployment replaced ours
    assert fp.main(args) == 1
    receipt = json.loads((tmp_path / 'fast-publication-receipt.json').read_text())
    assert not receipt['confirmed'] and 'does not contain' in receipt['supersession']


def test_guard_and_rollback_are_unchanged():
    assert not fp.guard(live(), OURS, ancestor_fn=lambda older, newer: (older, newer) == (OURS, NEWER))
    workflow = (ROOT / '.github/workflows/dashboard.yml').read_text()
    assert 'name: Never replace newer information' in workflow and 'fast_publish rollback' in workflow


# ---- 2. No status redeployment while a deployment is already waiting ---------------------------------------------

def test_a_waiting_deployment_run_carries_the_status_change():
    runs = [{'id': 7, 'status': 'in_progress', 'head_branch': 'main'}, {'id': 8, 'status': 'queued', 'head_branch': 'main'}]
    assert fm.queued_publication(runs) == 8
    assert fm.queued_publication(runs, me=8) is None                           # never the calling run itself
    assert fm.queued_publication(runs[:1]) is None                             # a running one may be past the status step
    assert fm.queued_publication([{'id': 9, 'status': 'queued', 'head_branch': 'v5-development'}]) is None


def test_monitor_dispatches_a_status_refresh_only_when_no_deployment_is_waiting(monkeypatch):
    source = (ROOT / 'src/cfb_analytics/freshness_monitor.py').read_text()
    block = source.split('critical(alerts) != before:', 1)[1].split('except Exception', 1)[0]
    assert block.index('queued_publication(') < block.index('providers.dispatch("dashboard.yml"')


# ---- 3. The keeper audits the commit, never a failed refresh's uncommitted files ---------------------------------

def _git(cwd, *args):
    return subprocess.run(['git', *args], cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()


def test_uncommitted_refresh_output_is_never_audited_against_the_live_site(tmp_path):
    _git(tmp_path, 'init', '-q')
    _git(tmp_path, '-c', 'user.name=t', '-c', 'user.email=t@t', 'commit', '-q', '--allow-empty', '-m', 'base')
    (tmp_path / 'fast-results.json').write_text('committed')
    _git(tmp_path, 'add', '.')
    _git(tmp_path, '-c', 'user.name=t', '-c', 'user.email=t@t', 'commit', '-q', '-m', 'data')
    head = _git(tmp_path, 'rev-parse', 'HEAD')
    seen = []
    audit = lambda root=None, **kw: seen.append((root, (Path(root or tmp_path) / 'fast-results.json').read_text())) or {}
    wk.committed_audit(head, None, cwd=tmp_path, audit=audit)
    assert seen[-1] == (None, 'committed')                                      # clean workspace: audited in place
    (tmp_path / 'fast-results.json').write_text('refreshed but rejected by the test gate')
    wk.committed_audit(head, None, cwd=tmp_path, audit=audit)
    assert seen[-1][0] is not None and seen[-1][1] == 'committed'               # dirty: a clean copy of HEAD
    assert (tmp_path / 'fast-results.json').read_text().startswith('refreshed')  # the workspace is untouched
    assert _git(tmp_path, 'worktree', 'list').count('\n') == 0                  # the clean copy is removed


def test_keeper_uses_the_committed_audit():
    source = (ROOT / 'src/cfb_analytics/watch_keeper.py').read_text()
    main = source.split('def main():', 1)[1]
    assert 'committed_audit(head' in main and 'integrity_audit.audit(' not in main


# ---- 4. A refresh deploys only what it published -----------------------------------------------------------------

def test_refresh_jobs_dispatch_a_deployment_only_after_publishing_a_commit():
    workflow = (ROOT / '.github/workflows/refresh-data.yml').read_text()
    steps = re.findall(r'- name: Deploy the site when automation started this run\n(?:        #.*\n)*        if: ([^\n]+)', workflow)
    assert len(steps) == 2 and all("steps.commit.outputs.published == 'true'" in s for s in steps)
    commits = workflow.split('id: commit')[1:]
    assert len(commits) == 2
    for body in commits:
        step = body.split('- name: Deploy the site', 1)[0]
        assert 'before="$(git rev-parse HEAD)"' in step and 'published=true' in step
        assert step.index('before=') < step.index('publish_refresh_snapshot.sh') < step.index('published=true')


# ---- 5. Every finished watcher run is recorded in the latency ledger ---------------------------------------------

def test_recorder_catches_up_every_finished_watcher_run_once():
    from datetime import datetime, timezone
    from cfb_analytics import latency_ledger as ll
    now = datetime(2026, 12, 5, 12, 0, tzinfo=timezone.utc)
    runs = [{'id': 47407409458, 'status': 'completed', 'created_at': '2026-12-04T19:01:00Z'},     # Friday's measurements
            {'id': 47462772949, 'status': 'in_progress', 'created_at': '2026-12-05T07:01:00Z'},   # still watching
            {'id': 47168590589, 'status': 'completed', 'created_at': '2026-12-02T01:00:00Z'},     # already merged
            {'id': 40000000000, 'status': 'completed', 'created_at': '2026-10-01T01:00:00Z'}]     # artifact expired
    ledger = {'items': {}, 'runs': ['47168590589'], 'outages': []}
    assert ll.pending_runs(ledger, runs, now=now) == ['47407409458']
    report = {'events': [], 'source_health': {'cfbd': {'failures': 1, 'last_error': 'timeout'}}}
    ll.merge(ledger, report, '47407409458')
    ll.merge(ledger, report, '47407409458')                                     # a second recorder pass
    assert ledger['runs'] == ['47168590589', '47407409458'] and len(ledger['outages']) == 1
    assert ll.pending_runs(ledger, runs, now=now) == []


def test_recorder_drains_a_backlog_oldest_first_and_reads_every_page():
    """Review of PR #145: a run older than the newest page is still found, and a backlog larger than one pass drains
    oldest first instead of the oldest runs being skipped forever."""
    from datetime import datetime, timezone
    from cfb_analytics import latency_ledger as ll
    now = datetime(2026, 12, 5, 12, 0, tzinfo=timezone.utc)
    runs = [{'id': 100 + i, 'status': 'completed', 'created_at': f'2026-12-{1 + i // 10:02d}T{i % 10:02d}:00:00Z'} for i in range(25)]
    ledger = {'items': {}, 'runs': [], 'outages': []}
    first = ll.pending_runs(ledger, runs, now=now)
    assert first == [str(100 + i) for i in range(10)]
    ledger['runs'] += first
    assert ll.pending_runs(ledger, runs, now=now) == [str(110 + i) for i in range(10)]
    text = (ROOT / '.github/workflows/latency-ledger.yml').read_text()
    listing = text.split('runs.json', 1)[0].rsplit('gh api', 1)[1]
    assert '--paginate' in listing and 'created=%3E%3D$since' in listing


def test_recorder_marks_a_run_absent_only_when_its_artifact_list_confirms_it():
    """Review of PR #145: a failed download must not record a run as merged; only a confirmed missing (or expired)
    event-ledger artifact does, and the merge step skips anything neither retrieved nor confirmed absent."""
    text = (ROOT / '.github/workflows/latency-ledger.yml').read_text()
    retrieve = text.split('- name: Merge and commit', 1)[0]
    absent = retrieve.index('touch "/tmp/watcher/$id/ABSENT"')
    assert retrieve.index('actions/runs/$id/artifacts') < absent and '[ "$kept" = 0 ]' in retrieve
    assert 'left pending for the next pass' in retrieve
    merge = text.split('- name: Merge and commit', 1)[1]
    assert 'elif [ -f "/tmp/watcher/$id/ABSENT" ]; then' in merge
    assert merge.index('-f "/tmp/watcher/$id/ABSENT"') < merge.index('merge --absent')
