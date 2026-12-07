import json
from pathlib import Path
p=Path(__file__).resolve().parent;a=json.loads((p/'probe311.json').read_text());b=json.loads((p/'probe312.json').read_text());changed=[]
for i,(x,y) in enumerate(zip(a['trace'],b['trace'])):
 if x!=y:changed.append({'call':i,'same_ordered_inputs':x['input_hex']==y['input_hex'],'result311':x['result_hex'],'result312':y['result_hex'],'input_hex':x['input_hex'] if not changed else None})
d={'calls':len(a['trace']),'differing_calls':len(changed),'first_difference':changed[0],'identical_input_different_native_sum_calls':sum(x['same_ordered_inputs'] for x in changed),'different_ratings':sum(v!=b['team_rating_hex'][k] for k,v in a['team_rating_hex'].items()),'documentation':'https://docs.python.org/3.12/whatsnew/3.12.html#other-language-changes','interpretation':'First difference has identical ordered float inputs but different native builtin sum result. Python3.12 documented Neumaier summation changes are directly implicated; matching3.11 golden replay establishes preserved output boundary.'}
(p/'native-sum-comparison.json').write_text(json.dumps(d,indent=2));print(json.dumps(d,indent=2))
