import io
from cfb_analytics import official_feeds as of


class Robots:
    def __init__(self, delay):
        self.delay = delay

    def can_fetch(self, agent, url):
        return True

    def crawl_delay(self, agent):
        return self.delay


def reader(monkeypatch, delay):
    r = of.OfficialFeedResearcher(feeds={}, conferences={}, pause=0)
    r._robots = {"https://a.example": Robots(delay), "https://b.example": Robots(delay)}
    monkeypatch.setattr(of, "urlopen", lambda req, timeout: io.BytesIO(b"BEGIN:VCALENDAR"))
    return r


def test_same_host_waits_for_its_crawl_delay_other_hosts_do_not(monkeypatch):
    r = reader(monkeypatch, 5)
    t = [100.0]
    waits = []
    clock = lambda: t[0]

    def sleep(s):
        waits.append(round(s, 3))
        t[0] += s
    r._fetch("https://a.example/calendar.ics", clock, sleep)
    t[0] += 1
    r._fetch("https://b.example/calendar.ics", clock, sleep)       # another host: no wait
    r._fetch("https://a.example/rss", clock, sleep)                # same host 1 s later: waits the remaining 4 s
    assert waits == [4.0]
    t[0] += 10
    r._fetch("https://a.example/again", clock, sleep)              # long after: no wait
    assert waits == [4.0]


def test_no_crawl_delay_means_no_wait(monkeypatch):
    r = reader(monkeypatch, None)
    waits = []
    r._fetch("https://a.example/x", lambda: 0.0, waits.append)
    r._fetch("https://a.example/y", lambda: 0.0, waits.append)
    assert waits == []
