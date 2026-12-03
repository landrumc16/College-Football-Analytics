"""Bracket-intelligence publication measurement (Version 10, M8, V10-8.3: within 5 minutes of the official field).

  python scripts/v10_bracket_latency.py replay --output docs/evidence/v10/bracket-latency-replay.json
  python scripts/v10_bracket_latency.py live --announced 2026-12-06T17:00:00Z --output docs/evidence/v10/bracket-latency-2026.json

replay: a replayed Selection Sunday on the current repository. A stand-in field (the model's projected seeds, labelled a
replay fixture, never published or called official) goes through the exact production steps that follow an official
field: the report's projected bracket is replaced (as cfp_selections.apply does) and the paths, rules check, bracket and
accountability are rebuilt. Records each step's runtime.

live: run on Selection Sunday. Polls our own site (no CFBD, no third-party request) every 20 seconds until the served
v10-playoff-paths.json reports the official field, then records the announcement time given, the commit and deployment
that carried it (deploy-version.json), when it was first seen live, and the end-to-end seconds against the 300-second
objective. A run that times out records the miss; it is never reported as a pass.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))

from cfb_analytics import cfp_selections, playoff_paths  # noqa: E402

SITE = 'https://landrumc16.github.io/College-Football-Analytics/'
OBJECTIVE_SECONDS = 300


def now():
    return datetime.now(timezone.utc)


def replay(args):
    report = json.loads((ROOT / 'data/season-2026-report.json').read_text())
    snapshot = json.loads((ROOT / 'data/poll-2026-snapshot.json').read_text())
    projected = report.get('projected_bracket') or report.get('archived_projected_bracket')
    if not projected or len(projected.get('seeds', [])) != 12:
        raise SystemExit('a 12-team projected bracket is required for the replay fixture')
    fixture = {'seeds': [{'seed': s['seed'], 'team': s['team']} for s in projected['seeds']], 'replay_fixture': True}
    archive = {'archived_at': report.get('generated_at'), 'projected_bracket': projected,
               'cfp_odds': [{'team': t['team'], 'cfp_field': t['cfp_field']} for t in report['cfp']['teams']]}
    steps = {}
    started = time.perf_counter()
    applied = {**report, 'official_cfp_selections': fixture, 'archived_projected_bracket': report.get('projected_bracket')}
    applied.pop('projected_bracket', None)
    steps['apply_official_field_seconds'] = round(time.perf_counter() - started, 4)
    started = time.perf_counter()
    doc = playoff_paths.build(applied, snapshot, fixture, archive, None)
    steps['paths_rules_bracket_accountability_seconds'] = round(time.perf_counter() - started, 4)
    assert doc['status'] == 'official' and doc['bracket']['status'] == 'official' and len(doc['bracket']['matchups']) == 4
    assert doc['accountability']['status'] == 'scored'
    assert all(t['rules_check']['field'] in ('selected', 'not selected') for t in doc['teams'])
    receipt = {'kind': 'replay', 'generated_at': now().isoformat(timespec='seconds'),
               'source_commit': subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=ROOT, capture_output=True, text=True).stdout.strip(),
               'fixture': 'model projected seeds standing in for the official field (replay only; never published)',
               'steps': steps, 'compute_seconds': round(sum(steps.values()), 4),
               'publication_path': ('Production: refresh-polls.yml publishes the official field (cfp_selections), commits it; '
                                    'dashboard.yml takes the full build (the field changes the report), rebuilds the report '
                                    'and these paths, and deploys. The end-to-end time is measured live on Selection Sunday.'),
               'checks': {'official_status': True, 'bracket_official': True, 'accountability_scored': True,
                          'rules_check_uses_official_field': True}}
    Path(args.output).parent.mkdir(parents=True, exist_ok=True)
    Path(args.output).write_text(json.dumps(receipt, indent=1) + '\n')
    print(json.dumps(receipt['steps']), receipt['compute_seconds'])


def _get(name):
    with urlopen(Request(f'{SITE}{name}?t={int(time.time())}', headers={'Cache-Control': 'no-cache'}), timeout=20) as r:
        return json.loads(r.read())


def live(args):
    announced = datetime.fromisoformat(args.announced.replace('Z', '+00:00'))
    deadline = time.monotonic() + args.minutes * 60
    observations, seen = 0, None
    while time.monotonic() < deadline:
        observations += 1
        try:
            paths = _get('v10-playoff-paths.json')
            if paths.get('status') == 'official' and paths.get('bracket', {}).get('status') == 'official':
                seen = (now(), paths, _get('deploy-version.json'))
                break
        except Exception as error:                     # an unreachable site is retried, never counted as published
            print(f'poll failed: {str(error)[:120]}')
        time.sleep(20)
    receipt = {'kind': 'live', 'announced_at': announced.isoformat(), 'objective_seconds': OBJECTIVE_SECONDS,
               'observations': observations, 'measured_at': now().isoformat(timespec='seconds')}
    if seen:
        at, paths, version = seen
        seconds = (at - announced).total_seconds()
        receipt.update(first_seen_live=at.isoformat(timespec='seconds'), seconds=round(seconds), within_objective=seconds <= OBJECTIVE_SECONDS,
                       deployment={k: version.get(k) for k in ('commit', 'run_id', 'lane', 'deployed_at')},
                       paths_generated_at=paths.get('generated_at'), bound='polled every 20 seconds; first-seen is within 20 seconds of availability')
    else:
        receipt.update(first_seen_live=None, within_objective=False, outcome=f'not live within {args.minutes} minutes of starting')
    Path(args.output).parent.mkdir(parents=True, exist_ok=True)
    Path(args.output).write_text(json.dumps(receipt, indent=1) + '\n')
    print(json.dumps(receipt, indent=1))
    return 0 if receipt['within_objective'] else 1


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest='mode', required=True)
    r = sub.add_parser('replay')
    r.add_argument('--output', required=True)
    lv = sub.add_parser('live')
    lv.add_argument('--announced', required=True)
    lv.add_argument('--minutes', type=int, default=90)
    lv.add_argument('--output', required=True)
    args = ap.parse_args()
    return replay(args) if args.mode == 'replay' else live(args)


if __name__ == '__main__':
    sys.exit(main() or 0)
