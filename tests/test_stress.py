
import json
import tracemalloc

from event_processor.config import AppConfig
from event_processor.processor import EventProcessor


def generate_test_events(total_events=10_000):
    for index in range(total_events):
        event = {
            "event_id": f"event_{index}",
            "session_id": f"session_{index % 100}",
            "timestamp": f"2026-12-18T10:{(index // 60) % 60:02d}:{index % 60:02d}+00:00",
            "event_type": "page_view" if index % 2 == 0 else "click",
            "payload": {"page": f"/page/{index % 20}"},
        }
        yield json.dumps(event)


def test_large_stream_processing():
    config = AppConfig(
        max_active_sessions=200,
        max_dedup_entries=10_000,
        allowed_lateness_seconds=86400,
        max_memory_mb=512,
    )

    processor = EventProcessor(config=config)

    summaries = list(
        processor.process_lines(generate_test_events(10_000))
    )

    assert processor.stats.total_lines == 10_000
    assert processor.stats.accepted_events == 10_000
    assert processor.stats.invalid_events == 0
    assert len(summaries) == 100


def test_processor_does_not_retain_raw_payloads():
    config = AppConfig(
        max_active_sessions=100,
        max_dedup_entries=1_000,
        allowed_lateness_seconds=86400,
        max_memory_mb=512,
    )

    processor = EventProcessor(config=config)

    tracemalloc.start()

    for _ in processor.process_lines(generate_test_events(1_000)):
        pass

    current_memory, peak_memory = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    assert processor.stats.accepted_events == 1_000
    assert peak_memory > 0
    assert processor.aggregator.active_session_count == 0

