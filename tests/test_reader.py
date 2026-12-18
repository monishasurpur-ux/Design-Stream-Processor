
from pathlib import Path

from event_processor.reader import (
    read_jsonl,
    read_from_iterable
)


def test_read_jsonl(tmp_path: Path):
    file_path = tmp_path / "events.jsonl"

    file_path.write_text(
        '{"event_id":"evt_001"}\n'
        '{"event_id":"evt_002"}\n',
        encoding="utf-8"
    )

    events = list(read_jsonl(file_path))

    assert len(events) == 2
    assert "evt_001" in events[0]
    assert "evt_002" in events[1]


def test_empty_lines_are_skipped(tmp_path: Path):
    file_path = tmp_path / "events.jsonl"

    file_path.write_text(
        '{"event_id":"evt_001"}\n'
        '\n'
        '{"event_id":"evt_002"}\n',
        encoding="utf-8"
    )

    events = list(read_jsonl(file_path))

    assert len(events) == 2


def test_generator_input():
    def event_generator():
        yield '{"event_id":"evt_001"}'
        yield '{"event_id":"evt_002"}'

    events = list(read_from_iterable(event_generator()))

    assert len(events) == 2


def test_non_string_generator_input():
    events = list(read_from_iterable([123, None, '{"event_id":"evt_001"}']))

    assert events == ['{"event_id":"evt_001"}']


def test_oversized_line_skipped(tmp_path: Path):
    file_path = tmp_path / "events.jsonl"

    file_path.write_bytes(
        b'{"event_id":"' + b'x' * 100 + b'"}\n'
        b'{"event_id":"evt_002"}\n'
    )

    events = list(read_jsonl(file_path, max_line_bytes=50))

    assert len(events) == 1
    assert "evt_002" in events[0]
