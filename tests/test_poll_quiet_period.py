"""After Selection Sunday no weekly AP/Coaches poll exists until the final post-championship poll: games played since
(Army-Navy week, FCS, the postseason) never make a weekly poll due, in the refresh, the watcher or the monitor."""
from datetime import datetime, timezone

from cfb_analytics import event_calendar as cal
from cfb_analytics import freshness_monitor as fm
from cfb_analytics import poll_refresh


def utc(*a):
    return datetime(*a, tzinfo=timezone.utc)


GAMES = {"games": [
    {"week": 14, "start_date": "2026-12-06T00:00:00Z"},                                  # conference championships (Dec 5 CT)
    {"week": 15, "start_date": "2026-12-12T20:00:00Z"},                                  # Army-Navy
    {"week": 1, "start_date": "2026-12-19T17:00:00Z", "season_type": "postseason"},      # bowls / CFP
]}


def test_selection_sunday_is_the_last_weekly_release():
    assert poll_refresh.FINAL_WEEKLY_POLL == datetime(2026, 12, 6, 17, 0, tzinfo=timezone.utc)
    assert poll_refresh.produces_weekly_poll(utc(2026, 12, 6, 0, 0))
    assert not poll_refresh.produces_weekly_poll(utc(2026, 12, 12, 20, 0))


def test_the_week_15_poll_stays_the_expected_one_through_the_postseason():
    for now in (utc(2026, 12, 7, 18), utc(2026, 12, 14, 0), utc(2026, 12, 28, 17)):
        assert poll_refresh.expected_poll_week(now, GAMES) == 15
        assert cal.expected_poll_week(GAMES, now) == 15
    assert not poll_refresh.poll_check_needed(utc(2026, 12, 28, 17), {"poll_weeks": {"ap_top25": 15, "coaches_top25": 15}}, GAMES)


def test_a_missing_week_15_poll_is_still_due_and_still_alerts():
    # The genuine-failure path is unchanged: the Selection Sunday poll not yet acquired stays due and overdue.
    assert poll_refresh.poll_check_needed(utc(2026, 12, 14, 0), {"poll_weeks": {"ap_top25": 14, "coaches_top25": 15}}, GAMES)
    monday = utc(2026, 12, 28, 17)            # Monday: the monitor's overdue window
    assert cal.poll_window(monday) == "overdue"
    alerts = fm.assess(monday, runs={}, crons={}, snapshot=GAMES, live_polls={"poll_weeks": {"ap_top25": 14, "coaches_top25": 15}})
    assert [a["key"] for a in alerts if a["key"].startswith("poll-overdue")] == ["poll-overdue:ap_top25:15"]


def test_no_overdue_alert_for_a_week_16_poll_that_cannot_exist():
    alerts = fm.assess(utc(2026, 12, 28, 17), runs={}, crons={}, snapshot=GAMES,
                       live_polls={"poll_weeks": {"ap_top25": 15, "coaches_top25": 15}})
    assert not [a for a in alerts if a["key"].startswith("poll-overdue")]


def test_a_later_season_is_never_silenced_by_this_seasons_cut_off():
    from datetime import datetime, timezone
    from cfb_analytics.poll_refresh import produces_weekly_poll, FINAL_WEEKLY_POLL, QUIET_UNTIL
    assert not produces_weekly_poll(FINAL_WEEKLY_POLL)
    assert produces_weekly_poll(QUIET_UNTIL)
    assert produces_weekly_poll(datetime(2027, 9, 4, 18, tzinfo=timezone.utc))      # 2027 week 1
    assert produces_weekly_poll(datetime(2027, 12, 12, 18, tzinfo=timezone.utc))    # 2027 week 15, CFP dates not yet set
