"""2027-28 24-team College Football Playoff (official format announced Nov. 9, 2026).

The 12-team seasons keep the incumbent bracket; these tests pin the 24-team field, byes, campus rounds and pairings.
"""
import pytest

from cfb_analytics.cfp import CFP_FORMAT_UNCONFIRMED, CFP_SELECTION_RULES, bracket_rules, simulate_cfp

CONFERENCES = ['ACC', 'Big 12', 'Big Ten', 'SEC', 'American', 'Conference USA', 'MAC', 'Mountain West', 'Pac-12',
               'Sun Belt']
RULES = CFP_SELECTION_RULES[2027]


def league():
    teams = {}
    for c, conf in enumerate(CONFERENCES):
        for i in range(6):
            teams[f'{conf} {i}'] = {'conference': conf, 'rating': 20.0 - 3 * i - c * 0.5, 'wins': 11 - i,
                                    'conference_wins': 7 - i}
    teams['Notre Dame'] = {'conference': 'Independent', 'rating': 25.0, 'wins': 11, 'conference_wins': 0}
    return teams


class Always:
    """A random source that always draws the same number."""
    def __init__(self, value):
        self.value = value

    def random(self):
        return self.value


def official(teams):
    seeds = sorted(teams, key=lambda n: (-teams[n]['rating'], n))[:24]
    return seeds, {'seeds': seeds, 'automatic': []}


def shares(result, key):
    return {t['team'] for t in result['teams'] if t[key] == 1.0}


def test_rules_for_2027_follow_the_announcement():
    assert bracket_rules(RULES) == (24, 8, 2)
    assert bracket_rules(CFP_SELECTION_RULES[2026]) == (12, 4, 1)
    assert bracket_rules(None) == (12, 4, 0)
    assert RULES['ranked_independent'] is None          # no independent provision is stated for 2027
    assert len(CFP_FORMAT_UNCONFIRMED[2027]) >= 4        # open points are listed, not silently assumed


def test_field_byes_and_rounds_add_up():
    result = simulate_cfp(league(), [], simulations=400, seed=3, selection_rules=RULES)
    total = lambda key: round(sum(t[key] for t in result['teams']), 6)
    assert total('cfp_field') == 24 and total('automatic_bid') == 5 and total('at_large_bid') == 19
    assert total('first_round_bye') == 8 and total('second_round') == 16 and total('quarterfinal') == 8
    assert total('semifinal') == 4 and total('final') == 2 and total('national_title') == 1
    assert '24 teams' in result['methodology'] and 'Not yet published' in result['methodology']


def test_power_champions_and_best_group_team_receive_automatic_bids():
    teams = league()
    result = simulate_cfp(teams, [], simulations=200, seed=1, selection_rules=RULES)
    by_conference = {}
    for t in result['teams']:
        by_conference[t['conference']] = by_conference.get(t['conference'], 0) + t['automatic_bid']
    for conf in RULES['power_conferences']:
        assert by_conference[conf] == pytest.approx(1.0)          # exactly one champion per power conference
    assert sum(by_conference[c] for c in RULES['group_conferences']) == pytest.approx(1.0)
    assert by_conference['Independent'] == 0                       # Notre Dame is at-large only under the 2027 format


def test_higher_seed_wins_every_round_when_favoured():
    # A draw of 0.5 lets the stronger team win every game whichever is named first; seeds follow rating here.
    teams = league()
    seeds, field = official(teams)
    result = simulate_cfp(teams, [], simulations=1, selection_rules=RULES, official_field=field,
                          random_source=Always(0.5))
    assert shares(result, 'first_round_bye') == set(seeds[:8])
    assert shares(result, 'second_round') == set(seeds[:16])    # byes plus first-round hosts 9-16
    assert shares(result, 'quarterfinal') == set(seeds[:8])
    assert shares(result, 'semifinal') == set(seeds[:4])
    assert shares(result, 'final') == set(seeds[:2])
    assert shares(result, 'national_title') == {seeds[0]}


def test_bracket_pairings_follow_seed_lines():
    # A draw of 0.999 makes the second-named team win (unless it is a near-certain underdog), exposing the pairings:
    # first round 9-24 ... 16-17 -> 24..17 advance; second round seed 8 vs 9/24 ... seed 1 vs 16/17 -> 24..17 advance;
    # quarterfinals pair seed lines 1-8, 2-7, 3-6, 4-5 -> 17-24 -> 17, 18-23 -> 18, 19-22 -> 19, 20-21 -> 20;
    # semifinals 1/8 line vs 4/5 line and 2/7 vs 3/6 -> 20 and 19; title 20 vs 19 -> 19.
    teams = {name: {**team, 'rating': 0.0} for name, team in league().items()}
    seeds, field = official(league())
    result = simulate_cfp(teams, [], simulations=1, selection_rules=RULES, official_field=field,
                          random_source=Always(0.999), home_edge=0.0)
    seed = {n: i + 1 for i, n in enumerate(seeds)}
    assert {seed[n] for n in shares(result, 'quarterfinal')} == set(range(17, 25))
    assert {seed[n] for n in shares(result, 'semifinal')} == {17, 18, 19, 20}
    assert {seed[n] for n in shares(result, 'final')} == {19, 20}
    assert {seed[n] for n in shares(result, 'national_title')} == {19}


def test_official_field_must_have_24_teams_in_2027():
    teams = league()
    seeds, _ = official(teams)
    with pytest.raises(ValueError, match='24 distinct'):
        simulate_cfp(teams, [], simulations=1, selection_rules=RULES, official_field={'seeds': seeds[:12]})


def test_twelve_team_output_has_no_second_round():
    result = simulate_cfp(league(), [], simulations=50, seed=2, selection_rules=CFP_SELECTION_RULES[2026])
    assert 'second_round' not in result['teams'][0]


def test_python_matches_the_shared_24_team_browser_fixture():
    # web/tests/cfp-24-scenarios.mjs holds the browser engine to this same fixture.
    import json
    from pathlib import Path
    from cfb_analytics.v6_scenarios import simulate_scenario
    fixture = json.loads((Path(__file__).resolve().parents[1] / 'web/tests/fixtures/scenario-24-team-fixture.json').read_text())
    assert fixture['input']['selection_rules'] == RULES
    for case in fixture['cases']:
        result = simulate_scenario(fixture['input'], case['overrides'], now=fixture['now'])
        teams = [{k: t[k] for k in ('team', 'conference_title', 'cfp_field', 'national_title')}
                 for t in sorted(result['teams'], key=lambda t: t['team'])]
        assert teams == case['teams']
