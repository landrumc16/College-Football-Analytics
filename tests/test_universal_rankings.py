"""Universal independent ranking acquisition (owner directive, Nov 30, 2026).

AP Top 25, Coaches Poll and CFP Rankings (and the Selection Sunday field) are each acquired, validated, published and
archived with zero CFBD calls, through one shared engine (poll_sources.acquire). Scenarios: primary-source failure,
alternative recovery, outdated sources, conflicting information and delayed confirmation. Fixtures are extracts of the
real pages read by the read-only probe runs of Nov 30 (robots.txt allowed).
"""
import json
from datetime import date, datetime, timezone
from pathlib import Path

import pytest

from scripts.reconcile_v5_historical_sources import canonical
from cfb_analytics import cfp_selections as cs
from cfb_analytics import poll_refresh, poll_sources as ps, postseason

ROOT = Path(__file__).resolve().parents[1]
FIX = ROOT / 'tests/fixtures/polls_free_sources'
GAMES = json.loads((ROOT / 'data/cfbd-2026-games.json').read_text())['games']
RESULTS = json.loads((ROOT / 'web/public/fast-results.json').read_text())['events']
REPORT_TEAMS = {t['team'] for t in json.loads((ROOT / 'data/season-2026-report.json').read_text())['rankings']}
RESOLVE = ps.resolver(canonical, {g[s] for g in GAMES for s in ('home', 'away')}, REPORT_TEAMS)
NOW = datetime(2026, 11, 30, 4, 30, tzinfo=timezone.utc)
CBS_COACHES = (FIX / 'cbs-coaches-2026-11-29.html').read_text()
CBS_AP = (FIX / 'cbs-ap-2026-11-29.html').read_text()
NCAA_AP13 = (FIX / 'ncaa-ap-2026-week13.html').read_text()
CPA_AP13 = (FIX / 'cpa-ap-2026-11-22.html').read_text()


@pytest.fixture
def cbs_authorized(monkeypatch):
    """CBS Sports adapters only run with written permission recorded (CBS_POLLS_AUTHORIZED); these tests exercise them."""
    monkeypatch.setenv(ps.CBS_AUTHORIZATION, 'true')


def test_cbs_is_never_read_without_recorded_permission(monkeypatch):
    """Its terms of use limit use to personal, noncommercial purposes; robots.txt alone is not permission."""
    monkeypatch.delenv(ps.CBS_AUTHORIZATION, raising=False)
    read = []
    with pytest.raises(ValueError, match='not authorized'):
        ps.acquire('coaches', GAMES, RESOLVE, fetch=lambda url: read.append(url) or CBS_COACHES, now=NOW, results=RESULTS)
    assert read == []
    for wf in (ROOT / '.github/workflows').glob('*.yml'):
        assert ps.CBS_AUTHORIZATION not in wf.read_text(), wf.name            # never enabled by a workflow


def pages(mapping):
    def fetch(url):
        if mapping.get(url) is None:
            raise OSError(f'HTTP Error 404: {url}')
        return mapping[url]
    return fetch


def test_every_ranking_system_has_an_authoritative_source_and_permitted_alternatives_in_one_registry():
    assert set(ps.SOURCES) == {'ap', 'coaches', 'cfp'}
    assert [s.role for s in ps.SOURCES['ap']] == ['authoritative', 'secondary', 'alternative']
    assert [s.role for s in ps.SOURCES['cfp']] == ['authoritative', 'secondary']
    assert ps.SOURCES['coaches'][0].publisher == 'CBS Sports'          # official publishers: paywalled / disallowed
    assert 'paywalled' in ps.POLICY['coaches'] and 'robots.txt disallows' in ps.POLICY['coaches']


@pytest.mark.usefixtures('cbs_authorized')
def test_coaches_poll_from_a_permitted_republication_with_the_records_identity_check():
    found = ps.acquire('coaches', GAMES, RESOLVE, fetch=pages({ps.CBS_COACHES: CBS_COACHES}), now=NOW, results=RESULTS)
    assert found['week'] == 14 and found['verification'] == 'alternate_source_pending' and found['released'] == '2026-11-29'
    assert [r['team'] for r in found['rows'][:4]] == ['Georgia', 'Utah', 'Notre Dame', 'Miami (FL)']
    assert found['evidence']['rows'][7] == {'team': 'Texas Tech', 'rank': 8, 'points': 1299, 'record': '11-1'}
    # A single wrong record (a misread page, a different release) is never published.
    with pytest.raises(ValueError, match='published results show 11-1'):
        ps.acquire('coaches', GAMES, RESOLVE, fetch=pages({ps.CBS_COACHES: CBS_COACHES.replace('11-1', '10-2', 1)}),
                   now=NOW, results=RESULTS)


def test_cbs_republication_matches_the_two_publisher_verified_ap_poll_exactly():
    """Why the republication is trusted for the Coaches Poll: its AP page lists the verified AP week 14 identically."""
    cbs = ps.parse_cbs(CBS_AP)
    verified = json.loads((ROOT / 'tests/fixtures/poll-ap-2026-week14-verified.json').read_text())
    assert sorted((r, RESOLVE(t), p) for r, t, p in cbs['rows']) == sorted((r['rank'], RESOLVE(r['team']), r['points']) for r in verified['rows'])


@pytest.mark.usefixtures('cbs_authorized')
def test_outdated_authoritative_source_never_blocks_a_newer_permitted_release():
    # NCAA.com still shows week 13 and College Poll Archive is down; CBS Sports already has week 14.
    now = datetime(2026, 11, 29, 23, 0, tzinfo=timezone.utc)
    found = ps.acquire('ap', GAMES, RESOLVE, fetch=pages({ps.NCAA_AP: NCAA_AP13, ps.CBS_AP: CBS_AP}), now=now,
                       expected=14, results=RESULTS)
    assert found['week'] == 14 and found['publisher'] == 'CBS Sports' and found['verification'] == 'alternate_source_pending'
    assert {s['publisher']: s['week'] for s in found['evidence']['sources']} == {'NCAA.com': 13, 'CBS Sports': 14}
    assert found['evidence']['unavailable'][0]['publisher'] == 'College Poll Archive'


def test_primary_source_failure_recovers_from_the_alternative_and_confirms_with_the_next():
    now = datetime(2026, 11, 22, 20, tzinfo=timezone.utc)
    cpa = {ps.CPA_AP + '?seasonid=2026': CPA_AP13, ps.CPA_AP + '?appollid=1280': CPA_AP13}
    found = ps.acquire('ap', GAMES, RESOLVE, fetch=pages(cpa), now=now)            # NCAA.com down
    assert found['week'] == 13 and found['publisher'] == 'College Poll Archive'
    assert found['verification'] == 'alternate_source_pending'
    found = ps.acquire('ap', GAMES, RESOLVE, fetch=pages({ps.NCAA_AP: NCAA_AP13, **cpa}), now=now)
    assert found['verification'] == 'two_publisher_verified' and found['confirmed_by'] == ['College Poll Archive']


def test_conflicting_publishers_publish_nothing():
    now = datetime(2026, 11, 22, 20, tzinfo=timezone.utc)
    bad = CPA_AP13.replace('>1711<', '>1700<')
    with pytest.raises(ps.Disputed, match='NCAA.com vs College Poll Archive'):
        ps.acquire('ap', GAMES, RESOLVE, now=now, fetch=pages(
            {ps.NCAA_AP: NCAA_AP13, ps.CPA_AP + '?seasonid=2026': bad, ps.CPA_AP + '?appollid=1280': bad}))


def test_zero_cfbd_calls_end_to_end_coaches_poll_published_and_archived(tmp_path, monkeypatch):
    monkeypatch.setenv(ps.CBS_AUTHORIZATION, 'true')
    """The real Nov 29-30 state: CFBD exhausted (every call refused); the poll workflow still publishes week 14."""
    base = json.loads((ROOT / 'tests/fixtures/poll-2026-snapshot-week13.json').read_text())
    snap = dict(base, poll_weeks={'ap_top25': 14, 'coaches_top25': 13}, ap_source='verified', ap_verification='two_publisher_verified')
    (tmp_path / 'data').mkdir()
    (tmp_path / 'web/public').mkdir(parents=True)
    for name in ('data/cfbd-2026-games.json', 'data/season-2026-report.json', 'web/public/fast-results.json'):
        (tmp_path / name).write_text((ROOT / name).read_text())
    (tmp_path / 'data/poll-2026-snapshot.json').write_text(json.dumps(snap))
    class Fetcher:
        def get(self, url):
            return pages({ps.CBS_COACHES: CBS_COACHES})(url)
    cfbd_calls = []
    def refused(*a, **k):
        cfbd_calls.append(a)
        raise RuntimeError('essential acquisition withheld: remaining=0')
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(ps, 'Fetcher', Fetcher)
    monkeypatch.setattr(poll_refresh, 'urlopen', refused)
    class Clock(datetime):
        @classmethod
        def now(cls, tz=None):
            return NOW
    monkeypatch.setattr(poll_refresh, 'datetime', Clock)
    monkeypatch.setenv('CFBD_API_KEY', 'test-only')
    monkeypatch.setenv('GITHUB_EVENT_NAME', 'workflow_dispatch')
    poll_refresh.main()
    out = json.loads((tmp_path / 'data/poll-2026-snapshot.json').read_text())
    assert out['poll_weeks'] == {'ap_top25': 14, 'coaches_top25': 14} and out['coaches_verification'] == 'alternate_source_pending'
    assert 'coaches_top25' not in (out.get('pending_polls') or {}) and 'CBS Sports' in out['source']
    assert json.loads((tmp_path / 'docs/evidence/polls/coaches-2026-week14-alternate.json').read_text())['week'] == 14
    assert poll_refresh.poll_check_needed(NOW, out, {'games': GAMES})            # keeps seeking confirmation
    assert len(cfbd_calls) == 1                                                  # the one refused attempt; nothing needed it


@pytest.mark.usefixtures('cbs_authorized')
def test_cfbd_later_reconciles_the_independently_published_coaches_poll(tmp_path, monkeypatch):
    import io
    found = ps.acquire('coaches', GAMES, RESOLVE, fetch=pages({ps.CBS_COACHES: CBS_COACHES}), now=NOW, results=RESULTS)
    base = json.loads((ROOT / 'tests/fixtures/poll-2026-snapshot-week13.json').read_text())
    ap = [dict(r, team=RESOLVE(r['team'])) for r in base['ap_top25']]
    existing = dict(base, poll_weeks={'ap_top25': 14, 'coaches_top25': 14}, ap_top25=ap, ap_source='x',
                    ap_verification='two_publisher_verified', coaches_top25=found['rows'],
                    coaches_verification='alternate_source_pending', coaches_publisher='CBS Sports',
                    coaches_source='CBS Sports (...)', coaches_published_at='2026-11-29')
    def run(cfbd_coaches):
        (tmp_path / 'data').mkdir(exist_ok=True)
        (tmp_path / 'data/poll-2026-snapshot.json').write_text(json.dumps(existing))
        feed = [{'season': 2026, 'week': 14, 'polls': [
            {'poll': 'AP Top 25', 'ranks': [{'school': r['team'], 'rank': r['rank']} for r in ap]},
            {'poll': 'Coaches Poll', 'ranks': [{'school': r['team'], 'rank': r['rank']} for r in cfbd_coaches]}]}]
        monkeypatch.chdir(tmp_path)
        monkeypatch.setenv('CFBD_API_KEY', 'test-only')
        monkeypatch.setenv('GITHUB_EVENT_NAME', 'workflow_dispatch')
        monkeypatch.setattr(poll_refresh, 'publish_free', lambda *a, **k: False)
        monkeypatch.setattr(poll_refresh, 'publish_free_ap', lambda *a, **k: False)
        monkeypatch.setattr(poll_refresh, 'site_names', lambda rows: [dict(r, team=RESOLVE(r['team'])) for r in rows])
        monkeypatch.setattr(poll_refresh, 'urlopen', lambda *a, **k: io.BytesIO(json.dumps(feed).encode()))
        poll_refresh.main()
        return json.loads((tmp_path / 'data/poll-2026-snapshot.json').read_text())
    agreed = run(found['rows'])                                     # same weeks as published: CFBD still reconciles
    assert agreed['coaches_verification'] == 'cfbd_reconciled' and agreed['coaches_top25'] == found['rows']
    assert agreed['coaches_published_at'] == '2026-11-29' and 'reconciled' in agreed['coaches_source']
    swapped = [dict(r) for r in found['rows']]
    swapped[0]['team'], swapped[1]['team'] = swapped[1]['team'], swapped[0]['team']
    corrected = run(swapped)                                        # CFBD decides a difference
    assert corrected['coaches_verification'] == 'cfbd_reconciled' and corrected['coaches_top25'][0]['team'] == 'Utah'


# ---- Selection Sunday -------------------------------------------------------------------------------------------------
FINAL = [{'rank': i + 1, 'team': t} for i, t in enumerate(
    ['Georgia', 'Utah', 'Notre Dame', 'Miami (FL)', 'Texas', 'Tennessee', 'Wake Forest', 'Texas Tech', 'Indiana', 'BYU',
     'Iowa', 'USC', 'Alabama', 'UCLA', 'Arizona', 'Houston', 'Ole Miss', 'Oklahoma', 'Florida', 'Ohio State', 'Oregon',
     'Washington', 'Kentucky', 'Auburn', 'Louisville'])]
FIELD = ['Georgia', 'Utah', 'Notre Dame', 'Miami (FL)', 'Texas', 'Tennessee', 'Wake Forest', 'Texas Tech', 'Indiana',
         'BYU', 'Iowa', 'Boise State']                              # No. 12: an automatic qualifier outside the Top 25
SUNDAY = datetime(2026, 12, 6, 18, 30, tzinfo=timezone.utc)
# The real data/cfp-selections-2026.json exists from Selection Sunday on, and run() stops early when official selections are
# already published there; these tests exercise acquisition itself, so they read a path where nothing is published yet.
UNPUBLISHED = ROOT / 'tests' / 'fixtures' / 'pre-championship-2026' / 'cfp-selections-2026.json'   # never created


def run_selections(*args, **kwargs):
    assert not UNPUBLISHED.exists()
    return cs.run(*args, path=UNPUBLISHED, **kwargs)


def official_bracket(field=FIELD):
    """The official site's seed widget layout ("#1 Seed Georgia 10-1", as on its Nov. 24 rankings page)."""
    return '<div>2026-27 CFP Bracket ' + ' '.join(f'#{i} Seed {t} 11-1' for i, t in enumerate(field, 1)) + '</div>'


def ncaa_bracket(field=FIELD):
    return '<div>' + ' '.join(f'No. {i} {"Miami" if t == "Miami (FL)" else t} (11-1)' for i, t in enumerate(field, 1)) + '</div>'


def snapshot(day='2026-12-06'):
    return {'cfp_published_at': day, 'cfp_top25': FINAL}


def test_official_selections_are_published_only_when_complete_consistent_and_after_the_final_rankings():
    fetch = pages({cs.OFFICIAL_BRACKET: official_bracket()})
    assert run_selections(datetime(2026, 12, 6, 16, 0, tzinfo=timezone.utc), snapshot(), RESOLVE, fetch)[0] is None   # before noon ET
    assert 'waiting for the official final' in run_selections(SUNDAY, snapshot('2026-12-01'), RESOLVE, fetch)[1]
    selections, message = run_selections(SUNDAY, snapshot(), RESOLVE, fetch)
    assert selections['status'] == 'official' and selections['verification'] == 'authoritative_secondary_pending'
    assert [s['team'] for s in selections['seeds']] == FIELD and [s['bye'] for s in selections['seeds']] == [True] * 4 + [False] * 8
    assert selections['seeds'][11] == {'seed': 12, 'team': 'Boise State', 'cfp_rank': None, 'bye': False}
    assert selections['first_round'][0] == {'home_seed': 5, 'away_seed': 12, 'home': 'Texas', 'away': 'Boise State'}
    both = pages({cs.OFFICIAL_BRACKET: official_bracket(), cs.NCAA_BRACKET: ncaa_bracket()})
    assert run_selections(SUNDAY, snapshot(), RESOLVE, both)[0]['verification'] == 'two_publisher_verified'


def ncaa_markup_bracket(field=FIELD):
    """NCAA.com's live bracket markup (Selection Sunday 2026): seed and name spans, no records, "St." abbreviations."""
    name = lambda t: {'Miami (FL)': 'Miami (FL)', 'Boise State': 'Boise St.'}.get(t, t)
    slots = ''.join(f'<div class="team" data-v-1><img alt="x" data-v-1><span class="seed" data-v-1>{i}</span>'
                    f'<span class="name" data-v-1>{name(t)}</span></div>' for i, t in enumerate(field, 1))
    return f'<html><body><h2>2026-27 College Football Playoff Bracket</h2>{slots}</body></html>'


def test_selections_read_the_ncaa_bracket_markup_and_keep_every_check():
    fetch = pages({cs.NCAA_BRACKET: ncaa_markup_bracket()})                 # the official site refuses automated reads
    selections, message = run_selections(SUNDAY, snapshot(), RESOLVE, fetch, champions=CHAMPIONS)
    assert selections['verification'] == 'alternate_source_pending', message      # one secondary publisher: never "verified"
    assert [s['team'] for s in selections['seeds']] == FIELD and selections['rules'] == 'validated against the official field rules'
    assert selections['first_round'][0] == {'home_seed': 5, 'away_seed': 12, 'home': 'Texas', 'away': 'Boise State'}
    # The same checks still fail closed: rules, ranking order, an incomplete or unknown field.
    wrong = FIELD[:10] + ['USC', 'Boise State']
    assert 'differs from the official selection rules' in run_selections(
        SUNDAY, snapshot(), RESOLVE, pages({cs.NCAA_BRACKET: ncaa_markup_bracket(wrong)}), champions=CHAMPIONS)[1]
    swapped = FIELD[:]; swapped[0], swapped[1] = swapped[1], swapped[0]
    assert 'does not follow the final committee rankings' in run_selections(
        SUNDAY, snapshot(), RESOLVE, pages({cs.NCAA_BRACKET: ncaa_markup_bracket(swapped)}))[1]
    assert run_selections(SUNDAY, snapshot(), RESOLVE, pages({cs.NCAA_BRACKET: ncaa_markup_bracket(FIELD[:11])}))[0] is None
    unknown = FIELD[:11] + ['Nowhere St.']
    assert run_selections(SUNDAY, snapshot(), RESOLVE, pages({cs.NCAA_BRACKET: ncaa_markup_bracket(unknown)}))[0] is None
    # Agreement with the official site's layout upgrades to two-publisher verification; disagreement is never published.
    both = pages({cs.OFFICIAL_BRACKET: official_bracket(), cs.NCAA_BRACKET: ncaa_markup_bracket()})
    assert run_selections(SUNDAY, snapshot(), RESOLVE, both)[0]['verification'] == 'two_publisher_verified'
    conflict = pages({cs.OFFICIAL_BRACKET: official_bracket(), cs.NCAA_BRACKET: ncaa_markup_bracket(FIELD[:11] + ['Alabama'])})
    assert run_selections(SUNDAY, snapshot(), RESOLVE, conflict)[1].startswith('NOT PUBLISHED')


def test_announced_field_is_displayed_as_official_while_source_verification_stays_pending(tmp_path):
    """Owner direction (Selection Sunday 2026): the committee's announcement makes the field official. Once one permitted
    publisher's bracket passes every validation check it replaces the projection, while the internal record keeps the
    pending independent-confirmation status and provenance; it never claims a second publisher."""
    selections, _ = run_selections(SUNDAY, snapshot(), RESOLVE, pages({cs.NCAA_BRACKET: ncaa_markup_bracket()}), champions=CHAMPIONS)
    assert selections['status'] == 'official' and selections['verification'] == 'alternate_source_pending'
    assert [s['publisher'] for s in selections['sources']] == ['NCAA.com']
    assert [u['publisher'] for u in selections['unavailable']] == ['College Football Playoff']
    path = tmp_path / 'sel.json'
    path.write_text(json.dumps(selections))
    assert cs.official(path) == selections                                  # display is not gated on the second publisher
    report = {'projected_bracket': {'seeds': [{'seed': i} for i in range(1, 13)], 'first_round': []}, 'rankings': []}
    applied = cs.apply(report, path)
    assert 'projected_bracket' not in applied and applied['official_cfp_selections']['verification'] == 'alternate_source_pending'
    assert applied['archived_projected_bracket'] == report['projected_bracket']


def test_selections_fail_closed_on_placeholders_inconsistency_or_conflict():
    placeholder = '<div>2026-27 CFP Bracket bracket-place-holder</div>'          # the official page before selection day
    assert run_selections(SUNDAY, snapshot(), RESOLVE, pages({cs.OFFICIAL_BRACKET: placeholder}))[0] is None
    out_of_order = FIELD[:]; out_of_order[0], out_of_order[1] = out_of_order[1], out_of_order[0]
    selections, message = run_selections(SUNDAY, snapshot(), RESOLVE, pages({cs.OFFICIAL_BRACKET: official_bracket(out_of_order)}))
    assert selections is None and 'does not follow the final committee rankings' in message
    other = FIELD[:11] + ['Alabama']
    selections, message = run_selections(SUNDAY, snapshot(), RESOLVE, pages({cs.OFFICIAL_BRACKET: official_bracket(),
                                                                    cs.NCAA_BRACKET: ncaa_bracket(other)}))
    assert selections is None and message.startswith('NOT PUBLISHED') and 'different fields' in message


def test_official_field_replaces_the_projection_which_is_archived_for_accountability(tmp_path):
    selections, _ = run_selections(SUNDAY, snapshot(), RESOLVE, pages({cs.OFFICIAL_BRACKET: official_bracket()}))
    path = tmp_path / 'sel.json'
    path.write_text(json.dumps(selections))
    report = {'projected_bracket': {'seeds': [{'seed': i} for i in range(1, 13)], 'first_round': []}, 'rankings': []}
    applied = cs.apply(report, path)
    assert 'projected_bracket' not in applied and applied['official_cfp_selections']['status'] == 'official'
    assert applied['archived_projected_bracket'] == report['projected_bracket']
    assert cs.apply(report, tmp_path / 'missing.json') == report                  # no change before selection day
    archive = tmp_path / 'archive.json'
    report_path = tmp_path / 'report.json'
    report_path.write_text(json.dumps(dict(report, retrieved_at='2026-12-06T08:00:00Z', cfp={'teams': []})))
    assert cs.archive_projection(report_path, SUNDAY, archive) and not cs.archive_projection(report_path, SUNDAY, archive)
    assert json.loads(archive.read_text())['label'].endswith('(not official)')


def test_official_first_round_joins_the_postseason_page_with_model_picks():
    selections, _ = run_selections(SUNDAY, snapshot(), RESOLVE, pages({cs.OFFICIAL_BRACKET: official_bracket()}))
    report = json.loads((ROOT / 'data/season-2026-report.json').read_text())
    doc = postseason.merge_official({'season': 2026, 'retrieved_at': 'x', 'games': []}, selections, report)
    assert len(doc['games']) == 4 and doc['games'][0]['label'] == 'CFP First Round (official) · No. 12 at No. 5'
    assert doc['games'][0]['home'] == 'Texas' and 'prediction' in doc['games'][0]
    listed = {'season': 2026, 'retrieved_at': 'x', 'games': [dict(doc['games'][0], game_id=401999999)]}
    assert len(postseason.merge_official(listed, selections, report)['games']) == 4   # CFBD's own game is not duplicated


# ---- official 2026-27 field rules ---------------------------------------------------------------------------------------
CHAMPIONS = {'SEC': 'Georgia', 'Big 12': 'Utah', 'ACC': 'Miami (FL)', 'Big Ten': 'Indiana', 'Mountain West': 'Boise State',
             'MAC': 'Toledo'}


def test_field_must_match_the_official_rules_once_every_champion_is_known():
    fetch = pages({cs.OFFICIAL_BRACKET: official_bracket()})
    selections, _ = run_selections(SUNDAY, snapshot(), RESOLVE, fetch, champions=CHAMPIONS)
    bids = {s['team']: s['bid'] for s in selections['seeds']}
    # Four power champions, the highest-ranked group champion (Boise State over unranked Toledo) and Notre Dame (ranked
    # No. 3, in the Top 12) are automatic; the best remaining ranked teams are at-large.
    assert {t for t, b in bids.items() if b == 'automatic'} == {'Georgia', 'Utah', 'Miami (FL)', 'Indiana', 'Boise State', 'Notre Dame'}
    assert selections['rules'] == 'validated against the official field rules'
    # USC (No. 12) in place of Iowa (No. 11): seeding order still looks valid, but the rules choose Iowa.
    wrong = FIELD[:10] + ['USC', 'Boise State']
    selections, message = run_selections(SUNDAY, snapshot(), RESOLVE, pages({cs.OFFICIAL_BRACKET: official_bracket(wrong)}), champions=CHAMPIONS)
    assert selections is None and 'differs from the official selection rules' in message
    # A champion not yet in the published results: structural checks only, never a guessed field.
    partial = {k: v for k, v in CHAMPIONS.items() if k != 'Big Ten'}
    selections, _ = run_selections(SUNDAY, snapshot(), RESOLVE, fetch, champions=partial)
    assert selections['rules'].startswith('structural checks only') and 'bid' not in selections['seeds'][0]


def test_conference_champions_come_from_published_championship_weekend_results():
    conf = {'Georgia': 'SEC', 'Texas': 'SEC', 'Utah': 'Big 12', 'Texas Tech': 'Big 12', 'Notre Dame': 'Independent', 'Navy': 'American'}
    games = [{'home': 'Georgia', 'away': 'Texas', 'home_score': 24, 'away_score': 27, 'start_date': '2026-12-05T21:00:00Z'},
             {'home': 'Utah', 'away': 'Texas Tech', 'home_score': 31, 'away_score': 17, 'start_date': '2026-12-05T01:00:00Z'},  # Fri night
             {'home': 'Georgia', 'away': 'Texas', 'home_score': 10, 'away_score': 3, 'start_date': '2026-10-17T19:00:00Z'},    # regular season
             {'home': 'Notre Dame', 'away': 'Navy', 'home_score': 40, 'away_score': 7, 'start_date': '2026-12-05T17:00:00Z'}]   # not a title game
    assert cs.conference_champions(games, conf) == {'SEC': 'Texas', 'Big 12': 'Utah'}


@pytest.mark.parametrize('notre_dame_rank, group_champion', [(3, 'Boise State'), (12, 'Boise State'), (13, 'Boise State'), (3, 'Iowa')])
def test_official_rules_never_double_count_or_exceed_twelve(notre_dame_rank, group_champion):
    """Notre Dame's Top-12 provision, automatic qualifiers and at-large places always total twelve distinct teams,
    seeded strictly by final ranking (unranked automatic qualifiers last)."""
    order = [t['team'] for t in FINAL if t['team'] != 'Notre Dame']
    order.insert(notre_dame_rank - 1, 'Notre Dame')
    final = [{'rank': i + 1, 'team': t} for i, t in enumerate(order)]
    rank = {r['team']: r['rank'] for r in final}
    champions = dict(CHAMPIONS, **{'Mountain West': group_champion})
    field, automatic = cs.rules_field(final, champions)
    assert len(field) == 12 == len(set(field))
    assert ('Notre Dame' in automatic) == (notre_dame_rank <= 12)
    assert automatic <= set(field) and len(automatic) == 5 + (notre_dame_rank <= 12)
    at_large = [t for t in field if t not in automatic]
    assert len(at_large) == 12 - len(automatic)
    best_remaining = [r['team'] for r in final if r['team'] not in automatic][:len(at_large)]
    assert sorted(at_large) == sorted(best_remaining)
    assert [rank.get(t, 99) for t in field] == sorted(rank.get(t, 99) for t in field)


def test_group_bid_accepts_either_documented_reading_and_records_it():
    """Source conflict (Dec 3): the group bid is the highest-ranked group *champion* (CFP format page, Nov 30 reading)
    or the highest-ranked group *team* (NCAA.com, CFP selection guide). Either documented field is accepted and
    recorded; any other field is still rejected."""
    final = [{"team": t, "rank": i + 1} for i, t in enumerate(
        ["Georgia", "Utah", "Indiana", "Notre Dame", "Texas", "Miami (FL)", "Alabama", "Ole Miss", "Oregon", "Tennessee",
         "BYU", "Boise State", "Liberty", "SMU"])]
    conference_of = {"Georgia": "SEC", "Texas": "SEC", "Alabama": "SEC", "Ole Miss": "SEC", "Tennessee": "SEC",
                     "Utah": "Big 12", "BYU": "Big 12", "Indiana": "Big Ten", "Oregon": "Big Ten", "Miami (FL)": "ACC",
                     "SMU": "ACC", "Notre Dame": "Independent", "Boise State": "Pac-12", "Liberty": "Conference USA"}
    # Boise State lost the Pac-12 title game (San Diego State) but is still the highest-ranked group team.
    champions = {"SEC": "Georgia", "Big 12": "Utah", "Big Ten": "Indiana", "ACC": "Miami (FL)",
                 "Pac-12": "San Diego State", "Conference USA": "Liberty"}
    team_field, team_auto = cs.rules_field(final, champions, conference_of, "team")
    champ_field, champ_auto = cs.rules_field(final, champions, conference_of, "champion")
    assert "Boise State" in team_auto and "Liberty" in champ_auto and team_field != champ_field
    for field in (team_field, champ_field):
        seeds = {i + 1: (t, "11-2") for i, t in enumerate(field)}
        out = cs.validate(seeds, final, None, RESOLVE, "test", champions, conference_of)
        group = [e for e in out if e.get("group_bid_reading")]
        assert len(group) == 1 and group[0]["bid"] == "automatic"
    wrong = {i + 1: (t, "11-2") for i, t in enumerate(sorted(set(team_field) - {"Boise State"} | {"SMU"},
                                                         key=lambda t: next(r["rank"] for r in final if r["team"] == t)))}
    with pytest.raises(cs.NotSelected, match="differs from the official selection rules"):
        cs.validate(wrong, final, None, RESOLVE, "test", champions, conference_of)


def test_conference_champions_count_only_verified_championship_games():
    from cfb_analytics.cfp import load_title_registry
    registry = load_title_registry(2026)
    conference_of = {"Indiana": "Big Ten", "UCLA": "Big Ten", "Ohio State": "Big Ten"}
    games = [{"home": "Indiana", "away": "UCLA", "home_score": 20, "away_score": 24, "start_date": "2026-12-06T01:00:00Z"},
             {"home": "Ohio State", "away": "UCLA", "home_score": 30, "away_score": 3, "start_date": "2026-12-05T17:00:00Z"}]
    assert cs.conference_champions(games, conference_of, registry) == {"Big Ten": "UCLA"}
    assert cs.conference_champions(games[1:], conference_of, registry) == {}   # an ordinary game is not a title game
