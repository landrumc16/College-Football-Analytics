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
    # Owner clarification 2026-12-31: a group naming an AI agent is recorded, and the collector's own or the general
    # rule governs. Run 1 (2026-12-31, run 52987147150) applied the earlier, stricter skip.
    out, seen = probe({'https://a.example/robots.txt': 'User-agent: ClaudeBot\nDisallow: /\n'})
    assert len(seen) > 1 and out['status'] == 'probed'
    out, seen = probe({'https://a.example/robots.txt': 'User-agent: *\nDisallow: /\n'})
    assert len(seen) == 1 and 'disallows this collector' in out['status']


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
    assert req['authorized_by'] == 'owner' and req['max_requests'] <= 180 and req['max_requests_per_site'] <= 6 and req.get('phase') == 4
    assert len(req['contacts']) == 5 and 'Sidearm Sports' in req['contacts']


def test_poll_feed_probe_counts_coaches_items_and_ranks_without_keeping_text():
    pages = {'https://c.example/robots.txt': '', 'https://c.example/rss': '<rss><item><title>Four teams in the Coaches Poll'
             '</title><description>No. 3 Alpha, No. 11 Beta, No. 30 votes</description></item><item>other</item></rss>'}
    seen = []
    out = SD.probe_feed('https://c.example/rss', SD.Budget(10, 6), opener=opener_for(pages, seen), sleep=lambda s: None)
    assert (out['items'], out['coaches_poll_items'], out['ranks_stated']) == (2, 1, [3, 11])
    assert 'Alpha' not in json.dumps(out)


# Phase 2: the collector's own declared identity governs (owner clarification, 2026-12-31).
def site_open(robots):
    seen = []
    site = SD.Site('https://a.example', SD.Budget(10, 6), opener=opener_for({'https://a.example/robots.txt': robots}, seen),
                   sleep=lambda s: None)
    return site.open(), site


def test_phase_two_applies_own_or_general_rules_and_records_ai_agent_groups():
    ok, site = site_open('User-agent: GPTBot\nDisallow: /\n\nUser-agent: *\nDisallow: /admin\n')
    assert ok and site.robots['ai_agent_groups_disallow_all']
    assert not site_open('User-agent: *\nDisallow: /\n')[0]
    assert not site_open('User-agent: cfb-analytics-discovery\nDisallow: /\n\nUser-agent: *\nAllow: /\n')[0]
    assert not site_open('<!DOCTYPE html><html>challenge</html>')[0]            # bot protection is an access control
    assert not site_open(503)[0] and not site_open(429)[0]


def test_terms_that_restrict_automated_access_stop_the_site_before_content():
    restrictive = '<p>You agree not to use any robot, spider or other automated means to access the Site.</p>'
    assert SD.terms_review(restrictive)['automated_access_restricted']
    assert not SD.terms_review('<p>Content is for personal, non-commercial use.</p>')['automated_access_restricted']
    pages = {'https://c.example/robots.txt': '', 'https://c.example/terms': restrictive, 'https://c.example/cal.ics': ICS}
    seen = []
    out = SD.probe_conference_2('C', {'site': 'https://c.example', 'terms': 'https://c.example/terms',
                                      'content': ['https://c.example/cal.ics']},
                                SD.Budget(10, 6), opener=opener_for(pages, seen), sleep=lambda s: None)
    assert 'owner review' in out['status'] and 'https://c.example/cal.ics' not in [u for u, _ in seen]


def test_staff_directories_yield_role_mailboxes_only():
    pages = {'https://c.example/robots.txt': '', 'https://c.example/terms': '<p>Personal use.</p>',
             'https://c.example/staff': '<a href="mailto:media@c.example">x</a><a href="mailto:jane.doe@c.example">y</a>'}
    out = SD.probe_conference_2('C', {'site': 'https://c.example', 'terms': 'https://c.example/terms',
                                      'staff': 'https://c.example/staff'},
                                SD.Budget(10, 6), opener=opener_for(pages, []), sleep=lambda s: None)
    assert out['staff_directory'] == {'url': 'https://c.example/staff', 'mailboxes_listed': 2,
                                      'role_mailboxes': ['media@c.example']}
    assert 'jane' not in json.dumps(out)


def test_school_probe_finds_calendar_ids_in_page_source():
    pages = {'https://s.example/robots.txt': '', 'https://s.example/sched': '<script>{"sport_id": 7}</script>',
             'https://s.example/calendar.ashx/calendar.ics?sport_id=7': ICS}
    out = SD.probe_school_2('S', {'domain': 's.example', 'schedule': 'https://s.example/sched'},
                            SD.Budget(10, 6), opener=opener_for(pages, []), sleep=lambda s: None)
    assert out['sport_ids_in_page'] == [7] and out['calendars'][0]['with_result'] == 1


def test_contact_probe_keeps_the_route_and_role_mailboxes_only():
    pages = {'https://c.example/robots.txt': '', 'https://c.example/': '<a href="/contact-us">Contact</a>',
             'https://c.example/contact-us': '<form></form><a href="mailto:info@c.example">i</a><a href="mailto:j.doe@c.example">j</a>'}
    out = SD.probe_contact('C', {'site': 'https://c.example'}, SD.Budget(10, 6), opener=opener_for(pages, []), sleep=lambda s: None)
    assert out['contact_page'] == 'https://c.example/contact-us' and out['contact_page_has_form']
    assert out['role_mailboxes'] == ['info@c.example'] and 'doe' not in json.dumps(out)


def test_contact_probe_falls_back_to_a_standard_page_without_a_home_page_link():
    pages = {'https://d.example/robots.txt': '', 'https://d.example/': '<div id="app"></div>',
             'https://d.example/staff-directory.aspx': '<a href="mailto:media@d.example">m</a><a href="mailto:a.person@d.example">p</a>'}
    out = SD.probe_contact('D', {'site': 'https://d.example', 'paths': ['/staff-directory.aspx']}, SD.Budget(10, 6),
                           opener=opener_for(pages, []), sleep=lambda s: None)
    assert out['contact_page'] == 'https://d.example/staff-directory.aspx' and out['contact_found_by'] == 'standard page'
    assert out['role_mailboxes'] == ['media@d.example'] and 'person' not in json.dumps(out)
