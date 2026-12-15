"""Research knowledge publication: independently reviewed findings from the research journal become application
knowledge without a software release.

    python -m cfb_analytics.research_publication build --journal DIR [--out web/public/research-knowledge.json]

The autonomous desks commit findings to the ``research/journal`` branch (research/autonomous/). This module is the
gate between that journal and the application. It publishes nothing unless every check passes:

1. The journal's governance directory (constitution, protocol, limits, checker) is byte-identical to the tree the
   owner approved in operations/research-publication.json, and, when the owner pinned one, the journal's
   .claude/settings.json has the approved SHA-256. A journal with changed standards or session settings publishes
   nothing.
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
import hashlib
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
SETTINGS = '.claude/settings.json'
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


def publication_text(rec, review):
    """The plain-language headline and summary, only as the latest independent review cleared them: 'approved' uses
    the researcher's wording, 'revised' the reviewer's; anything else (withheld, never checked) falls back to the
    original question and summary. The question, method, evidence and limitations are always published unchanged."""
    check = review.get('publication_check')
    if check == 'revised':
        return review.get('publication') or {}
    if check == 'approved':
        return rec.get('publication') or {}
    return {}


def latest_review(base, rec):
    """The review that decides publication: the latest one in the finding's review history (a challenge can replace
    an earlier verdict), or the single original review for findings filed before review history existed."""
    cid = rec.get('cycle_id')
    history = [h for h in rec.get('review_history') or [] if isinstance(h, dict) and h.get('review')]
    name = history[-1]['review'] if history else f'R-{cid}'
    path = base / 'reviews' / f'{name}.json'
    if not re.fullmatch(r'R-[A-Za-z0-9_-]+(\.[0-9]+)?', name) or not path.is_file():
        return None
    return _read(path)


def _read(path):
    """JSON from the journal, or None when it is missing or malformed (the finding is then held, never guessed)."""
    try:
        data = json.loads(Path(path).read_text())
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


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
    pub = publication_text(rec, review)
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
    pinned = config.get('approved_settings_sha256')
    if pinned:
        # Detection, not prevention: a research session can edit its own settings and the change applies at once, so a
        # journal whose session settings differ from the approved file publishes nothing until the owner reviews it.
        settings = journal / SETTINGS
        if not settings.is_file() or _git(journal, 'status', '--porcelain', '--', SETTINGS):
            raise PublicationRefused('journal session settings are missing or have uncommitted changes')
        digest = hashlib.sha256(settings.read_bytes()).hexdigest()
        if digest != pinned:
            raise PublicationRefused(f'journal session settings {digest} are not the owner-approved {pinned}')
    commit = _git(journal, 'rev-parse', 'HEAD')
    checker = _checker(journal)
    base = journal / 'research/autonomous'
    teams_list = fbs_teams()
    notes, withdrawn, held = [], [], []
    for path in sorted((base / 'cycles').glob('C-*.json')):
        rec = _read(path)
        if rec is None or rec.get('cycle_id') != path.stem:
            held.append({'id': path.stem, 'reason': 'record is unreadable or does not match its file name'})
            continue
        cid = rec['cycle_id']
        # A withdrawn finding stays withdrawn: a quarantine record outranks any later status change, so a finding
        # rejected on review cannot return to the application through another review.
        if rec.get('status') == 'quarantined' or (base / 'quarantine' / f'{cid}.json').exists():
            q = _read(base / 'quarantine' / f'{cid}.json') or {}
            withdrawn.append({'id': cid, 'question': rec.get('question'),
                              'reason': q.get('corrections') or 'Rejected on independent review'})
            continue
        if rec.get('verdict') in ('rejected', 'redirected', 'suspended'):
            continue                                   # never published, so never counted as awaiting review
        if rec.get('status') not in ELIGIBLE:
            held.append({'id': cid, 'reason': f"awaiting independent review ({rec.get('status')})"})
            continue
        review = latest_review(base, rec)
        if not review or not review.get('reviewer_session') or review.get('reviewer_session') == rec.get('researcher_session'):
            held.append({'id': cid, 'reason': 'no review by a different session'})
            continue
        if review.get('outcome') not in ('upheld', 'qualified'):
            held.append({'id': cid, 'reason': f"latest review outcome is {review.get('outcome')!r}"})
            continue
        try:
            problems = checker.check(_read(path), root=journal)
        except Exception as error:   # a record the checker cannot evaluate is held, never published
            problems = [f'checker error: {type(error).__name__}']
        if problems:
            held.append({'id': cid, 'reason': 'fails the governance checker: ' + problems[0]})
            continue
        if rec.get('verdict') in ('rejected', 'redirected', 'suspended'):
            continue
        notes.append(note(rec, review, teams_list, commit, config.get('journal_repository') or config['repository']))
    notes.sort(key=lambda n: n.get('finished_at') or '', reverse=True)
    return {'schema_version': 1, 'generated_at': (now or datetime.now(timezone.utc)).isoformat(),
            'journal_commit': commit, 'governance_tree': tree, 'notes': notes, 'withdrawn': withdrawn, 'held': held,
            'policy': 'Only findings independently reviewed by a different research session are shown. Patterns in the '
                      'data describe the stated period and are not inputs to predictions.'}


def write_atomic(out, doc):
    """Write beside the target and rename over it, so an interrupted run leaves the previous publication intact."""
    out = Path(out)
    tmp = out.with_name(out.name + '.tmp')
    tmp.write_text(json.dumps(doc, indent=1, ensure_ascii=False) + '\n')
    json.loads(tmp.read_text())
    tmp.replace(out)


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
    if out.is_file() and same_content(_read(out) or {}, doc):
        print('No knowledge changes')
        return 0
    write_atomic(out, doc)
    print(f"Published {len(doc['notes'])} reviewed findings, {len(doc['withdrawn'])} withdrawn, {len(doc['held'])} held")
    return 0


if __name__ == '__main__':
    sys.exit(main())
