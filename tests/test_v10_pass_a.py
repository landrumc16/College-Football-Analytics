"""Version 10 Pass A (M1 foundation, M2 self-maintenance): contracts, registry, scheduler, ledger, integrity audits,
latency ledger with full denominator, safe rollback. Requirement IDs: V10-1.1 to V10-1.5, V10-2.1 to V10-2.6."""
import hashlib
import json
import shutil
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from cfb_analytics import contracts, fast_publish as fp, integrity_audit as ia, intelligence as intel, latency_ledger as ll
from cfb_analytics import watch_keeper

ROOT = Path(__file__).resolve().parents[1]
NOW = datetime(2026, 12, 6, 6, 0, tzinfo=timezone.utc)


# ---- V10-1.2 unified data contracts ----------------------------------------------------------------------------
def test_every_served_file_has_a_contract_and_satisfies_it():
    assert contracts.check_repository() == {}


def test_contracts_refuse_truncated_wrong_or_uncontracted_files(tmp_path):
    c = contracts.for_site('fast-results.json')
    assert contracts.validate_bytes(b'{"schema_version": 1', c)                     # truncated
    assert contracts.validate_bytes(b'{"records": []}', c)                          # missing fields
    assert contracts.validate({}, c) and contracts.validate([], c)
    assert contracts.for_site('v7-team-lines/texas-tech.json')['source'] == 'web/public/v7-team-lines/*.json'
    root = tmp_path
    (root / 'web' / 'public').mkdir(parents=True)
    (root / 'web' / 'public' / 'new-feature.json').write_text('{"x": 1}')
    assert contracts.check_repository(root, contracts=[]) == {'web/public/new-feature.json': ['served JSON file without a data contract']}


def test_fast_lane_files_are_checked_with_the_same_contracts():
    for source, served in fp.SERVED.items():
        assert contracts.for_site(served) is not None and contracts.for_source(source) is not None, source


# ---- V10-1.1 specialist registry -------------------------------------------------------------------------------
def test_registry_is_valid_and_every_scheduled_workflow_has_a_specialist_with_recovery():
    assert intel.validate_registry() == []


def test_registry_rejects_unknown_priority_and_unregistered_schedules(tmp_path):
    registry = intel.load_registry()
    broken = {'specialists': [dict(registry['specialists'][0], priority='urgent')]}
    problems = intel.validate_registry(broken)
    assert any('unknown priority' in p for p in problems)
    assert any('refresh-data.yml: scheduled workflow without a registered specialist' in p for p in problems)


def test_keeper_recovers_exactly_the_workflows_the_registry_declares():
    assert watch_keeper.RECOVERABLE == ('refresh-data.yml', 'refresh-polls.yml', 'v8-stats-refresh.yml')


# ---- V10-1.5 resource scheduler --------------------------------------------------------------------------------
def test_scheduler_never_lets_background_work_delay_monitoring_or_spend_protected_capacity():
    specs = intel.specialists()
    production, enrichment, background = specs['reconciliation.cfbd'], specs['enrichment.statistics'], specs['data_preparation.backfill']
    assert intel.allow(production, cfbd_calls=6, remaining=5, days_to_reset=10, event_window=True)[0]      # never deferred
    assert not intel.allow(background, cfbd_calls=0, event_window=True)[0]                                 # event window
    floor = intel.protected_capacity(20)                                                                  # 6/day + 8
    assert floor == 128
    assert not intel.allow(background, cfbd_calls=10, remaining=floor + 5, days_to_reset=20)[0]           # protected
    assert not intel.allow(background, cfbd_calls=10, remaining=floor + 15, days_to_reset=20)[0]          # half of headroom
    assert intel.allow(background, cfbd_calls=10, remaining=floor + 50, days_to_reset=20)[0]
    # Event days ahead are protected too: four game/release days reserve 4 x 25 more calls.
    assert intel.protected_capacity(20, 4) == floor + 100
    assert not intel.allow(background, cfbd_calls=10, remaining=floor + 50, days_to_reset=20, event_days=4)[0]
    assert not intel.allow(background, cfbd_calls=10, remaining=900, days_to_reset=20, spent_this_month=145)[0]  # monthly
    assert not intel.allow(enrichment, cfbd_calls=7, remaining=floor + 3, days_to_reset=20)[0]
    assert intel.allow(enrichment, cfbd_calls=7, remaining=floor + 3, days_to_reset=20, event_window=True)[0] is False

    assert not intel.allow(background, cfbd_calls=1, remaining=None)[0]                                   # quota unknown


def test_event_days_counted_from_the_schedule_and_release_calendar():
    from datetime import date
    games = [{'start_date': '2026-12-05T01:00:00Z'}, {'start_date': '2026-12-05T21:00:00Z'},
             {'start_date': '2026-12-12T20:00:00Z'}, {'start_date': '2026-11-28T20:00:00Z', 'completed': True}]
    now = datetime(2026, 12, 2, 12, tzinfo=timezone.utc)
    assert intel.upcoming_event_days(games, now, datetime(2027, 1, 1, tzinfo=timezone.utc), {date(2026, 12, 6)}) == 3


# ---- V10-1.3 decision ledger -----------------------------------------------------------------------------------
def test_ledger_appends_and_summarizes_without_ever_raising(tmp_path):
    path = tmp_path / 'ledger.jsonl'
    intel.record('operations.publication', 'route', {'lane': 'fast'}, path=path)
    intel.record('operations.publication', 'published', {'commit_to_live_seconds': 41}, path=path)
    intel.record('operations.keeper', 'recovery', {}, path=path)
    entries = intel.read(path)
    assert [e['decision'] for e in entries] == ['route', 'published', 'recovery']
    assert intel.summarize(entries)['by_decision']['operations.publication:route'] == 1
    intel.record('x', 'y', path=tmp_path / 'missing-dir' / 'ledger.jsonl')                           # no exception


# ---- V10-2.1 integrity audits (seeded corruption) ---------------------------------------------------------------
@pytest.fixture
def repo(tmp_path):
    for rel in ['data/season-2026-report.json', 'data/poll-2026-snapshot.json', 'data/cfbd-2026-games.json',
                'web/public/fast-results.json', 'web/public/postseason-2026.json']:
        (tmp_path / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(ROOT / rel, tmp_path / rel)
    return tmp_path


def _ids(checks):
    return {c['id'] for c in checks if not c['ok']}


def test_integrity_audit_passes_on_the_published_data(repo):
    assert _ids(ia.repository_checks(repo)) == {'contracts'}          # tmp repo lacks the other served files only
    assert _ids(ia.repository_checks(ROOT)) == set()


def test_integrity_audit_catches_seeded_corruptions(repo):
    report = json.loads((repo / 'data/season-2026-report.json').read_text())
    report['rankings'][0]['wins'] += 1
    (repo / 'data/season-2026-report.json').write_text(json.dumps(report))
    polls = json.loads((repo / 'data/poll-2026-snapshot.json').read_text())
    polls['ap_top25'] = polls['ap_top25'][:24]
    (repo / 'data/poll-2026-snapshot.json').write_text(json.dumps(polls))
    fast = json.loads((repo / 'web/public/fast-results.json').read_text())
    fast['events'].append({'game_id': 1, 'home_score': -3})
    (repo / 'web/public/fast-results.json').write_text(json.dumps(fast))
    post = {'season': 2026, 'games': [{'home': 'A', 'away': 'B'}, {'home': 'B', 'away': 'A'}]}
    (repo / 'web/public/postseason-2026.json').write_text(json.dumps(post))
    failed = _ids(ia.repository_checks(repo))
    assert {'records_vs_results', 'polls_complete', 'rapid_results_valid', 'postseason_unique'} <= failed


def test_live_audit_detects_stale_wrong_or_lagging_deployments(repo):
    head = 'b' * 40
    served = {f: (repo / s).read_bytes() for s, f in ia.LIVE_DATA.items() if (repo / s).exists()}
    served['season-report.json'] = (repo / 'data/season-2026-report.json').read_bytes()
    version = json.dumps({'commit': head, 'run_id': '1', 'artifact': 'github-pages', 'lane': 'fast', 'deployed_at': 'x'}).encode()
    site = {'deploy-version.json': version, **served}
    fetch = lambda url: site[url.rsplit('/', 1)[1]]
    assert _ids(ia.live_checks(head, NOW, root=repo, site='https://s/', fetch=fetch)) == set()
    # A full build recalculates the report and restamps only its build time: not a mismatch (production, Dec 2).
    report = json.loads(served['season-report.json'])
    site['season-report.json'] = json.dumps({**report, 'generated_at': '2026-12-02T21:18:54+00:00'}).encode()
    assert _ids(ia.live_checks(head, NOW, root=repo, site='https://s/', fetch=fetch)) == set()
    changed = json.loads(served['season-report.json'])
    changed['rankings'] = changed['rankings'][1:]
    site['season-report.json'] = json.dumps({**changed, 'generated_at': 'x'}).encode()
    assert _ids(ia.live_checks(head, NOW, root=repo, site='https://s/', fetch=fetch)) == {'live_data_matches_repository'}
    site['season-report.json'] = served['season-report.json']
    site['fast-results.json'] = json.dumps({**json.loads(served['fast-results.json']), 'generated_at': 'x'}).encode()
    assert _ids(ia.live_checks(head, NOW, root=repo, site='https://s/', fetch=fetch)) == {'live_data_matches_repository'}
    site['fast-results.json'] = b'{"tampered": true}'
    assert _ids(ia.live_checks(head, NOW, root=repo, site='https://s/', fetch=fetch)) == {'live_data_matches_repository'}
    old = json.dumps({'commit': 'a' * 40, 'run_id': '1', 'artifact': 'g', 'lane': 'full', 'deployed_at': 'x'}).encode()
    site['deploy-version.json'] = old
    lag = ia.live_checks(head, NOW - timedelta(hours=1), root=repo, site='https://s/', fetch=fetch, compare=lambda a, b: ('ahead', [], []), now=NOW)
    assert _ids(lag) == {'live_is_current'}
    fresh = ia.live_checks(head, NOW - timedelta(minutes=5), root=repo, site='https://s/', fetch=fetch, compare=lambda a, b: ('ahead', [], []), now=NOW)
    assert _ids(fresh) == set()                                       # deployment in progress, not a failure
    behind = ia.live_checks(head, NOW, root=repo, site='https://s/', fetch=fetch, compare=lambda a, b: ('behind', [], []), now=NOW)
    assert _ids(behind) == {'live_is_current'}


def test_live_report_rebuilt_by_the_deployment_reconciles_only_with_the_exact_rebuild(repo):
    # Production, Dec 3: merging report-changing code redeploys a report rebuilt from the committed snapshot, while the
    # committed copy waits for the next refresh. The live report must equal that deterministic rebuild, nothing else.
    head = 'b' * 40
    committed = json.loads((repo / 'data/season-2026-report.json').read_text())
    rebuilt = {**committed, 'generated_at': 'later', 'rankings': committed['rankings'][::-1]}
    served = {f: (repo / s).read_bytes() for s, f in ia.LIVE_DATA.items() if (repo / s).exists()}
    site = {'deploy-version.json': json.dumps({'commit': head, 'run_id': '1', 'artifact': 'github-pages', 'lane': 'full',
                                               'deployed_at': 'x'}).encode(), **served,
            'season-report.json': json.dumps({**rebuilt, 'generated_at': 'live'}).encode()}
    fetch = lambda url: site[url.rsplit('/', 1)[1]]
    checks = ia.live_checks(head, NOW, root=repo, site='https://s/', fetch=fetch, rebuild=lambda root: rebuilt)
    assert _ids(checks) == set()
    assert 'equals the deployment rebuild' in next(c for c in checks if c['id'] == 'live_data_matches_repository')['detail']
    tampered = {**rebuilt, 'rankings': rebuilt['rankings'][1:]}
    site['season-report.json'] = json.dumps(tampered).encode()
    assert _ids(ia.live_checks(head, NOW, root=repo, site='https://s/', fetch=fetch, rebuild=lambda root: rebuilt)) == {'live_data_matches_repository'}
    site['season-report.json'] = json.dumps(rebuilt).encode()            # a rebuild that cannot be reproduced still fails
    assert _ids(ia.live_checks(head, NOW, root=repo, site='https://s/', fetch=fetch, rebuild=lambda root: None)) == {'live_data_matches_repository'}


def _live_site(repo, head, report):
    served = {f: (repo / s).read_bytes() for s, f in ia.LIVE_DATA.items() if (repo / s).exists()}
    return {'deploy-version.json': json.dumps({'commit': head, 'run_id': '1', 'artifact': 'github-pages', 'lane': 'full',
                                               'deployed_at': 'x'}).encode(), **served,
            'season-report.json': json.dumps(report).encode()}


def test_rebuild_reconciliation_ignores_only_the_generated_timestamp(repo):
    # Owner requirement (Dec 3): only the generated timestamp may differ. Any other field, at any depth, still alerts.
    head = 'b' * 40
    committed = json.loads((repo / 'data/season-2026-report.json').read_text())
    rebuilt = {**committed, 'generated_at': 'rebuild', 'rankings': committed['rankings'][::-1]}
    fetch_for = lambda site: (lambda url: site[url.rsplit('/', 1)[1]])
    ok = _live_site(repo, head, {**rebuilt, 'generated_at': 'live'})
    assert _ids(ia.live_checks(head, NOW, root=repo, site='https://s/', fetch=fetch_for(ok), rebuild=lambda r: rebuilt)) == set()
    row = dict(rebuilt['rankings'][0], rating=rebuilt['rankings'][0]['rating'] + 1e-9)       # a tiny numeric change
    for altered in ({**rebuilt, 'retrieved_at': 'other'}, {**rebuilt, 'rankings': [row, *rebuilt['rankings'][1:]]},
                    {**rebuilt, 'extra': True}, {k: v for k, v in rebuilt.items() if k != 'rankings'}):
        site = _live_site(repo, head, {**altered, 'generated_at': 'live'})
        assert _ids(ia.live_checks(head, NOW, root=repo, site='https://s/', fetch=fetch_for(site),
                                   rebuild=lambda r: rebuilt)) == {'live_data_matches_repository'}


def test_rebuild_reconciliation_never_excuses_other_served_files(repo):
    # A report that matches the rebuild does not excuse an unauthorized change to any other served file.
    head = 'b' * 40
    committed = json.loads((repo / 'data/season-2026-report.json').read_text())
    site = _live_site(repo, head, {**committed, 'generated_at': 'live'})
    polls = json.loads(site['poll-snapshot.json'])
    polls['ap_top25'][0]['rank'] = 2
    site['poll-snapshot.json'] = json.dumps(polls).encode()
    checks = ia.live_checks(head, NOW, root=repo, site='https://s/', fetch=lambda url: site[url.rsplit('/', 1)[1]],
                            rebuild=lambda r: committed)
    assert _ids(checks) == {'live_data_matches_repository'}
    assert 'poll-snapshot.json' in next(c for c in checks if c['id'] == 'live_data_matches_repository')['detail']


def test_stale_snapshot_reconciles_only_with_the_marked_stale_committed_report(repo):
    # A snapshot older than 72 hours: the deployment publishes the committed report marked stale. A live report
    # without that marking, or rebuilt from the stale snapshot, is a real inconsistency.
    head = 'b' * 40
    games = json.loads((repo / 'data/cfbd-2026-games.json').read_text())
    games['retrieved_at'] = '2026-11-01T00:00:00Z'
    (repo / 'data/cfbd-2026-games.json').write_text(json.dumps(games))
    committed = json.loads((repo / 'data/season-2026-report.json').read_text())
    expected = ia.rebuilt_report(repo, now=datetime(2026, 12, 3, tzinfo=timezone.utc))
    assert expected['data_freshness']['cfbd_snapshot_stale'] is True
    rebuild = lambda r: ia.rebuilt_report(r, now=datetime(2026, 12, 3, tzinfo=timezone.utc))
    marked = _live_site(repo, head, {**expected, 'generated_at': 'live'})
    assert expected != committed                                         # the marking is the only difference
    assert _ids(ia.live_checks(head, NOW, root=repo, site='https://s/', fetch=lambda url: marked[url.rsplit('/', 1)[1]],
                               rebuild=rebuild)) == set()
    rebuilt_from_stale = {**committed, 'rankings': committed['rankings'][::-1]}   # a rebuild the deployment never makes
    for wrong in ({**committed, 'data_freshness': dict(committed['data_freshness'], status='stale?')}, rebuilt_from_stale):
        site = _live_site(repo, head, {**wrong, 'generated_at': 'live'})
        assert _ids(ia.live_checks(head, NOW, root=repo, site='https://s/', fetch=lambda url: site[url.rsplit('/', 1)[1]],
                                   rebuild=rebuild)) == {'live_data_matches_repository'}


def test_rebuilt_report_reproduces_the_deployment_rules(tmp_path):
    # Stale snapshot: the committed report is published marked stale (dashboard.yml); never rebuilt from stale data.
    (tmp_path / 'data').mkdir()
    (tmp_path / 'data/cfbd-2026-games.json').write_text(json.dumps({'retrieved_at': '2026-11-01T00:00:00Z', 'games': []}))
    (tmp_path / 'data/season-2026-report.json').write_text(json.dumps({'season': 2026, 'rankings': []}))
    stale = ia.rebuilt_report(tmp_path, now=datetime(2026, 12, 3, tzinfo=timezone.utc))
    assert stale['data_freshness']['cfbd_snapshot_stale'] is True and stale['rankings'] == []
    (tmp_path / 'data/cfbd-2026-games.json').write_text('not json')
    assert ia.rebuilt_report(tmp_path) is None


def test_integrity_failures_become_freshness_alerts_with_severity():
    alerts = watch_keeper.integrity_alerts({'checks': [{'id': 'records_vs_results', 'ok': False, 'detail': 'x'},
                                                       {'id': 'live_is_current', 'ok': False, 'detail': 'lag'},
                                                       {'id': 'contracts', 'ok': True, 'detail': ''}]})
    assert [(a['key'], a['severity']) for a in alerts] == [('integrity:records_vs_results', 'critical'),
                                                           ('integrity:live_is_current', 'warning')]


# ---- V10-2.5 latency ledger with full denominator ---------------------------------------------------------------
GAMES = [{'game_id': 1, 'home': 'A', 'away': 'B', 'week': 14, 'start_date': '2026-12-05T01:00:00Z'},
         {'game_id': 2, 'home': 'C', 'away': 'D', 'week': 14, 'start_date': '2026-12-05T17:00:00Z'},
         {'game_id': 3, 'home': 'E', 'away': 'F', 'week': 14, 'start_date': '2026-12-05T20:00:00Z'},
         {'game_id': 4, 'home': 'G', 'away': 'H', 'week': 14, 'start_date': '2026-12-05T21:00:00Z'},
         {'game_id': 5, 'home': 'A', 'away': 'FCS', 'week': 14, 'start_date': '2026-12-05T18:00:00Z'}]
FBS = set('ABCDEFGH')


def watcher_report():
    return {'generated_at': '2026-12-06T05:00:00+00:00',
            'events': [
                # bounded, 4 minutes: within
                {'kind': 'final', 'detail': {'game_id': 1}, 'source': 'cfbd/games', 'available_after': '2026-12-05T04:30:00+00:00',
                 'detected_at': '2026-12-05T04:31:00+00:00', 'published_at': '2026-12-05T04:34:00+00:00'},
                # bounded, 9 minutes: late
                {'kind': 'final', 'detail': {'game_id': 2}, 'source': 'cfbd/games', 'available_after': '2026-12-05T20:30:00+00:00',
                 'detected_at': '2026-12-05T20:31:00+00:00', 'published_at': '2026-12-05T20:39:00+00:00'},
                # published without a bound: unbounded (not counted as within)
                {'kind': 'final', 'detail': {'game_id': 3}, 'source': 'cfbd/games', 'available_after': None,
                 'detected_at': '2026-12-05T23:40:00+00:00', 'published_at': '2026-12-05T23:42:00+00:00'},
                {'kind': 'cfp', 'detail': {'release': '2026-12-06'}, 'source': 'official-page', 'available_after': None,
                 'detected_at': None, 'published_at': None}],
            # game 4: official calendar path (two rounds without the final, then publish)
            'ai_research': {'batches': [{'batch_id': 'b1', 'queued_at': '2026-12-06T00:50:00+00:00', 'games': 1}],
                            'decisions': [{'game_id': 4, 'decision': 'insufficient', 'researched_at': '2026-12-06T00:46:00+00:00'},
                                          {'game_id': 4, 'decision': 'publish', 'researched_at': '2026-12-06T00:50:00+00:00'}]},
            'rapid_results': {'events': [{'batch_id': 'b1', 'status': 'published', 'published_at': '2026-12-06T00:50:30+00:00'}]},
            'source_health': {'official': {'failures': 2, 'last_error': 'HTTP 503'}, 'games': {'failures': 0}}}


def test_latency_denominator_counts_every_due_item_including_misses_and_unmeasured():
    ledger = ll.merge({}, watcher_report(), run_id='42')
    due = ll.denominator(GAMES, FBS, NOW, datetime(2026, 12, 4, tzinfo=timezone.utc), NOW,
                         cfp_dates=set(), poll_due=lambda k: NOW + timedelta(days=1))
    assert sorted(due) == ['game:1', 'game:2', 'game:3', 'game:4', 'game:5']   # FBS-vs-FCS game 5 is in the count
    r = ll.report(ledger, due, NOW)
    assert r['counts'] == {'within': 2, 'late': 1, 'unbounded': 1, 'unmeasured': 0, 'missed': 1}   # game 5 never measured
    assert r['within_share'] == 0.4 and r['objective_status'] == 'unverified: insufficient evidence'
    assert r['outages'] and r['outages'][0]['source'] == 'official'          # outages visible, never excluded
    due['game:99'] = {'kind': 'game', 'due_at': NOW}
    assert ll.report(ledger, due, NOW)['counts']['missed'] == 2              # never published -> missed, in the count
    again = ll.report(ledger, due, NOW, published={'game:99', 'game:5'})     # published but never timed -> unmeasured
    assert again['counts']['unmeasured'] == 2 and again['counts']['missed'] == 0 and again['within_share'] == round(2 / 6, 4)


def test_denominator_includes_selections_final_polls_and_lists_untimed_games():
    post = [{'game_id': 90, 'home': 'A', 'away': 'C', 'start_date': '2027-01-19T00:30:00Z'}]
    later = datetime(2027, 1, 25, tzinfo=timezone.utc)
    sel = datetime(2026, 12, 6, 17, 0, tzinfo=timezone.utc)
    games = GAMES + [{'game_id': 6, 'home': 'A', 'away': 'B', 'week': 14, 'start_date': None, 'completed': True}]
    due = ll.denominator(games, FBS, later, datetime(2026, 12, 1, tzinfo=timezone.utc), later, cfp_dates=set(),
                         selections_at=sel, postseason=post)
    assert 'selections:official' in due and 'game:90' in due
    assert {'poll:ap_top25:final', 'poll:coaches_top25:final'} <= set(due)
    assert due['_excluded'] == [{'key': 'game:6', 'reason': 'no scheduled kickoff time', 'counted': True}]
    assert 'game:6' in due                                                       # counted, cannot shrink the denominator
    r = ll.report({'items': {}}, due, later)
    assert r['excluded'] and r['counts']['missed'] == r['denominator']           # nothing measured: all missed, none hidden
    # Even a perfectly timed record cannot make an untimed game count as within five minutes.
    perfect = {'game:6': {'available_after': '2026-12-05T00:00:00+00:00', 'published_at': '2026-12-05T00:01:00+00:00'}}
    assert ll.report({'items': perfect}, due, later, published={'game:6'})['counts']['within'] == 0


def test_official_calendar_batches_confirmed_in_a_later_run_are_joined():
    # Nov 29 production shape: queued in one watcher run, confirmed live 11 hours later by another run.
    queued = {'ai_research': {'batches': [{'batch_id': 'b9', 'queued_at': '2026-11-29T06:09:59+00:00', 'games': 1}],
                              'decisions': [{'game_id': 7, 'decision': 'insufficient', 'researched_at': '2026-11-29T06:05:00+00:00'},
                                            {'game_id': 7, 'decision': 'publish', 'researched_at': '2026-11-29T06:09:59+00:00'}]},
              'rapid_results': {'events': []}, 'generated_at': '2026-11-29T08:00:00+00:00'}
    later = {'rapid_results': {'events': [{'batch_id': 'b9', 'published_at': '2026-11-29T17:00:20+00:00'}]},
             'generated_at': '2026-11-29T18:00:00+00:00'}
    ledger = ll.merge(ll.merge({}, queued, '1'), later, '2')
    item = ledger['items']['game:7']
    assert item['published_at'] == '2026-11-29T17:00:20+00:00'
    assert ll.classify(item)[0] == 'late'                                     # honest: the Nov 29 delay counts as late


def test_objective_is_verified_only_with_representative_evidence():
    items = {f'game:{i}': {'available_after': '2026-12-05T00:00:00+00:00', 'detected_at': '2026-12-05T00:01:00+00:00',
                           'published_at': '2026-12-05T00:03:00+00:00'} for i in range(100)}
    items.update({f'cfp:{i}': dict(items['game:0']) for i in range(6)})
    due = {k: {'kind': 'game' if k.startswith('game') else 'ranking', 'due_at': NOW} for k in items}
    assert ll.report({'items': items}, due, NOW)['objective_status'] == 'met'
    for k in list(items)[:6]:
        items[k]['published_at'] = '2026-12-05T00:09:00+00:00'
    assert ll.report({'items': items}, due, NOW)['objective_status'] == 'not met'      # 100/106 = 94.3%


def test_merge_keeps_the_earliest_publication_and_starts_the_measurement_window():
    ledger = ll.merge({}, watcher_report(), run_id='1')
    later = watcher_report()
    later['events'][0]['published_at'] = '2026-12-05T05:00:00+00:00'
    ledger = ll.merge(ledger, later, run_id='2')
    assert ledger['items']['game:1']['published_at'] == '2026-12-05T04:34:00+00:00' and ledger['runs'] == ['1', '2']
    assert ledger['started_at'] == '2026-12-06T05:00:00+00:00'


# ---- V10-2.6 safe rollback ---------------------------------------------------------------------------------------
def _site(tmp_path, data):
    site = tmp_path / 'site'
    site.mkdir()
    (site / 'index.html').write_text('<div id="root"></div> old application')
    for name, body in data.items():
        (site / name).write_text(body)
    return site


def test_rollback_restores_the_application_but_rolls_every_verified_data_file_forward(tmp_path):
    site = _site(tmp_path, {'fast-results.json': '{"old": 1}', 'season-report.json': '{"old": 1}'})
    copied = fp.overlay(site, ROOT, None, fp.ROLLBACK_DATA)
    for source, served in fp.ROLLBACK_DATA.items():
        assert (site / served).read_bytes() == (ROOT / source).read_bytes()   # newer verified data survives
    assert {c['path'] for c in copied} == set(fp.ROLLBACK_DATA.values())
    assert 'old application' in (site / 'index.html').read_text()           # application restored as is


def test_rollback_refuses_a_bad_data_file_and_writes_nothing(tmp_path):
    repo = tmp_path / 'repo'
    for source in fp.ROLLBACK_DATA:
        (repo / source).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(ROOT / source, repo / source)
    (repo / 'web/public/postseason-2026.json').write_text('{"season": 2026')          # truncated
    site = _site(tmp_path, {'fast-results.json': '{"old": 1}'})
    with pytest.raises(ValueError):
        fp.overlay(site, repo, None, fp.ROLLBACK_DATA)
    assert (site / 'fast-results.json').read_text() == '{"old": 1}'                    # nothing half-replaced


def test_rollback_can_never_replace_newer_live_information():
    live = {'commit': 'n' * 40, 'run_id': '9', 'artifact': 'github-pages'}
    assert not fp.guard(live, 'o' * 40, ancestor_fn=lambda older, newer: older == 'o' * 40)   # older data commit
    assert fp.guard(live, 'n' * 40)                                                           # same data, older app


def test_latency_recording_never_extends_a_watcher_run():
    """Safeguard 5: recording runs in its own workflow after the watcher finishes, not inside the watcher job."""
    watcher = (ROOT / '.github/workflows/event-watcher.yml').read_text()
    ledger = (ROOT / '.github/workflows/latency-ledger.yml').read_text()
    assert 'latency_ledger merge' not in watcher
    assert "workflows: ['Event-driven game-day watcher']" in ledger and 'group: latency-ledger' in ledger
    assert 'latency_ledger merge' in ledger and 'run-id: ${{ github.event.workflow_run.id }}' in ledger


def test_status_refresh_dispatch_never_forces_a_full_rebuild_and_smoke_test_tolerates_propagation():
    """Dec 2 production loop: the keeper's status refresh on a human-authored commit took the manual full-build lane,
    which restamped the report; the smoke test then compared against a CDN-cached copy and failed at once, and the
    failed-deployment alert requested yet another redeploy."""
    workflow = (ROOT / '.github/workflows/dashboard.yml').read_text()
    assert 'status_refresh:' in workflow.split('workflow_run:')[0]
    route = workflow.split('Manual run: full build')[0].splitlines()[-2]  # the condition line above the echo
    assert '"${{ inputs.status_refresh }}" != "true"' in route
    smoke = workflow.split('Smoke-test published dashboard')[1].split('- name:')[0]
    assert 'season-report.json?deployment=${GITHUB_RUN_ID}-${attempt}' in smoke
    assert 'sys.exit(75)' in smoke and '[ "$rc" = 75 ] && [ "$attempt" -lt 5 ]' in smoke
    assert smoke.count('sys.exit(75)') == 2                       # only the two propagation comparisons are retried
