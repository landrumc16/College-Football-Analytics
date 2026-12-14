"""Research knowledge publication: independently reviewed findings from the research journal become application
knowledge without a software release.

    python -m cfb_analytics.research_publication build --journal DIR [--out web/public/research-knowledge.json]

The autonomous desks commit findings to the ``research/journal`` branch (research/autonomous/). This module is the
gate between that journal and the application. It publishes nothing unless every check passes:

1. The journal's governance directory (constitution, protocol, limits, checker) is byte-identical to the tree the
   owner approved in operations/research-publication.json. A journal with changed standards publishes nothing.
2. Only findings with status ``independently_reviewed`` or ``reviewed_with_qualifications`` are eligible. Each must
   have a review file by a different session than the researcher's, and must still pass the governance checker.
3. Within a finding, rejected and unverified claims are dropped. Open questions, disputed claims, patterns in the data
   and documented facts are labelled as such, never merged into one kind of statement.
4. Quarantined findings are listed as withdrawn, with the reason, so a correction is visible rather than silent.

The output is data only (web/public/research-knowledge.json), served through the existing fast data lane after the
publishing workflow commits it. Application code, prediction methodology and forecasts are unaffected: the published
knowledge is descriptive and is never an input to any model.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CONFIG = ROOT / 'operations' / 'research-publication.json'
OUT = ROOT / 'web' / 'public' / 'research-knowledge.json'
GOVERNANCE = 'research/autonomous/governance'
ELIGIBLE = {'independently_reviewed': 'Independently reviewed', 'reviewed_with_qualifications': 'Reviewed with qualifications'}
KIND_LABEL = {'statistical_inference': 'Pattern in the data', 'historical_fact': 'Documented', 'contemporary_fact': 'Current fact',
              'reconstructed_forecast': 'Reconstructed forecast', 'hypothetical': 'Hypothetical', 'unresolved_hypothesis': 'Open question'}
PILLAR_CATEGORY = {'teams': 'identity', 'personnel': 'personnel', 'coaching': 'coaching', 'schemes': 'identity', 'competition': 'matchup',
                   'history': 'history', 'matchups': 'matchup', 'accountability': 'accountability'}
CATEGORIES = ('identity', 'offense', 'defense', 'coaching', 'personnel', 'evolution', 'trajectory', 'matchup', 'history', 'accountability')
ALIASES = {'Miami': 'Miami (FL)', 'Miami (FL)': 'Miami (FL)', 'App State': 'Appalachian State', 'UL Monroe': 'ULM'}


class PublicationRefused(Exception):
    pass


def _git(journal, *args):
    return subprocess.run(['git', *args], cwd=journal, capture_output=True, text=True, check=True).stdout.strip()


def _checker(journal):
    spec = importlib.util.spec_from_file_location('journal_cycle', Path(journal) / GOVERNANCE / 'cycle.py')
    module = importlib.util.module_from_spec(spec)
    previous, sys.dont_write_bytecode = sys.dont_write_bytecode, True   # never write into the governance directory
    try:
        spec.loader.exec_module(module)
    finally:
        sys.dont_write_bytecode = previous
    return module


def fbs_teams(season='2026'):
    names = json.loads((ROOT / 'research/v8/fbs-membership.json').read_text())[season]
    return sorted(names, key=len, reverse=True)


def detect_teams(text, teams):
    """FBS schools named in a passage, longest names first so 'Texas Tech' is not also read as 'Texas'."""
    found, rest = [], text or ''
    for name in teams:
        pattern = re.compile(r'(?<![A-Za-z])' + re.escape(name) + r'(?![A-Za-z])')
        if pattern.search(rest):
            found.append(ALIASES.get(name, name))
            rest = pattern.sub(' ', rest)
    return sorted(set(found))


def _sentences(text, n):
    parts = re.split(r'(?<=[.!?])\s+(?=[A-Z])', (text or '').strip())
    return ' '.join(parts[:n]).strip()


def _period(period):
    if isinstance(period, dict):
        lo = period.get('from') or period.get('start') or period.get('season')
        hi = period.get('to') or period.get('end') or period.get('season')
        if period.get('as_of'):
            return f"as of {period['as_of']}"
        if lo and hi and str(lo) != str(hi):
            return f'{lo}–{hi} seasons'
        if lo:
            return f'{lo} season'
    return str(period) if period else 'period not stated'


def _clip(text, limit):
    """Shorten at a word boundary with an ellipsis; never cut a word or number in half."""
    text = ' '.join(str(text or '').split())
    if len(text) <= limit:
        return text
    return text[:limit - 1].rsplit(' ', 1)[0].rstrip(',;:') + '…'


def note(rec, review, teams_list, journal_commit, repo):
    claims, note_teams = [], set()
    for c in rec.get('claims') or []:
        if c.get('status') in ('rejected', 'unverified'):
            continue
        label = 'Disputed' if c.get('status') == 'contested' else KIND_LABEL.get(c.get('kind'), 'Finding')
        t = detect_teams(c.get('text'), teams_list)
        note_teams.update(t)
        claims.append({'text': c.get('text'), 'label': label, 'period': _period(c.get('period')), 'teams': t,
                       'evidence': sorted({e.get('label') for e in c.get('evidence') or [] if e.get('label')})})
    pub = rec.get('publication') or {}
    categories = [c for c in pub.get('categories') or [] if c in CATEGORIES] or [PILLAR_CATEGORY.get(rec.get('pillar'), 'identity')]
    if pub.get('teams'):
        note_teams = {ALIASES.get(t, t) for t in pub['teams'] if t in teams_list or ALIASES.get(t) in teams_list}
    qualifications = [review.get('notes')] + list(review.get('corrections') or []) if review.get('outcome') == 'qualified' else []
    path = f"research/autonomous/cycles/{rec['cycle_id']}.json"
    return {
        'id': rec['cycle_id'], 'headline': _clip(pub.get('headline') or rec.get('question') or _sentences(rec.get('summary'), 1), 180),
        'summary': pub.get('summary') or _sentences(rec.get('summary'), 2), 'question': rec.get('question'),
        'categories': categories, 'teams': sorted(note_teams), 'scope': 'team' if note_teams else 'league',
        'period': _period(rec.get('period')), 'finished_at': rec.get('finished_at'), 'verdict': rec.get('verdict'),
        'confidence': rec.get('confidence'), 'verification': ELIGIBLE[rec['status']],
        'reviewed_at': review.get('reviewed_at'), 'qualifications': [q for q in qualifications if q],
        'claims': claims, 'method': rec.get('method'), 'limitations': list(rec.get('evidence_against') or []),
        'open_questions': list(rec.get('unresolved') or []),
        'record_url': f'https://github.com/{repo}/blob/{journal_commit}/{path}',
        'version': len(rec.get('review_history') or []) or 1}


def build(journal, config=None, now=None):
    journal = Path(journal)
    config = config or json.loads(CONFIG.read_text())
    tree = _git(journal, 'rev-parse', f'HEAD:{GOVERNANCE}')
    if tree != config['approved_governance_tree']:
        raise PublicationRefused(f'journal governance tree {tree} is not the owner-approved {config["approved_governance_tree"]}')
    if _git(journal, 'status', '--porcelain', '--', GOVERNANCE):
        raise PublicationRefused('journal governance has uncommitted changes')
    commit = _git(journal, 'rev-parse', 'HEAD')
    checker = _checker(journal)
    base = journal / 'research/autonomous'
    teams_list = fbs_teams()
    notes, withdrawn, held = [], [], []
    for path in sorted((base / 'cycles').glob('C-*.json')):
        rec = json.loads(path.read_text())
        cid = rec.get('cycle_id')
        if rec.get('status') == 'quarantined':
            q = base / 'quarantine' / f'{cid}.json'
            reason = json.loads(q.read_text()).get('corrections') if q.is_file() else None
            withdrawn.append({'id': cid, 'question': rec.get('question'), 'reason': reason or 'Rejected on independent review'})
            continue
        if rec.get('status') not in ELIGIBLE:
            held.append({'id': cid, 'reason': f"awaiting independent review ({rec.get('status')})"})
            continue
        review_path = base / 'reviews' / f'R-{cid}.json'
        review = json.loads(review_path.read_text()) if review_path.is_file() else None
        if not review or not review.get('reviewer_session') or review.get('reviewer_session') == rec.get('researcher_session'):
            held.append({'id': cid, 'reason': 'no review by a different session'})
            continue
        problems = checker.check(json.loads(path.read_text()), root=journal)
        if problems:
            held.append({'id': cid, 'reason': 'fails the governance checker: ' + problems[0]})
            continue
        if rec.get('verdict') in ('rejected', 'redirected'):
            continue
        notes.append(note(rec, review, teams_list, commit, config['repository']))
    notes.sort(key=lambda n: n.get('finished_at') or '', reverse=True)
    return {'schema_version': 1, 'generated_at': (now or datetime.now(timezone.utc)).isoformat(),
            'journal_commit': commit, 'governance_tree': tree, 'notes': notes, 'withdrawn': withdrawn, 'held': held,
            'policy': 'Only findings independently reviewed by a different research session are shown. Patterns in the '
                      'data describe the stated period and are not inputs to predictions.'}


def same_content(a, b):
    strip = lambda d: {k: v for k, v in d.items() if k != 'generated_at'}
    return strip(a) == strip(b)


def main(argv=None):
    ap = argparse.ArgumentParser(prog='research_publication')
    sub = ap.add_subparsers(dest='cmd', required=True)
    b = sub.add_parser('build')
    b.add_argument('--journal', required=True)
    b.add_argument('--out', default=str(OUT))
    args = ap.parse_args(argv)
    try:
        doc = build(args.journal)
    except PublicationRefused as error:
        print(f'Publication refused: {error}', file=sys.stderr)
        return 2
    out = Path(args.out)
    if out.is_file() and same_content(json.loads(out.read_text()), doc):
        print('No knowledge changes')
        return 0
    out.write_text(json.dumps(doc, indent=1, ensure_ascii=False) + '\n')
    print(f"Published {len(doc['notes'])} reviewed findings, {len(doc['withdrawn'])} withdrawn, {len(doc['held'])} held")
    return 0


if __name__ == '__main__':
    sys.exit(main())
