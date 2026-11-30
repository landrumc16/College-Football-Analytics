"""Publish ranking depth, consistency and the proposed Expectation and Poll Standing grades (offline).

Reads the verified weekly poll archive and the published Report Cards; writes web/public/hype-ranking-depth.json.
With --append-latest, first adds the latest official 2026 poll (data/poll-2026-snapshot.json) to the archive as
the newest week when it is new, so the current season updates automatically when polls are released.
"""
from __future__ import annotations

import argparse
import json

from cfb_analytics.ranking_depth import build
from cfb_analytics.v5_program_report_card import letter_grade
from scripts.build_weekly_poll_archive import OUT as ARCHIVE, append_latest
from scripts.reconcile_v5_historical_sources import ROOT, read

PUBLISHED = ROOT / 'web/public/hype-ranking-depth.json'
METHOD = ("Weekly AP and Coaches polls from 2016, each week confirmed by two publishers. Weeks a source lacks, and "
          "team-weeks the sources dispute, are skipped, never counted as unranked. Expectation scores every season and "
          "poll: a preseason-ranked season is compared with the average finish of all programs that started in the same "
          "band (1-5, 6-10, 11-15, 16-20, 21-25), so elite programs are not penalized for having no room to rise; a "
          "preseason-unranked season is expected to stay unranked, so staying scores 0 and finishing ranked earns 26 "
          "minus the final rank. Poll Standing averages weekly poll points (26 minus rank; 0 when unranked) across every "
          "week. Both are percentiles among FBS programs with full coverage and are kept separate. Dropout and entry "
          "sizes treat unranked as No. 26. Administrative removals (at least five ranked teams leaving one poll without "
          "having played, as in 2020 when postponed conferences were dropped) are reported separately and never "
          "counted as dropouts or entries. Streaks count consecutive ranked poll releases, across seasons from the final "
          "poll to the next preseason poll; a missing or disputed poll ends the confirmed streak, and any longer "
          "possible streak is shown with its unconfirmed polls. Consistency, dropouts and entries are shown, not "
          "graded, to avoid double-counting.")
COPY = {'tiles': ['Average rank when ranked', 'Best / worst ranking', 'Longest run of ranked poll releases', 'Elite expectations met',
                  'Top 25 dropouts (average / worst)', 'Top 25 entries (average / best)'],
        'columns': ['Season', 'Preseason', 'End', 'Best', 'Worst', 'Weeks Ranked'],
        'table': ['Expectation', 'Poll Standing', 'Weeks Ranked'],
        'details': 'Season-by-Season Rankings and Movement', 'method_title': 'How Ranking Depth Is Measured',
        # Table guides for the Report Card explorer ({last}, {poll} filled on the page; **bold**).
        'guides': {
            'hype': ['**How to read:** counts are seasons, 2016–{last}, in the {poll} Poll. A higher **Hype Grade** means '
                     'finishing above preseason expectations more often than other FBS programs; it does not measure '
                     'popularity or strength.',
                     'Column Definitions and How the Grade Is Calculated',
                     '**Preseason Top 25**: started ranked. **Retained**: started and finished ranked. **Dropped Out**: '
                     'started ranked, finished unranked. **New Entrants**: started unranked, finished ranked. **Expectation** '
                     '(proposed) compares finishes with what similar preseason starts usually achieve; **Poll Standing** '
                     '(proposed) reflects how high and how often a program was ranked each week. Each season and poll scores '
                     'preseason rank minus final rank (unranked counts as 26). The average across all seasons and both polls '
                     'becomes a midrank percentile among FBS programs with full coverage, then a letter grade. Teams that start '
                     'near No. 1 have little room to beat expectations, so elite programs can grade low; the proposed '
                     'Expectation grade removes that ceiling.'],
            'trajectory': ['**How to read:** FBS win percentages over the last 3, 5 and 10 seasons through {last} (2020 '
                           'excluded). **Direction**: whether win rates are rising or falling. A higher **Trajectory Grade** '
                           'means improving faster than other FBS programs.',
                           'How the Trajectory Grade Is Calculated',
                           'The mean annual win-rate change across the 3, 5 and 10-season windows (within ±1 point per year '
                           'is stable), as a midrank percentile among FBS programs with full coverage.']}}
FOCUS = ['Texas Tech', 'Alabama', 'Georgia', 'Ohio State', 'Indiana', 'Baylor', 'Vanderbilt']


def rk(v):
    return 'NR' if v is None else f'No. {v}'


def grade_text(g):
    return f"{g['grade']} ({g['score']:.0f})" if g else 'N/A'


def plural(n, word, many=None):
    return f"{n} {word if n == 1 else many or word + 's'}"


def show(entry, poll, period, provisional, latest):
    """Display strings for one program, poll and view (the page renders these as data, keeping the bundle small)."""
    s, g = entry[poll], entry.get('grades', {})
    pct = round(100 * s['pct_weeks_ranked']) if s['pct_weeks_ranked'] is not None else 0
    say = (f"Ranked in {pct}% of {s['weeks']} poll weeks ({s['top10']} in the Top 10, {s['top5']} in the Top 5). "
           f"Expectation {grade_text(g.get('expectation'))}; Poll Standing {grade_text(g.get('standing'))}.")
    streak = s['streak']
    tiles = [s['avg_rank_ranked'] or 'Never ranked',
             f"{rk(s['best'][0])} ({s['best'][1]}) / {rk(s['worst'][0])} ({s['worst'][1]})" if s['best'] else 'Never ranked',
             (f"{streak[0]} in a row " + (f"({streak[1]})" if streak[1] == streak[2] else f"({streak[1]}–{streak[2]})")
              + (f"; possibly {s['streak_unconfirmed'][0]} with {plural(s['streak_unconfirmed'][3], 'unconfirmed poll')}" if s['streak_unconfirmed'] else '')) if streak else 'None',
             f"{s['elite_met']} of {s['elite_seasons']}" if s['elite_seasons'] else 'No preseason Top 10',
             f"{s['exits']} ({s['dropout_avg']} / {s['dropout_max'][0]} places)" if s['exits'] else 'None',
             f"{s['entries']} ({s['entry_avg']} / {s['entry_max'][0]} places)" if s['entries'] else 'None']
    move = lambda x, verb: (f"{x[0]} places ({x[1]}: {rk(x[2])} to {rk(x[3])})" if x else 'none')
    detail = [f"Largest preseason-to-end fall: {move(s['largest_fall'], 'fall')}. Largest rise: {move(s['largest_rise'], 'rise')}.",
              f"Top 25 dropouts: {s['exits']} (from the Top 5: {s['dropouts_top5']}; Top 10: {s['dropouts_top10']})"
              + (f"; average severity {s['dropout_avg']} places; worst {s['dropout_max'][0]} places ({s['dropout_max'][1]}, from {rk(s['dropout_max'][2])})." if s['exits'] else '.'),
              f"Top 25 entries: {s['entries']}" + (f"; average {s['entry_avg']} places; best entered at {rk(s['entry_max'][2])} ({s['entry_max'][1]})." if s['entries'] else '.')
              + (f" Seasons that began unranked and finished ranked: {s['breakthroughs']} (best: {rk(s['best_breakthrough'][1])} in {s['best_breakthrough'][0]})." if s['breakthroughs'] else ''),
              *([f"Administrative poll removals (not performance dropouts): "
                 + '; '.join(f"{y}, from {rk(r)}" for y, r in s['administrative_removals'])
                 + f"; returned to the poll {plural(s['reinstatements'], 'time')}."] if s['administrative_removals'] else []),
              f"Largest single-week rise: {move(s['largest_weekly_rise'], 'rise')}; drop: {move(s['largest_weekly_drop'], 'drop')}. "
              f"While ranked: {s['places_gained']} places gained, {s['places_lost']} lost; average weekly move {s['volatility'] if s['volatility'] is not None else 'N/A'} places."]
    out = {'head': f"Ranking Depth · {poll}, {period[0]}–{period[1]}", 'say': say, 'tiles': tiles, 'detail': detail,
           'cells': [grade_text(g.get('expectation')), grade_text(g.get('standing')), f'{pct}%' if s['weeks'] else 'N/A']}
    rows = entry.get('rows', {}).get(poll, [])
    out['rows'] = [[f"{r[0]}*" if provisional and r[0] == period[1] else str(r[0]), rk(r[1]), rk(r[2]), rk(r[3]), rk(r[4]), f"{r[5]} of {r[6]}"]
                   for r in rows if r[0] <= period[1]]
    now = entry.get('season_now', {}).get(poll)
    if now is not None and now['weeks']:
        season = period[1]
        out['now'] = (f"{season} so far{' (provisional)' if provisional else ''}: "
                      + (f"ranked {now['weeks_ranked']} of {now['weeks']} weeks, average {rk(round(now['avg_rank_ranked']))}, best {rk(now['best'][0])}, "
                         f"worst {rk(now['worst'][0])}; average weekly move {now['volatility'] if now['volatility'] is not None else 'N/A'} places; "
                         f"{plural(now['exits'], 'dropout')}, {plural(now['entries'], 'entry', 'entries')}." if now['weeks_ranked'] else f"unranked in all {now['weeks']} poll weeks."))
        if provisional:
            out['detail'].append(f"* Provisional: {season} end rank is the latest poll ({latest[poll]}).")
    return out


def spearman(a, b):
    def ranks(v):
        order = sorted(range(len(v)), key=lambda i: v[i])
        out = [0.0] * len(v)
        i = 0
        while i < len(order):
            j = i
            while j + 1 < len(order) and v[order[j + 1]] == v[order[i]]:
                j += 1
            for k in range(i, j + 1):
                out[order[k]] = (i + j) / 2
            i = j + 1
        return out
    ra, rb = ranks(a), ranks(b)
    ma, mb = sum(ra) / len(ra), sum(rb) / len(rb)
    cov = sum((x - ma) * (y - mb) for x, y in zip(ra, rb))
    return round(cov / (sum((x - ma) ** 2 for x in ra) * sum((y - mb) ** 2 for y in rb)) ** .5, 3)


def evaluation(result, cards, view):
    """How the existing Hype Grade relates to ranking level, and whether the proposed grades remove that bias."""
    programs = result['views'][view]['programs']
    key = 'current' if view == 'current' else None
    all_rows, eligible, ranked_only = [], [], []
    for p in cards['programs']:
        source = p.get(key) if key else p
        hype = (source or {}).get('categories', {}).get('hype', {}).get('score')
        g = programs.get(p['team'], {}).get('grades', {})
        if hype is None or 'standing' not in g:
            continue
        all_rows.append((hype, g['standing']['score']))
        if 'expectation' in g:
            eligible.append((hype, g['expectation']['score'], g['standing']['score']))
            if g['expectation']['n'] >= 3:
                ranked_only.append((hype, g['standing']['score'], g['expectation']['n']))
    hype, stand = zip(*all_rows)
    eh, ee, es = zip(*eligible)
    return {'programs': len(all_rows), 'expectation_programs': len(eligible),
            'hype_vs_standing': spearman(hype, stand),
            'hype_vs_standing_preseason_ranked_programs': spearman(*zip(*[(h, st) for h, st, n in ranked_only])) if ranked_only else None,
            'expectation_vs_standing': spearman(ee, es),
            'hype_vs_expectation': spearman(eh, ee)}


def compute(archive, cards):
    """All measures, grades and display strings for both views (raw measures included)."""
    teams = [p['team'] for p in cards['programs']]
    graded = {p['team'] for p in cards['programs'] if p['categories']['hype']['score'] is not None}
    current = cards['current_season']['season']
    result = build(archive, teams, completed_through=current - 1, current_season=current,
                   letter_grade=letter_grade, graded=graded)
    final = all(w['status'] == 'verified_archive' for w in archive['seasons'][str(current)]['AP'][-1:])
    result.update(schema_version=1, method=METHOD, copy=COPY, current_season=current,
                  status='final' if final else 'provisional', archive_summary=archive['summary'], focus=FOCUS,
                  evaluation={view: evaluation(result, cards, view) for view in ('completed', 'current')},
                  latest_week={label: next(w for w in reversed(archive['seasons'][str(current)][label]) if w['ranks'])['label']
                               for label in ('AP', 'Coaches')})
    provisional = result['status'] != 'final'
    rows = {team: e.get('rows', {}) for team, e in result['views']['current']['programs'].items()}
    for view, data in result['views'].items():
        for team, entry in data['programs'].items():
            source = {**entry, 'rows': rows[team]}
            entry['show'] = {poll: show(source, poll, data['period'], provisional and view == 'current', result['latest_week'])
                             for poll in ('AP', 'Coaches')}
    return result


def published(result):
    """The page needs grades and display strings only; raw measures are rebuilt from the archive (see tests)."""
    out = {k: v for k, v in result.items() if k != 'views'}
    out['views'] = {view: {'period': data['period'], 'graded': data['graded'],
                           'programs': {t: {k: e[k] for k in ('grades', 'show') if k in e} for t, e in data['programs'].items()}}
                    for view, data in result['views'].items()}
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--append-latest', action='store_true')
    args = ap.parse_args()
    archive = read(ARCHIVE)
    if args.append_latest:
        snapshot = read(ROOT / 'data/poll-2026-snapshot.json')
        season = archive['seasons'][str(archive['current_season'])]
        changed = [append_latest(season[label], snapshot, key) for label, key in (('AP', 'ap_top25'), ('Coaches', 'coaches_top25'))]
        if any(changed):
            ARCHIVE.write_text(json.dumps(archive, indent=1, sort_keys=True) + '\n')
    result = compute(archive, read(ROOT / 'web/public/v5-program-report-cards.json'))
    PUBLISHED.write_text(json.dumps(published(result), separators=(',', ':'), sort_keys=True) + '\n')
    print(json.dumps(result['evaluation']))


if __name__ == '__main__':
    main()
