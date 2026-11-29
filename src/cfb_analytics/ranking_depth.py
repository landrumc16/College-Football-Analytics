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
  Expectation   over seasons that began with a preseason ranking: mean of (average season-end rank of programs in
                the same preseason band - actual end rank). The average comes from all graded programs' completed
                seasons, so a preseason No. 1 is measured against what preseason No. 1-5 teams usually achieve, not
                against No. 1 itself. This removes the ceiling that makes the existing Hype Grade penalize
                consistently elite programs. Programs with fewer than three preseason-ranked season-polls are N/A
                (no meaningful expectations); breakthroughs from unranked remain visible as Top 25 entries.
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
MIN_EXPECTATIONS = 3          # preseason-ranked season-polls needed for an Expectation grade (else N/A)


def band(rank):
    return next((label for low, high, label in BANDS if rank is not None and low <= rank <= high), 'NR')


def tier(rank):
    return 4 if rank is None else 1 if rank <= 5 else 2 if rank <= 10 else 3


def season_series(weeks, team):
    """Observed weekly ranks for a team: list of rank-or-None, skipping missing weeks and disputed team-weeks."""
    series = []
    for week in weeks:
        if week['ranks'] is None or team in week['excluded']:
            continue
        series.append(week['ranks'].get(team))
    return series


def endpoints(weeks, team):
    """Preseason rank and season-end rank (final poll, else the latest official poll) or None when unknown."""
    first, last = weeks[0], next((w for w in reversed(weeks) if w['ranks'] is not None), None)
    known = lambda w: w is not None and w['ranks'] is not None and team not in w['excluded']
    return (first['ranks'].get(team) if known(first) else 'unknown',
            last['ranks'].get(team) if known(last) else 'unknown')


def program_poll_metrics(archive, team, poll, seasons):
    m = {'seasons': 0, 'weeks': 0, 'weeks_ranked': 0, 'top5': 0, 'top10': 0, 'entries': 0, 'exits': 0,
         'best': None, 'worst': None, 'largest_fall': None, 'largest_rise': None, 'movement': 0,
         'elite_seasons': 0, 'elite_met': 0}
    ranks, moves, rows = [], [], []
    for season in seasons:
        weeks = archive['seasons'][str(season)][poll]
        series = season_series(weeks, team)
        pre, end = endpoints(weeks, team)
        if pre == 'unknown' or end == 'unknown':
            continue
        m['seasons'] += 1
        m['weeks'] += len(series)
        ranked = [r for r in series if r is not None]
        m['weeks_ranked'] += len(ranked)
        m['top5'] += sum(r <= 5 for r in ranked)
        m['top10'] += sum(r <= 10 for r in ranked)
        ranks += ranked
        for a, b in zip(series, series[1:]):
            m['entries'] += a is None and b is not None
            m['exits'] += a is not None and b is None
            if a is not None and b is not None:
                moves.append(abs(b - a))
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
        rows.append([season, pre, end, min(ranked) if ranked else None, max(ranked) if ranked else None,
                     len(ranked), len(series)])
    m['avg_rank_ranked'] = round(fsum(ranks) / len(ranks), 2) if ranks else None
    m['pct_weeks_ranked'] = round(m['weeks_ranked'] / m['weeks'], 4) if m['weeks'] else None
    m['volatility'] = round(fsum(moves) / len(moves), 2) if moves else None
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
            programs[team] = entry
            if team in graded and all(entry[p]['seasons'] == len(seasons) for p in ('AP', 'Coaches')):
                diffs, points = [], []
                for season in seasons:
                    for poll in ('AP', 'Coaches'):
                        weeks = archive['seasons'][str(season)][poll]
                        pre, end = endpoints(weeks, team)
                        if pre is not None:
                            diffs.append(curve[band(pre)] - (end or UNRANKED))
                        points += [UNRANKED - r if r is not None else 0 for r in season_series(weeks, team)]
                if len(diffs) >= MIN_EXPECTATIONS:
                    expectation[team] = fsum(diffs) / len(diffs)
                    samples[team] = len(diffs)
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
