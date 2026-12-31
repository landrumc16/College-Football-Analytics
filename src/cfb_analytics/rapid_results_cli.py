"""Process an authorized inbox without making provider requests."""
import argparse
import hashlib
from scripts.reconcile_v5_historical_sources import canonical
from .v5_fast_updates import _timestamp
import json
from pathlib import Path
from .rapid_results import transition, save_state, public_snapshot, export_confirmed
from .ai_research import authorized_sources


def _superseded(state, observation):
    """True only for an observation older than the game's verified final with identical teams and score.

    Anything else (newer, different score, unverified prior, unknown game) still goes through transition and its
    safeguards, so a conflicting or stale-and-different observation is still refused."""
    prior = next((e for e in (state or {}).get('events', []) if str(e['game_id']) == str(observation.get('game_id'))), None)
    if not prior or not prior.get('model_ingestion_allowed') or prior.get('status') not in ('confirmed', 'corrected'):
        return False
    try:
        older = _timestamp(observation['observed_at']) < _timestamp(prior['observed_at'])
    except (KeyError, TypeError, ValueError):
        return False
    return older and all(observation.get(k) == prior.get(k) for k in ('home', 'away', 'home_score', 'away_score'))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('inbox', 'schedule', 'sources', 'state', 'output', 'archive'):
        p.add_argument('--'+name, required=True, type=Path)
    p.add_argument('--cfbd-snapshot', type=Path, action='append', default=[],
                   help='retained CFBD snapshot(s) to reconcile against (regular season and postseason); repeatable')
    p.add_argument('--postseason', type=Path,
                   help='retained postseason calendar (data/cfbd-2026-postseason.json): bowls and CFP become eligible (issue #230)')
    p.add_argument('--expected-batch')
    p.add_argument('--reconcile-only', action='store_true')
    p.add_argument('--confirmed-games', type=Path)
    a = p.parse_args()
    schedule = json.loads(a.schedule.read_text())
    if isinstance(schedule, dict):
        report, schedule = schedule, schedule['schedule']
    else:
        report = None
    if a.postseason and a.postseason.exists():
        from .postseason import rapid_schedule, fbs_teams
        listed = {str(g['game_id']) for g in schedule}
        fbs = fbs_teams(report) or {t for g in schedule for t in (g['home'], g['away'])}
        schedule = schedule + [g for g in rapid_schedule(json.loads(a.postseason.read_text()), fbs) if str(g['game_id']) not in listed]
    registry = json.loads(a.sources.read_text())
    state = json.loads(a.state.read_text()) if a.state.exists() else None
    revision = state['revision'] if state else 0
    inbox = json.loads(a.inbox.read_text()) if not a.reconcile_only and a.inbox.exists() else {'batch_id': None, 'observations': []}
    if a.expected_batch:
        from .rapid_monitor import valid_batch_id
        if not valid_batch_id(a.expected_batch) or inbox.get('batch_id') != a.expected_batch:
            raise ValueError('Expected immutable batch ID mismatch')
    # Exact registry URLs, plus re-verified AI research citations only when the owner enabled that adapter.
    sources = authorized_sources(registry, [e.get('observation', {}) for e in inbox.get('observations', [])])
    batch_id = inbox.get('batch_id')
    digest = hashlib.sha256(json.dumps(inbox, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
    prior_digest = (state or {}).get('batch_digests', {}).get(batch_id)
    if prior_digest and prior_digest != digest:
        raise ValueError('Batch ID reused with different content')
    envelopes = [] if prior_digest == digest else inbox['observations']
    for envelope in envelopes:
        if envelope.get('authoritative'):
            raise ValueError('Rapid inbox cannot attest CFBD verification')
        observation = envelope['observation']
        if _superseded(state, observation):
            # Already published: an older secondary observation that agrees exactly with a verified final adds nothing.
            # It is acknowledged so the batch is recorded as processed instead of being redispatched indefinitely.
            print(f"Superseded observation acknowledged: game {observation.get('game_id')} already verified with the same score")
            continue
        state = transition(state, observation, schedule, sources)
    for snapshot_path in a.cfbd_snapshot:
        if not state or not snapshot_path.exists(): continue
        snapshot = json.loads(snapshot_path.read_text())
        games = snapshot.get('games', snapshot.get('schedule', [])) if isinstance(snapshot, dict) else snapshot
        source = 'https://api.collegefootballdata.com/games'
        for game in games:
            gid = game.get('game_id', game.get('id'))
            if not game.get('completed') or not any(str(e['game_id']) == str(gid) for e in state['events']): continue
            at = snapshot.get('retrieved_at') if isinstance(snapshot, dict) else None
            if not at: raise ValueError('CFBD snapshot needs retrieved_at receipt')
            prior = next(e for e in state['events'] if str(e['game_id']) == str(gid))
            if _timestamp(at) < _timestamp(prior['observed_at']): continue
            row = {'kind':'game_final', 'status':'final', 'game_id':gid,
                   'home':canonical(game.get('home', game.get('homeTeam'))), 'away':canonical(game.get('away', game.get('awayTeam'))),
                   'home_score':game.get('home_score', game.get('homePoints')), 'away_score':game.get('away_score', game.get('awayPoints')),
                   'source':source, 'published_at':at, 'observed_at':at}
            state = transition(state, row, schedule, sources, authoritative=True)
    if state is None: return
    # Independence counts original entries, applied to finals already published (source_independence.py).
    from .source_independence import directory, review
    from datetime import datetime, timezone
    state = review(state, schedule, directory(report=report), datetime.now(timezone.utc).isoformat())
    if batch_id: state.setdefault('batch_digests', {})[batch_id] = digest
    batches = state.setdefault('processed_batch_ids', [])
    if inbox.get('batch_id') and inbox['batch_id'] not in batches: batches.append(inbox['batch_id'])
    save_state(a.state, state, expected_revision=revision)
    export_confirmed(state, a.archive)
    if a.confirmed_games:
        confirmed = [e for e in state['events'] if e['model_ingestion_allowed']]
        a.confirmed_games.write_text(json.dumps(confirmed, indent=2)+'\n')
    # Reuse the atomic JSON publisher's replace convention. The state is durable
    # first; a failed export can safely be retried from the same inbox.
    a.output.parent.mkdir(parents=True, exist_ok=True)
    tmp = a.output.with_suffix('.tmp')
    tmp.write_text(json.dumps(public_snapshot(state, schedule), indent=2)+'\n')
    tmp.replace(a.output)

if __name__ == '__main__': main()
