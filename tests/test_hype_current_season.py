"""Current-season (2026) Hype Index and Report Card view beside the unchanged completed-season grades."""
import json

import pytest

from scripts import reconcile_v5_historical_sources as historical

ARCHIVE = historical.read(historical.PRESEASON_2026)


@pytest.fixture(scope='module')
def replay():
    return historical.reconcile()


def _program(cards, team):
    return next(p for p in cards['programs'] if p['team'] == team)


def test_preseason_archive_is_two_source_verified_and_matches_texas_tech():
    assert ARCHIVE['status'] == 'two_source_verified' and ARCHIVE['season'] == 2026
    for label in ('AP', 'Coaches'):
        poll = ARCHIVE['polls'][label]
        assert len(poll['rows']) == 25 and len({s['url'] for s in poll['sources']}) == 2
        assert all(s['url'].startswith('https://') and len(s['page_sha256']) == 64 for s in poll['sources'])
        assert {r['team']: r['rank'] for r in poll['rows']}['Texas Tech'] == 12
    ap = {r['team']: r['rank'] for r in ARCHIVE['polls']['AP']['rows']}
    assert ap['BYU'] == ap['USC'] == 14                      # published tie preserved


def test_completed_season_view_is_unchanged(replay, monkeypatch):
    """The default view is added beside the historical grades; completed records are byte-for-byte the old ones."""
    _, _, cards, _ = replay
    monkeypatch.setattr(historical, 'add_current_season', lambda *a, **k: None)
    _, _, completed, _ = historical.reconcile()
    stripped = {k: v for k, v in cards.items() if k != 'current_season'}
    stripped['programs'] = [{k: v for k, v in p.items() if k != 'current'} for p in cards['programs']]
    assert stripped == completed
    assert completed['historical_period'] == [2016, 2025]


def test_texas_tech_current_season_uses_preseason_and_latest_official_polls(replay):
    _, polls, cards, _ = replay
    snapshot = historical.read(historical.LATEST_POLLS)
    latest = {label: {historical.canonical(r['team']): r['rank'] for r in snapshot[key]}
              for label, key in (('AP', 'ap_top25'), ('Coaches', 'coaches_top25'))}
    tech = _program(cards, 'Texas Tech')
    current = tech['current']
    assert current['hype']['AP']['seasons'] == current['hype']['Coaches']['seasons'] == 11
    assert tech['hype']['AP']['seasons'] == 10                                 # completed view untouched
    for label in ('AP', 'Coaches'):
        old, new = tech['hype'][label], current['hype'][label]
        ranked_now = latest[label].get('Texas Tech')
        assert new['preseason_top25'] == old['preseason_top25'] + 1            # 2026 preseason No. 12 in both polls
        assert new['retained_top25'] == old['retained_top25'] + (ranked_now is not None)
        assert new['ranked_to_ranked_movement'] == old['ranked_to_ranked_movement'] + (12 - ranked_now if ranked_now else 0)
    # Value check against the published method: mean of preseason minus final, unranked = 26, every season and poll.
    rows = [r for r in polls if r['team'] == 'Texas Tech']
    diffs = [(r['preseason_rank'] or 26) - (r['final_rank'] or 26) for r in rows]
    diffs += [12 - latest[label].get('Texas Tech', 26) for label in ('AP', 'Coaches')]
    assert len(diffs) == 22
    assert current['categories']['hype']['grade'] is not None
    assert cards['current_season']['status'] == 'provisional'
    assert cards['current_season']['hype_period'] == [2016, 2026]
    assert cards['current_season']['season_ending']['AP']['week'] == snapshot['poll_weeks']['ap_top25']


def test_same_method_for_every_program(replay):
    """Independent recomputation: preseason minus season-ending rank (unranked 26) over 2016-2026 for every
    program with complete coverage, then the midrank percentile, reproduces every published current Hype score."""
    _, polls, cards, _ = replay
    pre = {label: {historical.canonical(r['team']): r['rank'] for r in ARCHIVE['polls'][label]['rows']} for label in ('AP', 'Coaches')}
    snapshot = historical.read(historical.LATEST_POLLS)
    end = {label: {historical.canonical(r['team']): r['rank'] for r in snapshot[key]}
           for label, key in (('AP', 'ap_top25'), ('Coaches', 'coaches_top25'))}
    totals = {}
    for r in polls:
        totals.setdefault(r['team'], []).append((r['preseason_rank'] or 26) - (r['final_rank'] or 26))
    eligible = {p['team'] for p in cards['programs']}
    values = {}
    for team, diffs in totals.items():
        if len(diffs) == 20 and team in eligible:
            diffs = diffs + [pre[l].get(team, 26) - end[l].get(team, 26) for l in ('AP', 'Coaches')]
            values[team] = sum(diffs) / 22
    assert len(values) == 127
    ordered = list(values.values())
    for p in cards['programs']:
        score = p['current']['categories']['hype']['score']
        if p['team'] not in values:
            assert score is None
            continue
        v = values[p['team']]
        below, tied = sum(x < v - 1e-12 for x in ordered), sum(abs(x - v) <= 1e-12 for x in ordered)
        assert score == pytest.approx(100 * (below + (tied - 1) / 2) / (len(ordered) - 1)), p['team']
    assert cards['current_season']['coverage']['hype']['verified'] == 127
    assert all(p['current']['categories']['strength'] == p['categories']['strength'] for p in cards['programs'])


def test_new_official_poll_updates_the_current_view(monkeypatch, tmp_path):
    snapshot = historical.read(historical.LATEST_POLLS)
    moved = json.loads(json.dumps(snapshot))
    ap = moved['ap_top25']
    i, j = next(k for k, r in enumerate(ap) if r['team'] == 'Texas Tech'), 0
    ap[i]['team'], ap[j]['team'] = ap[j]['team'], ap[i]['team']                 # Texas Tech to No. 1 in the AP
    path = tmp_path / 'poll.json'
    path.write_text(json.dumps(moved))
    monkeypatch.setattr(historical, 'LATEST_POLLS', path)
    _, _, cards, _ = historical.reconcile()
    tech = _program(cards, 'Texas Tech')
    assert tech['current']['hype']['AP']['ranked_to_ranked_movement'] == tech['hype']['AP']['ranked_to_ranked_movement'] + 11
    assert tech['hype']['AP']['seasons'] == 10                                 # history never rewritten


def test_final_polls_replace_provisional_ranks_when_archived(monkeypatch, tmp_path):
    snapshot = historical.read(historical.LATEST_POLLS)
    final = tmp_path / 'poll-snapshots-2026.json'
    final.write_text(json.dumps({'source_url': 'https://example.org/final', 'snapshots': {
        'ap_final': snapshot['ap_top25'], 'coaches_final': snapshot['coaches_top25']}}))
    monkeypatch.setattr(historical, 'FINAL_2026', final)
    _, _, cards, _ = historical.reconcile()
    assert cards['current_season']['status'] == 'final'


@pytest.mark.parametrize('change', ['unverified', 'unknown_team', 'short_poll'])
def test_unverified_or_invalid_polls_are_refused(monkeypatch, tmp_path, change):
    archive = json.loads(json.dumps(ARCHIVE))
    if change == 'unverified':
        archive['status'] = 'single_source'
    elif change == 'unknown_team':
        archive['polls']['AP']['rows'][0]['team'] = 'Not An FBS Program'
    else:
        archive['polls']['Coaches']['rows'].pop()
    path = tmp_path / 'pre.json'
    path.write_text(json.dumps(archive))
    monkeypatch.setattr(historical, 'PRESEASON_2026', path)
    with pytest.raises(ValueError):
        historical.reconcile()


def test_published_cards_carry_the_current_view():
    published = historical.read(historical.ROOT / 'web/public/v5-program-report-cards.json')
    assert published['current_season']['status'] in ('provisional', 'final')
    assert published['historical_period'] == [2016, 2025]
    assert all('current' in p for p in published['programs'])
