"""Read-only: CFBD /info (free, unmetered) to compare remaining calls with the GitHub quota ledger."""
import json, os, urllib.request
req = urllib.request.Request('https://api.collegefootballdata.com/info',
                             headers={'Authorization': 'Bearer ' + os.environ['CFBD_API_KEY'], 'Accept': 'application/json'})
info = json.load(urllib.request.urlopen(req, timeout=30))
print('CFBD_INFO', json.dumps({k: info.get(k) for k in ('patronLevel', 'remainingCalls', 'resetAt')}))
