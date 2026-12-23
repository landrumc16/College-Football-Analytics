"""Automated data integrity audits (Version 10, V10-2.1).

  python -m cfb_analytics.integrity_audit            # repository audit (CI and every keeper pass)
  python -m cfb_analytics.integrity_audit --live     # also compare the live site with the repository

Repository checks (offline): every served file satisfies its data contract; every team's published record equals its
record computed from the published schedule; each published poll is a complete ranking (ranks 1..25, distinct teams);
every rapid result refers to a known game with valid scores; postseason pairings are not duplicated.

Live checks (a few requests to our own site and GitHub, no CFBD): the live deployment record satisfies its contract;
the live commit is the repository head or an ancestor of it, and a head commit more than 30 minutes old that is still
not live is reported (a lagging deployment); when the live commit is the head, every served data file matches the
repository byte for byte. The season report is the exception that the deployment itself recalculates: a full build
rebuilds it from the committed snapshot with the deployed code (dashboard.yml), so after a code change the committed copy
lags until the next refresh commits it. The live report must then equal that deterministic rebuild at the head commit;
any other difference still fails.

Failures are returned as checks with details; the keeper turns them into freshness alerts and the health view shows them.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.request import Request, urlopen

from . import contracts

ROOT = Path(__file__).resolve().parents[2]
SITE = 'https://landrumc16.github.io/College-Football-Analytics/'
LAG_GRACE = timedelta(minutes=30)
# Repository source -> served path of the data files that every deployment carries verbatim.
# Fields the full build legitimately restamps when it recalculates a file from the same inputs. The live copy may differ
# from the repository only in these; every other byte of content must match.
BUILD_STAMPS = {'season-report.json': ('generated_at',)}


def _same_content(served, live_bytes, repo_bytes):
    if live_bytes == repo_bytes:
        return True
    stamps = BUILD_STAMPS.get(served)
    if not stamps:
        return False
    try:
        live, repo = json.loads(live_bytes), json.loads(repo_bytes)
    except ValueError:
        return False
    if not isinstance(live, dict) or not isinstance(repo, dict):
        return False
    return {k: v for k, v in live.items() if k not in stamps} == {k: v for k, v in repo.items() if k not in stamps}


LIVE_DATA = {'web/public/fast-results.json': 'fast-results.json', 'data/poll-2026-snapshot.json': 'poll-snapshot.json',
             'web/public/postseason-2026.json': 'postseason-2026.json', 'data/season-2026-report.json': 'season-report.json'}


def _check(check_id, ok, detail=''):
    return {'id': check_id, 'ok': bool(ok), 'detail': detail}


def _load(root, rel):
    return json.loads((Path(root) / rel).read_text())


def records_match_schedule(report):
    """Teams whose published win-loss record differs from the record computed from the published schedule."""
    wins, losses = {}, {}
    for g in report.get('schedule', []):
        if not g.get('completed') or g.get('home_score') is None or g.get('away_score') is None:
            continue
        if g['home_score'] == g['away_score']:
            continue
        winner, loser = (g['home'], g['away']) if g['home_score'] > g['away_score'] else (g['away'], g['home'])
        wins[winner] = wins.get(winner, 0) + 1
        losses[loser] = losses.get(loser, 0) + 1
    return [f"{r['team']}: published {r['wins']}-{r['losses']}, schedule {wins.get(r['team'], 0)}-{losses.get(r['team'], 0)}"
            for r in report.get('rankings', [])
            if (r.get('wins'), r.get('losses')) != (wins.get(r['team'], 0), losses.get(r['team'], 0))]


def poll_problems(snapshot):
    problems = []
    for key in ('ap_top25', 'coaches_top25', 'cfp_top25'):
        rows = snapshot.get(key) or []
        if not rows and key == 'cfp_top25':
            continue
        ranks, teams = [r.get('rank') for r in rows], [r.get('team') for r in rows]
        if sorted(ranks) != list(range(1, 26)):
            problems.append(f'{key}: ranks are not 1..25')
        if len(set(teams)) != len(teams) or not all(teams):
            problems.append(f'{key}: duplicate or missing teams')
    return problems


def rapid_problems(fast, known_ids):
    problems = []
    for e in fast.get('events', []):
        if not isinstance(e, dict):
            problems.append('non-object event')
            continue
        if known_ids and int(e.get('game_id', -1)) not in known_ids:
            problems.append(f"event for unknown game {e.get('game_id')}")
        for side in ('home_score', 'away_score'):
            score = e.get(side)
            if score is not None and (not isinstance(score, int) or score < 0):
                problems.append(f"game {e.get('game_id')}: invalid {side} {score!r}")
    return problems


def repository_checks(root=ROOT):
    root = Path(root)
    out = []
    errors = contracts.check_repository(root)
    out.append(_check('contracts', not errors, '; '.join(f'{k}: {v[0]}' for k, v in list(errors.items())[:5])))
    try:
        report = _load(root, 'data/season-2026-report.json')
        mismatches = records_match_schedule(report)
        out.append(_check('records_vs_results', not mismatches, '; '.join(mismatches[:5])))
    except (OSError, ValueError) as error:
        out.append(_check('records_vs_results', False, f'report unreadable: {error}'))
        report = {}
    try:
        problems = poll_problems(_load(root, 'data/poll-2026-snapshot.json'))
        out.append(_check('polls_complete', not problems, '; '.join(problems)))
    except (OSError, ValueError) as error:
        out.append(_check('polls_complete', False, f'poll snapshot unreadable: {error}'))
    try:
        known = {int(g['game_id']) for g in _load(root, 'data/cfbd-2026-games.json').get('games', [])}
        try:   # bowl and CFP finals are published through the same rapid path (issue #230)
            known |= {int(g['game_id']) for g in _load(root, 'data/cfbd-2026-postseason.json').get('games', [])}
        except (OSError, ValueError):
            pass
        problems = rapid_problems(_load(root, 'web/public/fast-results.json'), known)
        out.append(_check('rapid_results_valid', not problems, '; '.join(problems[:5])))
    except (OSError, ValueError) as error:
        out.append(_check('rapid_results_valid', False, f'unreadable: {error}'))
    try:
        games = _load(root, 'web/public/postseason-2026.json').get('games', [])
        pairs = [frozenset((g.get('home'), g.get('away'))) for g in games]
        dupes = sorted({' vs '.join(sorted(p)) for p in pairs if pairs.count(p) > 1})
        out.append(_check('postseason_unique', not dupes, '; '.join(dupes)))
    except (OSError, ValueError) as error:
        out.append(_check('postseason_unique', False, f'unreadable: {error}'))
    return out


def _get(url, timeout=20):
    with urlopen(Request(url + ('&' if '?' in url else '?') + f't={int(time.time())}', headers={'Cache-Control': 'no-cache'}),
                 timeout=timeout) as response:
        return response.read()


SNAPSHOT_MAX_AGE = timedelta(hours=72)        # dashboard.yml rebuilds only from a snapshot at most 72 hours old


def rebuilt_report(root=ROOT, now=None):
    """The season report a full deployment of `root` publishes (dashboard.yml, 'Rebuild and verify V3.1 report'),
    or None when it cannot be reproduced here. A fresh snapshot is rebuilt with the repository's code into a scratch
    copy (the repository is never written); a stale one publishes the committed report marked stale with the official
    selections applied."""
    import shutil
    import subprocess
    import tempfile
    root = Path(root)
    try:
        snapshot = root / 'data/cfbd-2026-games.json'
        committed = root / 'data/season-2026-report.json'
        retrieved = datetime.fromisoformat(json.loads(snapshot.read_text())['retrieved_at'].replace('Z', '+00:00'))
        if (now or datetime.now(timezone.utc)) - retrieved > SNAPSHOT_MAX_AGE:
            from .cfp_selections import apply
            report = apply(json.loads(committed.read_text()))
            report.setdefault('data_freshness', {})['cfbd_snapshot_stale'] = True
            return report
        with tempfile.TemporaryDirectory() as scratch:
            out = Path(scratch) / 'season-2026-report.json'
            shutil.copyfile(committed, out)
            history = root / 'data/pregame-2026-history.json'
            if history.exists():
                shutil.copyfile(history, out.with_name(history.name))
            subprocess.run([sys.executable, '-m', 'cfb_analytics.report', '--season', '2026', '--snapshot', str(snapshot),
                            '--output', str(out)], cwd=root, check=True, capture_output=True, timeout=600,
                           env={**__import__('os').environ, 'PYTHONPATH': str(root / 'src')})
            return json.loads(out.read_text())
    except Exception:
        return None


def _without(value, stamps):
    return {k: v for k, v in value.items() if k not in stamps} if isinstance(value, dict) else value


def live_checks(head, head_time, *, root=ROOT, site=SITE, fetch=_get, compare=None, now=None, rebuild=None):
    """`compare(base, head)` returns (status, files, commits) like fast_publish.compare."""
    now = now or datetime.now(timezone.utc)
    root, out = Path(root), []
    try:
        raw = fetch(site + 'deploy-version.json')
        version = json.loads(raw)
        problems = contracts.validate(version, contracts.for_site('deploy-version.json'))
        out.append(_check('live_deploy_record', not problems, '; '.join(problems)))
    except Exception as error:
        out.append(_check('live_deploy_record', False, f'unreadable: {str(error)[:100]}'))
        return out
    live = version.get('commit')
    if live == head:
        out.append(_check('live_is_current', True, f'live commit {head[:8]}'))
        mismatched, notes = [], []
        for source, served in LIVE_DATA.items():
            try:
                live_bytes = fetch(site + served)
                if _same_content(served, live_bytes, (root / source).read_bytes()):
                    continue
                if served == 'season-report.json':
                    expected = (rebuild or rebuilt_report)(root)
                    stamps = BUILD_STAMPS[served]
                    if expected is not None and _without(json.loads(live_bytes), stamps) == _without(expected, stamps):
                        notes.append('season-report.json equals the deployment rebuild at the head commit; the committed '
                                     'copy predates the deployed code and is replaced at the next refresh')
                        continue
                mismatched.append(served)
            except Exception as error:
                mismatched.append(f'{served} ({type(error).__name__})')
        out.append(_check('live_data_matches_repository', not mismatched, ', '.join(mismatched) or '; '.join(notes)))
        return out
    try:
        status = (compare or __import__('cfb_analytics.fast_publish', fromlist=['compare']).compare)(live, head)[0]
    except Exception as error:
        out.append(_check('live_is_current', False, f'could not compare live {str(live)[:8]} with head: {str(error)[:80]}'))
        return out
    if status != 'ahead':
        out.append(_check('live_is_current', False, f'live commit {str(live)[:8]} is not an ancestor of head ({status})'))
    elif head_time and now - head_time > LAG_GRACE:
        out.append(_check('live_is_current', False, f'head {head[:8]} committed {int((now - head_time).total_seconds() // 60)} '
                                                   f'minutes ago is not live (live {live[:8]})'))
    else:
        out.append(_check('live_is_current', True, f'deployment of {head[:8]} in progress (live {live[:8]})'))
    return out


def audit(root=ROOT, live=False, head=None, head_time=None, **kwargs):
    checks = repository_checks(root)
    if live and head:
        checks += live_checks(head, head_time, root=root, **kwargs)
    return {'generated_at': datetime.now(timezone.utc).isoformat(timespec='seconds'), 'ok': all(c['ok'] for c in checks),
            'checks': checks}


def main(argv=None):
    import subprocess
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('--live', action='store_true')
    ap.add_argument('--output', type=Path)
    args = ap.parse_args(argv)
    head = head_time = None
    if args.live:
        try:
            head = subprocess.run(['git', 'rev-parse', 'HEAD'], capture_output=True, text=True, check=True).stdout.strip()
            stamp = subprocess.run(['git', 'log', '-1', '--format=%cI'], capture_output=True, text=True, check=True).stdout.strip()
            head_time = datetime.fromisoformat(stamp)
        except Exception:
            head = None
    result = audit(live=args.live, head=head, head_time=head_time)
    for c in result['checks']:
        print(('ok    ' if c['ok'] else 'FAIL  ') + c['id'] + (f": {c['detail']}" if c['detail'] else ''))
    if args.output:
        args.output.write_text(json.dumps(result, indent=1) + '\n')
    from .intelligence import record
    record('operations.integrity_audit', 'passed' if result['ok'] else 'failed',
           {'failed': [c['id'] for c in result['checks'] if not c['ok']]})
    return 0 if result['ok'] else 1


if __name__ == '__main__':
    sys.exit(main())
