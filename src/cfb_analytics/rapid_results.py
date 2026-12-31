"""Provider-neutral rapid finals, with durable reconciliation and no network access.

Adapters must supply canonical game IDs from the retained schedule. Source permission
is enforced at the inbox boundary; an URL alone never authorizes acquisition.
"""
import copy
import hashlib
import json
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from .v5_fast_updates_cli import publish
from .v5_fast_updates import _timestamp


def _bytes(value):
    return (json.dumps(value, sort_keys=True, indent=2) + '\n').encode()


STAT_KEYS = ('total_yards', 'passing_yards', 'rushing_yards', 'turnovers', 'first_downs')


def transition(state, observation, schedule, authorized_sources, *, authoritative=False):
    """Apply one observation, preserving history and allowing CFBD corrections.

    Provisional records are presentation-only; prediction models continue to consume
    confirmed canonical season data. CFBD verification does not pretend that CFBD
    and ESPN are independent sources.
    """
    row = copy.deepcopy(observation)
    if row.get('source') not in authorized_sources:
        raise ValueError('Source is not authorized')
    if authoritative and (authorized_sources[row['source']] != 'cfbd' or row['source'] != 'https://api.collegefootballdata.com/games'):
        raise ValueError('Authoritative reconciliation requires CFBD')
    if row.get('kind') != 'game_final':
        raise ValueError('Only game finals supported')
    observed = _timestamp(row.get('observed_at'))
    if _timestamp(row.get('published_at')) > observed:
        raise ValueError('Publication timestamp exceeds observation')
    expected = next((g for g in schedule if str(g['game_id']) == str(row.get('game_id'))), None)
    if expected is None or any(expected[k] != row.get(k) for k in ('home', 'away')):
        raise ValueError('Game identity does not match retained schedule')
    kickoff = expected.get('start_date')
    if kickoff and observed < _timestamp(kickoff):
        raise ValueError('Final observed before kickoff')
    under_review = any(str(e['game_id']) == str(row['game_id']) and (e.get('reconciliation') or {}).get('status') == CFBD_DISPUTE
                       for e in (state or {}).get('events', []))
    if expected.get('completed') and not authoritative and not under_review and any(expected.get(k) != row.get(k) for k in ('home_score', 'away_score')):
        raise ValueError('Secondary result conflicts with retained confirmed final')
    if row.get('home_score') == row.get('away_score'):
        raise ValueError('Final game cannot be tied')
    stats = row.get('basic_stats', {})
    if not isinstance(stats, dict) or any(side not in ('home', 'away') for side in stats):
        raise ValueError('Invalid basic statistics')
    for values in stats.values():
        if not isinstance(values, dict) or any(k not in STAT_KEYS or type(v) is not int or v < 0 for k, v in values.items()):
            raise ValueError('Invalid basic statistics')
    # Reuse the V5 validation and conservative upstream confirmation policy.
    checked = publish([row])
    out = copy.deepcopy(state or {'schema_version': 1, 'revision': 0, 'events': [], 'history': []})
    prior = next((e for e in out['events'] if str(e['game_id']) == str(row['game_id'])), None)
    identity = hashlib.sha256(_bytes({'row': row, 'authoritative': authoritative})).hexdigest()
    if any(h['id'] == identity for h in out['history']):
        return out
    if prior and _timestamp(row['observed_at']) < _timestamp(prior['observed_at']):
        raise ValueError('Refusing stale observation')
    changed = prior and (prior['home_score'], prior['away_score']) != (row['home_score'], row['away_score'])
    reviewed = False
    if prior and prior.get('verified_by') == INDEPENDENT and ((authoritative and changed) or under_review):
        # Owner direction (2026-12-30): CFBD is not assumed correct when it disagrees with an independently verified
        # final. The disagreement is kept as competing evidence; the shown score changes only once the sources agree.
        event, reviewed = review(prior, row, authoritative, stats), True
    elif prior and prior['model_ingestion_allowed'] and not authoritative:
        # A secondary feed cannot displace a verified final.
        status = 'disputed' if changed else prior['status']
        event = copy.deepcopy(prior)
        event['status'] = status
    else:
        # The retained schedule is published CFBD data. A secondary result for a game it already shows as final (equal
        # scores; a different score was rejected above) must not present an already-confirmed result as provisional.
        retained = bool(expected.get('completed')) and not authoritative
        status = ('corrected' if changed else 'confirmed') if authoritative or retained else checked['status']
        event = {k: row[k] for k in ('game_id', 'home', 'away', 'home_score', 'away_score', 'source', 'observed_at')}
        retained_stats = stats or (prior.get('basic_stats', {}) if prior and authoritative else {})
        event.update(status=status, basic_stats=retained_stats, statistics_verified=bool(stats) and authoritative, statistics_source=row['source'] if stats else prior.get('statistics_source', prior.get('source')) if prior else row['source'], verified_at=row['observed_at'] if authoritative or retained else None,
                     statistics_pending=not all(set(retained_stats.get(side, {})) >= {'total_yards', 'passing_yards', 'rushing_yards', 'turnovers', 'first_downs'} for side in ('home', 'away')), model_ingestion_allowed=authoritative or retained)
        if retained:
            # Verified when observed: the score matched the retained CFBD final at that moment. The site requires a
            # verification time for every confirmed result and rejects the whole feed without one.
            event['confirmed_by'] = 'retained CFBD schedule'
    if reviewed:
        pass                                              # a review step: its record is complete
    elif not event.get('model_ingestion_allowed'):
        confirmation = score_confirmation(row) or (prior.get('score_confirmation') if prior and not changed else None)
        if confirmation and event['status'] == 'provisional' and not changed:
            # A score that differs from one already shown is never confirmed in the same step (corroboration re-reads it).
            # Independent verification (owner direction, 2026-12-30): two independent official publishers stating the
            # same final for a game whose identity matched the retained schedule, observed after kickoff, with no
            # conflict, is an authoritative final score without CFBD. Statistics stay pending: CFBD supplies them
            # later and reconciles the score (a disagreement becomes 'corrected', with both scores kept).
            event.update(status='confirmed', score_confirmation=confirmation, verified_by=INDEPENDENT,
                         verified_at=confirmation['confirmed_at'], model_ingestion_allowed=True,
                         statistics_verified=False, reconciliation={'status': 'awaiting_cfbd_statistics'})
        else:
            event.pop('score_confirmation', None)
    elif authoritative and prior and prior.get('verified_by') == INDEPENDENT:
        # CFBD reconciliation of an independently verified final: keep the independent record and state the outcome.
        event['independent_verification'] = {k: prior[k] for k in ('home_score', 'away_score', 'verified_at', 'source')}
        event['independent_verification']['publishers'] = (prior.get('score_confirmation') or {}).get('publishers', [])
        event['reconciliation'] = {'status': 'cfbd_agreed', 'reconciled_at': row['observed_at']}
        event['verified_by'] = INDEPENDENT                # a later CFBD disagreement is reviewed, never applied
    elif authoritative and prior and prior.get('independent_verification'):
        event['independent_verification'] = prior['independent_verification']
        event['reconciliation'] = dict(prior.get('reconciliation') or {}, **({'status': 'cfbd_corrected'} if changed else {}))
        if prior.get('competing_evidence'):
            event['competing_evidence'] = prior['competing_evidence']
    out['events'] = [e for e in out['events'] if str(e['game_id']) != str(row['game_id'])] + [event]
    out['revision'] += 1
    out['history'].append({'id': identity, 'revision': out['revision'], 'observation': row, 'authoritative': authoritative, 'result': event})
    out['generated_at'] = row['observed_at']
    return out


INDEPENDENT = 'two_official_sources'
CFBD_DISPUTE = 'cfbd_disagrees_under_review'


def review(prior, row, authoritative, stats):
    """One step of a disagreement between CFBD and an independently verified final.

    The independently verified score stays shown, and every report is kept in ``competing_evidence``. The review closes
    only when the sources agree: CFBD reports the independent score (``cfbd_revised_to_independent``), or two official
    publishers report CFBD's score (``official_sources_agree_with_cfbd``, shown as corrected).
    """
    independent = prior.get('independent_verification') or {k: prior[k] for k in ('home_score', 'away_score', 'verified_at', 'source')}
    independent = dict(independent, publishers=independent.get('publishers') or (prior.get('score_confirmation') or {}).get('publishers', []))
    score = (row['home_score'], row['away_score'])
    confirmation = None if authoritative else score_confirmation(row)
    evidence = list(prior.get('competing_evidence') or []) + [dict(
        home_score=score[0], away_score=score[1], source='cfbd' if authoritative else 'official', url=row['source'],
        observed_at=row['observed_at'], **({} if authoritative else {'publishers': (confirmation or {}).get('publishers', [])}))]
    cfbd = [e for e in evidence if e['source'] == 'cfbd']
    opened = (prior.get('reconciliation') or {}).get('opened_at') or row['observed_at']
    event = copy.deepcopy(prior)
    event.update(independent_verification=independent, competing_evidence=evidence, observed_at=row['observed_at'])
    if authoritative and score == (independent['home_score'], independent['away_score']):
        retained = stats or prior.get('basic_stats', {})
        event.update(status='confirmed', model_ingestion_allowed=True, source=row['source'], verified_at=row['observed_at'],
                     basic_stats=retained, statistics_verified=bool(stats), statistics_source=row['source'] if stats else prior.get('statistics_source'),
                     statistics_pending=not all(set(retained.get(s, {})) >= set(STAT_KEYS) for s in ('home', 'away')),
                     reconciliation={'status': 'cfbd_revised_to_independent', 'opened_at': opened, 'resolved_at': row['observed_at']})
    elif confirmation and cfbd and score == (cfbd[-1]['home_score'], cfbd[-1]['away_score']):
        event.update(status='corrected', home_score=score[0], away_score=score[1], model_ingestion_allowed=True,
                     source=cfbd[-1]['url'], verified_at=row['observed_at'],
                     reconciliation={'status': 'official_sources_agree_with_cfbd', 'opened_at': opened, 'resolved_at': row['observed_at']})
    else:
        event.update(status='disputed', model_ingestion_allowed=False, home_score=independent['home_score'],
                     away_score=independent['away_score'], source=independent['source'], verified_at=independent['verified_at'],
                     reconciliation={'status': CFBD_DISPUTE, 'opened_at': opened})
    return event


def score_confirmation(row):
    """Two independent official publishers stating this final score (owner direction, 2026-12-30). ``transition`` makes
    such a final authoritative without CFBD; comprehensive statistics still come from CFBD, which then reconciles."""
    official = [e for e in row.get('evidence') or [] if isinstance(e, dict)
                and e.get('official_final') is True and e.get('vetted') is True and e.get('family')]
    families = sorted({e['family'] for e in official})
    # Independence counts original entries (owner direction, 2026-12-31): a conference calendar's copy of a school's
    # entry is that school's entry, not a second source. Evidence without an upstream keeps its publisher family.
    entries = sorted({'entry:' + e['upstream'] if e.get('upstream') else e['family'] for e in official})
    if row.get('confirmation_tier') != 'two_source' or len(entries) < 2 or row.get('conflicts'):
        return None
    return {'tier': 'two_official_sources', 'publishers': families, 'entries': entries, 'confirmed_at': row['observed_at']}


def public_snapshot(state, schedule):
    """Derive score-based records; never invent detailed statistics or ratings."""
    records = {}
    games = {str(g['game_id']): g for g in schedule if g.get('completed')}
    games.update({str(e['game_id']): e for e in state['events']})
    # Postseason games (bowls, CFP) count in the season record and are also stated separately (issue #230).
    postseason = {str(g['game_id']) for g in schedule if g.get('season_type') == 'postseason'}
    for key, game in games.items():
        for side, other in (('home', 'away'), ('away', 'home')):
            r = records.setdefault(game[side], {'wins': 0, 'losses': 0, 'provisional_games': 0})
            won = game[side+'_score'] > game[other+'_score']
            r['wins' if won else 'losses'] += 1
            r['provisional_games'] += (game.get('status') == 'provisional' and not game.get('score_confirmation')
                                       or (game.get('reconciliation') or {}).get('status') == CFBD_DISPUTE)
            if key in postseason:
                r['postseason_wins'] = r.get('postseason_wins', 0) + won
                r['postseason_losses'] = r.get('postseason_losses', 0) + (not won)
    return {k: v for k, v in state.items() if k != 'history'} | {'records': records,
            'events': [dict(e, display=display(e, records)) for e in state['events']]}


STATUS_LABELS = {'provisional': 'Provisional Final', 'corrected': 'Corrected — CFBD Verified', 'confirmed': 'Verified Final'}


def display(event, records):
    """Presentation strings for the page (rendered as text; the page keeps its own fail-closed validation)."""
    status = event['status']
    if (event.get('reconciliation') or {}).get('status') == CFBD_DISPUTE:
        cfbd = [e for e in event['competing_evidence'] if e['source'] == 'cfbd'][-1]
        return {'label': 'Final Under Review — Sources Disagree',
                'note': (f"Two official sources report {event['away']} {event['away_score']}, {event['home']} {event['home_score']}; "
                         f"CFBD reports {cfbd['away_score']}–{cfbd['home_score']}. Under review."), 'lines': []}
    label = STATUS_LABELS.get(status) or ('Verified Final — Update Disputed' if event.get('model_ingestion_allowed') else 'Disputed — Pending')
    confirmed = (status == 'confirmed' and event.get('verified_by') == INDEPENDENT
                 and (event.get('reconciliation') or {}).get('status') == 'awaiting_cfbd_statistics')
    if confirmed:
        label = 'Verified Final — Two Official Sources'
    stats = event.get('basic_stats') or {}
    note = ('Statistics await CFBD. ' if confirmed else 'Statistics pending. ' if event.get('statistics_pending') else 'Advanced stats separate. ') + (
        'Provisional statistics.' if stats and not event.get('statistics_verified') else '')
    lines = [f"{event[side]} · " + ' · '.join(f"{k.replace('_', ' ')}: {v if isinstance(v, int) else 'Pending'}" for k, v in stats[side].items())
             for side in ('away', 'home') if side in stats]
    post = lambda r: (f", postseason {r['postseason_wins']}–{r['postseason_losses']}" if 'postseason_wins' in r else '')
    teams = ' · '.join(f"{t}: {records[t]['wins']}–{records[t]['losses']}{post(records[t])}{' (provisional)' if records[t]['provisional_games'] else ''}"
                       for t in (event['away'], event['home']) if t in records)
    return {'label': label, 'note': note.strip(), 'lines': lines + ([teams] if teams else [])}


def save_state(path, state, *, expected_revision):
    """Serialize writers; reject stale writes. State is the single atomic commit.

    History is append-only inside this transaction, so a crash cannot publish a
    result without its evidence. Immutable archive exports are reproducible.
    """
    import fcntl
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.with_suffix(path.suffix+'.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        old = json.loads(path.read_text()) if path.exists() else {'revision': 0, 'history': []}
        if old['revision'] != expected_revision:
            raise ValueError('Concurrent update; reload and retry')
        if state['history'][:len(old['history'])] != old['history']:
            raise ValueError('Refusing archive history rewrite')
        fd, tmp = tempfile.mkstemp(dir=path.parent)
        try:
            with os.fdopen(fd, 'wb') as f:
                f.write(_bytes(state)); f.flush(); os.fsync(f.fileno())
            os.replace(tmp, path)
        finally:
            if os.path.exists(tmp): os.unlink(tmp)


def export_confirmed(state, directory):
    """Content-addressed evidence; existing bytes are never replaced."""
    root = Path(directory); root.mkdir(parents=True, exist_ok=True)
    for item in state['history']:
        # CFBD reconciliations and independent verifications are both permanent records of a final.
        if not (item['authoritative'] or (item.get('result') or {}).get('verified_by') == INDEPENDENT):
            continue
        path = root / (item['id']+'.json')
        data = _bytes(item)
        if path.exists():
            if path.read_bytes() != data: raise ValueError('Immutable archive mismatch')
        else:
            fd, temporary = tempfile.mkstemp(dir=root)
            try:
                with os.fdopen(fd, 'wb') as f:
                    f.write(data); f.flush(); os.fsync(f.fileno())
                try:
                    os.link(temporary, path)  # expose only complete bytes; never replace an archive
                except FileExistsError:
                    if path.read_bytes() != data:
                        raise ValueError('Immutable archive mismatch')
            finally:
                os.unlink(temporary)
