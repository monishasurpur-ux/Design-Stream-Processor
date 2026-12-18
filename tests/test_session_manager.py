
from datetime import datetime, timedelta, timezone

import pytest

from event_processor.aggregator import SessionAggregator
from event_processor.models import Event
from event_processor.session_manager import SessionManager


BASE_TIME = datetime(2026, 12, 18, 10, 0, tzinfo=timezone.utc)


def make_event(
    event_id="evt_001",
    session_id="session_101",
    seconds=0,
    event_type="page_view",
):
    return Event(
        event_id=event_id,
        session_id=session_id,
        timestamp=BASE_TIME + timedelta(seconds=seconds),
        event_type=event_type,
        payload={},
    )


def make_manager(
    inactivity=60,
    max_lifetime=3600,
    max_sessions=100,
):
    aggregator = SessionAggregator(
        max_active_sessions=max_sessions
    )
    manager = SessionManager(
        aggregator=aggregator,
        inactivity_timeout_seconds=inactivity,
        max_lifetime_seconds=max_lifetime,
    )
    return aggregator, manager


def add_event(aggregator, manager, event):
    session = aggregator.add_event(event)
    manager.record_event(session)


def test_session_does_not_expire_before_deadline():
    aggregator, manager = make_manager()
    add_event(aggregator, manager, make_event())

    watermark = BASE_TIME + timedelta(seconds=59)

    assert manager.expire_due_sessions(watermark) == []
    assert aggregator.active_session_count == 1


def test_session_expires_after_inactivity_deadline():
    aggregator, manager = make_manager()
    add_event(aggregator, manager, make_event())

    watermark = BASE_TIME + timedelta(seconds=61)

    completed = manager.expire_due_sessions(watermark)

    assert len(completed) == 1
    assert completed[0]["completion_reason"] == "inactivity_timeout"
    assert completed[0]["event_count"] == 1
    assert aggregator.active_session_count == 0


def test_session_is_not_expired_at_exact_deadline():
    aggregator, manager = make_manager()
    add_event(aggregator, manager, make_event())

    watermark = BASE_TIME + timedelta(seconds=60)

    assert manager.expire_due_sessions(watermark) == []
    assert aggregator.active_session_count == 1


def test_session_expires_when_maximum_lifetime_is_reached():
    aggregator, manager = make_manager(
        inactivity=3600,
        max_lifetime=120,
    )
    add_event(aggregator, manager, make_event())

    watermark = BASE_TIME + timedelta(seconds=121)

    completed = manager.expire_due_sessions(watermark)

    assert len(completed) == 1
    assert completed[0]["completion_reason"] == "maximum_lifetime"


def test_new_event_updates_inactivity_deadline():
    aggregator, manager = make_manager()

    add_event(aggregator, manager, make_event(seconds=0))
    add_event(
        aggregator,
        manager,
        make_event(
            event_id="evt_002",
            seconds=30,
            event_type="login",
        ),
    )

    # The old inactivity deadline is no longer valid.
    watermark = BASE_TIME + timedelta(seconds=61)

    assert manager.expire_due_sessions(watermark) == []
    assert aggregator.active_session_count == 1

    # The updated deadline is 90 seconds after the base time.
    watermark = BASE_TIME + timedelta(seconds=91)

    completed = manager.expire_due_sessions(watermark)

    assert len(completed) == 1
    assert completed[0]["event_count"] == 2


def test_out_of_order_event_updates_session_deadlines():
    aggregator, manager = make_manager(
        inactivity=60,
        max_lifetime=3600,
    )

    add_event(aggregator, manager, make_event(seconds=30))
    add_event(
        aggregator,
        manager,
        make_event(
            event_id="evt_002",
            seconds=10,
            event_type="login",
        ),
    )

    watermark = BASE_TIME + timedelta(seconds=91)

    completed = manager.expire_due_sessions(watermark)

    assert len(completed) == 1
    assert completed[0]["start_time"] == BASE_TIME.replace(
        second=10
    ).isoformat()
    assert completed[0]["end_time"] == (
        BASE_TIME + timedelta(seconds=30)
    ).isoformat()


def test_flush_all_completes_sessions_without_closing_events():
    aggregator, manager = make_manager()

    add_event(aggregator, manager, make_event())
    add_event(
        aggregator,
        manager,
        make_event(
            event_id="evt_002",
            session_id="session_202",
            seconds=10,
        ),
    )

    completed = manager.flush_all()

    assert len(completed) == 2
    assert all(
        item["completion_reason"] == "end_of_input"
        for item in completed
    )
    assert aggregator.active_session_count == 0


def test_flush_all_on_empty_manager():
    aggregator, manager = make_manager()

    assert manager.flush_all() == []
    assert aggregator.active_session_count == 0


def test_old_deadline_entries_do_not_expire_updated_session():
    aggregator, manager = make_manager()

    add_event(aggregator, manager, make_event(seconds=0))
    add_event(
        aggregator,
        manager,
        make_event(
            event_id="evt_002",
            seconds=30,
        ),
    )

    # The old deadline must not expire the updated session.
    completed = manager.expire_due_sessions(
        BASE_TIME + timedelta(seconds=61)
    )

    assert completed == []
    assert aggregator.active_session_count == 1


def test_deadline_heap_remains_bounded():
    aggregator, manager = make_manager(max_sessions=1)

    for second in range(50):
        event = make_event(
            event_id=f"evt_{second}",
            seconds=second,
        )
        add_event(aggregator, manager, event)

    # One active session needs only two current deadlines.
    assert len(manager._deadlines) <= 2


def test_invalid_timeout_configuration():
    aggregator = SessionAggregator()

    with pytest.raises(ValueError):
        SessionManager(
            aggregator,
            inactivity_timeout_seconds=0,
        )

    with pytest.raises(ValueError):
        SessionManager(
            aggregator,
            max_lifetime_seconds=-1,
        )


def test_watermark_must_include_timezone():
    aggregator, manager = make_manager()
    add_event(aggregator, manager, make_event())

    naive_watermark = datetime(2026, 12, 18, 10, 2)

    with pytest.raises(ValueError):
        manager.expire_due_sessions(naive_watermark)
