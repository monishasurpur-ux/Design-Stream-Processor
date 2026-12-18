
import json
from datetime import datetime, timedelta, timezone

from event_processor.config import AppConfig
from event_processor.memory_manager import MemoryLimitExceeded
from event_processor.processor import EventProcessor


BASE_TIME = datetime(
    2026, 12, 18, 10, 0, tzinfo=timezone.utc
)


def make_raw_event(
    event_id="evt_001",
    session_id="session_101",
    seconds=0,
    event_type="page_view",
):
    return json.dumps({
        "event_id": event_id,
        "session_id": session_id,
        "timestamp": (
            BASE_TIME + timedelta(seconds=seconds)
        ).isoformat(),
        "event_type": event_type,
        "payload": {},
    })


def make_config(**overrides):
    values = {
        "allowed_lateness_seconds": 0,
        "inactivity_timeout_seconds": 10,
        "max_session_lifetime_seconds": 100,
        "max_memory_mb": 1024,
    }
    values.update(overrides)
    return AppConfig(**values)


def test_processor_completes_sessions_at_end_of_input():
    processor = EventProcessor(
        config=make_config(),
        memory_check_interval=1000,
    )

    events = [
        make_raw_event(),
        make_raw_event(
            event_id="evt_002",
            seconds=5,
            event_type="login",
        ),
    ]

    summaries = list(processor.process_lines(events))

    assert len(summaries) == 1
    assert summaries[0]["session_id"] == "session_101"
    assert summaries[0]["event_count"] == 2
    assert summaries[0]["completion_reason"] == "end_of_input"
    assert processor.stats.accepted_events == 2
    assert processor.stats.completed_sessions == 1


def test_processor_rejects_duplicate_events():
    processor = EventProcessor(
        config=make_config(),
        memory_check_interval=1000,
    )

    event = make_raw_event()

    list(processor.process_lines([event, event]))

    assert processor.stats.accepted_events == 1
    assert processor.stats.duplicate_events == 1


def test_processor_skips_invalid_json():
    processor = EventProcessor(
        config=make_config(),
        memory_check_interval=1000,
    )

    events = [
        "this is not JSON",
        make_raw_event(),
    ]

    summaries = list(processor.process_lines(events))

    assert processor.stats.invalid_events == 1
    assert processor.stats.accepted_events == 1
    assert len(summaries) == 1


def test_processor_rejects_late_event():
    processor = EventProcessor(
        config=make_config(),
        memory_check_interval=1000,
    )

    events = [
        make_raw_event(seconds=20),
        make_raw_event(
            event_id="evt_002",
            seconds=0,
        ),
    ]

    list(processor.process_lines(events))

    assert processor.stats.accepted_events == 1
    assert processor.stats.late_events == 1


def test_processor_stops_when_memory_budget_is_exceeded():
    processor = EventProcessor(
        config=make_config(),
        memory_check_interval=1,
    )

    class FakeMemoryManager:
        def check_memory(self):
            raise MemoryLimitExceeded("Test memory limit")

    processor.memory_manager = FakeMemoryManager()

    summaries = list(
        processor.process_lines([make_raw_event()])
    )

    assert summaries == []
    assert processor.stats.memory_limit_reached is True
    assert processor.stats.accepted_events == 1
    assert processor.aggregator.active_session_count == 1
