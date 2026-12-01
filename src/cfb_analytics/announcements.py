"""Announcement discovery from official conference and school news feeds (RSS), for the event watcher.

Conference offices and schools post an announcement within minutes of a result, a ranking release, a championship
berth, a playoff selection or a bowl invitation. This module reads those public RSS feeds (robots.txt-checked,
identified, one request per feed per check), recognises the kind of announcement from its headline, names the FBS
teams involved, and remembers every item it has seen.

An announcement never publishes anything by itself. It only tells the watcher to run the existing acquisition for
that kind of fact *now* (official calendars for results, the authoritative poll page, the CFP selections and
calendar-verified bowl games); those paths validate and publish exactly as before. Facts already on the site are
not processed again.
"""
from __future__ import annotations

import html
import re
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime

ITEM = re.compile(r'<item\b[^>]*>(.*?)</item>', re.S | re.I)

# Most specific first: a "CFP first round" headline also says "championship", a bowl headline may mention a ranking.
def _both(subject, action):
    """Both phrases anywhere in the headline, in either order."""
    return re.compile(rf'(?=.*(?:{subject}))(?=.*(?:{action}))', re.I)


KINDS = (
    ('playoff', _both(r'college football playoff|\bCFP\b',
                      r'\b(selected|selection|seed|seeded|berth|field|bracket|first[- ]round|quarterfinal|semifinal|bid|host)')),
    # "Bowl-bound" / "bowl eligible" describe eligibility after a regular-season win, not an assignment.
    ('bowl', re.compile(r'^(?!.*\bbowl[- ](bound|eligib))(?=.*\bbowl\b)(?=.*\b(accept|invit|select|to face|'
                        r'will (play|face|meet)|headed to|heads to|matchup|versus|against|announce))', re.I)),
    ('ranking', re.compile(r'\b(AP Top 25|AP poll|Coaches Poll|CFP rankings|CFP Top 25|College Football Playoff '
                           r'rankings|national (rankings|polls?)|ranked No\.?)', re.I)),
    ('championship', _both(r'\bchampionship|\btitle\b', r'\b(win|wins|won|claim|claims|clinch|clinches|captur|berth|'
                                                        r'secures|advance|champions?)\b')),
    ('result', re.compile(r'\b(defeats?|beats?|tops|downs|edges?|routs?|blanks|outlasts?|falls?( at| to)|victory|'
                          r'win over|wins at|rall(y|ies) past)\b', re.I)),
)


def _text(fragment, tag):
    match = re.search(rf'<{tag}\b[^>]*>(.*?)</{tag}>', fragment, re.S | re.I)
    if not match:
        return ''
    value = re.sub(r'^<!\[CDATA\[|\]\]>$', '', match.group(1).strip())
    return html.unescape(re.sub(r'<[^>]+>', ' ', value)).strip()


def parse_rss(xml):
    items = []
    for fragment in ITEM.findall(xml or ''):
        title, link = _text(fragment, 'title'), _text(fragment, 'link')
        try:
            published = parsedate_to_datetime(_text(fragment, 'pubDate')).astimezone(timezone.utc)
        except (TypeError, ValueError, IndexError):
            published = None
        guid = _text(fragment, 'guid') or link or title
        if title:
            items.append({'title': re.sub(r'\s+', ' ', title), 'link': link, 'guid': guid, 'published': published})
    return items


def classify(title):
    for kind, pattern in KINDS:
        if pattern.search(title):
            return kind
    return None


def feed_urls(feeds, conferences):
    """Verified feed URLs (`rss` in operations/official-feeds.json): conference offices, then schools."""
    def urls(entries):
        return [(name, info['site'].rstrip('/') + info['rss']) for name, info in sorted(entries.items())
                if info.get('site') and info.get('rss')]
    return urls(conferences), urls(feeds)


class AnnouncementMonitor:
    """Reads the feeds on its own timer: conference feeds every `active` interval during event windows (every
    `idle` interval otherwise), school feeds every `school` interval. Returns only new, recognised announcements
    published within `max_age` (older items are history, already reflected by the regular acquisition)."""

    def __init__(self, read, clock, resolve, conference_urls, school_urls=(), *, active=timedelta(minutes=2),
                 idle=timedelta(minutes=30), school=timedelta(minutes=15), max_age=timedelta(hours=12), log=print):
        self.read, self.clock, self.resolve, self.log = read, clock, resolve, log
        self.conference_urls, self.school_urls = list(conference_urls), list(school_urls)
        self.schools = {name for name, _ in self.school_urls}
        self.active, self.idle, self.school, self.max_age = active, idle, school, max_age
        self.seen, self.found, self.failures, self.requests = set(), [], {}, 0
        self.next_conference = self.next_school = None

    def _due(self, now, active):
        due = []
        if self.next_conference is None or now >= self.next_conference:
            self.next_conference = now + (self.active if active else self.idle)
            due += self.conference_urls
        if self.school_urls and (self.next_school is None or now >= self.next_school):
            self.next_school = now + (self.school if active else self.idle)
            due += self.school_urls
        return due

    def next_wait(self, now, active):
        times = [t for t in (self.next_conference, self.next_school if self.school_urls else None) if t]
        return max(30.0, min((t - now).total_seconds() for t in times)) if times else (self.active if active else self.idle).total_seconds()

    def step(self, active):
        now, new = self.clock(), []
        for publisher, url in self._due(now, active):
            try:
                self.requests += 1
                items = parse_rss(self.read(url))
                self.failures.pop(url, None)
            except Exception as error:                        # one unreadable feed never blocks the others
                self.failures[url] = f'{type(error).__name__}: {str(error)[:80]}'
                continue
            for item in items:
                key = item['guid']
                if key in self.seen:
                    continue
                self.seen.add(key)
                if item['published'] is None or now - item['published'] > self.max_age or item['published'] > now + timedelta(hours=1):
                    continue
                kind = classify(item['title'])
                if kind is None:
                    continue
                teams = self.resolve(item['title'])
                if publisher in self.schools and publisher not in teams:
                    teams = [publisher] + teams                       # a school's own feed is about the school
                announcement = {'kind': kind, 'title': item['title'], 'link': item['link'], 'publisher': publisher,
                                'published_at': item['published'].isoformat(), 'seen_at': now.isoformat(),
                                'teams': teams, 'action': None}
                self.found.append(announcement)
                new.append(announcement)
                self.log(f"announcement ({kind}): {item['title']} [{publisher}]")
        return new

    def record(self):
        return {'requests': self.requests, 'feeds': len(self.conference_urls) + len(self.school_urls),
                'unreadable': dict(sorted(self.failures.items())[:20]), 'announcements': self.found[-100:]}


def team_resolver(teams, feeds):
    """All FBS teams named in a headline (longest names first, each name once), using the audited aliases."""
    from .postseason_feeds import Resolver
    single = Resolver(teams, feeds)

    def resolve(text):
        found, rest = [], text
        for name, team in single.names:
            pattern = r'(?<![A-Za-z0-9])' + re.escape(name) + r'(?![A-Za-z0-9])'
            if re.search(pattern, rest, re.I):
                if team not in found:
                    found.append(team)
                rest = re.sub(pattern, ' ', rest, flags=re.I)
        return found
    return resolve
