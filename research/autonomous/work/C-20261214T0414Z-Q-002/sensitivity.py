"""Q-002 post-hoc sensitivity (added after the primary result; labelled post-hoc, no verdict).
Re-runs decline.main with target seasons excluding 2020 and 2021 (pandemic season and its eligibility aftermath).
Run from the repository root: python3 -I research/autonomous/work/C-20261214T0414Z-Q-002/sensitivity.py
"""
import importlib.util, json
from pathlib import Path
HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('decline', HERE / 'decline.py')
d = importlib.util.module_from_spec(spec); spec.loader.exec_module(d)
d.TARGETS = [s for s in range(2017, 2025) if s not in (2020, 2021)]
d.OUT = HERE / 'sensitivity.json'
doc = d.main(); doc['note'] = 'post-hoc: target seasons 2017-2019, 2022-2024 only'
d.OUT.write_text(json.dumps(doc, indent=1) + '\n')
r = doc['models']['ppd']
print(json.dumps({'n': doc['n_rows'], 'n_change': doc['n_change'], 'gap': doc['returning_pct_mean'], 'ppd': r}, indent=1))
