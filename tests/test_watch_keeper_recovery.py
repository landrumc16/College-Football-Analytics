"""Missed scheduled refreshes are re-started by the keeper (Dec 1: GitHub never started the 11:23 data refresh)."""
from datetime import datetime, timezone

from cfb_analytics import watch_keeper as wk

CRONS = {'refresh-data.yml': ['23 11 * * *'], 'v8-stats-refresh.yml': ['41 10 * 8-12 0,1,2', '41 16 * 8-12 0,1']}
NOW = datetime(2026, 12, 2, 4, 30, tzinfo=timezone.utc)        # Wednesday, the morning after the CFP release


def run(created, event='schedule', status='completed'):
    return {'created_at': created, 'event': event, 'status': status}


def test_the_missed_daily_refreshes_of_december_1_are_started_once():
    sent = []
    runs = {'refresh-data.yml': [run('2026-12-01T00:08:06Z')],                # last run before the missed 11:23
            'v8-stats-refresh.yml': [run('2026-12-01T07:16:36Z')]}           # Monday's 16:41 run, 14 h late
    actions = wk.recover_missed(runs, NOW, CRONS, lambda wf, inputs: sent.append(wf))
    assert sent == ['refresh-data.yml', 'v8-stats-refresh.yml'] and len(actions) == 2
    # The recovery run counts as the run since the missed schedule: no second start.
    runs = {w: [run('2026-12-02T04:30:05Z', 'workflow_dispatch')] + r for w, r in runs.items()}
    assert wk.recover_missed(runs, NOW, CRONS, lambda wf, inputs: sent.append(wf)) == [] and len(sent) == 2


def test_nothing_is_started_when_the_schedule_ran_is_running_or_is_not_overdue():
    sent = []
    ran = {'refresh-data.yml': [run('2026-12-01T11:31:00Z')], 'v8-stats-refresh.yml': [run('2026-12-01T10:44:00Z')]}
    assert wk.recover_missed(ran, NOW, CRONS, lambda *a: sent.append(a)) == []
    busy = {'refresh-data.yml': [run('2026-12-01T00:08:06Z', status='in_progress')], 'v8-stats-refresh.yml': [run('2026-12-01T10:44:00Z')]}
    assert wk.recover_missed(busy, NOW, CRONS, lambda *a: sent.append(a)) == []
    early = datetime(2026, 12, 1, 12, 0, tzinfo=timezone.utc)              # 37 minutes after 11:23: within the grace
    assert wk.recover_missed({'refresh-data.yml': [run('2026-12-01T00:08:06Z')], 'v8-stats-refresh.yml': [run('2026-12-01T10:44:00Z')]},
                             early, CRONS, lambda *a: sent.append(a)) == []
    assert sent == []


def test_the_dropped_poll_refresh_slot_of_december_3_is_started_once_without_spending_the_protected_floor():
    """#126: GitHub never started the 22:41 UTC refresh-polls slot; the keeper restarts it once, with default inputs."""
    from cfb_analytics import freshness_monitor
    assert 'refresh-polls.yml' in wk.RECOVERABLE
    crons = {'refresh-polls.yml': freshness_monitor.workflow_crons()['refresh-polls.yml']}
    now = datetime(2026, 12, 3, 23, 43, tzinfo=timezone.utc)
    sent = []
    runs = {'refresh-polls.yml': [run('2026-12-03T21:48:14Z'), run('2026-12-03T20:02:43Z', 'workflow_dispatch')]}
    actions = wk.recover_missed(runs, now, crons, lambda wf, inputs: sent.append((wf, inputs)))
    assert sent == [('refresh-polls.yml', None)] and 'due Dec 03 22:41' in actions[0]
    runs['refresh-polls.yml'].insert(0, run('2026-12-03T23:43:30Z', 'workflow_dispatch'))
    assert wk.recover_missed(runs, now, crons, lambda wf, inputs: sent.append((wf, inputs))) == [] and len(sent) == 1
    busy = {'refresh-polls.yml': [run('2026-12-03T23:40:00Z', 'workflow_dispatch', 'queued')] + runs['refresh-polls.yml'][1:]}
    assert wk.recover_missed(busy, now, crons, lambda *a: sent.append(a)) == [] and len(sent) == 1
