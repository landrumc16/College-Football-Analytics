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
        """Read robots.txt. Returns False when no further request to this site is permitted."""
        entry, text = self._get(self.base + '/robots.txt')
        if entry.get('status') in (401, 403) or (entry.get('status') is None):
            self.status = f"robots.txt unreadable ({entry.get('status') or entry.get('error')}): no request made"
            return False
        parser = urllib.robotparser.RobotFileParser()
        parser.parse((text or '').splitlines() if entry.get('status') == 200 else [])
        if entry.get('status') == 200 and ai_agent_restricted(text or ''):
            self.status = 'robots.txt disallows named AI agents: skipped pending an owner decision'
            return False
        self.parser = parser
        self.pause = max(self.pause, parser.crawl_delay(USER_AGENT) or 0)
        self.status = 'open'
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
