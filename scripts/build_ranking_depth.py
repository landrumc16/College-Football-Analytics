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
METHOD = "Weekly AP and Coaches polls from 2016, each week confirmed by two publishers. Weeks a source lacks, and team-weeks the sources dispute, are skipped, never counted as unranked. Expectation compares each preseason-ranked season's final rank with the average finish of all programs that started in the same band (1–5, 6–10, 11–15, 16–20, 21–25), so elite programs are not penalized for having no room to rise; it needs at least three preseason-ranked season-polls. Poll Standing averages weekly poll points (26 minus rank; 0 when unranked) across every week. Both are percentiles among FBS programs with full coverage. Consistency and Top 25 entries/exits are shown, not graded, to avoid double-counting."
FOCUS = ['Texas Tech', 'Alabama', 'Georgia', 'Ohio State', 'Indiana', 'Baylor', 'Vanderbilt']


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
    all_rows, eligible = [], []
    for p in cards['programs']:
        source = p.get(key) if key else p
        hype = (source or {}).get('categories', {}).get('hype', {}).get('score')
        g = programs.get(p['team'], {}).get('grades', {})
        if hype is None or 'standing' not in g:
            continue
        all_rows.append((hype, g['standing']['score']))
        if 'expectation' in g:
            eligible.append((hype, g['expectation']['score'], g['standing']['score']))
    hype, stand = zip(*all_rows)
    eh, ee, es = zip(*eligible)
    return {'programs': len(all_rows), 'expectation_programs': len(eligible),
            'hype_vs_standing': spearman(hype, stand),
            'hype_vs_standing_preseason_ranked_programs': spearman(eh, es),
            'expectation_vs_standing': spearman(ee, es),
            'hype_vs_expectation': spearman(eh, ee)}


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
    cards = read(ROOT / 'web/public/v5-program-report-cards.json')
    teams = [p['team'] for p in cards['programs']]
    graded = {p['team'] for p in cards['programs'] if p['categories']['hype']['score'] is not None}
    current = cards['current_season']['season']
    result = build(archive, teams, completed_through=current - 1, current_season=current,
                   letter_grade=letter_grade, graded=graded)
    final = all(w['status'] == 'verified_archive' for w in archive['seasons'][str(current)]['AP'][-1:])
    result.update(schema_version=1, method=METHOD, current_season=current, status='final' if final else 'provisional',
                  archive_summary=archive['summary'], focus=FOCUS,
                  evaluation={view: evaluation(result, cards, view) for view in ('completed', 'current')},
                  latest_week={label: next(w for w in reversed(archive['seasons'][str(current)][label]) if w['ranks'])['label']
                               for label in ('AP', 'Coaches')})
    PUBLISHED.write_text(json.dumps(result, separators=(',', ':'), sort_keys=True) + '\n')
    print(json.dumps(result['evaluation']))


if __name__ == '__main__':
    main()
