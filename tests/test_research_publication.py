"""Research knowledge publication gate: only independently reviewed findings under owner-approved governance reach
the application, labelled by what kind of statement they are."""
import json
import subprocess

import pytest

from cfb_analytics import research_publication as P

CHECKER = '''
def check(rec, root=None):
    return ["planted failure"] if rec.get("fail_check") else []
'''


def _git(d, *a):
    return subprocess.run(['git', *a], cwd=d, capture_output=True, text=True, check=True).stdout.strip()


def _journal(tmp_path, cycles, reviews=(), quarantine=()):
    j = tmp_path / 'journal'
    gov = j / P.GOVERNANCE
    gov.mkdir(parents=True)
    (gov / 'cycle.py').write_text(CHECKER)
    base = j / 'research/autonomous'
    for name in ('cycles', 'reviews', 'quarantine'):
        (base / name).mkdir(parents=True, exist_ok=True)
    for c in cycles:
        (base / 'cycles' / f"{c['cycle_id']}.json").write_text(json.dumps(c))
    for r in reviews:
        (base / 'reviews' / f"R-{r['cycle_id']}.json").write_text(json.dumps(r))
    for q in quarantine:
        (base / 'quarantine' / f"{q['cycle_id']}.json").write_text(json.dumps(q))
    _git(j, 'init', '-q')
    _git(j, 'add', '.')
    _git(j, '-c', 'user.name=t', '-c', 'user.email=t@t', 'commit', '-q', '-m', 'journal')
    config = {'repository': 'o/r', 'approved_governance_tree': _git(j, 'rev-parse', f'HEAD:{P.GOVERNANCE}')}
    return j, config


def cycle(cid, status='independently_reviewed', session='cse_A', **kw):
    rec = {'cycle_id': cid, 'status': status, 'researcher_session': session, 'question': f'Question {cid}',
           'pillar': 'teams', 'verdict': 'mixed', 'confidence': 'moderate', 'finished_at': f'2026-12-14T0{cid[-1]}:00:00+00:00',
           'summary': 'Close-game run share is a durable trait. Most single-season change is noise. Extra detail.',
           'period': {'start': 2016, 'end': 2024}, 'evidence_against': ['Noise model assumes independent games'],
           'unresolved': ['Possession-level game state is unknown'],
           'claims': [{'text': 'Iowa close-game run share fell 14.8 points, within noise', 'kind': 'statistical_inference',
                       'period': {'season': 2026}, 'evidence': [{'label': 'D'}]},
                      {'text': 'Texas Tech prefers the run in close games', 'kind': 'unresolved_hypothesis',
                       'period': {'season': 2026}, 'evidence': [{'label': 'I'}]},
                      {'text': 'A fabricated claim', 'kind': 'historical_fact', 'status': 'rejected', 'period': {'season': 2019}, 'evidence': []},
                      {'text': 'Texas hired a coordinator in 2025', 'kind': 'historical_fact', 'status': 'contested',
                       'period': {'season': 2025}, 'evidence': [{'label': 'V'}, {'label': 'V', 'stance': 'against'}]}]}
    rec.update(kw)
    return rec


def review(cid, session='cse_B', outcome='upheld', **kw):
    return {'cycle_id': cid, 'reviewer_session': session, 'outcome': outcome, 'checks': ['re-ran'],
            'reviewed_at': '2026-12-14T05:00:00+00:00', **kw}


def test_only_independently_reviewed_findings_are_published(tmp_path):
    j, config = _journal(tmp_path,
                         [cycle('C-1'), cycle('C-2', status='researcher_finding'), cycle('C-3'), cycle('C-4', fail_check=True),
                          cycle('C-5', status='reviewed_with_qualifications'), cycle('C-6', status='quarantined')],
                         [review('C-1'), review('C-3', session='cse_A'), review('C-4'),
                          review('C-5', outcome='qualified', notes='Sample is small', corrections=['Say "suggests"'])],
                         [{'cycle_id': 'C-6', 'corrections': ['Figure did not reproduce']}])
    doc = P.build(j, config)
    assert [n['id'] for n in doc['notes']] == ['C-5', 'C-1']
    held = {h['id']: h['reason'] for h in doc['held']}
    assert 'awaiting independent review' in held['C-2']
    assert 'different session' in held['C-3']          # self-review never publishes
    assert 'governance checker' in held['C-4']
    assert doc['withdrawn'] == [{'id': 'C-6', 'question': 'Question C-6', 'reason': ['Figure did not reproduce']}]
    qualified = doc['notes'][0]
    assert qualified['verification'] == 'Reviewed with qualifications'
    assert qualified['qualifications'] == ['Sample is small', 'Say "suggests"']


def test_claims_are_labelled_and_rejected_claims_dropped(tmp_path):
    j, config = _journal(tmp_path, [cycle('C-1')], [review('C-1')])
    n = P.build(j, config)['notes'][0]
    labels = {c['text']: c['label'] for c in n['claims']}
    assert 'A fabricated claim' not in labels
    assert labels['Iowa close-game run share fell 14.8 points, within noise'] == 'Pattern in the data'
    assert labels['Texas Tech prefers the run in close games'] == 'Open question'
    assert labels['Texas hired a coordinator in 2025'] == 'Disputed'
    assert n['teams'] == ['Iowa', 'Texas', 'Texas Tech']
    tt = next(c for c in n['claims'] if c['text'].startswith('Texas Tech'))
    assert tt['teams'] == ['Texas Tech']                # 'Texas Tech' is not also read as 'Texas'
    # Without a plain-language publication headline, the study's own question leads and the summary answers it.
    assert n['headline'] == 'Question C-1' and n['summary'].startswith('Close-game run share is a durable trait.')
    assert n['period'] == '2016–2024 seasons' and n['open_questions'] and n['limitations']
    assert n['record_url'].startswith('https://github.com/o/r/blob/')


def test_changed_governance_publishes_nothing(tmp_path):
    j, config = _journal(tmp_path, [cycle('C-1')], [review('C-1')])
    config['approved_governance_tree'] = '0' * 40
    with pytest.raises(P.PublicationRefused):
        P.build(j, config)
    j2, config2 = _journal(tmp_path / 'b', [cycle('C-1')], [review('C-1')])
    (j2 / P.GOVERNANCE / 'cycle.py').write_text(CHECKER + '\n# loosened\n')
    with pytest.raises(P.PublicationRefused):
        P.build(j2, config2)


def test_unchanged_knowledge_is_not_republished(tmp_path):
    j, config = _journal(tmp_path, [cycle('C-1')], [review('C-1')])
    a, b = P.build(j, config), P.build(j, config)
    assert P.same_content(a, b)


def test_published_file_is_on_the_fast_data_lane_with_a_contract():
    from cfb_analytics import contracts, fast_publish
    assert fast_publish.SERVED['web/public/research-knowledge.json'] == 'research-knowledge.json'
    assert fast_publish.VALIDATED_COMMITS.match('Publish reviewed research knowledge')
    assert fast_publish.classify(['web/public/research-knowledge.json']) == 'fast'
    contract = contracts.for_site('research-knowledge.json')
    assert {'schema_version', 'notes', 'journal_commit', 'governance_tree'} <= set(contract['required'])


def test_long_headlines_are_shortened_at_a_word_boundary():
    clipped = P._clip('Under an unchanged head coach about 63% of a change is what sampling noise would produce', 60)
    assert clipped.endswith('…') and len(clipped) <= 60
    assert clipped == 'Under an unchanged head coach about 63% of a change is…'
    assert P._clip('Short headline.', 60) == 'Short headline.'


def test_rejected_premises_and_redirected_questions_are_not_published(tmp_path):
    # A question whose premise failed grounding (a game that never happened) or that falls outside college football is
    # not knowledge, even after independent review: its question must never reach fans as a headline.
    j, config = _journal(tmp_path, [cycle('C-1', verdict='rejected', claims=[]), cycle('C-2', verdict='redirected', claims=[]),
                                    cycle('C-3')], [review('C-1'), review('C-2'), review('C-3')])
    assert [n['id'] for n in P.build(j, config)['notes']] == ['C-3']
