"""The gzip JavaScript budget (beta-analytics.yml) must run for every change that can alter the shipped JavaScript.

Dec 5 2026: the job listed only the analytics files, so ten Version 10 frontend commits reached main without the budget
ever running, and the shipped JavaScript grew 19,892 gzip bytes unmeasured."""
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]


def test_gzip_budget_runs_for_every_frontend_build_input():
    workflow = yaml.safe_load((ROOT / '.github/workflows/beta-analytics.yml').read_text())
    on = workflow.get('on', workflow.get(True))
    paths = set(on['pull_request']['paths'])
    for required in ('web/src/**', 'web/index.html', 'web/package.json', 'web/vite.config.ts', '.github/workflows/beta-analytics.yml'):
        assert required in paths, required
    text = (ROOT / '.github/workflows/beta-analytics.yml').read_text()
    assert "assert after-before<=10240,proof" in text                          # the allowance itself is unchanged
    assert 'b204bd6f38629540d45bfb4a885b20909b7f2c0b' in text                    # owner-authorized baseline unchanged
