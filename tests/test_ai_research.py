"""AI-assisted rapid results adapter (issue #74): verification, safety and the full rapid lifecycle.

Fixtures replay situations observed in the November 28, 2026 live tests; no network access.
"""
import json
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from cfb_analytics import ai_research as ar
from cfb_analytics.rapid_results import transition

NOW = datetime(2026, 11, 28, 20, 40, tzinfo=timezone.utc)
GAME = {'game_id': 401858311, 'home': 'Miami (FL)', 'away': 'Boston College', 'completed': False,
        'home_score': None, 'away_score': None, 'start_date': '2026-11-28T17:00:00.000Z'}
PUBLISHERS = {'local10.com', 'on3.com', 'wkyt.com', 'statesboroherald.com', 'ncfootballnews.com', 'yahoo.com'}


def claim(url, home, away, **extra):
    return {'url': url, 'publisher': url.split('/')[2], 'home_score': home, 'away_score': away,
            'published_at': None, 'attribution': None, 'overtime': None, **extra}


def report(*claims, status='final'):
    return {'status': status, 'claims': list(claims)}


def test_consensus_outvotes_a_stale_espn_snapshot():
    # Live test: ESPN box score stuck at 38-11 while AP and local TV reported 45-11.
    r = report(claim('https://www.espn.com/college-football/boxscore/_/gameId/401858311', 38, 11),
               claim('https://apnews.com/article/miami-boston-college', 45, 11),
               claim('https://www.local10.com/sports/2026/11/28/miami-routs-bc', 45, 11),
               claim('https://www.on3.com/teams/miami/news/recap', 45, 11))
    d = ar.verify(GAME, r, PUBLISHERS)
    assert d['decision'] == 'publish' and (d['home_score'], d['away_score']) == (45, 11)
    assert d['families'] == ['ap', 'local10.com', 'on3.com'] and d['conflicts'][0]['families'] == ['espn']


def test_content_farms_and_prediction_markets_never_confirm():
    farms = report(claim('https://web.matrixnews.in/news/uconn-beats-wyoming', 45, 11),
                   claim('https://thelibraryestate.com/uconn-uses-bowers', 45, 11))
    assert ar.verify(GAME, farms, PUBLISHERS)['decision'] == 'insufficient'
    market = report(claim('https://polymarket.com/sports/cfb/navy-charlotte', 45, 11),
                    claim('https://ncfootballnews.com/scores-today', 45, 11))
    d = ar.verify(GAME, market, PUBLISHERS)
    assert d['decision'] == 'insufficient' and d['rejected'][0]['reason'] == 'excluded source type'


def test_syndicated_ap_copies_count_once():
    r = report(claim('https://www.washingtonpost.com/sports/colleges/2026/11/28/x', 45, 11),
               claim('https://sports.yahoo.com/article/x', 45, 11, attribution='Associated Press'),
               claim('https://www.wusa9.com/article/syndication/associatedpress/x', 45, 11, attribution='AP'))
    d = ar.verify(GAME, r, PUBLISHERS)
    assert d['families'] == ['ap'] and d['decision'] == 'insufficient'


def test_live_scores_placeholders_and_conflicts_are_withheld():
    assert ar.verify(GAME, report(claim('https://www.espn.com/x', 21, 13), status='in_progress'), PUBLISHERS)['decision'] == 'not_final'
    tie = report(claim('https://www.espn.com/x', 21, 21), claim('https://apnews.com/x', 21, 21))
    assert ar.verify(GAME, tie, PUBLISHERS)['decision'] == 'insufficient'      # ties rejected as finals
    split = report(claim('https://www.espn.com/x', 45, 11), claim('https://apnews.com/x', 45, 11),
                   claim('https://www.on3.com/x', 44, 11), claim('https://www.local10.com/x', 44, 11))
    assert ar.verify(GAME, split, PUBLISHERS)['decision'] == 'conflict'
    blank = report({'url': 'https://www.wsav.com/news/gsu', 'home_score': None, 'away_score': None})
    assert ar.verify(GAME, blank, PUBLISHERS)['rejected'][0]['reason'] == 'no explicit final score'


def test_statistics_only_where_stated_and_never_averaged():
    stats_a = {'home': {'total_yards': 520, 'turnovers': 0}, 'away': {'total_yards': 357}}
    stats_b = {'home': {'total_yards': 520, 'turnovers': 1}, 'away': {'total_yards': 357, 'rushing_yards': 90}}
    r = report(claim('https://www.espn.com/x', 45, 11, basic_stats=stats_a),
               claim('https://apnews.com/x', 45, 11, basic_stats=stats_b))
    d = ar.verify(GAME, r, PUBLISHERS)
    assert d['basic_stats'] == {'home': {'total_yards': 520}, 'away': {'rushing_yards': 90, 'total_yards': 357}}
    assert 'passing_yards' not in d['basic_stats']['home']                     # missing stays missing


def test_observation_matches_the_rapid_inbox_contract_and_publishes_provisionally():
    r = report(claim('https://apnews.com/article/x', 45, 11, published_at='2026-11-28T20:31:00Z'),
               claim('https://www.local10.com/x', 45, 11))
    d = ar.verify(GAME, r, PUBLISHERS)
    row = ar.observation(GAME, d, NOW)
    assert row['source'] == 'https://www.local10.com/x' and row['published_at'] == '2026-11-28T20:31:00+00:00'
    sources = ar.authorized_sources({'enabled': True, 'sources': {}, 'adapters': {'ai_research': True}}, [row])
    assert sources == {row['source']: 'ai_research'}
    state = transition(None, row, [GAME], sources)
    event = state['events'][0]
    assert event['status'] == 'provisional' and not event['model_ingestion_allowed']


def test_intake_refuses_disabled_adapter_tampered_evidence_and_cfbd_spoofing():
    d = ar.verify(GAME, report(claim('https://apnews.com/x', 45, 11), claim('https://www.local10.com/x', 45, 11)), PUBLISHERS)
    row = ar.observation(GAME, d, NOW)
    assert ar.authorized_sources({'enabled': True, 'sources': {}}, [row]) == {}
    assert ar.authorized_sources({'enabled': False, 'adapters': {'ai_research': True}}, [row]) == {}
    tampered = dict(row, evidence=[e for e in row['evidence'] if e['family'] == 'ap'])
    assert not ar.intake_authorized(dict(tampered, source='https://apnews.com/x'))
    assert not ar.intake_authorized(dict(row, source='https://api.collegefootballdata.com/games'))


def test_due_games_focus_on_the_completion_window_and_skip_known_results():
    sched = [dict(GAME, game_id=1, start_date='2026-11-28T17:00:00Z'), dict(GAME, game_id=2, start_date='2026-11-28T19:30:00Z'),
             dict(GAME, game_id=3, start_date='2026-11-28T16:00:00Z', completed=True)]
    assert [g['game_id'] for g in ar.due_games(sched, {'events': []}, NOW)] == [1]
    assert ar.due_games(sched, {'events': [{'game_id': 1}]}, NOW) == []
    assert ar.due_games(sched, None, NOW, {'1': (NOW - timedelta(minutes=2)).isoformat()}) == []


def test_research_failures_never_break_the_round():
    def boom(games, now):
        raise RuntimeError('search provider 529')
    rows, ledger, _ = ar.research_round([dict(GAME, start_date='2026-11-28T17:00:00Z')], None, boom, NOW)
    assert rows == [] and ledger[0]['decision'] == 'research_error'


def test_full_lifecycle_research_to_cfbd_confirmation_and_permanent_archive(tmp_path):
    """Research -> verified observation -> immutable batch/index -> provisional publication -> CFBD reconciliation
    (a corrected score) -> confirmed export and content-addressed archive. Uses the PR #79 CLI unchanged."""
    researched = {str(GAME['game_id']): report(claim('https://apnews.com/x', 45, 11), claim('https://www.local10.com/x', 45, 11))}
    sched = [dict(GAME, start_date='2026-11-28T17:00:00Z')]
    rows, ledger, _ = ar.research_round(sched, None, lambda games, now: researched, NOW)
    assert [d['decision'] for d in ledger] == ['publish']
    rows, dropped = ar.prevalidate(rows, sched, None, {'enabled': True})
    assert len(rows) == 1 and not dropped
    batch = ar.write_batch(tmp_path / 'rapid-inbox', tmp_path / 'rapid-inbox.json', rows, NOW)
    assert json.loads((tmp_path / 'rapid-inbox.json').read_text()) == {'batch_ids': [batch]}
    (tmp_path / 'schedule.json').write_text(json.dumps({'schedule': sched}))
    (tmp_path / 'sources.json').write_text(json.dumps({'enabled': True, 'sources': {'https://api.collegefootballdata.com/games': 'cfbd'},
                                                       'adapters': {'ai_research': True}}))
    common = ['--schedule', tmp_path / 'schedule.json', '--sources', tmp_path / 'sources.json', '--state', tmp_path / 'state.json',
              '--output', tmp_path / 'fast-results.json', '--archive', tmp_path / 'archive']
    def run(*args):
        done = subprocess.run([sys.executable, '-m', 'cfb_analytics.rapid_results_cli', *map(str, args)], capture_output=True, text=True)
        assert done.returncode == 0, done.stderr[-600:]
    run('--inbox', tmp_path / 'rapid-inbox' / f'{batch}.json', '--expected-batch', batch, *common)
    public = json.loads((tmp_path / 'fast-results.json').read_text())
    assert public['events'][0]['status'] == 'provisional' and public['records']['Miami (FL)']['provisional_games'] == 1
    assert public['events'][0]['source'] == 'https://www.local10.com/x'
    # CFBD later reports a different score: the authoritative path corrects it and archives the evidence.
    later = (NOW + timedelta(minutes=30)).isoformat()
    (tmp_path / 'cfbd.json').write_text(json.dumps({'retrieved_at': later, 'games': [
        {'id': GAME['game_id'], 'completed': True, 'homeTeam': 'Miami', 'awayTeam': 'Boston College', 'homePoints': 45, 'awayPoints': 13}]}))
    run('--inbox', tmp_path / 'none.json', '--reconcile-only', '--cfbd-snapshot', tmp_path / 'cfbd.json',
        '--confirmed-games', tmp_path / 'confirmed.json', *common)
    event = json.loads((tmp_path / 'fast-results.json').read_text())['events'][0]
    assert (event['status'], event['away_score'], event['model_ingestion_allowed']) == ('corrected', 13, True)
    assert json.loads((tmp_path / 'confirmed.json').read_text())[0]['source'] == 'https://api.collegefootballdata.com/games'
    archived = list((tmp_path / 'archive').glob('*.json'))
    assert len(archived) == 1
    history = json.loads((tmp_path / 'state.json').read_text())['history']
    assert history[0]['observation']['adapter'] == 'ai_research' and history[0]['observation']['evidence']
    # Replaying the same batch is idempotent and never rewrites the archive.
    before = archived[0].read_bytes()
    run('--inbox', tmp_path / 'rapid-inbox' / f'{batch}.json', '--expected-batch', batch, *common)
    assert archived[0].read_bytes() == before


def test_publisher_registry_is_reviewed_data_without_excluded_sites():
    data = json.loads(Path('operations/ai-research-publishers.json').read_text())
    listed = {d for group in data['vetted'].values() for d in group}
    assert listed and not (listed & ar.EXCLUDED)
    assert not {'thelibraryestate.com', 'matrixnews.in', 'ballexclusives.com', 'vavel.com'} & listed
    assert ar.load_publishers() == listed


def test_production_researcher_uses_web_search_only_and_parses_the_report_tool():
    class Block:
        def __init__(self, **kw): self.__dict__.update(kw)
    class Messages:
        def __init__(self): self.calls = []
        def create(self, **kw):
            self.calls.append(kw)
            games = [{'game_id': '401858311', 'status': 'final', 'claims': [claim('https://apnews.com/x', 45, 11)]},
                     {'game_id': '999', 'status': 'final', 'claims': []}]
            return Block(stop_reason='tool_use', usage=None, content=[Block(type='tool_use', name='report_results', input={'games': games})])
    client = Block(messages=Messages())
    researcher = ar.AnthropicResearcher(client=client)
    out = researcher([GAME], NOW)
    assert list(out) == ['401858311']                                          # unrequested games dropped
    call = client.messages.calls[0]
    tools = call['tools']
    assert call['model'] == 'claude-haiku-5-5' and tools[0]['type'] == 'web_search_20250305'   # lightweight default
    assert 'polymarket.com' in tools[0]['blocked_domains'] and tools[0]['max_uses'] == 2
    ar.AnthropicResearcher(model='claude-sonnet-5-5', client=client)([GAME], NOW)
    assert client.messages.calls[-1]['tools'][0]['type'] == 'web_search_20260209'
    assert not any(t.get('type', '').startswith('web_fetch') for t in tools)    # no direct page fetching


class WatcherProviders:
    """Fake GitHub/live-site provider for the watcher research step."""
    def __init__(self, registry):
        import base64
        self.registry, self.live, self.files, self.b64 = registry, {}, {}, base64
        self.files['operations/rapid-inbox.json'] = {'sha': 's0', 'content': base64.b64encode(b'{"batch_ids": []}').decode()}
    def rapid_inbox(self, published=()):
        return self.registry, {}
    def live_fast_results(self):
        return self.live
    def github(self, path, method='GET', body=None):
        name = path.split('contents/', 1)[1].split('?', 1)[0]
        if method == 'GET':
            return self.files[name]
        self.files[name] = {'sha': 's1', 'content': body['content']}
        return {}


def test_watcher_step_researches_due_games_and_queues_one_verified_batch():
    sched = [dict(GAME, start_date='2026-11-28T17:00:00Z')]
    calls, queued = [], []
    def researcher(games, now):
        calls.append([g['game_id'] for g in games])
        return {str(GAME['game_id']): report(claim('https://apnews.com/x', 45, 11), claim('https://www.local10.com/x', 45, 11))}
    off = WatcherProviders({'enabled': True, 'sources': {}, 'adapters': {'ai_research': False}})
    step = ar.ResearchStep(off, lambda: NOW, sched, researcher, enabled=True)
    step.step()
    assert calls == [] and step.batches == []                                    # registry kill switch
    on = WatcherProviders({'enabled': True, 'sources': {}, 'adapters': {'ai_research': True}})
    step = ar.ResearchStep(on, lambda: NOW, sched, researcher, enabled=True, on_batch=lambda registry, envelope: queued.append(envelope["batch_id"]))
    step.step()
    assert calls == [[GAME['game_id']]] and len(step.batches) == 1 and queued == [step.batches[0]["batch_id"]]
    index = json.loads(on.b64.b64decode(on.files['operations/rapid-inbox.json']['content']))
    batch = step.batches[0]['batch_id']
    assert index == {'batch_ids': [batch]} and f'operations/rapid-inbox/{batch}.json' in on.files
    step.next_run = None
    step.step()
    assert len(calls) == 1                                                       # queued games are not researched again
    assert ar.ResearchStep(on, lambda: NOW, sched, None, enabled=True).enabled is False   # no key/SDK: stays off


def test_watcher_step_respects_its_request_cap():
    sched = [dict(GAME, game_id=i, start_date='2026-11-28T17:00:00Z') for i in range(1, 20)]
    providers = WatcherProviders({'enabled': True, 'sources': {}, 'adapters': {'ai_research': True}})
    step = ar.ResearchStep(providers, lambda: NOW, sched, lambda games, now: {}, enabled=True, max_requests=1, batch_size=8)
    step.step()
    assert step.requests == 1 and any(d['decision'] == 'research_error' for d in step.ledger)


OFFICIAL = {'ukathletics.com', 'gopsusports.com', 'ncaa'}


def test_tiered_policy_lets_one_official_final_publish_but_two_source_policy_waits():
    official = report(claim('https://ukathletics.com/news/2026/11/28/last-second-field-goal', 45, 11,
                            final_stated=True, game_date='2026-11-28'))
    tiered = ar.verify(GAME, official, PUBLISHERS, official=OFFICIAL)
    assert (tiered['decision'], tiered['tier']) == ('publish', 'official')
    assert ar.verify(GAME, official, PUBLISHERS, policy='two_source', official=OFFICIAL)['decision'] == 'insufficient'
    row = ar.observation(GAME, tiered, NOW)
    assert row['confirmation_tier'] == 'official'


def test_official_tier_requires_explicit_final_matching_date_and_no_vetted_conflict():
    base = dict(final_stated=True, game_date='2026-11-28')
    url = 'https://ukathletics.com/news/x'
    for bad in (dict(base, final_stated=False), dict(base, game_date='2026-11-21'), dict(base, game_date=None)):
        assert ar.verify(GAME, report(claim(url, 45, 11, **bad)), PUBLISHERS, official=OFFICIAL)['decision'] == 'insufficient'
    disputed = report(claim(url, 45, 11, **base), claim('https://www.espn.com/x', 38, 11))
    assert ar.verify(GAME, disputed, PUBLISHERS, official=OFFICIAL)['decision'] == 'conflict'
    farm = report(claim('https://thelibraryestate.com/x', 45, 11, **base))       # aggregators never qualify
    assert ar.verify(GAME, farm, PUBLISHERS, official=OFFICIAL)['decision'] == 'insufficient'
    news = report(claim('https://www.local10.com/x', 45, 11, **base))           # one news report is not enough
    assert ar.verify(GAME, news, PUBLISHERS, official=OFFICIAL)['decision'] == 'insufficient'


def test_intake_reverifies_the_official_tier():
    d = ar.verify(GAME, report(claim('https://rolltide.com/news/x', 45, 11, final_stated=True, game_date='2026-11-28')),
                  PUBLISHERS)                                                      # registry official list
    assert d['tier'] == 'official'
    row = ar.observation(GAME, d, NOW)
    assert ar.intake_authorized(row)
    forged = dict(row, evidence=[dict(e, official_final=False) for e in row['evidence']])
    assert not ar.intake_authorized(forged)
    assert not ar.intake_authorized(dict(row, conflicts=[{'families': ['espn']}]))


def test_adaptive_intervals_back_off_instead_of_searching_more_often():
    assert [ar.retry_after(n).seconds // 60 for n in (1, 2, 3, 4, 8)] == [6, 12, 20, 20, 20]
    sched = [dict(GAME, game_id=1, start_date='2026-11-28T17:00:00Z')]
    early = datetime(2026, 11, 28, 20, 25, tzinfo=timezone.utc)                   # kickoff + 3h25m: too early
    assert ar.due_games(sched, None, early) == []
    seen = {'1': {'last': (NOW - timedelta(minutes=10)).isoformat(), 'count': 2}}  # second miss: wait 12 minutes
    assert ar.due_games(sched, None, NOW, seen) == []
    seen['1']['last'] = (NOW - timedelta(minutes=13)).isoformat()
    assert [g['game_id'] for g in ar.due_games(sched, None, NOW, seen)] == [1]
    rows, ledger, attempts = ar.research_round(sched, None, lambda games, now: {}, NOW, attempts=seen)
    assert attempts['1']['count'] == 3
