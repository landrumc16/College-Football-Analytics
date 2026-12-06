"""Data-only fast publication: validated data commits reach the live site in under a minute (dashboard.yml).

  python -m cfb_analytics.fast_publish route   --live-url URL --head SHA            # writes lane/base to $GITHUB_OUTPUT
  python -m cfb_analytics.fast_publish overlay --site DIR --base SHA --head SHA     # copy validated files, check them
  python -m cfb_analytics.fast_publish guard   --live-url URL --head SHA            # never overwrite newer information
  python -m cfb_analytics.fast_publish confirm --live-url URL --site DIR --commit-time ISO   # live check + receipt

A full build (tests, report rebuild, browser smoke) takes about 3 minutes, but most publications change only data files
that their own workflow has already validated: provisional results, polls, CFP rankings, postseason games and the
derived poll analytics committed with them. When every file changed since the commit the live site was built from is
one of those, the fast lane takes the exact artifact of that validated deployment, replaces only those files, checks
them, and deploys it. Anything else (code, the season report, CFP selections, which change the report) takes the full
build. A failed fast publication falls back to the full build in the same run.

Every deployment writes `deploy-version.json` (commit, run, artifact, lane), so a deployment never replaces a newer
one: a re-run of an old run, or any out-of-order start, is skipped when the live commit already contains it.
"""
from __future__ import annotations

import argparse
import functools
import hashlib
import json
import os
import re
import shutil
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen

VERSION_FILE = 'deploy-version.json'
# Served data files a publishing workflow validates before committing them: repository path -> path on the site.
SERVED = {
    'web/public/fast-results.json': 'fast-results.json',
    'web/public/postseason-2026.json': 'postseason-2026.json',
    'web/public/v5-program-report-cards.json': 'v5-program-report-cards.json',
    'web/public/hype-ranking-depth.json': 'hype-ranking-depth.json',
    'data/poll-2026-snapshot.json': 'poll-snapshot.json',
}
# Records and evidence committed alongside them that the site does not serve.
UNSERVED = re.compile(r'^(operations/rapid-state\.json|operations/rapid-inbox(\.json|/.*)|research/archive/(rapid-confirmed|polls|cfp-projections)/.*'
                      r'|docs/evidence/(polls/.*|cfp-publication-[0-9-]+\.json|announcements/.*)'
                      r'|data/postseason-announced-2026\.json|operations/announcements-seen\.json|operations/latency-ledger\.json)$')
# Official CFP selections (Selection Sunday) take the fast lane too (Pass E): the committed, validated field is applied
# to the deployed report exactly as the full build applies it (cfp_selections.apply), and every file paired with the
# report is rebuilt from the new bytes (scenario packet, playoff paths). Anything that cannot be rebuilt and validated
# raises, and the existing full build publishes instead.
SELECTIONS_SOURCE = 'data/cfp-selections-2026.json'
UNSERVED = re.compile(UNSERVED.pattern[:-2] + r'|docs/evidence/cfp-selections-[0-9]+\.json)$')
# Rollback (V10-2.6) restores an earlier validated application artifact and rolls every verified data file forward
# from the current commit, so a rollback never replaces newer verified information. The season report is data too.
ROLLBACK_DATA = {**SERVED, 'data/season-2026-report.json': 'season-report.json'}


def classify(changed):
    """'fast' when every changed path is a validated data file, otherwise 'full'. Nothing changed is 'full' too
    (a manual or code-triggered run always rebuilds)."""
    changed = [p for p in changed if p]
    if not changed:
        return 'full'
    return 'fast' if all(p in SERVED or p == SELECTIONS_SOURCE or UNSERVED.match(p) for p in changed) else 'full'


REPO = os.environ.get('GITHUB_REPOSITORY', 'landrumc16/College-Football-Analytics')


@functools.lru_cache(maxsize=16)
def compare(base, head):
    """GitHub's compare API (no full clone needed): (status, changed paths). status is 'ahead' when `head` descends
    from `base`, 'behind' when `base` descends from `head`, 'identical' or 'diverged'."""
    request = Request(f'https://api.github.com/repos/{REPO}/compare/{base}...{head}?per_page=300',
                      headers={'Accept': 'application/vnd.github+json', 'User-Agent': 'cfb-analytics-fast-publish',
                               **({'Authorization': 'Bearer ' + os.environ['GITHUB_TOKEN']} if os.environ.get('GITHUB_TOKEN') else {})})
    with urlopen(request, timeout=20) as response:
        doc = json.loads(response.read())
    files = [f['filename'] for f in doc.get('files', [])] + [f['previous_filename'] for f in doc.get('files', []) if f.get('previous_filename')]
    if doc.get('status') == 'ahead' and doc.get('total_commits', 0) and len(doc.get('files', [])) >= 300:
        raise ValueError('too many changed files to classify')       # truncated list: never guess, take the full build
    commits = [{'author': ((c.get('author') or {}).get('login') or (c.get('commit') or {}).get('author', {}).get('name') or ''),
                'message': ((c.get('commit') or {}).get('message') or '').split('\n', 1)[0]} for c in doc.get('commits', [])]
    if doc.get('status') == 'ahead' and len(commits) != doc.get('total_commits', len(commits)):
        raise ValueError('commit list truncated')                     # every commit must be checked, or full build
    return doc.get('status'), files, commits


def changed_between(base, head):
    return compare(base, head)[1]


# Commits made by the publishing workflows only after their own validation passed: the poll workflow (verified poll
# and CFP snapshot; derived analytics added only after their tests pass), the rapid results publication and the data
# refresh (validated results), and the research inbox. Anything else (any person's commit, a merge) is never fast.
VALIDATED_COMMITS = re.compile(r'^(Refresh verified official poll snapshot( and current-season intelligence)?'
                               r'|Retry current-season intelligence for the published polls'
                               r'|Refresh CFBD season snapshot|(Queue|Add) AI research rapid batch \S+'
                               r'|Record publication latency)$')
BOT = 'github-actions[bot]'


def provenance(commits):
    """None when every commit came from a validating publishing workflow, otherwise the reason it did not."""
    if not commits:
        return 'no commits to check'
    for c in commits:
        if c['author'] != BOT or not VALIDATED_COMMITS.match(c['message']):
            return f"commit not from a validating publisher: {c['author'] or 'unknown'}: {c['message'][:60]}"
    return None


def commits_between(base, head):
    return compare(base, head)[2]


def is_ancestor(older, newer):
    return older == newer or compare(older, newer)[0] == 'ahead'


def live_version(live_url, fetch=None, attempts=3):
    """The live site's deploy-version.json, or None (first deployment with this file, or unreadable)."""
    url = live_url.rstrip('/') + '/' + VERSION_FILE + f'?t={int(time.time())}'
    for attempt in range(attempts):
        try:
            if fetch:
                return fetch(url)
            with urlopen(Request(url, headers={'Cache-Control': 'no-cache'}), timeout=15) as response:
                return json.loads(response.read())
        except Exception as error:
            if getattr(error, 'code', None) == 404:
                return None
            time.sleep(2 * (attempt + 1))
    return None


def route(live, head, changed_fn=changed_between, ancestor_fn=is_ancestor, commits_fn=commits_between):
    """Decide the lane: fast only from a known validated deployment that `head` descends from, when every commit
    since then came from a validating publishing workflow and changed only validated data files."""
    if not live or not live.get('commit') or not live.get('run_id') or not live.get('artifact'):
        return {'lane': 'full', 'reason': 'live site has no deployment record yet'}
    base = live['commit']
    if base == head:
        # An automated re-run on the deployed commit (the poll workflow's second dispatch, a poll check that found
        # nothing new): nothing to rebuild. Only the Data status footer is refreshed through this lane, instead of a
        # full rebuild that would hold the deployment queue for about 5 minutes. Manual runs still rebuild.
        return {'lane': 'fast', 'base_commit': base, 'base_run_id': str(live['run_id']), 'base_artifact': live['artifact'],
                'changed': [], 'reason': 'same commit as the live site: status refresh only'}
    try:
        if not ancestor_fn(base, head):
            return {'lane': 'full', 'reason': f'live commit {base[:8]} is not an ancestor of {head[:8]}'}
        changed = changed_fn(base, head)
        unvalidated = provenance(commits_fn(base, head))
    except Exception as error:
        return {'lane': 'full', 'reason': f'history unavailable: {error}'}
    if unvalidated:
        return {'lane': 'full', 'reason': unvalidated, 'changed': changed}
    lane = classify(changed)
    other = [p for p in changed if p not in SERVED and not UNSERVED.match(p)]
    return {'lane': lane, 'base_commit': base, 'base_run_id': str(live['run_id']), 'base_artifact': live['artifact'],
            'changed': changed, 'reason': 'validated data files only' if lane == 'fast' else f'non-data changes: {other[:5]}'}


def overlay(site, repo='.', changed=None, mapping=None):
    """Replace the served data files in the extracted artifact with the committed ones; each must satisfy its data
    contract (operations/data-contracts.json) before anything is written."""
    from . import contracts
    site, repo, mapping = Path(site), Path(repo), SERVED if mapping is None else mapping
    if not (site / 'index.html').is_file():
        raise ValueError('base artifact has no index.html')
    catalogue = contracts.load()
    staged = []
    for source, target in mapping.items():
        if changed is not None and source not in changed:
            continue
        data = (repo / source).read_bytes()
        problems = contracts.validate_bytes(data, contracts.for_site(target, catalogue))   # never deploy a bad file
        if problems:
            raise ValueError(f'{source}: ' + '; '.join(problems))
        staged.append((target, data))
    copied = []
    for target, data in staged:                                  # all checked first: nothing is half-replaced
        (site / target).write_bytes(data)
        copied.append({'path': target, 'sha256': hashlib.sha256(data).hexdigest(), 'bytes': len(data)})
    return copied


PATHS_FILE = 'v10-playoff-paths.json'


def refresh_paths(site, repo='.', changed=None):
    """A committee ranking published by the fast lane also changes the playoff paths derived from it (committee ranks,
    bubble resumes, the fixed-committee-order check). Rebuild them from the deployed report and outlook with the new
    snapshot, validated like any served file, so the site never pairs a new ranking with paths from the previous one.
    Returns the replaced-file record, or None when nothing needs rebuilding. Any failure raises: the full build runs."""
    if changed is not None and not {'data/poll-2026-snapshot.json', SELECTIONS_SOURCE} & set(changed):
        return None
    site, repo = Path(site), Path(repo)
    if not (site / PATHS_FILE).is_file():
        return None                                              # an artifact without paths: nothing stale to keep
    from . import cfp_selections, contracts, playoff_paths
    report = json.loads((site / 'season-report.json').read_text())
    outlook_file = site / 'v10-team-outlook.json'
    outlook = json.loads(outlook_file.read_text()) if outlook_file.is_file() else None
    load = lambda path: json.loads(path.read_text()) if path.is_file() else None
    doc = playoff_paths.build(report, load(repo / 'data' / 'poll-2026-snapshot.json'),
                              cfp_selections.official(repo / cfp_selections.SELECTIONS),
                              load(repo / cfp_selections.PROJECTION_ARCHIVE), outlook)
    data = (json.dumps(doc, indent=1) + '\n').encode()
    problems = contracts.validate_bytes(data, contracts.for_site(PATHS_FILE, contracts.load()))
    if problems:
        raise ValueError(f'{PATHS_FILE}: ' + '; '.join(problems))
    (site / PATHS_FILE).write_bytes(data)
    return {'path': PATHS_FILE, 'sha256': hashlib.sha256(data).hexdigest(), 'bytes': len(data)}


REPORT_FILE, SCENARIO_FILE = 'season-report.json', 'v6-scenario-input.json'


def _record_bytes(path, data):
    return {'path': path, 'sha256': hashlib.sha256(data).hexdigest(), 'bytes': len(data)}


def scenario_packet(report_bytes, repo='.'):
    """The scenario packet paired to exact report bytes, serialized as scripts/build_v6_product publishes it."""
    from .v6_scenarios import scenario_input
    packet = scenario_input(json.loads(report_bytes), json.loads((Path(repo) / 'data/cfbd-2026-games.json').read_bytes()))
    packet['report_sha256'] = hashlib.sha256(report_bytes).hexdigest()
    return (json.dumps(packet, sort_keys=True, separators=(',', ':'), allow_nan=False) + '\n').encode()


def refresh_scenario(site, repo='.'):
    """Re-pair the served scenario packet with the served report (the Scenario page refuses a mismatched pair). Returns
    the replaced-file record, or None when the artifact has no packet or it already matches. Failures raise."""
    from . import contracts
    site = Path(site)
    if not (site / SCENARIO_FILE).is_file():
        return None
    report_bytes = (site / REPORT_FILE).read_bytes()
    if json.loads((site / SCENARIO_FILE).read_bytes()).get('report_sha256') == hashlib.sha256(report_bytes).hexdigest():
        return None
    data = scenario_packet(report_bytes, repo)
    problems = contracts.validate_bytes(data, contracts.for_site(SCENARIO_FILE, contracts.load()))
    if problems:
        raise ValueError(f'{SCENARIO_FILE}: ' + '; '.join(problems))
    (site / SCENARIO_FILE).write_bytes(data)
    return _record_bytes(SCENARIO_FILE, data)


def apply_selections(site, repo='.', changed=None):
    """Publish committed official CFP selections into the deployed report (cfp_selections.apply: the field replaces the
    projected bracket, which is kept as archived_projected_bracket) and re-pair the scenario packet. Returns the
    replaced-file records ([] when the selections did not change). Everything is validated before anything is written;
    any failure raises so the full build publishes instead."""
    if changed is not None and SELECTIONS_SOURCE not in changed:
        return []
    from . import cfp_selections, contracts
    site, repo = Path(site), Path(repo)
    selections = cfp_selections.official(repo / SELECTIONS_SOURCE)
    if not selections:
        raise ValueError(f'{SELECTIONS_SOURCE}: not a complete official field')
    report = json.loads((site / REPORT_FILE).read_bytes())
    known = {row['team'] for row in report.get('rankings', [])}
    unknown = [s['team'] for s in selections['seeds'] if s.get('team') not in known]
    if unknown or sorted(s['seed'] for s in selections['seeds']) != list(range(1, 13)):
        raise ValueError(f'{SELECTIONS_SOURCE}: seeds 1-12 must be published FBS teams (unknown: {unknown})')
    updated = cfp_selections.apply(report, repo / SELECTIONS_SOURCE)
    data = (json.dumps(updated, indent=2, allow_nan=False) + '\n').encode()
    catalogue = contracts.load()
    problems = contracts.validate_bytes(data, contracts.for_site(REPORT_FILE, catalogue))
    if problems:
        raise ValueError(f'{REPORT_FILE}: ' + '; '.join(problems))
    packet = None
    if (site / SCENARIO_FILE).is_file():
        packet = scenario_packet(data, repo)
        problems = contracts.validate_bytes(packet, contracts.for_site(SCENARIO_FILE, catalogue))
        if problems:
            raise ValueError(f'{SCENARIO_FILE}: ' + '; '.join(problems))
    (site / REPORT_FILE).write_bytes(data)                       # both validated first: never a half-paired site
    files = [_record_bytes(REPORT_FILE, data)]
    if packet is not None:
        (site / SCENARIO_FILE).write_bytes(packet)
        files.append(_record_bytes(SCENARIO_FILE, packet))
    return files


def version(commit, run_id, artifact, lane, files=(), now=None):
    return {'commit': commit, 'run_id': str(run_id), 'artifact': artifact, 'lane': lane,
            'deployed_at': (now or datetime.now(timezone.utc)).isoformat(), 'files': list(files)}


def guard(live, head, ancestor_fn=is_ancestor):
    """True when deploying `head` cannot replace newer information: nothing live yet, the same commit, or a live
    commit that `head` descends from. A live commit that already contains `head` means `head` is older: skip."""
    if not live or not live.get('commit') or live['commit'] == head:
        return True
    try:
        if ancestor_fn(head, live['commit']):
            return False                                          # the live site is newer
    except Exception:
        return True
    return True


def confirm(live_url, files, commit_time, *, fetch=None, attempts=20, pause=3, clock=time.time):
    """Read every replaced file back from the live site until its bytes match, and measure commit-to-live time."""
    base = live_url.rstrip('/') + '/'
    pending = {f['path']: f['sha256'] for f in files}
    for _ in range(attempts):
        for path in list(pending):
            try:
                body = fetch(base + path) if fetch else urlopen(Request(base + path + f'?t={int(clock())}',
                                                                        headers={'Cache-Control': 'no-cache'}), timeout=15).read()
            except Exception:
                continue
            if hashlib.sha256(body).hexdigest() == pending[path]:
                del pending[path]
        if not pending:
            break
        time.sleep(pause)
    live_at = datetime.fromtimestamp(clock(), timezone.utc)
    committed = datetime.fromisoformat(commit_time.replace('Z', '+00:00'))
    return {'confirmed': not pending, 'unconfirmed': sorted(pending), 'committed_at': committed.isoformat(),
            'live_at': live_at.isoformat(), 'commit_to_live_seconds': round((live_at - committed).total_seconds(), 1)}


def _record(decision, detail):
    from .intelligence import record
    record('operations.publication', decision, detail)


def _output(**values):
    path = os.environ.get('GITHUB_OUTPUT')
    lines = [f'{k}={v}' for k, v in values.items()]
    if path:
        with open(path, 'a') as handle:
            handle.write('\n'.join(lines) + '\n')
    print('\n'.join(lines))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('command', choices=['route', 'overlay', 'guard', 'confirm', 'version', 'rollback'])
    parser.add_argument('--live-url', default='https://landrumc16.github.io/College-Football-Analytics/')
    parser.add_argument('--head', default=os.environ.get('GITHUB_SHA', ''))
    parser.add_argument('--base')
    parser.add_argument('--site', default='site')
    parser.add_argument('--commit-time')
    parser.add_argument('--run-id', default=os.environ.get('GITHUB_RUN_ID', ''))
    parser.add_argument('--artifact', default='github-pages')
    parser.add_argument('--lane', default='full')
    parser.add_argument('--receipt', default='fast-publication-receipt.json')
    args = parser.parse_args(argv)
    if args.command == 'route':
        decision = route(live_version(args.live_url), args.head)
        print(f"Publication lane: {decision['lane']} ({decision['reason']})")
        _record('route', {'lane': decision['lane'], 'reason': decision['reason'], 'head': args.head})
        _output(lane=decision['lane'], base_commit=decision.get('base_commit', ''),
                base_run_id=decision.get('base_run_id', ''), base_artifact=decision.get('base_artifact', ''))
        return 0
    if args.command == 'overlay':
        changed = [] if args.base == args.head else changed_between(args.base, args.head)
        files = overlay(args.site, '.', changed)
        files += apply_selections(args.site, '.', changed)      # official field first: the paths derive from it
        paths = refresh_paths(args.site, '.', changed)
        if paths:
            files.append(paths)
        (Path(args.site) / VERSION_FILE).write_text(json.dumps(version(args.head, args.run_id, args.artifact, 'fast', files)) + '\n')
        Path('fast-files.json').write_text(json.dumps(files))
        _output(replaced=len(files))
        print(f'Fast lane: {len(files)} validated data files replaced: ' + ', '.join(f['path'] for f in files))
        return 0
    if args.command == 'rollback':
        # The site directory holds the earlier validated application artifact; every verified data file is rolled
        # forward from the current commit (`--head`), so newer information always survives a rollback.
        files = overlay(args.site, '.', None, ROLLBACK_DATA)
        paths = refresh_paths(args.site, '.')                    # derived from the rolled-forward report and ranking
        if paths:
            files.append(paths)
        scenario = refresh_scenario(args.site, '.')              # re-paired with the rolled-forward report bytes
        if scenario:
            files.append(scenario)
        (Path(args.site) / VERSION_FILE).write_text(json.dumps(dict(
            version(args.head, args.run_id, args.artifact, 'rollback', files), application_run=args.base)) + '\n')
        Path('fast-files.json').write_text(json.dumps(files))
        _output(replaced=len(files))
        _record('rollback_prepared', {'application_run': args.base, 'data_commit': args.head, 'files': len(files)})
        print(f'Rollback: application from run {args.base}; {len(files)} verified data files rolled forward to {args.head[:8]}')
        return 0
    if args.command == 'version':
        Path(args.site, VERSION_FILE).write_text(json.dumps(version(args.head, args.run_id, args.artifact, args.lane)) + '\n')
        return 0
    if args.command == 'guard':
        live = live_version(args.live_url)
        ok = guard(live, args.head)
        print('Deploy' if ok else f"Skip: the live site already shows newer commit {live['commit'][:8]}")
        _output(deploy='true' if ok else 'false')
        return 0
    files = json.loads(Path('fast-files.json').read_text()) if Path('fast-files.json').exists() else []
    if Path(args.site, VERSION_FILE).is_file():
        files.append({'path': VERSION_FILE, 'sha256': hashlib.sha256(Path(args.site, VERSION_FILE).read_bytes()).hexdigest()})
    status_only = not any(f['path'] != VERSION_FILE for f in files)
    receipt = confirm(args.live_url, files, args.commit_time)
    receipt.update(lane=args.lane, commit=args.head, run_id=args.run_id, status_only=status_only)
    if status_only:
        # A status refresh publishes no new data: its commit may be hours old, so this is not a publication latency.
        receipt['commit_to_live_seconds'] = None
    Path(args.receipt).write_text(json.dumps(receipt, indent=1) + '\n')
    _record('published' if receipt['confirmed'] else 'unconfirmed', receipt)
    print(json.dumps(receipt))
    summary = os.environ.get('GITHUB_STEP_SUMMARY')
    if summary:
        with open(summary, 'a') as handle:
            handle.write(f"### Publication ({args.lane})\n\n" + ('Status refresh (no new data); ' if status_only else
                         f"Commit to live: **{receipt['commit_to_live_seconds']} s**; ") + f"confirmed: {receipt['confirmed']}\n")
    return 0 if receipt['confirmed'] else 1


if __name__ == '__main__':
    sys.exit(main())
