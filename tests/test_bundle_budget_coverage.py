"""The gzip JavaScript budget (beta-analytics.yml) must run for every change that can alter the shipped JavaScript.

Dec 5 2026: the job listed only the analytics files, so ten Version 10 frontend commits reached main without the budget
ever running, and the shipped JavaScript grew 19,892 gzip bytes unmeasured."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_gzip_budget_runs_for_every_frontend_build_input():
    text = (ROOT / '.github/workflows/beta-analytics.yml').read_text()
    trigger = text.split('\n  pull_request:\n', 1)[1].split('\npermissions:', 1)[0]     # no YAML dependency in CI
    paths = set(re.findall(r"^\s+- '([^']+)'", trigger.split('paths:', 1)[1], re.M))
    for required in ('web/src/**', 'web/index.html', 'web/package.json', 'web/vite.config.ts', '.github/workflows/beta-analytics.yml'):
        assert required in paths, required
    assert "assert after-before<=10240,proof" in text                          # the allowance itself is unchanged


def test_budget_compares_against_the_single_owner_authorized_baseline():
    # Owner-authorized Dec 5 2026 (PR #145): verified production 8bee33a2 (145,552 gzip bytes) replaces Option C b204bd6.
    # Any further change to the baseline or the allowance must be an explicit, recorded owner decision.
    text = (ROOT / '.github/workflows/beta-analytics.yml').read_text()
    step = text.split('- name: Compare gzip JavaScript against the current production source', 1)[1].split('- uses:', 1)[0]
    assert re.findall(r'git worktree add --detach \S+ ([0-9a-f]{40})', step) == ['8bee33a2c220da9a57a68ebb70fd7659e8cf89d2']
    assert re.findall(r'after-before<=(\d+)', step) == ['10240']               # one allowance, no exceptions
    assert 'continue-on-error' not in step and '|| true' not in step
    record = (ROOT / 'docs/V10-RELEASE-RECORDS.md').read_text()
    for fact in ('8bee33a2c220da9a57a68ebb70fd7659e8cf89d2', '145,552', 'b204bd6f38629540d45bfb4a885b20909b7f2c0b', '115,434', '10,240'):
        assert fact in record, fact
