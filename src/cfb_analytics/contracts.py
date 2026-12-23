"""Unified data contracts for every JSON file the site serves (Version 10, V10-1.2).

  python -m cfb_analytics.contracts            # check every repository source against its contract (CI)

`operations/data-contracts.json` lists each served file (`site` path), its repository `source` (null when the build
generates it), its producer, and the fields it must carry. The same catalogue is used in CI, by the fast and rollback
lanes before a deployment (`fast_publish.overlay`), and by the live integrity audit (`integrity_audit`), so a truncated
or wrong file is refused everywhere by one definition.
"""
from __future__ import annotations

import fnmatch
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CATALOGUE = ROOT / 'operations' / 'data-contracts.json'


def load(path=CATALOGUE):
    return json.loads(Path(path).read_text())['contracts']


def for_site(site_path, contracts=None):
    """The contract for a served path (exact name first, then a directory pattern such as v7-team-lines/*.json)."""
    contracts = load() if contracts is None else contracts
    exact = [c for c in contracts if c['site'] == site_path]
    if exact:
        return exact[0]
    return next((c for c in contracts if '*' in c['site'] and fnmatch.fnmatch(site_path, c['site'])), None)


def for_source(source_path, contracts=None):
    contracts = load() if contracts is None else contracts
    exact = [c for c in contracts if c.get('source') == source_path]
    if exact:
        return exact[0]
    return next((c for c in contracts if c.get('source') and '*' in c['source'] and fnmatch.fnmatch(source_path, c['source'])), None)


def validate(doc, contract):
    """Errors (empty when the document satisfies the contract)."""
    if contract is None:
        return ['no contract for this file']
    if not isinstance(doc, (dict, list)) or not doc:
        return ['empty or not a JSON object/array']
    if not isinstance(doc, dict):
        return [] if not contract['required'] else ['expected a JSON object']
    return [f'missing required field {key!r}' for key in contract['required'] if key not in doc]


def validate_bytes(data, contract):
    try:
        doc = json.loads(data)
    except (ValueError, UnicodeDecodeError) as error:
        return [f'not valid JSON: {str(error)[:80]}']
    return validate(doc, contract)


def check_repository(root=ROOT, contracts=None):
    """Every repository source satisfies its contract, and every JSON file under web/public has a contract."""
    root, contracts = Path(root), load() if contracts is None else contracts
    errors = {}
    covered = set()
    for c in contracts:
        if not c.get('source'):
            continue
        paths = sorted(root / p for p in _served_files(root) if fnmatch.fnmatch(p, c['source'])) if '*' in c['source'] \
            else [root / c['source']]
        if c.get('optional') and not any(p.exists() for p in paths):
            continue  # written only by an automated release (e.g. the Records Room facts); absent until the first one
        if not paths or not all(p.exists() for p in paths):
            errors[c['source']] = ['source file missing']
            continue
        for p in paths:
            rel = str(p.relative_to(root))
            covered.add(rel)
            problems = validate_bytes(p.read_bytes(), c)
            if problems:
                errors[rel] = problems
    for rel in _served_files(root):
        if rel not in covered:
            errors[rel] = ['served JSON file without a data contract']
    return errors


def _served_files(root):
    """Tracked JSON files under web/public (local build leftovers that are not committed are never served)."""
    import subprocess
    try:
        out = subprocess.run(['git', 'ls-files', 'web/public'], cwd=root, capture_output=True, text=True, check=True).stdout
        tracked = [p for p in out.split() if p.endswith('.json')]
        if tracked:
            return sorted(tracked)
    except (OSError, subprocess.CalledProcessError):
        pass
    return sorted(str(p.relative_to(root)) for p in (Path(root) / 'web' / 'public').rglob('*.json'))


def main(argv=None):
    errors = check_repository()
    for path, problems in errors.items():
        print(f'{path}: ' + '; '.join(problems))
    print(f'data contracts: {len(load())} contracts, {len(errors)} problems')
    return 1 if errors else 0


if __name__ == '__main__':
    sys.exit(main())
