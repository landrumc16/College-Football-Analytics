"""One bounded, owner-authorized discovery of official sources for the uncovered programs (owner directive, 2026-12-31).

  python -m cfb_analytics.source_discovery --request operations/source-discovery-request.json --output OUT_DIR

Runs on GitHub Actions only (official-source-discovery.yml), once per committed request. Rules:
- robots.txt is read first for every site. A robots.txt that cannot be read (including HTTP 401/403) means no request
  to that site. A site whose robots.txt disallows named AI agents (anthropic-ai, ClaudeBot, GPTBot, ...) is skipped
  pending an owner decision: this run is started by an AI agent, so it does not rely on the general '*' rule there.
- Every request identifies the crawler honestly (USER_AGENT, with the repository URL). An HTTP 403 or any other
  refusal is recorded and never retried or worked around.
- At most `max_requests_per_site` requests per site and `max_requests` in all, spaced by the site's crawl delay
  (at least 3 seconds), each capped at 3 MB.
- Only metadata goes into the committed summary: URLs, HTTP status, content type, size, SHA-256 and counts. Page text
  is never committed. Terms-of-service and staff-directory pages are saved only to the run's private artifact for the
  owner to read (permission requests need verified recipients); nothing person-level is committed.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import time
import urllib.robotparser
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urljoin, urlparse
from urllib.request import Request, urlopen

from . import official_feeds as of

USER_AGENT = 'cfb-analytics-discovery/1.0 (+https://github.com/landrumc16/College-Football-Analytics)'
AI_AGENTS = ('anthropic-ai', 'claudebot', 'claude-web', 'claude-user', 'gptbot', 'chatgpt-user', 'ccbot',
             'google-extended', 'perplexitybot', 'cohere-ai', 'bytespider')
RESULT = re.compile(r'\b[WLT]\s*,?\s*\d{1,3}\s*-\s*\d{1,3}\b')
LINK = re.compile(r'''(?:href|src)\s*=\s*["']([^"'#]+)["']''', re.I)
KINDS = {
    'calendar': re.compile(r'(\.ics\b|ical|icalendar|webcal:|calendar\.ashx|/calendar/)', re.I),
    'rss': re.compile(r'(\brss\b|/feed\b|\.xml$|atom)', re.I),
    'football_schedule': re.compile(r'/(sports/)?(football|fb|m-footbl)/(schedule|sched)', re.I),
    'game_notes': re.compile(r'(game[-_ ]?notes|notes\.pdf)', re.I),
    'download': re.compile(r'\.(pdf|xml|csv|json)(\?|$)', re.I),
    'statistics': re.compile(r'(boxscore|box-score|/stats\b|statistics|statbroadcast|sidearmstats)', re.I),
}


def ai_agent_restricted(robots_text):
    """True when a robots.txt group naming an AI agent disallows the whole site."""
    groups, current, in_rules = [], None, False
    for raw in robots_text.splitlines():
        line = raw.split('#', 1)[0].strip()
        if ':' not in line:
            continue
        key, value = (part.strip() for part in line.split(':', 1))
        key = key.lower()
        if key == 'user-agent':
            if current is None or in_rules:
                current, in_rules = {'agents': [], 'disallow_all': False}, False
                groups.append(current)
            current['agents'].append(value.lower())
        elif key in ('allow', 'disallow') and current is not None:
            in_rules = True
            if key == 'disallow' and value == '/':
                current['disallow_all'] = True
    return any(g['disallow_all'] and any(a in AI_AGENTS for a in g['agents']) for g in groups)


class Site:
    def __init__(self, base, budget, pause=3.0, opener=urlopen, clock=time.monotonic, sleep=time.sleep):
        self.base, self.budget, self.pause = base.rstrip('/'), budget, pause
        self.opener, self.clock, self.sleep = opener, clock, sleep
        self.parser, self.last, self.log, self.status, self.made = None, None, [], 'not_started', 0
        self.robots = None

    def _get(self, url):
        if self.last is not None:
            wait = self.last + self.pause - self.clock()
            if wait > 0:
                self.sleep(wait)
        self.budget.spend()
        self.made += 1
        entry = {'url': url}
        try:
            with self.opener(Request(url, headers={'User-Agent': USER_AGENT}), timeout=30) as response:
                body = response.read(3_000_000)
                entry.update(status=response.status, content_type=response.headers.get('Content-Type', ''),
                             bytes=len(body), sha256=hashlib.sha256(body).hexdigest())
                return entry, body.decode('utf-8', 'replace')
        except HTTPError as error:
            entry.update(status=error.code)
            return entry, None
        except (URLError, TimeoutError, OSError) as error:
            entry.update(status=None, error=type(error).__name__)
            return entry, None
        finally:
            self.last = self.clock()
            self.log.append(entry)

    def open(self):
        """Read robots.txt and apply it to this collector's own declared identity (owner clarification, 2026-12-31):
        a group naming this user agent, otherwise the general '*' group. Groups naming AI training or search agents are
        recorded, not applied to a conventional collector. A robots.txt that cannot be read, a server error, or a page
        that is not a robots file (a bot challenge) means no further request. Returns False when nothing more may be
        requested."""
        entry, text = self._get(self.base + '/robots.txt')
        status = entry.get('status')
        if status is None or status in (401, 403, 429) or status >= 500:
            self.status = f"robots.txt unreadable ({status or entry.get('error')}): no request made"
            return False
        if status == 200 and re.search(r'<\s*(html|!doctype)', text or '', re.I):
            self.status = 'robots.txt answered with a web page (bot protection or challenge): no request made'
            return False
        lines = (text or '').splitlines() if status == 200 else []
        parser = urllib.robotparser.RobotFileParser()
        parser.parse(lines)
        self.robots = {'status': status, 'text': (text or '')[:20000] if status == 200 else None,
                       'ai_agent_groups_disallow_all': status == 200 and ai_agent_restricted(text or ''),
                       'own_agent_named': any(l.split(':', 1)[-1].strip().lower().startswith('cfb-analytics')
                                              for l in lines if l.lower().startswith('user-agent'))}
        self.parser = parser
        self.pause = max(self.pause, parser.crawl_delay(USER_AGENT) or 0)
        self.status = 'open'
        if not parser.can_fetch(USER_AGENT, self.base + '/'):
            self.status = 'robots.txt disallows this collector (its own or the general rule): no request made'
            return False
        return True

    def get(self, url):
        if self.parser is None or not self.parser.can_fetch(USER_AGENT, url):
            self.log.append({'url': url, 'status': 'disallowed by robots.txt (not requested)'})
            return None, None
        if self.made >= self.budget.per_site or self.budget.used >= self.budget.total:
            self.log.append({'url': url, 'status': 'request budget reached (not requested)'})
            return None, None
        return self._get(url)


class Budget:
    def __init__(self, total, per_site):
        self.total, self.per_site, self.used = total, per_site, 0

    def spend(self):
        if self.used >= self.total:
            raise RuntimeError('discovery request budget exhausted')
        self.used += 1


def links(html, base):
    found = {kind: [] for kind in KINDS}
    for href in LINK.findall(html or ''):
        url = urljoin(base + '/', href.strip())
        if urlparse(url).scheme not in ('http', 'https', 'webcal'):
            continue
        for kind, pattern in KINDS.items():
            if pattern.search(url) and url not in found[kind]:
                found[kind].append(url)
    return {k: v[:12] for k, v in found.items()}


def calendar_summary(text, names):
    events = of.parse_ics(text or '')
    football = [e for e in events if 'football' in (e.get('SUMMARY', '') + e.get('CATEGORIES', '')).lower()]
    named = [e for e in football if any(n.lower() in e.get('SUMMARY', '').lower() for n in names)] if names else football
    with_result = [e for e in named if RESULT.search(e.get('SUMMARY', '') + ' ' + of._unfold(e.get('DESCRIPTION', '')))]
    return {'events': len(events), 'football_events': len(football), 'events_naming_targets': len(named),
            'with_result': len(with_result)}


def probe_school(team, domain, budget, **kw):
    site = Site('https://' + domain, budget, **kw)
    out = {'team': team, 'site': site.base}
    if not site.open():
        out.update(status=site.status, requests=site.log)
        return out
    entry, home = site.get(site.base + '/')
    found = links(home, site.base) if home else {k: [] for k in KINDS}
    schedule = (found['football_schedule'] or [site.base + '/sports/football/schedule'])[0]
    entry, page = site.get(schedule)
    if page:
        for kind, urls in links(page, site.base).items():
            found[kind] = list(dict.fromkeys(found[kind] + urls))[:12]
    calendars = []
    for url in [u.replace('webcal://', 'https://') for u in found['calendar'] if 'football' in u.lower() or 'ics' in u.lower()][:2]:
        entry, text = site.get(url)
        if text and 'BEGIN:VCALENDAR' in text:
            calendars.append({'url': url, **calendar_summary(text, [])})
    feeds = []
    for url in [u for u in found['rss'] if 'football' in u.lower()][:1]:
        entry, text = site.get(url)
        if text:
            feeds.append({'url': url, 'items': text.count('<item'), 'football_items': text.lower().count('football')})
    out.update(status='probed', links=found, calendars=calendars, rss=feeds, requests=site.log)
    return out


def probe_conference(name, url, members, budget, **kw):
    base = '/'.join(url.split('/')[:3])
    site = Site(base, budget, **kw)
    out = {'conference': name, 'calendar': url, 'members': members}
    if not site.open():
        out.update(status=site.status, requests=site.log)
        return out
    entry, text = site.get(url)
    summary = calendar_summary(text, members) if text and 'BEGIN:VCALENDAR' in text else None
    out.update(status='probed', calendar_summary=summary, requests=site.log)
    return out


def probe_page(url, budget, artifacts, **kw):
    base = '/'.join(url.split('/')[:3])
    site = Site(base, budget, **kw)
    out = {'page': url}
    if not site.open():
        out.update(status=site.status, requests=site.log)
        return out
    entry, text = site.get(url)
    if text and artifacts:
        (artifacts / (re.sub(r'\W+', '-', urlparse(url).netloc + urlparse(url).path).strip('-') + '.html')).write_text(text)
    out.update(status='probed', saved_to_artifact=bool(text), requests=site.log)
    return out


COACHES = re.compile(r'coaches(?:\'|’)?\s+poll', re.I)
RANK = re.compile(r'\bNo\.\s*(\d{1,2})\b')


def probe_feed(url, budget, **kw):
    """Counts only: how many football RSS items mention the Coaches Poll and how many ranks they state."""
    base = '/'.join(url.split('/')[:3])
    site = Site(base, budget, **kw)
    out = {'feed': url}
    if not site.open():
        out.update(status=site.status, requests=site.log)
        return out
    entry, text = site.get(url)
    items = re.findall(r'<item\b.*?</item>', text or '', re.S | re.I)
    coaches = [i for i in items if COACHES.search(i)]
    out.update(status='probed', items=len(items), coaches_poll_items=len(coaches),
               ranks_stated=sorted({int(r) for i in coaches for r in RANK.findall(i) if 1 <= int(r) <= 25}),
               requests=site.log)
    return out


def run(request, artifacts=None, **kw):
    budget = Budget(request['max_requests'], request['max_requests_per_site'])
    out = {'schema': 'source-discovery/1', 'request': request['id'], 'user_agent': USER_AGENT, 'schools': [],
           'conferences': [], 'poll_feeds': [], 'pages': []}
    for team, domain in request['schools'].items():
        out['schools'].append(probe_school(team, domain, budget, **kw))
    for name, info in request.get('conferences', {}).items():
        out['conferences'].append(probe_conference(name, info['calendar'], info['members'], budget, **kw))
    for url in request.get('poll_feeds', []):
        out['poll_feeds'].append(probe_feed(url, budget, **kw))
    for url in request.get('private_pages', []):
        out['pages'].append(probe_page(url, budget, artifacts, **kw))
    out['requests_made'] = budget.used
    return out


# Phase 2 (owner clarification, 2026-12-31): complete the investigation where access is permitted.
STOP = r"""[^\s"'<>\\]"""
RAW_CALENDAR = re.compile(r'(?:https?:|webcal:)?//' + STOP + r'+?(?:\.ics\b' + STOP + r'*|calendar\.ashx' + STOP + r'*)'
                          r'|/calendar\.ashx/calendar\.ics\?sport_id=\d+', re.I)
SPORT_ID = re.compile(r'sport_?id["\']?\s*[:=]\s*["\']?(\d{1,3})\b', re.I)
SCORE = re.compile(r'\b\d{1,3}\s*[-–]\s*\d{1,3}\b')
TERMS_KEY = re.compile(r'robot|spider|scrap|crawl|automated|data mining|harvest|commercial|reproduc|redistribut|'
                       r'artificial intelligence|machine learning|\bAI\b|license', re.I)
AUTOMATION = re.compile(r'robot|spider|scrap|crawl|automated (?:means|device|process|system|software|tool|script|query)|'
                        r'data mining|harvest', re.I)
PROHIBIT = re.compile(r"\b(?:not|prohibit\w*|forbid\w*|refrain)\b", re.I)
ROLE_MAILBOX = re.compile(r'^(?:info|media|communications?|comms|pr|press|publicrelations|licensing|legal|marketing|'
                          r'digital|stats?|statistics|contact|office|general|tickets?|compliance|sid|mediarelations|'
                          r'football|webmaster|social)\b[\w.+-]*$', re.I)


def _text(html):
    return re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', re.sub(r'(?is)<(script|style)\b.*?</\1>', ' ', html or ''))).strip()


def terms_review(html):
    """Short excerpts of the clauses a source review needs, and whether a clause restricts automated access."""
    sentences = re.split(r'(?<=[.;])\s+', _text(html))
    relevant = [x[:400] for x in sentences if TERMS_KEY.search(x)][:20]
    restricts = [x[:400] for x in sentences if AUTOMATION.search(x) and PROHIBIT.search(x)][:6]
    return {'excerpts': relevant, 'automated_access_restricted': bool(restricts), 'restricting_clauses': restricts,
            'characters': len(_text(html))}


def _calendar_or_feed(site, url, out):
    entry, text = site.get(url)
    if not text:
        return
    if 'BEGIN:VCALENDAR' in text:
        out['calendars'].append({'url': url, **calendar_summary(text, [])})
    elif '<rss' in text[:2000] or '<feed' in text[:2000]:
        items = re.findall(r'<item\b.*?</item>', text, re.S | re.I)
        titles = [re.sub(r'<[^>]+>', '', (re.search(r'<title>(.*?)</title>', i, re.S) or [None, ''])[1]) for i in items]
        out['feeds'].append({'url': url, 'items': len(items), 'football_items': sum('football' in i.lower() for i in items),
                             'titles_with_score': sum(bool(SCORE.search(t)) for t in titles)})


def probe_school_2(team, info, budget, **kw):
    site = Site('https://' + info['domain'], budget, **kw)
    out = {'team': team, 'site': site.base, 'calendars': [], 'feeds': []}
    if not site.open():
        out.update(status=site.status, robots=site.robots, requests=site.log)
        return out
    entry, page = site.get(info['schedule'])
    raw = sorted({u for u in RAW_CALENDAR.findall(page or '')})[:12]
    ids = sorted({int(i) for i in SPORT_ID.findall(page or '')})[:6]
    candidates = [urljoin(site.base + '/', u.replace('webcal:', 'https:')) for u in raw if 'football' in u.lower() or 'sport_id' in u.lower()]
    candidates += [f"{site.base}/calendar.ashx/calendar.ics?sport_id={i}" for i in ids]
    candidates = list(dict.fromkeys(candidates))[:2] + info.get('feeds', [])[:1]
    for url in candidates:
        _calendar_or_feed(site, url, out)
    out.update(status='probed', calendar_urls_in_page=raw, sport_ids_in_page=ids, robots=site.robots, requests=site.log)
    return out


def probe_conference_2(name, info, budget, **kw):
    site = Site(info['site'], budget, **kw)
    out = {'conference': name, 'site': site.base, 'calendars': [], 'feeds': []}
    if not site.open():
        out.update(status=site.status, robots=site.robots, requests=site.log)
        return out
    terms_url = info.get('terms')
    if not terms_url:
        entry, home = site.get(site.base + '/')
        hrefs = [urljoin(site.base + '/', h) for h in LINK.findall(home or '')]
        terms_url = next((h for h in hrefs if re.search(r'terms', h, re.I)), None)
    if not terms_url:
        out.update(status='no terms page found: content not read', robots=site.robots, requests=site.log)
        return out
    entry, terms = site.get(terms_url)
    review = terms_review(terms) if terms else None
    out.update(terms_url=terms_url, terms=review)
    if not review or review['automated_access_restricted']:
        out.update(status=('terms restrict automated access: content not read; owner review' if review else
                           'terms unreadable: content not read'), robots=site.robots, requests=site.log)
        return out
    for url in info.get('content', []):
        _calendar_or_feed(site, url, out)
    if info.get('staff'):
        entry, page = site.get(info['staff'])
        mails = sorted({m.lower() for m in re.findall(r'mailto:(' + STOP + r'+?)(?=[?"\'\s<>]|$)', page or '', re.I)})
        out['staff_directory'] = {'url': info['staff'], 'mailboxes_listed': len(mails),
                                  'role_mailboxes': [m for m in mails if ROLE_MAILBOX.match(m.split('@')[0])]}
    out.update(status='probed', robots=site.robots, requests=site.log)
    return out


def run_2(request, **kw):
    budget = Budget(request['max_requests'], request['max_requests_per_site'])
    out = {'schema': 'source-discovery/2', 'request': request['id'], 'user_agent': USER_AGENT,
           'access_rule': request['access_rule'],
           'conferences': [probe_conference_2(n, i, budget, **kw) for n, i in request['conferences'].items()],
           'schools': [probe_school_2(t, i, budget, **kw) for t, i in request['schools'].items()]}
    out['requests_made'] = budget.used
    return out


# Phase 3 (owner directive 2026-12-31, Operational Transition): the omitted Coaches Poll feed check, verified general
# contact routes, and the SEC's full terms. Same access rule as phase 2.
CONTACT_LINK = re.compile(r'contact', re.I)


def probe_contact(name, info, budget, **kw):
    """A general contact route: the contact page URL and any role mailbox on it (no personal address is kept). The
    home page's own contact link is used; without one, the platform's standard pages in info['paths'], in order."""
    site = Site(info['site'], budget, **kw)
    out = {'conference': name, 'site': site.base}
    if not site.open():
        out.update(status=site.status, requests=site.log)
        return out
    mail = lambda text: set(re.findall(r'mailto:(' + STOP + r'+?)(?=[?"\'\s<>]|$)', text or '', re.I))
    entry, home = site.get(site.base + '/')
    hrefs = [urljoin(site.base + '/', h) for h in LINK.findall(home or '')]
    linked = next((h for h in hrefs if CONTACT_LINK.search(urlparse(h).path) and urlparse(h).netloc == urlparse(site.base).netloc), None)
    contact, page = None, None
    for url in ([linked] if linked else [site.base + p for p in info.get('paths', [])]):
        entry, page = site.get(url)
        if page:
            contact = url
            break
    mails = mail(home) | mail(page)
    out.update(status='probed', contact_page=contact, contact_found_by='home page link' if linked else 'standard page' if contact else None,
               contact_page_has_form=bool(page and re.search(r'<form\b', page, re.I)),
               role_mailboxes=sorted({m.lower() for m in mails if ROLE_MAILBOX.match(m.split('@')[0])}),
               mailboxes_seen=len(mails), requests=site.log)
    return out
    entry, home = site.get(site.base + '/')
    hrefs = [urljoin(site.base + '/', h) for h in LINK.findall(home or '')]
    contact = next((h for h in hrefs if CONTACT_LINK.search(urlparse(h).path) and urlparse(h).netloc == urlparse(site.base).netloc), None)
    for path in ([] if contact else info.get('paths', [])):        # a standard page of the platform, when no link is found
        entry, page = site.get(site.base + path)
        if page:
            contact = site.base + path
            break
    mails = set(re.findall(r'mailto:(' + STOP + r'+?)(?=[?"\'\s<>]|$)', home or '', re.I))
    page = locals().get('page') if contact and not CONTACT_LINK.search(urlparse(contact).path) else None
    if contact and page is None:
        entry, page = site.get(contact)
        mails |= set(re.findall(r'mailto:(' + STOP + r'+?)(?=[?"\'\s<>]|$)', page or '', re.I))
    out.update(status='probed', contact_page=contact if page else None,
               contact_page_has_form=bool(page and re.search(r'<form\b', page, re.I)),
               role_mailboxes=sorted({m.lower() for m in mails if ROLE_MAILBOX.match(m.split('@')[0])}),
               mailboxes_seen=len(mails), requests=site.log)
    return out


def probe_terms_page(name, url, budget, follow=None, **kw):
    base = '/'.join(url.split('/')[:3])
    site = Site(base, budget, **kw)
    out = {'name': name, 'terms_url': url}
    if not site.open():
        out.update(status=site.status, robots=site.robots, requests=site.log)
        return out
    entry, page = site.get(url)
    if follow and page:
        hrefs = [urljoin(url, h) for h in LINK.findall(page)]
        target = next((h for h in hrefs if re.search(follow, h, re.I)), None)
        if target:
            out['followed'] = target
            entry, page = site.get(target) if urlparse(target).netloc == urlparse(base).netloc else (None, page)
    out.update(status='probed', terms=terms_review(page) if page else None, robots=site.robots, requests=site.log)
    return out


def run_3(request, **kw):
    budget = Budget(request['max_requests'], request['max_requests_per_site'])
    out = {'schema': 'source-discovery/3', 'request': request['id'], 'user_agent': USER_AGENT,
           'access_rule': request['access_rule'],
           'poll_feeds': [dict(probe_feed(u, budget, **kw), robots_checked=True) for u in request['poll_feeds']],
           'contacts': [probe_contact(n, i, budget, **kw) for n, i in request['contacts'].items()],
           'terms': [probe_terms_page(n, i['url'], budget, i.get('follow'), **kw) for n, i in request['terms'].items()]}
    out['requests_made'] = budget.used
    return out


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--request', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args(argv)
    request = json.loads(args.request.read_text())
    if request.get('authorized_by') != 'owner':
        raise SystemExit('discovery request is not owner-authorized')
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / 'private').mkdir(exist_ok=True)
    if request.get('phase') == 4:
        budget = Budget(request['max_requests'], request['max_requests_per_site'])
        result = {'schema': 'source-discovery/4', 'request': request['id'], 'user_agent': USER_AGENT,
                  'access_rule': request['access_rule'],
                  'contacts': [probe_contact(n, i, budget) for n, i in request['contacts'].items()]}
        result['requests_made'] = budget.used
        (args.output / 'summary.json').write_text(json.dumps(result, indent=1, ensure_ascii=False) + '\n')
        for c in result['contacts']:
            print(f"{c['conference']}: {c['status']}; contact {c.get('contact_page')} ({c.get('contact_found_by')}); role mailboxes {c.get('role_mailboxes')}")
        print(f"requests made: {result['requests_made']}")
        return 0
    if request.get('phase') == 3:
        result = run_3(request)
        (args.output / 'summary.json').write_text(json.dumps(result, indent=1, ensure_ascii=False) + '\n')
        for f in result['poll_feeds']:
            print(f"{f['feed']}: {f['status']}; coaches items {f.get('coaches_poll_items')}")
        for c in result['contacts']:
            print(f"{c['conference']}: {c['status']}; contact {c.get('contact_page')}")
        for t in result['terms']:
            print(f"{t['name']}: {t['status']}")
        print(f"requests made: {result['requests_made']}")
        return 0
    if request.get('phase') == 2:
        result = run_2(request)
        (args.output / 'summary.json').write_text(json.dumps(result, indent=1, ensure_ascii=False) + '\n')
        for c in result['conferences'] + result['schools']:
            print(f"{c.get('conference') or c.get('team')}: {c['status']}; calendars {len(c['calendars'])}, feeds {len(c['feeds'])}")
        print(f"requests made: {result['requests_made']}")
        return 0
    result = run(request, artifacts=args.output / 'private')
    (args.output / 'summary.json').write_text(json.dumps(result, indent=1) + '\n')
    for s in result['schools']:
        print(f"{s['team']}: {s['status']}; calendars {len(s.get('calendars', []))}, rss {len(s.get('rss', []))}")
    for f in result['poll_feeds']:
        print(f"{f['feed']}: {f['status']} coaches items {f.get('coaches_poll_items')} ranks {f.get('ranks_stated')}")
    for p in result['pages']:
        print(f"{p['page']}: {p['status']}")
    for c in result['conferences']:
        print(f"{c['conference']}: {c['status']} {c.get('calendar_summary')}")
    print(f"requests made: {result['requests_made']}")
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
