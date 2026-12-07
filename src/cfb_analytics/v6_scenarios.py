"""Static-host scenario adapter over the incumbent CFP simulation contract."""
from .cfp import CFP_SELECTION_RULES, SELECTION_DAYS, load_title_registry, simulate_cfp, verified_title_games
from .historical import utc_instant

DRAWS=2000
SEED=2026


class ScenarioRandom:
    """Small identical unsigned-32 LCG for browser/Python parity; not model RNG."""
    def __init__(self,seed=SEED):self.state=seed
    def random(self):
        self.state=(1664525*self.state+1013904223)&0xffffffff
        return self.state/4294967296


def scenario_input(report,snapshot):
    standings={t['team']:t for rows in report['conference_standings'].values() for t in rows}
    teams={r['team']:{'conference':standings[r['team']]['conference'],'rating':r['rating'],
                      'wins':r['wins'],'conference_wins':standings[r['team']]['conference_wins']}
           for r in report['rankings']}
    from scripts.reconcile_v5_historical_sources import canonical
    source={str(g['game_id']):{**g,'home':canonical(g['home']),'away':canonical(g['away'])} for g in snapshot['games']}
    games=[]
    for game in report['schedule']:
        if game['completed']:continue
        original=source.get(str(game['game_id']))
        if not original or (original['home'],original['away']) != (game['home'],game['away']):
            raise ValueError('Schedule identity differs from source')
        games.append({**game,'start_date':original.get('start_date')})
    metadata=report['model_metadata']
    # Verified conference championship games and the official selection rules, only when the report's own simulation
    # used them, so a packet always reproduces the report it is paired with (an earlier report keeps the old rules).
    conferences={t:v['conference'] for t,v in teams.items()}
    verified='title_game_verification' in (report.get('cfp') or {})
    registry=load_title_registry(report['season']) if verified else None
    title_games,_=verified_title_games([{**g,'start_date':(source.get(str(g['game_id'])) or {}).get('start_date')}
                                        for g in report['schedule'] if g['home'] in teams and g['away'] in teams],
                                       conferences,registry,SELECTION_DAYS.get(report['season'])) if registry else ({},[])
    rules=CFP_SELECTION_RULES.get(report['season']) if registry else None
    # The official field, only when the report's own simulation played it (cfp.field_source), so the packet reproduces it.
    official=report.get('official_cfp_selections') if (report.get('cfp') or {}).get('field_source')=='official_cfp_selections' else None
    official_field={'seeds':[s['team'] for s in sorted(official['seeds'],key=lambda s:s['seed'])],
                    'automatic':[s['team'] for s in sorted(official['seeds'],key=lambda s:s['seed']) if s.get('bid')=='automatic']} if official else None
    for conf,tg in title_games.items():
        if tg.get('unscheduled'):                       # verified game missing from the schedule snapshot
            games.append({'game_id':tg['game_id'],'week':None,'home':tg['home'],'away':tg['away'],'completed':False,
                          'neutral_site':tg['unscheduled']['neutral_site'],'start_date':tg['unscheduled']['start_date']})
    return {'schema_version':1,'season':report['season'],'retrieved_at':report.get('retrieved_at'),
            'teams':teams,'games':games,'title_games':title_games,**({'selection_rules':rules} if rules else {}),**({'official_field':official_field} if official_field else {}),'scale':metadata['prediction_scale'],
            'home_edge':metadata['home_field_advantage'],'fcs_rating':-26.0,'draws':DRAWS,'seed':SEED}


def simulate_scenario(data,overrides=None,*,now):
    overrides=overrides or {}
    instant=utc_instant(now)
    if instant is None:raise ValueError('Scenario clock requires timezone')
    games={str(g['game_id']):g for g in data['games']}
    for game_id,winner in overrides.items():
        g=games.get(str(game_id))
        if not g or g['completed'] or winner not in (g['home'],g['away']):raise ValueError('Invalid scenario choice')
        kickoff=utc_instant(g.get('start_date'))
        if kickoff is None or kickoff<=instant:raise ValueError('Only scheduled future games can be overridden')
    return simulate_cfp(data['teams'],data['games'],simulations=data['draws'],seed=data['seed'],
                        scale=data['scale'],home_edge=data['home_edge'],fcs_rating=data['fcs_rating'],
                        winner_overrides=overrides,random_source=ScenarioRandom(data['seed']),
                        title_games=data.get('title_games'),selection_rules=data.get('selection_rules'),
                        official_field=data.get('official_field'))
