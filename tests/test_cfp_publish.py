"""Automatic CFP publication without CFBD: the dated official release first, confirmed by NCAA.com (independent)."""
import json
from datetime import date, datetime, timezone
from pathlib import Path

import pytest

from cfb_analytics import cfp_publish as cp

# Text of the official November 17, 2026 release as captured from collegefootballplayoff.com by the watcher dry run.
TABLE = ("CFP Selection Committee Completes Its Third Rankings of 2026 11/17/2026 8:46:00 PM | Football Share: "
         "CFP SELECTION COMMITTEE RANKINGS GAMES PLAYED THROUGH SUNDAY, NOVEMBER 15 CURRENT RANK CHANGE PREV. RANK TEAM "
         "OVERALL RECORD 1 -- 1 Georgia 9-1 2 -- 2 Utah 10-0 3 -- 3 Alabama 8-2 4 -- 4 UCLA 10-0 5 ▲1 6 Texas 8-2 "
         "6 ▼1 5 Notre Dame 9-1 7 -- 7 Miami 9-1 8 ▲1 9 Indiana 9-1 9 ▼1 8 Tennessee 8-2 10 -- 10 BYU 8-2 "
         "11 ▲2 13 Wake Forest 9-1 12 -- 12 Texas Tech 9-1 13 ▲3 16 Oregon 7-3 14 ▲6 20 Ohio State 7-3 15 -- 15 Iowa 8-2 "
         "16 ▼5 11 Kentucky 7-3 17 ▲7 24 Boise State 9-1 18 -- 18 USC 7-3 19 ▲4 23 Arizona 7-3 20 ▼6 14 Houston 7-3 "
         "21 ▼4 17 South Carolina 6-4 22 NEW NR Oklahoma 6-4 23 NEW NR Louisville 7-3 24 NEW NR Florida 6-4 "
         "25 ▼6 19 Ole Miss 6-4 Previous Rank = Tuesday, November 10 release.")
HTML = "<html><body><nav>CFP News 1 -- 1 Fake 1-1</nav><div>" + TABLE.replace(" | ", " <span>|</span> ") + "</div></body></html>"
OFFICIAL = [cp.canonical(t) for t in ("Georgia Utah Alabama UCLA Texas|Notre Dame|Miami|Indiana|Tennessee|BYU|Wake Forest|Texas Tech|"
                                       "Oregon|Ohio State|Iowa|Kentucky|Boise State|USC|Arizona|Houston|South Carolina|Oklahoma|"
                                       "Louisville|Florida|Ole Miss").replace("Georgia Utah Alabama UCLA ", "Georgia|Utah|Alabama|UCLA|").split("|")]
KNOWN = set(OFFICIAL) | {"LSU", "Missouri"}
NOV17 = date(2026, 11, 17)


SNAP = {"season": 2026, "poll_weeks": {"ap_top25": 12, "coaches_top25": 12}, "cfp_published_at": "2026-11-10", "cfp_week": 11,
        "cfp_source": "https://collegefootballplayoff.com/news/2026/11/10/rankings", "cfp_top25": []}
AFTER = datetime(2026, 11, 18, 3, 0, tzinfo=timezone.utc)      # Nov 17, 21:00 Central


def test_parses_the_real_official_release_and_ignores_navigation_text():
    rows = cp.parse_official(HTML, NOV17, KNOWN)
    assert [r["rank"] for r in rows] == list(range(1, 26))
    assert rows[6] == {"rank": 7, "team": "Miami (FL)", "record": "9-1"}       # official "Miami" -> app identity
    assert rows[11]["team"] == "Texas Tech" and rows[21]["team"] == "Oklahoma"


@pytest.mark.parametrize("html,reason", [
    (HTML.replace("11/17/2026", "11/10/2026"), "release date"),                # wrong or missing date
    (HTML.replace("TEAM OVERALL RECORD", "TEAM RECORD"), "table not found"),
    (HTML.replace("25 ▼6 19 Ole Miss 6-4", ""), "24 of 25"),                   # incomplete
    (HTML.replace("Ole Miss", "Georgia"), "twice"),                            # duplicate team
    (HTML.replace("Ole Miss", "Mystery U"), "not recognised"),                 # unknown team
])
def test_rejects_undated_incomplete_or_unrecognised_pages(html, reason):
    with pytest.raises(cp.NotPublishable, match=reason):
        cp.parse_official(html, NOV17, KNOWN)


def test_due_release_follows_the_official_schedule():
    assert cp.due_release(datetime(2026, 11, 17, 20, 0, tzinfo=timezone.utc), date(2026, 11, 10)) is None   # 14:00 Central
    assert cp.due_release(AFTER, date(2026, 11, 10)) == NOV17
    assert cp.due_release(AFTER, NOV17) is None                                                        # already published
    assert cp.due_release(datetime(2026, 12, 6, 17, 0, tzinfo=timezone.utc), date(2026, 12, 1)) == date(2026, 12, 6)


GAMES = json.loads(Path("data/cfbd-2026-games.json").read_text())["games"]
NCAA_NAMES = {"Miami (FL)": "Miami", "USC": "Southern Cal"}


def ncaa_page(rows, through="NOV. 15, 2026"):
    """NCAA.com's CFP page layout (as captured on Nov 30) for the given [{rank, team, record}] rows."""
    body = "".join(f"<tr><td>{r['rank']}</td><td>{NCAA_NAMES.get(r['team'], r['team'])}</td><td>{r['record']}</td><td>1</td></tr>"
                   for r in rows)
    return (f"<p>Through Games {through}</p><table><thead><tr><th>RANK</th><th>SCHOOL</th><th>RECORD</th>"
            f"<th>PREVIOUS</th></tr></thead><tbody>{body}</tbody></table>")


ROWS = cp.parse_official(HTML, NOV17, KNOWN)
OFFICIAL_URL = cp.official_url(NOV17)


def pages(official=HTML, ncaa=None):
    from cfb_analytics import poll_sources as ps
    def fetch(url):
        page = {OFFICIAL_URL: official, ps.NCAA_CFP: ncaa}.get(url)
        if page is None:
            raise OSError(f"HTTP Error 404: {url}")
        return page
    return fetch


def run(fetch, snap=SNAP, now=AFTER):
    return cp.run(now, snap, KNOWN, fetch=fetch, games=GAMES)


def test_official_release_publishes_at_once_without_cfbd():
    updated, evidence, message = run(pages())                            # NCAA.com not updated yet; no CFBD call at all
    assert message == "published the 2026-11-17 release (week 12, authoritative_secondary_pending)"
    assert updated["cfp_published_at"] == "2026-11-17" and updated["cfp_week"] == 12
    assert updated["cfp_source"] == OFFICIAL_URL and updated["cfp_verification"] == "authoritative_secondary_pending"
    assert updated["cfp_top25"][6] == {"team": "Miami (FL)", "rank": 7} and updated["poll_weeks"] == SNAP["poll_weeks"]
    assert evidence["kind"] == "official_current_cfp_publication" and len(evidence["rankings"]) == 25
    assert evidence["rankings"][0] == {"team": "Georgia", "rank": 1, "record": "9-1"}
    assert evidence["source_title"] == "CFP Selection Committee Completes Its Third Rankings of 2026"


def test_independent_confirmation_now_or_later_and_disputes_publish_nothing():
    updated, _, message = run(pages(ncaa=ncaa_page(ROWS)))
    assert updated["cfp_verification"] == "two_publisher_verified" and "two_publisher_verified" in message
    # Delayed confirmation: published from the official page first, upgraded when NCAA.com posts the same release.
    pending, _, _ = run(pages())
    later = datetime(2026, 11, 18, 5, 0, tzinfo=timezone.utc)
    assert run(pages(), snap=pending, now=later)[0] is None                # still unconfirmed: nothing changes
    confirmed, _, message = run(pages(ncaa=ncaa_page(ROWS)), snap=pending, now=later)
    assert message.startswith("confirmed the 2026-11-17 release") and confirmed["cfp_verification"] == "two_publisher_verified"
    assert confirmed["cfp_top25"] == pending["cfp_top25"]
    # Conflicting information: the independent publisher lists the same release differently.
    swapped = [dict(r, team={"Georgia": "Utah", "Utah": "Georgia"}.get(r["team"], r["team"])) for r in ROWS]
    updated, _, message = run(pages(ncaa=ncaa_page(swapped)))
    assert updated is None and message.startswith("NOT PUBLISHED") and "disagree" in message


def test_official_page_unavailable_recovers_from_ncaa_or_publishes_nothing():
    updated, _, message = run(pages(official=None, ncaa=ncaa_page(ROWS)))    # official page down: alternative recovery
    assert updated["cfp_verification"] == "alternate_source_pending" and updated["cfp_publisher"] == "NCAA.com"
    stale = ncaa_page(ROWS, through="NOV. 8, 2026")                            # NCAA.com still shows the previous release
    updated, _, message = run(pages(official=None, ncaa=stale))
    assert updated is None and "not a current release" in message           # an outdated source never publishes
    updated, _, message = run(pages(official=None))
    assert updated is None and "not available from a permitted source" in message


def test_published_snapshot_is_retained_by_poll_refresh():
    from cfb_analytics.poll_refresh import retained_verified_cfp
    updated, _, _ = run(pages(ncaa=ncaa_page(ROWS)))
    kept = retained_verified_cfp(updated)
    assert kept["cfp_published_at"] == "2026-11-17" and len(kept["cfp_top25"]) == 25


def test_committed_snapshot_names_are_app_identities():
    report = {t["team"] for t in json.loads(Path("data/season-2026-report.json").read_text())["rankings"]}
    assert set(OFFICIAL) <= report


# The committee's standing rankings page (layout of December 2026): week tabs, then "Full Rankings"; the trailing number
# after a record is the change marker.
STANDING = ("CFP Selection Committee Rankings Rankings 2026 2026 2025 2024 Dec. 6 Dec. 1 Nov. 24 Top 4 Seeds #1 Seed Georgia "
            "12-1 Full Rankings " + " ".join(f"{i} {t} {'9-3' if i > 1 else '12-1'}" + (" 1" if i % 3 == 0 else "")
                                             for i, t in enumerate(["Georgia", "Utah", "Notre Dame", "Wake Forest", "Texas",
                                                                    "Tennessee", "Miami", "BYU", "Indiana", "Texas Tech",
                                                                    "Iowa", "Southern California", "Alabama", "Oklahoma",
                                                                    "UCLA", "Arizona", "Oregon", "Houston", "Florida",
                                                                    "Ohio State", "Ole Miss", "Washington", "Auburn",
                                                                    "Kentucky", "Wisconsin"], 1))
            + " Boise State is the highest ranked team from the Group of Six.")
STANDING_KNOWN = KNOWN | {"Utah", "Notre Dame", "Wake Forest", "UCLA", "Washington", "Auburn", "Wisconsin", "Oklahoma"}


def test_reads_the_standing_rankings_page_for_its_first_week_tab_only():
    rows = cp.parse_official(f"<div>{STANDING}</div>", date(2026, 12, 6), STANDING_KNOWN)
    assert [r["rank"] for r in rows] == list(range(1, 26))
    assert rows[6]["team"] == "Miami (FL)" and rows[11]["team"] == "USC" and rows[24]["team"] == "Wisconsin"
    with pytest.raises(cp.NotPublishable, match="release date"):          # Dec. 1 is an older tab, not the release
        cp.parse_official(f"<div>{STANDING}</div>", date(2026, 12, 1), STANDING_KNOWN)
    # A teaser naming the due day elsewhere on the page must not pass while the first tab is the previous week.
    with pytest.raises(cp.NotPublishable, match="release date"):
        cp.parse_official(f"<div>{STANDING.replace('2024 Dec. 6', '2024 Dec. 1').replace('Top 4', 'Next release Dec. 6 Top 4')}</div>", date(2026, 12, 6), STANDING_KNOWN)
    with pytest.raises(cp.NotPublishable, match="24 of 25"):
        cp.parse_official(f"<div>{STANDING.replace('25 Wisconsin 9-3', '')}</div>", date(2026, 12, 6), STANDING_KNOWN)


def test_acquisition_falls_back_to_the_standing_page_when_the_dated_release_fails():
    from cfb_analytics import poll_sources as ps
    def fetch(url):
        if url == cp.CURRENT_URL:
            return f"<div>{STANDING}</div>"
        raise OSError("redirect loop")
    url, _, parsed = ps.SOURCES["cfp"][0].load(fetch, {"cfp_day": date(2026, 12, 6), "known_teams": STANDING_KNOWN})
    assert url == cp.CURRENT_URL and len(parsed["rows"]) == 25
