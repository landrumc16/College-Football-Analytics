"""Projected operating cost of the AI research adapter (issue #74), from measured timing and the real schedule.

Measured (live tests, November 28, 2026): time from kickoff to independent confirmation for 11 games, and that one
search per game per poll was needed (multi-game batched searches missed lower-profile games). Assumed (not
measured): tokens per research request, because the tests ran through an interactive search tool that does not
report tokens. Prices: Anthropic list prices; web search $10 per 1,000 searches.

Usage: python scripts/ai_research_costs.py [--schedule data/cfbd-2026-games.json --report data/season-2026-report.json]
"""
import argparse
import json
import math
from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path

# Kickoff -> first independent (two vetted families) confirmation, minutes. Live tests 2026-11-28.
MEASURED_CONFIRM_MINUTES = [216, 216, 216, 216, 216, 232, 252, 252, 252, 211, 228]
SEARCH_PRICE = 10 / 1000                       # USD per search
MODELS = {                                     # USD per million tokens (input, output)
    'claude-haiku-5-5': (0.10, 0.50),
    'claude-sonnet-5-5': (2.00, 10.00),
    'claude-opus-5-5': (4.00, 20.00),
}
ASSUMED_TOKENS_PER_SEARCH = 6_000              # filtered search results added to the context (assumption)
ASSUMED_BASE_INPUT = 3_000                     # system prompt, tool schema, game list (assumption)
ASSUMED_OUTPUT_PER_REQUEST = 1_500             # structured report (assumption)
POSTSEASON_GAMES = 45                          # conference championships, bowls, CFP (approximate)


def adaptive_offsets(start=210, first=6, cap=20, horizon=12 * 60):
    """Same back-off as ai_research.retry_after: 6, 12, 20, 20 ... minutes after the first check."""
    offsets, t, n = [start], start, 1
    while t < horizon:
        t += min(first * 2 ** (n - 1), cap); n += 1
        offsets.append(t)
    return offsets


def polls_per_game(start, interval, confirm=MEASURED_CONFIRM_MINUTES):
    """Average checks until the first check at or after confirmation; interval None means adaptive."""
    if interval is None:
        offsets = adaptive_offsets(start)
        return sum(next(i for i, t in enumerate(offsets, 1) if t >= c) for c in confirm) / len(confirm)
    return sum(max(1, math.ceil((c - start) / interval) + 1) for c in confirm) / len(confirm)


def publication_delay(start, interval, confirm=MEASURED_CONFIRM_MINUTES):
    """Average minutes between confirmability in search and the check that finds it (scheduling delay)."""
    if interval is None:
        offsets = adaptive_offsets(start)
        return sum(next(t for t in offsets if t >= c) - c for c in confirm) / len(confirm)
    return sum(max(start, start + math.ceil((c - start) / interval) * interval) - c for c in confirm) / len(confirm)


def cost_per_game(model, start=195, interval=3, batch=4):
    polls = polls_per_game(start, interval)
    tin, tout = MODELS[model]
    request_in = ASSUMED_BASE_INPUT + batch * ASSUMED_TOKENS_PER_SEARCH
    per_request = request_in / 1e6 * tin + ASSUMED_OUTPUT_PER_REQUEST / 1e6 * tout
    per_game_poll = SEARCH_PRICE + per_request / batch
    return polls, polls * per_game_poll


def schedule_counts(schedule_path, report_path):
    games = json.loads(Path(schedule_path).read_text())['games']
    fbs = {g['game_id'] for g in json.loads(Path(report_path).read_text())['schedule']}
    days = Counter()
    for g in games:
        if g['game_id'] in fbs and g.get('start_date'):
            local = datetime.fromisoformat(g['start_date'].replace('Z', '+00:00')) - timedelta(hours=6)
            days[(local.date().month, local.date())] += 1
    saturdays = sorted(c for (m, d), c in days.items() if d.weekday() == 5)
    by_month = Counter()
    for (m, d), c in days.items():
        by_month[m] += c
    return {'median_saturday': saturdays[len(saturdays) // 2], 'peak_saturday': saturdays[-1],
            'peak_month': max(by_month.values()), 'season': sum(by_month.values()) + POSTSEASON_GAMES}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--schedule', default='data/cfbd-2026-games.json')
    ap.add_argument('--report', default='data/season-2026-report.json')
    args = ap.parse_args()
    counts = schedule_counts(args.schedule, args.report)
    policies = {'3-minute polling from kickoff + 3h15m': (195, 3), '6-minute polling from kickoff + 3h30m': (210, 6),
                'adaptive (6, 12, 20 min) from kickoff + 3h30m': (210, None)}
    rows = []
    for name, (start, interval) in policies.items():
        for model in MODELS:
            polls, per_game = cost_per_game(model, start, interval)
            rows.append({'policy': name, 'model': model, 'polls_per_game': round(polls, 1),
                         'avg_scheduling_delay_min': round(publication_delay(start, interval), 1),
                         'searches_per_game': round(polls, 1), 'usd_per_game': round(per_game, 3),
                         **{k: round(per_game * counts[k], 2) for k in ('median_saturday', 'peak_saturday', 'peak_month', 'season')}})
    actions = ('GitHub Actions: research runs inside the existing event-watcher job (already running on game days); '
               'standard runners are free for public repositories, so the adapter adds no Actions charge. '
               'Each research request adds about 10-30 s of runner time.')
    print(json.dumps({'games': counts, 'measured_confirm_minutes': MEASURED_CONFIRM_MINUTES, 'github_actions': actions,
                      'projections': rows}, indent=1))


if __name__ == '__main__':
    main()
