"""Version 10 production receipt (V10-10.3/10.5): what is actually live, read from the public site.

For the deployed commit (deploy-version.json) it records, per Version 10 pass and correction, whether that merge commit
is contained in the deployed commit, and validates every contract-catalogued served file (exact names) against its
contract. Read-only; uses only the public site and the local git history. A file that cannot be fetched, a failed
contract or a merge missing from the live commit exits non-zero.

Usage: python scripts/v10_production_receipt.py --output docs/evidence/v10/production-receipt-<date>.json
"""
import argparse
import hashlib
import json
import subprocess
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from cfb_analytics import contracts  # noqa: E402

SITE = 'https://landrumc16.github.io/College-Football-Analytics/'
# Merged Version 10 work (PR number, merge commit, description). Each must be contained in the live commit.
MERGES = [
    (111, '64013fe72f7d', 'Pass A: intelligence foundation and self-maintaining operations (M1, M2)'),
    (112, 'fa02a717b0b8', 'Hotfix: live-integrity build stamp'),
    (113, 'c2a49216c985', 'Pass B: model accountability, team and matchup intelligence (M3, M4)'),
    (114, 'a41e487bf27d', 'Pass B follow-up: synchronized three-model retention'),
    (115, 'f3e0170ea0dc', 'Pass C: research laboratory, national intelligence, personnel (M5, M6, M7)'),
    (117, '34d65cc916b2', 'Fast lane: Pages artifact wait'),
    (119, 'b4aa89226e66', 'Amendment A1: verified title games and 2026 selection rules'),
    (121, '9d43a2b0f95e', 'Group-bid disclosure and sensitivity'),
    (122, '66de0c2bf3e3', 'Pass D: playoff paths, briefings, Structured Football Analyst (M8, M9)'),
    (123, '6f66d725a271', 'Production CFP parity replay'),
    (127, 'a9274dbf074e', 'Keeper restarts a dropped poll schedule slot'),
    (129, '2170342782ea', 'Official CFP field display after Selection Sunday'),
    (130, '683656b3be5e', 'Visual parity attribution for approved amendments'),
    (131, '943ffd008427', 'Temporary release manifest removed'),
]


def fetch(name):
    with urllib.request.urlopen(SITE + name + f'?receipt={int(datetime.now().timestamp())}', timeout=60) as r:
        return r.read()


def contains(ancestor, commit):
    return subprocess.run(['git', 'merge-base', '--is-ancestor', ancestor, commit], capture_output=True).returncode == 0


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--output', type=Path, required=True)
    args = ap.parse_args(argv)
    deploy = json.loads(fetch('deploy-version.json'))
    commit = deploy['commit']
    subprocess.run(['git', 'fetch', '-q', 'origin', 'main'], check=False)
    merges = [{'pr': n, 'merge_commit': c, 'change': d, 'live': contains(c, commit)} for n, c, d in MERGES]
    files, failures = [], []
    for contract in contracts.load():
        site = contract['site']
        if '*' in site or site == 'deploy-version.json':
            continue
        try:
            data = fetch(site)
        except Exception as error:  # every catalogued file is published by dashboard.yml: unavailable is a failure
            files.append({'path': site, 'served': False, 'error': str(error)[:120]})
            failures.append(site)
            continue
        errors = contracts.validate(json.loads(data), contract)
        files.append({'path': site, 'served': True, 'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest(), 'contract_errors': errors})
        if errors:
            failures.append(site)
    receipt = {
        'generated_at': datetime.now(timezone.utc).isoformat(timespec='seconds'),
        'site': SITE,
        'deployment': deploy,
        'merges': merges,
        'files': files,
        'summary': {'merges_live': sum(m['live'] for m in merges), 'merges': len(merges),
                    'files_served': sum(f['served'] for f in files), 'contract_failures': failures},
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(receipt, indent=1) + '\n')
    print(json.dumps(receipt['summary']))
    if failures or not all(m['live'] for m in merges):
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
