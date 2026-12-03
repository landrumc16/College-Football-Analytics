"""Continuing research agenda (Version 10, V10-5.5). Generates candidate studies from evidence, keeps them in the
registry, and executes the automatable ones within budget.

Candidate sources: follow-up questions from completed studies (findings), measures that passed the reused holdout but
did not replicate on fresh games (unexplained relationships), model weaknesses from continuous evaluation, drifting
season-level estimates (trends), newly available data, and owner hypotheses (`owner_hypotheses` in the registry).

Safeguards:
- Agenda execution is exploratory only. It fits and scores with leave-one-season-out cross-validation inside the
  training seasons and never reads the holdout, so exploration cannot spend the confirmatory sample.
- A promising exploratory result becomes a registered confirmatory study only by a registry entry with its own decision
  rule. Because 2022-2025 have already been reused, any further test there is labelled a reused holdout with its prior use
  count; independent confirmation requires a fresh season (completed 2026 games now, 2027 next).
- Execution is background work: it runs outside event windows and spends no API calls (retained data only); every
  decision is written to the intelligence ledger. A failing item is retried on later runs, at most three times.
"""
from __future__ import annotations

import hashlib
import json
import math
from datetime import datetime, timedelta, timezone
from pathlib import Path

from . import data as D
from . import stats as S

ROOT = D.ROOT
REGISTRY = ROOT / 'operations' / 'research-registry.json'
RESULTS = ROOT / 'research' / 'v10' / 'agenda'
MAX_PER_RUN = 3
MAX_ATTEMPTS = 3
SPECIALIST_ID = 'research.laboratory'                # operations/specialists.json (priority, budget)


def _cid(origin, text):
    return 'A-' + hashlib.sha256(f'{origin}|{text}'.encode()).hexdigest()[:10]


# ---- exploratory executors (training seasons only) ------------------------------------------------------------------
def _loso(base, extra, rows_filter=lambda r: True, ridge=0.0):
    """Leave-one-training-season-out paired squared-error difference (extended minus base) for margin ~ features."""
    feats = list(base) + list(extra)
    rows = [r for r in D.features() if r['season'] in D.TRAIN_SEASONS and rows_filter(r)
            and all(r['x'].get(f) is not None for f in feats)]
    diffs, clusters = [], []
    for season in D.TRAIN_SEASONS:
        fit = [r for r in rows if r['season'] != season]
        test = [r for r in rows if r['season'] == season]
        if not fit or not test:
            continue
        b0 = S.ols([[r['x'][f] for f in base] for r in fit], [r['margin'] for r in fit], ridge)
        b1 = S.ols([[r['x'][f] for f in feats] for r in fit], [r['margin'] for r in fit], ridge)
        for r in test:
            e0 = (r['margin'] - S.predict(b0, [r['x'][f] for f in base])) ** 2
            e1 = (r['margin'] - S.predict(b1, [r['x'][f] for f in feats])) ** 2
            diffs.append(e1 - e0)
            clusters.append(season)
    out = S.paired_difference(diffs, [0.0] * len(diffs), clusters=clusters)
    out['games'] = len(diffs)
    return out


R2_SET = ['efficiency:epa', 'efficiency:sr', 'scoring:ppd', 'explosive:expl', 'rush_pass:rush_sr', 'rush_pass:pass_sr',
          'situational:third', 'situational:rz_td', 'situational:to', 'situational:sack']
EXECUTORS = {
    'late_season_form': ('Recent form in weeks 9+ beyond the rating gap',
                         lambda: _loso(['gap'], ['trend:epa_last4'], lambda r: r['week'] >= 9)),
    'form_on_volatility': ('Volatility (game-to-game EPA spread) beyond the rating gap',
                           lambda: _loso(['gap'], ['volatility:epa_sd'])),
    'combined_block': ('All opponent-adjusted measures together (ridge) beyond the rating gap',
                       lambda: _loso(['gap'], R2_SET, ridge=50.0)),
    'extreme_mismatch': ('Pass-explosiveness mismatch where the unit gap is large',
                         lambda: _loso(['gap', 'efficiency:epa'], ['vulnerability_interactions:pass_expl'],
                                       lambda r: abs(r['x'].get('vulnerability_interactions:pass_expl') or 0) >= 0.02)),
    'early_season_measures': ('Opponent-adjusted EPA in weeks 1-5 beyond the rating gap',
                              lambda: _loso(['gap'], ['efficiency:epa'], lambda r: r['week'] <= 5)),
}
# Follow-up questions in completed studies that an executor can answer (study id, text prefix) -> executor.
FOLLOW_UPS = {('R1', 'Test whether form matters more late'): 'late_season_form',
              ('R2', 'Measure the combined block'): 'combined_block',
              ('R6', 'Test mismatches only between extreme'): 'extreme_mismatch'}


# ---- candidate generation -------------------------------------------------------------------------------------------
def generate(reg, results, accountability=None, personnel_coverage=None):
    out = []

    def add(origin, text, executor=None, source=None):
        out.append({'id': _cid(origin, text), 'origin': origin, 'question': text, 'executor': executor,
                    'source': source, 'kind': 'exploratory'})

    for sid, r in sorted(results.items()):
        for text in r.get('next_research', []):
            ex = next((e for (k, prefix), e in FOLLOW_UPS.items() if k == sid and text.startswith(prefix)), None)
            add('finding', text, ex, sid)
    r2 = results.get('R2')
    for m in (r2 or {}).get('measures', []):
        if m['adds_value'] and not m['replicated_2026']:
            add('unexplained relationship', f"{m['measure']} improved the reused holdout but did not replicate on 2026 games: "
                'monitor on the remaining 2026 and 2027 games before any claim.', None, 'R2')
    r10 = results.get('R10')
    if r10:
        seasons = [b for b in r10['by_season'] if b['home_edge_points'] is not None]
        early = S.mean(b['home_edge_points'] for b in seasons[:5])
        late = S.mean(b['home_edge_points'] for b in seasons[-4:])
        if early is not None and late is not None and abs(late - early) >= 1.0:
            add('trend', f'Home edge moved from {early:.1f} (2016-2020) to {late:.1f} (2022-2025) points: test whether the '
                'drift is real or noise.', None, 'R10')
    for seg in ((accountability or {}).get('segment_findings') or []):
        add('model weakness', f"Continuous evaluation flagged {seg}: study the cause before any model change.", None,
            'v10-model-accountability')
    add('model weakness', 'Retrospective calibration slope sits below 1 (mild overconfidence) though inside the review band: '
        'track whether authentic 2026-2027 forecasts show the same pattern.', None, 'R9')
    if personnel_coverage and personnel_coverage.get('head_coach_seasons') and (results.get('R14') or {}).get('conclusion') == 'awaiting data':
        add('new data', 'Verified coaching data are now retained: run R14 personnel effects.', None, 'R14')
    for h in reg.get('owner_hypotheses', []):
        add('owner hypothesis', h['text'] if isinstance(h, dict) else str(h), None, 'owner')
    for key, (label, _) in EXECUTORS.items():
        if key not in {c['executor'] for c in out}:
            add('finding', label, key, 'lab')
    seen, unique = set(), []
    for c in out:
        if c['id'] not in seen:
            seen.add(c['id'])
            unique.append(c)
    return unique


def merge(existing, candidates):
    """Keep status and history of known items; add new ones as queued (or 'needs design' when not automatable)."""
    known = {c['id']: c for c in existing}
    merged = []
    for c in candidates:
        old = known.pop(c['id'], None)
        merged.append({**c, **{k: old[k] for k in ('status', 'attempts', 'result', 'error') if old and k in old}}
                      if old else {**c, 'status': 'queued' if c['executor'] else 'needs design', 'attempts': 0})
    merged += [dict(c, status='retired') if c.get('status') in ('queued', 'needs design') else c for c in known.values()]
    return merged


def window_now(now=None):
    """Background research waits during event windows: games due or in progress, poll windows and CFP releases, and the
    days from Selection Sunday while announcements arrive."""
    from .. import event_calendar as cal
    now = now or datetime.now(timezone.utc)
    try:
        snapshot = json.loads((ROOT / 'data' / 'cfbd-2026-games.json').read_text())
    except (OSError, ValueError):
        return True                                  # unknown calendar: treat as busy
    plan = cal.plan(snapshot, None, now)
    days = cal.cfp_release_days(now.year)
    local = now.astimezone(cal.CENTRAL).date()
    announcing = bool(days) and max(days) <= local <= max(days) + timedelta(days=3)
    return bool(plan.games_due or plan.games_in_progress or plan.games_overdue or plan.cfp_due
                or cal.poll_window(now) or announcing)


def execute(items, *, event_window, limit=MAX_PER_RUN):
    from .. import intelligence
    allowed, reason = intelligence.allow(intelligence.specialists()[SPECIALIST_ID], cfbd_calls=0, event_window=event_window)
    intelligence.record(SPECIALIST_ID, 'allowed' if allowed else 'deferred', {'reason': reason})
    if not allowed:
        return {'executed': [], 'deferred': reason}
    done = []
    for item in [i for i in items if i['status'] in ('queued', 'failed') and i['executor'] and i.get('attempts', 0) < MAX_ATTEMPTS][:limit]:
        item['attempts'] = item.get('attempts', 0) + 1
        try:
            res = _round(EXECUTORS[item['executor']][1]())
            item['status'], item['result'] = 'explored', summarize(res)
            item.pop('error', None)
            RESULTS.mkdir(parents=True, exist_ok=True)
            (RESULTS / f"{item['id']}.json").write_text(json.dumps({'item': item, 'result': res,
                                                                   'data_receipts': D.receipts()}, indent=1) + '\n')
        except Exception as error:                   # recovery: keep the item, retry on a later run
            item['status'], item['error'] = 'failed', str(error)[:200]
        intelligence.record(SPECIALIST_ID, item['status'], {'item': item['id']})
        done.append(item['id'])
    return {'executed': done, 'deferred': None}


def _round(v):
    if isinstance(v, float):
        return round(v, 5)
    if isinstance(v, dict):
        return {k: _round(x) for k, x in v.items()}
    if isinstance(v, list):
        return [_round(x) for x in v]
    return v


def summarize(res):
    helps = res['excludes_zero'] and res['mean'] < 0
    rmse_hint = 'error fell' if res['mean'] < 0 else 'error rose'
    return {'games': res['games'], 'paired_squared_error_difference': res['mean'], 'ci95': res['ci95'],
            'reading': ('promising: candidate for registration and fresh-season confirmation' if helps else
                        f'no detectable improvement in cross-validation ({rmse_hint}); kept as a null exploratory result')}


def refresh(execute_items=False, now=None):
    from . import runner
    reg = json.loads(REGISTRY.read_text())
    try:
        accountability = json.loads((ROOT / 'web' / 'public' / 'v10-model-accountability.json').read_text())
    except (OSError, ValueError):
        accountability = None
    try:
        from .. import personnel
        coverage = personnel.coverage()
    except Exception:
        coverage = None
    reg['agenda'] = merge(reg.get('agenda', []), generate(reg, runner.load_results(), accountability, coverage))
    report = {'candidates': len(reg['agenda'])}
    if execute_items:
        report.update(execute(reg['agenda'], event_window=window_now(now)))
    REGISTRY.write_text(json.dumps(reg, indent=1, ensure_ascii=False) + '\n')
    return report


def public(reg):
    items = reg.get('agenda', [])
    return {'items': [{k: i.get(k) for k in ('id', 'origin', 'question', 'status', 'result', 'source')} for i in items
                      if i.get('status') != 'retired'],
            'by_status': {s: sum(1 for i in items if i.get('status') == s) for s in sorted({i.get('status') for i in items})},
            'holdout_uses': len(reg.get('holdout_ledger', [])),
            'policy': 'Agenda items are exploratory (training-season cross-validation only). Registration and a fresh season '
                      'are required before any finding is treated as validated.'}
