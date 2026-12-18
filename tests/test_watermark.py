
from datetime import datetime, timezone
import pytest

from event_processor.watermark import EventTimeWatermark


def make_timestamp(minutes: int):
    return datetime(
        2026, 12, 18, 10, minutes, 0,
        tzinfo=timezone.utc
    )


def test_initial_watermark_is_none():
    wm = EventTimeWatermark(120)

    assert wm.watermark is None


def test_first_event_creates_watermark():
    wm = EventTimeWatermark(120)

    assert wm.observe(make_timestamp(5)) is False

    assert wm.watermark == make_timestamp(3)


def test_out_of_order_event_within_lateness():
    wm = EventTimeWatermark(120)

    wm.observe(make_timestamp(5))

    assert wm.observe(make_timestamp(4)) is False


def test_event_behind_watermark_is_rejected():
    wm = EventTimeWatermark(120)

    wm.observe(make_timestamp(8))

    assert wm.observe(make_timestamp(2)) is True


def test_watermark_never_moves_backward():
    wm = EventTimeWatermark(120)

    wm.observe(make_timestamp(8))
    previous = wm.watermark

    wm.observe(make_timestamp(6))

    assert wm.watermark == previous


def test_event_exactly_at_watermark_is_accepted():
    wm = EventTimeWatermark(120)

    wm.observe(make_timestamp(8))

    assert wm.observe(make_timestamp(6)) is False


def test_negative_lateness_rejected():
    with pytest.raises(ValueError):
        EventTimeWatermark(-1)


def test_timezone_required():
    wm = EventTimeWatermark(120)

    naive_timestamp = datetime(2026, 12, 18, 10, 5)

    with pytest.raises(ValueError):
        wm.observe(naive_timestamp)


def test_zero_allowed_lateness():
    wm = EventTimeWatermark(0)

    wm.observe(make_timestamp(8))

    assert wm.observe(make_timestamp(7)) is True


def test_is_late_does_not_change_watermark():
    wm = EventTimeWatermark(120)

    wm.observe(make_timestamp(8))
    previous = wm.watermark

    assert wm.is_late(make_timestamp(2)) is True
    assert wm.watermark == previous
