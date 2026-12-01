"""Suite-wide isolation: no test may reach a real poll publisher (NCAA.com, College Poll Archive).

On Nov 30, 2026 watcher simulations reached NCAA.com through the adaptive poll monitor, making 357 live requests and
turning the 34-second suite into ~20 minutes on GitHub runners. Tests that exercise the fetcher replace these stubs
with their own fakes via monkeypatch.
"""
import urllib.robotparser

import pytest

try:
    from cfb_analytics import poll_sources
except ImportError:          # standalone research jobs run a few tests without the package installed
    poll_sources = None


@pytest.fixture(autouse=True)
def _no_live_poll_requests(monkeypatch):
    def blocked(*args, **kwargs):
        raise OSError('tests must not make live poll-publisher requests')
    if poll_sources is not None:
        monkeypatch.setattr(poll_sources, 'urlopen', blocked)
    monkeypatch.setattr(urllib.robotparser.RobotFileParser, 'read', blocked)


# ---- execution-time safeguard -----------------------------------------------------------------------------------------
# The suite normally takes ~35-50 s and its slowest test ~6 s. A test over 60 s, or a full run over 5 minutes, means an
# unintended network call or sleep (the Nov 30 regression took ~20 minutes) and fails the run at pull-request time.
# The deployment sets CFB_TIME_BUDGET=warn so slowness there is reported but never blocks publishing the site.
import os
import time

TEST_LIMIT = float(os.environ.get('CFB_TEST_LIMIT_SECONDS', 60))
SUITE_LIMIT = float(os.environ.get('CFB_SUITE_LIMIT_SECONDS', 300))
FULL_SUITE = 900                       # collected tests: only a full run is held to the suite budget
_ENFORCE = os.environ.get('CFB_TIME_BUDGET', 'enforce') != 'warn'
_started = time.monotonic()


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    report = outcome.get_result()
    if call.when == 'call' and report.passed and call.duration > TEST_LIMIT:
        message = f'{item.nodeid} took {call.duration:.0f}s (limit {TEST_LIMIT:.0f}s): unintended network access or sleep?'
        if _ENFORCE:
            report.outcome, report.longrepr = 'failed', message
        else:
            print(f'\n::warning::{message}')


def pytest_sessionfinish(session, exitstatus):
    elapsed = time.monotonic() - _started
    if session.testscollected >= FULL_SUITE and elapsed > SUITE_LIMIT:
        message = f'Full test suite took {elapsed:.0f}s (budget {SUITE_LIMIT:.0f}s; normally under a minute)'
        print(f'\n::{"error" if _ENFORCE else "warning"}::{message}')
        if _ENFORCE and session.exitstatus == 0:
            session.exitstatus = 1


@pytest.fixture(autouse=True)
def _ncaa_authorized_by_default(monkeypatch):
    """Tests model the NCAA.com adapters as authorized unless they opt out; production keeps them off without written
    permission (NCAA_RANKINGS_AUTHORIZED; set by no workflow, checked by tests/test_universal_rankings.py)."""
    monkeypatch.setenv('NCAA_RANKINGS_AUTHORIZED', 'true')
