"""Production-equivalent replay of the free official-feed results lifecycle (issue #74 acceptance).

Replays the real Saturday, November 28, 2026 slate offline with the production modules and the production CLI:

  1. research   - official school calendars (recorded on Nov 29 by a read-only probe) through OfficialFeedResearcher,
                  the same tiered verification as the watcher, no API key, no model, no CFBD call;
  2. intake     - an immutable inbox batch and append-only index (write_batch, PR #79 contract);
  3. publish    - `python -m cfb_analytics.rapid_results_cli` (the workflow command) -> provisional fast-results
                  with provisional team records;
  4. reconcile  - the same CLI with the CFBD snapshot actually retrieved at 00:15 UTC (`--reconcile-only`) ->
                  confirmed or corrected finals, model-ingestion flag, content-addressed permanent archive;
  5. resilience - batch replay, re-research, interrupted export, a conflicting second calendar and a wrong
                  single-calendar score (corrected by CFBD), all with network access blocked.

Inputs are the pre-results report and CFBD snapshot from main (18:59 UTC), the 00:15 UTC CFBD snapshot and the
recorded calendars, under tests/fixtures/rapid_acceptance. Usage: python -m scripts.rapid_acceptance [--out report.json]
"""
from __future__ import annotations

import argparse
import copy
import gzip
import hashlib
import json
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

from cfb_analytics import ai_research as ar
from cfb_analytics import official_feeds as of

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / 'tests/fixtures/rapid_acceptance'
NOW = datetime(2026, 11, 29, 0, 10, tzinfo=timezone.utc)      # before the 00:15 UTC CFBD snapshot used to reconcile


def load(name):
    return json.loads(gzip.decompress((FIXTURES / name).read_bytes()))


def cli(*args, cwd=ROOT):
    """The production publication command, exactly as the workflow runs it (separate process)."""
    result = subprocess.run([sys.executable, '-m', 'cfb_analytics.rapid_results_cli', *map(str, args)],
                            cwd=cwd, capture_output=True, text=True, env={'PYTHONPATH': str(ROOT / 'src') + ':' + str(ROOT), 'PATH': '/usr/bin:/bin'})
    if result.returncode:
        raise RuntimeError(result.stderr[-800:])
    return result


def digest(path):
    files = sorted(p for p in Path(path).rglob('*') if p.is_file())
    return hashlib.sha256(b''.join(p.relative_to(path).as_posix().encode() + p.read_bytes() for p in files)).hexdigest()


def alter_result(ics, kickoff, delta):
    """Change the winning score in this game's own calendar event (the event within 36 h of kickoff)."""
    import re
    day = kickoff[:10].replace('-', '')
    blocks = re.split(r'(?=BEGIN:VEVENT)', ics)
    for i, block in enumerate(blocks):
        if f'DTSTART:{day}' in block:
            changed = re.sub(r'([WL]\]? ?,? ?)(\d{1,3})-(\d{1,3})', lambda m: f"{m.group(1)}{int(m.group(2)) + delta}-{m.group(3)}", block, count=1)
            if changed != block:
                blocks[i] = changed
                return ''.join(blocks)
    raise ValueError('event not found')


def research(schedule, calendars, feeds, state=None, *, conferences=None, members=None):
    fetched = []
    by_url = {feeds[t]['site'].rstrip('/') + feeds[t]['ics']: ('team', t) for t in feeds if feeds[t].get('ics')}
    conferences = conferences or {}
    by_url.update({info['site'].rstrip('/') + info['ics']: ('conference', c) for c, info in of.load_conferences().items()})

    def fetch(url):                                    # recorded official calendars; any other request is refused
        fetched.append(url)
        kind, name = by_url[url]
        found = (calendars if kind == 'team' else conferences).get(name)
        if found is None:
            raise RuntimeError('calendar not recorded: ' + name)
        return found
    researcher = of.OfficialFeedResearcher(feeds, fetch=fetch, pause=0, members=members)
    rows, ledger, _ = ar.research_round(schedule, state or {'events': []}, researcher, NOW, adapter='official_feeds',
                                        max_games=200)
    return rows, ledger, fetched


def replay(workdir: Path):
    report = {'replayed_at': NOW.isoformat()}
    pre = load('season-report-2026-11-28T1859.json.gz')
    pre_games = load('cfbd-games-2026-11-28T1859.json.gz')
    cfbd_after = load('cfbd-games-2026-11-29T0015.json.gz')
    calendars = load('official-ics-2026-11-29.json.gz')
    conferences = load('official-conference-ics-2026-11-29.json.gz')
    members = pre['conference_members']
    feeds = of.load_feeds()
    schedule = ar.research_schedule(pre['schedule'], pre_games['games'])
    registry = json.loads((ROOT / 'operations/rapid-sources.json').read_text())
    report['shipped_registry'] = {'enabled': registry['enabled'], 'adapters': registry['adapters']}
    registry = dict(registry, enabled=True, adapters={'official_feeds': True, 'ai_research': False})   # paid AI stays off
    files = {name: workdir / name for name in ('schedule.json', 'sources.json', 'cfbd-after.json', 'state.json', 'fast-results.json')}
    files['schedule.json'].write_text(json.dumps(pre))
    files['sources.json'].write_text(json.dumps(registry))
    files['cfbd-after.json'].write_text(json.dumps(cfbd_after))
    inbox, index, archive = workdir / 'inbox', workdir / 'inbox-index.json', workdir / 'archive'
    publish_args = ['--schedule', files['schedule.json'], '--sources', files['sources.json'], '--state', files['state.json'],
                    '--output', files['fast-results.json'], '--archive', archive]

    # 1-2. Research and intake.
    rows, ledger, fetched = research(schedule, calendars, feeds, conferences=conferences, members=members)
    rows, dropped = ar.prevalidate(rows, schedule, None, registry)
    batch = ar.write_batch(inbox, index, rows, NOW)
    due = [d for d in ledger]
    report['research'] = {'due_games': len(due), 'published_rows': len(rows), 'publisher_rejected': len(dropped),
                          'decisions': dict(sorted({d['decision']: sum(x['decision'] == d['decision'] for x in ledger) for d in ledger}.items())),
                          'tiers': dict(sorted({r.get('confirmation_tier', 'n/a'): sum(x.get('confirmation_tier', 'n/a') == r.get('confirmation_tier', 'n/a') for x in rows) for r in rows}.items())),
                          'official_sources_per_game': dict(sorted({n: sum(len(r.get('independent_families') or []) == n for r in rows) for n in {len(r.get('independent_families') or []) for r in rows}}.items())),
                          'calendar_requests': len(fetched), 'requests_per_due_game': round(len(fetched) / max(len(due), 1), 2),
                          'batch_id': batch}

    # 3. Provisional publication through the production CLI.
    cli('--inbox', inbox / f'{batch}.json', '--expected-batch', batch, *publish_args)
    public = json.loads(files['fast-results.json'].read_text())
    after = {str(g['game_id']): g for g in cfbd_after['games']}
    agree = disagree = pending = 0
    for e in public['events']:
        g = after.get(str(e['game_id']))
        if g and g['completed']:
            same = (g['home_score'], g['away_score']) == (e['home_score'], e['away_score'])
            agree += same
            disagree += not same
        else:
            pending += 1
    base = {t['team']: (t['wins'], t['losses']) for t in pre['rankings']}
    # Records moved by rapid finals before any CFBD reconciliation (provisional, or independently verified by two
    # official sources).
    rapid = {e[side] for e in public['events'] if e['status'] == 'provisional' or e.get('verified_by') == 'two_official_sources'
             for side in ('home', 'away')}
    moved = sum(1 for t, r in public['records'].items() if t in base and (r['wins'], r['losses']) != base[t] and t in rapid)
    report['provisional'] = {'events': len(public['events']), 'statuses': sorted({e['status'] for e in public['events']}),
                             'model_ingestion_allowed': sum(e['model_ingestion_allowed'] for e in public['events']),
                             'agree_with_cfbd': agree, 'disagree_with_cfbd': disagree, 'cfbd_not_final_yet': pending,
                             'fbs_records_updated_provisionally': moved,
                             'statistics_pending': sum(e['statistics_pending'] for e in public['events']),
                             'score_confirmed_by_two_official_sources': sum(bool(e.get('score_confirmation')) for e in public['events']),
                             'independently_verified': sum(e.get('verified_by') == 'two_official_sources' for e in public['events'])}

    # 4. CFBD reconciliation (the refresh workflow's --reconcile-only step) and permanent archive.
    confirmed_path = workdir / 'confirmed-games.json'
    cli('--inbox', workdir / 'none.json', '--reconcile-only', '--cfbd-snapshot', files['cfbd-after.json'],
        '--confirmed-games', confirmed_path, *publish_args)
    state = json.loads(files['state.json'].read_text())
    confirmed = json.loads(confirmed_path.read_text())
    report['reconciled'] = {'statuses': {s: sum(e['status'] == s for e in state['events']) for s in sorted({e['status'] for e in state['events']})},
                            'model_ingestion_allowed': len(confirmed), 'archive_files': sum(1 for p in archive.rglob('*') if p.is_file()),
                            'still_provisional': sorted(f"{e['away']} at {e['home']}" for e in state['events'] if e['status'] == 'provisional')}

    # 5. Resilience. Duplicate batch replay and re-research change nothing.
    before = (files['state.json'].read_text(), digest(archive))
    cli('--inbox', inbox / f'{batch}.json', '--expected-batch', batch, *publish_args)
    rows2, _, _ = research(schedule, calendars, feeds, conferences=conferences, members=members)
    batch2 = ar.write_batch(inbox, index, ar.prevalidate(rows2, schedule, None, registry)[0], NOW)
    cli('--inbox', inbox / f'{batch2}.json', '--expected-batch', batch2, *publish_args)
    cli('--inbox', workdir / 'none.json', '--reconcile-only', '--cfbd-snapshot', files['cfbd-after.json'], *publish_args)
    report['duplicates'] = {'same_batch_id': batch2 == batch, 'index_entries': len(json.loads(index.read_text())['batch_ids']),
                            'state_unchanged': files['state.json'].read_text() == before[0], 'archive_unchanged': digest(archive) == before[1]}
    # Interrupted export: the public file is lost after the durable state was saved; the next run restores it.
    expected_public = files['fast-results.json'].read_text()
    files['fast-results.json'].unlink()
    cli('--inbox', workdir / 'none.json', '--reconcile-only', '--cfbd-snapshot', files['cfbd-after.json'], *publish_args)
    report['recovery'] = {'public_file_restored_identically': files['fast-results.json'].read_text() == expected_public}

    # Conflict: one school's calendar disagrees with its opponent's - the game is withheld, nothing is published.
    two = next(r for r in rows if len(r.get('independent_families') or []) >= 2 and r['home'] in calendars and r['away'] in calendars)
    game = next(g for g in schedule if str(g['game_id']) == str(two['game_id']))
    tampered = copy.deepcopy(calendars)
    tampered[game['home']] = alter_result(tampered[game['home']], game['start_date'], 3)
    rows3, ledger3, _ = research([game], tampered, feeds, conferences=conferences, members=members)
    decision = next(d for d in ledger3 if str(d['game_id']) == str(game['game_id']))
    report['conflict'] = {'game': f"{game['away']} at {game['home']}", 'decision': decision['decision'], 'published': len(rows3)}

    # Wrong single-calendar score: published provisionally on the official tier, then corrected by CFBD.
    one = next(r for r in rows if len(r.get('independent_families') or []) == 1 and after.get(str(r['game_id']), {}).get('completed'))
    wrong_state = workdir / 'state-wrong.json'
    wrong_public = workdir / 'fast-wrong.json'
    wrong = dict(one, home_score=one['home_score'] + 7 if one['home_score'] > one['away_score'] else one['home_score'],
                 away_score=one['away_score'] + 7 if one['away_score'] > one['home_score'] else one['away_score'])
    wrong_batch = ar.write_batch(workdir / 'inbox-wrong', workdir / 'index-wrong.json', [wrong], NOW)
    wrong_args = ['--schedule', files['schedule.json'], '--sources', files['sources.json'], '--state', wrong_state,
                  '--output', wrong_public, '--archive', workdir / 'archive-wrong']
    published_wrong = True
    try:
        cli('--inbox', workdir / 'inbox-wrong' / f'{wrong_batch}.json', '--expected-batch', wrong_batch, *wrong_args)
    except RuntimeError:
        published_wrong = False                         # intake re-verification rejected the altered evidence
    if published_wrong:
        cli('--inbox', workdir / 'none.json', '--reconcile-only', '--cfbd-snapshot', files['cfbd-after.json'], *wrong_args)
        fixed = next(e for e in json.loads(wrong_state.read_text())['events'] if str(e['game_id']) == str(one['game_id']))
        cf = after[str(one['game_id'])]
        report['correction'] = {'status': fixed['status'], 'score_is_cfbd': (fixed['home_score'], fixed['away_score']) == (cf['home_score'], cf['away_score'])}
    else:
        report['correction'] = {'status': 'rejected_at_intake', 'score_is_cfbd': None}
    return report


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', type=Path)
    args = ap.parse_args()
    import urllib.request
    urllib.request.urlopen = lambda *a, **k: (_ for _ in ()).throw(RuntimeError('network blocked during replay'))
    with tempfile.TemporaryDirectory() as tmp:
        result = replay(Path(tmp))
    text = json.dumps(result, indent=1, sort_keys=True)
    if args.out:
        args.out.write_text(text + '\n')
    print(text)


if __name__ == '__main__':
    main()
