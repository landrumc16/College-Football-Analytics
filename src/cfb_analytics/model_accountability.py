"""Prediction intelligence and model accountability (Version 10, M3).

  python -m cfb_analytics.model_accountability --output web/dist/v10-model-accountability.json

Scores every available authentic pregame forecast against verified finals, every time the site is built, so the
evidence grows as forecasts accumulate. Reuses the V9 strict selection (`scripts.v9_accountability.evaluate`) and the
season report's recorded-before-kickoff ledger; it never reconstructs a past forecast.

Two evidence tiers, never mixed:
- **ledger** (incumbent baseline): Official forecasts recorded before kickoff in `data/pregame-2026-history.json`, the
  same population as the season report's prediction accuracy.
- **retained** (model comparison): forecasts kept with V9 receipts before kickoff for Official, Standard and Momentum.
  Models are compared only on the games all three forecast (identical game set, each model's own pregame value).

Retrospective replays (`research/dual/evaluation.json`) are reported separately and labelled as such.

Statistics: winner accuracy, Brier score, log loss, margin error and signed bias, calibration bins, calibration slope
and intercept (logistic fit), segments; paired bootstrap intervals for model differences; CUSUM drift on standardized
residuals. Recommendations follow pre-registered rules (RULES); "no change" is a valid and expected outcome. Nothing
here changes the production model.
"""
from __future__ import annotations

import argparse
import json
import math
import random
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MODELS = ('official', 'standard', 'momentum')
SEED = 20261202
BOOTSTRAP = 2000
EPS = 1e-6
# Pre-registered before any comparison was computed (V10 Pass B). A production change is never automatic.
RULES = {
    'minimum_common_games': 300,          # information-matched authentic games (same data snapshot for all three)
    'confidence': 0.95,                   # paired bootstrap interval must exclude zero
    'metrics': ('brier', 'log_loss'),     # both must improve
    'segment_guard': 'no segment with at least 40 games may be significantly worse',
    # Chosen by simulation of well-calibrated 300-game seasons: about 2% false alarms per season; detects a sustained
    # 15-point probability shift about 60% of the time (k 0.25 / h 5 alarmed in 99% of calibrated seasons).
    'drift_cusum': {'k': 0.5, 'h': 8.0},
}
POWER = {'ACC', 'Big Ten', 'Big 12', 'SEC'}


def _t(value):
    try:
        parsed = datetime.fromisoformat(str(value).replace('Z', '+00:00'))
        return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)
    except (TypeError, ValueError):
        return None


def _clip(p):
    return min(1 - EPS, max(EPS, float(p)))


# ---- metrics -----------------------------------------------------------------------------------------------------
def _sigmoid(z):
    if z >= 0:
        return 1 / (1 + math.exp(-z))
    e = math.exp(z)
    return e / (1 + e)


def logistic_fit(rows, iterations=50, max_step=2.0):
    """Calibration intercept and slope: logit P(home won) = a + b * logit(p). Damped Newton-Raphson, plain Python.
    Returns (None, None) when the fit does not converge to finite values (calibration is then reported unavailable;
    the rest of the evaluation is still published)."""
    xs = [math.log(_clip(r['p']) / (1 - _clip(r['p']))) for r in rows]
    ys = [1.0 if r['won'] else 0.0 for r in rows]
    a, b = 0.0, 1.0
    for _ in range(iterations):
        g0 = g1 = h00 = h01 = h11 = 0.0
        for x, y in zip(xs, ys):
            q = _sigmoid(a + b * x)
            w = q * (1 - q)
            g0 += y - q
            g1 += (y - q) * x
            h00 += w
            h01 += w * x
            h11 += w * x * x
        det = h00 * h11 - h01 * h01
        if abs(det) < 1e-12:
            break
        da, db = (h11 * g0 - h01 * g1) / det, (h00 * g1 - h01 * g0) / det
        scale = max(1.0, max(abs(da), abs(db)) / max_step)
        a, b = a + da / scale, b + db / scale
        if not (math.isfinite(a) and math.isfinite(b)):
            return None, None
        if abs(da) + abs(db) < 1e-9:
            return round(a, 4), round(b, 4)
    return None, None


def metrics(rows, bins=10):
    """rows: {'p': home win probability, 'won': bool, 'margin': predicted home margin, 'actual': actual home margin}."""
    n = len(rows)
    if not n:
        return {'games': 0}
    brier = sum((r['p'] - r['won']) ** 2 for r in rows) / n
    loss = -sum(math.log(_clip(r['p'])) if r['won'] else math.log(1 - _clip(r['p'])) for r in rows) / n
    correct = sum((r['p'] >= 0.5) == r['won'] for r in rows)
    with_margin = [r for r in rows if r.get('margin') is not None and r.get('actual') is not None]
    calibration = []
    for i in range(bins):
        inside = [r for r in rows if i / bins <= r['p'] < (i + 1) / bins or (i == bins - 1 and r['p'] == 1)]
        calibration.append({'bin': i, 'games': len(inside),
                            'mean_predicted': round(sum(r['p'] for r in inside) / len(inside), 4) if inside else None,
                            'observed': round(sum(r['won'] for r in inside) / len(inside), 4) if inside else None})
    ece = sum(abs(c['mean_predicted'] - c['observed']) * c['games'] for c in calibration if c['games']) / n
    intercept, slope = logistic_fit(rows) if n >= 20 else (None, None)
    out = {'games': n, 'winner_accuracy': round(correct / n, 4), 'brier': round(brier, 5), 'log_loss': round(loss, 5),
           'calibration_intercept': intercept, 'calibration_slope': slope, 'expected_calibration_error': round(ece, 4),
           'calibration': calibration}
    if with_margin:
        errors = [r['actual'] - r['margin'] for r in with_margin]
        # Signed bias from the predicted favorite's side: positive means favorites beat the predicted margin.
        fav = [(r['actual'] - r['margin']) * (1 if r['margin'] >= 0 else -1) for r in with_margin]
        out.update(margin_games=len(with_margin), margin_mae=round(sum(abs(e) for e in errors) / len(errors), 3),
                   home_margin_bias=round(sum(errors) / len(errors), 3), favorite_margin_bias=round(sum(fav) / len(fav), 3))
    return out


def bootstrap_difference(pairs, metric, *, resamples=BOOTSTRAP, seed=SEED, confidence=0.95):
    """Paired bootstrap of mean(metric(challenger) - metric(incumbent)) over the same games."""
    diffs = [metric(c) - metric(i) for i, c in pairs]
    if not diffs:
        return None
    rng = random.Random(seed)
    n = len(diffs)
    means = sorted(sum(diffs[rng.randrange(n)] for _ in range(n)) / n for _ in range(resamples))
    lo = means[int((1 - confidence) / 2 * resamples)]
    hi = means[min(resamples - 1, int((1 + confidence) / 2 * resamples))]
    mean = sum(diffs) / n
    sd = math.sqrt(sum((d - mean) ** 2 for d in diffs) / max(1, n - 1))
    needed = math.ceil((1.96 * sd / abs(mean)) ** 2) if mean else None
    return {'mean_difference': round(mean, 5), 'ci95': [round(lo, 5), round(hi, 5)], 'games': n,
            'excludes_zero': lo > 0 or hi < 0, 'games_needed_at_this_effect': needed}


def brier_one(r):
    return (r['p'] - r['won']) ** 2


def log_loss_one(r):
    return -(math.log(_clip(r['p'])) if r['won'] else math.log(1 - _clip(r['p'])))


def correct_one(r):
    return 1.0 if (r['p'] >= 0.5) == r['won'] else 0.0


def cusum(rows, k=0.5, h=8.0):
    """Two-sided CUSUM on standardized residuals z = (won - p) / sqrt(p (1 - p)) in kickoff order. A well-calibrated
    model keeps both sums below h; crossing means the outcomes have drifted from the stated probabilities."""
    hi = lo = 0.0
    alarms = []
    for r in sorted(rows, key=lambda r: r['kickoff']):
        p = _clip(r['p'])
        z = ((1.0 if r['won'] else 0.0) - p) / math.sqrt(p * (1 - p))
        hi, lo = max(0.0, hi + z - k), min(0.0, lo + z + k)
        if hi > h or lo < -h:
            alarms.append({'at': r['kickoff'], 'direction': 'home teams won more often than forecast' if hi > h
                           else 'home teams won less often than forecast'})
            hi = lo = 0.0
    return {'k': k, 'h': h, 'alarms': alarms, 'drift_detected': bool(alarms), 'games': len(rows)}


def weekly(rows):
    by = defaultdict(list)
    for r in rows:
        by[r['week']].append(r)
    out = []
    for week in sorted(w for w in by if w is not None):
        rs = by[week]
        expected = sum(_clip(r['p']) * (1 - _clip(r['p'])) for r in rs) / len(rs)
        out.append({'week': week, 'games': len(rs), 'brier': round(sum(brier_one(r) for r in rs) / len(rs), 4),
                    'expected_brier_if_calibrated': round(expected, 4)})
    return out


# ---- rows ----------------------------------------------------------------------------------------------------
def segment_of(r, conferences):
    hc, ac = conferences.get(r['home']), conferences.get(r['away'])
    power = sum(1 for team, c in ((r['home'], hc), (r['away'], ac)) if c in POWER or team == 'Notre Dame')
    spread = abs(r['margin']) if r.get('margin') is not None else None
    return {
        'matchup': 'power vs power' if power == 2 else 'power vs group' if power == 1 else 'group vs group',
        'predicted_margin': None if spread is None else ('under 3' if spread < 3 else '3 to 7' if spread < 7
                                                         else '7 to 14' if spread < 14 else '14 or more'),
        'site': 'neutral' if r.get('neutral') else 'home',
        'month': r['kickoff'][:7] if r.get('kickoff') else None,
    }


def unique_games(snapshot):
    """The season report's deduplication: a completed row replaces a pending one; conflicting finals are excluded."""
    unique, conflicting = {}, set()
    for g in snapshot['games']:
        key, previous = str(g['game_id']), unique.get(str(g['game_id']))
        if previous is None:
            unique[key] = g
        elif g.get('completed') and previous.get('completed'):
            if any(previous.get(f) != g.get(f) for f in ('home', 'away', 'home_score', 'away_score')):
                conflicting.add(key)
        elif g.get('completed'):
            unique[key] = g
    return unique, conflicting


def reconcile(history, snapshot, fbs, evaluated_ids):
    """Account for every retained Official forecast and every eligible game: nothing disappears silently."""
    from .forecast_ledger import ALIASES
    from .pipeline import _has_verified_pregame_provenance
    unique, conflicting = unique_games(snapshot)
    names = lambda g: (ALIASES.get(g['home'], g['home']), ALIASES.get(g['away'], g['away']))
    forecasts = defaultdict(int)
    for gid, f in history.items():
        g = unique.get(str(gid))
        if g is None:
            reason = 'not in current schedule'
        elif str(gid) in conflicting:
            reason = 'conflicting final scores'
        elif not all(t in fbs for t in names(g)):
            reason = 'not FBS vs FBS'
        elif not g.get('completed'):
            reason = 'not yet played'
        elif g.get('home_score') is None or g.get('away_score') is None:
            reason = 'no final score'
        elif g['home_score'] == g['away_score']:
            reason = 'tie'
        elif str(gid) in evaluated_ids:
            reason = 'evaluated'
        elif not _has_verified_pregame_provenance(g, f):
            reason = 'recorded after kickoff'
        else:
            reason = 'invalid team or probability'
        forecasts[reason] += 1
    first = min((f.get('forecast_recorded_at') for f in history.values() if f.get('forecast_recorded_at')), default=None)
    gaps, by_week = defaultdict(int), defaultdict(lambda: [0, 0])
    for gid, g in unique.items():
        if gid in conflicting or not g.get('completed') or g.get('home_score') is None or g.get('away_score') is None \
                or g['home_score'] == g['away_score'] or not all(t in fbs for t in names(g)):
            continue
        by_week[g.get('week')][0] += 1
        if gid in evaluated_ids:
            by_week[g.get('week')][1] += 1
            continue
        if first and str(g.get('start_date')) < first.replace('+00:00', 'Z')[:19]:
            gaps['before the ledger began'] += 1
        elif gid in history:
            gaps['forecast after kickoff'] += 1
        else:
            gaps['no archived forecast'] += 1
    return {'retained_official_forecasts': len(history), 'forecasts_by_outcome': dict(sorted(forecasts.items())),
            'ledger_began': first, 'duplicate_game_ids_in_snapshot': len(snapshot['games']) - len(unique),
            'conflicting_finals': len(conflicting),
            'eligible_completed_games': sum(v[0] for v in by_week.values()), 'evaluated': len(evaluated_ids),
            'eligible_without_evaluation': dict(sorted(gaps.items())),
            'by_week': [{'week': w, 'eligible': v[0], 'evaluated': v[1]} for w, v in sorted(by_week.items(), key=lambda x: (x[0] is None, x[0]))]}


def ledger_rows(history, snapshot, fbs):
    """Official forecasts recorded before kickoff: exactly the season report's population
    (`pipeline.build_prediction_accuracy`: same deduplication, aliases, provenance rule and FBS roster)."""
    from .forecast_ledger import ALIASES
    from .pipeline import _has_verified_pregame_provenance
    unique, conflicting = unique_games(snapshot)
    out, eligible = [], 0
    for gid, g in unique.items():
        if gid in conflicting or not g.get('completed'):
            continue
        hs, aw = g.get('home_score'), g.get('away_score')
        if hs is None or aw is None or hs == aw:
            continue
        home, away = ALIASES.get(g['home'], g['home']), ALIASES.get(g['away'], g['away'])
        if home not in fbs or away not in fbs:
            continue
        eligible += 1
        f = history.get(gid)
        if not f or not _has_verified_pregame_provenance(g, f):
            continue
        p = f.get('home_win_probability')
        if (f.get('home') != home or f.get('away') != away or isinstance(p, bool)
                or not isinstance(p, (int, float)) or not math.isfinite(p) or not 0 <= p <= 1):
            continue
        margin = f.get('home_margin')
        margin = margin if isinstance(margin, (int, float)) and not isinstance(margin, bool) and math.isfinite(margin) else None
        out.append({'game_id': gid, 'model': 'official', 'p': float(p), 'won': hs > aw, 'margin': margin,
                    'actual': hs - aw, 'home': home, 'away': away,
                    'neutral': bool(g.get('neutral_site') or f.get('neutral_site')),
                    'kickoff': g['start_date'], 'week': g.get('week'), 'source': f.get('source')})
    return out, eligible


def retained_rows(strict, games):
    out = []
    for r in strict.get('scored_rows', []):
        g = games.get(str(r['game_id']))
        if not g:
            continue
        out.append({'game_id': str(r['game_id']), 'model': r['model_id'], 'p': float(r['home_win_probability']),
                    'won': bool(r['home_won']), 'margin': r.get('home_margin'),
                    'actual': g['home_score'] - g['away_score'], 'home': g['home'], 'away': g['away'],
                    'neutral': g.get('neutral_site'), 'kickoff': g['start_date'], 'week': g.get('week'),
                    'evidence': r.get('evidence_kind'), 'source_retrieved_at': r.get('source_retrieved_at')})
    return out


def synchronized_rows(sync, games, fbs):
    """Decision rows from the synchronized archive: for each completed FBS-vs-FBS game, the three forecasts of the last
    set retained (and built) before kickoff. Sets are never selected by outcome."""
    from .forecast_ledger import ALIASES
    from .forecast_sync import last_before_kickoff
    out = []
    for gid, rows in sync.items():
        g = games.get(gid)
        if not g or not g.get('completed') or g.get('home_score') is None or g.get('away_score') is None \
                or g['home_score'] == g['away_score']:
            continue
        home, away = ALIASES.get(g['home'], g['home']), ALIASES.get(g['away'], g['away'])
        if home not in fbs or away not in fbs:
            continue
        chosen = last_before_kickoff(rows, g['start_date'])
        if not chosen or (chosen['home'], chosen['away']) != (home, away):
            continue
        for m in MODELS:
            f = chosen['models'][m]
            out.append({'game_id': gid, 'model': m, 'p': float(f['home_win_probability']), 'won': g['home_score'] > g['away_score'],
                        'margin': f.get('home_margin'), 'actual': g['home_score'] - g['away_score'], 'home': home, 'away': away,
                        'neutral': g.get('neutral_site'), 'kickoff': g['start_date'], 'week': g.get('week'),
                        'evidence': 'v10_synchronized', 'source_retrieved_at': chosen['source_retrieved_at']})
    return out


def information_gaps(by, common):
    """Hours between the newest and oldest data snapshot behind the three forecasts of each common game."""
    out = []
    for g in common:
        times = [_t(by[g][m].get('source_retrieved_at')) for m in MODELS]
        out.append(None if None in times else round((max(times) - min(times)).total_seconds() / 3600, 1))
    return out


def matched(rows):
    """Keep only games whose three retained forecasts were built from the same data snapshot."""
    by = defaultdict(dict)
    for r in rows:
        by[r['game_id']][r['model']] = r
    keep = {g for g, m in by.items() if all(k in m for k in MODELS)
            and len({m[k].get('source_retrieved_at') for k in MODELS}) == 1 and m['official'].get('source_retrieved_at')}
    return [r for r in rows if r['game_id'] in keep]


# ---- evaluation ----------------------------------------------------------------------------------------------
def segments(rows, conferences, minimum=10):
    groups = defaultdict(list)
    for r in rows:
        for name, value in segment_of(r, conferences).items():
            if value is not None:
                groups[(name, value)].append(r)
    out = []
    overall = sum(brier_one(r) for r in rows) / len(rows) if rows else 0
    for (name, value), rs in sorted(groups.items()):
        if len(rs) < minimum:
            out.append({'segment': name, 'value': value, 'games': len(rs), 'note': 'fewer than 10 games: not evaluated'})
            continue
        m = metrics(rs)
        out.append({'segment': name, 'value': value, 'games': len(rs), 'winner_accuracy': m['winner_accuracy'],
                    'brier': m['brier'], 'brier_vs_overall': round(m['brier'] - overall, 4),
                    'home_margin_bias': m.get('home_margin_bias')})
    return out


def compare(retained):
    by = defaultdict(dict)
    for r in retained:
        by[r['game_id']][r['model']] = r
    common = sorted(g for g, models in by.items() if all(m in models for m in MODELS))
    out = {'common_games': len(common), 'models': {m: metrics([by[g][m] for g in common]) for m in MODELS},
           'differences_vs_official': {}}
    for m in ('standard', 'momentum'):
        pairs = [(by[g]['official'], by[g][m]) for g in common]
        out['differences_vs_official'][m] = {
            'brier': bootstrap_difference(pairs, brier_one), 'log_loss': bootstrap_difference(pairs, log_loss_one),
            'winner_accuracy': bootstrap_difference(pairs, correct_one)}
    return out, common, by


def segment_harm(by, common, model, conferences, minimum=40):
    """Pre-registered segment guard: on each identical segment cohort of at least `minimum` games, the paired
    challenger-minus-Official Brier difference; a segment is harmed when its 95% interval lies entirely above zero."""
    cohorts = defaultdict(list)
    for g in common:
        for name, value in segment_of(by[g]['official'], conferences).items():
            cohorts[(name, value)].append((by[g]['official'], by[g][model]))
    harmed = []
    for (name, value), pairs in sorted(cohorts.items()):
        if len(pairs) < minimum:
            continue
        d = bootstrap_difference(pairs, brier_one)
        if d and d['ci95'][0] > 0:
            harmed.append({'segment': name, 'value': value, 'games': len(pairs), 'brier': d})
    return harmed


def recommend(baseline, comparison, drift, by, common, conferences):
    reasons, decision = [], 'no_change'
    n = comparison['common_games']
    candidates = []
    for m, diff in comparison['differences_vs_official'].items():
        b, l = diff['brier'], diff['log_loss']
        better = bool(b and l and b['excludes_zero'] and l['excludes_zero'] and b['mean_difference'] < 0 and l['mean_difference'] < 0)
        if better:
            candidates.append(m)
        if b:
            reasons.append(f"{m.title()} vs Official on {n} common games: Brier difference {b['mean_difference']:+.4f} "
                           f"(95% interval {b['ci95'][0]:+.4f} to {b['ci95'][1]:+.4f})"
                           + (f"; about {b['games_needed_at_this_effect']} games would be needed to resolve an effect this size"
                              if b['games_needed_at_this_effect'] else ''))
    if n < RULES['minimum_common_games']:
        reasons.append(f"Preliminary evidence: {n} common authentic games, below the pre-registered minimum of "
                       f"{RULES['minimum_common_games']}. No model is recommended over the incumbent.")
    elif candidates:
        guarded = []
        for m in candidates:
            harmed = segment_harm(by, common, m, conferences)
            if harmed:
                reasons.append(f"{m.title()} is significantly worse than Official in: "
                               + '; '.join(f"{h['segment']} {h['value']} ({h['games']} games, Brier "
                                           f"{h['brier']['mean_difference']:+.4f})" for h in harmed))
            else:
                guarded.append(m)
        if guarded:
            decision = 'owner_review'
            reasons.append(f"Evidence favors {', '.join(guarded)} on both Brier and log loss; an owner decision is required "
                           "(no automatic change).")
    if drift['drift_detected']:
        reasons.append('Calibration drift detected in the incumbent (CUSUM alarm): investigate before any change.')
        if decision == 'no_change':
            decision = 'investigate'
    slope = baseline.get('calibration_slope')
    if slope is not None and baseline['games'] >= 100 and not 0.8 <= slope <= 1.2:
        reasons.append(f"Incumbent calibration slope {slope} lies outside 0.8-1.2: probabilities are "
                       f"{'too extreme' if slope < 1 else 'too cautious'}; review recommended, no automatic change.")
        if decision == 'no_change':
            decision = 'investigate'
    return {'decision': decision, 'rules': RULES, 'reasons': reasons,
            'production_change': 'none (any methodology change requires explicit owner approval)'}


def build(root=ROOT):
    import sys
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))
    from scripts.v9_accountability import evaluate as strict_evaluate
    report = json.loads((root / 'data' / 'season-2026-report.json').read_text())
    snapshot = json.loads((root / 'data' / 'cfbd-2026-games.json').read_text())
    history = json.loads((root / 'data' / 'pregame-2026-history.json').read_text())
    from .parity import load_baseline
    roster, _ = load_baseline()
    fbs = {t['name'] for t in roster}
    games = {str(g['game_id']): g for g in snapshot['games']}
    archive = root / 'docs' / 'evidence' / 'v9' / 'pregame'
    retained_files = [json.loads(p.read_text()) for p in sorted(archive.glob('*.json'))] if archive.exists() else []
    strict = strict_evaluate(history, retained_files, snapshot, fbs)
    conferences = {}
    for conf, rows in (report.get('conference_standings') or {}).items():
        for row in rows:
            conferences[row['team']] = conf
    ledger, eligible = ledger_rows(history, snapshot, fbs)
    retained = retained_rows(strict, games)
    baseline = metrics(ledger)
    as_retained, retained_common, retained_by = compare(retained)
    gaps = information_gaps(retained_by, retained_common)
    # Information-matched cohort: the same V9 validation applied to the retained archive alone (each model's forecast
    # as retained at one refresh), then only games whose three forecasts share one data snapshot.
    archive_only = retained_rows(strict_evaluate({}, retained_files, snapshot, fbs), games)
    # Preferred: the synchronized archive (all three models retained together at every refresh, last set before
    # kickoff). Games without a synchronized set fall back to first retentions that happen to share one snapshot.
    from .forecast_sync import ARCHIVE, load as load_sync
    synced = synchronized_rows(load_sync(root / ARCHIVE), games, fbs)
    synced_games = {r['game_id'] for r in synced}
    decision = synced + [r for r in matched(archive_only) if r['game_id'] not in synced_games]
    comparison, common, by = compare(decision)
    drift = cusum(ledger, **RULES['drift_cusum'])
    recent = sorted({r['week'] for r in ledger if r['week'] is not None})[-4:]
    recent_rows = [r for r in ledger if r['week'] in recent]
    earlier_rows = [r for r in ledger if r['week'] not in recent]
    retrospective = None
    dual = root / 'research' / 'dual' / 'evaluation.json'
    if dual.exists():
        d = json.loads(dual.read_text())
        retrospective = {'label': 'retrospective replay: computed after the fact from pre-week data; not authentic forecasts',
                         'pooled_2017_2025': d.get('pooled_2017_2025'), 'protocol': d.get('protocol')}
    return {
        'schema_version': 1, 'generated_at': datetime.now(timezone.utc).isoformat(timespec='seconds'),
        'outcomes_as_of': snapshot.get('retrieved_at'),
        'incumbent_baseline': {'tier': 'ledger: Official forecasts recorded before kickoff, completed FBS-vs-FBS games',
                               'eligible_completed_games': eligible,
                               'forecast_coverage': round(len(ledger) / eligible, 4) if eligible else None,
                               **baseline, 'segments': segments(ledger, conferences),
                               'recent_vs_earlier': {'recent_weeks': recent, 'recent': metrics(recent_rows),
                                                     'earlier': {k: v for k, v in metrics(earlier_rows).items() if k != 'calibration'}}},
        'coverage_reconciliation': reconcile(history, snapshot, fbs, {r['game_id'] for r in ledger}),
        'model_comparison': {'tier': 'information-matched: three retained pregame forecasts built from the same data snapshot',
                             'sources': {'synchronized_archive_games': len(synced_games),
                                         'first_retention_matched_games': len(common) - len(synced_games & set(common))},
                             'status': 'preliminary' if comparison['common_games'] < RULES['minimum_common_games'] else 'sufficient',
                             **comparison,
                             'as_retained': {'note': 'Earliest authentic forecast of each model; the three were often built from '
                                                     'different data snapshots, so this cohort cannot rank the models',
                                             'common_games': as_retained['common_games'],
                                             'information_matched_games': sum(1 for x in gaps if x == 0),
                                             'snapshot_gap_hours': {'median': sorted(x for x in gaps if x is not None)[len(gaps) // 2] if gaps else None,
                                                                    'max': max((x for x in gaps if x is not None), default=None)},
                                             'models': {m: {k: v for k, v in as_retained['models'][m].items() if k != 'calibration'} for m in MODELS},
                                             'differences_vs_official': as_retained['differences_vs_official']}, 'scored_per_model': {m: strict['models'].get(m, {}) and strict['models'][m].get('games') for m in MODELS},
                             'exclusions': strict.get('exclusions')},
        'drift': {'incumbent': drift, 'weekly': weekly(ledger)},
        'recommendation': recommend(baseline, comparison, drift, by, common, conferences),
        'retrospective': retrospective,
        'limitations': [
            'Authentic forecasts began mid-season: the ledger covers part of the 2026 season only.',
            'Model comparisons that can support a decision use only games whose three retained pregame forecasts were built '
            'from the same data snapshot; the earliest-forecast cohort is descriptive only.',
            'Retrospective replays are reported separately and never mixed with authentic forecasts.',
            'Bootstrap intervals assume games are exchangeable; same-week games share conditions.',
        ],
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('--output', type=Path, required=True)
    args = ap.parse_args(argv)
    doc = build()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(doc, indent=1, allow_nan=False) + '\n')
    b, c, r = doc['incumbent_baseline'], doc['model_comparison'], doc['recommendation']
    print(f"incumbent: {b['games']} games, accuracy {b.get('winner_accuracy')}, Brier {b.get('brier')}; "
          f"common games {c['common_games']} ({c['status']}); drift {doc['drift']['incumbent']['drift_detected']}; "
          f"recommendation {r['decision']}")
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
