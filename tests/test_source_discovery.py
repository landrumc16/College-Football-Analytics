"""Bounded discovery: access rules first, honest identity, no bypass, metadata only (owner directive, 2026-12-31)."""
import io
import json
from urllib.error import HTTPError

from cfb_analytics import source_discovery as SD

ICS = ('BEGIN:VCALENDAR\r\nBEGIN:VEVENT\r\nSUMMARY:Football vs Texas W 31-24\r\nEND:VEVENT\r\n'
       'BEGIN:VEVENT\r\nSUMMARY:Football at LSU\r\nEND:VEVENT\r\nEND:VCALENDAR\r\n')


class Response(io.BytesIO):
    def __init__(self, body, status=200, ctype='text/html'):
        super().__init__(body.encode()); self.status, self.headers = status, {'Content-Type': ctype}

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def opener_for(pages, seen):
    def opener(request, timeout):
        seen.append((request.full_url, request.get_header('User-agent')))
        page = pages.get(request.full_url)
        if isinstance(page, int):
            raise HTTPError(request.full_url, page, 'refused', {}, None)
        if page is None:
            raise HTTPError(request.full_url, 404, 'missing', {}, None)
        return Response(page)
    return opener


def probe(pages, team='A', domain='a.example', per_site=6):
    seen = []
    out = SD.probe_school(team, domain, SD.Budget(50, per_site), opener=opener_for(pages, seen), sleep=lambda s: None)
    return out, seen


def test_ai_agent_restrictions_are_detected_only_for_whole_site_disallows():
    assert SD.ai_agent_restricted('User-agent: CCBot\nDisallow: /\n\nUser-agent: *\nDisallow: /admin')
    assert SD.ai_agent_restricted('User-agent: GPTBot\nUser-agent: ClaudeBot\nDisallow: /')
    assert not SD.ai_agent_restricted('User-agent: *\nDisallow: /\nUser-agent: ClaudeBot\nAllow: /')
    assert not SD.ai_agent_restricted('User-agent: GPTBot\nDisallow: /private\n')


def test_a_refused_robots_txt_or_ai_restriction_means_no_further_request():
    out, seen = probe({'https://a.example/robots.txt': 403})
    assert [u for u, _ in seen] == ['https://a.example/robots.txt'] and 'no request made' in out['status']
    out, seen = probe({'https://a.example/robots.txt': 'User-agent: ClaudeBot\nDisallow: /\n'})
    assert len(seen) == 1 and 'owner decision' in out['status']


def test_probe_follows_robots_identifies_honestly_and_keeps_metadata_only():
    pages = {'https://a.example/robots.txt': 'User-agent: *\nDisallow: /secret\n',
             'https://a.example/': '<a href="/sports/football/schedule">Schedule</a><a href="/secret/x.ics">x</a>',
             'https://a.example/sports/football/schedule':
                 '<a href="/calendar.ics?sport=football">ics</a><a href="/rss?path=football">rss</a>'
                 '<a href="/documents/game-notes.pdf">notes</a>',
             'https://a.example/calendar.ics?sport=football': ICS,
             'https://a.example/rss?path=football': '<rss><item>football</item></rss>'}
    out, seen = probe(pages)
    assert all(ua == SD.USER_AGENT for _, ua in seen)                       # one honest identity
    assert 'https://a.example/secret/x.ics' not in [u for u, _ in seen]     # robots.txt disallow respected
    assert out['calendars'] == [{'url': 'https://a.example/calendar.ics?sport=football', 'events': 2,
                                 'football_events': 2, 'events_naming_targets': 2, 'with_result': 1}]
    assert out['rss'][0]['items'] == 1 and out['links']['game_notes']
    text = json.dumps(out)
    assert 'Texas W 31-24' not in text and '<item>' not in text             # no page text in the summary


def test_a_403_is_recorded_and_never_retried_and_budgets_hold():
    pages = {'https://a.example/robots.txt': 'User-agent: *\nAllow: /\n', 'https://a.example/': 403}
    out, seen = probe(pages)
    assert [u for u, _ in seen].count('https://a.example/') == 1
    assert any(r.get('status') == 403 for r in out['requests'])
    out, seen = probe({'https://a.example/robots.txt': '', 'https://a.example/': '<a href="/sports/football/schedule">'},
                      per_site=2)
    assert len(seen) == 2 and any('budget' in str(r.get('status')) for r in out['requests'])


def test_the_committed_request_is_bounded_and_owner_authorized():
    req = json.loads(open('operations/source-discovery-request.json').read())
    assert req['authorized_by'] == 'owner' and req['max_requests'] <= 180 and req['max_requests_per_site'] <= 6
    assert len(req['schools']) == 17


def test_poll_feed_probe_counts_coaches_items_and_ranks_without_keeping_text():
    pages = {'https://c.example/robots.txt': '', 'https://c.example/rss': '<rss><item><title>Four teams in the Coaches Poll'
             '</title><description>No. 3 Alpha, No. 11 Beta, No. 30 votes</description></item><item>other</item></rss>'}
    seen = []
    out = SD.probe_feed('https://c.example/rss', SD.Budget(10, 6), opener=opener_for(pages, seen), sleep=lambda s: None)
    assert (out['items'], out['coaches_poll_items'], out['ranks_stated']) == (2, 1, [3, 11])
    assert 'Alpha' not in json.dumps(out)
