"""Intelligence coordinator support (Version 10, M1): specialist registry, shared resource scheduler, decision ledger.

  python -m cfb_analytics.intelligence check                   # validate the registry (CI)
  python -m cfb_analytics.intelligence allow <specialist> --cfbd N --remaining R --days-to-reset D [--window]

The coordinator is the existing event watcher plus the workflows it drives; this module adds no framework. The registry
(`operations/specialists.json`) is data: each specialist names its module, workflow, priority, budget and recovery. The
scheduler answers one question before any discretionary work runs: may this specialist spend these resources now?

- production specialists are never deferred (they keep the existing quota guards of their own workflows);
- enrichment is deferred only when spending would cut into the protected CFBD capacity;
- background work (research, backfill, audits) additionally never runs during an event window and never exceeds its
  own monthly budget, so it can never delay essential monitoring or consume protected acquisition capacity.

Every decision can be appended to the intelligence ledger (`INTELLIGENCE_LEDGER`, JSON lines), which workflows keep as
an artifact; `summarize` aggregates it for the health view.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REGISTRY = ROOT / 'operations' / 'specialists.json'
PRIORITIES = ('production', 'enrichment', 'background')
RESERVE_PER_DAY = 6     # matches event_watcher.RESERVE_PER_DAY (daily baseline + poll and statistics refreshes)
RELEASE_FLOOR = 8       # matches event_watcher.RELEASE_FLOOR (CFBD calls held for release-day publication)
LEDGER_ENV = 'INTELLIGENCE_LEDGER'


def load_registry(path=REGISTRY):
    return json.loads(Path(path).read_text())


def specialists(registry=None):
    registry = load_registry() if registry is None else registry
    return {s['id']: s for s in registry['specialists']}


def validate_registry(registry=None, root=ROOT):
    """Problems with the registry: missing fields, unknown priorities, modules or workflows that do not exist, and any
    scheduled workflow without a declared specialist and recovery mechanism."""
    registry = load_registry() if registry is None else registry
    root, problems, ids = Path(root), [], set()
    for s in registry['specialists']:
        for key in ('id', 'module', 'priority', 'when', 'outputs', 'budget', 'recovery'):
            if key not in s:
                problems.append(f"{s.get('id', '?')}: missing {key}")
        if s.get('id') in ids:
            problems.append(f"{s['id']}: duplicate id")
        ids.add(s.get('id'))
        if s.get('priority') not in PRIORITIES:
            problems.append(f"{s.get('id')}: unknown priority {s.get('priority')!r}")
        module = s.get('module') or ''
        if module.startswith('cfb_analytics.') and importlib.util.find_spec(module) is None:
            problems.append(f"{s['id']}: module {module} not found")
        if module.startswith('scripts.') and not (root / (module.replace('.', '/') + '.py')).exists():
            problems.append(f"{s['id']}: script {module} not found")
        if s.get('workflow') and not (root / '.github' / 'workflows' / s['workflow']).exists():
            problems.append(f"{s['id']}: workflow {s['workflow']} not found")
        ref = (s.get('recovery') or {}).get('reference')
        if not ref or not (root / ref).exists():
            problems.append(f"{s.get('id')}: recovery reference {ref!r} not found")
    declared = {s.get('workflow') for s in registry['specialists'] if s.get('workflow')}
    for workflow in sorted((root / '.github' / 'workflows').glob('*.yml')):
        if 'cron:' in workflow.read_text() and workflow.name not in declared:
            problems.append(f"{workflow.name}: scheduled workflow without a registered specialist and recovery")
    return problems


def protected_capacity(days_to_reset):
    """CFBD calls held back for production until the monthly reset: the daily baseline plus the release floor."""
    return RESERVE_PER_DAY * max(0, days_to_reset) + RELEASE_FLOOR


def allow(specialist, *, cfbd_calls=0, remaining=None, days_to_reset=0, event_window=False, spent_this_month=0):
    """(allowed, reason) for spending `cfbd_calls` now. `remaining` None means the quota is unknown (only production
    and zero-call work may proceed). `spent_this_month` is this specialist's own CFBD use since the reset."""
    priority = specialist['priority']
    if priority == 'production':
        return True, 'production work is never deferred (its own workflow guards apply)'
    if priority == 'background' and event_window:
        return False, 'event window: background work waits until monitoring is idle'
    if cfbd_calls <= 0:
        return True, 'no CFBD calls requested'
    if remaining is None:
        return False, 'CFBD quota unknown: discretionary calls refused'
    floor = protected_capacity(days_to_reset)
    if remaining - cfbd_calls < floor:
        return False, f'would cut into protected capacity ({remaining} remaining, {floor} protected)'
    monthly = (specialist.get('budget') or {}).get('cfbd_calls_per_month')
    if priority == 'background' and monthly is not None and spent_this_month + cfbd_calls > monthly:
        return False, f'monthly background budget exhausted ({spent_this_month}/{monthly})'
    return True, f'within budget ({remaining} remaining, {floor} protected)'


# ---- decision ledger ------------------------------------------------------------------------------------------------
def record(specialist, decision, detail=None, *, at=None, path=None):
    """Append one decision to the intelligence ledger (JSON lines). Never raises: the ledger must not break operations."""
    entry = {'at': (at or datetime.now(timezone.utc)).isoformat(timespec='seconds'), 'specialist': specialist,
             'decision': decision, 'detail': detail or {}}
    try:
        with open(path or os.environ.get(LEDGER_ENV, 'intelligence-ledger.jsonl'), 'a') as handle:
            handle.write(json.dumps(entry, sort_keys=True, default=str) + '\n')
    except OSError:
        pass
    return entry


def read(path):
    try:
        return [json.loads(line) for line in Path(path).read_text().splitlines() if line.strip()]
    except (OSError, ValueError):
        return []


def summarize(entries):
    by = {}
    for e in entries:
        key = f"{e['specialist']}:{e['decision']}"
        by[key] = by.get(key, 0) + 1
    return {'entries': len(entries), 'by_decision': dict(sorted(by.items()))}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('command', choices=['check', 'allow'])
    ap.add_argument('specialist', nargs='?')
    ap.add_argument('--cfbd', type=int, default=0)
    ap.add_argument('--remaining', type=int)
    ap.add_argument('--days-to-reset', type=int, default=0)
    ap.add_argument('--window', action='store_true')
    ap.add_argument('--spent', type=int, default=0)
    args = ap.parse_args(argv)
    if args.command == 'check':
        problems = validate_registry()
        print('\n'.join(problems) or f"specialist registry: {len(load_registry()['specialists'])} specialists, valid")
        return 1 if problems else 0
    spec = specialists()[args.specialist]
    ok, reason = allow(spec, cfbd_calls=args.cfbd, remaining=args.remaining, days_to_reset=args.days_to_reset,
                       event_window=args.window, spent_this_month=args.spent)
    record(spec['id'], 'allowed' if ok else 'deferred', {'cfbd_calls': args.cfbd, 'reason': reason})
    print(('ALLOW ' if ok else 'DEFER ') + reason)
    return 0 if ok else 3


if __name__ == '__main__':
    sys.exit(main())
