
from datetime import datetime, timezone

import pytest

from event_processor.models import Event
from event_processor.aggregator import (
    SessionAggregator,
    SessionCapacityError,
    SessionLimitError,
)


def make_event(
    event_id="evt_001",
    session_id="session_101",
    minute=0,
    event_type="page_view",
):
    return Event(
        event_id=event_id,
        session_id=session_id,
        timestamp=datetime(
            2026, 12, 18, 10, minute,
            tzinfo=timezone.utc
        ),
        event_type=event_type,
        payload={},
    )


def test_create_session():
    aggregator = SessionAggregator()

    session = aggregator.add_event(make_event())

    assert session.session_id == "session_101"
    assert session.event_count == 1


def test_multiple_events_same_session():
    aggregator = SessionAggregator()

    aggregator.add_event(make_event("evt_001", minute=0))
    aggregator.add_event(make_event("evt_002", minute=1))

    session = aggregator.get_session("session_101")

    assert session.event_count == 2


def test_out_of_order_timestamps():
    aggregator = SessionAggregator()

    aggregator.add_event(make_event("evt_001", minute=5))
    aggregator.add_event(make_event("evt_002", minute=2))
    aggregator.add_event(make_event("evt_003", minute=8))

    session = aggregator.get_session("session_101")

    assert session.start_time.minute == 2
    assert session.end_time.minute == 8


def test_event_type_counting():
    aggregator = SessionAggregator()

    aggregator.add_event(
        make_event("evt_001", event_type="page_view")
    )

    aggregator.add_event(
        make_event("evt_002", event_type="page_view")
    )

    aggregator.add_event(
        make_event("evt_003", event_type="purchase")
    )

    session = aggregator.get_session("session_101")

    assert session.event_types["page_view"] == 2
    assert session.event_types["purchase"] == 1


def test_active_session_capacity():
    aggregator = SessionAggregator(max_active_sessions=1)

    aggregator.add_event(
        make_event("evt_001", session_id="session_101")
    )

    with pytest.raises(SessionCapacityError):
        aggregator.add_event(
            make_event("evt_002", session_id="session_102")
        )


def test_event_type_capacity():
    aggregator = SessionAggregator(
        max_event_types_per_session=1
    )

    aggregator.add_event(
        make_event("evt_001", event_type="page_view")
    )

    with pytest.raises(SessionLimitError):
        aggregator.add_event(
            make_event("evt_002", event_type="purchase")
        )


def test_event_count_capacity():
    aggregator = SessionAggregator(
        max_events_per_session=2
    )

    aggregator.add_event(make_event("evt_001"))
    aggregator.add_event(make_event("evt_002"))

    with pytest.raises(SessionLimitError):
        aggregator.add_event(make_event("evt_003"))


def test_remove_session():
    aggregator = SessionAggregator()

    aggregator.add_event(make_event())

    removed = aggregator.remove_session("session_101")

    assert removed is not None
    assert aggregator.active_session_count == 0


def test_remove_nonexistent_session():
    aggregator = SessionAggregator()

    assert aggregator.remove_session("unknown") is None


def test_capacity_failure_does_not_corrupt_session():
    aggregator = SessionAggregator(
        max_event_types_per_session=1
    )

    aggregator.add_event(
        make_event("evt_001", event_type="page_view")
    )

    with pytest.raises(SessionLimitError):
        aggregator.add_event(
            make_event("evt_002", minute=5, event_type="purchase")
        )

    session = aggregator.get_session("session_101")

    assert session.event_count == 1
    assert session.end_time.minute == 0
    assert session.event_types == {"page_view": 1}
