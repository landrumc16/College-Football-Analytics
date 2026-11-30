"""Current-season intelligence derived from the published polls must never be shown as current while it lags them.

The Report Cards / Hype Index (web/public/v5-program-report-cards.json) and ranking depth (hype-ranking-depth.json)
are recalculated from the verified poll snapshot in the same commit (refresh-polls.yml). If that recalculation fails,
the verified poll still publishes, and this module marks the derived files as an update pending:

- the snapshot (served as poll-snapshot.json) records `derived_analytics: {status: update_pending, ...}`, which makes
  the watcher retry the recalculation every 30 minutes;
- the Report Card period label and every ranking-depth "so far" line say the grades use older polls;
- the Report Cards carry the same `update_pending` record, which the offline replay test accepts only together with the
  snapshot marker (completed-season history must still replay exactly).

A successful recalculation regenerates the files without the record, and `mark` then clears the snapshot marker.
Stdlib only, and it never raises from the command line: marking must not block publication of a verified poll.
"""
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

SNAPSHOT = Path('data/poll-2026-snapshot.json')
CARDS = Path('web/public/v5-program-report-cards.json')
DEPTH = Path('web/public/hype-ranking-depth.json')
POLLS = (('AP', 'ap_top25'), ('Coaches', 'coaches_top25'))
SO_FAR = 'so far (provisional)'
SO_FAR_PENDING = 'so far (provisional; uses older polls, update pending)'


def analytics_weeks(cards):
    ending = (cards.get('current_season') or {}).get('season_ending') or {}
    return {label: (ending.get(label) or {}).get('week') for label, _ in POLLS}


def published_weeks(snapshot):
    weeks = snapshot.get('poll_weeks') or {}
    return {label: weeks.get(key) for label, key in POLLS}


def lagging(snapshot, cards):
    """{poll: {analytics_week, published_week}} for each poll the derived analytics have not caught up with."""
    analytics, published = analytics_weeks(cards), published_weeks(snapshot)
    return {label: {'analytics_week': analytics[label], 'published_week': published[label]}
            for label, _ in POLLS
            if published[label] is not None and (analytics[label] is None or analytics[label] < published[label])}


def needs_recalculation(snapshot, cards):
    return bool(lagging(snapshot, cards)) or 'derived_analytics' in snapshot


def pending_label(cards, lag):
    season = cards['current_season']['season']
    used = ', '.join(f"{p} week {w['analytics_week']}" for p, w in lag.items())
    newer = ', '.join(f"{p} week {w['published_week']}" for p, w in lag.items())
    return (f"Seasons 2016–{season}; {season} is provisional. Update pending: these grades still use older polls ({used}); "
            f"newer polls ({newer}) are published and the grades are being recalculated.")


def mark(snapshot, cards, depth, now):
    """Apply or clear the update-pending state in place; returns 'pending' or 'current'."""
    lag = lagging(snapshot, cards)
    if not lag:
        snapshot.pop('derived_analytics', None)
        return 'current'
    since = (snapshot.get('derived_analytics') or {}).get('since') or now.isoformat(timespec='seconds')
    record = {'status': 'update_pending', 'polls': lag, 'since': since}
    snapshot['derived_analytics'] = record
    cards['current_season']['update_pending'] = record
    cards['current_season']['labels']['current'] = pending_label(cards, lag)
    if depth is not None:
        depth['update_pending'] = record
        for view in depth.get('views', {}).values():
            for program in view.get('programs', {}).values():
                for show in (program.get('show') or {}).values():
                    if isinstance(show.get('now'), str):
                        show['now'] = show['now'].replace(SO_FAR, SO_FAR_PENDING)
    return 'pending'


def unmark_depth(depth):
    """The ranking-depth file as built, without the update-pending marker (used by its offline replay test)."""
    text = json.dumps({k: v for k, v in depth.items() if k != 'update_pending'})
    return json.loads(text.replace(SO_FAR_PENDING, SO_FAR))


def _read(path):
    return json.loads(path.read_text())


def _write(path, data, **style):
    # Each file keeps the format its own writer uses (poll_refresh, reconcile_v5_historical_sources, build_ranking_depth).
    path.write_text(json.dumps(data, **style) + '\n')


def main(argv=None):
    command = (argv or sys.argv[1:] or ['check'])[0]
    try:
        snapshot, cards = _read(SNAPSHOT), _read(CARDS)
        if command == 'check':                       # exit 1: the derived analytics need (re)calculation
            return 1 if needs_recalculation(snapshot, cards) else 0
        depth = _read(DEPTH) if DEPTH.exists() else None
        state = mark(snapshot, cards, depth, datetime.now(timezone.utc))
        _write(SNAPSHOT, snapshot, indent=2)
        if state == 'pending':
            _write(CARDS, cards, indent=2, sort_keys=True)
            if depth is not None:
                _write(DEPTH, depth, separators=(',', ':'), sort_keys=True)
            print(f"::warning::Current-season intelligence marked update pending: {snapshot['derived_analytics']['polls']}")
        else:
            print('Current-season intelligence matches the published polls.')
    except Exception as error:                       # never block publication of a verified poll
        print(f"::warning::derived analytics freshness {command} failed: {str(error)[:200]}")
    return 0


if __name__ == '__main__':
    sys.exit(main())
