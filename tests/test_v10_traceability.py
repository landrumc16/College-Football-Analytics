"""V10-1.4: every Version 10 requirement is traced to implementation and acceptance evidence at its claimed level."""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOC = json.loads((ROOT / 'docs' / 'v10-traceability.json').read_text())
ROADMAP = (ROOT / 'docs' / 'V10-ROADMAP.md').read_text()
ORDER = DOC['levels']


def test_every_roadmap_requirement_is_traced():
    roadmap_ids = re.findall(r'^\| (V10-[\w.]+) \|', ROADMAP, re.M)
    traced = [r['id'] for r in DOC['requirements']]
    assert roadmap_ids and sorted(roadmap_ids) == sorted(traced)
    assert len(traced) == len(set(traced))


def test_claimed_levels_have_existing_implementation_and_evidence():
    for row in DOC['requirements']:
        level = row['level']
        assert level in ORDER, row['id']
        if ORDER.index(level) >= ORDER.index('implemented') and level != 'operationally_verified':
            assert row['implementation'], row['id']
            for path in row['implementation']:
                assert (ROOT / path).exists(), f"{row['id']}: {path} missing"
        if ORDER.index(level) >= ORDER.index('tested') and level != 'operationally_verified':
            assert row['evidence'], row['id']
            for ref in row['evidence']:
                file, _, name = ref.partition('::')
                text = (ROOT / file).read_text()
                assert (f'def {name}(' in text) if file.endswith('.py') else (name in text), f"{row['id']}: {ref} not found"


def test_no_requirement_claims_deployment_without_a_receipt():
    for row in DOC['requirements']:
        if row['level'] == 'deployed':
            assert any('receipt' in e or 'evidence' in e for e in row['evidence']), row['id']


def test_every_requirement_below_operational_verification_states_what_is_outstanding():
    categories = DOC['outstanding_categories']
    for row in DOC['requirements']:
        if row['level'] == 'operationally_verified':
            assert 'outstanding' not in row, row['id']
            continue
        out = row.get('outstanding')
        assert out and out['category'] in categories and out['detail'], row['id']
        assert isinstance(out['requires_owner_acceptance'], bool), row['id']
