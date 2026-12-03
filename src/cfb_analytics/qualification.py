"""Deterministic qualification verification (Version 10, M8, V10-8.1).

Clinched and eliminated are proven, never sampled. Every remaining game played before Selection Sunday is enumerated
(each outcome of each game, 2**k outcomes), and each outcome is checked against the official 2026 rules:

- a conference title can be won only by a participant in its verified championship game (or its final winner);
- a Power Four (ACC, Big Ten, Big 12, SEC) champion receives an automatic bid;
- every other bid (the group-conference bid, Notre Dame in the top 12, the seven or more at-large bids) is decided by the
  committee's final ranking, which is a judgment, not a rule: no outcome can prove a team in or out of those bids.

So a team has clinched the field only when it holds a Power Four automatic bid in every outcome, and no team is called
eliminated from the field before the official selections, however unlikely the simulation finds it. A team can be
proven out of the automatic-bid route (no outcome makes it a Power Four champion); that is stated as exactly that.

A second, clearly labelled check holds the committee's latest published ranking fixed and applies the rules to every
outcome: "in the field in all N outcomes if the committee's order did not change". It is an assumption, never a proof.

Cross-check with the simulation (the same 10,000 seasons the site publishes): proven statements must agree with it
(a proven conference-title elimination has a simulated title chance of exactly 0; a team that wins its Power Four title
game makes the field in every simulated season with that result; a clinched bid has a field chance of 1), and the game
impacts must satisfy the law of total probability. Any disagreement is listed, and the tests require none.
"""
from __future__ import annotations

from itertools import product

from . import cfp_selections

POWER = set(cfp_selections.POWER_CONFERENCES)
GROUP = set(cfp_selections.GROUP_CONFERENCES)
MAX_ENUMERATED_GAMES = 16                 # 65,536 outcomes; championship weekend has 10 games
FIELD_SIZE, BYES, INDEPENDENT_TOP = 12, 4, 12
COMMITTEE_LIMIT = ('Every bid other than a Power Four championship is decided by the committee\'s final ranking (the '
                   'group-conference bid, Notre Dame in the top 12 and the at-large bids), so no remaining result can '
                   'prove a team in or out of the field by those routes.')


def remaining_games(report, titles):
    """Games still to be played before Selection Sunday: unfinished scheduled games up to the championship week, plus
    verified championship games not yet in the schedule snapshot."""
    weeks = [g['week'] for g in report.get('schedule', []) if g.get('game_id') in {t['game_id'] for t in titles.values()}]
    last = max(weeks) if weeks else None
    games = [{'game_id': g['game_id'], 'home': g['home'], 'away': g['away']} for g in report.get('schedule', [])
             if not g.get('completed') and (last is None or g.get('week', 0) <= last)]
    known = {g['game_id'] for g in games}
    games += [{'game_id': t['game_id'], 'home': t['home'], 'away': t['away']} for t in titles.values()
              if not t.get('winner') and t['game_id'] not in known]
    return games


def _champions(titles, winners):
    """{conference: champion or None (undecided by the rules)} for one outcome."""
    out = {}
    for conf, t in titles.items():
        out[conf] = t['winner'] or winners.get(t['game_id'])
    return out


def _fixed_order_field(order, conference_of, champions):
    """The 2026 rules applied to a fixed committee order: (field, byes, group_placed), or None when a Power Four
    champion is undecided. With no group-conference team in the published ranking, the group bid goes to a team the
    committee has not ranked: it takes one place (seeded below every ranked team) and its identity stays unknown."""
    automatic = [champions[c] for c in sorted(POWER) if champions.get(c)]
    if len(automatic) < len(POWER):
        return None
    group = next((t for t in order if conference_of.get(t) in GROUP), None)
    picks = list(dict.fromkeys(automatic + ([group] if group else [])))
    if 'Notre Dame' in order[:INDEPENDENT_TOP] and 'Notre Dame' not in picks:
        picks.append('Notre Dame')
    places = FIELD_SIZE - (0 if group else 1)
    picks += [t for t in order if t not in picks][:places - len(picks)]
    rank = {t: i for i, t in enumerate(order)}
    seeded = sorted(picks, key=lambda t: (rank.get(t, len(order)), t))
    return set(seeded), set(seeded[:BYES]), group is not None


def verify(report, titles, committee_order=None, official=None):
    """Deterministic statuses for every team in the CFP simulation, the enumeration summary and the cross-check."""
    cfp = report.get('cfp') or {}
    rows = {r['team']: r for r in cfp.get('teams', [])}
    conference_of = {r['team']: r['conference'] for r in cfp.get('teams', [])}
    games = remaining_games(report, titles)
    complete_titles = bool(titles) and all(c in titles for c in POWER)
    summary = {'remaining_games': [f"{g['away']} vs {g['home']}" for g in games], 'outcomes': None,
               'enumerated': False, 'committee_order': bool(committee_order), 'basis': None}
    if not titles:
        summary['basis'] = ('no verified championship game yet: conference champions follow tiebreakers, which are not '
                            'modeled, so no deterministic claims are made')
        games = None
    elif len(games) > MAX_ENUMERATED_GAMES:
        summary['basis'] = f'{len(games)} remaining games exceed the enumeration bound; no deterministic claims made'
        games = None
    auto = {t: 0 for t in rows}
    title = {t: 0 for t in rows}
    in_field = {t: 0 for t in rows}
    bye = {t: 0 for t in rows}
    fixed_possible = complete_titles and bool(committee_order)
    total, group_placed = 0, True
    if games is not None:
        for picks in product((0, 1), repeat=len(games)):
            winners = {g['game_id']: (g['home'], g['away'])[p] for g, p in zip(games, picks)}
            champions = _champions(titles, winners)
            total += 1
            for conf, champ in champions.items():
                if champ in title:
                    title[champ] += 1
                    if conf in POWER:
                        auto[champ] += 1
            if fixed_possible:
                result = _fixed_order_field(committee_order, conference_of, champions)
                if result is None:
                    fixed_possible = False
                else:
                    group_placed = result[2]
                    for t in result[0]:
                        if t in in_field:
                            in_field[t] += 1
                    for t in result[1]:
                        if t in bye:
                            bye[t] += 1
        summary.update(outcomes=total, enumerated=True,
                       basis=f'all {total:,} outcomes of {len(games)} remaining game(s) under the official 2026 rules')
    selected = {s['team'] for s in (official or {}).get('seeds', [])} if official else None
    statuses, contradictions = {}, []
    for team, row in rows.items():
        conf = conference_of[team]
        game = titles.get(conf)
        if conf == 'Independent':
            conf_status = 'not applicable'
        elif not summary['enumerated'] or game is None:
            conf_status = 'undetermined'              # no verified championship game: tiebreakers are not modeled
        else:
            conf_status = 'clinched' if title[team] == total else 'possible' if title[team] else 'eliminated'
        if conf not in POWER:
            auto_status = 'not applicable'
        elif conf_status == 'undetermined':
            auto_status = 'undetermined'
        else:
            auto_status = {'clinched': 'clinched', 'possible': 'possible', 'eliminated': 'eliminated'}[conf_status]
        condition = None
        if auto_status == 'possible':
            opponent = game['away'] if game['home'] == team else game['home']
            condition = f'Win the {conf} Championship against {opponent}.'
        if selected is not None:
            field_status = 'selected' if team in selected else 'not selected'
            basis = 'official CFP selections'
        elif auto_status == 'clinched':
            field_status, basis = 'clinched', 'Power Four champion: automatic bid (official rule)'
        else:
            field_status, basis = 'committee decision', 'committee ranking (see the committee limitation)'
        status = {'conference_title': conf_status, 'automatic_bid': auto_status, 'automatic_bid_condition': condition,
                  'field': field_status, 'field_basis': basis}
        if summary['enumerated'] and conf_status not in ('undetermined', 'not applicable'):
            status['outcomes_with_conference_title'] = title[team]
        if fixed_possible and summary['enumerated'] and (group_placed or conf not in GROUP):
            status['fixed_committee_order'] = {'in_field': in_field[team], 'first_round_bye': bye[team], 'outcomes': total}
        statuses[team] = status
        # Cross-check: proven statements must agree with the published simulation.
        if conf_status == 'eliminated' and row.get('conference_title', 0) != 0:
            contradictions.append(f"{team}: proven out of the {conf} title but simulated {row['conference_title']}")
        if conf_status == 'clinched' and row.get('conference_title') != 1:
            contradictions.append(f"{team}: clinched the {conf} title but simulated {row.get('conference_title')}")
        if field_status == 'clinched' and row.get('cfp_field') != 1:
            contradictions.append(f"{team}: clinched an automatic bid but simulated field chance {row.get('cfp_field')}")
    contradictions += _impact_checks(cfp, titles)
    summary['fixed_committee_order'] = (
        ('Holds the committee\'s latest published ranking fixed and applies the 2026 rules to every outcome. An assumption: '
         'the committee re-ranks after every result.' + ('' if group_placed else ' No group-conference team is in that '
         'ranking, so the group bid takes one place for a team the committee has not ranked (identity unknown).'))
        if fixed_possible and summary['enumerated'] else
        'Not computed: it needs every Power Four championship game verified and a published committee ranking that '
        'places the group-conference bid.')
    summary['committee_limit'] = COMMITTEE_LIMIT
    summary['simulation_cross_check'] = {'contradictions': contradictions, 'passed': not contradictions}
    return {'summary': summary, 'teams': statuses}


def _impact_checks(cfp, titles):
    """Each listed game impact must satisfy the law of total probability against the published chances, and the winner
    of a Power Four championship game must make the field in every simulated season with that result."""
    problems = []
    rows = {r['team']: r for r in cfp.get('teams', [])}
    for g in (cfp.get('game_impacts') or {}).get('games', []):
        hs, as_ = g.get('home_win_share'), g.get('away_win_share')
        if hs is None or as_ is None:
            continue
        for e in g.get('effects', []):
            row = rows.get(e['team'])
            if row is None:
                continue
            for key in ('cfp_field', 'first_round_bye'):
                implied = hs * e[f'{key}_if_home_wins'] + as_ * e[f'{key}_if_away_wins']
                if abs(implied - row[key]) > 0.0015:     # rounding of four published decimals
                    problems.append(f"{e['team']} {key}: {g['away']} vs {g['home']} conditionals imply {implied:.4f}, "
                                    f"published {row[key]}")
            if e['team'] in (g['home'], g['away']) and any(
                    tg['home'] == g['home'] and tg['away'] == g['away'] for c, tg in titles.items() if c in POWER and not tg.get('winner')):
                side = 'home' if g['home'] == e['team'] else 'away'
                if e[f'cfp_field_if_{side}_wins'] != 1:
                    problems.append(f"{e['team']}: wins its Power Four title game but makes the field in only "
                                    f"{e[f'cfp_field_if_{side}_wins']} of those simulated seasons")
    return problems
