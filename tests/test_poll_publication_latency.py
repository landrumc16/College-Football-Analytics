"""Poll publication latency (owner request, Nov 30, 2026): reuse the rapid-results approach without weakening checks.

- One atomic commit carries the verified poll and the intelligence derived from it, so one deployment publishes both.
- Requests are spaced per site by robots.txt crawl delays, without idle sleeps after the last request.
"""
from pathlib import Path

import pytest

from cfb_analytics import poll_sources as ps

ROOT = Path(__file__).resolve().parents[1]


class Clock:
    def __init__(self): self.t, self.slept = 1000.0, []
    def now(self): return self.t
    def sleep(self, s): self.slept.append(round(s, 3)); self.t += s


@pytest.fixture
def fetcher(monkeypatch):
    class Robots:
        def __init__(self, url): self.site = url
        def read(self): pass
        def can_fetch(self, agent, url): return True
        def crawl_delay(self, agent): return 10 if 'collegepollarchive' in self.site else None

    class Response:
        def __enter__(self): return self
        def __exit__(self, *a): return False
        def read(self, n): return b'page'

    clock = Clock()
    monkeypatch.setattr(ps.urllib.robotparser, 'RobotFileParser', Robots)
    monkeypatch.setattr(ps, 'urlopen', lambda *a, **k: (setattr(clock, 't', clock.t + 0.5), Response())[1])
    return ps.Fetcher(clock=clock.now, sleep=clock.sleep), clock


def test_crawl_delay_is_kept_between_requests_to_the_same_site_only(fetcher):
    f, clock = fetcher
    f.get(ps.NCAA_AP)
    f.get(ps.CPA_AP + '?seasonid=2026')                     # a different site: no wait
    f.get(ps.CPA_AP + '?appollid=1')                        # the same site: its 10-second crawl delay
    assert clock.slept == [10.0] and f.requests == 3        # and no sleep after the last request
    f.get(ps.NCAA_AP)                                       # NCAA's own pause has long passed
    assert clock.slept == [10.0]


def test_minimum_pause_applies_without_a_crawl_delay(fetcher):
    f, clock = fetcher
    f.get(ps.NCAA_AP); f.get(ps.NCAA_AP)
    assert clock.slept == [3.0]


def _step(text, name):
    start = text.index(f'- name: {name}')
    nxt = text.find('\n      - name:', start + 1)
    return text[start:nxt if nxt != -1 else None]


def test_poll_and_derived_intelligence_publish_in_one_atomic_commit():
    wf = (ROOT / '.github/workflows/refresh-polls.yml').read_text()
    step = _step(wf, 'Publish verified poll data with its recalculated intelligence in one commit')
    assert wf.count('git commit') == 1 and wf.count('git push') == 1 and 'Recalculate current-season' not in wf
    # Derived files are staged only after the recalculation and its tests pass, and before the single commit.
    tests = step.index('python -m pytest -q tests/test_v5_verified_publication.py')
    derived = step.index('git add research/archive/polls/weekly-polls.json web/public/v5-program-report-cards.json '
                         'web/public/hype-ranking-depth.json')
    assert step.index('git add data/poll-2026-snapshot.json') < tests < derived < step.index('git commit')
    assert 'continue-on-error' not in step                   # a failed push must fail the run, not pass silently
    # A failed recalculation never blocks the verified poll: it is published alone with a warning.
    assert '::warning::Current-season intelligence not recalculated' in step
    # One deployment, dispatched only after the single commit is on main.
    assert wf.index('id: polls') < wf.index('gh workflow run dashboard.yml')


def test_deployment_still_runs_the_full_suite_for_poll_commits():
    """The deploy's 34-second suite caught the Nov 29 week-14 data failure; poll commits are not exempt."""
    dash = (ROOT / '.github/workflows/dashboard.yml').read_text()
    assert 'Refresh verified official poll snapshot' not in dash and 'PYTHONPATH=. python -m pytest -q' in dash
