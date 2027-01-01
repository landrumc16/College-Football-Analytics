"""Permanent source coverage directory: which independent official entries exist for every FBS program.

  python -m cfb_analytics.source_coverage            # write operations/source-coverage.json (no network access)

Built only from committed files: the verified calendar directory (operations/official-feeds.json), the access and
permission notes in the source register (operations/source-rights.json -> coverage), the production evidence of
which calendars actually produced claims (operations/rapid-state.json) and the season schedule.

An *entry* is a school's own record of its game (source_independence.py). A school has its own entry when its own
calendar is verified, or when its conference's copy has produced claims in the current production state. A
configured conference calendar with no claims there is 'not observed': absence from the current state (which holds
recent games only) is not proof the calendar is unreadable, so the counts give a lower and an upper bound. A game can be independently verified only when both
schools have their own entries; with one it waits for CFBD; with none it rests on CFBD alone. Technical, permission
and network-access limitations are recorded separately, and an unknown cause stays unknown.
"""
from __future__ import annotations

import argparse
import json
import re
from collections import Counter
from pathlib import Path

FEEDS = Path('operations/official-feeds.json')
RIGHTS = Path('operations/source-rights.json')
STATE = Path('operations/rapid-state.json')
REPORT = Path('data/season-2026-report.json')
OUT = Path('operations/source-coverage.json')


def _host(url):
    match = re.match(r'https?://([^/]+)', url or '')
    return match.group(1).lower().removeprefix('www.') if match else None


def hosts_in_evidence(state):
    """Hosts that produced at least one official claim in production (rapid-state evidence URLs)."""
    seen = Counter()

    def walk(node):
        if isinstance(node, dict):
            for key, value in node.items():
                if key in ('url', 'source') and isinstance(value, str) and value.startswith('http'):
                    seen[_host(value)] += 1
                else:
                    walk(value)
        elif isinstance(node, list):
            for value in node:
                walk(value)
    walk(state)
    return seen


def conference_of(report):
    return {row['team']: conf for conf, rows in report.get('conference_standings', {}).items() for row in rows}


def build(feeds, rights, state, report):
    teams, conferences = feeds['teams'], feeds['conferences']
    notes = rights.get('coverage', {})
    seen = hosts_in_evidence(state)
    conf = conference_of(report)
    fbs = sorted({r['team'] for r in report['rankings']})

    conference_rows = {}
    for name in sorted(set(conf.values()) | set(conferences)):
        info = conferences.get(name, {})
        host = _host(info.get('site'))
        note = notes.get('conferences', {}).get(name, {})
        conference_rows[name] = {
            'calendar': (info.get('site', '') + info.get('ics', '')) or None,
            'configured': bool(host),
            'claims_in_current_state': seen.get(host, 0) if host else 0,
            **{k: note[k] for k in ('technical', 'permission', 'network', 'calendar_check') if k in note}}

    programs = {}
    for team in fbs:
        feed = teams.get(team, {})
        name = conf.get(team, 'Independent')
        school = bool(feed.get('ics'))
        row = conference_rows.get(name, {})
        # A configured calendar that a discovery run read and found to carry no results gives no entry at all.
        checked_empty = (row.get('calendar_check') or {}).get('results_present') is False
        via_conf = 'conference copy (observed)' if row.get('claims_in_current_state') else (
            'conference copy (configured, not observed)' if row.get('configured') and not checked_empty else None)
        note = notes.get('schools', {}).get(team, {})
        programs[team] = {
            'conference': name,
            'school_calendar': (feed['site'] + feed['ics']) if school else None,
            'school_rss': (feed['site'] + feed['rss']) if feed.get('rss') else None,
            'own_entry': 'school calendar' if school else via_conf,
            **{k: note[k] for k in ('technical', 'permission', 'network', 'alternatives') if k in note}}

    confirmed = lambda t: programs[t]['own_entry'] in ('school calendar', 'conference copy (observed)')
    games, upper, gaps = Counter(), Counter(), Counter()
    for game in report.get('schedule', []):
        home, away = game['home'], game['away']
        if home not in programs or away not in programs:
            continue
        n = sum(1 for t in (home, away) if confirmed(t))
        games[n] += 1
        upper[sum(1 for t in (home, away) if programs[t]['own_entry'])] += 1
        for t in (home, away):
            if not confirmed(t):
                gaps[t] += 1
    for team, count in gaps.items():
        programs[team]['games_without_own_entry'] = count

    without = sorted(t for t, p in programs.items() if not p['own_entry'])
    unobserved = sorted(t for t, p in programs.items() if p['own_entry'] == 'conference copy (configured, not observed)')
    return {
        'schema': 'source-coverage/1',
        'purpose': 'Which independent official entries exist for every FBS program, and why any are missing. '
                   'Regenerated from committed files; causes not established stay unknown.',
        'built_from': [str(FEEDS), str(RIGHTS) + ' (coverage)', str(STATE) + ' (evidence hosts)', str(REPORT)],
        'summary': {
            'programs': len(programs),
            'school_calendar': sum(1 for p in programs.values() if p['own_entry'] == 'school calendar'),
            'conference_copy_observed': sum(1 for p in programs.values() if p['own_entry'] == 'conference copy (observed)'),
            'conference_copy_not_observed': unobserved,
            'no_own_entry': without,
            'fbs_games_by_entries': {'two_independent': games[2], 'one': games[1], 'none': games[0]},
            'fbs_games_by_entries_if_unobserved_copies_work': {'two_independent': upper[2], 'one': upper[1], 'none': upper[0]},
        },
        'conferences': conference_rows,
        'programs': programs,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--output', type=Path, default=OUT)
    parser.add_argument('--library', type=Path, help='file the coverage gap in this Master Knowledge Library ledger')
    args = parser.parse_args(argv)
    load = lambda p: json.loads(Path(p).read_text())
    doc = build(load(FEEDS), load(RIGHTS), load(STATE), load(REPORT))
    args.output.write_text(json.dumps(doc, indent=1, ensure_ascii=False, sort_keys=False) + '\n')
    s = doc['summary']
    if args.library:
        register(doc, args.library, load(STATE).get('updated_at') or load(REPORT)['generated_at'])
    print(f"{s['programs']} programs: {s['school_calendar']} school calendars, {s['conference_copy_observed']} conference "
          f"copy, {len(s['conference_copy_not_observed'])} unobserved copy, {len(s['no_own_entry'])} without an own entry; "
          f"FBS games {s['fbs_games_by_entries']} (upper bound {s['fbs_games_by_entries_if_unobserved_copies_work']})")
    return 0



def file_finding(ledger_path, fid, at, fields, *, category, status, note):
    """File or update one finding in the Master Knowledge Library ledger (same lifecycle as data_integrity.register)."""
    from cfa_knowledge.library import STAGES
    ledger = json.loads(Path(ledger_path).read_text())
    found = next((f for f in ledger['findings'] if f['id'] == fid), None)
    if found is None:
        upto = STAGES[:STAGES.index(status) + 1]
        found = {'id': fid, 'category': category, 'detected_at': at, 'deterministic': True,
                 'responsible_function': 'Research Librarian', 'correction_history': [], 'verification': None,
                 'prevention': None, 'status': status,
                 'history': [{'stage': s, 'at': at, 'by': 'Independent Library Auditor' if s == 'detect' else 'Research Librarian',
                              **({'note': note} if s == 'investigate' else {})} for s in upto]}
        ledger['findings'].append(found)
    found.update(fields, last_detected_at=at)
    ledger['summary'] = {'by_status': {s: sum(f['status'] == s for f in ledger['findings']) for s in STAGES},
                         'findings': len(ledger['findings'])}
    Path(ledger_path).write_text(json.dumps(ledger, indent=1, sort_keys=True) + '\n')
    return found


def register(doc, ledger_path, at):
    """File the coverage gap as one library finding, updated in place on every rebuild."""
    s = doc['summary']
    games = s['fbs_games_by_entries']
    return file_finding(ledger_path, 'LAF-coverage-own-entries', at, {
        'check': 'source_coverage', 'detection_method': 'source_coverage', 'severity': 'medium',
        'summary': (f"{len(s['no_own_entry'])} programs have no official entry of their own and "
                    f"{len(s['conference_copy_not_observed'])} rely on a conference copy not observed in production; "
                    f"{games['one']} FBS games have one independent entry and {games['none']} have none"),
        'affected_records': [f'cfa:team:{t}' for t in s['no_own_entry'] + s['conference_copy_not_observed']],
        'affected_count': len(s['no_own_entry']) + len(s['conference_copy_not_observed']),
        'root_cause': 'non-Sidearm school platforms (discovery tried only the Sidearm path), no SEC feed, '
                      'Big Ten calendar refused (HTTP 403); causes not established stay open',
        'research_effect': 'these programs\' finals cannot be independently verified and wait for CFBD',
        'evidence': {'directory': str(OUT), 'register': str(RIGHTS) + ' -> coverage', 'games_by_entries': games},
        'proposed_correction': 'one robots.txt-checked discovery run on GitHub Actions for non-Sidearm calendar paths; '
                               'owner decision on the SEC schedule page (robots.txt disallows AI agents)'},
        category='source', status='investigate', note='coverage computed from committed files; no site contacted')


if __name__ == '__main__':
    raise SystemExit(main())
