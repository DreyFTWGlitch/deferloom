import time

import pytest

from deferloom.cron import Cron, _field


def test_parse():
    c = Cron.parse("0 7 * * *")
    assert c.minute == "0" and c.hour == "7"


def test_parse_bad():
    with pytest.raises(ValueError):
        Cron.parse("* * *")


def test_field_star():
    assert _field("*", 13, 0, 59)


def test_field_list_range_step():
    assert _field("1,5,9", 5, 0, 59)
    assert _field("10-20", 15, 0, 59)
    assert not _field("10-20", 21, 0, 59)
    assert _field("*/15", 30, 0, 59)
    assert not _field("*/15", 31, 0, 59)


def test_matches():
    c = Cron.parse("30 6 * * 1")  # Mondays 06:30
    t = time.strptime("2026-06-15 06:30:00", "%Y-%m-%d %H:%M:%S")  # a Monday
    assert c.matches(t)
    t2 = time.strptime("2026-06-16 06:30:00", "%Y-%m-%d %H:%M:%S")
    assert not c.matches(t2)


def test_next_after_snaps_to_next_minute():
    c = Cron.parse("* * * * *")
    base = time.mktime(time.strptime("2026-06-15 10:00:00", "%Y-%m-%d %H:%M:%S"))
    got = time.localtime(c.next_after(base))
    assert (got.tm_hour, got.tm_min, got.tm_sec) == (10, 1, 0)


def test_next_after_exact_time_same_day():
    c = Cron.parse("30 6 * * *")
    base = time.mktime(time.strptime("2026-06-15 05:59:59", "%Y-%m-%d %H:%M:%S"))
    got = time.localtime(c.next_after(base))
    assert (got.tm_hour, got.tm_min) == (6, 30)


def test_next_after_hour_boundary():
    c = Cron.parse("0 * * * *")  # top of every hour
    base = time.mktime(time.strptime("2026-06-15 10:59:30", "%Y-%m-%d %H:%M:%S"))
    got = time.localtime(c.next_after(base))
    assert (got.tm_hour, got.tm_min, got.tm_sec) == (11, 0, 0)


def test_next_after_day_boundary():
    c = Cron.parse("30 6 * * *")
    base = time.mktime(time.strptime("2026-06-15 23:59:59", "%Y-%m-%d %H:%M:%S"))
    got = time.localtime(c.next_after(base))
    assert (got.tm_mday, got.tm_hour, got.tm_min) == (16, 6, 30)


def test_next_after_minute_59_carry():
    # the old ctime-based walker dropped the hour carry when crossing :59
    c = Cron.parse("* * * * *")
    base = time.mktime(time.strptime("2026-06-15 10:59:00", "%Y-%m-%d %H:%M:%S"))
    got = time.localtime(c.next_after(base))
    assert (got.tm_hour, got.tm_min) == (11, 0)
