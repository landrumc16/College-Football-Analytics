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
    doc = P.build(j, config)
    assert [n['id'] for n in doc['notes']] == ['C-3']
    # A redirected question is never reviewed, so it must not sit in the "awaiting review" count either.
    j2, config2 = _journal(tmp_path / 'b', [cycle('C-1', status='researcher_finding', verdict='redirected', claims=[])])
    assert P.build(j2, config2)['held'] == []


def _add_review(j, name, rev):
    """A later (challenge) review, filed as R-<id>.<n>.json beside the original, as cycle.py review does."""
    (j / 'research/autonomous/reviews' / f'{name}.json').write_text(json.dumps(rev))
    _git(j, 'add', '.')
    _git(j, '-c', 'user.name=t', '-c', 'user.email=t@t', 'commit', '-q', '-m', name)


PUB = {'headline': 'Run-heavy coaches mostly stay run-heavy in close games', 'categories': ['coaching'],
       'summary': 'Across 2016–2024, a coach’s close-game run share in one season moderately predicts the next.'}


@pytest.mark.parametrize('check, expected', [(None, 'Question C-1'), ('withheld', 'Question C-1'),
                                             ('approved', PUB['headline']), ('revised', 'Reviewer wording')])
def test_plain_language_text_appears_only_as_the_latest_review_cleared_it(tmp_path, check, expected):
    extra = {} if check is None else {'publication_check': check}
    if check == 'revised':
        extra['publication'] = dict(PUB, headline='Reviewer wording')
    j, config = _journal(tmp_path, [cycle('C-1', publication=PUB, method='Season-pair correlation')], [review('C-1', **extra)])
    n = P.build(j, config)['notes'][0]
    assert n['headline'] == expected
    # The original question, method, findings and limitations are published unchanged whatever the headline says.
    assert n['question'] == 'Question C-1' and n['method'] == 'Season-pair correlation'
    assert n['limitations'] == ['Noise model assumes independent games'] and len(n['claims']) == 3
    if check in (None, 'withheld'):
        assert n['summary'].startswith('Close-game run share is a durable trait.') and n['categories'] == ['identity']


def test_a_later_challenge_review_decides_and_both_versions_are_kept(tmp_path):
    history = [{'review': 'R-C-1', 'outcome': 'upheld'}, {'review': 'R-C-1.2', 'outcome': 'qualified'}]
    j, config = _journal(tmp_path, [cycle('C-1', status='reviewed_with_qualifications', review_history=history)],
                         [review('C-1')])
    _add_review(j, 'R-C-1.2', review('C-1', session='cse_C', outcome='qualified', notes='Only 9 transitions'))
    n = P.build(j, config)['notes'][0]
    assert n['qualifications'] == ['Only 9 transitions'] and n['version'] == 2
    assert (j / 'research/autonomous/reviews/R-C-1.json').is_file()   # the earlier review is preserved
    # A published finding later rejected on challenge is withdrawn with the correction, not silently dropped.
    j2, config2 = _journal(tmp_path / 'b', [cycle('C-1', status='quarantined')], [review('C-1')],
                           [{'cycle_id': 'C-1', 'corrections': ['Figure did not reproduce']}])
    doc = P.build(j2, config2)
    assert doc['notes'] == [] and doc['withdrawn'][0]['reason'] == ['Figure did not reproduce']


def test_a_latest_review_that_rejects_or_is_missing_holds_the_finding(tmp_path):
    history = [{'review': 'R-C-1', 'outcome': 'upheld'}, {'review': 'R-C-1.2', 'outcome': 'rejected'}]
    j, config = _journal(tmp_path, [cycle('C-1', review_history=history),
                                    cycle('C-2', review_history=[{'review': 'R-C-2.2'}]),
                                    cycle('C-3', review_history=[{'review': '../../cycles/C-3'}])],
                         [review('C-1'), review('C-2'), review('C-3')])
    _add_review(j, 'R-C-1.2', review('C-1', session='cse_C', outcome='rejected'))
    doc = P.build(j, config)
    held = {h['id']: h['reason'] for h in doc['held']}
    assert doc['notes'] == [] and 'rejected' in held['C-1']
    assert 'different session' in held['C-2'] and 'different session' in held['C-3']   # never guessed, never path-escaped


def test_malformed_or_mismatched_records_are_held_and_the_rest_publish(tmp_path):
    j, config = _journal(tmp_path, [cycle('C-1'), cycle('C-2'), cycle('C-3')], [review('C-1'), review('C-3')])
    cycles = j / 'research/autonomous/cycles'
    (cycles / 'C-2.json').write_text('{"cycle_id": "C-2", "status": ')          # truncated write
    (cycles / 'C-4.json').write_text(json.dumps(cycle('C-9')))                   # name does not match content
    (j / 'research/autonomous/reviews/R-C-3.json').write_text('[]')              # malformed review
    _git(j, 'add', '.')
    _git(j, '-c', 'user.name=t', '-c', 'user.email=t@t', 'commit', '-q', '-m', 'damage')
    doc = P.build(j, config)
    assert [n['id'] for n in doc['notes']] == ['C-1']
    held = {h['id']: h['reason'] for h in doc['held']}
    assert set(held) == {'C-2', 'C-3', 'C-4'} and 'unreadable' in held['C-2'] and 'different session' in held['C-3']


def test_interrupted_or_refused_publication_keeps_the_previous_file(tmp_path, monkeypatch):
    j, config = _journal(tmp_path, [cycle('C-1')], [review('C-1')])
    out = tmp_path / 'research-knowledge.json'
    out.write_text('{"schema_version": 1, "notes": ["previous"]}\n')
    previous = out.read_text()
    monkeypatch.setattr(P, 'CONFIG', tmp_path / 'config.json')
    (tmp_path / 'config.json').write_text(json.dumps(dict(config, approved_governance_tree='0' * 40)))
    assert P.main(['build', '--journal', str(j), '--out', str(out)]) == 2 and out.read_text() == previous
    (tmp_path / 'config.json').write_text(json.dumps(config))
    real_replace = type(out).replace
    monkeypatch.setattr(type(out), 'replace', lambda self, target: (_ for _ in ()).throw(OSError('disk full')))
    with pytest.raises(OSError):
        P.main(['build', '--journal', str(j), '--out', str(out)])
    assert out.read_text() == previous                                           # interrupted: previous version intact
    monkeypatch.setattr(type(out), 'replace', real_replace)
    (tmp_path / 'research-knowledge.json').write_text('not json')               # stale or corrupted output recovers
    assert P.main(['build', '--journal', str(j), '--out', str(out)]) == 0
    assert [n['id'] for n in json.loads(out.read_text())['notes']] == ['C-1']


def test_publication_cannot_touch_prediction_ranking_or_rating_code(tmp_path, monkeypatch):
    """The permission boundary, not the researchers' instructions: the workflow stages exactly one data file, the
    module writes only its output path, and the published knowledge is not read by any model module."""
    import re
    from pathlib import Path
    root = Path(P.__file__).resolve().parents[2]
    workflow = (root / '.github/workflows/research-publication.yml').read_text()
    assert re.findall(r'git add (\S+)', workflow) == ['web/public/research-knowledge.json']
    assert 'git add -A' not in workflow and 'git add .' not in workflow and 'git commit -a' not in workflow
    j, config = _journal(tmp_path, [cycle('C-1')], [review('C-1')])
    monkeypatch.setattr(P, 'CONFIG', tmp_path / 'config.json')
    (tmp_path / 'config.json').write_text(json.dumps(config))
    before = _git(root, 'status', '--porcelain')
    assert P.main(['build', '--journal', str(j), '--out', str(tmp_path / 'out.json')]) == 0
    assert _git(root, 'status', '--porcelain') == before
    for module in ('model.py', 'pipeline.py', 'predictions.py', 'rankings.py', 'ratings.py'):
        path = root / 'src/cfb_analytics' / module
        if path.is_file():
            assert 'research-knowledge' not in path.read_text() and 'research_publication' not in path.read_text()


def test_a_withdrawn_finding_cannot_return_through_a_later_review(tmp_path):
    # The pinned governance lets a different session review any finding again; a quarantine record still wins.
    j, config = _journal(tmp_path, [cycle('C-1', status='independently_reviewed')], [review('C-1', session='cse_C')],
                         [{'cycle_id': 'C-1', 'corrections': ['Figure did not reproduce']}])
    doc = P.build(j, config)
    assert doc['notes'] == [] and doc['withdrawn'][0]['id'] == 'C-1'


def test_poll_chain_starts_the_knowledge_gate_without_relying_on_cron():
    """GitHub cron can be hours late, so the self-dispatching poll chain also starts the gate, after its own deploy
    and watcher steps, never failing the poll run."""
    from pathlib import Path
    root = Path(P.__file__).resolve().parents[2]
    polls = (root / '.github/workflows/refresh-polls.yml').read_text()
    step = polls[polls.index('- name: Start the reviewed research knowledge gate'):]
    assert 'gh workflow run research-publication.yml --ref main' in step
    assert 'continue-on-error: true' in step and "github.ref == 'refs/heads/main'" in step
    assert polls.index('cfb_analytics.watch_keeper') < polls.index('Start the reviewed research knowledge gate')
    gate = (root / '.github/workflows/research-publication.yml').read_text()
    assert 'workflow_dispatch' in gate and 'group: research-publication' in gate and 'cancel-in-progress: false' in gate


def _with_settings(tmp_path, text='{"permissions": {"deny": ["mcp__claude-code-remote"]}}'):
    import hashlib
    j, config = _journal(tmp_path, [cycle('C-1')], [review('C-1')])
    (j / '.claude').mkdir()
    (j / P.SETTINGS).write_text(text)
    _git(j, 'add', '.')
    _git(j, '-c', 'user.name=t', '-c', 'user.email=t@t', 'commit', '-q', '-m', 'settings')
    config['approved_settings_sha256'] = hashlib.sha256(text.encode()).hexdigest()
    return j, config


def test_changed_or_missing_session_settings_publish_nothing(tmp_path):
    """A research session can lift its own deny rules (the change applies at once), so the gate detects any change to
    the approved settings file and publishes nothing; it cannot prevent the change."""
    j, config = _with_settings(tmp_path)
    assert len(P.build(j, config)['notes']) == 1
    (j / P.SETTINGS).write_text('{"permissions": {"deny": []}}')                       # uncommitted edit
    with pytest.raises(P.PublicationRefused, match='settings'):
        P.build(j, config)
    _git(j, '-c', 'user.name=t', '-c', 'user.email=t@t', 'commit', '-qam', 'loosen')     # committed edit
    with pytest.raises(P.PublicationRefused, match='not the owner-approved'):
        P.build(j, config)
    (j / P.SETTINGS).unlink()
    _git(j, '-c', 'user.name=t', '-c', 'user.email=t@t', 'commit', '-qam', 'remove')    # removed
    with pytest.raises(P.PublicationRefused, match='missing'):
        P.build(j, config)


def test_records_link_to_the_research_repository(tmp_path):
    j, config = _with_settings(tmp_path)
    config['journal_repository'] = 'o/journal'
    assert P.build(j, config)['notes'][0]['record_url'].startswith('https://github.com/o/journal/blob/')


def test_gate_reads_the_configured_journal_anonymously_and_lays_production_inputs_under_it():
    from pathlib import Path
    root = Path(P.__file__).resolve().parents[2]
    config = json.loads((root / 'operations/research-publication.json').read_text())
    assert config['journal_repository'] != config['repository'] and config['journal_branch']
    assert len(config['approved_settings_sha256']) == 64 and len(config['approved_governance_commit']) == 40
    gate = (root / '.github/workflows/research-publication.yml').read_text()
    step = gate[gate.index('- name: Read the research journal'):gate.index('- name: Build the reviewed knowledge file')]
    assert 'journal_repository' in step and 'credential.helper=' in step and 'https://github.com/$repo' in step
    assert 'tar -x --skip-old-files' in step and '--untracked-files=no' in step
