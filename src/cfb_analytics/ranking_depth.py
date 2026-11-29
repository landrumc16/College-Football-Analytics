"""Ranking depth, consistency and expectation measures from the verified weekly AP and Coaches poll archive.

Descriptive measures (per program, per poll, over the selected seasons):
  movement      preseason-to-season-end change (unranked counted as 26, as in the Hype Index)
  standing      average rank when ranked; share of observed poll weeks ranked; weeks in the Top 5 / 10 / 25
  extremes      best and worst ranking held (with season); largest preseason-to-end fall and rise
  churn         entries into and exits from the Top 25 between consecutive observed weeks
  consistency   mean absolute week-to-week change while ranked in consecutive observed weeks
  elite         seasons starting in the preseason Top 10, and how many finished in the same or a better tier
                (tiers: 1-5, 6-10, 11-25, unranked) - a preseason No. 1 that finishes No. 4 has met expectations

Unknown is never unranked: weeks a source does not cover and team-weeks the sources dispute are skipped.

Proposed grades (peer midrank percentiles, the same grading as the Report Cards; no hand-set weights):
  Expectation   mean over every season and poll of places finished better than expected. A preseason-ranked
                season is measured against the average finish of all graded programs that started in the same band
                (from completed seasons), so a preseason No. 1 is compared with what top-5 starts usually achieve, not
                with No. 1 itself - no ceiling penalty for elite programs. A preseason-unranked season is expected to
                stay unranked: staying scores 0 and finishing ranked earns 26 minus the final rank, so programs that
                start unranked and substantially exceed expectations are recognized.
  Poll Standing mean weekly poll points (26 - rank when ranked, 0 when unranked) over every observed week: how high
                and how often a program was ranked. Depth (Top 5/10 weeks) and presence are summarized once here,
                not added again as separate scores.
Consistency and churn are reported, not graded: they depend on how many weeks a program was ranked and are
strongly tied to standing, so grading them separately would double-count.
"""
from __future__ import annotations

from math import fsum

BANDS = ((1, 5, '1-5'), (6, 10, '6-10'), (11, 15, '11-15'), (16, 20, '16-20'), (21, 25, '21-25'))
UNRANKED = 26


def band(rank):
    return next((label for low, high, label in BANDS if rank is not None and low <= rank <= high), 'NR')


def tier(rank):
    return 4 if rank is None else 1 if rank <= 5 else 2 if rank <= 10 else 3


UNKNOWN, INELIGIBLE = 'unknown', 'ineligible'


def season_series(weeks, team):
    """Weekly status per poll release: a rank, None (unranked), UNKNOWN (missing poll or disputed team-week) or
    INELIGIBLE (administratively removed from the poll, e.g. 2020 postponements). Only ranks and None are observed."""
    series = []
    for week in weeks:
        if week['ranks'] is None or team in week['excluded']:
            series.append(UNKNOWN)
        elif team in week.get('ineligible', ()):
            series.append(INELIGIBLE)
        else:
            series.append(week['ranks'].get(team))
    return series


def observed(series):
    return [r for r in series if r not in (UNKNOWN, INELIGIBLE)]


def endpoints(weeks, team):
    """Preseason rank and season-end rank (final poll, else the latest official poll) or None when unknown."""
    first, last = weeks[0], next((w for w in reversed(weeks) if w['ranks'] is not None), None)
    known = lambda w: w is not None and w['ranks'] is not None and team not in w['excluded']
    return (first['ranks'].get(team) if known(first) else 'unknown',
            last['ranks'].get(team) if known(last) else 'unknown')


def program_poll_metrics(archive, team, poll, seasons):
    m = {'seasons': 0, 'weeks': 0, 'weeks_ranked': 0, 'top5': 0, 'top10': 0, 'entries': 0, 'exits': 0,
         'best': None, 'worst': None, 'largest_fall': None, 'largest_rise': None, 'movement': 0,
         'elite_seasons': 0, 'elite_met': 0, 'dropouts_top5': 0, 'dropouts_top10': 0, 'dropout_max': None,
         'entry_max': None, 'largest_weekly_rise': None, 'largest_weekly_drop': None, 'places_gained': 0,
         'places_lost': 0, 'streak': None, 'streak_unconfirmed': None, 'breakthroughs': 0, 'best_breakthrough': None,
         'administrative_removals': [], 'reinstatements': 0}
    ranks, moves, rows, drops, entries = [], [], [], [], []
    confirmed = provisional = None                       # [length, first season, last season(, unconfirmed polls)]
    for season in seasons:
        weeks = archive['seasons'][str(season)][poll]
        series = season_series(weeks, team)
        pre, end = endpoints(weeks, team)
        if pre == 'unknown' or end == 'unknown':
            continue
        seen = observed(series)
        m['seasons'] += 1
        m['weeks'] += len(seen)
        ranked = [r for r in seen if r is not None]
        m['weeks_ranked'] += len(ranked)
        m['top5'] += sum(r <= 5 for r in ranked)
        m['top10'] += sum(r <= 10 for r in ranked)
        ranks += ranked
        known = [r for r in series if r != UNKNOWN]      # transitions skip unknown releases, never treat them as unranked
        for a, b in zip(known, known[1:]):
            if b == INELIGIBLE and a not in (None, INELIGIBLE):
                m['administrative_removals'].append([season, a])     # not a performance dropout
                continue
            if a == INELIGIBLE:
                m['reinstatements'] += b not in (None, INELIGIBLE)    # back in the poll: not an entry
                continue
            if b == INELIGIBLE:
                continue
            if a is not None and b is None:                 # weekly Top 25 dropout; severity with unranked = 26
                severity = UNRANKED - a
                drops.append(severity)
                m['exits'] += 1
                m['dropouts_top5'] += a <= 5
                m['dropouts_top10'] += a <= 10
                if m['dropout_max'] is None or severity > m['dropout_max'][0]:
                    m['dropout_max'] = [severity, season, a]
            elif a is None and b is not None:               # entry; magnitude with unranked = 26
                gain = UNRANKED - b
                entries.append(gain)
                m['entries'] += 1
                if m['entry_max'] is None or gain > m['entry_max'][0]:
                    m['entry_max'] = [gain, season, b]
            elif a is not None:
                moves.append(abs(b - a))
                m['places_gained'] += max(a - b, 0)
                m['places_lost'] += max(b - a, 0)
            if a is not None or b is not None:
                change = (a or UNRANKED) - (b or UNRANKED)
                if change > 0 and (m['largest_weekly_rise'] is None or change > m['largest_weekly_rise'][0]):
                    m['largest_weekly_rise'] = [change, season, a, b]
                if change < 0 and (m['largest_weekly_drop'] is None or -change > m['largest_weekly_drop'][0]):
                    m['largest_weekly_drop'] = [-change, season, a, b]
        for r in series:   # consecutive ranked poll releases, in release order across seasons (final -> next preseason)
            if r in (None, INELIGIBLE):
                confirmed = provisional = None
                continue
            if r == UNKNOWN:                                # cannot confirm: the confirmed run ends, the provisional run waits
                confirmed = None
                if provisional:
                    provisional[3] += 1
                continue
            confirmed = [confirmed[0] + 1, confirmed[1], season] if confirmed else [1, season, season]
            provisional = [provisional[0] + 1, provisional[1], season, provisional[3]] if provisional else [1, season, season, 0]
            if m['streak'] is None or confirmed[0] > m['streak'][0]:
                m['streak'] = list(confirmed)
            if provisional[3] and provisional[0] > m['streak'][0] and (
                    m['streak_unconfirmed'] is None or provisional[0] > m['streak_unconfirmed'][0]):
                m['streak_unconfirmed'] = list(provisional)
        if ranked:
            if m['best'] is None or min(ranked) < m['best'][0]:
                m['best'] = [min(ranked), season]
            if m['worst'] is None or max(ranked) > m['worst'][0]:
                m['worst'] = [max(ranked), season]
        change = (pre or UNRANKED) - (end or UNRANKED)
        m['movement'] += change
        if pre is not None and change < 0 and (m['largest_fall'] is None or change < -m['largest_fall'][0]):
            m['largest_fall'] = [-change, season, pre, end]
        if change > 0 and (m['largest_rise'] is None or change > m['largest_rise'][0]):
            m['largest_rise'] = [change, season, pre, end]
        if pre is not None and pre <= 10:
            m['elite_seasons'] += 1
            m['elite_met'] += tier(end) <= tier(pre)
        if pre is None and end is not None:                 # began unranked, finished ranked
            m['breakthroughs'] += 1
            if m['best_breakthrough'] is None or end < m['best_breakthrough'][1]:
                m['best_breakthrough'] = [season, end]
        rows.append([season, pre, end, min(ranked) if ranked else None, max(ranked) if ranked else None,
                     len(ranked), len(seen)])
    m['avg_rank_ranked'] = round(fsum(ranks) / len(ranks), 2) if ranks else None
    m['pct_weeks_ranked'] = round(m['weeks_ranked'] / m['weeks'], 4) if m['weeks'] else None
    m['volatility'] = round(fsum(moves) / len(moves), 2) if moves else None
    m['dropout_avg'] = round(fsum(drops) / len(drops), 2) if drops else None
    m['entry_avg'] = round(fsum(entries) / len(entries), 2) if entries else None
    m['top25'] = m['weeks_ranked']
    return m, rows


def expectation_curve(archive, teams, seasons):
    """Average season-end rank (unranked = 26) for each preseason band, pooled over both polls and all graded teams.

    Only seasons that began with a preseason ranking carry an expectation; the curve is fixed on completed seasons.
    """
    totals = {}
    for season in seasons:
        for poll in ('AP', 'Coaches'):
            weeks = archive['seasons'][str(season)][poll]
            for team in teams:
                pre, end = endpoints(weeks, team)
                if pre in (None, 'unknown') or end == 'unknown':
                    continue
                totals.setdefault(band(pre), []).append(end or UNRANKED)
    return {b: round(fsum(v) / len(v), 4) for b, v in totals.items()}


def expectation_residual(curve, pre, end):
    """Places better (+) or worse (-) than expected at season end.

    Preseason-ranked: against the average finish of programs that started in the same band. Preseason-unranked: the
    expectation is to stay unranked, so staying unranked scores 0 and finishing ranked earns 26 minus the final rank.
    """
    expected = curve[band(pre)] if pre is not None else UNRANKED
    return expected - (end or UNRANKED)


def percentiles(values):
    """Midrank percentile, identical to the Report Card scoring (ties share a score)."""
    ordered = list(values.values())
    return {t: 100 * (sum(x < v for x in ordered) + (sum(x == v for x in ordered) - 1) / 2) / (len(ordered) - 1)
            for t, v in values.items()}


def build(archive, teams, *, completed_through, current_season, letter_grade, graded):
    """Both views. `graded` = programs with complete coverage (the Report Card peer set for grades)."""
    views = {}
    curve = expectation_curve(archive, graded, range(archive['first_season'], completed_through + 1))
    for view, last in (('completed', completed_through), ('current', current_season)):
        seasons = list(range(archive['first_season'], last + 1))
        programs, expectation, standing, samples = {}, {}, {}, {}
        for team in teams:
            entry = {}
            for poll in ('AP', 'Coaches'):
                metrics, rows = program_poll_metrics(archive, team, poll, seasons)
                entry[poll] = metrics
                if view == 'current':
                    entry.setdefault('rows', {})[poll] = rows
                    entry.setdefault('season_now', {})[poll] = program_poll_metrics(archive, team, poll, [last])[0]
            programs[team] = entry
            if team in graded and all(entry[p]['seasons'] == len(seasons) for p in ('AP', 'Coaches')):
                diffs, points, ranked_starts = [], [], 0
                for season in seasons:
                    for poll in ('AP', 'Coaches'):
                        weeks = archive['seasons'][str(season)][poll]
                        pre, end = endpoints(weeks, team)
                        diffs.append(expectation_residual(curve, pre, end))
                        ranked_starts += pre is not None
                        points += [UNRANKED - r if r is not None else 0 for r in observed(season_series(weeks, team))]
                expectation[team] = fsum(diffs) / len(diffs)
                samples[team] = ranked_starts
                standing[team] = fsum(points) / len(points)
        for name, values in (('expectation', expectation), ('standing', standing)):
            scores = percentiles(values)
            for team, score in scores.items():
                programs[team].setdefault('grades', {})[name] = {'value': round(values[team], 4), 'score': score,
                                                                 'grade': letter_grade(score)}
                if name == 'expectation':
                    programs[team]['grades'][name]['n'] = samples[team]
        views[view] = {'period': [archive['first_season'], last], 'graded': {'expectation': len(expectation), 'standing': len(standing)},
                       'programs': programs}
    return {'expectation_curve': curve, 'views': views}
