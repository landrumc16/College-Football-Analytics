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
