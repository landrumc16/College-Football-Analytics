"""AI-assisted rapid results research adapter (issue #74).

The adapter asks a research model, through web search, to report what public sources say about games that should
have finished. Each claim is cited. A result is published provisionally only when at least two independent source
families report the same final score, and any disagreeing family is clearly outnumbered. CFBD stays authoritative:
later CFBD refreshes verify or correct the result through the existing rapid lifecycle (``rapid_results``).

Nothing here runs unless the owner enables it. The registry ``operations/rapid-sources.json`` must contain
``"adapters": {"ai_research": true}`` and ``"enabled": true``, and the runtime needs an Anthropic API key (paid
usage). Search goes through the model provider's web search tool; this module never fetches publisher pages
itself. Only facts (scores, status, basic statistics) and citation URLs are stored, never article text.
"""
from __future__ import annotations

import copy
import hashlib
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlsplit

from .v5_fast_updates import _provider, _timestamp

ADAPTER = 'ai_research'
# Free deterministic official-feed acquisition (official_feeds.py) shares this verification and inbox path.
ADAPTERS = {'ai_research', 'official_feeds'}
STAT_KEYS = ('total_yards', 'passing_yards', 'rushing_yards', 'turnovers', 'first_downs')
STATUSES = {'final', 'in_progress', 'scheduled', 'postponed', 'canceled', 'suspended', 'unknown'}
# Outlets that normally carry the Associated Press game story; several of them are one report, not several.
AP_SYNDICATORS = {'apnews.com', 'washingtonpost.com', 'usnews.com', 'abcnews.go.com', 'sfgate.com', 'startribune.com'}
# Never evidence: user-generated, social, encyclopedic or wagering pages.
EXCLUDED = {'wikipedia.org', 'reddit.com', 'x.com', 'twitter.com', 'facebook.com', 'instagram.com', 'tiktok.com',
            'youtube.com', 'draftkings.com', 'fanduel.com', 'covers.com', 'actionnetwork.com', 'oddsshark.com',
            # Prediction markets and AI pick sites: observed showing "FINAL" or predicted scores (2026-11-28 live test)
            'polymarket.com', 'kalshi.com', 'scoregpt.app', 'dimers.com', 'scores24.live', 'vegasinsider.com',
            'youwager.lv', 'thegruelingtruth.com'}
# Families that always count. Every other publisher counts only when listed in the reviewed publisher registry
# (operations/ai-research-publishers.json); unlisted sites are kept as supporting evidence but never confirm.
CORE_FAMILIES = {'espn', 'cbs', 'ap', 'ncaa'}
PUBLISHERS_PATH = Path(__file__).resolve().parents[2] / 'operations' / 'ai-research-publishers.json'


def load_publishers(path=PUBLISHERS_PATH):
    try:
        data = json.loads(Path(path).read_text())
    except (OSError, ValueError):
        return set()
    return {d.lower() for group in data.get('vetted', {}).values() for d in group}


def vetted(family_name, publishers):
    return family_name in CORE_FAMILIES or family_name in publishers


def load_official(path=PUBLISHERS_PATH, feeds_path=None):
    """Official university, conference and NCAA result publishers (tier 1), plus verified official feed sites."""
    try:
        data = json.loads(Path(path).read_text())
    except (OSError, ValueError):
        data = {}
    feeds_path = feeds_path or Path(path).with_name('official-feeds.json')
    try:
        registry = json.loads(Path(feeds_path).read_text())
    except (OSError, ValueError):
        registry = {}
    entries = list(registry.get('teams', {}).values()) + list(registry.get('conferences', {}).values())
    sites = {_registrable(_host(v['site'])) for v in entries if isinstance(v, dict) and v.get('site')}
    return {d.lower() for d in data.get('vetted', {}).get('conference_and_official', [])} | sites | {'ncaa'}


def _official_ok(claim, game, official):
    """Tier 1: an official result page that states the game is final, for the right date."""
    if claim['family'] not in official or claim.get('final_stated') is not True:
        return False
    kickoff = _parse(game.get('start_date') or '')
    date = claim.get('game_date')
    if not kickoff or not isinstance(date, str):
        return False
    try:
        stated = datetime.fromisoformat(date[:10]).date()
    except ValueError:
        return False
    return abs((stated - (kickoff - timedelta(hours=6)).date()).days) <= 1  # US local date of kickoff
TWO_LEVEL_SUFFIXES = {'co.uk', 'com.au', 'co.nz', 'co.za', 'go.com'}


def _host(url):
    return (urlsplit(url).hostname or '').lower().rstrip('.')


def _registrable(host):
    parts = host.split('.')
    if len(parts) >= 3 and '.'.join(parts[-2:]) in TWO_LEVEL_SUFFIXES:
        return '.'.join(parts[-3:])
    return '.'.join(parts[-2:]) if len(parts) >= 2 else host


def family(url, attribution=None):
    """Upstream family used for independence: syndicated copies of one report count once."""
    if isinstance(attribution, str) and attribution.strip().lower() in {'ap', 'associated press', 'the associated press'}:
        return 'ap'
    host = _host(url)
    domain = _registrable(host)
    if 'espn' in host.split('.') or domain.startswith('espn.'):
        return 'espn'  # international ESPN mirrors and CFBD (ESPN-derived) are one family
    if domain in {'cbssports.com', 'cbsnews.com'}:
        return 'cbs'
    if domain in AP_SYNDICATORS:
        return 'ap'
    known = _provider(url)
    return known if known in {'espn', 'ncaa'} else domain


def source_key(claim):
    """What independence counts: the original entry when an adapter names it (official calendars: the school whose
    schedule entry it is, source_independence.py), otherwise the upstream publisher family."""
    return 'entry:' + claim['upstream'] if claim.get('upstream') else claim['family']


def _excluded(url):
    return _registrable(_host(url)) in EXCLUDED


def _score(value):
    return value if type(value) is int and 0 <= value <= 200 else None


def _claims(raw):
    """Keep well-formed, cited, final-score claims; malformed model output is dropped, never repaired."""
    valid, rejected = [], []
    for claim in raw if isinstance(raw, list) else []:
        url = claim.get('url') if isinstance(claim, dict) else None
        reason = None
        if not isinstance(url, str) or not url.startswith('https://') or not _host(url):
            reason = 'missing https citation'
        elif _excluded(url):
            reason = 'excluded source type'
        elif _score(claim.get('home_score')) is None or _score(claim.get('away_score')) is None:
            reason = 'no explicit final score'
        elif claim['home_score'] == claim['away_score']:
            reason = 'tied score'
        if reason:
            rejected.append({'url': url if isinstance(url, str) else None, 'reason': reason})
            continue
        valid.append({**claim, 'family': family(url, claim.get('attribution'))})
    return valid, rejected


def _stats(claims):
    """Basic statistics only where a cited source states them; disagreeing values are dropped, never averaged."""
    seen = {}
    for claim in claims:
        stats = claim.get('basic_stats')
        if not isinstance(stats, dict):
            continue
        for side in ('home', 'away'):
            for key, value in (stats.get(side) or {}).items() if isinstance(stats.get(side), dict) else ():
                if key in STAT_KEYS and type(value) is int and value >= 0:
                    seen.setdefault((side, key), set()).add(value)
    out = {}
    for (side, key), values in sorted(seen.items()):
        if len(values) == 1:
            out.setdefault(side, {})[key] = values.pop()
    return out


def verify(game, report, publishers=None, *, policy='tiered', official=None):
    """Decide whether one researched game may be published provisionally.

    Rule: the leading score needs at least two independent *vetted* families, every alternative score at most one
    vetted family, and the leader at least two more vetted families than any alternative. Syndicated copies count
    once; unvetted sites never count. Anything else is withheld.
    """
    publishers = load_publishers() if publishers is None else publishers
    official = load_official() if official is None else official
    publishers = set(publishers) | set(official)      # official result pages are always vetted publishers
    status = report.get('status') if report.get('status') in STATUSES else 'unknown'
    claims, rejected = _claims(report.get('claims'))
    if status != 'final':
        return {'game_id': game['game_id'], 'decision': 'not_final', 'status': status, 'rejected': rejected}
    payloads = {}
    for claim in claims:
        payloads.setdefault((claim['home_score'], claim['away_score']), []).append(claim)
    if not payloads:
        return {'game_id': game['game_id'], 'decision': 'insufficient', 'status': status, 'families': 0, 'rejected': rejected}
    count = lambda rows: sorted({source_key(c) for c in rows if vetted(c['family'], publishers)})
    ranked = sorted(payloads.items(), key=lambda item: (-len(count(item[1])), -len({c['family'] for c in item[1]})))
    (home_score, away_score), support = ranked[0]
    families = count(support)
    alternatives = [{'home_score': h, 'away_score': a, 'families': count(rows),
                     'unvetted': sorted({c['family'] for c in rows} - set(count(rows))),
                     'urls': sorted({c['url'] for c in rows})} for (h, a), rows in ranked[1:]]
    worst = max((len(alt['families']) for alt in alternatives), default=0)
    official_support = [c for c in support if _official_ok(c, game, official)]
    tier = None
    if worst > 1 or (worst and len(families) < worst + 2):
        decision = 'conflict'
    elif len(families) >= 2:
        decision, tier = 'publish', 'two_source'
    elif policy == 'tiered' and official_support and worst == 0:
        # One official final (school, conference or NCAA) with no vetted disagreement at all.
        decision, tier = 'publish', 'official'
    else:
        decision = 'insufficient'
    evidence = [{'url': c['url'], 'family': c['family'], 'publisher': c.get('publisher'),
                 'published_at': c.get('published_at'), 'vetted': vetted(c['family'], publishers),
                 'official_final': c in official_support, **({'upstream': c['upstream']} if c.get('upstream') else {})}
                for c in support]
    return {'game_id': game['game_id'], 'decision': decision, 'tier': tier, 'status': status, 'home_score': home_score,
            'away_score': away_score, 'families': families, 'evidence': evidence, 'conflicts': alternatives,
            'overtime': any(c.get('overtime') is True for c in support), 'basic_stats': _stats(support),
            'rejected': rejected}


def _primary(evidence):
    """Prefer a non-ESPN, non-syndicated citation (often the school's own page) for public attribution."""
    ranked = sorted(evidence, key=lambda e: (e['family'] in {'espn', 'ap', 'cbs'}, e['url']))
    return ranked[0]['url']


def observation(game, decision, observed_at, adapter=ADAPTER):
    """Build a rapid-inbox observation (``rapid_results`` schema) for a ``publish`` decision."""
    if decision['decision'] != 'publish':
        raise ValueError('Only verified research decisions are publishable')
    times = []
    for item in decision['evidence']:
        try:
            stamp = _timestamp(item.get('published_at'))
        except (ValueError, TypeError):
            continue
        kickoff = game.get('start_date')
        if stamp <= observed_at and (not kickoff or stamp >= _timestamp(kickoff)):
            times.append(stamp)
    row = {'kind': 'game_final', 'status': 'final', 'game_id': game['game_id'], 'home': game['home'],
           'away': game['away'], 'home_score': decision['home_score'], 'away_score': decision['away_score'],
           'source': _primary(decision['evidence']), 'adapter': adapter,
           # Earliest dated corroborating report; otherwise the time this adapter first saw the final.
           'published_at': (min(times) if times else observed_at).isoformat(),
           'observed_at': observed_at.isoformat(), 'independent_families': decision['families'],
           'evidence': decision['evidence'], 'conflicts': decision['conflicts'], 'overtime': decision['overtime'],
           'confirmation_tier': decision.get('tier')}
    if decision['basic_stats']:
        row['basic_stats'] = decision['basic_stats']
    return row


def intake_authorized(observation_row):
    """Re-check an inbox observation at publication time; the inbox file is never trusted on its own."""
    if observation_row.get('adapter') not in ADAPTERS:
        return False
    source = observation_row.get('source')
    if not isinstance(source, str) or not source.startswith('https://') or _registrable(_host(source)) == 'collegefootballdata.com':
        return False  # CFBD verification is reserved for the authoritative reconciliation path
    evidence = observation_row.get('evidence')
    if not isinstance(evidence, list) or source not in {e.get('url') for e in evidence if isinstance(e, dict)}:
        return False
    claims, _ = _claims([{**e, 'home_score': observation_row.get('home_score'), 'away_score': observation_row.get('away_score')}
                         for e in evidence if isinstance(e, dict)])
    official = load_official()
    publishers = load_publishers() | official          # same vetting as verify()
    families = {source_key(c) for c in claims if vetted(c['family'], publishers)}
    conflicts = observation_row.get('conflicts') or []
    worst = max((len(set(c.get('families', []))) for c in conflicts if isinstance(c, dict)), default=0)
    if len(families) >= 2 and worst <= 1 and len(families) >= worst + 2:
        return True
    official_final = any(c['family'] in official and c.get('official_final') is True for c in claims)
    return observation_row.get('confirmation_tier') == 'official' and official_final and worst == 0


def authorized_sources(registry, observations):
    """Exact-URL registry plus, when the owner enabled the adapter, re-verified AI research citations."""
    if registry.get('enabled') is not True:
        return {}
    sources = dict(registry.get('sources', {}))
    enabled = {name for name, on in (registry.get('adapters') or {}).items() if on is True and name in ADAPTERS}
    for row in observations:
        if row.get('adapter') in enabled and intake_authorized(row) and row['source'] not in sources:
            sources[row['source']] = row['adapter']
    return sources


ADAPTIVE_SETTLE = timedelta(minutes=210)        # measured: no confirmation earlier than kickoff + 3h31m
ADAPTIVE_FIRST_RETRY = timedelta(minutes=6)
ADAPTIVE_MAX_RETRY = timedelta(minutes=20)
# Postseason finals stay researchable for a week: official calendars keep result lines, and a final missed while the
# postseason was not monitored (issue #230) must still be recovered. Regular-season games keep the 12-hour window.
POSTSEASON_HORIZON = timedelta(days=7)


# Free official calendars (official_feeds adapter) are read directly, not discovered through a search index, so the
# search back-off above does not apply. Measured on the 2026 postseason (operations/latency-ledger.json): finals
# appeared 212-272 minutes after kickoff, and every 6-23 minute detection delay was the back-off itself (the
# previous check had already missed a final that was then available). Official calendars are read from kickoff + 3h,
# every 2 minutes for two hours, then at the adaptive interval; one request reads each school calendar once.
OFFICIAL_SETTLE = timedelta(minutes=180)
OFFICIAL_FAST_RETRY = timedelta(minutes=2)
OFFICIAL_FAST_ATTEMPTS = 60


def official_retry(count):
    return OFFICIAL_FAST_RETRY if count <= OFFICIAL_FAST_ATTEMPTS else retry_after(count)


def retry_after(count):
    """Adaptive interval: 6, 12, 20, 20 ... minutes. Search indexing, not polling, limits discovery, so repeated
    misses back off instead of searching more often."""
    # The exponent is bounded: a final missed for days (POSTSEASON_HORIZON) reaches hundreds of attempts, and an
    # unbounded 2 ** count overflows timedelta.
    return min(ADAPTIVE_FIRST_RETRY * (2 ** min(max(0, count - 1), 8)), ADAPTIVE_MAX_RETRY)


def _attempt(value):
    if isinstance(value, dict):
        return datetime.fromisoformat(value['last']), int(value.get('count', 1))
    return datetime.fromisoformat(value), 1


def due_games(schedule, state, now, attempts=None, *, settle=ADAPTIVE_SETTLE, horizon=timedelta(hours=12), retry=None):
    """Games past their likely final whistle that have no rapid result yet (event-window focus).

    ``retry`` fixes the interval; by default the interval adapts to the number of unsuccessful attempts."""
    attempts = attempts or {}
    known = {str(e['game_id']) for e in (state or {}).get('events', [])}
    due = []
    for game in schedule:
        if game.get('completed') or not game.get('start_date') or str(game['game_id']) in known:
            continue
        kickoff = _parse(game['start_date'])
        limit = max(horizon, POSTSEASON_HORIZON) if game.get('season_type') == 'postseason' else horizon
        if kickoff is None or not kickoff + settle <= now <= kickoff + limit:
            continue
        previous = attempts.get(str(game['game_id']))
        if previous:
            last, count = _attempt(previous)
            wait = retry(count) if callable(retry) else (retry or retry_after(count))
            if now - last < wait:
                continue
        due.append(game)
    return sorted(due, key=lambda g: (g['start_date'], str(g['game_id'])))


# Score corroboration (owner direction, 2026-12-30). A provisional final first seen on one official publisher is re-read,
# from the same free official calendars, until a second independent official publisher states the same score. That
# confirms the score only: comprehensive statistics still wait for CFBD, and model ingestion is unchanged.
# Event-driven (owner direction, 2026-12-31): the second entry is usually the opponent school updating its own schedule
# minutes after the first, so a provisional final is re-read at the official 2-minute cadence for its first two hours,
# then every 3 hours. The reads share each round's calendar cache, so a re-read adds no request for a calendar that
# round already read.
CORROBORATION_WINDOW = timedelta(days=7)
CORROBORATION_FAST_INTERVAL = OFFICIAL_FAST_RETRY
CORROBORATION_FAST_ATTEMPTS = OFFICIAL_FAST_ATTEMPTS
CORROBORATION_INTERVAL = timedelta(hours=3)
CORROBORATION_MAX_ATTEMPTS = CORROBORATION_FAST_ATTEMPTS + 16


def official_families(decision):
    """Independent official publishers (school, conference or NCAA) that state the decision's final score."""
    return sorted({e['family'] for e in decision.get('evidence', []) if e.get('official_final') is True and e.get('vetted')})


def corroboration_due(schedule, state, now, attempts=None, *, window=CORROBORATION_WINDOW, interval=CORROBORATION_INTERVAL,
                      max_attempts=CORROBORATION_MAX_ATTEMPTS):
    """Provisional single-source finals, and finals under CFBD review, to re-read on the official calendars."""
    attempts = attempts or {}
    games = {str(g['game_id']): g for g in schedule}
    queued = {str(e.get('game_id')) for e in (state or {}).get('events', []) if 'status' not in e}
    due = []
    for event in (state or {}).get('events', []):
        gid = str(event.get('game_id'))
        game = games.get(gid)
        # A final whose independent verification CFBD disputes is re-read too: its official publishers either repeat
        # their score or revise it (rapid_results.review), on the same bounded schedule.
        review = (event.get('reconciliation') or {}).get('status') == 'cfbd_disagrees_under_review'
        if not game or gid in queued or not game.get('start_date') or not review and (
                event.get('status') != 'provisional' or event.get('score_confirmation')
                or event.get('model_ingestion_allowed') or game.get('completed')):
            continue
        kickoff = _parse(game['start_date'])
        if kickoff is None or not kickoff <= now <= kickoff + window:
            continue
        previous = attempts.get('corroborate:' + gid)
        if previous:
            last, count = _attempt(previous)
            wait = CORROBORATION_FAST_INTERVAL if count < CORROBORATION_FAST_ATTEMPTS and interval == CORROBORATION_INTERVAL else interval
            if count >= max_attempts or now - last < wait:
                continue
        due.append(game)
    return sorted(due, key=lambda g: (g['start_date'], str(g['game_id'])))


def _parse(value):
    try:
        moment = datetime.fromisoformat(value.replace('Z', '+00:00'))
    except (ValueError, AttributeError):
        return None
    return moment if moment.tzinfo is not None else None


def batches(games, size):
    return [games[i:i + size] for i in range(0, len(games), size)]


def batch_id(observations, now):
    digest = hashlib.sha256(json.dumps(observations, sort_keys=True).encode()).hexdigest()[:12]
    return f"ai-{now.strftime('%Y%m%dT%H%M%SZ')}-{digest}"


def research_round(schedule, state, researcher, now, *, attempts=None, batch_size=8, max_games=40, adapter=ADAPTER,
                   settle=ADAPTIVE_SETTLE, retry=None):
    """One adapter pass: research due games, verify, and return publishable observations plus a ledger."""
    attempts = dict(attempts or {})
    due = due_games(schedule, state, now, attempts, settle=settle, retry=retry)[:max_games]
    again = corroboration_due(schedule, state, now, attempts)[:max(0, max_games - len(due))]
    known = {str(e.get('game_id')): (e.get('home_score'), e.get('away_score')) for e in (state or {}).get('events', [])}
    recheck = {str(g['game_id']) for g in again}
    # Under a CFBD review, two official publishers stating CFBD's score are evidence too (rapid_results.review).
    cfbd_scores = {str(e.get('game_id')): (c[-1]['home_score'], c[-1]['away_score'])
                   for e in (state or {}).get('events', [])
                   if (c := [x for x in e.get('competing_evidence') or [] if x.get('source') == 'cfbd'])}
    observations, ledger = [], []
    for group in batches(due + again, batch_size):
        try:
            reports = researcher(group, now)
        except Exception as error:  # a research failure must never break the watcher or publication path
            ledger.extend({'game_id': g['game_id'], 'decision': 'research_error', 'error': str(error)[:200]} for g in group)
            continue
        for game in group:
            gid = str(game['game_id'])
            key = 'corroborate:' + gid if gid in recheck else gid
            previous = attempts.get(key)
            attempts[key] = {'last': now.isoformat(), 'count': (_attempt(previous)[1] + 1) if previous else 1}
            report = reports.get(gid, {'status': 'unknown', 'claims': []})
            decision = verify(game, report)
            if gid in recheck:
                # Publish only a confirmation of the score already shown; anything else leaves the provisional final as is.
                confirmed = (decision['decision'] == 'publish' and decision.get('tier') == 'two_source'
                             and (decision['home_score'], decision['away_score']) in (known.get(gid), cfbd_scores.get(gid))
                             and len(official_families(decision)) >= 2)
                decision = dict(decision, corroboration=True,
                                decision='publish' if confirmed else ('conflict' if decision['decision'] == 'conflict'
                                                                      else 'corroboration_pending'))
            ledger.append(decision)
            if decision['decision'] == 'publish':
                observations.append(observation(game, decision, now, adapter))
    return observations, ledger, attempts


def prevalidate(observations, schedule, state, registry):
    """Drop rows the publisher would reject, so one bad row cannot block a whole batch."""
    from .rapid_results import transition
    sources = authorized_sources({**registry, 'enabled': True, 'adapters': {name: True for name in ADAPTERS}}, observations)
    kept, dropped, trial = [], [], copy.deepcopy(state) if state else None
    for row in observations:
        try:
            trial = transition(trial, row, schedule, sources)
        except ValueError as error:
            dropped.append({'game_id': row.get('game_id'), 'reason': str(error)})
            continue
        kept.append(row)
    return kept, dropped


def write_batch(directory, index_path, observations, now):
    """Write an immutable batch file, then append its ID to the append-only index (PR #79 contract)."""
    if not observations:
        return None
    envelope = {'batch_id': batch_id(observations, now), 'observations': [{'observation': row} for row in observations]}
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"{envelope['batch_id']}.json"
    data = json.dumps(envelope, indent=2, sort_keys=True) + '\n'
    if path.exists() and path.read_text() != data:
        raise ValueError('Batch ID reused with different content')
    path.write_text(data)
    index_path = Path(index_path)
    index = json.loads(index_path.read_text()) if index_path.exists() else {'batch_ids': []}
    ids = list(index.get('batch_ids', []))
    if envelope['batch_id'] not in ids:
        ids.append(envelope['batch_id'])
    index_path.write_text(json.dumps({'batch_ids': ids}, indent=2) + '\n')
    return envelope['batch_id']


# --- Production researcher (Anthropic Messages API with the web search server tool) -----------------------------

REPORT_TOOL = {
    'name': 'report_results',
    'description': 'Report what cited public sources say about each requested game. Call exactly once, at the end.',
    'input_schema': {
        'type': 'object', 'additionalProperties': False, 'required': ['games'],
        'properties': {'games': {'type': 'array', 'items': {
            'type': 'object', 'additionalProperties': False, 'required': ['game_id', 'status', 'claims'],
            'properties': {
                'game_id': {'type': 'string'},
                'status': {'type': 'string', 'enum': sorted(STATUSES)},
                'claims': {'type': 'array', 'items': {
                    'type': 'object', 'additionalProperties': False,
                    'required': ['url', 'publisher', 'home_score', 'away_score', 'published_at', 'attribution', 'overtime',
                                 'final_stated', 'game_date'],
                    'properties': {
                        'url': {'type': 'string'}, 'publisher': {'type': 'string'},
                        'home_score': {'type': ['integer', 'null']}, 'away_score': {'type': ['integer', 'null']},
                        'published_at': {'type': ['string', 'null']}, 'attribution': {'type': ['string', 'null']},
                        'overtime': {'type': ['boolean', 'null']},
                        'final_stated': {'type': 'boolean'}, 'game_date': {'type': ['string', 'null']},
                        'basic_stats': {'type': 'object', 'additionalProperties': False, 'properties': {
                            side: {'type': 'object', 'additionalProperties': False,
                                   'properties': {k: {'type': 'integer'} for k in STAT_KEYS}} for side in ('home', 'away')}},
                    }}},
            }}}},
    },
}

SYSTEM = (
    'You are a careful college football results researcher. For each requested game, use web search to find what '
    'public sources report right now. Prefer the two schools\' official athletics sites, the conference, NCAA.com, '
    'ESPN, Fox Sports, CBS Sports and AP. Report one claim per source page that explicitly states a final score, with '
    'its exact URL, the score oriented to the requested home and away teams, the page\'s publication time if shown, '
    'and the wire attribution if the page carries an AP story. Set final_stated only when the page itself says the game '
    'is final, and game_date to the game date the page states (YYYY-MM-DD). Do not infer, compute or recall scores; never report a '
    'preview, prediction, betting line or a different season. If no source states a final, report the game status '
    '(in_progress, scheduled, postponed, canceled, suspended or unknown) with no claims. Include basic_stats only '
    'when a cited box score states them. Then call report_results once.'
)


class AnthropicResearcher:
    """Calls the Messages API with web search. Needs ANTHROPIC_API_KEY (an owner-provided, paid credential)."""

    # Dynamic-filtering web search is available on Opus 5.5 / Sonnet 5.5 and newer; Haiku uses the basic tool.
    DYNAMIC_SEARCH_MODELS = ('claude-opus', 'claude-sonnet', 'claude-fable', 'claude-mythos')

    def __init__(self, model='claude-haiku-5-5', *, searches_per_game=2, effort='low', client=None):
        if client is None:
            import anthropic  # optional dependency: pip install 'cfb-analytics[research]'
            client = anthropic.Anthropic()
        self.client, self.model = client, model
        self.searches_per_game, self.effort = searches_per_game, effort
        self.usage = []

    def __call__(self, games, now):
        lines = [f"- game_id {g['game_id']}: {g['away']} at {g['home']}" + (' (neutral site)' if g.get('neutral_site') else '')
                 + f", kickoff {g['start_date']}" for g in games]
        messages = [{'role': 'user', 'content': f"Current time {now.isoformat()}. Research these games:\n" + '\n'.join(lines)}]
        search_type = 'web_search_20260209' if self.model.startswith(self.DYNAMIC_SEARCH_MODELS) else 'web_search_20250305'
        tools = [{'type': search_type, 'name': 'web_search',
                  'max_uses': max(2, self.searches_per_game * len(games)), 'blocked_domains': sorted(EXCLUDED)}, REPORT_TOOL]
        for _ in range(4):
            response = self.client.messages.create(
                model=self.model, max_tokens=16000, system=SYSTEM, tools=tools, messages=messages,
                output_config={'effort': self.effort})
            usage = getattr(response, 'usage', None)
            self.usage.append({'input_tokens': getattr(usage, 'input_tokens', None), 'output_tokens': getattr(usage, 'output_tokens', None),
                               'web_search_requests': getattr(getattr(usage, 'server_tool_use', None), 'web_search_requests', None)})
            if response.stop_reason == 'pause_turn':
                messages.append({'role': 'assistant', 'content': response.content})
                continue
            if response.stop_reason == 'refusal':
                raise RuntimeError('Research request declined')
            for block in response.content:
                if getattr(block, 'type', None) == 'tool_use' and block.name == 'report_results':
                    wanted = {str(g['game_id']) for g in games}
                    return {str(item['game_id']): item for item in block.input.get('games', []) if str(item['game_id']) in wanted}
            raise RuntimeError('Research model did not report results')
        raise RuntimeError('Research did not finish')


def utcnow():
    return datetime.now(timezone.utc)


# --- Watcher integration ----------------------------------------------------------------------------------------

def research_schedule(report_schedule, cfbd_games, postseason=()):
    """Canonical report identities (what the publisher validates) plus CFBD kickoff times for event windows.

    ``postseason`` adds the retained postseason calendar rows (bowls and CFP; see ``postseason.rapid_schedule``), so
    their finals are researched and published through the same verified path (issue #230)."""
    kickoffs = {str(g['game_id']): g.get('start_date') for g in cfbd_games}
    rows = [dict(g, start_date=g.get('start_date') or kickoffs.get(str(g['game_id']))) for g in report_schedule]
    listed = {str(g['game_id']) for g in rows}
    return rows + [dict(g) for g in postseason if str(g['game_id']) not in listed]


def publish_batch_github(providers, envelope):
    """Create the immutable batch file on main, then append its ID to the index (GitHub contents API)."""
    import base64

    def put(path, text, message, sha=None):
        body = {'message': message, 'branch': 'main', 'content': base64.b64encode(text.encode()).decode()}
        if sha:
            body['sha'] = sha
        return providers.github(f'contents/{path}', 'PUT', body)

    batch = envelope['batch_id']
    put(f'operations/rapid-inbox/{batch}.json', json.dumps(envelope, indent=2, sort_keys=True) + '\n',
        f'Add AI research rapid batch {batch}')
    for _ in range(3):  # the index is append-only; retry on a concurrent index update
        current = providers.github('contents/operations/rapid-inbox.json?ref=main')
        index = json.loads(base64.b64decode(current['content']).decode())
        ids = list(index.get('batch_ids', [index['batch_id']] if index.get('batch_id') else []))
        if batch in ids:
            return
        try:
            put('operations/rapid-inbox.json', json.dumps({'batch_ids': ids + [batch]}, indent=2) + '\n',
                f'Queue AI research rapid batch {batch}', current['sha'])
            return
        except Exception as error:
            if getattr(error, 'code', None) not in (409, 422):
                raise
    raise RuntimeError('Could not append the rapid batch to the index')


class ResearchStep:
    """Event-watcher step: every ``interval`` during event windows, research due games and queue a verified batch.

    Off unless the watcher is started with AI_RESEARCH_ENABLED=true and an API key, and the main-branch registry
    enables both rapid results and this adapter. Failures are recorded as alerts and never stop the watcher.
    """

    def __init__(self, providers, clock, schedule, researcher, *, enabled=False, dry_run=False,
                 interval=timedelta(minutes=3), max_requests=120, batch_size=8, on_batch=None, adapter=ADAPTER,
                 settle=ADAPTIVE_SETTLE, retry=None):
        self.p, self.clock, self.schedule, self.researcher = providers, clock, schedule, researcher
        self.enabled, self.dry_run, self.interval = enabled and researcher is not None, dry_run, interval
        self.max_requests, self.batch_size, self.on_batch, self.adapter = max_requests, batch_size, on_batch, adapter
        self.requests, self.attempts, self.queued = 0, {}, set()
        self.next_run, self.ledger, self.batches, self.alerts = None, [], [], []
        self.settle, self.retry = settle, retry
        self.live_events = []

    def _counting(self, games, now):
        if self.requests >= self.max_requests:
            raise RuntimeError('AI research request cap reached for this watcher run')
        self.requests += 1
        return self.researcher(games, now)

    def step(self):
        if not self.enabled or self.dry_run:
            return
        now = self.clock()
        if self.next_run and now < self.next_run:
            return
        self.next_run = now + self.interval
        try:
            registry, _ = self.p.rapid_inbox(published=())
            if registry.get('enabled') is not True or (registry.get('adapters') or {}).get(self.adapter) is not True:
                return
            live = self.p.live_fast_results()
            known = [e for e in live.get('events', []) if isinstance(e, dict)]
            self.live_events = known          # the watcher stops CFBD final detection for independently verified games
            state = {'events': known + [{'game_id': gid} for gid in self.queued]}
            if not (due_games(self.schedule, state, now, self.attempts, settle=self.settle, retry=self.retry)
                    or corroboration_due(self.schedule, state, now, self.attempts)):
                return
            rows, ledger, self.attempts = research_round(self.schedule, state, self._counting, now,
                                                         attempts=self.attempts, batch_size=self.batch_size, adapter=self.adapter,
                                                         settle=self.settle, retry=self.retry)
            self.ledger.extend({**d, 'researched_at': now.isoformat()} for d in ledger)
            rows, dropped = prevalidate(rows, self.schedule, None, registry)
            self.ledger.extend({'game_id': d['game_id'], 'decision': 'publisher_rejected', 'reason': d['reason']} for d in dropped)
            if not rows:
                return
            envelope = {'batch_id': batch_id(rows, now), 'observations': [{'observation': row} for row in rows]}
            publish_batch_github(self.p, envelope)
            self.queued |= {str(row['game_id']) for row in rows}
            self.batches.append({'batch_id': envelope['batch_id'], 'queued_at': now.isoformat(), 'games': len(rows)})
            if self.on_batch:
                self.on_batch(registry, envelope)        # the committed batch, for an immediate dispatch
        except Exception as error:
            message = 'AI research step failed: ' + str(error)[:160]
            if message not in self.alerts:
                self.alerts.append(message)

    def record(self):
        return {'enabled': self.enabled, 'requests': self.requests, 'batches': self.batches,
                'decisions': self.ledger[-200:], 'alerts': self.alerts}
