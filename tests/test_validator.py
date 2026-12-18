
from event_processor.validator import validate_event


def test_valid_event():
    raw = """
    {
        "event_id": "evt_001",
        "session_id": "session_001",
        "timestamp": "2026-12-18T10:30:00Z",
        "event_type": "page_view",
        "payload": {
            "page": "/home"
        }
    }
    """

    event = validate_event(raw)

    assert event is not None
    assert event.event_id == "evt_001"
    assert event.session_id == "session_001"


def test_missing_event_id():
    raw = """
    {
        "session_id": "session_001",
        "timestamp": "2026-12-18T10:30:00Z",
        "event_type": "page_view",
        "payload": {}
    }
    """

    assert validate_event(raw) is None


def test_invalid_json():
    raw = '{"event_id": "evt_001"'

    assert validate_event(raw) is None


def test_timezone_required():
    raw = """
    {
        "event_id": "evt_001",
        "session_id": "session_001",
        "timestamp": "2026-12-18T10:30:00",
        "event_type": "page_view",
        "payload": {}
    }
    """

    assert validate_event(raw) is None


def test_extra_field_rejected():
    raw = """
    {
        "event_id": "evt_001",
        "session_id": "session_001",
        "timestamp": "2026-12-18T10:30:00Z",
        "event_type": "page_view",
        "payload": {},
        "unexpected": "value"
    }
    """

    assert validate_event(raw) is None
