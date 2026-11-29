"""Recovery scenarios for the monitoring chain and publication (owner acceptance, Nov 29, 2026).

The chain must not rely only on a running watcher to notice its own absence: every data, poll and deployment workflow
runs the independent keeper, and publication survives a lost push race with a concurrent commit.
"""
import subprocess
from datetime import datetime, timedelta, timezone
from pathlib import Path

from cfb_analytics.event_watcher import chain_successor
from cfb_analytics.watch_keeper import ensure_watcher

ROOT = Path(__file__).resolve().parents[1]
NOW = datetime(2026, 12, 5, 23, 0, tzinfo=timezone.utc)
iso = lambda dt: dt.isoformat().replace('+00:00', 'Z')


class Runs:
    def __init__(self, runs): self.runs, self.sent = runs, []
    def watcher_runs(self): return self.runs
    def dispatch(self, wf, inputs=None): self.sent.append(wf)


def run(i, status, created=NOW - timedelta(hours=3), updated=None):
    return {'id': i, 'status': status, 'created_at': iso(created), 'updated_at': iso(updated or created)}


def test_missing_successor_is_requeued_by_the_running_watcher():
    p = Runs([run(10, 'in_progress'), run(9, 'completed')])        # the queued successor vanished (cancelled, dropped)
    assert chain_successor(p, NOW, 10)[0] == 'queued' and p.sent == ['event-watcher.yml']


def test_unexpectedly_terminated_watcher_hands_over_to_its_queued_successor():
    # The terminated run ended abruptly; its successor (queued at its start) runs and queues the next one.
    p = Runs([run(11, 'in_progress'), run(10, 'completed', updated=NOW - timedelta(minutes=1))])
    assert chain_successor(p, NOW, 11)[0] == 'queued'


def test_entirely_inactive_chain_is_restarted_from_outside_the_watcher():
    runs = [run(12, 'completed', updated=NOW - timedelta(hours=2))]
    sent = []
    action = ensure_watcher(runs, NOW, True, lambda wf, inputs=None: sent.append(wf))
    assert action == 'restarted the watcher chain' and sent == ['event-watcher.yml']
    # A just-ended run is a handoff in progress, and a running or queued watcher is never duplicated.
    assert ensure_watcher([run(12, 'completed', updated=NOW - timedelta(minutes=2))], NOW, True, sent.append) == 'handoff in progress'
    assert ensure_watcher([run(13, 'queued')], NOW, True, sent.append) == 'watcher running or queued' and len(sent) == 1


def test_crash_loop_stops_restarts_instead_of_feeding_them():
    runs = [run(20 + i, 'completed', created=NOW - timedelta(minutes=11 + 8 * i), updated=NOW - timedelta(minutes=11 + 8 * i))
            for i in range(6)]                                       # six starts in the last hour, none just ended
    assert ensure_watcher(runs, NOW, True, lambda *a: None).startswith('not restarted')


def test_every_independent_workflow_runs_the_keeper_even_when_its_own_work_fails():
    """Delayed or dropped scheduled runs: any data, poll or deployment run restarts a stopped chain."""
    for name in ('refresh-data.yml', 'refresh-polls.yml', 'dashboard.yml', 'event-watcher.yml'):
        text = (ROOT / '.github/workflows' / name).read_text()
        assert 'python -m cfb_analytics.watch_keeper' in text, name
        step = text.split('python -m cfb_analytics.watch_keeper')[0].rsplit('- name:', 1)[1]
        if name != 'dashboard.yml':                                  # dashboard runs it as its own job
            assert 'always()' in step, name


def test_watcher_cron_starts_stay_within_the_crash_loop_cap():
    from cfb_analytics.event_watcher import MAX_STARTS_PER_HOUR
    text = (ROOT / '.github/workflows/event-watcher.yml').read_text()
    minutes = [line.split("'")[1].split()[0] for line in text.splitlines() if line.strip().startswith('- cron:')]
    per_hour = max(len(set(m.split(','))) for m in minutes) + len({m for m in minutes}) - 1
    assert per_hour + 1 <= MAX_STARTS_PER_HOUR                        # cron starts plus the chain's own successor


def git(cwd, *args):
    return subprocess.run(['git', *args], cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()


def repo(tmp):
    remote = tmp / 'remote.git'
    git(tmp, 'init', '--bare', '-b', 'main', str(remote))
    seed = tmp / 'seed'
    git(tmp, 'clone', str(remote), str(seed))
    for c in (seed,):
        git(c, 'config', 'user.email', 'bot@example.invalid'); git(c, 'config', 'user.name', 'bot')
    (seed / 'web/public').mkdir(parents=True); (seed / 'data').mkdir()
    (seed / 'web/public/fast-results.json').write_text('{"revision": 0}\n')
    (seed / 'data/poll-2026-snapshot.json').write_text('{"week": 13}\n')
    git(seed, 'add', '.'); git(seed, 'commit', '-m', 'seed'); git(seed, 'push', 'origin', 'main')
    work = tmp / 'work'
    git(tmp, 'clone', str(remote), str(work))
    git(work, 'config', 'user.email', 'bot@example.invalid'); git(work, 'config', 'user.name', 'bot')
    return remote, seed, work


def publish(work):
    return subprocess.run(['bash', str(ROOT / 'scripts/publish_refresh_snapshot.sh')], cwd=work, capture_output=True, text=True)


def test_rapid_publication_survives_a_concurrent_poll_commit_and_a_lost_push_race(tmp_path):
    remote, seed, work = repo(tmp_path)
    (work / 'web/public/fast-results.json').write_text('{"revision": 1}\n')
    git(work, 'add', 'web/public/fast-results.json')
    # A poll publication lands first (different files): the rapid publication rebases onto it.
    (seed / 'data/poll-2026-snapshot.json').write_text('{"week": 14}\n')
    git(seed, 'commit', '-am', 'Refresh verified official poll snapshot'); git(seed, 'push', 'origin', 'main')
    # And its first push loses a race (a one-time rejection by the remote).
    hook = remote / 'hooks/pre-receive'
    hook.write_text(f'#!/bin/sh\nif [ ! -f "{tmp_path}/raced" ]; then touch "{tmp_path}/raced"; echo race >&2; exit 1; fi\n')
    hook.chmod(0o755)
    result = publish(work)
    assert result.returncode == 0, result.stderr
    assert 'lost a race' in result.stderr
    git(seed, 'pull', 'origin', 'main')
    assert (seed / 'web/public/fast-results.json').read_text() == '{"revision": 1}\n'        # rapid result published
    assert (seed / 'data/poll-2026-snapshot.json').read_text() == '{"week": 14}\n'           # poll preserved


def test_overlapping_concurrent_data_is_never_overwritten(tmp_path):
    remote, seed, work = repo(tmp_path)
    (work / 'web/public/fast-results.json').write_text('{"revision": 1}\n')
    git(work, 'add', 'web/public/fast-results.json')
    (seed / 'web/public/fast-results.json').write_text('{"revision": 2}\n')
    git(seed, 'commit', '-am', 'newer rapid publication'); git(seed, 'push', 'origin', 'main')
    result = publish(work)
    assert result.returncode == 1 and 'overlaps newer production data' in result.stderr
    git(seed, 'pull', 'origin', 'main')
    assert (seed / 'web/public/fast-results.json').read_text() == '{"revision": 2}\n'
