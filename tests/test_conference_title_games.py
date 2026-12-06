"""Verified conference championship games and the official 2026 CFP selection rules (owner-authorized amendment,
research/v6/incumbent-amendments.json). Defect: the simulation staged its own title game between the two
conference-win leaders, giving Iowa a 31.6% Big Ten title and CFP chance although the Big Ten title game is UCLA vs
Indiana; automatic bids followed the 2024-25 rule (five highest-ranked champions) instead of the 2026 rule."""
import hashlib
import json
from datetime import date
from pathlib import Path

import pytest

from cfb_analytics import cfp_selections
from cfb_analytics.cfp import (CFP_SELECTION_RULES, SELECTION_DAYS, conference_title_games, load_title_registry,
                               simulate_cfp, verified_title_games)
from cfb_analytics.model import win_probability_from_rating_gap
from cfb_analytics.parity import load_baseline
from cfb_analytics.pipeline import build_season_report
from cfb_analytics.v6_scenarios import ScenarioRandom, scenario_input, simulate_scenario

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / 'research' / 'v6' / 'scenario-title-games-fixture.json'
HISTORY = ROOT / 'data' / 'pregame-2026-history.json'
HISTORY_SHA = hashlib.sha256(HISTORY.read_bytes()).hexdigest()
# Pre-championship inputs, frozen from main at daa1e9f1 (CFBD snapshot retrieved 2026-12-04T19:46Z, every
# regular-season game final, no title game played). These tests state facts about that point in the season (title
# games still to be played, no official selections); the production refresh rewrites data/ before running pytest, so
# reading data/ here made the gate fail as soon as real title-game results arrived. Live data is still checked by the
# reproduction tests below and elsewhere (explain_publish, v7_validation, contracts, integrity audit).
FROZEN = ROOT / 'tests' / 'fixtures' / 'pre-championship-2026'
SNAPSHOT = json.loads((FROZEN / 'cfbd-2026-games.json').read_text())
REPORT = json.loads((FROZEN / 'season-2026-report.json').read_text())
LIVE_SNAPSHOT = json.loads((ROOT / 'data/cfbd-2026-games.json').read_text())
LIVE_REPORT = json.loads((ROOT / 'data/season-2026-report.json').read_text())
REGISTRY = load_title_registry(2026)
RULES = CFP_SELECTION_RULES[2026]


def roster():
    return load_baseline(ROOT / 'tests' / 'fixtures')[0]


@pytest.fixture(scope='module')
def new_report():
    return build_season_report(SNAPSHOT, roster())


@pytest.fixture(scope='module')
def packet(new_report):
    return scenario_input(new_report, SNAPSHOT)


def sim(data, **kw):
    args = dict(simulations=4000, seed=2026, scale=data['scale'], home_edge=data['home_edge'], fcs_rating=data['fcs_rating'],
                title_games=data['title_games'], selection_rules=data.get('selection_rules'))
    args.update(kw)
    return {t['team']: t for t in simulate_cfp(data['teams'], data['games'], **args)['teams']}


def game_id(data, a, b):
    return str(next(g['game_id'] for g in data['games'] if {g['home'], g['away']} == {a, b}))


# ---- Championship identification ------------------------------------------------------------------------------

def test_selection_day_matches_the_official_selection_module():
    assert SELECTION_DAYS[2026] == cfp_selections.SELECTION_DAY
    assert REGISTRY['selection_day'] == SELECTION_DAYS[2026].isoformat()


def test_registry_names_every_fbs_conference_once_with_official_sources():
    conferences = {t['conference'] for t in REPORT['cfp']['teams']} - {'Independent'}
    names = [g['conference'] for g in REGISTRY['games']]
    assert sorted(names) == sorted(conferences) and len(names) == len(set(names)) == 10
    assert all(g['source'].startswith('https://') and g['evidence'] for g in REGISTRY['games'])
    # A game whose official page was located by search only must have a second, directly read source.
    for g in REGISTRY['games']:
        if 'located by search' in g['evidence']:
            c = g['corroboration']
            assert c['source'].startswith('https://') and c['read_at'] and set(c['confirms']) >= {
                'participants', 'home_or_neutral_site', 'kickoff_time'}, g['conference']
    for g in REGISTRY['games']:                                     # the corroborating text names both participants
        quote = g['corroboration']['quote']
        assert all(team.replace(' (FL)', '') in quote for team in (g['home'], g['away'])), g['conference']
        assert (' vs. ' in quote) == g['neutral_site'], g['conference']           # "at" = host, "vs." = neutral
    assert set(RULES['power_conferences']) | set(RULES['group_conferences']) == conferences
    assert set(RULES['power_conferences']) == set(cfp_selections.POWER_CONFERENCES)
    assert set(RULES['group_conferences']) == set(cfp_selections.GROUP_CONFERENCES)


def test_registry_matches_the_schedule_exactly_and_reports_no_issues(new_report, packet):
    verification = new_report['cfp']['title_game_verification']
    assert verification['issues'] == [] and len(verification['verified']) == 10
    titles = packet['title_games']
    assert {(t['away'], t['home']) for t in titles.values()} == {(g['away'], g['home']) for g in REGISTRY['games']}
    assert 'Army' not in {t['home'] for t in titles.values()} | {t['away'] for t in titles.values()}     # Dec 12
    neutral = {(g['home'], g['away']): g['neutral_site'] for g in REPORT['schedule']}
    for g in REGISTRY['games']:                                    # neutral sites agree with the official site
        assert neutral[(g['home'], g['away'])] is g['neutral_site'], g['conference']


CONF = {'A': 'X', 'B': 'X', 'C': 'X', 'D': 'Y', 'E': 'Y', 'F': 'Y'}
DAY = date(2026, 12, 6)


def game(i, home, away, day='2026-12-05', **kw):
    return {'game_id': i, 'home': home, 'away': away, 'start_date': day + 'T20:00:00Z', 'completed': False,
            'neutral_site': True, **kw}


def registry(*rows):
    return {'games': [{'conference': c, 'home': h, 'away': a, 'neutral_site': True, 'site': 'neutral',
                       'kickoff_utc': '2026-12-05T20:00:00Z'} for c, h, a in rows]}


def test_ordinary_conference_games_are_never_classified_as_championships():
    games = [game(1, 'A', 'B'), game(2, 'D', 'E'), game(3, 'A', 'C', day='2026-11-28')]
    found, issues = verified_title_games(games, CONF, registry(('X', 'A', 'B')), DAY)
    assert found == {'X': {'game_id': 1, 'home': 'A', 'away': 'B', 'winner': None}}
    # The unregistered same-conference game in the window is reported and treated as an ordinary game.
    assert any(i.startswith('Y: same-conference game') and 'not a verified championship game' in i for i in issues)
    assert conference_title_games(games, CONF, DAY)['Y']['game_id'] == 2       # the date window alone would have used it


def test_completed_championship_result_decides_the_champion_and_bad_scores_are_reported():
    found, _ = verified_title_games([game(1, 'A', 'B', completed=True, home_score=20, away_score=27)], CONF,
                                    registry(('X', 'A', 'B')), DAY)
    assert found['X']['winner'] == 'B'
    found, issues = verified_title_games([game(1, 'A', 'B', completed=True, home_score=20, away_score=20)], CONF,
                                         registry(('X', 'A', 'B')), DAY)
    assert found == {} and 'no decisive score' in issues[0]


def test_missing_or_ambiguous_information_is_explicit_and_no_game_is_invented():
    # Known participants missing from the schedule: the verified game itself is simulated, never an inferred one.
    found, issues = verified_title_games([], CONF, registry(('X', 'A', 'B')), DAY)
    assert (found['X']['home'], found['X']['away']) == ('A', 'B') and found['X']['unscheduled']['neutral_site'] is True
    assert 'not in the schedule snapshot' in issues[0]
    # A registry pair that are not both members, or two matching games, is reported and not used.
    found, issues = verified_title_games([game(1, 'A', 'D')], CONF, registry(('X', 'A', 'D')), DAY)
    assert found == {} and 'not both X members' in issues[0]
    found, issues = verified_title_games([game(1, 'A', 'B'), game(2, 'B', 'A')], CONF, registry(('X', 'A', 'B')), DAY)
    assert found == {} and '2 scheduled games match' in issues[0]
    # Missing on its date while the pair still meets on another date: reported, never duplicated.
    found, issues = verified_title_games([game(1, 'A', 'B', day='2026-11-21')], CONF, registry(('X', 'A', 'B')), DAY)
    assert found == {} and 'still meet on another date' in issues[0]
    # A neutral-site disagreement is reported.
    _, issues = verified_title_games([game(1, 'A', 'B', neutral_site=False)], CONF, registry(('X', 'A', 'B')), DAY)
    assert 'neutral-site flag disagrees' in issues[0]


def test_a_verified_game_missing_from_the_snapshot_is_simulated_from_the_registry():
    snap = json.loads(json.dumps(SNAPSHOT))
    snap['games'] = [g for g in snap['games'] if {g['home'], g['away']} != {'Liberty', 'Jacksonville State'}]
    report = build_season_report(snap, roster())
    issues = report['cfp']['title_game_verification']['issues']
    assert len(issues) == 1 and issues[0].startswith('Conference USA:') and 'simulated from the verified registry' in issues[0]
    out = {t['team']: t for t in report['cfp']['teams']}
    members = [t for t in out.values() if t['conference'] == 'Conference USA']
    assert out['Liberty']['conference_title'] + out['Jacksonville State']['conference_title'] == pytest.approx(1, abs=2e-4)
    assert all(t['conference_title'] == 0 for t in members if t['team'] not in ('Liberty', 'Jacksonville State'))
    data = scenario_input(report, snap)                             # the browser packet carries the same game
    assert any(str(g['game_id']) == 'verified:Conference USA' for g in data['games'])


# ---- Simulation behaviour -----------------------------------------------------------------------------------

def test_each_title_game_is_simulated_once_and_only_participants_can_win(packet):
    out = sim(packet)
    for conf, tg in packet['title_games'].items():
        members = [n for n, t in packet['teams'].items() if t['conference'] == conf]
        assert all(out[n]['conference_title'] == 0 for n in members if n not in (tg['home'], tg['away'])), conf
        assert out[tg['home']]['conference_title'] + out[tg['away']]['conference_title'] == pytest.approx(1, abs=2e-4)
        g = next(g for g in packet['games'] if {g['home'], g['away']} == {tg['home'], tg['away']})
        gap = packet['teams'][g['home']]['rating'] - packet['teams'][g['away']]['rating'] + (0 if g['neutral_site'] else packet['home_edge'])
        p_home = win_probability_from_rating_gap(gap, packet['scale'])
        expected = p_home if g['home'] == tg['home'] else 1 - p_home
        assert out[tg['home']]['conference_title'] == pytest.approx(expected, abs=0.03)       # neutral site or host
    assert out['Iowa']['conference_title'] == 0 and out['Iowa']['cfp_field'] == 0
    assert out['Texas State']['conference_title'] == 0
    assert abs(sum(t['cfp_field'] for t in out.values()) - 12) < 0.003


def test_championship_games_do_not_alter_regular_season_conference_standings(new_report, packet):
    titles = {tg['game_id'] for tg in packet['title_games'].values()}
    snap = json.loads(json.dumps(SNAPSHOT))
    for g in snap['games']:                                        # every championship game final, home team wins
        if g['game_id'] in titles:
            g.update(completed=True, home_score=31, away_score=24)
    after = build_season_report(snap, roster())
    record = lambda r: {t['team']: (t['conference_wins'], t['conference_losses'])
                        for rows in r['conference_standings'].values() for t in rows}
    assert record(after) == record(new_report)
    out = {t['team']: t for t in after['cfp']['teams']}
    for tg in packet['title_games'].values():
        assert out[tg['home']]['conference_title'] == 1 and out[tg['away']]['conference_title'] == 0
    assert after['cfp']['title_game_verification']['issues'] == []
    bracket = {m['conference']: m for m in after['projected_bracket']['conference_championships']}
    assert all(bracket[c]['final'] and bracket[c]['projected_champion'] == packet['title_games'][c]['home'] for c in packet['title_games'])
    # Amendment A2 after the title games: the played championship counts in actual wins, so nothing remains projected.
    rankings = {t['team']: t for t in after['rankings']}
    for tg in packet['title_games'].values():
        for team in (tg['home'], tg['away']):
            assert rankings[team]['projected_wins'] == rankings[team]['wins'], team


def test_conference_championship_upset_changes_the_champion_and_its_bid(packet):
    out = sim(packet, simulations=2000, winner_overrides={game_id(packet, 'UCLA', 'Indiana'): 'UCLA'},
              random_source=ScenarioRandom(2026))
    assert out['UCLA']['conference_title'] == 1 and out['Indiana']['conference_title'] == 0
    assert out['UCLA']['automatic_bid'] == 1                       # Big Ten champion: automatic bid
    assert out['Indiana']['at_large_bid'] > 0.9                    # Indiana remains in as an at-large team


def test_automatic_and_at_large_qualification_follow_the_2026_rules(packet):
    out = sim(packet)
    for conf in RULES['power_conferences']:                         # every power champion is in the field
        members = [n for n, t in packet['teams'].items() if t['conference'] == conf]
        assert sum(out[n]['automatic_bid'] for n in members) == pytest.approx(1, abs=2e-4)
        assert all(out[n]['automatic_bid'] <= out[n]['conference_title'] + 1e-9 for n in members)
    group = [n for n, t in packet['teams'].items() if t['conference'] in RULES['group_conferences']]
    assert sum(out[n]['automatic_bid'] for n in group) == pytest.approx(1, abs=2e-4)   # exactly one group bid
    for t in out.values():
        assert t['cfp_field'] == pytest.approx(t['automatic_bid'] + t['at_large_bid'], abs=2e-4)
    # The group bid need not be a champion: the top group team losing its title game can still hold it.
    upset = sim(packet, simulations=2000, random_source=ScenarioRandom(2026),
                winner_overrides={game_id(packet, 'Liberty', 'Jacksonville State'): 'Jacksonville State'})
    assert upset['Liberty']['conference_title'] == 0 and upset['Liberty']['automatic_bid'] > 0


def test_independents_have_no_title_and_notre_dame_follows_the_top_12_rule(packet):
    out = sim(packet)
    independents = [n for n, t in packet['teams'].items() if t['conference'] == 'Independent']
    assert 'Notre Dame' in independents and all(out[n]['conference_title'] == 0 for n in independents)
    assert all(out[n]['automatic_bid'] == 0 for n in independents if n != 'Notre Dame')   # e.g. UConn: at-large only
    # Rule check on a small league: Notre Dame ranked inside the top 12 is in; far outside it is not.
    teams = {f'T{i:02d}': {'conference': 'SEC', 'rating': 40.0 - i, 'wins': 10, 'conference_wins': 0} for i in range(13)}
    teams['Notre Dame'] = {'conference': 'Independent', 'rating': 33.5, 'wins': 10, 'conference_wins': 0}
    teams['G'] = {'conference': 'MAC', 'rating': -10.0, 'wins': 10, 'conference_wins': 0}
    one = {t['team']: t for t in simulate_cfp(teams, [], simulations=1, selection_rules=RULES)['teams']}
    assert one['Notre Dame']['automatic_bid'] == 1 and one['G']['automatic_bid'] == 1
    teams['Notre Dame']['rating'] = -5.0
    two = {t['team']: t for t in simulate_cfp(teams, [], simulations=1, selection_rules=RULES)['teams']}
    assert two['Notre Dame']['cfp_field'] == 0


def test_invalid_title_games_are_rejected(packet):
    bad = {**packet['title_games'], 'SEC': {**packet['title_games']['SEC'], 'winner': 'Alabama'}}
    with pytest.raises(ValueError):
        simulate_cfp(packet['teams'], packet['games'], simulations=10, title_games=bad)
    games = [g for g in packet['games'] if {g['home'], g['away']} != {'Texas', 'Georgia'}]
    with pytest.raises(ValueError, match='missing'):
        simulate_cfp(packet['teams'], games, simulations=10, title_games=packet['title_games'])


def test_zero_probability_is_never_described_as_elimination(new_report):
    assert 'not mathematical elimination' in new_report['cfp']['title_game_verification']['note']
    for path in (ROOT / 'web' / 'src').glob('*.tsx'):
        assert 'eliminated' not in path.read_text().lower(), path.name


# ---- Regression: unrelated outputs, default path, archives, official selections ------------------------------

def test_only_cfp_bracket_and_standings_odds_change(new_report, monkeypatch):
    """Against the same pipeline without the verified registry (the pre-amendment path): ratings, rankings, game
    predictions, schedule and standings records are byte-identical; only the CFP simulation outputs differ."""
    from cfb_analytics import pipeline
    monkeypatch.setattr(pipeline, 'load_title_registry', lambda season: None)
    before = pipeline.build_season_report(SNAPSHOT, roster())
    assert 'title_game_verification' not in before['cfp']
    assert sorted(k for k in before if before[k] != new_report[k]) == ['cfp', 'conference_standings', 'projected_bracket', 'rankings']
    for key in ('predictions', 'schedule', 'model_metadata', 'conference_strength'):
        assert new_report[key] == before[key], key
    # Amendment A2: only title-game participants' projected regular-season conference wins differ in the rankings.
    drop = lambda rows: [{k: v for k, v in t.items() if k != 'projected_conference_wins'} for t in rows]
    assert drop(new_report['rankings']) == drop(before['rankings'])
    changed = {t['team'] for t, u in zip(new_report['rankings'], before['rankings'])
               if t['projected_conference_wins'] != u['projected_conference_wins']}
    participants = {t for g in REGISTRY['games'] for t in (g['home'], g['away'])}
    assert changed and changed <= participants
    strip = lambda r: {c: [{k: v for k, v in t.items() if k not in ('conference_title_odds', 'cfp_odds', 'projected_conference_wins')} for t in rows]
                       for c, rows in r['conference_standings'].items()}
    assert strip(new_report) == strip(before)
    assert before['cfp'] == scenario_free_cfp(before)


def scenario_free_cfp(report):
    """The pre-amendment report's CFP section is exactly the incumbent default simulation of its own inputs."""
    data = scenario_input(report, SNAPSHOT)
    return simulate_cfp(data['teams'], [{'home': g['home'], 'away': g['away'], 'neutral_site': g['neutral_site']} for g in data['games']],
                        scale=data['scale'], home_edge=data['home_edge'], fcs_rating=data['fcs_rating'])


def test_packets_follow_the_rules_of_the_report_they_are_paired_with():
    """A report built before the amendment pairs with a packet using the incumbent rules; one built after it pairs with
    verified title games and the 2026 rules. Either way the packet reproduces the committed report's CFP odds exactly."""
    data = scenario_input(LIVE_REPORT, LIVE_SNAPSHOT)                 # the committed (live) pair, at any point in the season
    amended = 'title_game_verification' in LIVE_REPORT['cfp']
    assert bool(data['title_games']) == amended and ('selection_rules' in data) == amended
    out = simulate_cfp(data['teams'], data['games'], scale=data['scale'], home_edge=data['home_edge'], fcs_rating=data['fcs_rating'],
                       title_games=data['title_games'] or None, selection_rules=data.get('selection_rules'),
                       official_field=data.get('official_field'))      # from Selection Sunday: the official bracket
    assert ('official_field' in data) == (LIVE_REPORT['cfp'].get('field_source') == 'official_cfp_selections')
    assert out['teams'] == LIVE_REPORT['cfp']['teams']
    assert {k: v for k, v in LIVE_REPORT['cfp'].items() if k != 'title_game_verification'} == out


def test_archived_pregame_forecasts_are_untouched(new_report, packet):
    assert hashlib.sha256(HISTORY.read_bytes()).hexdigest() == HISTORY_SHA     # building the report never writes it


def test_official_selections_still_replace_the_projection(new_report, tmp_path):
    seeds = [{'seed': i + 1, 'team': s['team'], 'cfp_rank': i + 1, 'bye': i < 4} for i, s in enumerate(new_report['projected_bracket']['seeds'])]
    path = tmp_path / 'cfp-selections-2026.json'
    path.write_text(json.dumps({'status': 'official', 'seeds': seeds}))
    applied = cfp_selections.apply(new_report, path)
    assert applied['official_cfp_selections']['seeds'] == seeds
    assert 'projected_bracket' not in applied and applied['archived_projected_bracket'] == new_report['projected_bracket']
    assert applied['cfp'] == new_report['cfp']


def test_official_bracket_odds_replay_the_report_on_the_announced_field(new_report):
    projected = [s['team'] for s in new_report['projected_bracket']['seeds']]
    outside = next(t['team'] for t in sorted(new_report['cfp']['teams'], key=lambda t: -t['cfp_field']) if t['team'] not in projected)
    field = projected[:11] + [outside]                       # a field the model did not pick: the committee decides
    seeds = [{'seed': i + 1, 'team': n, 'bid': 'automatic' if i < 4 else 'at_large', 'bye': i < 4} for i, n in enumerate(field)]
    assert cfp_selections.official_bracket_odds(new_report, SNAPSHOT) is new_report            # nothing announced yet
    applied = dict(new_report, official_cfp_selections={'status': 'official', 'seeds': seeds})
    out = cfp_selections.official_bracket_odds(applied, SNAPSHOT)
    cfp, teams = out['cfp'], {t['team']: t for t in out['cfp']['teams']}
    assert cfp['field_source'] == 'official_cfp_selections' and cfp['methodology'].startswith('Official CFP field and seeds')
    assert (cfp['simulations'], cfp['seed']) == (new_report['cfp']['simulations'], new_report['cfp']['seed'])
    assert cfp['title_game_verification'] == new_report['cfp']['title_game_verification']
    for s in seeds:
        t = teams[s['team']]
        assert (t['cfp_field'], t['first_round_bye'], t['most_likely_seed']) == (1.0, 1.0 if s['bye'] else 0.0, s['seed'])
    assert teams[projected[11]]['cfp_field'] == teams[projected[11]]['national_title'] == 0
    assert teams[outside]['national_title'] > 0 and abs(sum(t['national_title'] for t in cfp['teams']) - 1) < 1e-3
    # Everything outside the CFP block is the frozen incumbent's output, untouched.
    assert {k: v for k, v in out.items() if k != 'cfp'} == {k: v for k, v in applied.items() if k != 'cfp'}
    # The paired scenario packet carries the field and the browser replays the published odds exactly.
    data = scenario_input(out, SNAPSHOT)
    assert data['official_field']['seeds'] == field and 'official_field' not in scenario_input(applied, SNAPSHOT)
    unknown = dict(applied, official_cfp_selections={'status': 'official', 'seeds': seeds[:11] + [dict(seeds[11], team='Not A Team')]})
    assert cfp_selections.official_bracket_odds(unknown, SNAPSHOT) is unknown                 # fail closed, never invented


def test_browser_parity_fixture_matches_python():
    fixture = json.loads(FIXTURE.read_text())
    titles = fixture['input']['title_games']                         # a corrected-pipeline packet (frozen Dec 3 snapshot)
    assert {(t['away'], t['home']) for t in titles.values()} == {(g['away'], g['home']) for g in REGISTRY['games']}
    def run(data, overrides):
        out = simulate_cfp(data['teams'], data['games'], simulations=data['draws'], seed=data['seed'], scale=data['scale'],
                           home_edge=data['home_edge'], fcs_rating=data['fcs_rating'], winner_overrides=overrides,
                           random_source=ScenarioRandom(data['seed']), title_games=data['title_games'],
                           selection_rules=data.get('selection_rules'))
        return [{k: t[k] for k in ('team', 'conference_title', 'cfp_field', 'national_title')}
                for t in sorted(out['teams'], key=lambda t: t['team'])]
    assert fixture['input']['selection_rules'] == RULES and len(fixture['cases']) == 3
    for case in fixture['cases']:
        assert run(fixture['input'], case['overrides']) == case['teams'], case['name']
    done = fixture['completed_title_game']
    assert run(done['input'], {}) == done['teams']


def test_official_field_parity_fixture_matches_python_and_holds_the_announced_field():
    fixture = json.loads((ROOT / 'research' / 'v6' / 'scenario-official-field-fixture.json').read_text())
    data = dict(json.loads((ROOT / fixture['input_fixture']).read_text())['input'], official_field=fixture['official_field'])
    seeds = fixture['official_field']['seeds']
    assert len(seeds) == len(set(seeds)) == 12 and len(fixture['cases']) == 2
    for case in fixture['cases']:
        out = simulate_scenario(data, case['overrides'], now='2026-12-03T06:00:00Z')
        assert sorted(({k: t[k] for k in ('team', 'conference_title', 'cfp_field', 'national_title')} for t in out['teams']),
                      key=lambda t: t['team']) == case['teams'], case['name']
        assert {t['team'] for t in case['teams'] if t['cfp_field']} == set(seeds)
        assert all(t['cfp_field'] in (0, 1) and (t['national_title'] == 0 or t['team'] in seeds) for t in case['teams'])
    # A title-game upset changes the champion, never the announced field.
    first, upset = ({t['team']: t for t in c['teams']} for c in fixture['cases'])
    assert upset['UCLA']['conference_title'] == 1 and upset['UCLA']['cfp_field'] == 0 and upset['Indiana']['cfp_field'] == 1
    assert all(first[n]['cfp_field'] == upset[n]['cfp_field'] for n in first)


def test_frozen_demo_and_non_live_sources_keep_the_incumbent_rules():
    snap = {**SNAPSHOT, 'source': 'FROZEN 2026 WEEK 7 DEMO - NOT LIVE'}
    report = build_season_report(snap, roster())
    assert 'title_game_verification' not in report['cfp'] and 'automatic_bid' not in report['cfp']['teams'][0]


def test_projected_conference_wins_exclude_championship_games(new_report):
    """Amendment A2: with every regular-season game played, a title-game team's projected conference wins equal its
    actual conference wins; the championship game still counts toward projected total wins."""
    standings = {t['team']: t for rows in new_report['conference_standings'].values() for t in rows}
    rankings = {t['team']: t for t in new_report['rankings']}
    for g in REGISTRY['games']:
        for team in (g['home'], g['away']):
            assert rankings[team]['projected_conference_wins'] == standings[team]['conference_wins'], team
            assert rankings[team]['projected_wins'] > rankings[team]['wins']          # the title game is still a game


def test_first_round_is_played_at_the_higher_seed_only_under_the_2026_rules():
    """Amendment A2: with no games left, home_edge only reaches the CFP bracket. Under the 2026 rules seeds 5-8 host
    the first round (the edge lifts their odds); without the rules every round stays neutral (incumbent)."""
    teams = {f'P{i:02d}': {'conference': 'SEC', 'rating': 30.0 - i, 'wins': 10, 'conference_wins': 0} for i in range(14)}
    teams['G'] = {'conference': 'MAC', 'rating': 5.0, 'wins': 10, 'conference_wins': 0}
    run = lambda edge, rules: {t['team']: t for t in simulate_cfp(teams, [], simulations=4000, home_edge=edge,
                                                                  selection_rules=rules)['teams']}
    with_edge, neutral = run(3.0, RULES), run(0.0, RULES)
    hosts = [n for n, t in with_edge.items() if t['cfp_field'] == 1 and t['first_round_bye'] == 0][:4]
    assert sum(with_edge[n]['quarterfinal'] for n in hosts) > sum(neutral[n]['quarterfinal'] for n in hosts)
    assert run(3.0, None) == run(0.0, None)                         # incumbent rules: neutral first round


def full_sim(data, **kw):
    args = dict(simulations=2000, seed=2026, scale=data['scale'], home_edge=data['home_edge'], fcs_rating=data['fcs_rating'],
                title_games=data['title_games'], selection_rules=data.get('selection_rules'))
    args.update(kw)
    return simulate_cfp(data['teams'], data['games'], **args)


def test_group_bid_reading_is_disclosed_and_its_sensitivity_published_without_changing_the_simulation(packet):
    out = full_sim(packet, random_source=ScenarioRandom(2026))
    sens = out['selection_rule_sensitivity']
    assert sens['assumption'] == 'highest_ranked_group_team' and sens['alternative'] == 'highest_ranked_group_champion'
    assert sens['source']['season'] == '2026-27' and sens['source']['url'].startswith('https://www.ncaa.com/')
    assert 'could not be verified' in out['methodology'] and 'percentage points' in out['methodology']
    by = {t['team']: t for t in out['teams']}
    for row in sens['teams']:                                       # published odds are the primary reading's
        assert row['cfp_field'] == by[row['team']]['cfp_field']
    assert sens['max_cfp_field_difference'] == pytest.approx(max((abs(r['cfp_field'] - r['cfp_field_alternative_reading'])
                                                    for r in sens['teams']), default=0.0), abs=1e-9)
    # The readings differ exactly when the top group team loses its title game: with Liberty beaten, the champion
    # reading gives the bid to a group champion instead, and the published (team-reading) odds are unaffected.
    upset = full_sim(packet, random_source=ScenarioRandom(2026),
                     winner_overrides={game_id(packet, 'Liberty', 'Jacksonville State'): 'Jacksonville State'})
    rows = {r['team']: r for r in upset['selection_rule_sensitivity']['teams']}
    liberty = {t['team']: t for t in upset['teams']}['Liberty']
    assert liberty['automatic_bid'] > 0 and rows['Liberty']['cfp_field_alternative_reading'] < liberty['cfp_field']
    assert sum(r['cfp_field_alternative_reading'] - r['cfp_field'] for r in rows.values()) == pytest.approx(0, abs=1e-3)
