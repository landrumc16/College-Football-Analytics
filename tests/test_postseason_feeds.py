"""Postseason assignments from official school and conference calendars (postseason_feeds, merge_announced)."""
from datetime import date

from cfb_analytics import postseason, postseason_feeds as pf

TEAMS = ['Texas Tech', 'Utah', 'Georgia', 'Texas', 'Liberty', 'Jacksonville State', 'Miami (FL)', 'Miami (OH)',
         'Wake Forest', 'Army', 'Navy', 'Indiana', 'UCLA']
FEEDS = {t: {'site': f'https://{t.lower().replace(" ", "")}.example', 'ics': '/cal.ics'} for t in TEAMS if t != 'UCLA'}
FEEDS['Jacksonville State']['aliases'] = ['Jax State']
CONF = {'Big 12': {'site': 'https://big12.example', 'ics': '/cal.ics'}, 'Pac-12': {'site': 'https://pac12.example', 'ics': '/cal.ics'}}
TEAMS += ['Boise State', 'San Diego State']
FEEDS['Boise State'] = {'site': 'https://boisestate.example', 'ics': '/cal.ics'}


def ics(*events):
    body = ''.join(f'BEGIN:VEVENT\r\nDTSTART:{start}\r\nSUMMARY:{summary}\r\nLOCATION:{location}\r\nEND:VEVENT\r\n'
                   for start, summary, location in events)
    return 'BEGIN:VCALENDAR\r\n' + body + 'END:VCALENDAR\r\n'


# Spellings exactly as the official calendars listed the 2026 championship games on December 1.
PAGES = {
    'https://texastech.example/cal.ics': ics(('20261205T010000Z', 'Texas Tech University Football vs Utah - Edward Jones Big 12 Championship', 'Arlington\\, Texas, AT&T Stadium'),
                                             ('20261121T170000Z', 'Texas Tech University Football at Kansas', 'Lawrence')),
    'https://utah.example/cal.ics': ics(('20261205T010000Z', 'Utah, University of Football vs Texas Tech', 'Arlington\\, Texas / AT&T Stadium')),
    'https://georgia.example/cal.ics': ics(('20261205T210000Z', 'University of Georgia Football vs Texas', 'Atlanta\\, Ga., Mercedes Benz Stadium')),
    'https://texas.example/cal.ics': ics(('20261205T210000Z', 'University of Texas Football vs Georgia', 'Atlanta\\, Ga., Mercedes-Benz Stadium')),
    'https://liberty.example/cal.ics': ics(('20261204T230000Z', 'Liberty University Football vs Jacksonville State', 'Lynchburg\\, Va., Williams Stadium')),
    'https://jacksonvillestate.example/cal.ics': ics(('20261204T230000Z', 'Jax State Football at Liberty', 'Lynchburg\\, Va.')),
    'https://wakeforest.example/cal.ics': ics(('20261205T170000Z', 'Wake Forest Football vs Miami', 'Charlotte\\, N.C.')),
    'https://indiana.example/cal.ics': ics(('20261206T010000Z', 'Indiana University Football vs UCLA', 'Indianapolis\\, Ind.')),
    'https://army.example/cal.ics': ics(('20261212T200000Z', 'Army Football vs Navy', 'East Rutherford\\, N.J., MetLife Stadium')),
    'https://navy.example/cal.ics': ics(('20261212T200000Z', 'Naval Academy Football vs Army', 'East Rutherford\\, N.J.')),
    'https://miami(fl).example/cal.ics': ics(),
    'https://miami(oh).example/cal.ics': ics(),
    'https://boisestate.example/cal.ics': ics(('20261205T010000Z', 'Boise State University  Football vs San Diego State', 'Boise\\, Idaho, Albertsons Stadium')),
    'https://pac12.example/cal.ics': ics(('20261205T010000Z', 'Football Boise State vs  San Diego State', ''), ('20261205T010000Z', 'Football San Diego State at  Boise State', '')),
    'https://big12.example/cal.ics': ics(('20261205T010000Z', 'Football Texas Tech vs  Utah', ''), ('20261205T010000Z', 'Football Utah vs  Texas Tech', '')),
}


def collect(start=date(2026, 12, 4), end=date(2026, 12, 13)):
    return pf.collect(TEAMS, feeds=FEEDS, conferences=CONF, fetch=PAGES.__getitem__, start=start, end=end)


def by_pair(games):
    return {frozenset((g['home'], g['away'])): g for g in games}


def test_two_official_publishers_verify_and_one_stays_pending():
    games, _, errors = collect()
    found = by_pair(games)
    assert errors == []
    ttu = found[frozenset(('Texas Tech', 'Utah'))]
    assert ttu['status'] == 'verified' and len({x['publisher'] for x in ttu['sources']}) == 3   # both schools and the Big 12
    assert {x['entry'] for x in ttu['sources']} == {'Texas Tech', 'Utah'}       # two independent entries (the Big 12 copies both)
    assert ttu['label'] == 'Edward Jones Big 12 Championship' and ttu['neutral_site']
    assert ttu['start_date'] == '2026-12-05T01:00:00Z' and ttu['venue'].startswith('Arlington, Texas')
    assert found[frozenset(('Georgia', 'Texas'))]['status'] == 'verified'
    jsu = found[frozenset(('Liberty', 'Jacksonville State'))]       # "Jax State ... at Liberty": a real home game
    assert jsu['status'] == 'verified' and jsu['home'] == 'Liberty' and not jsu['neutral_site']
    boise = found[frozenset(('Boise State', 'San Diego State'))]    # the conference's second listing names the visitor
    assert boise['status'] == 'verified' and boise['home'] == 'Boise State' and not boise['neutral_site']
    assert found[frozenset(('Indiana', 'UCLA'))]['status'] == 'pending'   # one publisher only: never published
    wake = found[frozenset(('Wake Forest', 'Miami (FL)'))]            # "Miami" is Miami (FL), never Miami (OH)
    assert wake['status'] == 'pending'
    assert frozenset(('Texas Tech', 'Kansas')) not in found          # outside the window / not FBS-known


def test_unreadable_calendar_is_reported_not_fatal():
    pages = dict(PAGES); del pages['https://utah.example/cal.ics']
    games, _, errors = pf.collect(TEAMS, feeds=FEEDS, conferences=CONF, fetch=pages.__getitem__,
                                  start=date(2026, 12, 4), end=date(2026, 12, 13))
    assert errors == ['Utah: KeyError']
    assert by_pair(games)[frozenset(('Texas Tech', 'Utah'))]['status'] == 'verified'   # school + conference


def test_merge_announced_adds_only_verified_unlisted_non_regular_games():
    games, _, _ = collect()
    report = {'rankings': [{'team': t, 'rating': r} for t, r in (('Texas Tech', 20.0), ('Utah', 10.0), ('Georgia', 15.0),
                                                                ('Texas', 14.0), ('Army', 1.0), ('Navy', 2.0))],
              'model_metadata': {'home_field_advantage': 3.0, 'prediction_scale': 18.0}}
    cfbd = {'games': [{'game_id': 1, 'home': 'Georgia', 'away': 'Texas', 'neutral_site': True, 'start_date': '2026-12-05T21:00:00Z',
                       'label': 'SEC Championship', 'completed': False, 'home_score': None, 'away_score': None}]}
    out = postseason.merge_announced(cfbd, {'games': games}, report, scheduled=[('Army', 'Navy')])
    pairs = [frozenset((g['home'], g['away'])) for g in out['games']]
    assert pairs.count(frozenset(('Georgia', 'Texas'))) == 1          # CFBD's row is kept, never duplicated
    assert frozenset(('Army', 'Navy')) not in pairs                   # regular-season game, not a bowl
    assert frozenset(('Indiana', 'UCLA')) not in pairs                # pending
    ttu = next(g for g in out['games'] if 'Texas Tech' in (g['home'], g['away']))
    assert ttu['label'] == 'Edward Jones Big 12 Championship · Arlington, Texas, AT&T Stadium (official school calendars)'
    assert ttu['neutral_site'] and ttu['prediction']['predicted_winner'] == 'Texas Tech'
    assert abs(ttu['prediction']['home_margin']) == 10.0                # same formula, no home edge at a neutral site
    assert postseason.merge_announced(cfbd, {'games': []}, report) is cfbd


def test_outside_bowl_window_makes_no_requests(monkeypatch, capsys):
    monkeypatch.setattr(pf, 'collect', lambda *a, **k: (_ for _ in ()).throw(AssertionError('no requests')))
    assert pf.main(['--start', '2030-12-07', '--end', '2031-01-31']) == 0
    assert 'skipped' in capsys.readouterr().out


def test_a_school_and_its_conferences_copy_of_the_same_entry_stay_pending():
    """A conference calendar republishes its member's own entry (2026-12-31 evidence): one entry, not two sources."""
    pages = dict(PAGES)
    del pages['https://utah.example/cal.ics']
    pages['https://big12.example/cal.ics'] = ics(('20261205T010000Z', 'Football Texas Tech vs  Utah', ''))
    games, _, _ = pf.collect(TEAMS, feeds=FEEDS, conferences=CONF, fetch=pages.__getitem__,
                             start=date(2026, 12, 4), end=date(2026, 12, 13))
    assert by_pair(games)[frozenset(('Texas Tech', 'Utah'))]['status'] == 'pending'
