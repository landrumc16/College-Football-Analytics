"""Announcement discovery from official news feeds (announcements) and the watcher's reaction to it."""
from datetime import datetime, timedelta, timezone

from cfb_analytics import announcements as an
from cfb_analytics.event_watcher import Watcher

NOW = datetime(2026, 12, 6, 23, 0, tzinfo=timezone.utc)
TEAMS = ['Boise State', 'Boston College', 'Miami (FL)', 'Miami (OH)', 'Buffalo', 'Toledo', 'Texas Tech', 'Utah',
         'Georgia', 'Texas', 'Oregon', 'Ohio State', 'Indiana', 'UCLA']
FEEDS = {'Miami (FL)': {'aliases': ['Miami']}}


def rss(*items, site='x'):
    body = ''.join(f'<item><title><![CDATA[{t}]]></title><link>https://{site}.example/{i}</link><guid>{site}-{i}</guid>'
                   f'<pubDate>{d.strftime("%a, %d %b %Y %H:%M:%S GMT")}</pubDate></item>' for i, (t, d) in enumerate(items))
    return f'<?xml version="1.0"?><rss><channel>{body}</channel></rss>'


# Headlines as the official feeds published them on Dec 1, 2026 (plus Selection Sunday shapes).
def test_headlines_are_recognised_by_kind():
    cases = {
        'Broncos Slide to No. 23 in Both National Polls': 'ranking',
        'Texas Tech Climbs to No. 9 in AP Top 25': 'ranking',
        'Eagles Fall at No. 4 Miami': 'result',
        'Jaguars Edge Mountaineers In Regular-Season Finale': 'result',
        'Bulls to Battle Toledo for MAC Championship on Saturday': None,
        'Texas Tech Secures Berth in Edward Jones Big 12 Football Championship': 'championship',
        'Red Raiders Win Big 12 Championship, 31-24 over Utah': 'championship',
        'Oregon Selected as No. 2 Seed in College Football Playoff': 'playoff',
        'Ohio State to Host First-Round College Football Playoff Game': 'playoff',
        'Georgia Accepts Invitation to the Sugar Bowl': 'bowl',
        'Boise State Will Face Utah in the LA Bowl': 'bowl',
        'Six Falcons earn all-Mountain West honors in football': None,
        # Seen live on Dec 1: eligibility, not an assignment, and recaps posted minutes after the final.
        'Bowl-Bound Tar Heels Save The Best For Last': None,
        "BOWL BOUND: GRIMES' CAREER DAY, OWLS FINAL DRIVE DISPATCH WKU, 35-31": None,
        'No. 6/6/5 Alabama Falls to Auburn, 30-23': 'result',
        'Mean Green Clinch Spot in LHH Healthcare American Championship': 'championship',
        'UW Beats No. 12/14 Oregon 33-27 In 2OT': 'result',
        # Signing day, Dec 2 2026: a recruit bio is not a result ("EDGE" is a position, not "edges").
        'Stevan Thornton, EDGE, 6-3, 210, Cairo, Ga./Cairo': None,
        'Jaguars Edge Mountaineers In Regular-Season Finale': 'result',
        'Davis Named ACC Defensive Lineman of the Week': None,
    }
    for title, kind in cases.items():
        assert an.classify(title) == kind, title


def test_teams_resolve_longest_name_first():
    resolve = an.team_resolver(TEAMS, FEEDS)
    assert resolve('Eagles Fall at No. 4 Miami') == ['Miami (FL)']
    assert resolve('Miami (OH) tops Toledo') == ['Miami (OH)', 'Toledo']
    assert resolve('Boise State Will Face Utah in the LA Bowl') == ['Boise State', 'Utah']


def _monitor(pages, clock):
    return an.AnnouncementMonitor(pages.__getitem__, clock, an.team_resolver(TEAMS, FEEDS),
                                  [('Big 12', 'https://big12.example/rss')], [('Texas Tech', 'https://ttu.example/rss')],
                                  log=lambda *_: None)


def test_monitor_returns_each_new_recent_announcement_once():
    pages = {'https://big12.example/rss': rss(('Red Raiders Win Big 12 Championship, 31-24 over Utah', NOW - timedelta(minutes=3)),
                                               ('Weekly awards announced', NOW - timedelta(minutes=5)),
                                               ('Texas Tech Climbs to No. 9 in AP Top 25', NOW - timedelta(days=6))),
             'https://ttu.example/rss': rss(('Red Raiders Win Big 12 Championship, 31-24 over Utah', NOW - timedelta(minutes=2)), site='ttu')}
    now = [NOW]
    m = _monitor(pages, lambda: now[0])
    first = m.step(active=True)
    assert [(a['kind'], a['teams'], a['publisher']) for a in first] == [
        ('championship', ['Utah'], 'Big 12'),                         # a nickname alone names no team
        ('championship', ['Texas Tech', 'Utah'], 'Texas Tech')]       # a school's own feed names the school
    assert m.step(active=True) == []                                  # not due yet
    now[0] += timedelta(minutes=20)
    assert m.step(active=True) == [] and m.requests == 4              # due again, nothing new: no repeat processing
    assert len(m.record()['announcements']) == 2


def test_standby_reads_less_often_and_unreadable_feeds_are_isolated():
    now = [NOW]
    m = _monitor({'https://ttu.example/rss': rss()}, lambda: now[0])   # the Big 12 feed fails
    m.step(active=False)
    assert 'https://big12.example/rss' in m.record()['unreadable'] and m.requests == 2
    now[0] += timedelta(minutes=10)
    m.step(active=False)
    assert m.requests == 2                                            # standby: every 30 minutes
    assert m.next_wait(now[0], False) == 20 * 60


def test_feed_urls_come_from_the_verified_registry():
    conf, schools = an.feed_urls({'Akron': {'site': 'https://gozips.com', 'rss': '/rss?path=football'}, 'X': {'aliases': []}},
                                 {'MAC': {'site': 'https://getsomemaction.com/', 'rss': '/rss.aspx?path=football'}})
    assert conf == [('MAC', 'https://getsomemaction.com/rss.aspx?path=football')]
    assert schools == [('Akron', 'https://gozips.com/rss?path=football')]


def _watcher(post_games=(), finals=(), runs=(), research=True, cfp_due=False):
    class P:
        sent = []
        def live_postseason(self): return {'games': list(post_games)}
        def live_fast_results(self): return {'events': list(finals)}
        def workflow_runs(self, wf, n): return list(runs)
        def dispatch(self, wf, inputs=None): self.sent.append(wf)
    class R:
        enabled, next_run = research, NOW + timedelta(minutes=3)
    w = Watcher.__new__(Watcher)
    w.p, w.clock, w.dry_run, w.log = P(), (lambda: NOW), False, (lambda *_: None)
    w.games, w.research, w._next_poll_recovery, w._last_postseason_dispatch = {}, R(), NOW, None
    w.cfp_due = lambda now: cfp_due
    return w


def ann(kind, title, teams):
    return {'kind': kind, 'title': title, 'teams': teams}


def test_announcements_wake_the_existing_acquisition_and_never_repeat_published_facts():
    w = _watcher()
    assert w._act_on_announcement(ann('ranking', 'Texas Tech Climbs to No. 9 in AP Top 25', ['Texas Tech']), NOW) == 'poll_check'
    assert w._next_poll_recovery is None                              # recover_polls reads the authoritative page now
    bowl = ann('bowl', 'Boise State Will Face Utah in the LA Bowl', ['Boise State', 'Utah'])
    assert w._act_on_announcement(bowl, NOW) == 'postseason_refresh' and w.p.sent == ['refresh-polls.yml']
    assert w._act_on_announcement(bowl, NOW) == 'postseason_refresh_recent' and len(w.p.sent) == 1
    final = ann('championship', 'Red Raiders Win Big 12 Championship, 31-24 over Utah', ['Texas Tech', 'Utah'])
    assert w._act_on_announcement(final, NOW) == 'results_research' and w.research.next_run is None
    upcoming = ann('championship', 'Texas Tech Secures Berth in Edward Jones Big 12 Football Championship', ['Texas Tech'])
    assert _watcher()._act_on_announcement(upcoming, NOW) == 'recorded'


def test_facts_already_on_the_site_are_not_processed_again():
    w = _watcher(post_games=[{'home': 'Utah', 'away': 'Boise State'}],
                 finals=[{'home': 'Texas Tech', 'away': 'Utah', 'status': 'provisional'}])
    assert w._act_on_announcement(ann('bowl', 'Boise State Will Face Utah in the LA Bowl', ['Boise State', 'Utah']), NOW) == 'already_published'
    assert w._act_on_announcement(ann('result', 'Red Raiders top Utah 31-24 to win title', ['Texas Tech', 'Utah']), NOW) == 'already_published'
    assert w.p.sent == [] and w.research.next_run is not None
    busy = _watcher(runs=[{'status': 'in_progress'}])
    assert busy._act_on_announcement(ann('playoff', 'Oregon Selected as No. 2 Seed in College Football Playoff', ['Oregon']), NOW) == 'postseason_refresh_running'
    assert _watcher(cfp_due=True)._act_on_announcement(ann('ranking', 'Utah moves up in CFP rankings', ['Utah']), NOW) == 'cfp_release_already_watched'


def test_discovery_failures_never_stop_the_watcher():
    w = _watcher()
    class Broken:
        def step(self, active): raise RuntimeError('feed parser exploded')
    w.announcements, w.event_window = Broken(), (lambda now: True)
    assert w.discover_announcements() == []


def test_a_full_scan_never_delays_time_critical_checks():
    """Threaded (production): step() only queues and collects; a slow 115-feed scan runs on its own thread."""
    import threading
    release = threading.Event()
    def slow(url):
        release.wait(5)
        return rss(('Red Raiders Win Big 12 Championship, 31-24 over Utah', NOW - timedelta(minutes=1)), site=url[8:12])
    m = an.AnnouncementMonitor(slow, lambda: NOW, an.team_resolver(TEAMS, FEEDS),
                               [(f'C{i}', f'https://c{i:03d}.example/rss') for i in range(9)],
                               [(f'S{i}', f'https://s{i:03d}.example/rss') for i in range(106)], log=lambda *_: None, threaded=True)
    import time as clock
    started = clock.monotonic()
    assert m.step(active=True) == [] and clock.monotonic() - started < 0.5        # returned at once, nothing read yet
    assert m.backlog() > 0 and m.next_wait(NOW, True) == 15.0
    release.set()
    for _ in range(100):
        if m.backlog() == 0 and m._worker is None:
            break
        clock.sleep(0.02)
    found = m.step(active=True)
    assert m.requests == 115 and len(found) == 115 and m.backlog() == 0


def test_inline_reads_respect_the_budget_and_conference_feeds_come_first():
    ticks = iter(range(1000))
    reads = []
    m = an.AnnouncementMonitor(lambda url: reads.append(url) or rss(), lambda: NOW, an.team_resolver(TEAMS, FEEDS),
                               [('Big 12', 'https://big12.example/rss')], [(f'S{i}', f'https://s{i}.example/rss') for i in range(10)],
                               log=lambda *_: None, timer=lambda: next(ticks))
    m.step(active=True, budget=4)                                                   # three reads, then return
    assert reads == ['https://big12.example/rss', 'https://s0.example/rss', 'https://s1.example/rss']
    m.next_conference = NOW                                                         # conference due again: jumps the queue
    m.step(active=True, budget=3)
    assert reads[3:] == ['https://big12.example/rss', 'https://s2.example/rss'] and m.backlog() == 7


def test_watcher_runs_discovery_after_the_time_critical_checks():
    import inspect
    loop = inspect.getsource(Watcher.run)
    assert loop.index('self.step()') < loop.index('self.discover_announcements()')
