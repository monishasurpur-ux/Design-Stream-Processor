
import json

from event_processor.config import AppConfig
from event_processor.processor import EventProcessor
from event_processor.reader import read_jsonl


def make_event(
    event_id="event_1",
    session_id="session_1",
    timestamp="2026-12-18T10:00:00+00:00",
    event_type="page_view",
):
    return json.dumps({
        "event_id": event_id,
        "session_id": session_id,
        "timestamp": timestamp,
        "event_type": event_type,
        "payload": {},
    })


def test_invalid_json_is_skipped():
    processor = EventProcessor()

    list(processor.process_lines(["not valid JSON"]))

    assert processor.stats.invalid_events == 1
    assert processor.stats.accepted_events == 0


def test_duplicate_event_is_ignored():
    processor = EventProcessor()
    event = make_event()

    list(processor.process_lines([event, event]))

    assert processor.stats.accepted_events == 1
    assert processor.stats.duplicate_events == 1


def test_late_event_is_rejected():
    config = AppConfig(allowed_lateness_seconds=0)
    processor = EventProcessor(config=config)

    events = [
        make_event(
            event_id="event_1",
            timestamp="2026-12-18T10:00:00+00:00",
        ),
        make_event(
            event_id="event_2",
            timestamp="2026-12-18T09:59:00+00:00",
        ),
    ]

    list(processor.process_lines(events))

    assert processor.stats.accepted_events == 1
    assert processor.stats.late_events == 1


def test_active_session_capacity_is_enforced():
    config = AppConfig(max_active_sessions=1)
    processor = EventProcessor(config=config)

    events = [
        make_event(event_id="event_1", session_id="session_1"),
        make_event(event_id="event_2", session_id="session_2"),
    ]

    list(processor.process_lines(events))

    assert processor.stats.accepted_events == 1
    assert processor.stats.rejected_events == 1


def test_event_type_limit_is_enforced():
    config = AppConfig(max_event_types_per_session=1)
    processor = EventProcessor(config=config)

    events = [
        make_event(event_id="event_1", event_type="page_view"),
        make_event(event_id="event_2", event_type="purchase"),
    ]

    list(processor.process_lines(events))

    assert processor.stats.accepted_events == 1
    assert processor.stats.rejected_events == 1


def test_per_session_event_limit_is_enforced():
    config = AppConfig(max_events_per_session=1)
    processor = EventProcessor(config=config)

    events = [
        make_event(event_id="event_1"),
        make_event(event_id="event_2"),
    ]

    list(processor.process_lines(events))

    assert processor.stats.accepted_events == 1
    assert processor.stats.rejected_events == 1


def test_non_string_input_is_skipped():
    processor = EventProcessor()

    list(processor.process_lines([123, None]))

    assert processor.stats.invalid_events == 2


def test_oversized_jsonl_line_is_skipped(tmp_path):
    input_file = tmp_path / "events.jsonl"

    valid_event = make_event()
    oversized_line = "x" * 300

    input_file.write_text(
        oversized_line + "\n" + valid_event + "\n",
        encoding="utf-8",
    )

    events = list(read_jsonl(input_file, max_line_bytes=200))

    assert len(events) == 1
    assert events[0] == valid_event
