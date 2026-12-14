"""Q-008 grounding check: list Texas Tech's and Alabama's 2019 games and any Texas Tech-Alabama meeting 2016-2026.
Run from repo root: python3 -I research/autonomous/work/C-20261214T0812Z-Q-008/schedule_check.py"""
import glob, gzip, json
from pathlib import Path
ROOT = Path(__file__).resolve().parents[4]
OUT = Path(__file__).resolve().parent / 'schedule_check.json'
y19 = json.load(gzip.open(ROOT / 'research/v8/team-games/2019.json.gz'))['rows']
sched = lambda t: sorted(([r['week'], r['season_type'], r['opp'], r['pf'], r['pa']] for r in y19 if r['team'] == t))
meet = [[r['season'], r['week'], r['pf'], r['pa']] for p in sorted(glob.glob(str(ROOT / 'research/v8/team-games/*.json.gz')))
        for r in json.load(gzip.open(p))['rows'] if r['team'] == 'Texas Tech' and r['opp'] == 'Alabama']
doc = {'texas_tech_2019': sched('Texas Tech'), 'alabama_2019': sched('Alabama'), 'texas_tech_vs_alabama_2016_2026': meet}
OUT.write_text(json.dumps(doc, indent=1) + '\n'); print(json.dumps(doc))
