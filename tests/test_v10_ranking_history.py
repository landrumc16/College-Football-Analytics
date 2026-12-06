"""V10-6.1 / 6.2: historical ranking acquisition and the CFP committee ranking archive (no fabrication, budget-gated)."""
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import pytest

from cfb_analytics import intelligence, ranking_history as rh
from scripts import build_ranking_history as brh

ROOT = Path(__file__).resolve().parents[1]
BEFORE = datetime(2026, 12, 6, 23, tzinfo=timezone.utc)
AFTER = datetime(2026, 12, 9, 10, 23, tzinfo=timezone.utc)


def test_acquisition_waits_for_selection_sunday_event_windows_and_the_background_budget(tmp_path, monkeypatch):
    monkeypatch.setattr(rh, 'DERIVED', tmp_path)
    assert rh.acquisition_plan(BEFORE, remaining=900, days_to_reset=20)[0] == []
    assert rh.acquisition_plan(AFTER, remaining=900, days_to_reset=20, event_window=True)[0] == []
    granted, reason = rh.acquisition_plan(AFTER, remaining=900, days_to_reset=20)
    assert len(granted) == 14 and reason == 'within budget'          # 12 regular seasons + 2014 and 2020 postseason
    # Protected production capacity (daily reserve, release floor, every remaining event day) always comes first.
    assert rh.acquisition_plan(AFTER, remaining=128, days_to_reset=20)[0] == []      # 6 x 20 + 8 protected
    assert len(rh.acquisition_plan(AFTER, remaining=140, days_to_reset=20)[0]) == 6  # half of the 12-call headroom
    few, why = rh.acquisition_plan(AFTER, remaining=270, days_to_reset=20, event_days=5)  # 253 protected
    assert len(few) == 8 and 'headroom' in why
    assert rh.acquisition_plan(AFTER, remaining=900, days_to_reset=20, spent_this_month=14)[0] == []


def test_registered_as_background_work_in_the_existing_weekly_workflow():
    spec = intelligence.specialists()[rh.SPECIALIST_ID]
    assert spec['priority'] == 'background' and spec['budget']['cfbd_calls_per_month'] == 14
    assert spec['workflow'] == 'v10-research.yml'
    workflow = (ROOT / '.github' / 'workflows' / 'v10-research.yml').read_text()
    acquire = workflow.index('python -m cfb_analytics.ranking_history acquire')
    assert acquire < workflow.index('python -m scripts.build_ranking_history') < workflow.index('Commit research outputs only')
    assert 'cron:' in workflow and workflow.count('cron:') == 1                 # no additional schedule
    assert intelligence.validate_registry() == []


def test_acquire_keeps_factual_rows_and_the_response_hash_only(tmp_path, monkeypatch):
    monkeypatch.setattr(rh, 'DERIVED', tmp_path)
    response = [{'season': 2016, 'seasonType': 'regular', 'week': 10, 'polls': [
        {'poll': 'Playoff Committee Rankings', 'ranks': [{'rank': 1, 'school': 'Alabama', 'teamId': 333, 'conference': 'SEC'}]},
        {'poll': 'FCS Coaches Poll', 'ranks': [{'rank': 1, 'school': 'North Dakota State'}]}]}]
    raw = json.dumps(response).encode()
    assert rh.acquire([(2016, 'regular')], lambda path: raw) == ['2016-regular']
    data = json.loads((tmp_path / 'cfbd-rankings-2016-regular.json').read_text())
    assert data['response_sha256'] == hashlib.sha256(raw).hexdigest()
    assert data['weeks'] == [{'season_type': 'regular', 'week': 10, 'polls': {'cfp': [[1, 'Alabama', 333]]}}]
    assert rh.todo()[0] == (2014, 'postseason') and (2016, 'regular') not in rh.todo()


def _ids(n=26):
    mapping, _ = brh.resolver()
    return [i for i in sorted(mapping, key=int)][:n]


def _sdv(path, season, weeks):
    lines = ['season,season_type,week,poll,team_id,rank']
    for (stype, week), ids in weeks.items():
        lines += [f'{season},{stype},{week},cfp,{t},{r}' for r, t in enumerate(ids, 1)]
    path.write_text('\n'.join(lines) + '\n')


def _cfbd(season, weeks, mapping):
    return {(season, 'regular'): {'weeks': [{'season_type': 'regular', 'week': wk, 'polls': {'cfp': [
        [r, mapping[t], int(t)] for r, t in enumerate(ids, 1)]}} for (_, wk), ids in weeks.items()]}}


def test_cfp_release_accepted_only_when_both_sources_list_the_same_order(tmp_path, monkeypatch):
    monkeypatch.setattr(brh, 'SEASONS', [2016])
    mapping, _ = brh.resolver()
    ids = _ids()
    agree, differ, sdv_only = ids[:25], ids[:25], ids[1:26]
    swapped = differ[:3] + [differ[4], differ[3]] + differ[5:]
    _sdv(tmp_path / 'cfb_poll_analytics_2016.csv', 2016,
         {(2, 10): agree, (2, 11): differ, (2, 12): sdv_only, (3, 1): sdv_only})
    cfbd = _cfbd(2016, {(2, 10): agree, (2, 11): swapped}, mapping)
    out = brh.build_cfp(tmp_path, cfbd)
    by_week = {(r['season_type'], r['week']): r for r in out['seasons']['2016']['releases']}
    assert by_week[('regular', 10)]['status'] == 'two_source' and len(by_week[('regular', 10)]['rows']) == 25
    assert by_week[('regular', 11)]['status'] == 'disputed' and 'rows' not in by_week[('regular', 11)]
    assert [d['rank'] for d in by_week[('regular', 11)]['differences']] == [4, 5]
    assert by_week[('regular', 12)]['status'] == 'single_source' and 'rows' not in by_week[('regular', 12)]
    assert by_week[('postseason', 1)]['status'] == 'duplicate_label'
    assert out['seasons']['2016']['accepted_releases'] == 1
    assert out['summary'] == {'disputed': 1, 'duplicate_label': 1, 'single_source': 1, 'two_source': 1}


def test_committed_archive_accepts_nothing_without_two_sources_and_names_no_unresolved_team():
    cfp = json.loads(brh.CFP_OUT.read_text())
    assert [int(s) for s in cfp['seasons']] == list(range(2014, 2026))
    for season in cfp['seasons'].values():
        for release in season['releases']:
            assert ('rows' in release) == (release['status'] == 'two_source')
            if release['status'] == 'two_source':
                assert [r['rank'] for r in release['rows']] == list(range(1, 26))
                assert all(r['team'] for r in release['rows'])
    assert 'No release is labelled officially confirmed' in cfp['policy'] and 'independence is not established' in cfp['independence']
    if not cfp['sources'][-1]['collegefootballdata_seasons_acquired']:
        assert set(cfp['summary']) <= {'single_source', 'duplicate_label'}
        assert cfp['seasons']['2014']['releases'][0]['unresolved_team_ids'] == ['151']   # unknown stays unknown


def test_reconciliation_never_modifies_the_verified_weekly_archive():
    before = hashlib.sha256(brh.WEEKLY.read_bytes()).hexdigest()
    recon = brh.build_reconciliation({})
    assert hashlib.sha256(brh.WEEKLY.read_bytes()).hexdigest() == before
    assert recon['summary'] == {'awaiting_reconciliation': len(recon['items'])}
    gaps = {(i['season'], i['poll'], i['label']): i for i in recon['items']}
    assert gaps[(2020, 'AP', 'December 20')]['archive_status'] == 'single_source_cpa'
    assert gaps[(2020, 'Coaches', 'December 20')]['archive_status'] == 'missing'
    assert gaps[(2018, 'Coaches', 'October 28')]['excluded'] == ['Georgia']
    assert all('collegefootballdata_ranks' not in i for i in recon['items'])
    committed = json.loads(brh.RECON_OUT.read_text())
    assert len(committed['items']) == len(recon['items'])


@pytest.mark.parametrize('when', [BEFORE])
def test_cli_acquires_nothing_before_selection_sunday(when, monkeypatch, capsys):
    class Clock(datetime):
        @classmethod
        def now(cls, tz=None):
            return when
    monkeypatch.setattr(rh, 'datetime', Clock)
    assert rh.main(['acquire']) == 0
    assert '"granted": []' in capsys.readouterr().out
