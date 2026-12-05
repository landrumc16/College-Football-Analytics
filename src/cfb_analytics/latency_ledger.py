"""Publication-latency ledger with a complete denominator (Version 10, V10-2.5).

  python -m cfb_analytics.latency_ledger merge event-ledger.json     # end of every watcher run: record what it measured
  python -m cfb_analytics.latency_ledger report [--days 14]          # objective report (also in monitor-status health)

Objective: at least 95% of completed FBS game results and new ranking releases are live within five minutes of
authoritative availability. This module makes that measurable without flattering it:

- **Denominator:** every completed game involving an FBS team (FBS-vs-FCS included; regular season and postseason)
  and every ranking release due in the window (AP and Coaches weekly and final polls, every CFP rankings release, the
  official CFP selections), taken from the schedule and release calendar, not from what happened to be published.
  Games without a kickoff time are listed as excluded with the reason, never dropped silently.
- **Numerator:** items whose *bounded* total time (from the last source check that did not show them to the live site)
  is at most 300 seconds.
- Items published without an availability bound are reported as **unbounded** (not counted as within 5 minutes);
  items never published are **missed**; both stay in the denominator. Source outages are listed, never excluded.
- The objective is **unverified** until the window holds representative evidence (at least 100 games and 6 ranking
  releases), however good the percentage looks.

Sources merged into `operations/latency-ledger.json`: the watcher's events (CFBD-confirmed finals, polls, CFP
releases, with `available_after` from consecutive observations) and the official-calendar research step (the last
research round that did not find the final bounds its availability; the rapid batch's live confirmation is its
publication time).
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LEDGER = ROOT / 'operations' / 'latency-ledger.json'
TARGET_SECONDS = 300
OBJECTIVE = 0.95
REPRESENTATIVE = {'games': 100, 'rankings': 6}
GAME_SETTLE = timedelta(hours=4)          # a game counts as completed (due) this long after kickoff


def _t(value):
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(str(value).replace('Z', '+00:00'))
        return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)
    except ValueError:
        return None


def _iso(value):
    return value.isoformat() if value else None


def item_key(kind, detail):
    if kind in ('final', 'correction', 'game'):
        return f"game:{int(detail['game_id'])}"
    if kind == 'poll':
        return f"poll:{detail['poll']}:{int(detail['week'])}"
    if kind == 'cfp':
        return f"cfp:{detail['release']}"
    return None


def observations(watcher_report, run_id=None):
    """Measured items from one watcher report (event-ledger.json)."""
    out = []
    for e in watcher_report.get('events', []):
        key = item_key(e.get('kind'), e.get('detail') or {})
        if key is None or e.get('kind') == 'correction':
            continue
        out.append({'key': key, 'source': e.get('source'), 'available_after': e.get('available_after'),
                    'detected_at': e.get('detected_at'), 'published_at': e.get('published_at'), 'run_id': run_id,
                    'path': 'watcher'})
    research = watcher_report.get('ai_research') or {}
    batches = {b.get('queued_at'): b.get('batch_id') for b in research.get('batches', [])}
    by_game = {}
    for d in research.get('decisions', []):
        if 'game_id' in d and d.get('researched_at'):
            by_game.setdefault(int(d['game_id']), []).append(d)
    for game_id, rows in by_game.items():
        rows.sort(key=lambda d: d['researched_at'])
        first = next((d for d in rows if d.get('decision') == 'publish'), None)
        if first is None:
            continue
        before = [d['researched_at'] for d in rows if d['researched_at'] < first['researched_at']
                  and d.get('decision') not in ('publish', 'research_error')]
        # The batch is often confirmed live by a later watcher run: merge() joins it through `batch_id`.
        out.append({'key': f'game:{game_id}', 'source': 'official_feeds', 'available_after': max(before) if before else None,
                    'detected_at': first['researched_at'], 'published_at': None,
                    'batch_id': batches.get(first['researched_at']), 'run_id': run_id, 'path': 'official_calendar'})
    return out


def merge(ledger, report, run_id=None):
    """Fold one watcher report into the ledger: per item keep the earliest publication and the tightest bound.
    A run already merged is skipped, so a catch-up pass can never count a run's outages twice."""
    if run_id and str(run_id) in map(str, ledger.get('runs', [])):
        return ledger
    items = ledger.setdefault('items', {})
    published_batches = ledger.setdefault('batches_published', {})
    for b in (report.get('rapid_results') or {}).get('events', []):
        if b.get('batch_id') and b.get('published_at'):
            published_batches.setdefault(b['batch_id'], b['published_at'])
    for obs in observations(report, run_id):
        cur = items.get(obs['key'])
        if cur is None or (_t(obs['published_at']) and (not _t(cur.get('published_at'))
                                                       or _t(obs['published_at']) < _t(cur['published_at']))):
            items[obs['key']] = obs
    for item in items.values():                                  # a batch confirmed live in this or a later run
        if not item.get('published_at') and item.get('batch_id') in published_batches:
            item['published_at'] = published_batches[item['batch_id']]
    outages = ledger.setdefault('outages', [])
    for name, health in (report.get('source_health') or {}).items():
        if health.get('failures'):
            outages.append({'source': name, 'failures': health['failures'], 'last_error': health.get('last_error'),
                            'run_id': run_id, 'at': report.get('generated_at')})
    ledger['outages'] = outages[-500:]
    runs = ledger.setdefault('runs', [])
    if run_id and run_id not in runs:
        runs.append(run_id)
    ledger['runs'] = runs[-500:]
    ledger['schema_version'] = 1
    # Measurement starts with the first merged watcher run: earlier items were never measured by this ledger.
    started = [t for t in (_t(ledger.get('started_at')), _t(report.get('started_at')), _t(report.get('generated_at'))) if t]
    if started and not ledger.get('started_at'):
        ledger['started_at'] = _iso(min(started))
    return ledger


def denominator(games, fbs, now, start, end, cfp_dates=None, poll_due=None, selections_at=None, postseason=()):
    """Every item that should have been published in [start, end), from the schedule and release calendar:

    - every completed game involving an FBS team (FBS-vs-FCS included), regular season and postseason;
    - AP and Coaches weekly polls, and their final polls once every postseason game has kicked off;
    - every CFP rankings release and the official CFP selections.

    Games without a kickoff time cannot be timed: completed ones are counted (never as within five minutes) and every
    one is listed under the reserved key '_excluded' with a reason, so they can neither be dropped nor inflate the rate."""
    from .poll_refresh import CFP_DATES, poll_due_at
    from .event_watcher import cfp_announcement
    poll_due = poll_due or poll_due_at
    cfp_dates = CFP_DATES if cfp_dates is None else cfp_dates
    due, excluded, last_kickoff = {}, [], {}
    for g in list(games) + [dict(p, season_type='postseason') for p in postseason]:
        if not (g.get('home') in fbs or g.get('away') in fbs):
            continue
        kickoff = _t(g.get('start_date'))
        if kickoff is None:
            # Owner safeguard: an untimed game can never shrink the denominator. A completed one is counted (it can
            # only be unmeasured or missed, never within five minutes) and stays listed for coverage reporting.
            key = f"game:{g.get('game_id')}"
            excluded.append({'key': key, 'reason': 'no scheduled kickoff time', 'counted': bool(g.get('completed'))})
            if g.get('completed'):
                due[key] = {'kind': 'game', 'due_at': None, 'untimed': True}
            continue
        if g.get('season_type', 'regular') == 'regular' and isinstance(g.get('week'), int):
            last_kickoff[g['week']] = max(last_kickoff.get(g['week'], kickoff), kickoff)
        if start <= kickoff + GAME_SETTLE < end and kickoff + GAME_SETTLE <= now:
            due[f"game:{int(g['game_id'])}"] = {'kind': 'game', 'due_at': kickoff + GAME_SETTLE}
    for week, kickoff in last_kickoff.items():
        at = poll_due(kickoff)
        if start <= at < end and at <= now:
            for poll in ('ap_top25', 'coaches_top25'):
                due[f'poll:{poll}:{week + 1}'] = {'kind': 'ranking', 'due_at': at}
    post_kickoffs = [k for k in (_t(p.get('start_date')) for p in postseason) if k]
    if post_kickoffs and len(post_kickoffs) == len(postseason):
        at = poll_due(max(post_kickoffs))
        if start <= at < end and at <= now:
            for poll in ('ap_top25', 'coaches_top25'):
                due[f'poll:{poll}:final'] = {'kind': 'ranking', 'due_at': at}
    for year in sorted({start.year, end.year}):
        for month, day in cfp_dates:
            at = cfp_announcement(date(year, month, day))
            if start <= at < end and at <= now:
                due[f'cfp:{date(year, month, day).isoformat()}'] = {'kind': 'ranking', 'due_at': at}
    if selections_at and start <= selections_at < end and selections_at <= now:
        due['selections:official'] = {'kind': 'ranking', 'due_at': selections_at}
    if excluded:
        due['_excluded'] = excluded
    return due


def classify(item, published_now=False):
    """within | late | unbounded (published, availability not bounded) | unmeasured (published, publication time not
    recorded) | missed (not published). Only `within` counts toward the objective; every status stays in the count."""
    published, bound = _t(item.get('published_at')), _t(item.get('available_after'))
    if item.get('untimed'):
        return ('unmeasured' if published_now or published else 'missed'), None
    if published is None:
        return ('unmeasured' if published_now else 'missed'), None
    if bound is None:
        return 'unbounded', (published - _t(item['detected_at'])).total_seconds() if _t(item.get('detected_at')) else None
    total = (published - bound).total_seconds()
    return ('within' if total <= TARGET_SECONDS else 'late'), total


def report(ledger, due, now=None, published=frozenset()):
    """`published` holds the keys the site publishes now (so an unrecorded publication is `unmeasured`, not missed)."""
    now = now or datetime.now(timezone.utc)
    counts = {'within': 0, 'late': 0, 'unbounded': 0, 'unmeasured': 0, 'missed': 0}
    by_kind = {'game': dict(counts), 'ranking': dict(counts)}
    rows = []
    excluded = due.get('_excluded', [])
    due = {k: v for k, v in due.items() if k != '_excluded'}
    for key, info in sorted(due.items()):
        item = dict(ledger.get('items', {}).get(key) or {}, **({'untimed': True} if info.get('untimed') else {}))
        status, seconds = classify(item, key in published)
        counts[status] += 1
        by_kind[info['kind']][status] += 1
        rows.append({'key': key, 'kind': info['kind'], 'status': status, 'seconds': seconds and round(seconds),
                     'path': item.get('path')})
    total = len(due)
    games = sum(by_kind['game'].values())
    rankings = sum(by_kind['ranking'].values())
    representative = games >= REPRESENTATIVE['games'] and rankings >= REPRESENTATIVE['rankings']
    share = counts['within'] / total if total else None
    return {'generated_at': now.isoformat(timespec='seconds'), 'target_seconds': TARGET_SECONDS, 'objective': OBJECTIVE,
            'denominator': total, 'counts': counts, 'by_kind': by_kind, 'within_share': share and round(share, 4),
            'representative': representative,
            'objective_status': ('unverified: insufficient evidence' if not representative
                                 else 'met' if share is not None and share >= OBJECTIVE else 'not met'),
            'outages': ledger.get('outages', [])[-20:], 'excluded': excluded, 'items': rows}


def load(path=LEDGER):
    try:
        return json.loads(Path(path).read_text())
    except (OSError, ValueError):
        return {'schema_version': 1, 'items': {}, 'outages': [], 'runs': []}


def window_report(days=14, now=None, root=ROOT):
    now = now or datetime.now(timezone.utc)
    games = json.loads((root / 'data' / 'cfbd-2026-games.json').read_text())['games']
    try:
        postseason = json.loads((root / 'data' / 'cfbd-2026-postseason.json').read_text()).get('games', [])
    except (OSError, ValueError):
        postseason = []
    from .cfp_selections import SELECTION_DAY, ANNOUNCED_HOUR_CT
    from .event_calendar import CENTRAL
    selections_at = datetime(SELECTION_DAY.year, SELECTION_DAY.month, SELECTION_DAY.day, ANNOUNCED_HOUR_CT, tzinfo=CENTRAL).astimezone(timezone.utc)
    fbs = {r['team'] for r in json.loads((root / 'data' / 'season-2026-report.json').read_text())['rankings']}
    ledger = load(root / 'operations' / 'latency-ledger.json')
    started = _t(ledger.get('started_at'))
    start = max(now - timedelta(days=days), started) if started else now      # nothing measured yet: empty window
    due = denominator(games, fbs, now, start, now, selections_at=selections_at, postseason=postseason)
    result = report(ledger, due, now, published_keys(root))
    result['window_days'], result['window_start'] = days, _iso(start)
    return result


def published_keys(root=ROOT):
    """Items the repository publishes now: final scores in the season report or the rapid results, every poll week
    up to the published one, and every CFP release with publication evidence."""
    import glob
    keys = set()
    try:
        report_doc = json.loads((root / 'data' / 'season-2026-report.json').read_text())
        keys |= {f"game:{int(g['game_id'])}" for g in report_doc.get('schedule', []) if g.get('completed') and g.get('home_score') is not None}
    except (OSError, ValueError):
        pass
    try:
        fast = json.loads((root / 'web' / 'public' / 'fast-results.json').read_text())
        keys |= {f"game:{int(e['game_id'])}" for e in fast.get('events', []) if isinstance(e, dict) and e.get('game_id')}
    except (OSError, ValueError):
        pass
    try:
        polls = json.loads((root / 'data' / 'poll-2026-snapshot.json').read_text())
        for poll, week in (polls.get('poll_weeks') or {}).items():
            keys |= {f'poll:{poll}:{w}' for w in range(1, int(week) + 1)}
    except (OSError, ValueError):
        pass
    if (root / 'data' / 'cfp-selections-2026.json').exists():
        keys.add('selections:official')
    try:
        post = json.loads((root / 'data' / 'cfbd-2026-postseason.json').read_text())
        keys |= {f"game:{int(g['game_id'])}" for g in post.get('games', []) if g.get('completed') and g.get('home_score') is not None}
    except (OSError, ValueError):
        pass
    for path in glob.glob(str(root / 'docs' / 'evidence' / 'cfp-publication-*.json')):
        keys.add('cfp:' + Path(path).stem.replace('cfp-publication-', ''))
    return keys


def pending_runs(ledger, watcher_runs, now=None, limit=10, max_age_days=30):
    """Finished watcher runs not yet merged, oldest first (the oldest `limit`, so a backlog drains over successive
    passes; within the artifacts' 30-day retention).

    The recorder is started by a finished watcher run, but GitHub raises no workflow_run event for runs started with
    GITHUB_TOKEN: every chained or keeper-started watcher (Dec 5: run 47407409458, which measured the Friday title
    games) went unrecorded. Each recorder pass therefore also merges every finished run it has not seen."""
    now = now or datetime.now(timezone.utc)
    merged = set(map(str, ledger.get('runs', [])))
    rows = [r for r in watcher_runs if r.get('status') == 'completed' and str(r.get('id')) not in merged
            and r.get('head_branch', 'main') == 'main'
            and (t := _t(r.get('created_at'))) and now - t <= timedelta(days=max_age_days)]
    rows.sort(key=lambda r: r.get('created_at') or '')
    return [str(r['id']) for r in rows[:limit]]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('command', choices=['merge', 'report', 'pending'])
    ap.add_argument('event_ledger', nargs='?')
    ap.add_argument('--run-id')
    ap.add_argument('--runs', help='pending: GitHub API listing of event-watcher.yml runs (JSON)')
    ap.add_argument('--absent', action='store_true', help='merge: the run kept no event ledger; record it as merged')
    ap.add_argument('--days', type=int, default=14)
    args = ap.parse_args(argv)
    if args.command == 'pending':
        listing = json.loads(Path(args.runs).read_text())
        print('\n'.join(pending_runs(load(), listing.get('workflow_runs', []) if isinstance(listing, dict) else listing)))
        return 0
    if args.command == 'merge' and args.absent:
        ledger = merge(load(), {}, args.run_id)               # nothing measured; never retried
        LEDGER.write_text(json.dumps(ledger, indent=1, sort_keys=True) + '\n')
        print(f'latency ledger: run {args.run_id} kept no event ledger')
        return 0
    if args.command == 'merge':
        try:
            event_report = json.loads(Path(args.event_ledger).read_text())
        except (OSError, ValueError, TypeError) as error:
            print(f'latency ledger: no watcher report to merge ({error})')
            return 0
        ledger = merge(load(), event_report, args.run_id)
        LEDGER.write_text(json.dumps(ledger, indent=1, sort_keys=True) + '\n')
        print(f"latency ledger: {len(ledger['items'])} items, {len(ledger['runs'])} runs merged")
        return 0
    result = window_report(args.days)
    summary = {k: v for k, v in result.items() if k != 'items'}
    print(json.dumps(summary, indent=1))
    return 0


if __name__ == '__main__':
    sys.exit(main())
