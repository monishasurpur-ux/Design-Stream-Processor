
import pytest

from event_processor.deduplicator import BoundedDeduplicator


def test_new_event_is_accepted():
    detector = BoundedDeduplicator(max_entries=3)

    assert detector.is_duplicate("evt_001") is False


def test_duplicate_event_is_rejected():
    detector = BoundedDeduplicator(max_entries=3)

    detector.is_duplicate("evt_001")

    assert detector.is_duplicate("evt_001") is True


def test_cache_capacity_is_enforced():
    detector = BoundedDeduplicator(max_entries=3)

    detector.is_duplicate("evt_001")
    detector.is_duplicate("evt_002")
    detector.is_duplicate("evt_003")
    detector.is_duplicate("evt_004")

    assert detector.current_size == 3


def test_oldest_event_is_evicted():
    detector = BoundedDeduplicator(max_entries=3)

    detector.is_duplicate("evt_001")
    detector.is_duplicate("evt_002")
    detector.is_duplicate("evt_003")

    detector.is_duplicate("evt_001")
    detector.is_duplicate("evt_004")

    # evt_002 is now the least recently used entry.
    assert detector.is_duplicate("evt_002") is False


def test_duplicate_refreshes_lru_position():
    detector = BoundedDeduplicator(max_entries=2)

    detector.is_duplicate("evt_001")
    detector.is_duplicate("evt_002")

    # Refresh evt_001.
    assert detector.is_duplicate("evt_001") is True

    # evt_002 should now be evicted.
    detector.is_duplicate("evt_003")

    assert detector.is_duplicate("evt_001") is True
    assert detector.is_duplicate("evt_002") is False


def test_invalid_capacity():
    with pytest.raises(ValueError):
        BoundedDeduplicator(max_entries=0)


def test_invalid_event_id():
    detector = BoundedDeduplicator(max_entries=3)

    with pytest.raises(ValueError):
        detector.is_duplicate("")


def test_event_id_length_limit():
    detector = BoundedDeduplicator(
        max_entries=3,
        max_event_id_length=10
    )

    with pytest.raises(ValueError):
        detector.is_duplicate("event_id_too_long")


def test_clear_cache():
    detector = BoundedDeduplicator(max_entries=3)

    detector.is_duplicate("evt_001")
    detector.clear()

    assert detector.current_size == 0
    assert detector.is_duplicate("evt_001") is False
